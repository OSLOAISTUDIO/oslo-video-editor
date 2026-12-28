"""Transcrição com tempo por palavra. Roda em processo próprio: ao terminar, a memória do modelo volta inteira para o render.
Uso: python transcribe.py video vocabulario  (JSON na saída). Na primeira vez o faster-whisper baixa o modelo (medium: 1,5 GB)."""
import json
import os
import subprocess
import sys

import engine

MODEL = os.environ.get("WHISPER_MODEL", "medium")
PART = 180  # segundos por vez: um vídeo de 90 minutos inteiro não caberia na memória


def main(path, vocabulary):
    import numpy as np
    from faster_whisper import WhisperModel
    model, words, at, end = WhisperModel(MODEL, device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4), [], 0, engine.probe(path)["duration"]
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
