"""Self-test do OSLO Video Engine: python3 test_engine.py (precisa de ffmpeg com libass)."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import oslo_video as ov


class EngineTest(unittest.TestCase):
    def test_remap_words(self):
        words = [{"w": "a", "s": 0.1, "e": 0.3}, {"w": "b", "s": 1.0, "e": 1.2}, {"w": "c", "s": 3.1, "e": 3.4}]
        r = ov.remap_words(words, [{"start": 0, "end": 0.5}, {"start": 3.0, "end": 4.0}])
        self.assertEqual([w["w"] for w in r], ["a", "c"])  # "b" foi cortada
        self.assertAlmostEqual(r[1]["s"], 0.6, places=3)  # 3.1 - 3.0 + 0.5

    def test_chunk_breaks_on_count_and_gap(self):
        w = [{"w": str(i), "s": i * 0.2, "e": i * 0.2 + 0.1} for i in range(5)] + [{"w": "x", "s": 5, "e": 5.2}]
        self.assertEqual([len(c) for c in ov.chunk(w, 3)], [3, 2, 1])

    def test_ass_color_is_bgr(self):
        self.assertEqual(ov.ass_color("#FFD400"), "&H0000D4FF")

    def test_render_reels_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "OSLO [teste] pasta"  # espaços e colchetes de propósito
            root.mkdir()
            subprocess.run([ov.FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=1280x720:d=6",
                            "-f", "lavfi", "-i", "sine=f=440:d=6", "-shortest", str(root / "src.mp4")], check=True)
            subprocess.run([ov.FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=220:d=2",
                            str(root / "music.mp3")], check=True)
            words = [{"w": w, "s": i * 0.5, "e": i * 0.5 + 0.4} for i, w in enumerate("isso é um teste da OSLO ok".split())]
            (root / "t.json").write_text(json.dumps({"words": words}))
            edl = {"source": "src.mp4", "output": "out/reel.mp4", "lens": "reels", "reframe": "blur",
                   "segments": [{"start": 0.5, "end": 2.5, "zoom": 1.2}, {"start": 3.0, "end": 5.0}],
                   "captions": {"transcript": "t.json", "style": {"highlight": "#FFD400"}},
                   "overlays": [{"text": "HOOK", "start": 0, "end": 1.5}],
                   "music": {"file": "music.mp3", "volume": 0.1}}
            (root / "edl.json").write_text(json.dumps(edl))
            res = ov.render(root / "edl.json", preview=True)
            info = ov.probe(res["output"])
            self.assertEqual((info["width"], info["height"]), (1080, 1920))
            self.assertAlmostEqual(info["duration"], 4.0, delta=0.15)
            self.assertTrue(info["has_audio"])
            self.assertTrue(Path(res["ass"]).exists() and Path(res["srt"]).exists())
            self.assertIn("HOOK", Path(res["ass"]).read_text())


class CapCutPlanTest(unittest.TestCase):
    """Mapeamento EDL -> CapCut. Não precisa do CapCut nem do pycapcut instalados."""

    def test_plan_reels_fill_from_16x9(self):
        import capcut
        edl = {"lens": "reels", "width": 1080, "height": 1920, "reframe": "fill",
               "segments": [{"start": 1, "end": 3}, {"start": 5, "end": 6, "zoom": 1.2, "focus_x": 0}],
               "overlays": [{"text": "HOOK", "start": 0, "end": 9}], "music": {"file": "m.mp3"}}
        words = [{"w": "ola", "s": 0.1, "e": 0.5}, {"w": "mundo", "s": 0.6, "e": 1.0}]
        p = capcut.plan(edl, {"width": 1920, "height": 1080}, words, dict(ov.CAPTION_DEFAULTS["reels"]),
                        dict(ov.TITLE_DEFAULTS), music_duration=2.0)
        vids = [o for o in p["ops"] if o["op"] == "video"]
        self.assertEqual(p["duration"], 3.0)
        self.assertEqual([(v["src"], v["at"], v["dur"]) for v in vids], [(1, 0.0, 2), (5, 2.0, 1)])
        self.assertAlmostEqual(vids[0]["scale"], (1920 / 1080) ** 2, places=3)  # 16:9 preenchendo 9:16
        self.assertGreater(vids[1]["x"], 0)  # foco à esquerda empurra a imagem para a direita
        self.assertEqual([o["text"] for o in p["ops"] if o["op"] == "caption"], ["OLA MUNDO"])
        self.assertEqual([o["end"] for o in p["ops"] if o["op"] == "title"], [3.0])  # cortado no fim
        self.assertEqual([(o["at"], o["dur"]) for o in p["ops"] if o["op"] == "music"], [(0.0, 2.0), (2.0, 1.0)])
        self.assertTrue(-1 < p["caption_y"] < 0)


class SetupMusicBackupTest(unittest.TestCase):
    """setup, troca de modelo, biblioteca de trilhas e backup, pela CLI, num HOME e config temporários."""

    def cli(self, *args, ok=True):
        r = subprocess.run(["python3", str(Path(ov.__file__)), *args], capture_output=True, text=True, env=self.env)
        self.assertEqual(r.returncode == 0, ok, r.stderr)
        return json.loads(r.stdout) if ok else r

    def test_flow(self):
        import os
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self.env = {**os.environ, "OSLO_VIDEO_CONFIG": str(d / "cfg.json"), "OSLO_VIDEO_HOME": str(d / "home")}
            self.env.pop("OSLO_VIDEO_HOME")  # o HOME tem de vir do setup
            cfg = self.cli("setup", "--empresa", "ACME", "--home", str(d / "home"), "--backup", str(d / "drive"))
            ag = cfg["agents"]
            self.assertEqual((ag["editor"]["model_id"], ag["editor"]["effort"]), ("claude-opus-5-5", "medium"))
            self.assertEqual((ag["revisor-edicao"]["model"], ag["revisor-legenda"]["model"], ag["cortes"]["model"]),
                             ("sonnet", "haiku", "sonnet"))
            self.assertIsNone(ag["revisor-legenda"]["effort"])
            ag = self.cli("config", "model", "fable", "--agent", "cortes")["agents"]
            self.assertEqual((ag["cortes"]["model_id"], ag["editor"]["model"]), ("claude-fable-5-2", "opus"))
            self.assertEqual({v["effort"] for v in self.cli("config", "effort", "high")["agents"].values()}, {"high"})
            self.cli("config", "model", "gpt", ok=False)
            self.cli("config", "model", "opus", "--agent", "xyz", ok=False)
            self.assertEqual(self.cli("config")["home_efetivo"], str(d / "home"))
            self.cli("init-brand", "Marca X")
            for i, f in enumerate((220, 330)):
                subprocess.run([ov.FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i", f"sine=f={f}:d=3",
                                str(d / f"t{i}.mp3")], check=True)
            a = self.cli("music", "add", "marca-x", str(d / "t0.mp3"), "--grupo", "calmas", "--license", "CC0 1.0")
            b = self.cli("music", "add", "marca-x", str(d / "t1.mp3"))
            self.cli("music", "group", "marca-x", b["id"], "calmas")
            self.cli("music", "approve", "marca-x", a["id"], "--reject")
            self.assertEqual(self.cli("music", "pick", "marca-x", "--grupo", "calmas")["id"], b["id"])
            self.assertEqual(self.cli("music", "list", "marca-x")["grupos"], {"calmas": 2})
            first = self.cli("backup")
            self.assertGreater(first["copiados"], 3)
            self.assertTrue((d / "drive" / "brands" / "marca-x" / "codigo-de-edicao.md").exists())
            self.assertEqual(self.cli("backup")["copiados"], 0)


if __name__ == "__main__":
    unittest.main()
