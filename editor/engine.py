"""Motor de render: ffmpeg, com legenda, reenquadramento, zoom animado, logo e capa."""
import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import imageio_ffmpeg

W, H, FPS = 1080, 1920, 30
END = 2.0  # segundos da tela final
FONTS = Path(__file__).parent / "fonts"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()  # vem no pacote, com libass e zimg; a variável IMAGEIO_FFMPEG_EXE troca por outro


class BadVideo(Exception):
    """Problema no arquivo enviado: a mensagem é mostrada para a pessoa."""


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode == 75:  # transcribe.NO_MODEL
        print(r.stderr[-1000:])
        raise BadVideo("O download do modelo de transcrição não terminou. Confira a internet, espere alguns minutos e envie o pedido de novo. Ele continua de onde parou.")
    if r.returncode:
        raise RuntimeError(f"{cmd[0]} falhou: {r.stderr[-3000:]}")
    return r.stdout


def light(info):
    """4K: o quadro cai à metade, então dá para decodificar mais leve."""
    return ["-skip_loop_filter", "all"] if min(info["width"], info["height"]) > 1440 else []


def probe(path):
    """Lê o que o ffmpeg informa sobre o arquivo (o pacote do Python não traz o ffprobe)."""
    log = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path)], capture_output=True, encoding="utf-8", errors="replace").stderr
    streams = re.split(r"\n  Stream #", log)[1:]
    v = next((s for s in streams if re.match(r"[^\n]*: Video: ", s) and "(attached pic)" not in s.split("\n")[0]), "")
    size, dur = re.search(r", (\d{2,5})x(\d{2,5})\b", v), re.search(r"Duration: (\d+):(\d+):([\d.]+)", log)
    if not size or not dur:
        raise BadVideo("Não conseguimos ler este arquivo como vídeo. Exporte em MP4 ou MOV e envie de novo.")
    w, h = int(size[1]), int(size[2])
    if re.search(r"rotation of -?(90|270)\.", v):  # celular em pé: o ffmpeg gira sozinho no decode
        w, h = h, w
    return {"duration": round(int(dur[1]) * 3600 + int(dur[2]) * 60 + float(dur[3]), 3), "width": w, "height": h,
            "hdr": bool(re.search("arib-std-b67|smpte2084", v.split("\n")[0])), "has_audio": any(re.match(r"[^\n]*: Audio: ", s) for s in streams)}


# ---------------------------------------------------------------- legendas

def remap_words(words, segments):
    """Leva as palavras do tempo do vídeo-fonte para a linha do tempo do vídeo editado."""
    res, offset = [], 0.0
    for sg in segments:
        s, e = sg["start"], sg["end"]
        for w in words:
            if s <= (w["s"] + w["e"]) / 2 < e:
                res.append({"w": w["w"], "s": round(max(w["s"], s) - s + offset, 3),
                            "e": round(min(w["e"], e) - s + offset, 3)})
        offset += e - s
    return res


def chunk(words, per_line, max_gap=0.6):
    lines, cur = [], []
    for w in words:
        if cur and (len(cur) >= per_line or w["s"] - cur[-1]["e"] > max_gap or cur[-1]["w"][-1:] in ".?!"):
            lines.append(cur)
            cur = []
        cur.append(w)
    return lines + ([cur] if cur else [])


def ass_time(t):
    cs = max(round(t * 100), 0)
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def ass_color(hex_):
    h = hex_.lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def ass_text(s, upper=False):
    # emoji não existe nas fontes de legenda e viraria um quadrado
    s = "".join(c for c in s if ord(c) < 0x2190).replace("\\", "").replace("{", "(").replace("}", ")")
    s = " ".join(s.split())
    return s.upper() if upper else s


