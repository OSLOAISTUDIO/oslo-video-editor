"""Fila de edição: uma por vez, em uma thread. Transcreve, pede o plano ao DeepSeek e renderiza."""
import json
import math
import shutil
import sys
import tempfile
import threading
import traceback
from pathlib import Path

import db
import engine
from plan import MARGIN, AiError, PlanError, apply_fixes, choose_cuts, make_plan

MAX_SOURCE, MAX_LONG, MIN_PER_CUT = 300, 5400, 40  # segundos
BRAND_DEFAULTS = {"name": "", "segment": "", "audience": "", "tone": "", "vocabulary": "", "cta": "", "notes": "",
                  "color_text": "#FFFFFF", "color_highlight": "#FFD400", "color_box": "#0A0A0A", "font": "Montserrat",
                  "uppercase": True, "pace": "dinamico", "logo_key": None, "music_key": None}
wake = threading.Event()


def brand():
    return {**BRAND_DEFAULTS, **next((r["data"] for r in db.query("select data from brand")), {})}


def tool(name, *args, data=None):
    """Transcrição e rostos rodam em processo próprio: ao terminar, a memória volta inteira para o render."""
    return json.loads(engine.run([sys.executable, str(Path(__file__).with_name(name)), *map(str, args)], input=data))


def loop():
    # o programa foi fechado no meio de uma edição: ela recomeça
    db.query("update versions set status='queued' where status not in ('queued', 'ready', 'failed')")
    while True:
        wake.clear()
        todo = db.query("select * from versions where status='queued' order by rowid limit 1")
        if todo:
            process(todo[0])
        else:
            wake.wait()


def process(v):
    try:
        p = db.query("select * from projects where id=?", v["project_id"])[0]
        (_split if p["kind"] == "long" else _edit)(v, p, brand())
    except (engine.BadVideo, AiError) as e:
        db.update("versions", v["id"], status="failed", message=str(e))
    except Exception:
        traceback.print_exc()
        db.update("versions", v["id"], status="failed", message="Algo falhou nesta edição. O motivo está na janela em que o editor está rodando. Confira a internet e envie o pedido de novo.")


def _transcribe(v, src, b):
    db.update("versions", v["id"], status="transcribing")
    return tool("transcribe.py", src, b["vocabulary"])


def _split(v, p, b):
    src = db.DATA / p["source"]
    info = engine.probe(src)
    if info["duration"] > MAX_LONG:
        raise engine.BadVideo("O vídeo passa de 90 minutos. Envie em partes.")
    if info["duration"] < p["clips"] * MIN_PER_CUT:
        raise engine.BadVideo(f"O vídeo é curto para {p['clips']} cortes. Envie um vídeo com pelo menos {math.ceil(p['clips'] * MIN_PER_CUT / 60)} minutos ou peça menos cortes.")
    if not info["has_audio"]:
        raise engine.BadVideo("O vídeo está sem som, e os cortes são escolhidos pela fala. Envie uma versão com áudio.")
    words = p["transcript"]
    if words is None:
        words = _transcribe(v, src, b)
        db.update("projects", p["id"], transcript=words)
    if not words:
        raise engine.BadVideo("Não encontramos fala neste vídeo, e os cortes são escolhidos por ela. Envie um vídeo em que alguém fale.")
    db.update("versions", v["id"], status="planning")
    try:
        cuts = choose_cuts(b, words, p["clips"], v["prompt"])
    except PlanError as e:
        raise engine.BadVideo("Não encontramos trechos que funcionem sozinhos neste vídeo. Escreva quais assuntos você quer nos cortes e tente de novo.") from e
    db.query("delete from projects where parent_id=?", p["id"])  # sobra de uma tentativa interrompida
    for c in cuts:
        near = [w for w in words if c["start"] - MARGIN <= w["s"] < c["end"] + MARGIN]
        cut = db.insert("projects", title=c["title"] or p["title"], source=p["source"], kind="cut", parent_id=p["id"], transcript=near, brief=c)
        db.insert("versions", project_id=cut["id"], n=1)
    few = f" O vídeo não tinha {p['clips']} trechos bons sem repetir assunto." if len(cuts) < p["clips"] else ""
    db.update("versions", v["id"], status="ready", message=f"{len(cuts)} {'corte escolhido' if len(cuts) == 1 else 'cortes escolhidos'}.{few}")


def _edit(v, p, b):
    brief, src = p["brief"], db.DATA / p["source"]
    info = engine.probe(src)
    if not brief and info["duration"] > MAX_SOURCE:
        raise engine.BadVideo("O vídeo bruto passa de 5 minutos. Use a opção Vários cortes ou envie um trecho menor.")
    if info["duration"] < 1:
        raise engine.BadVideo("O vídeo tem menos de 1 segundo. Envie um mais longo.")
    words = p["transcript"]
    if words is None:
        words = _transcribe(v, src, b) if info["has_audio"] else []
        db.update("projects", p["id"], transcript=words)
    db.update("versions", v["id"], status="planning")
    seen = p["camera"]
    if seen is None:
        start, end = (max(brief["start"] - MARGIN, 0), min(brief["end"] + MARGIN, info["duration"])) if brief else (0, info["duration"])
        seen = tool("faces.py", src, start, end, data=json.dumps(words))
        db.update("projects", p["id"], camera=seen)
    current, history = None, []
    if v["base_n"]:
        old = db.query("select * from versions where project_id=? and n<=? and status='ready' order by n", p["id"], v["base_n"])
        current, history = old[-1]["plan"], [o["prompt"] for o in old]
    plan, message = make_plan(b, info, words, v["prompt"], current, history, brief)

    db.update("versions", v["id"], status="rendering", plan=plan)
    asset = lambda key: db.DATA / key if key else None
    with tempfile.TemporaryDirectory(prefix="reel") as d:
        tmp = Path(d)
        dur = engine.render(src, info, plan, apply_fixes(words, plan), tmp / "out.mp4", tmp, logo=asset(b["logo_key"]), music=asset(b["music_key"]), camera=seen["camera"])
        engine.cover(src, info, plan, seen["stills"], tmp / "cover.jpg", tmp)
        shutil.move(tmp / "out.mp4", db.DATA / f"prontos/{v['id']}.mp4")
        shutil.move(tmp / "cover.jpg", db.DATA / f"prontos/{v['id']}.jpg")
    if not v["base_n"] and plan["title"]:
        db.update("projects", p["id"], title=plan["title"])
    db.update("versions", v["id"], status="ready", duration=dur, message=message)
