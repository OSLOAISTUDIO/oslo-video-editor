#!/usr/bin/env python3
"""OSLO Video Engine — camada de execução (ffmpeg) usada pelos Agents do Sistema de Edição OSLO.

Os Agents decidem (EDL em JSON); este script executa. Só depende de Python 3.9+ e ffmpeg/ffprobe
(com libass). Transcrição usa faster-whisper (opcional: pip install faster-whisper).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "templates" / "codigo-de-edicao.md"
CONFIG = Path(os.environ.get("OSLO_VIDEO_CONFIG", Path.home() / ".oslo-video.json")).expanduser()
MODELS = {"opus": "claude-opus-5-5", "sonnet": "claude-sonnet-5-5", "fable": "claude-fable-5-2",
          "haiku": "claude-haiku-5-5"}
EFFORTS = ("low", "medium", "high", "xhigh", "max")
# Agent -> (subagent_type, modelo padrão, esforço padrão). None = esforço padrão do modelo.
AGENTS = {"editor": ("oslo-editor-video", "opus", "medium"),
          "revisor-edicao": ("oslo-revisor-edicao", "sonnet", "medium"),
          "revisor-legenda": ("oslo-revisor-legenda", "haiku", None),
          "cortes": ("oslo-cortes", "sonnet", "medium")}
DEFAULT_CONFIG = {"empresa": None, "home": None, "backup": None}


def load_config():
    saved = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    agents = {k: {"model": m, "effort": e, **saved.get("agents", {}).get(k, {})} for k, (_, m, e) in AGENTS.items()}
    return {**DEFAULT_CONFIG, **saved, "agents": agents}


def agents_view(cfg):
    return {k: {"subagent_type": AGENTS[k][0], **v, "model_id": MODELS[v["model"]]} for k, v in cfg["agents"].items()}


# onde ficam as brands: env OSLO_VIDEO_HOME > "home" do ~/.oslo-video.json > ~/OSLO-Video
HOME = Path(os.environ.get("OSLO_VIDEO_HOME") or load_config()["home"] or Path.home() / "OSLO-Video").expanduser()
def _ffbin(name):
    """ffmpeg com libass: OSLO_FFMPEG_DIR > ffmpeg-full do Homebrew (o 'ffmpeg' padrão vem sem libass) > PATH."""
    for d in (os.environ.get("OSLO_FFMPEG_DIR"), "/opt/homebrew/opt/ffmpeg-full/bin", "/usr/local/opt/ffmpeg-full/bin"):
        if d and (Path(d) / name).exists():
            return str(Path(d) / name)
    return shutil.which(name) or name


FFMPEG, FFPROBE = _ffbin("ffmpeg"), _ffbin("ffprobe")
LENS = {"reels": (1080, 1920), "long": (1920, 1080)}
POS = {"bottom": 2, "middle": 5, "top": 8}
CAPTION_DEFAULTS = {
    "reels": {"font": "Arial", "size": 84, "color": "#FFFFFF", "highlight": "#FFD400", "outline": 6,
              "outline_color": "#000000", "shadow": 0, "bold": True, "uppercase": True,
              "position": "bottom", "margin_v": 560, "words_per_line": 3},
    "long": {"font": "Arial", "size": 54, "color": "#FFFFFF", "highlight": None, "outline": 3,
             "outline_color": "#000000", "shadow": 0, "bold": False, "uppercase": False,
             "position": "bottom", "margin_v": 70, "words_per_line": 8},
}
TITLE_DEFAULTS = {"font": "Arial", "size": 96, "color": "#FFFFFF", "outline": 0, "outline_color": "#000000",
                  "shadow": 0, "bold": True, "uppercase": False, "position": "top", "margin_v": 260,
                  "box": "#000000"}


def die(msg):
    sys.exit(f"ERRO: {msg}")


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        die(f"{cmd[0]} falhou:\n{r.stderr[-4000:]}")
    return r


def rel(base, p):
    """Caminho da EDL: relativo à pasta da EDL, absoluto, ou com ~."""
    return (Path(base) / Path(p).expanduser()).resolve()


def out(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


# ---------------------------------------------------------------- análise

def probe(path):
    d = json.loads(run([FFPROBE, "-v", "error", "-print_format", "json", "-show_format",
                        "-show_streams", str(path)]).stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    if not v:
        die(f"sem trilha de vídeo: {path}")
    w, h = v["width"], v["height"]
    rot = (v.get("tags") or {}).get("rotate") or next(
        (sd.get("rotation") for sd in v.get("side_data_list", []) if "rotation" in sd), 0)
    if abs(int(float(rot))) in (90, 270):  # celular gravado em pé: ffmpeg auto-rotaciona no decode
        w, h = h, w
    num, den = v.get("r_frame_rate", "30/1").split("/")
    return {"path": str(path), "duration": round(float(d["format"]["duration"]), 3), "width": w,
            "height": h, "fps": round(int(num) / max(int(den), 1), 3),
            "has_audio": any(s["codec_type"] == "audio" for s in d["streams"])}


def probe_audio_duration(path):
    return float(run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]).stdout)


def silences(path, db=-35, min_d=0.4):
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path), "-af",
                        f"silencedetect=noise={db}dB:d={min_d}", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True)
    starts = [max(0.0, float(x)) for x in re.findall(r"silence_start: ([-\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([-\d.]+)", r.stderr)]
    return [{"s": round(s, 2), "e": round(e, 2)} for s, e in zip(starts, ends)]


def scenes(path, thr=0.3):
    """Ritmo de corte de uma referência: quantos cortes, duração média de plano."""
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path), "-vf",
                        f"select='gt(scene,{thr})',showinfo", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    cuts = [round(float(x), 2) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    dur = probe(path)["duration"]
    return {"duration": dur, "cuts": cuts, "shots": len(cuts) + 1,
            "avg_shot_s": round(dur / (len(cuts) + 1), 2), "cuts_per_min": round(len(cuts) / dur * 60, 1)}


def contact(path, dest, n=20, cols=5):
    dur = probe(path)["duration"]
    rows = -(-n // cols)
    run([FFMPEG, "-y", "-v", "error", "-i", str(path), "-vf",
         f"fps={n}/{dur},scale=360:-2,tile={cols}x{rows}:padding=4", "-frames:v", "1", str(dest)])
    return {"contact_sheet": str(dest), "frames": n, "every_s": round(dur / n, 2)}


def frames(path, times, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    files = []
    for t in times:
        f = outdir / f"frame_{t:08.2f}.jpg"
        run([FFMPEG, "-y", "-v", "error", "-ss", str(t), "-i", str(path), "-frames:v", "1", str(f)])
        files.append(str(f))
    return {"frames": files}


def transcribe(path, dest, model="small", lang=None):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        die("transcrição precisa de faster-whisper: pip install faster-whisper")
    m = WhisperModel(model, compute_type="int8")
    segs, info = m.transcribe(str(path), language=lang, word_timestamps=True, vad_filter=True)
    words, segments = [], []
    for s in segs:
        segments.append({"s": round(s.start, 2), "e": round(s.end, 2), "text": s.text.strip()})
        words += [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for w in (s.words or [])]
    data = {"source": str(path), "language": info.language, "words": words, "segments": segments}
    dest = Path(dest)
    dest.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    dest.with_suffix(".srt").write_text(srt([{"text": s["text"], "s": s["s"], "e": s["e"]} for s in segments]))
    return {"transcript": str(dest), "words": len(words), "language": info.language}


# ---------------------------------------------------------------- legendas

def remap_words(words, segments):
    """Leva as palavras do tempo do vídeo-fonte para a linha do tempo do vídeo editado."""
    res, offset = [], 0.0
    for sg in segments:
        s, e = sg["start"], sg["end"]
        for w in words:
            if s <= (w["s"] + w["e"]) / 2 <= e:
                res.append({"w": w["w"], "s": round(max(w["s"], s) - s + offset, 3),
                            "e": round(min(w["e"], e) - s + offset, 3)})
        offset += e - s
    return res


def chunk(words, per_line, max_gap=0.6):
    lines, cur = [], []
    for w in words:
        if cur and (len(cur) >= per_line or w["s"] - cur[-1]["e"] > max_gap):
            lines.append(cur)
            cur = []
        cur.append(w)
    return lines + ([cur] if cur else [])


def ass_time(t):
    t = max(t, 0)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def ass_color(hex_, alpha=0):
    h = hex_.lstrip("#")
    return f"&H{alpha:02X}{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def ass_text(s, upper):
    s = s.replace("\\", "").replace("{", "(").replace("}", ")")
    return s.upper() if upper else s


def style_line(name, st):
    box = st.get("box")
    return ("Style: {n},{f},{sz},{c},{c},{oc},{bc},{b},0,0,0,100,100,0,0,{bs},{ol},{sh},{al},80,80,{mv},1".format(
        n=name, f=st["font"], sz=st["size"], c=ass_color(st["color"]),
        oc=ass_color(box or st["outline_color"]), bc=ass_color(box or "#000000", 0 if box else 128),
        b=-1 if st.get("bold") else 0, bs=3 if box else 1, ol=12 if box else st["outline"],
        sh=st.get("shadow", 0), al=POS[st["position"]], mv=st["margin_v"]))


def build_ass(W, H, words, cap_style, overlays, title_style):
    ev = []
    if words:
        up, hl = cap_style["uppercase"], cap_style.get("highlight")
        lines = chunk(words, cap_style["words_per_line"])
        for i, line in enumerate(lines):
            end = line[-1]["e"]
            nxt = lines[i + 1][0]["s"] if i + 1 < len(lines) else None
            if nxt is not None and nxt - end < 0.3:  # evita piscar entre linhas
                end = nxt
            if not hl:
                ev.append((line[0]["s"], end, "Caption", " ".join(ass_text(w["w"], up) for w in line)))
                continue
            for j, w in enumerate(line):  # palavra ativa destacada (estilo reels)
                s = line[0]["s"] if j == 0 else w["s"]
                e = line[j + 1]["s"] if j + 1 < len(line) else end
                txt = " ".join(("{\\c&H%s&}%s{\\r}" % (ass_color(hl)[4:], ass_text(x["w"], up))) if k == j
                               else ass_text(x["w"], up) for k, x in enumerate(line))
                ev.append((s, e, "Caption", txt))
    for o in overlays:
        ev.append((o["start"], o["end"], "Title",
                   ass_text(o["text"], title_style["uppercase"]).replace("\n", "\\N")))
    body = "\n".join(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},{st},,0,0,0,,{t}" for s, e, st, t in ev)
    return ("[Script Info]\nScriptType: v4.00+\nWrapStyle: 0\nScaledBorderAndShadow: yes\n"
            f"PlayResX: {W}\nPlayResY: {H}\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
            "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
            "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            f"{style_line('Caption', cap_style)}\n{style_line('Title', title_style)}\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
            f"{body}\n")


def srt(items):
    def ts(t):
        ms = int(round(t * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    return "\n".join(f"{i}\n{ts(x['s'])} --> {ts(x['e'])}\n{x['text']}\n" for i, x in enumerate(items, 1))


# ---------------------------------------------------------------- render

def reframe_filter(i, mode, W, H, fx, fy):
    if mode == "fill":
        return f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}:(iw-ow)*{fx}:(ih-oh)*{fy}"
    if mode == "fit":
        return f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black"
    if mode == "blur":
        return (f"split[a{i}][b{i}];[a{i}]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"boxblur=24:2[bg{i}];[b{i}]scale={W}:{H}:force_original_aspect_ratio=decrease[fg{i}];"
                f"[bg{i}][fg{i}]overlay=(W-w)/2:(H-h)/2")
    die(f"reframe inválido: {mode} (use fill | fit | blur)")


def render(edl_path, preview=False):
    edl_path = Path(edl_path).resolve()
    base = edl_path.parent
    edl = json.loads(edl_path.read_text())
    src = rel(base, edl["source"])
    dest = rel(base, edl["output"])
    dest.parent.mkdir(parents=True, exist_ok=True)
    info = probe(src)
    lens = edl.get("lens", "reels")
    if lens not in LENS:
        die("lens deve ser 'reels' ou 'long'")
    W, H = edl.get("width") or LENS[lens][0], edl.get("height") or LENS[lens][1]
    fps = edl.get("fps", 30)
    mode = edl.get("reframe", "fill" if lens == "reels" else "fit")
    segs = edl.get("segments") or [{"start": 0, "end": info["duration"]}]
    for sg in segs:
        if not (0 <= sg["start"] < sg["end"] <= info["duration"] + 0.05):
            die(f"segmento fora do vídeo ({info['duration']}s): {sg}")
        sg["end"] = min(sg["end"], info["duration"])

    sw, sh = info["width"] // 2 * 2, info["height"] // 2 * 2
    g, pairs = [], []
    for i, sg in enumerate(segs):
        s, e, d = sg["start"], sg["end"], sg["end"] - sg["start"]
        z, fx, fy = sg.get("zoom", 1), sg.get("focus_x", 0.5), sg.get("focus_y", 0.5)
        v = f"[0:v]trim=start={s}:end={e},setpts=PTS-STARTPTS,scale={sw}:{sh}"
        if z != 1:  # punch-in
            v += f",crop=iw/{z}:ih/{z}:(iw-ow)*{fx}:(ih-oh)*{fy},scale={sw}:{sh}"
        g.append(f"{v},{reframe_filter(i, mode, W, H, fx, fy)},setsar=1,fps={fps},format=yuv420p[v{i}]")
        fade = min(0.02, d / 4)
        if info["has_audio"]:  # micro-fade evita estalo nos jump cuts
            g.append(f"[0:a]atrim=start={s}:end={e},asetpts=PTS-STARTPTS,aresample=48000,"
                     f"aformat=channel_layouts=stereo,afade=t=in:d={fade},afade=t=out:st={d - fade}:d={fade}[a{i}]")
        else:
            g.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={d}[a{i}]")
        pairs.append(f"[v{i}][a{i}]")
    g.append(f"{''.join(pairs)}concat=n={len(segs)}:v=1:a=1[vc][ac]")

    cap = edl.get("captions") or {}
    overlays = edl.get("overlays", [])
    words = []
    if cap.get("transcript"):
        tr = json.loads(rel(base, cap["transcript"]).read_text())
        words = remap_words(tr["words"], segs)
    total = sum(sg["end"] - sg["start"] for sg in segs)
    result = {"output": str(dest), "lens": lens, "size": f"{W}x{H}", "duration": round(total, 2),
              "segments": len(segs)}
    if words:
        srt_path = dest.with_suffix(".srt")
        lines = chunk(words, CAPTION_DEFAULTS["long"]["words_per_line"])
        srt_path.write_text(srt([{"s": l[0]["s"], "e": l[-1]["e"], "text": " ".join(w["w"] for w in l)}
                                 for l in lines]))
        result["srt"] = str(srt_path)

    tmp = Path(tempfile.mkdtemp(prefix="oslo_"))  # caminho sem espaços/colchetes p/ o filtro ass
    vlabel = "[vc]"
    burn = words and cap.get("burn", True)
    if burn or overlays:
        cap_style = {**CAPTION_DEFAULTS[lens], **cap.get("style", {})}
        title_style = {**TITLE_DEFAULTS, **edl.get("overlay_style", {})}
        ass = build_ass(W, H, words if burn else [], cap_style, overlays, title_style)
        (tmp / "c.ass").write_text(ass)
        shutil.copy(tmp / "c.ass", dest.with_suffix(".ass"))
        fonts = ""
        if edl.get("fonts_dir"):
            os.symlink(rel(base, edl["fonts_dir"]), tmp / "fonts")
            fonts = ":fontsdir=fonts"
        g.append(f"[vc]ass=c.ass{fonts}[vo]")
        vlabel = "[vo]"
        result["ass"] = str(dest.with_suffix(".ass"))

    inputs = ["-i", str(src)]
    alabel = "[an]"
    g.append(f"[ac]loudnorm=I={edl.get('lufs', -14)}:TP=-1.5:LRA=11,aresample=48000[an]")
    music = edl.get("music")
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(rel(base, music["file"]))]
        g.append(f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume={music.get('volume', 0.12)},"
                 f"afade=t=out:st={max(total - 1.5, 0)}:d=1.5[m]")
        if music.get("duck", True):
            g.append("[an]asplit[an1][an2];[m][an2]sidechaincompress=threshold=0.04:ratio=8:attack=20:release=400[md];"
                     "[an1][md]amix=inputs=2:duration=first:normalize=0[amix]")
        else:
            g.append("[an][m]amix=inputs=2:duration=first:normalize=0[amix]")
        alabel = "[amix]"

    enc = ["-preset", "ultrafast", "-crf", "30"] if preview else ["-preset", "medium", "-crf", "18"]
    cmd = [FFMPEG, "-y", "-v", "error", *inputs, "-filter_complex", ";".join(g), "-map", vlabel,
           "-map", alabel, "-t", str(total), "-c:v", "libx264", *enc, "-r", str(fps), "-c:a", "aac",
           "-b:a", "192k", "-movflags", "+faststart", str(dest)]
    try:
        run(cmd, cwd=tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return result


# ---------------------------------------------------------------- setup / config / backup

def drive_candidates():
    """Pastas do Google Drive para desktop encontradas nesta máquina."""
    h = Path.home()
    found = [d for d in h.glob("Library/CloudStorage/GoogleDrive-*/*") if d.name in ("Meu Drive", "My Drive")]
    found += [d for d in (h / "Google Drive", h / "Meu Drive", h / "My Drive") if d.is_dir()]
    if os.name == "nt":
        found += [Path(f"{l}:/{n}") for l in "DEFGHIJ" for n in ("Meu Drive", "My Drive") if Path(f"{l}:/{n}").is_dir()]
    return [str(d) for d in found]


def save_config(cfg):
    CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2))


def setup(empresa=None, home=None, backup=None):
    cfg = load_config()
    for k, v in (("empresa", empresa), ("home", home), ("backup", backup)):
        if v is not None:
            cfg[k] = str(Path(v).expanduser()) if k in ("home", "backup") and v else v
    for k in ("home", "backup"):
        if cfg[k]:
            Path(cfg[k]).mkdir(parents=True, exist_ok=True)
    save_config(cfg)
    return {**cfg, "agents": agents_view(cfg), "config": str(CONFIG), "drive_encontrado": drive_candidates(),
            "pendente": [k for k in ("empresa", "home", "backup") if not cfg[k]]}


def set_agent(key, value, agent="todos"):
    """config model|effort <valor> [--agent X]; esforço 'padrao' volta ao padrão do modelo."""
    cfg = load_config()
    names = list(AGENTS) if agent == "todos" else [agent]
    if agent != "todos" and agent not in AGENTS:
        die(f"agent inválido: {agent} (use {' | '.join(AGENTS)} | todos)")
    if key == "model" and value not in MODELS:
        die(f"modelo inválido: {value} (use {' | '.join(MODELS)})")
    if key == "effort":
        value = None if value == "padrao" else value
        if value is not None and value not in EFFORTS:
            die(f"esforço inválido: {value} (use {' | '.join(EFFORTS)} | padrao)")
    for n in names:
        cfg["agents"][n][key] = value
    save_config(cfg)
    return {"agents": agents_view(cfg)}


def backup(brand=None):
    """Copia para a pasta de backup (Google Drive) tudo o que é novo ou mudou. Nunca apaga nada no destino."""
    cfg = load_config()
    if not cfg["backup"]:
        die("backup não configurado: rode `oslo_video.py setup --backup <pasta do Google Drive>`")
    src = HOME / "brands" / brand if brand else HOME / "brands"
    if not src.exists():
        die(f"nada para copiar em {src}")
    dst_root = Path(cfg["backup"]) / "brands" / (brand or "")
    copied = skipped = 0
    for f in src.rglob("*"):
        if not f.is_file() or f.name.startswith("."):
            continue
        d = dst_root / f.relative_to(src)
        if d.exists() and d.stat().st_mtime >= f.stat().st_mtime and d.stat().st_size == f.stat().st_size:
            skipped += 1
            continue
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, d)
        copied += 1
    return {"de": str(src), "para": str(dst_root), "copiados": copied, "ja_estavam": skipped}


# ---------------------------------------------------------------- brands

def slugify(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def init_brand(name):
    slug = slugify(name)
    root = HOME / "brands" / slug
    if (root / "codigo-de-edicao.md").exists():
        die(f"brand já existe: {root}")
    for sub in ("referencias", "assets/fonts", "assets/musicas", "assets/logos", "projetos"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    code = TEMPLATE.read_text().replace("{{BRAND}}", name).replace("{{SLUG}}", slug).replace(
        "{{DATA}}", date.today().isoformat())
    (root / "codigo-de-edicao.md").write_text(code)
    (root / "briefing.md").write_text(f"# Briefing — {name}\n\n")
    (root / "referencias" / "links.md").write_text(f"# Referências — {name}\n\n")
    return {"brand": name, "slug": slug, "path": str(root)}


def brands():
    root = HOME / "brands"
    res = []
    for d in sorted(root.glob("*/codigo-de-edicao.md")) if root.exists() else []:
        txt = d.read_text()
        m = re.search(r"^status:\s*(\S+)", txt, re.M)
        v = re.search(r"^versao:\s*(\S+)", txt, re.M)
        res.append({"slug": d.parent.name, "status": m and m.group(1), "versao": v and v.group(1),
                    "path": str(d.parent)})
    return {"home": str(HOME), "brands": res}


def _has(mod):
    import importlib.util
    return importlib.util.find_spec(mod) is not None


def check():
    ff = FFMPEG if Path(FFMPEG).exists() else shutil.which(FFMPEG)
    libass = ff and " ass " in subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True,
                                             text=True).stdout
    return {"ffmpeg": ff, "ffprobe": FFPROBE, "libass": bool(libass),
            "faster_whisper": _has("faster_whisper"), "pycapcut": _has("pycapcut"), "home": str(HOME),
            "engine": str(Path(__file__).resolve()), "config": str(CONFIG) if CONFIG.exists() else None,
            "setup_feito": CONFIG.exists() and not setup_pending(), "ok": bool(ff and libass)}


def setup_pending():
    cfg = load_config()
    return [k for k in ("empresa", "backup") if not cfg[k]]


def main():
    p = argparse.ArgumentParser(prog="oslo_video", description="OSLO Video Engine")
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("check")
    sp.add_parser("brands")
    a = sp.add_parser("init-brand"); a.add_argument("name")
    a = sp.add_parser("probe"); a.add_argument("video")
    a = sp.add_parser("silences"); a.add_argument("video"); a.add_argument("--db", type=float, default=-35); a.add_argument("--min", type=float, default=0.4)
    a = sp.add_parser("scenes"); a.add_argument("video"); a.add_argument("--thr", type=float, default=0.3)
    a = sp.add_parser("contact"); a.add_argument("video"); a.add_argument("-o", required=True); a.add_argument("-n", type=int, default=20)
    a = sp.add_parser("frames"); a.add_argument("video"); a.add_argument("--at", required=True, help="ex: 1.5,10,42"); a.add_argument("-o", required=True)
    a = sp.add_parser("transcribe"); a.add_argument("video"); a.add_argument("-o", required=True); a.add_argument("--model", default="small"); a.add_argument("--lang")
    a = sp.add_parser("render"); a.add_argument("edl", nargs="+"); a.add_argument("--preview", action="store_true")
    a = sp.add_parser("capcut", help="EDL -> projeto nativo do CapCut")
    a.add_argument("edl", nargs="+"); a.add_argument("--name"); a.add_argument("--drafts"); a.add_argument("--dry-run", action="store_true")
    a = sp.add_parser("setup", help="configura empresa, pasta das brands, backup no Google Drive e modelo")
    a.add_argument("--empresa"); a.add_argument("--home"); a.add_argument("--backup")
    a = sp.add_parser("config", help="mostra a configuração; `config model sonnet --agent cortes` troca o modelo")
    a.add_argument("key", nargs="?", choices=["model", "effort"]); a.add_argument("value", nargs="?")
    a.add_argument("--agent", default="todos", help=f"{' | '.join(AGENTS)} | todos")
    a = sp.add_parser("backup", help="copia o que é novo para a pasta de backup"); a.add_argument("--brand")
    a = sp.add_parser("music", help="trilhas: search | add | list | group | pick | approve")
    msp = a.add_subparsers(dest="mcmd", required=True)
    m = msp.add_parser("search"); m.add_argument("query"); m.add_argument("--license", default="cc0,by")
    m.add_argument("-n", type=int, default=10); m.add_argument("--min", type=float); m.add_argument("--max", type=float)
    m = msp.add_parser("add"); m.add_argument("brand"); m.add_argument("src", help="id do Openverse, URL ou arquivo local")
    for o in ("--title", "--artist", "--license", "--fonte", "--link", "--attribution", "--grupo", "--tags"):
        m.add_argument(o)
    m = msp.add_parser("list"); m.add_argument("brand"); m.add_argument("--grupo")
    m = msp.add_parser("group"); m.add_argument("brand"); m.add_argument("id"); m.add_argument("grupo")
    m.add_argument("--remove", action="store_true")
    m = msp.add_parser("pick"); m.add_argument("brand"); m.add_argument("--grupo"); m.add_argument("--min", type=float)
    m = msp.add_parser("approve"); m.add_argument("brand"); m.add_argument("id"); m.add_argument("--reject", action="store_true")
    x = p.parse_args()
    if x.cmd == "check": out(check())
    elif x.cmd == "setup": out(setup(x.empresa, x.home, x.backup))
    elif x.cmd == "config":
        if x.key and not x.value: die("informe o valor, ex.: config model sonnet --agent cortes")
        cfg = load_config()
        out(set_agent(x.key, x.value, x.agent) if x.key else
            {**cfg, "agents": agents_view(cfg), "config": str(CONFIG), "home_efetivo": str(HOME)})
    elif x.cmd == "backup": out(backup(x.brand))
    elif x.cmd == "music":
        import musica
        out(musica.cli(x, HOME))
    elif x.cmd == "brands": out(brands())
    elif x.cmd == "init-brand": out(init_brand(x.name))
    elif x.cmd == "probe": out(probe(x.video))
    elif x.cmd == "silences": out(silences(x.video, x.db, x.min))
    elif x.cmd == "scenes": out(scenes(x.video, x.thr))
    elif x.cmd == "contact": out(contact(x.video, x.o, x.n))
    elif x.cmd == "frames": out(frames(x.video, [float(t) for t in x.at.split(",")], x.o))
    elif x.cmd == "transcribe": out(transcribe(x.video, x.o, x.model, x.lang))
    elif x.cmd == "render": out([render(e, x.preview) for e in x.edl])
    elif x.cmd == "capcut":
        import capcut
        out([capcut.export(e, x.name if len(x.edl) == 1 else None, x.drafts, x.dry_run) for e in x.edl])


if __name__ == "__main__":
    main()
