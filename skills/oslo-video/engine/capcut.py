"""Backend CapCut: transforma a mesma EDL do engine num projeto (rascunho) nativo do CapCut.

CapCut não tem API pública de edição. O caminho que funciona é escrever o rascunho do projeto
(draft) na pasta de rascunhos do CapCut, via pycapcut (open-source, não oficial). O projeto abre no
CapCut com cortes, reenquadramento, legendas editáveis, títulos e música já na timeline.
Exportar continua sendo um clique no CapCut (manual ou via computer-use do Claude).

Instalação: pip install pycapcut==0.0.4   (versão fixada: a 0.1.0 muda a API de trilhas)
"""
import json
import os
import sys
from pathlib import Path

def drafts_dir():
    if os.environ.get("OSLO_CAPCUT_DRAFTS"):
        return Path(os.environ["OSLO_CAPCUT_DRAFTS"]).expanduser()
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA", "")) / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft"
    return Path.home() / "Movies" / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft"


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def text_y(style, H):
    """Posição vertical do texto em unidades do CapCut (-1 base, 0 centro, 1 topo)."""
    m = 2 * style["margin_v"] / H
    return {"bottom": -1 + m, "middle": 0.0, "top": 1 - m}[style["position"]]


def plan(edl, info, words, cap_style, title_style, music_duration=None):
    """EDL -> lista de operações neutras (testável sem pycapcut instalado)."""
    W, H = edl["width"], edl["height"]
    mode = edl.get("reframe", "fill" if edl["lens"] == "reels" else "fit")
    sw, sh = info["width"], info["height"]
    fit = min(W / sw, H / sh)
    cover = max(W / sw, H / sh) / fit  # quanto ampliar o "fit" padrão do CapCut para preencher a tela
    ops, t = [], 0.0
    for sg in edl["segments"]:
        d = sg["end"] - sg["start"]
        z = sg.get("zoom", 1) * (cover if mode == "fill" else 1)
        fx, fy = sg.get("focus_x", 0.5), sg.get("focus_y", 0.5)
        over_x, over_y = max(sw * fit * z / W - 1, 0), max(sh * fit * z / H - 1, 0)
        # shortcut: foco aproximado (unidade = meia tela); conferir no CapCut se o enquadramento for crítico
        ops.append({"op": "video", "src": sg["start"], "at": round(t, 3), "dur": round(d, 3),
                    "scale": round(z, 4), "x": round((0.5 - fx) * 2 * over_x, 4),
                    "y": round((fy - 0.5) * 2 * over_y, 4), "blur_bg": mode == "blur"})
        t += d
    total = round(t, 3)
    if words:
        from oslo_video import chunk
        lines = chunk(words, cap_style["words_per_line"])
        for i, line in enumerate(lines):
            end = line[-1]["e"]
            nxt = lines[i + 1][0]["s"] if i + 1 < len(lines) else None
            if nxt is not None and nxt - end < 0.3:
                end = nxt
            txt = " ".join(w["w"] for w in line)
            ops.append({"op": "caption", "text": txt.upper() if cap_style["uppercase"] else txt,
                        "at": line[0]["s"], "end": min(end, total)})
    for i, o in enumerate(edl.get("overlays", [])):
        ops.append({"op": "title", "track": f"titulo_{i}", "text": o["text"], "at": o["start"], "end": min(o["end"], total)})
    if edl.get("music") and music_duration:
        m, pos = edl["music"], 0.0
        while pos < total - 0.01:  # música em loop até o fim do vídeo
            d = min(music_duration, total - pos)
            ops.append({"op": "music", "at": round(pos, 3), "dur": round(d, 3), "volume": m.get("volume", 0.12)})
            pos += d
    return {"width": W, "height": H, "fps": edl.get("fps", 30), "duration": total, "ops": ops,
            "caption_y": text_y(cap_style, H), "title_y": text_y(title_style, H)}


