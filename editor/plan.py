"""O DeepSeek decide a edição (JSON); aqui o pedido é montado e a resposta é validada antes de virar vídeo."""
import json
import math
import os
import re
import urllib.error
import urllib.request
from textwrap import shorten

import db
from engine import END

MODEL = "deepseek-v4-pro"
URL = os.environ.get("DEEPSEEK_URL", "https://api.deepseek.com/chat/completions")
MAX_OUT = 120.0
FPS = 30
MARGIN = 10  # segundos em volta do corte que um ajuste pode usar
CUT_MIN, CUT_MAX = 15, 110
FONTS = ("Montserrat", "Inter", "Poppins", "Anton", "Bebas Neue", "Archivo Black")

SYSTEM = """Você é o editor de vídeo da OSLO. Edita reels verticais de até 120 segundos. Decide cortes, zoom, legenda e textos na tela. Responda só com um objeto json.

Formato:
{"message": "o que você fez, em 1 a 3 frases, para o dono do vídeo",
 "title": "título curto do reel",
 "cover": "Tema em *até* 6 palavras",
 "segments": [{"start": 0.0, "end": 3.2, "zoom_from": 1.0, "zoom_to": 1.12, "focus_x": 0.5, "focus_y": 0.4}],
 "caption": {"enabled": true, "color": "#FFFFFF", "highlight": "#FFD400", "font": "Montserrat", "size": 84, "uppercase": true, "words_per_line": 3},
 "word_fixes": {"12": "OSLO"},
 "overlays": [{"text": "O erro que custa caro", "start": 0.0, "end": 2.5}],
 "music": {"enabled": true, "volume": 0.12},
 "logo": true,
 "ending": false}

Regras:
- segments são trechos do vídeo bruto, em segundos do bruto, na ordem de montagem. A soma não passa de 120 segundos.
- Corte silêncios, hesitações, repetições e tomadas erradas. Não corte no meio de uma palavra nem mude o sentido do que foi dito.
- Zoom: 1.0 é sem zoom e 1.6 é o máximo. zoom_to maior que zoom_from aproxima (zoom in); menor, afasta (zoom out). Valores iguais acima de 1 dão um corte seco aproximado. Alterne zoom in, zoom out e cortes secos para dar ritmo; em geral fique entre 1.0 e 1.25.
- Ritmo calmo: trechos de 4 a 8 s e zoom até 1.1. Dinâmico: 2 a 5 s e zoom até 1.2. Acelerado: 1 a 3 s e zoom até 1.3. Uma fala contínua pode ser dividida em trechos seguidos só para mudar o zoom.
- O vídeo sai sempre vertical, com a tela cheia. A câmera já acompanha sozinha o rosto de quem está falando: mantenha focus_x 0.5 e focus_y 0.4. Só mude focus_x (0 é a esquerda, 1 é a direita) quando a pessoa pedir outro enquadramento, porque isso desliga a câmera automática no trecho.
- cover é o texto da capa: até 6 palavras, com a mais forte entre *asteriscos*. Tem de ser fiel à fala.
- ending: true termina em fade e numa tela com o logo da marca.
- word_fixes corrige a grafia de palavras transcritas errado. A chave é o índice da palavra. Use o vocabulário da marca. Nunca troque o que foi dito, a menos que a pessoa peça.
- overlays são textos curtos acima da legenda (até 60 caracteres), com tempos do vídeo EDITADO. Use no máximo 3: gancho no início e, se a marca tiver, a chamada final. Sem emoji. Não invente dados nem promessas que não estão na fala.
- A legenda fica sempre na parte de baixo.
- Em um ajuste, parta do plano atual, mude só o que foi pedido e devolva o plano completo. Se o pedido não for possível com estes campos, diga isso em message e mantenha o plano."""


class PlanError(Exception):
    pass


class AiError(Exception):
    """Problema com a conta do DeepSeek ou com a internet: a mensagem é mostrada para a pessoa."""


def key():
    f = db.DATA / "chave-deepseek.txt"
    return os.environ.get("DEEPSEEK_API_KEY") or (f.read_text().strip() if f.exists() else "")