def build_ass(words, cap, overlays):
    ev, up, hl = [], cap["uppercase"], ass_color(cap["highlight"])[4:]
    lines = chunk(words, cap["words_per_line"]) if cap["enabled"] else []
    for i, line in enumerate(lines):
        end = line[-1]["e"]
        if i + 1 < len(lines) and lines[i + 1][0]["s"] - end < 0.3:  # evita piscar entre linhas
            end = lines[i + 1][0]["s"]
        for j, w in enumerate(line):  # palavra falada em destaque
            s = line[0]["s"] if j == 0 else w["s"]
            e = line[j + 1]["s"] if j + 1 < len(line) else end
            txt = " ".join("{\\c&H%s&}%s{\\r}" % (hl, ass_text(x["w"], up)) if k == j else ass_text(x["w"], up)
                           for k, x in enumerate(line))
            ev.append((s, e, "Caption", txt))
    ev += [(o["start"], o["end"], "Title", "{\\fad(150,150)}" + ass_text(o["text"])) for o in overlays]
    body = "\n".join(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},{st},,0,0,0,,{t}" for s, e, st, t in ev if e > s)
    style = "Style: {},{},{},{c},{c},{o},{o},-1,0,0,0,100,100,0,0,{},{},0,{},90,90,{},1"
    return ("[Script Info]\nScriptType: v4.00+\nWrapStyle: 0\nScaledBorderAndShadow: yes\n"
            f"PlayResX: {W}\nPlayResY: {H}\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
            "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
            "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            # 420px do rodapé: acima dos botões e da descrição do Instagram
            + style.format("Caption", cap["font"], cap["size"], 1, 6, 2, 420, c=ass_color(cap["color"]), o="&H00000000")
            # título na altura do peito: no topo cobriria o rosto em close
            + "\n" + style.format("Title", cap["font"], 72, 3, 18, 2, 690, c=ass_color(cap["title_color"]),
                                  o=ass_color(cap["box"]))
            + "\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n" + body + "\n")


# ---------------------------------------------------------------- render

def window(info, x, y, h):
    """Recorte 9:16 do quadro original com o rosto no centro e no terço de cima. Aproxima quando o rosto está pequeno."""
    sw, sh = info["width"], info["height"]
    full = min(sh, sw * H / W)
    ch = full / min(max(0.22 * full / (h * sh), 1), max(min(sh / 864, 1.5), 1)) if h else full
    cw = ch * W / H
    clamp = lambda v, top: min(max(v, 0), top)
    return cw, ch, clamp(x * sw - cw / 2, sw - cw), clamp(y * sh - 0.38 * ch, sh - ch)


def shots(sg, camera):
    """Divide o trecho do plano nas trocas de câmera. focus_x diferente de 0.5 é ordem da pessoa e vale mais que a câmera automática."""
    n = round((sg["end"] - sg["start"]) * FPS)
    cuts = [] if sg["focus_x"] != 0.5 else [c for c in camera if c["e"] > sg["start"] and c["s"] < sg["end"]]
    out, f = [], 0
    for i, c in enumerate(cuts):
        to = n if i + 1 == len(cuts) else min(max(round((c["e"] - sg["start"]) * FPS), 0), n)
        if to - f < 6 and out:  # sobra curta demais fica com a câmera anterior
            out[-1]["frames"] += to - f
        elif to - f >= 6 or i + 1 == len(cuts):
            out.append({"at": f, "frames": to - f, "cam": c})
        else:
            continue
        f = to
    return out or [{"at": 0, "frames": n, "cam": {"x0": None}}]


def zoom_filter(sg, frames, at, fx, fy):
    """Zoom contínuo com precisão de subpixel (zoompan e crop tremem em zoom lento)."""
    z0, z1 = sg["zoom_from"], sg["zoom_to"]
    if z0 == z1 == 1:
        return None
    p = f"min((on+{at})/{max(frames - 1, 1)},1)"
    z = f"({z0}+({z1}-{z0})*{p}*{p}*(3-2*{p}))"
    l, r = f"W*{fx}*(1-1/{z})", f"W*({fx}+(1-{fx})/{z})"
    t, b = f"H*{fy}*(1-1/{z})", f"H*({fy}+(1-{fy})/{z})"
    return (f"perspective=x0='{l}':y0='{t}':x1='{r}':y1='{t}':x2='{l}':y2='{b}':x3='{r}':y3='{b}'"
            ":interpolation=linear:sense=source:eval=frame")


def picture(info, crop):
    """Recorte, escala e cor: o mesmo caminho para o vídeo e para a capa."""
    vf = [crop, f"scale={W}:{H}:flags={'bilinear' if light(info) else 'lanczos'}"]
    if info["hdr"]:  # iPhone grava em HDR; sem isto o vídeo sai lavado
        vf += ["zscale=t=linear:npl=203", "format=gbrpf32le", "zscale=p=bt709", "tonemap=hable:desat=0", "zscale=t=bt709:m=bt709:r=tv"]
    return [*vf, "format=yuv420p"]


