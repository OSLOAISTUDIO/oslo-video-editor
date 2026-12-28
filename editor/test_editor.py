"""uv run --with-requirements server.py python -m unittest (na pasta editor). Usa o ffmpeg de verdade; a transcrição e a IA são simuladas."""
import json
import os
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

TMP = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["OSLO_EDITOR_DADOS"] = TMP.name
os.environ["DEEPSEEK_API_KEY"] = "sk-de-teste"

import db
import engine
import faces
import mcp
import plan
import server
import transcribe
import worker
from worker import BRAND_DEFAULTS as BRAND

WORDS = [{"w": w, "s": i * 0.5, "e": i * 0.5 + 0.4} for i, w in enumerate("isso é um teste da oslo com ação".split())]


def ff(*a):
    subprocess.run([engine.FFMPEG, "-y", "-v", "error", *a], check=True)


def video(path, seconds=6):
    ff("-f", "lavfi", "-i", f"testsrc2=s=1280x720:d={seconds}:r=24", "-f", "lavfi", "-i", f"sine=d={seconds}", "-shortest", "-preset", "ultrafast", "-f", "mp4", str(path))


class PlanTest(unittest.TestCase):
    def norm(self, **raw):
        return plan.normalize({"segments": [{"start": 0, "end": 4}], **raw}, BRAND, WORDS, 10)

    def test_hostile_values_are_clamped(self):
        p = self.norm(segments=[{"start": -5, "end": 999, "zoom_from": 0, "zoom_to": 50, "focus_x": "x"}, {"start": 5, "end": 2}, "x"],
                      caption={"color": "red;[v]", "font": "../../etc", "size": 9999, "words_per_line": None},
                      music={"volume": float("nan")}, word_fixes={"999": "x", "-1": "y", "5": "OSLO."}, overlays=[{"text": "a", "start": 9, "end": 99}])
        self.assertEqual(p["segments"], [{"start": 0, "end": 10, "zoom_from": 1, "zoom_to": 1.6, "focus_x": .5, "focus_y": .4}])
        self.assertEqual((p["caption"]["color"], p["caption"]["font"], p["caption"]["size"]), ("#FFFFFF", "Montserrat", 130))
        self.assertEqual((p["music"]["volume"], p["word_fixes"]), (.12, {"5": "OSLO."}))
        self.assertEqual(plan.apply_fixes(WORDS, p)[5]["w"], "OSLO.")

    def test_total_never_passes_120s(self):
        p = plan.normalize({"segments": [{"start": 0, "end": 90}, {"start": 90, "end": 200}]}, BRAND, [], 300)
        self.assertAlmostEqual(sum(s["end"] - s["start"] for s in p["segments"]), 120, places=3)

    def test_cut_never_splits_a_word(self):
        s = self.norm(segments=[{"start": 0.55, "end": 2.35}])["segments"][0]
        self.assertEqual(s["start"], 0.5)
        self.assertAlmostEqual(s["end"], 2.4, delta=1 / 30)

    def test_no_segments_is_an_error(self):
        with self.assertRaises(plan.PlanError):
            self.norm(segments=[])

    def test_blank_answer_is_retried(self):
        answers, orig = [" ", '{"message":"ok","segments":[{"start":0,"end":3}]}'], plan.ask
        plan.ask = lambda m: answers.pop(0)
        try:
            p, msg = plan.make_plan(BRAND, {"duration": 10, "width": 1, "height": 1}, WORDS, "")
        finally:
            plan.ask = orig
        self.assertEqual((msg, len(p["segments"])), ("ok", 1))


