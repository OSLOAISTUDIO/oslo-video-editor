"""Onde está quem fala. Acha os rostos (YuNet), compara a boca de cada um com o som (Light-ASD) e devolve a câmera:
trechos {s, e, x0, x1, y, h, low, high} em frações do quadro (y e h do rosto; low é o queixo mais baixo e high a testa mais alta). Processo próprio, como transcribe.py.
Uso: python faces.py video inicio fim < palavras.json"""
import json
import subprocess
import sys
from pathlib import Path

import engine

FPS, SKIP = 25, 3  # o modelo de fala usa 25 quadros por segundo; os rostos são procurados a cada 3
PEOPLE = 4  # rostos acompanhados por plano: os maiores
MIN_TURN = 1.0  # fala mais curta que isto não troca a câmera


def phrases(words, start, end):
    out = []
    for w in words:
        if w["e"] <= start or w["s"] >= end:
            continue
        if out and w["s"] - out[-1][1] < 0.35 and not out[-1][2]:
            out[-1][1] = w["e"]
        else:
            out.append([max(w["s"], start), w["e"], False])
        out[-1][2] = w["w"][-1:] in ".?!"
    return [(s, min(e, end)) for s, e, _ in out]


def size(track):
    return median([p[3] for p in track])


def foreground(tracks):
    """Tira de cena quem está ao fundo (plateia, pôster): rosto com menos da metade do maior."""
    big = max(map(size, tracks), default=0)
    return [t for t in tracks if size(t) >= 0.5 * big]


def direct(shots, words):
    """shots: [{s, e, tracks: [[(t, x, y, h, fala)]]}] -> câmera. Uma pessoa por vez."""
    cam = []
    for shot in shots:
        s, e = shot["s"], shot["e"]
        tracks = foreground([t for t in shot["tracks"] if len(t) >= 0.4 * (e - s) * FPS])
        if not tracks:
            seen = [p for t in foreground(shot["tracks"]) for p in t]  # visto só em parte do plano: a câmera não segue, mas a legenda desvia
            cam.append({"s": s, "e": e, "x0": None, **(reach(seen) if seen else {})})
            continue
        def speaks(t, a, b):
            m = [p[4] for p in t if a <= p[0] < b]
            return sum(m) / len(m) if m else -9
        talk = phrases(words, s, e)
        turns, now = [], None
        for a, b in talk:
            best = max(tracks, key=lambda t: speaks(t, a, b))
            if now is None:
                now = best
                turns.append([s, now])
            elif best is not now and b - a >= MIN_TURN and speaks(best, a, b) > max(speaks(now, a, b) + 0.5, -0.5):
                now = best
                turns.append([a, now])
        turns = turns or [[s, max(tracks, key=size)]]
        for i, (a, t) in enumerate(turns):
            cam += follow(t, a, turns[i + 1][0] if i + 1 < len(turns) else e)
    return cam