def _call(url, token, body=None):
    req = urllib.request.Request(url, body and json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise AiError({401: "O DeepSeek recusou a chave. Confira em Chave de IA se ela foi colada inteira.", 402: "A sua conta do DeepSeek está sem saldo. Coloque crédito e envie o pedido de novo.",
                       429: "O DeepSeek está limitando os seus pedidos. Espere um minuto e tente de novo."}.get(e.code, f"O DeepSeek não respondeu agora (erro {e.code}). Tente de novo em alguns minutos.")) from e
    except OSError as e:
        raise AiError("Não foi possível falar com o DeepSeek. Confira a internet e tente de novo.") from e


def check(token):
    _call(URL.replace("/chat/completions", "/models"), token)


def ask(messages):
    body = {"model": MODEL, "messages": messages, "response_format": {"type": "json_object"}, "max_tokens": 16000,
            "thinking": {"type": "disabled"}, "temperature": 0.4}
    return _call(URL, key(), body)["choices"][0]["message"]["content"]


def _num(v, lo, hi, default):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        return default
    return min(max(float(v), lo), hi)


def _hex(v, default):
    return v if isinstance(v, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", v) else default


def _dict(v):
    return v if isinstance(v, dict) else {}


def _list(v):
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def _bool(v, default):
    return v if isinstance(v, bool) else default


def _snap(t, words, side):
    """Se o corte cai dentro de uma palavra, leva para a borda dela."""
    for w in words:
        if w["s"] < t < w["e"]:
            if side == "start":
                return w["s"] if t - w["s"] <= (w["e"] - w["s"]) / 2 else w["e"]
            return w["e"] if t - w["s"] >= (w["e"] - w["s"]) / 2 else w["s"]
    return t


def normalize(raw, brand, words, duration, bounds=None, cut=False):
    """Resposta da IA não é confiável: limita tudo ao que o motor aceita."""
    if not isinstance(raw, dict):
        raise PlanError("resposta não é um objeto")
    lo, hi = bounds or (0, duration)
    ending = _bool(raw.get("ending"), cut)
    top = MAX_OUT - (END if ending else 0)
    segs, total = [], 0.0
    for sg in _list(raw.get("segments")):
        s = _snap(_num(sg.get("start"), lo, hi, lo), words, "start")
        e = _snap(_num(sg.get("end"), lo, hi, lo), words, "end")
        n = math.floor((min(e, hi) - s) * FPS + 1e-6)  # duração em quadros inteiros: áudio e vídeo não descolam
        n = min(n, math.floor((top - total) * FPS + 1e-6))
        if n < 6:
            continue
        s = round(s, 3)
        segs.append({"start": s, "end": s + n / FPS,
                     "zoom_from": round(_num(sg.get("zoom_from"), 1, 1.6, 1), 3),
                     "zoom_to": round(_num(sg.get("zoom_to"), 1, 1.6, 1), 3),
                     "focus_x": round(_num(sg.get("focus_x"), 0, 1, 0.5), 3),
                     "focus_y": round(_num(sg.get("focus_y"), 0, 1, 0.4), 3)})
        total += n / FPS
    if not segs:
        raise PlanError("nenhum trecho válido")
    cap, mus = _dict(raw.get("caption")), _dict(raw.get("music"))
    overlays = []
    for o in _list(raw.get("overlays"))[:6]:
        s, e = _num(o.get("start"), 0, total, 0), _num(o.get("end"), 0, total, 0)
        text = shorten(str(o.get("text") or ""), 120, placeholder="")
        if text and e - s >= 0.3:
            overlays.append({"text": text, "start": round(s, 2), "end": round(e, 2)})
    fixes = {str(k): str(v).strip()[:60] for k, v in _dict(raw.get("word_fixes")).items()
             if str(k).isdecimal() and int(k) < len(words) and str(v).strip()}
    return {
        "title": shorten(str(raw.get("title") or ""), 80, placeholder=""),
        "cover": shorten(str(raw.get("cover") or raw.get("title") or ""), 60, placeholder=""),
        "segments": segs,
        "caption": {"enabled": _bool(cap.get("enabled"), True), "color": _hex(cap.get("color"), brand["color_text"]),
                    "highlight": _hex(cap.get("highlight"), brand["color_highlight"]),
                    "font": cap.get("font") if cap.get("font") in FONTS else brand["font"],
                    "size": round(_num(cap.get("size"), 48, 130, 84)),
                    "uppercase": _bool(cap.get("uppercase"), brand["uppercase"]),
                    "words_per_line": round(_num(cap.get("words_per_line"), 1, 6, 3)),
                    "title_color": _contrast(brand["color_box"]), "box": brand["color_box"]},
        "word_fixes": fixes,
        "overlays": overlays,
        "music": {"enabled": _bool(mus.get("enabled"), True), "volume": round(_num(mus.get("volume"), 0, 1, 0.12), 3)},
        "logo": _bool(raw.get("logo"), True),
        "ending": ending,
    }


def _contrast(hex_):
    r, g, b = (int(hex_[i:i + 2], 16) for i in (1, 3, 5))
    return "#0A0A0A" if 0.299 * r + 0.587 * g + 0.114 * b > 150 else "#FFFFFF"


def apply_fixes(words, plan):
    return [{**w, "w": plan["word_fixes"].get(str(i), w["w"])} for i, w in enumerate(words)]


def make_plan(brand, info, words, prompt, current=None, history=(), brief=None):
    """Devolve (plano normalizado, mensagem para a pessoa)."""
    bounds = None
    if brief:  # o ajuste pode buscar um pouco antes ou depois do trecho escolhido
        extra = MARGIN if current else 0
        bounds = max(brief["start"] - extra, 0), min(brief["end"] + extra, info["duration"])
    ctx = {
        "marca": {k: brand[k] for k in ("name", "segment", "audience", "tone", "vocabulary", "cta", "notes", "color_text",
                                        "color_highlight", "font", "uppercase", "pace")},
        "tem_logo": bool(brand.get("logo_key")), "tem_musica": bool(brand.get("music_key")),
        "video": {k: info[k] for k in ("duration", "width", "height")},
    }
    transcript = "\n".join(f"{i}|{w['s']}|{w['e']}|{w['w']}" for i, w in enumerate(words)) or "(sem fala)"
    if brief:
        ctx["corte"] = {**{k: brief[k] for k in ("title", "cover", "hook", "why")}, "start": bounds[0], "end": bounds[1]}
    user = f"Contexto:\n{json.dumps(ctx, ensure_ascii=False)}\n\nTranscrição (índice|início|fim|palavra):\n{transcript}\n\n"
    if current:
        user += (f"Plano atual:\n{json.dumps(current, ensure_ascii=False)}\n\nPedidos anteriores, já aplicados:\n"
                 + "\n".join(f"- {h}" for h in history if h) + f"\n\nAjuste pedido agora:\n{prompt}")
    else:
        if brief:
            user += ("Este reel é um corte de um vídeo longo. Use só o intervalo de corte.start a corte.end, mantenha a ideia completa do começo ao fim, "
                     "ponha corte.hook como primeiro overlay (0 a 3 s), use corte.cover na capa e ending true.\n")
        user += f"Crie a primeira edição. Orientação da pessoa:\n{prompt or '(nenhuma: use a marca e o conteúdo)'}"
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
    for attempt in range(2):  # a API pode devolver conteúdo vazio mesmo com finish_reason=stop
        try:
            raw = json.loads(ask(messages))
            return normalize(raw, brand, words, info["duration"], bounds, bool(brief)), str(raw.get("message") or "Edição pronta.")[:600]
        except (json.JSONDecodeError, TypeError, PlanError) as e:
            print("plano inválido", attempt, repr(e))
    raise PlanError("a IA não devolveu um plano válido")


CUTS_SYSTEM = """Você é o editor de cortes da OSLO. Lê a transcrição de um vídeo longo e escolhe os trechos que funcionam sozinhos como reel. Responda só com um objeto json.

Formato:
{"cuts": [{"from": 12, "to": 31, "score": 8.5, "title": "título curto", "cover": "Tema em *até* 6 palavras", "hook": "gancho de até 60 caracteres para os 3 primeiros segundos", "why": "por que este trecho funciona, em 1 frase"}]}

Regras:
- from e to são os números da primeira e da última frase do corte. Cada corte tem de 20 a 90 segundos.
- Procure opinião forte, número surpreendente, história com virada, erro comum com solução, resposta direta a uma dor do público, momento emocional ou engraçado.
- Dê nota de 0 a 10 pela média de: gancho (os 3 primeiros segundos prendem sem contexto), autossuficiência (faz sentido sem o resto do vídeo), valor (quem assiste leva algo), marca (combina com o que a marca comunica) e final (termina numa conclusão, não no meio).
- Comece no início de uma ideia, nunca no meio de uma frase nem com uma referência ao que veio antes. Termine quando a ideia fecha.
- Nunca escolha publicidade, patrocínio, cupom, pedido de inscrição, vinheta ou conversa de bastidor.
- Cortes não se sobrepõem nem repetem a mesma ideia.
- title, cover e hook são fiéis à fala. Não invente fatos, números nem preços. Sem emoji.
- Devolva a quantidade pedida, do melhor para o pior. Se o vídeo não tiver tantos trechos bons, devolva menos."""


def sentences(words):
    """Frases da transcrição: a unidade em que um corte começa e termina."""
    out = []
    for w in words:
        if out and not (out[-1]["text"][-1] in ".?!" or w["s"] - out[-1]["e"] > 0.8 or out[-1]["e"] - out[-1]["s"] > 15):
            out[-1]["text"] += " " + w["w"]
            out[-1]["e"] = w["e"]
        else:
            out.append({"s": w["s"], "e": w["e"], "text": w["w"]})
    return out


def pick_cuts(raw, lines, n):
    """Confere os cortes da IA: tamanho, ordem e nenhuma sobreposição."""
    out = []
    score = lambda c: _num(c.get("score"), 0, 10, 0)
    for c in sorted(_list(raw.get("cuts") if isinstance(raw, dict) else None), key=score, reverse=True):
        a, b = c.get("from"), c.get("to")
        if type(a) is not int or type(b) is not int or not 0 <= a <= b < len(lines):
            continue
        while b > a and lines[b]["e"] - lines[a]["s"] > CUT_MAX:
            b -= 1
        s, e = lines[a]["s"], lines[b]["e"]
        if not CUT_MIN <= e - s <= CUT_MAX or any(s < o["end"] and e > o["start"] for o in out):
            continue
        out.append({"start": max(round(s - 0.1, 2), 0), "end": round(e + 0.2, 2), "score": score(c),
                    **{k: shorten(str(c.get(k) or ""), m, placeholder="") for k, m in (("title", 80), ("cover", 60), ("hook", 80), ("why", 300))}})
    return out[:n]


def choose_cuts(brand, words, n, prompt):
    lines = sentences(words)
    ctx = {k: brand[k] for k in ("name", "segment", "audience", "tone", "vocabulary", "notes")}
    user = (f"Marca:\n{json.dumps(ctx, ensure_ascii=False)}\n\nFrases (número|início|fim|texto):\n"
            + "\n".join(f"{i}|{x['s']}|{x['e']}|{x['text']}" for i, x in enumerate(lines))
            + f"\n\nQuantidade de cortes: {n}\nOrientação da pessoa:\n{prompt or '(nenhuma: use a marca e o conteúdo)'}")
    messages, best = [{"role": "system", "content": CUTS_SYSTEM}, {"role": "user", "content": user}], []
    for attempt in range(2):
        try:
            answer = ask(messages)
            got = pick_cuts(json.loads(answer), lines, n)
        except (json.JSONDecodeError, TypeError) as e:
            print("cortes inválidos", attempt, repr(e))
            continue
        best = max(best, got, key=len)
        if len(best) == n:
            break
        messages = messages[:2] + [{"role": "assistant", "content": answer}, {"role": "user", "content":
                    f"Só {len(got)} cortes valeram: cada um precisa ter de 20 a 90 segundos, sem sobreposição. Devolva a lista inteira de novo, com {n} se houver trechos bons."}]
    if not best:
        raise PlanError("nenhum corte válido")
    return best