class EngineTest(unittest.TestCase):
    def test_remap_drops_cut_words(self):
        r = engine.remap_words(WORDS, [{"start": 0, "end": .5}, {"start": 3, "end": 4}])
        self.assertEqual([w["w"] for w in r], ["isso", "com", "ação"])
        self.assertAlmostEqual(r[1]["s"], .5)

    def test_caption_breaks_at_sentence_end(self):
        w = [{"w": x, "s": i, "e": i + 1} for i, x in enumerate(["um", "fim.", "Outra", "frase", "aqui"])]
        self.assertEqual([len(c) for c in engine.chunk(w, 3)], [2, 3])

    def test_ass_neutralizes_tags(self):
        self.assertEqual(engine.ass_text("{\\b1}oi\n🔥", True), "(B1)OI")
        self.assertEqual(engine.ass_time(59.999), "0:01:00.00")

    def test_not_a_video(self):
        with self.assertRaises(engine.BadVideo):
            engine.probe(__file__)

    def test_render_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            video(d / "src")
            ff("-f", "lavfi", "-i", "sine=f=220:d=2", "-f", "mp3", str(d / "music"))
            ff("-f", "lavfi", "-i", "color=red:s=300x100:d=1", "-frames:v", "1", "-f", "image2", "-c:v", "png", str(d / "logo"))
            cam = [{"s": 0, "e": 1, "x0": .2, "x1": .2, "y": .4, "h": .2}, {"s": 1, "e": 6, "x0": .6, "x1": .9, "y": .4, "h": .2}]
            for cut in (False, True):  # a ordem trocada cobre o gancho puxado para o início; o corte termina na tela com o logo
                p = plan.normalize({"cover": "Capa de *teste*", "segments": [{"start": 3, "end": 5, "zoom_from": 1, "zoom_to": 1.3},
                                    {"start": 0, "end": 2, "zoom_from": 1.2, "zoom_to": 1}],
                                    "overlays": [{"text": "Gancho", "start": 0, "end": 1.5}]}, BRAND, WORDS, 6, cut=cut)
                dur = engine.render(d / "src", engine.probe(d / "src"), p, WORDS, d / "o.mp4", d, d / "logo", d / "music", cam)
                info = engine.probe(d / "o.mp4")
                self.assertEqual((info["width"], info["height"], info["has_audio"]), (1080, 1920, True))
                self.assertAlmostEqual(info["duration"], dur, delta=.1)
                self.assertAlmostEqual(dur, 4 + (engine.END if cut else 0), delta=.1)
            engine.cover(d / "src", engine.probe(d / "src"), p, [{"t": 3.5, "x": .9, "y": .4, "h": .2}], d / "c.jpg", d)
            self.assertIn("1080x1920", subprocess.run([engine.FFMPEG, "-i", str(d / "c.jpg")], capture_output=True, encoding="utf-8").stderr)

    def test_phone_video_is_read_standing_up(self):
        with tempfile.TemporaryDirectory() as d:
            video(f"{d}/a.mp4", 2)
            ff("-display_rotation", "90", "-i", f"{d}/a.mp4", "-c", "copy", f"{d}/b.mp4")
            info = engine.probe(f"{d}/b.mp4")
            self.assertEqual((info["width"], info["height"], info["hdr"], info["has_audio"]), (720, 1280, False, True))
            self.assertAlmostEqual(info["duration"], 2, delta=.1)

    def test_camera_changes_split_the_segment_without_losing_frames(self):
        sg = {"start": 1, "end": 5, "focus_x": .5}
        cam = [{"s": 0, "e": 2.5, "x0": .2}, {"s": 2.5, "e": 2.55, "x0": .5}, {"s": 2.55, "e": 9, "x0": .8}]
        got = engine.shots(sg, cam)
        self.assertEqual(sum(s["frames"] for s in got), 120)
        self.assertEqual([s["cam"]["x0"] for s in got], [.2, .8])
        self.assertEqual(len(engine.shots({**sg, "focus_x": .1}, cam)), 1)  # ordem da pessoa vale mais

    def test_window_is_always_vertical_and_inside_the_picture(self):
        for w, h in ((1920, 1080), (1080, 1920), (640, 640)):
            for x in (0, .5, 1):
                cw, ch, a, b = engine.window({"width": w, "height": h}, x, .1, .05)
                self.assertAlmostEqual(cw / ch, 9 / 16)
                self.assertTrue(0 <= a <= w - cw + .01 and 0 <= b <= h - ch + .01)


    def test_no_text_ever_covers_the_face(self):
        info = {"width": 1920, "height": 1080}
        said = [{"w": w, "s": i, "e": i + .9} for i, w in enumerate("a responsabilidade de quem lidera é grande".split())]
        for y, h in ((.4, .1), (.45, .5), (.5, .6), (.3, .3), (.7, .15)):
            for size in (48, 84, 130):
                cam = [{"s": 0, "e": 9, "x0": .5, "x1": .5, "y": y, "h": h}]
                p = plan.normalize({"segments": [{"start": 0, "end": 7, "zoom_from": 1, "zoom_to": 1.6}], "caption": {"size": size, "words_per_line": 6},
                                    "overlays": [{"text": "Um gancho de tamanho normal", "start": 0, "end": 3}]}, BRAND, said, 9)
                segs, titles, margin, rows = engine.place(info, p["segments"], cam, said, p)
                v = engine.view(info, segs[0], cam[0])
                a, z = v["fy"] * engine.H, segs[0]["zoom_to"]
                chin, brow = a + z * (v["chin"] - a), a + z * (v["brow"] - a)
                ass = engine.build_ass(said, p["caption"], titles, margin, rows)
                used = max(line.count("\\N") + 1 for line in ass.split("\n") if ",Caption,,0" in line)
                self.assertLessEqual(used, 2)
                top = engine.H - margin - used * min(size, engine.caption_size(said, p["caption"]))
                self.assertGreaterEqual(top, chin, (y, h, size))
                self.assertGreater(top, engine.H / 2)  # nunca no meio da tela
                tall = titles[0]["margin"], engine.H - titles[0]["margin"]
                self.assertTrue(tall[1] - 72 >= chin or tall[1] <= brow + engine.H * .1, (y, h, size, tall, chin, brow))