def write_draft(p, name, src, music, cap_style, title_style, folder=None):
    try:
        import pycapcut as cc
        from pycapcut import trange_seconds as tr
    except ImportError:
        sys.exit("ERRO: backend CapCut precisa de: pip install pycapcut==0.0.4")
    folder = Path(folder) if folder else drafts_dir()
    if not folder.exists():
        sys.exit(f"ERRO: pasta de rascunhos do CapCut não encontrada: {folder}\n"
                 "Abra o CapCut uma vez ou defina OSLO_CAPCUT_DRAFTS (CapCut > Configurações > Local dos rascunhos).")
    script = cc.DraftFolder(str(folder)).create_draft(name, p["width"], p["height"], p["fps"], allow_replace=True)
    script.add_track(cc.TrackType.video).add_track(cc.TrackType.text, "legendas")
    titles = sorted({o["track"] for o in p["ops"] if o["op"] == "title"})
    for i, tname in enumerate(titles):
        script.add_track(cc.TrackType.text, tname, relative_index=i + 1)
    if any(o["op"] == "music" for o in p["ops"]):
        script.add_track(cc.TrackType.audio, "musica")

    def text_seg(text, at, end, st, y, box=None):
        return cc.TextSegment(
            text, tr(at, end=end),
            style=cc.TextStyle(size=st.get("capcut_size", round(st["size"] / p["height"] * 100, 1)),
                               bold=bool(st.get("bold")), color=hex_rgb(st["color"]), align=1, auto_wrapping=True),
            border=cc.TextBorder(color=hex_rgb(st["outline_color"]), width=min(st["outline"] * 8, 100)) if st.get("outline") else None,
            background=cc.TextBackground(color=box) if box else None,
            clip_settings=cc.ClipSettings(transform_y=y))

    for o in p["ops"]:
        if o["op"] == "video":
            seg = cc.VideoSegment(str(src), tr(o["at"], duration=o["dur"]),
                                  source_timerange=tr(o["src"], duration=o["dur"]),
                                  clip_settings=cc.ClipSettings(scale_x=o["scale"], scale_y=o["scale"],
                                                                transform_x=o["x"], transform_y=o["y"]))
            if o["blur_bg"]:
                seg.add_background_filling("blur", 0.0625)
            script.add_segment(seg)
        elif o["op"] == "caption":
            script.add_segment(text_seg(o["text"], o["at"], o["end"], cap_style, p["caption_y"]), "legendas")
        elif o["op"] == "title":
            script.add_segment(text_seg(o["text"], o["at"], o["end"], title_style, p["title_y"],
                                        title_style.get("box")), o["track"])
        elif o["op"] == "music":
            script.add_segment(cc.AudioSegment(str(music), tr(o["at"], duration=o["dur"]),
                                               source_timerange=tr(0, duration=o["dur"]), volume=o["volume"]), "musica")
    script.save()
    return str(folder / name)


def export(edl_path, name=None, folder=None, dry_run=False):
    import oslo_video as ov
    edl_path = Path(edl_path).resolve()
    base = edl_path.parent
    edl = json.loads(edl_path.read_text())
    lens = edl.get("lens", "reels")
    src = ov.rel(base, edl["source"])
    info = ov.probe(src)
    edl["lens"] = lens
    edl["width"] = edl.get("width") or ov.LENS[lens][0]
    edl["height"] = edl.get("height") or ov.LENS[lens][1]
    edl["segments"] = edl.get("segments") or [{"start": 0, "end": info["duration"]}]
    cap = edl.get("captions") or {}
    words = []
    if cap.get("transcript") and cap.get("burn", True):
        words = ov.remap_words(json.loads(ov.rel(base, cap["transcript"]).read_text())["words"], edl["segments"])
    cap_style = {**ov.CAPTION_DEFAULTS[lens], **cap.get("style", {})}
    title_style = {**ov.TITLE_DEFAULTS, **edl.get("overlay_style", {})}
    music = ov.rel(base, edl["music"]["file"]) if edl.get("music") else None
    p = plan(edl, info, words, cap_style, title_style, ov.probe_audio_duration(music) if music else None)
    name = name or Path(edl["output"]).stem
    if dry_run:
        return {"draft": name, **p}
    path = write_draft(p, name, src, music, cap_style, title_style, folder)
    return {"draft": name, "path": path, "duration": p["duration"],
            "next": "Abra o CapCut > Projetos > '%s' (reinicie o CapCut se não aparecer) e exporte." % name}