def median(v):
    return sorted(v)[len(v) // 2]


def reach(pts):
    """Até onde o rosto desce e sobe, sem contar os 5% de leituras mais extremas."""
    low, high = sorted(p[2] + p[3] / 2 for p in pts), sorted(p[2] - p[3] / 2 for p in pts)
    return {"low": low[int(0.95 * (len(low) - 1))], "high": high[int(0.05 * (len(high) - 1))]}


def follow(track, a, b):
    """Câmera parada enquanto a pessoa quase não sai do lugar; se ela anda, acompanha devagar."""
    pts = [p for p in track if a <= p[0] < b] or track
    y, h = median([p[2] for p in pts]), median([p[3] for p in pts])
    n = max(round((b - a) / 1.5), 1)
    xs, last = [], median([p[1] for p in pts])
    for i in range(n + 1):
        t = a + (b - a) * i / n
        near = [p[1] for p in pts if abs(p[0] - t) <= 0.75]
        last = median(near) if near else last
        xs.append(last)
    if max(xs) - min(xs) < 0.6 * h:
        x = median([p[1] for p in pts])
        return [{"s": a, "e": b, "x0": x, "x1": x, "y": y, "h": h, **reach(pts)}]
    return [{"s": a + (b - a) * i / n, "e": a + (b - a) * (i + 1) / n, "x0": xs[i], "x1": xs[i + 1], "y": y, "h": h, **reach(pts)} for i in range(n)]


def mfcc(pcm):
    """13 coeficientes a cada 10 ms, na mesma conta com que o modelo de fala foi treinado (python_speech_features)."""
    import numpy as np
    x = np.append(pcm[0], pcm[1:] - 0.97 * pcm[:-1])
    n = 1 + max(int(np.ceil((len(x) - 400) / 160)), 0)
    x = np.pad(x, (0, max((n - 1) * 160 + 400 - len(x), 0)))
    power = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x, 400)[::160][:n], 512)) ** 2 / 512
    mel = np.linspace(0, 2595 * np.log10(1 + 8000 / 700), 28)
    edge = np.floor(513 * 700 * (10 ** (mel / 2595) - 1) / 16000)
    bank, k = np.zeros((26, 257)), np.arange(257)
    for i in range(26):
        lo, mid, hi = edge[i:i + 3]
        bank[i] = np.where((k >= lo) & (k < mid), (k - lo) / max(mid - lo, 1), np.where((k >= mid) & (k < hi), (hi - k) / max(hi - mid, 1), 0))
    eps = np.finfo(float).eps
    logs = np.log(np.maximum(power @ bank.T, eps))
    dct = np.cos(np.pi * np.arange(13)[:, None] * (2 * np.arange(26) + 1) / 52) * np.sqrt(2 / 26)
    dct[0] /= np.sqrt(2)
    out = logs @ dct.T * (1 + 11 * np.sin(np.pi * np.arange(13) / 22))
    out[:, 0] = np.log(np.maximum(power.sum(1), eps))
    return out.astype(np.float32)


