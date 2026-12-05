"""Trilhas sonoras: busca em biblioteca pública (Openverse, licenças CC0/CC BY), biblioteca por brand
e grupos de trilhas preferidas. A biblioteca de cada brand fica em assets/musicas/biblioteca.json."""
import json
import re
import shutil
import sys
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

API = "https://api.openverse.org/v1/audio/"
UA = {"User-Agent": "oslo-video/1.0"}
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
AUDIO_EXT = (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac")


def die(msg):
    print(json.dumps({"error": msg}, ensure_ascii=False), file=sys.stderr)
    sys.exit(1)


def _get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def _license(r):
    lic = r.get("license", "")
    return "CC0 1.0" if lic == "cc0" else f"CC {lic.upper()} {r.get('license_version', '')}".strip()


def _item(r):
    return {"id": r["id"], "title": r.get("title"), "artist": r.get("creator"), "licenca": _license(r),
            "duracao_s": round((r.get("duration") or 0) / 1000), "fonte": r.get("source"),
            "link": r.get("foreign_landing_url"), "atribuicao": r.get("attribution"), "preview": r.get("url"),
            "genres": r.get("genres") or []}


def search(query, license="cc0,by", n=10, min_s=None, max_s=None):
    q = urllib.parse.urlencode({"q": query, "license": license, "category": "music",
                                "page_size": min(max(n * 2, n), 50)})
    res = [_item(r) for r in json.loads(_get(f"{API}?{q}"))["results"]]
    res = [r for r in res if (not min_s or r["duracao_s"] >= min_s) and (not max_s or r["duracao_s"] <= max_s)]
    return {"fonte": "Openverse (CC0 / CC BY)", "query": query, "resultados": res[:n],
            "lembrete": "CC BY exige crédito: copie 'atribuicao' na descrição do post/vídeo."}


# ---------------------------------------------------------------- biblioteca da brand

def _brand(home, slug):
    root = Path(home) / "brands" / slug
    if not (root / "codigo-de-edicao.md").exists():
        die(f"brand não encontrada: {slug}")
    (root / "assets" / "musicas").mkdir(parents=True, exist_ok=True)
    return root


def _lib_path(root):
    return root / "assets" / "musicas" / "biblioteca.json"


def load(root):
    p = _lib_path(root)
    return json.loads(p.read_text()) if p.exists() else {"trilhas": []}


def save(root, lib):
    _lib_path(root).write_text(json.dumps(lib, ensure_ascii=False, indent=2))


def _slug(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", s or "trilha").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60] or "trilha"


def _find(lib, tid):
    for t in lib["trilhas"]:
        if t["id"] == tid or t["id"].startswith(tid):
            return t
    die(f"trilha não encontrada: {tid}")


def add(home, brand, src, title=None, artist=None, license=None, fonte=None, link=None, attribution=None,
        grupo=None, tags=None):
    from oslo_video import probe_audio_duration
    root = _brand(home, brand)
    meta = {}
    if UUID.match(src):  # id do Openverse: metadados e licença vêm da própria API
        meta = _item(json.loads(_get(f"{API}{src}/")))
        url = meta["preview"]
    elif src.startswith(("http://", "https://")):
        url = src
    else:
        url = None
        local = Path(src).expanduser()
        if not local.is_file():
            die(f"arquivo não encontrado: {src}")
    title = title or meta.get("title") or (Path(src).stem if not url else "trilha")
    lib = load(root)
    tid = meta.get("id") or f"{_slug(title)}-{len(lib['trilhas']) + 1}"
    if any(t["id"] == tid for t in lib["trilhas"]):
        die(f"trilha já está na biblioteca: {tid}")
    ext = (Path(urllib.parse.urlparse(url).path).suffix if url else local.suffix).lower()
    dest = root / "assets" / "musicas" / f"{_slug(title)}-{tid[:8]}{ext if ext in AUDIO_EXT else '.mp3'}"
    if url:
        dest.write_bytes(_get(url))
    else:
        shutil.copy2(local, dest)
    try:
        dur = probe_audio_duration(str(dest))
    except SystemExit:
        dest.unlink(missing_ok=True)
        raise
    t = {"id": tid, "title": title, "artist": artist or meta.get("artist"),
         "file": str(dest.relative_to(root)), "duracao_s": round(dur, 1),
         "licenca": license or meta.get("licenca") or "VERIFICAR",
         "fonte": fonte or meta.get("fonte") or ("arquivo local" if not url else urllib.parse.urlparse(url).netloc),
         "link": link or meta.get("link"), "atribuicao": attribution or meta.get("atribuicao"),
         "tags": [s.strip() for s in (tags or "").split(",") if s.strip()] or meta.get("genres", []),
         "grupos": [grupo] if grupo else [], "aprovacoes": 0, "reprovacoes": 0, "usos": 0,
         "ultimo_uso": None, "adicionada": date.today().isoformat()}
    lib["trilhas"].append(t)
    save(root, lib)
    return t


def listing(home, brand, grupo=None):
    root = _brand(home, brand)
    lib = load(root)
    ts = [t for t in lib["trilhas"] if not grupo or grupo in t["grupos"]]
    grupos = {}
    for t in lib["trilhas"]:
        for g in t["grupos"]:
            grupos[g] = grupos.get(g, 0) + 1
    return {"brand": brand, "grupos": grupos, "trilhas": ts}


def group(home, brand, tid, grupo, remove=False):
    root = _brand(home, brand)
    lib = load(root)
    t = _find(lib, tid)
    if remove:
        t["grupos"] = [g for g in t["grupos"] if g != grupo]
    elif grupo not in t["grupos"]:
        t["grupos"].append(grupo)
    save(root, lib)
    return t


def score(t):
    return t["aprovacoes"] - 2 * t["reprovacoes"]


def pick(home, brand, grupo=None, min_s=None):
    """Escolhe a trilha: só do grupo pedido, nunca reprovada, mais aprovada primeiro e,
    entre as empatadas, a menos usada (assim o grupo rotaciona)."""
    root = _brand(home, brand)
    lib = load(root)
    ts = [t for t in lib["trilhas"] if (not grupo or grupo in t["grupos"]) and score(t) >= 0
          and (not min_s or t["duracao_s"] >= min_s)]
    if not ts:
        die(f"nenhuma trilha disponível{' no grupo ' + grupo if grupo else ''}: rode `music search` e `music add`")
    t = sorted(ts, key=lambda t: (-score(t), t["usos"], t["ultimo_uso"] or ""))[0]
    t["usos"] += 1
    t["ultimo_uso"] = date.today().isoformat()
    save(root, lib)
    return {**t, "file_abs": str(root / t["file"])}


def approve(home, brand, tid, reject=False):
    root = _brand(home, brand)
    lib = load(root)
    t = _find(lib, tid)
    t["reprovacoes" if reject else "aprovacoes"] += 1
    save(root, lib)
    return t


def cli(x, home):
    if x.mcmd == "search":
        return search(x.query, x.license, x.n, x.min, x.max)
    if x.mcmd == "add":
        return add(home, x.brand, x.src, x.title, x.artist, x.license, x.fonte, x.link, x.attribution, x.grupo, x.tags)
    if x.mcmd == "list":
        return listing(home, x.brand, x.grupo)
    if x.mcmd == "group":
        return group(home, x.brand, x.id, x.grupo, x.remove)
    if x.mcmd == "pick":
        return pick(home, x.brand, x.grupo, x.min)
    if x.mcmd == "approve":
        return approve(home, x.brand, x.id, x.reject)
