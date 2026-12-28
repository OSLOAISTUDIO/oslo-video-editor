"""Servidor MCP em /mcp: as mesmas ações da página, para usar pelo Claude Code neste computador."""
import json
import re

import api
import db
import worker

VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")
INSTRUCTIONS = (
    "OSLO Video Editor edita vídeos verticais de até 120 segundos neste computador: corta silêncios, alterna zoom e põe legenda na identidade da marca. "
    "De um vídeo longo (até 90 minutos), escolhe de 3 a 10 cortes, cada um com câmera em quem fala, legenda e capa. "
    "Fluxo: criar_reel ou criar_cortes com o caminho do arquivo, ver_video até ficar 'ready', pedir_ajuste. As edições rodam uma por vez e levam minutos; "
    "um vídeo longo pode passar de uma hora. Depois de pedir, avise a pessoa e consulte de novo com calma, sem repetir o pedido. "
    "Junte tudo o que a pessoa quer mudar em um só pedir_ajuste. Use atualizar_marca só quando ela quiser mudar todas as próximas edições.")
ID = {"type": "string", "description": "id do vídeo, de listar_videos ou criar_reel"}
BRAND = {"name": "Nome da marca", "segment": "O que a empresa faz", "audience": "Quem assiste aos vídeos", "tone": "Tom da comunicação",
         "vocabulary": "Nomes e termos próprios, com a grafia certa", "cta": "Chamada final", "notes": "Outras orientações de edição",
         "color_text": "Cor da legenda, #RRGGBB", "color_highlight": "Cor da palavra falada, #RRGGBB", "color_box": "Fundo do título, #RRGGBB"}


def last(p):
    return {k: p["versions"][-1][k] for k in ("n", "status")} if p["versions"] else None


def list_videos(_a):
    return [{"video_id": p["id"], "titulo": p["title"], "tipo": "vídeo longo" if p["kind"] == "long" else "reel", "criado_em": p["created_at"], "ultima_versao": last(p)}
            for p in api.projects("parent_id is null")[:-51:-1]]


def see_video(a):
    p = api.get_project(a["video_id"])
    ready = [v for v in p["versions"] if v["status"] == "ready"]
    out = {"video_id": p["id"], "titulo": p["title"], "versoes": [{k: v[k] for k in v if k != "id"} for v in p["versions"]]}
    if p["kind"] == "long":
        out["cortes"] = [{"video_id": c["id"], "titulo": c["title"], "por_que": c["brief"]["why"], "ultima_versao": last(c)} for c in api.projects("parent_id=?", p["id"])]
    elif ready:
        out["pronto"] = {"versao": ready[-1]["n"], "video": str(db.DATA / f"prontos/{ready[-1]['id']}.mp4"), "capa": str(db.DATA / f"prontos/{ready[-1]['id']}.jpg")}
    return out


def create(a):
    extra = {k: a[p] for k, p in (("title", "titulo"), ("prompt", "pedido"), ("clips", "quantidade")) if p in a}
    return {"video_id": api.from_disk(a["arquivo"], **extra)["id"], "status": "queued"}


def adjust(a):
    v = api.adjust(a["video_id"], {"prompt": a["pedido"], "base_n": a.get("versao_base")})
    return {"video_id": a["video_id"], "versao": v["n"], "status": "queued"}


def see_brand(_a):
    if not db.query("select 1 from brand"):
        raise api.Fail(404, "A marca ainda não foi configurada. Isso é feito na página do editor.")
    return {k: v for k, v in worker.brand().items() if k not in ("logo_key", "music_key")}


def update_brand(a):
    see_brand(a)
    if not a:
        raise api.Fail(400, "Informe pelo menos um campo da marca.")
    api.save_brand(a)
    return see_brand(a)


def schema(required=(), **props):
    return {"type": "object", "properties": props, "required": list(required), "additionalProperties": False}