def render_part(src, info, sg, shot, dest, last):
    n, total = shot["frames"], round((sg["end"] - sg["start"]) * FPS)
    d, start, c = n / FPS, sg["start"] + shot["at"] / FPS, shot["cam"]
    x0, x1, y, h = (sg["focus_x"], sg["focus_x"], sg["focus_y"], 0) if c["x0"] is None else (c["x0"], c["x1"], c["y"], c["h"])
    if x0 != x1:  # parte de um movimento: posição certa no começo e no fim deste pedaço
        at = lambda t: x0 + (x1 - x0) * min(max((t - c["s"]) / (c["e"] - c["s"]), 0), 1)
        x0, x1 = at(start), at(start + d)
    cw, ch, a, top = window(info, x0, y, h)
    b = window(info, x1, y, h)[2]
    inside = lambda v: round(min(max(v, 0.25), 0.75), 3)
    fx, fy = inside((x0 * info["width"] - a) / cw), inside((y * info["height"] - top) / ch)
    move = f"{a:.1f}" if abs(b - a) < 1 else f"{a:.1f}+({b - a:.1f})*min(t/{d:.3f},1)"
    vf = [f"fps={FPS}", "tpad=stop_mode=clone:stop_duration=1", *picture(info, f"crop={int(cw)}:{int(ch)}:'{move}':{top:.1f}"),
          *[z for z in [zoom_filter(sg, total, shot["at"], fx, fy)] if z], *([f"fade=t=out:st={max(d - .5, 0)}:d=0.5"] if last else []),
          "setsar=1", "format=yuv420p"]
    fade = 0.4 if last and d > 1 else min(0.02, d / 4)  # micro-fade evita estalo no corte
    head = f"afade=t=in:d={min(0.02, d / 4)}," if shot["at"] == 0 else ""
    tail = f"afade=t=out:st={d - fade}:d={fade}" if last or shot["at"] + n >= total else "anull"
    audio = (f"[0:a:0]aresample=48000:async=1,aformat=channel_layouts=stereo,apad,atrim=end={d},{head}{tail}[a]"
             if info["has_audio"] else f"anullsrc=r=48000:cl=stereo,atrim=end={d}[a]")
    run([FFMPEG, "-y", "-v", "error", *light(info), "-threads", "2", "-ss", str(start), "-t", str(d + 0.2), "-i", str(src),
         "-filter_complex", f"[0:v:0]{','.join(vf)}[v];{audio}", "-map", "[v]", "-map", "[a]", "-frames:v", str(n),
         "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-c:a", "pcm_s16le", str(dest)])


def rgb(hex_):
    return "0x" + hex_.lstrip("#")


