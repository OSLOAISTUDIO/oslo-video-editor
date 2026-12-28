"""As ações do editor, usadas pela página e pelo Claude (mcp.py)."""
import json
import os
import re
import shutil
import urllib.parse
import uuid
from pathlib import Path

import db
import engine
import plan
import worker

GB = 1024 ** 3
UPLOADS = {"video": ("videos", 10 * GB, ("video/",)), "logo": ("marca", GB // 200, ("image/png", "image/jpeg", "image/webp")), "music": ("marca", GB // 30, ("audio/",))}
UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
TEXTS = {"name": 80, "segment": 120, "audience": 300, "tone": 300, "vocabulary": 1000, "cta": 120, "notes": 1000}


class Fail(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message


def text(body, key, limit):
    v = body.get(key) or ""
    if not isinstance(v, str) or len(v) > limit:
        raise Fail(400, f"Texto muito longo (máximo de {limit} caracteres).")
    return v.strip()


def state(_b=None):
    conf = plan.config()
    return {"ai": conf and {k: conf[k] for k in ("provider", "url", "model")}, "brand": worker.brand() if db.query("select 1 from brand") else None, "folder": str(db.DATA)}


def ai_config(body):
    provider = body.get("provider")
    if provider not in plan.PROVIDERS:
        raise Fail(400, "Escolha uma das opções de IA.")
    url, key, old = plan.PROVIDERS[provider][1], text(body, "key", 500), plan.config()
    if provider == "outra":
        url = text(body, "url", 300).rstrip("/")
        parts = urllib.parse.urlparse(url)
        if not parts.hostname or parts.scheme != "https" and not (parts.scheme == "http" and parts.hostname in ("localhost", "127.0.0.1")):
            raise Fail(400, "O endereço precisa começar com https://. Só um serviço neste computador pode usar http://localhost.")
    if not key and old and (old["provider"], old["url"]) == (provider, url):
        key = old["key"]  # trocar só o modelo não pede a chave de novo; endereço diferente nunca recebe a chave antiga
    if not re.fullmatch(r"[!-~]*", key) or not key and provider not in ("outra", "claude-code"):
        raise Fail(400, "Cole a chave inteira, sem espaços.")
    return {"provider": provider, "url": url, "key": key, "model": plan.MODEL if provider == "deepseek" else text(body, "model", 200)}


def list_models(body):
    try:
        return plan.models(ai_config(body))
    except plan.AiError as e:
        raise Fail(400, str(e)) from e


def save_ai(body):
    conf = ai_config(body)
    if conf["provider"] != "claude-code":
        if not conf["model"]:
            raise Fail(400, "Escolha o modelo.")
        try:
            plan.check(conf)
        except plan.AiError as e:
            raise Fail(400, str(e)) from e
    f = db.DATA / "ia.json"
    f.touch(mode=0o600)  # só o usuário deste computador lê
    f.write_text(json.dumps(conf), encoding="utf-8")
    if conf["provider"] != "claude-code":
        plan.settle(swap=True)
    return state()


def save_brand(body):
    row = {**worker.brand(), **{k: v for k, v in body.items() if k in worker.BRAND_DEFAULTS}}
    row |= {k: text(row, k, n) for k, n in TEXTS.items()}
    if not row["name"]:
        raise Fail(400, "Informe o nome da marca.")
    ok = (all(isinstance(row[k], str) and re.fullmatch("#[0-9A-Fa-f]{6}", row[k]) for k in ("color_text", "color_highlight", "color_box")) and row["font"] in plan.FONTS
          and row["pace"] in ("calmo", "dinamico", "acelerado") and isinstance(row["uppercase"], bool)
          and all(row[k] is None or isinstance(row[k], str) and re.fullmatch(f"marca/{UUID}", row[k]) for k in ("logo_key", "music_key")))
    if not ok:
        raise Fail(400, "Algum campo tem valor inválido. Confira cores (#RRGGBB), fonte e ritmo.")
    db.query("insert into brand values (1, ?) on conflict (id) do update set data = excluded.data", json.dumps(row))
    return row


def upload(kind, ctype, size, stream):
    if kind not in UPLOADS or not ctype.startswith(UPLOADS[kind][2]):
        raise Fail(400, "Este tipo de arquivo não é aceito. Use vídeo, logo em PNG, JPG ou WebP, ou música em áudio.")
    folder, limit, _ = UPLOADS[kind]
    if not 0 < size <= limit:
        raise Fail(413, "O arquivo está vazio ou passa do tamanho aceito.")
    key = f"{folder}/{uuid.uuid4()}"
    dest = db.DATA / key
    try:
        with open(dest, "wb") as f:
            while size and (part := stream.read(min(size, 1 << 20))):
                size -= f.write(part)
        if size:
            raise Fail(400, "O envio caiu no meio. Tente de novo.")
    except BaseException as e:
        dest.unlink(missing_ok=True)
        if isinstance(e, OSError):
            raise Fail(507, "Não foi possível gravar o arquivo. Confira o espaço livre no disco.") from e
        raise
    return {"key": key}


def projects(where, *args):
    rows = db.query(f"select id, title, kind, parent_id, clips, brief, created_at from projects where {where} order by rowid", *args)
    for p in rows:
        p["versions"] = db.query("select id, n, base_n, prompt, status, message, duration, created_at from versions where project_id=? order by n", p["id"])
        for v in p["versions"]:
            if v["status"] == "planning" and plan.waiting():  # as edições rodam uma por vez: só pode ser esta
                v["status"] = "waiting"
    return rows


def get_project(pid):
    p = projects("id=?", pid)
    if not p:
        raise Fail(404, "Vídeo não encontrado.")
    return p[0]


def queue_version(pid, n, prompt, base_n):
    v = db.insert("versions", project_id=pid, n=n, prompt=prompt, base_n=base_n)
    worker.wake.set()
    return v


def create_project(body):
    key, clips = body.get("source_key"), body.get("clips")
    if not isinstance(key, str) or not re.fullmatch(f"videos/{UUID}", key) or not (db.DATA / key).is_file():
        raise Fail(400, "Envie o vídeo antes de criar a edição.")
    if clips is not None and (type(clips) is not int or not 3 <= clips <= 10):
        raise Fail(400, "Escolha de 3 a 10 cortes.")
    if not plan.config():
        raise Fail(400, "Falta escolher a IA que decide a edição. Isso é feito na página do editor, em IA.")
    title, prompt = text(body, "title", 200)[:80] or "Reel sem título", text(body, "prompt", 2000)
    p = db.insert("projects", title=title, source=key, kind="long" if clips else "reel", clips=clips)
    queue_version(p["id"], 1, prompt, None)
    return {"id": p["id"]}


def from_disk(path, **body):
    """O Claude passa o caminho do arquivo; o editor guarda uma cópia, como no envio pela página."""
    src, key = Path(path).expanduser(), f"videos/{uuid.uuid4()}"
    if not src.is_absolute() or not src.is_file():
        raise Fail(400, "Arquivo não encontrado. Informe o caminho completo do vídeo neste computador.")
    try:
        engine.probe(src)
    except engine.BadVideo as e:
        raise Fail(400, str(e)) from e
    shutil.copyfile(src, db.DATA / key)
    try:
        return create_project({"title": src.stem[:80], **body, "source_key": key})
    except Fail:
        (db.DATA / key).unlink()
        raise


def adjust(pid, body):
    p, prompt = get_project(pid), text(body, "prompt", 2000)
    if not prompt:
        raise Fail(400, "Escreva o que você quer ajustar.")
    versions = p["versions"]
    if any(v["status"] not in ("ready", "failed") for v in versions):
        raise Fail(409, "Este vídeo já está em edição. Espere terminar para pedir outra mudança.")
    ready = [v["n"] for v in versions if v["status"] == "ready"]
    if p["kind"] == "long" and ready:
        raise Fail(400, "Peça o ajuste no corte que você quer mudar.")
    base = body.get("base_n") if body.get("base_n") in ready else (ready[-1] if ready else None)
    return queue_version(pid, versions[-1]["n"] + 1, prompt, base)


def remove(pid):
    p = get_project(pid)
    versions = [v for x in [p, *projects("parent_id=?", pid)] for v in x["versions"]]
    if any(v["status"] == "waiting" for v in versions):
        plan.settle(gone=True)
    elif any(v["status"] not in ("queued", "ready", "failed") for v in versions):
        raise Fail(409, "Há uma edição em andamento. Espere terminar para excluir.")
    source = db.query("select source from projects where id=?", pid)[0]["source"]
    db.query("delete from projects where id=?", pid)
    files = [f"prontos/{v['id']}.{ext}" for v in versions for ext in ("mp4", "jpg")]
    if not p["parent_id"]:  # o corte divide o vídeo bruto com os outros cortes
        files.append(source)
    for f in files:
        (db.DATA / f).unlink(missing_ok=True)
    return {}


ROUTES = [("GET", "/state", state), ("POST", "/ai", save_ai), ("POST", "/ai/models", list_models), ("PUT", "/brand", save_brand),
          ("GET", "/projects", lambda _b: projects("parent_id is null")[::-1]), ("POST", "/projects", create_project),
          ("GET", rf"/projects/({UUID})", lambda p, _b: get_project(p)), ("GET", rf"/projects/({UUID})/cuts", lambda p, _b: projects("parent_id=?", p)),
          ("POST", rf"/projects/({UUID})/versions", adjust), ("DELETE", rf"/projects/({UUID})", lambda p, _b: remove(p))]


def handle(method, path, body):
    for m, pattern, fn in ROUTES:
        found = re.fullmatch(pattern, path)
        if found and m == method:
            return fn(*found.groups(), body)
    raise Fail(404, "Não encontrado.")