TEXT = {"type": "string", "maxLength": 2000}
FILE = {"type": "string", "description": "caminho completo do vídeo neste computador"}
SCHEMAS = {
    "listar_videos": schema(),
    "ver_video": schema(["video_id"], video_id=ID),
    "criar_reel": schema(["arquivo"], arquivo=FILE, titulo={"type": "string", "maxLength": 200}, pedido={**TEXT, "description": "como a pessoa quer a edição"}),
    "criar_cortes": schema(["arquivo", "quantidade"], arquivo=FILE, quantidade={"type": "integer", "minimum": 3, "maximum": 10, "description": "quantos cortes a pessoa quer; se ela não disse, pergunte"},
                           titulo={"type": "string", "maxLength": 200}, pedido={**TEXT, "description": "assuntos ou estilo que a pessoa quer nos cortes"}),
    "pedir_ajuste": schema(["video_id", "pedido"], video_id=ID, pedido={**TEXT, "description": "o que mudar, nas palavras da pessoa"},
                           versao_base={"type": "integer", "description": "versão de onde partir; sem isto, a última pronta"}),
    "ver_marca": schema(),
    "atualizar_marca": schema(**{k: {"type": "string", "description": d} for k, d in BRAND.items()},
                              font={"type": "string", "enum": ["Montserrat", "Inter", "Poppins", "Anton", "Bebas Neue", "Archivo Black"]},
                              uppercase={"type": "boolean", "description": "legenda em maiúsculas"},
                              pace={"type": "string", "enum": ["calmo", "dinamico", "acelerado"], "description": "ritmo dos cortes"}),
}
TOOLS = {  # nome: (função, título, descrição, só leitura)
    "listar_videos": (list_videos, "Listar vídeos", "Lista os vídeos do editor, do mais novo ao mais antigo, com o estado da última versão.", True),
    "ver_video": (see_video, "Ver vídeo", "Mostra as versões de um vídeo, o que foi feito em cada uma e onde está o arquivo pronto, com a capa. Em vídeo longo, lista os cortes, cada um com o próprio video_id.", True),
    "criar_reel": (create, "Criar reel", "Começa a edição de um vídeo de até 5 minutos.", False),
    "criar_cortes": (create, "Criar cortes", "Tira de 3 a 10 reels verticais de um vídeo longo, de até 90 minutos.", False),
    "pedir_ajuste": (adjust, "Pedir ajuste", "Pede uma mudança por texto em um vídeo já editado. As versões anteriores continuam guardadas.", False),
    "ver_marca": (see_brand, "Ver marca", "Mostra a identidade usada nas edições.", True),
    "atualizar_marca": (update_brand, "Atualizar marca", "Muda a identidade usada nas próximas edições. Envie só os campos que mudam.", False),
}


def call(params):
    name, args = params.get("name"), params.get("arguments") or {}
    if name not in TOOLS:
        return None
    try:
        sch = SCHEMAS[name]
        types = {"string": str, "integer": int, "boolean": bool}
        if not isinstance(args, dict) or any(k not in args for k in sch["required"]) or any(
                k not in sch["properties"] or not isinstance(v, types[sch["properties"][k]["type"]]) for k, v in args.items()):
            raise api.Fail(400, "Parâmetros inválidos para esta ferramenta.")
        if "video_id" in args and not re.fullmatch(api.UUID, args["video_id"]):
            raise api.Fail(400, "video_id inválido.")
        return {"content": [{"type": "text", "text": json.dumps(TOOLS[name][0](args), ensure_ascii=False)}]}
    except api.Fail as e:
        return {"content": [{"type": "text", "text": e.message}], "isError": True}


def handle(msg):
    """Responde uma mensagem JSON-RPC; None quando é notificação."""
    if "id" not in msg:
        return None
    method, params = msg.get("method"), msg.get("params") or {}
    result = None
    if not isinstance(params, dict):
        pass
    elif method == "initialize":
        asked = params.get("protocolVersion")
        result = {"protocolVersion": asked if asked in VERSIONS else VERSIONS[0], "capabilities": {"tools": {}},
                  "serverInfo": {"name": "oslo-editor", "title": "OSLO Video Editor", "version": "2.0.0"}, "instructions": INSTRUCTIONS}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [{"name": n, "title": t, "description": d, "inputSchema": SCHEMAS[n],
                             "annotations": {"title": t, "readOnlyHint": ro, "destructiveHint": False}} for n, (_, t, d, ro) in TOOLS.items()]}
    elif method == "tools/call":
        result = call(params)
    if result is None:
        known = method == "tools/call" or not isinstance(params, dict)
        return {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32602 if known else -32601, "message": "Parâmetros inválidos" if known else "Método desconhecido"}}
    return {"jsonrpc": "2.0", "id": msg["id"], "result": result}
