"""Transcrição com tempo por palavra. Roda em processo próprio: ao terminar, a memória do modelo volta inteira para o render.
Uso: python transcribe.py video vocabulario  (JSON na saída). Na primeira vez baixa o modelo (medium: 1,5 GB)."""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

import db
import engine

MODEL = os.environ.get("WHISPER_MODEL", "medium")  # tiny, base, small ou medium
FILES = ("config.json", "tokenizer.json", "vocabulary.txt", "model.bin")
HUB = "https://huggingface.co"
NO_MODEL = 75  # código de saída: worker.py explica para a pessoa
PART = 180  # segundos por vez: um vídeo de 90 minutos inteiro não caberia na memória


def fetch(url, part):
    """Baixa continuando de onde parou."""
    have = part.stat().st_size if part.exists() else 0
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": f"bytes={have}-"}), timeout=60) as r:
            total = int(r.headers["Content-Range"].split("/")[1]) if r.status == 206 else int(r.headers["Content-Length"])
            with open(part, "ab" if r.status == 206 else "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
    except urllib.error.HTTPError as e:
        if e.code == 416:  # o pedaço guardado não serve: recomeça
            part.unlink()
        raise
    if part.stat().st_size != total:
        raise OSError("a conexão caiu no meio")


def model_path():
    """O faster-whisper também baixa o modelo, mas antes lista os arquivos, e o Hugging Face costuma recusar essa lista (erro 429)."""
    folder = db.DATA / "modelos" / MODEL
    folder.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        part = folder / (name + ".parte")
        for wait in (5, 20, 60, None):
            if (folder / name).exists():
                break
            try:
                fetch(f"{HUB}/Systran/faster-whisper-{MODEL}/resolve/main/{name}", part)
                part.replace(folder / name)
            except OSError as e:
                print(f"modelo de transcrição, {name}: {e}", file=sys.stderr)
                if wait is None:
                    sys.exit(NO_MODEL)
                time.sleep(wait)
    return str(folder)


def main(path, vocabulary):
    import numpy as np
    from faster_whisper import WhisperModel
    model, words, at, end = WhisperModel(model_path(), device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4), [], 0, engine.probe(path)["duration"]
    while at < end:
        start = max(at - 5, 0)  # sobra nas pontas: a palavra que cai na emenda é ouvida inteira por uma das partes
        pcm = subprocess.run([engine.FFMPEG, "-v", "error", "-ss", str(start), "-t", str(at + PART + 5 - start), "-i", path, "-map", "0:a:0", "-ac", "1", "-ar", "16000",
                              "-af", "aresample=async=1:first_pts=0", "-f", "f32le", "-"], capture_output=True, check=True).stdout
        segs, _ = model.transcribe(np.frombuffer(pcm, np.float32), language="pt", word_timestamps=True, vad_filter=True, beam_size=1, initial_prompt=vocabulary[:400] or None)
        for w in (w for s in segs for w in (s.words or []) if w.word.strip()):
            if at <= start + w.start < at + PART:
                words.append({"w": w.word.strip(), "s": round(start + float(w.start), 2), "e": round(start + float(w.end), 2)})
        at += PART
    json.dump(words, sys.stdout)


if __name__ == "__main__":
    main(*sys.argv[1:])