def ending(logo, box, dest):
    """Tela final com o logo."""
    run([FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i", f"color={rgb(box)}:s={W}x{H}:r={FPS}:d={END}", "-loop", "1", "-r", str(FPS), "-i", str(logo),
         "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-filter_complex",
         f"[1:v]scale=560:560:force_original_aspect_ratio=decrease,format=rgba[l];[0:v][l]overlay=(W-w)/2:(H-h)/2,fade=t=in:d=0.3,setsar=1,format=yuv420p[v]",
         "-map", "[v]", "-map", "2:a", "-t", str(END), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-c:a", "pcm_s16le", str(dest)])


def cover(src, info, plan, stills, dest, tmp):
    """Capa: o melhor quadro de quem fala entre os trechos usados, com o tema em destaque."""
    tmp, cap, segs = Path(tmp), plan["caption"], plan["segments"]
    best = next((s for s in stills if any(g["start"] <= s["t"] < g["end"] for g in segs)), None)
    best = best or {"t": segs[0]["start"] + (segs[0]["end"] - segs[0]["start"]) / 2, "x": 0.5, "y": 0.4, "h": 0}
    cw, ch, x, y = window(info, best["x"], best["y"], best["h"])
    hl, up, words = ass_color(cap["highlight"])[4:], cap["uppercase"], []
    for i, bit in enumerate(plan["cover"].split("*")):
        if t := ass_text(bit, up):
            words.append("{\\c&H%s&}%s{\\r}" % (hl, t) if i % 2 else t)
    text = " ".join(words)
    size = 150 if len(plan["cover"]) <= 24 else 120
    (tmp / "cover.ass").write_text(build_ass([], {**cap, "enabled": False}, []) + (f"Dialogue: 0,0:00:00.00,0:01:00.00,Cover,,0,0,0,,{text}\n" if text else ""), encoding="utf-8")
    fonts(tmp)
    s = (tmp / "cover.ass").read_text(encoding="utf-8").replace("\n\n[Events]", f"\nStyle: Cover,{cap['font']},{size},{ass_color(cap['color'])},{ass_color(cap['color'])},&H00000000,&H00000000,"
                                                "-1,0,0,0,100,100,0,0,1,7,0,2,90,90,430,1\n\n[Events]", 1)
    (tmp / "cover.ass").write_text(s, encoding="utf-8")
    shade = "geq=lum='lum(X,Y)*(1-0.6*clip((Y-880)/700,0,1))':cb='cb(X,Y)':cr='cr(X,Y)'"
    run([FFMPEG, "-y", "-v", "error", "-ss", str(best["t"]), "-i", str(src), "-frames:v", "1", "-vf",
         ",".join([*picture(info, f"crop={int(cw)}:{int(ch)}:{x:.1f}:{y:.1f}"), shade, "setpts=0", "ass=cover.ass:fontsdir=fonts"]),
         "-q:v", "3", str(Path(dest).resolve())], cwd=tmp)


def fonts(tmp):
    if not (tmp / "fonts").exists():
        shutil.copytree(FONTS, tmp / "fonts")  # cópia: no Windows, atalho pede permissão de administrador


def render(src, info, plan, words, dest, tmp, logo=None, music=None, camera=()):
    """plan já normalizado por plan.normalize. Devolve a duração final em segundos."""
    tmp, segs = Path(tmp), plan["segments"]
    parts = [(sg, sh) for sg in segs for sh in shots(sg, camera)]
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda x: render_part(src, info, *x[1], tmp / f"p{x[0]}.mkv", plan["ending"] and x[0] == len(parts) - 1), enumerate(parts)))
    main = total = sum(sg["end"] - sg["start"] for sg in segs)
    names = [f"p{i}.mkv" for i in range(len(parts))]
    if plan["ending"] and logo:
        ending(logo, plan["caption"]["box"], tmp / "pend.mkv")
        names, total = [*names, "pend.mkv"], main + END
    (tmp / "list.txt").write_text("".join(f"file {n}\n" for n in names))
    (tmp / "c.ass").write_text(build_ass(remap_words(words, segs), plan["caption"], plan["overlays"]), encoding="utf-8")
    fonts(tmp)

    inputs = ["-f", "concat", "-i", "list.txt"]
    g, v, a = ["[0:v]ass=c.ass:fontsdir=fonts[v]", "[0:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[n]"], "[v]", "[n]"
    idx = 1
    if logo and plan["logo"]:
        inputs += ["-i", str(logo)]
        g.append(f"[{idx}:v]scale=200:140:force_original_aspect_ratio=decrease,format=rgba[l];[v][l]overlay=W-w-60:120:enable='lt(t,{main - (0.5 if plan['ending'] else 0)})'[vl]")
        v, idx = "[vl]", idx + 1
    if music and plan["music"]["enabled"]:
        inputs += ["-stream_loop", "-1", "-i", str(music)]
        g.append(f"[{idx}:a:0]aresample=48000,aformat=channel_layouts=stereo,volume={plan['music']['volume']},"
                 f"afade=t=out:st={max(total - 1.5, 0)}:d=1.5[m];[n]asplit[n1][n2];"  # a voz abaixa a música
                 "[m][n2]sidechaincompress=threshold=0.04:ratio=8:attack=20:release=400[d];"
                 "[n1][d]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.9[mx]")
        a = "[mx]"
    run([FFMPEG, "-y", "-v", "error", *inputs, "-filter_complex", ";".join(g), "-map", v, "-map", a, "-t", str(total),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(Path(dest).resolve())], cwd=tmp)
    for f in tmp.glob("p*.mkv"):
        f.unlink()
    return round(total, 2)