class AiTest(unittest.TestCase):
    """Cada formato de IA contra um servidor de verdade: caminho, chave e resposta."""

    def test_providers(self):
        seen = []

        class Ai(server.BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                seen.append((self.path, self.headers.get("Authorization"), self.headers.get("x-api-key"), body))
                text = 'Claro!\n```json\n{"ok": true}\n```'
                self.answer(402 if body["model"] == "caro" else 200, {"content": [{"type": "thinking", "thinking": "{"}, {"type": "text", "text": text}]} if self.path == "/messages" else
                            {"choices": [{"message": {"content": "não sei" if body["model"] == "ruim" else text}}]})

            def do_GET(self):
                self.answer(200, {"data": [{"id": "b"}, {"id": "a"}]})

            def answer(self, status, data):
                self.send_response(status)
                self.end_headers()
                self.wfile.write(json.dumps(data).encode())

            def log_message(self, *_):
                pass

        ai = server.ThreadingHTTPServer(("127.0.0.1", 0), Ai)
        threading.Thread(target=ai.serve_forever, daemon=True).start()
        self.addCleanup(ai.shutdown)
        conf = lambda provider, model="m", key="k": {"provider": provider, "url": f"http://127.0.0.1:{ai.server_port}", "model": model, "key": key}
        for p in ("deepseek", "openai", "claude"):
            plan.check(conf(p))
        plan.check(conf("outra", key=""))
        self.assertEqual([s[:3] for s in seen], [("/chat/completions", "Bearer k", None), ("/chat/completions", "Bearer k", None), ("/messages", None, "k"), ("/chat/completions", None, None)])
        self.assertEqual([("temperature" in s[3], "system" in s[3]) for s in seen], [(True, False), (False, False), (False, True), (False, False)])
        self.assertEqual(plan.models(conf("openai")), ["a", "b"])
        with self.assertRaisesRegex(plan.AiError, "OpenAI: A sua conta está sem saldo"):
            plan.check(conf("openai", "caro"))
        with self.assertRaisesRegex(plan.AiError, "outro modelo"):
            plan.check(conf("openai", "ruim"))
        with self.assertRaisesRegex(plan.AiError, "sem resposta"):
            plan.check({**conf("outra"), "url": "http://127.0.0.1:9"})

    def test_key_never_goes_to_another_address(self):
        import api
        with mock.patch("plan.config", return_value={"provider": "outra", "url": "https://a.example/v1", "model": "m", "key": "segredo"}):
            self.assertEqual(api.ai_config({"provider": "outra", "url": "https://a.example/v1/", "model": "n"})["key"], "segredo")
            self.assertEqual(api.ai_config({"provider": "outra", "url": "https://b.example/v1", "model": "n"})["key"], "")


class CutsTest(unittest.TestCase):
    LINES = [{"s": i * 10, "e": i * 10 + 9, "text": "x."} for i in range(30)]

    def test_bad_cuts_are_dropped(self):
        raw = {"cuts": [{"from": 0, "to": 3, "score": 5, "title": "a"}, {"from": 2, "to": 5, "score": 9, "title": "b"}, {"from": 6, "to": 6, "score": 9},
                        {"from": 8, "to": 99, "score": 9}, {"from": True, "to": 3}, {"from": 10, "to": 29, "score": 7, "title": "longo"}, "x"]}
        got = plan.pick_cuts(raw, self.LINES, 3)
        self.assertEqual([c["title"] for c in got], ["b", "longo"])
        self.assertLessEqual(got[1]["end"] - got[1]["start"], plan.CUT_MAX + 1)
        self.assertEqual(plan.pick_cuts([], self.LINES, 3), [])

    def test_first_edit_stays_inside_the_cut(self):
        p = plan.normalize({"segments": [{"start": 0, "end": 9}], "title": "palavra " * 20}, BRAND, [], 300)
        self.assertTrue(p["title"].endswith("palavra"))  # texto longo nunca é cortado no meio da palavra
        p = plan.normalize({"segments": [{"start": 0, "end": 99}]}, BRAND, [], 300, (20, 60), True)
        self.assertEqual((p["segments"][0]["start"], round(p["segments"][0]["end"]), p["ending"]), (20, 60, True))

    def test_camera_follows_the_mouth_that_moves_with_the_speech(self):
        words = [{"w": "a", "s": 0, "e": 2}, {"w": "fim.", "s": 2, "e": 3}, {"w": "b", "s": 4, "e": 6}, {"w": "sim.", "s": 6.5, "e": 6.8}, {"w": "c", "s": 7.5, "e": 9}]
        track = lambda x, talks: [(t / 25, x, .4, .2, 1 if any(a <= t / 25 < b for a, b in talks) else -2) for t in range(250)]
        cam = faces.direct([{"s": 0, "e": 10, "tracks": [track(.25, [(0, 3), (7, 10)]), track(.75, [(3, 6.2), (6.4, 6.9)])]}], words)
        self.assertEqual([(c["s"], c["x0"]) for c in cam], [(0, .25), (4, .75), (7.5, .25)])
        poster = [(*q[:3], .05, 9) for q in track(.9, [])]  # rosto pequeno ao fundo nunca ganha a câmera
        self.assertEqual({c["x0"] for c in faces.direct([{"s": 0, "e": 10, "tracks": [track(.25, []), poster]}], words)}, {.25})
        self.assertEqual(faces.direct([{"s": 0, "e": 5, "tracks": []}], words), [{"s": 0, "e": 5, "x0": None}])


class FacesTest(unittest.TestCase):
    def test_models_load_and_a_video_without_faces_keeps_the_camera_still(self):
        with tempfile.TemporaryDirectory() as d:
            video(f"{d}/a.mp4", 2)
            seen = worker.tool("faces.py", f"{d}/a.mp4", 0, 2, data="[]")
        self.assertEqual({c["x0"] for c in seen["camera"]}, {None})


class ModelTest(unittest.TestCase):
    def test_download_continues_from_where_it_stopped(self):
        data = os.urandom(5000)

        class Hub(server.BaseHTTPRequestHandler):
            def do_GET(self):
                a = int(self.headers["Range"][6:-1])
                self.send_response(206 if a < len(data) else 416)
                self.send_header("Content-Range", f"bytes {a}-{len(data) - 1}/{len(data)}")
                self.end_headers()
                self.wfile.write(data[a:a + 3000])  # a conexão cai a cada 3000

            def log_message(self, *_):
                pass

        hub = server.ThreadingHTTPServer(("127.0.0.1", 0), Hub)
        threading.Thread(target=hub.serve_forever, daemon=True).start()
        self.addCleanup(hub.shutdown)
        with mock.patch.multiple(transcribe, HUB=f"http://127.0.0.1:{hub.server_port}", MODEL="teste", FILES=("model.bin",)), mock.patch("time.sleep"):
            self.assertEqual((Path(transcribe.model_path()) / "model.bin").read_bytes(), data)


class ServerTest(unittest.TestCase):
    """Do envio ao vídeo pronto, pela porta de verdade."""

    @classmethod
    def setUpClass(cls):
        db.start()
        cls.http = server.Server(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=cls.http.serve_forever, daemon=True).start()
        lines = [{"w": f"frase{i}.", "s": i * 5, "e": i * 5 + 4.5} for i in range(26)]
        cls.said = {"transcribe.py": WORDS, "faces.py": {"camera": [], "stills": []}}
        cls.answers = []
        cls.fakes = [mock.patch("worker.tool", side_effect=lambda name, src, *a, **k: lines if name == "transcribe.py" and engine.probe(src)["duration"] > 100 else cls.said[name]),
                     mock.patch("plan.ask", side_effect=lambda m: json.dumps(cls.think(m)))]
        for f in cls.fakes:
            f.start()
            cls.addClassCleanup(f.stop)
        threading.Thread(target=worker.loop, daemon=True).start()

    @classmethod
    def think(cls, messages):
        user = messages[1]["content"]
        cls.answers.append(user)
        if "Quantidade de cortes" in user:
            return {"cuts": [{"from": i * 8, "to": i * 8 + 4, "score": 9 - i, "title": f"Corte {i}", "cover": "Capa", "hook": "Gancho", "why": "Bom"} for i in range(3)]}
        at = json.loads(user.split("\n", 2)[1]).get("corte", {}).get("start", 0)
        return {"title": "Título", "message": "Feito.", "segments": [{"start": at, "end": at + 3}]}

    def call(self, method, path, body=None, **headers):
        raw = body if isinstance(body, bytes) else None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(f"http://127.0.0.1:{self.http.server_port}{path}", raw, {"Content-Type": "application/json", **headers}, method=method)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
                return r.status, json.loads(data) if "json" in r.headers["Content-Type"] and data else data
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def wait(self, pid):
        for _ in range(900):
            p = self.call("GET", f"/api/projects/{pid}")[1]
            if p["versions"][-1]["status"] in ("ready", "failed"):
                self.assertEqual(p["versions"][-1]["status"], "ready", p)
                return p
            time.sleep(.2)
        self.fail("tempo esgotado")

    def send(self, seconds):
        f = Path(TMP.name) / "envio.mp4"
        video(f, seconds)
        st, r = self.call("POST", "/api/upload?kind=video", f.read_bytes(), **{"Content-Type": "video/mp4"})
        self.assertEqual(st, 200)
        return r["key"]

    def test_other_sites_are_refused(self):
        for h in ({"Origin": "https://site.example"}, {"Host": "site.example"}, {"Sec-Fetch-Site": "cross-site"}, {"Origin": "null"}):
            self.assertEqual(self.call("GET", "/api/state", **h)[0], 403)
            self.assertEqual(self.call("POST", "/mcp", {}, **h)[0], 403)
        self.assertEqual(self.call("GET", "/api/state", Origin=f"http://127.0.0.1:{self.http.server_port}")[0], 200)

    def test_only_the_site_folder_is_served(self):
        self.assertIn(b"<div id=\"root\">", self.call("GET", "/")[1])
        for bad in ("/../server.py", "/%2e%2e/server.py", "/..%2f..%2fLICENSE", "/prontos/../editor.db", "//etc/hosts"):
            self.assertEqual(self.call("GET", bad)[0], 404, bad)

    def test_brand_is_checked(self):
        for bad in ({"name": ""}, {"name": "x" * 81}, {"name": "a", "color_text": "red"}, {"name": "a", "font": "../x"}, {"name": "a", "logo_key": "../../x"}, {"name": 5}):
            self.assertEqual(self.call("PUT", "/api/brand", bad)[0], 400, bad)

    def test_wrong_key_is_not_saved(self):
        with mock.patch("plan.check", side_effect=plan.AiError("recusada")):
            self.assertEqual(self.call("POST", "/api/ai", {"provider": "deepseek", "key": "sk-0123456789"}), (400, {"error": "recusada"}))
        for bad in ({"provider": "x"}, {"provider": "openai", "model": "m"}, {"provider": "openai", "key": "a b", "model": "m"}, {"provider": "openai", "key": "k"},
                    {"provider": "outra", "url": "http://exemplo.com/v1", "model": "m"}, {"provider": "outra", "url": "file:///etc/hosts", "model": "m"}):
            self.assertEqual(self.call("POST", "/api/ai", bad)[0], 400, bad)
        self.assertFalse((db.DATA / "ia.json").exists())

    def test_claude_code_decides_without_any_key(self):
        tool = lambda name, **a: json.loads(self.call("POST", "/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": a}})[1]["result"]["content"][0]["text"])
        self.addCleanup(lambda: (db.DATA / "ia.json").unlink(missing_ok=True))
        real = mock.patch("plan.ask", plan.ask_claude_code)

        def pending():
            for _ in range(300):
                if t := tool("ver_pendencia")["pendencia"]:
                    return t
                time.sleep(.1)
            self.fail("nenhuma pendência")
        with real:
            self.assertEqual(self.call("POST", "/api/ai", {"provider": "claude-code"})[1]["ai"]["provider"], "claude-code")
            pid = self.call("POST", "/api/projects", {"source_key": self.send(4)})[1]["id"]
            t = pending()
            self.assertEqual(self.call("GET", f"/api/projects/{pid}")[1]["versions"][0]["status"], "waiting")
            self.assertIn("Transcrição", tool("ver_pendencia")["texto"])
            for bad in ({"pendencia": "velha", "decisao": {"segments": [{}]}}, {"pendencia": t, "decisao": {}}):
                self.assertTrue(self.call("POST", "/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "enviar_decisao", "arguments": bad}})[1]["result"]["isError"])
            self.assertTrue(tool("enviar_decisao", pendencia=t, decisao={"message": "Feito pelo Claude.", "segments": [{"start": 0, "end": 2}]})["recebida"])
            self.assertEqual(self.wait(pid)["versions"][0]["message"], "Feito pelo Claude.")
            pid = self.call("POST", "/api/projects", {"source_key": self.send(4)})[1]["id"]  # quem desiste pode excluir, e a fila segue
            pending()
            self.assertEqual(self.call("DELETE", f"/api/projects/{pid}")[0], 200)
        self.wait(self.call("POST", "/api/projects", {"source_key": self.send(4)})[1]["id"])

    def test_reel_from_upload_to_adjust_and_delete(self):
        self.assertEqual(self.call("PUT", "/api/brand", {"name": " Marca "})[1]["name"], "Marca")
        self.assertEqual(self.call("POST", "/api/projects", {"source_key": "videos/../editor.db"})[0], 400)
        key = self.send(6)
        self.assertEqual(self.call("POST", "/api/projects", {"source_key": key, "clips": 11})[0], 400)
        pid = self.call("POST", "/api/projects", {"source_key": key, "title": "bruto"})[1]["id"]
        self.assertEqual(self.call("POST", f"/api/projects/{pid}/versions", {"prompt": "x"})[0], 409)  # uma por vez
        p = self.wait(pid)
        self.assertEqual((p["title"], p["versions"][0]["message"]), ("Título", "Feito."))
        url = f"/prontos/{p['versions'][0]['id']}.mp4"
        st, part = self.call("GET", url, Range="bytes=4-7")
        self.assertEqual((st, part), (206, b"ftyp"))
        self.assertEqual(self.call("GET", url, Range="bytes=999999999-")[0], 416)
        self.assertEqual(self.call("POST", f"/api/projects/{pid}/versions", {"prompt": "legenda maior"})[0], 200)
        self.assertEqual([v["base_n"] for v in self.wait(pid)["versions"]], [None, 1])
        self.assertIn("Ajuste pedido agora:\nlegenda maior", self.answers[-1])
        self.assertEqual(self.call("DELETE", f"/api/projects/{pid}")[0], 200)
        self.assertEqual([f for f in (db.DATA / key, db.DATA / url[1:]) if f.exists()], [])

    def test_long_video_becomes_cuts(self):
        pid = self.call("POST", "/api/projects", {"source_key": self.send(130), "title": "longo", "clips": 3})[1]["id"]
        self.assertIn("3 cortes", self.wait(pid)["versions"][0]["message"])
        cuts = self.call("GET", f"/api/projects/{pid}/cuts")[1]
        self.assertEqual(len(cuts), 3)
        for c in cuts:
            self.wait(c["id"])
        self.assertNotIn(cuts[0]["id"], [p["id"] for p in self.call("GET", "/api/projects")[1]])
        self.assertEqual(self.call("DELETE", f"/api/projects/{cuts[0]['id']}")[0], 200)
        self.assertTrue(db.query("select source from projects where id=?", pid)[0]["source"])
        self.assertEqual(self.call("DELETE", f"/api/projects/{pid}")[0], 200)
        self.assertEqual(db.query("select 1 from projects where parent_id=?", pid), [])

    def test_claude_edits_a_file_of_this_computer(self):
        tool = lambda name, **a: self.call("POST", "/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": a}})[1]["result"]
        self.assertEqual(self.call("POST", "/mcp", {"jsonrpc": "2.0", "method": "notifications/initialized"})[0], 202)
        listed = self.call("POST", "/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})[1]["result"]["tools"]
        self.assertEqual({t["name"] for t in listed}, set(mcp.TOOLS))
        f = Path(TMP.name) / "Vídeo do cliente.mp4"
        video(f, 3)
        for bad in ({"arquivo": "relativo.mp4"}, {"arquivo": __file__}, {"arquivo": str(f), "extra": "x"}, {}):
            self.assertTrue(tool("criar_reel", **bad)["isError"], bad)
        pid = json.loads(tool("criar_reel", arquivo=str(f), pedido="curto")["content"][0]["text"])["video_id"]
        self.wait(pid)
        self.assertTrue(Path(json.loads(tool("ver_video", video_id=pid)["content"][0]["text"])["pronto"]["video"]).is_file())
        self.assertTrue(f.exists())


if __name__ == "__main__":
    unittest.main()