def scan(src, info, start, end):
    """Lê o trecho em baixa resolução e acompanha os rostos. Devolve (planos, quadros bons para capa)."""
    import cv2
    import numpy as np
    import onnxruntime
    models = Path(__file__).parent / "models"
    k = min(960 / max(info["width"], info["height"]), 1)
    w, h = round(info["width"] * k / 2) * 2, round(info["height"] * k / 2) * 2
    det = cv2.FaceDetectorYN.create(str(models / "yunet.onnx"), "", (w, h), 0.7)
    asd = onnxruntime.InferenceSession(str(models / "fala.onnx"), providers=["CPUExecutionProvider"])
    sound = None
    if info["has_audio"]:
        pcm = subprocess.run([engine.FFMPEG, "-v", "error", "-ss", str(start), "-t", str(end - start), "-i", str(src), "-map", "0:a:0", "-ac", "1", "-ar", "16000",
                              "-af", "aresample=async=1:first_pts=0", "-f", "s16le", "-"], capture_output=True, check=True).stdout
        if len(pcm) > 1600:
            sound = mfcc(np.frombuffer(pcm, np.int16).astype(np.float64))
    p = subprocess.Popen([engine.FFMPEG, "-v", "error", *engine.light(info), "-ss", str(start), "-t", str(end - start), "-i", str(src), "-an",
                          "-vf", f"fps={FPS},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    shots, stills, thumb, i = [], [], None, 0

    def finish(live, alone=False):
        """Nota de fala por quadro: acima de zero, a boca combina com o som. Média de duas janelas, como no modelo original."""
        faces, first, n = np.stack(live["faces"]).astype(np.float32), live["first"], len(live["faces"])
        score = np.full(n, -1.0)
        if sound is not None and not alone and n >= FPS // 2:
            total, seen = np.zeros(n), np.zeros(n)
            for size in (50, 125):
                for a in range(0, n, size):
                    b = min(a + size, n, len(sound) // 4 - first)
                    if b - a >= 5:
                        got = asd.run(None, {"audio": sound[None, (first + a) * 4:(first + b) * 4], "video": faces[None, a:b]})[0]
                        total[a:b] += got
                        seen[a:b] += 1
            score = np.where(seen > 0, total / np.maximum(seen, 1), score)
        live["track"][:] = [(*q, float(m)) for q, m in zip(live["track"], score)]
        live["faces"] = None

    def close(shot, t):
        shot["e"] = t
        near = foreground(shot["tracks"])
        for live in (l for l in shot["live"] if l["faces"] is not None):  # uma pessoa só, ou ao fundo: não há o que escolher
            finish(live, len(near) == 1 or not any(live["track"] is t for t in near))
        del shot["live"]

    while len(raw := p.stdout.read(w * h * 3)) == w * h * 3:
        t, i = start + i / FPS, i + 1
        img = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        small = cv2.resize(gray, (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32)
        new = thumb is None or np.abs(small - thumb).mean() > 28  # troca de plano
        if new:
            if shots:
                close(shots[-1], t)
            shots.append({"s": t, "live": [], "tracks": [], "from": i})
        thumb, shot = small, shots[-1]
        if (i - shot["from"]) % SKIP == 0:
            found = det.detect(img)[1]
            for f in sorted(found if found is not None else [], key=lambda f: -f[3])[:PEOPLE]:
                x, y, fw, fh = map(float, f[:4])
                cx, cy = x + fw / 2, y + fh / 2
                live = min((l for l in shot["live"] if l["faces"] is not None and l["seen"] < t <= l["seen"] + 1 and abs(l["cx"] - cx) < fw and abs(l["cy"] - cy) < fh),
                           key=lambda l: abs(l["cx"] - cx) + abs(l["cy"] - cy), default=None)
                if live is None:
                    live = {"track": [], "faces": [], "first": i - 1, "r": max(fw, fh) / 2}
                    shot["live"].append(live)
                    shot["tracks"].append(live["track"])
                live.update(seen=t, cx=cx, cy=cy, fh=fh, r=0.7 * live["r"] + 0.3 * max(fw, fh) / 2)
                if (i - shot["from"]) % (SKIP * 4) == 0:
                    face = gray[max(int(y), 0):int(y + fh), max(int(x), 0):int(x + fw)]
                    if face.size:  # rosto grande, nítido e de frente rende capa
                        turn = abs((f[8] - f[4]) - (f[6] - f[8])) / max(fw, 1)
                        good = float(f[14]) * (fh / h) ** 0.5 * min(cv2.Laplacian(face, cv2.CV_32F).var() / 100, 1) * max(1 - turn, 0.1)
                        stills.append({"t": round(t, 2), "x": cx / w, "y": cy / h, "h": fh / h, "score": round(float(good), 4)})
        for live in shot["live"]:
            if live["faces"] is None:
                continue
            if t - live["seen"] > 1:  # saiu de cena: já dá a nota e libera a memória
                finish(live)
                continue
            side = max(int(1.4 * live["r"]), 4)  # o recorte em que o modelo foi treinado: do nariz até abaixo do queixo
            crop = cv2.getRectSubPix(gray, (side, side), (live["cx"], live["cy"] + 0.4 * live["r"]))
            live["faces"].append(cv2.resize(crop, (112, 112)))
            live["track"].append((round(t, 2), live["cx"] / w, live["cy"] / h, live["fh"] / h))
    p.wait()
    if shots:
        close(shots[-1], end)
    return shots, sorted(stills, key=lambda s: -s["score"])[:80]


def main(src, start, end):
    words, info = json.load(sys.stdin), engine.probe(src)
    shots, stills = scan(src, info, float(start), min(float(end), info["duration"]))
    shape = lambda c: {k: v if v is None else round(v, 4) for k, v in c.items()}
    json.dump({"camera": [shape(c) for c in direct(shots, words)], "stills": [shape(s) for s in stills]}, sys.stdout)


if __name__ == "__main__":
    main(*sys.argv[1:4])
