"""Uma pergunta com a busca do Google, pelo Gemini da central do CorrerIA («Buscar pelo CorrerIA v1»). Só biblioteca
padrão e nada do app, como o sentido.py: pode virar um arquivo igual nos apps que quiserem. 1.121.0 (o dono: "pode tirar
fora, ou usa do correria ou não usa"): saiu o caminho da chave própria do Gemini (o pelo_gemini).

- pelo_correria(pergunta, instrucoes, central, chave, app): POST <url><rota> (de reserva o ip_url), com a chave do app
  (Authorization: Bearer) e X-App; {"pergunta", "instrucoes", "formato": "json"} → {"texto", "dados"?, "fontes", "modelo"}.

Devolve {"texto", "dados" (o JSON da resposta, ou None), "fontes": [{"titulo", "url"}], "modelo"}; os erros são
sentido.ErroSentido (com o código e, no 429, a espera em segundos)."""
import json
import re
import urllib.error
import urllib.request

from sentido import _SEM_PROXY, ErroSentido, _espera

MAX_PERGUNTA = 2000
MAX_FONTES = 6


def dados_do_texto(texto):
    """O primeiro objeto JSON do texto (a busca do Google não deixa pedir a resposta em JSON puro)."""
    t = str(texto or "")
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", t, re.S)
    for bruto in ([m.group(1)] if m else []) + [t[t.find("{"):t.rfind("}") + 1]] if "{" in t else []:
        try:
            d = json.loads(bruto)
        except ValueError:
            continue
        if isinstance(d, dict):
            return d
    return None


def _fontes(lista):
    out, vistos = [], set()
    for f in lista or []:
        if not isinstance(f, dict):
            continue
        u, t = str(f.get("url") or "").strip(), " ".join(str(f.get("titulo") or "").split())[:120]
        if u.startswith(("http://", "https://")) and u not in vistos:
            vistos.add(u)
            out.append({"titulo": t or u.split("/")[2], "url": u[:2000]})
    return out[:MAX_FONTES]


def pelo_correria(pergunta, instrucoes, central, chave, app, timeout=90):
    bus = (central or {}).get("buscar") if isinstance(central, dict) else None
    if not isinstance(bus, dict) or not str(bus.get("rota") or "").startswith("/"):
        raise ErroSentido("O CorrerIA ainda não busca na web.", 503)
    corpo = json.dumps({"pergunta": str(pergunta)[:MAX_PERGUNTA], "instrucoes": str(instrucoes)[:MAX_PERGUNTA], "formato": "json"}).encode("utf-8")
    for base in (central.get("url"), central.get("ip_url")):
        if not str(base or "").startswith(("http://", "https://")):
            continue
        req = urllib.request.Request(str(base).rstrip("/") + bus["rota"], data=corpo, method="POST",
                                     headers={"Content-Type": "application/json", "Authorization": "Bearer " + str(chave), "X-App": app})
        try:
            with _SEM_PROXY.open(req, timeout=timeout) as r:
                d = json.loads(r.read(5_000_000).decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            espera, d = _espera(e)
            if e.code in (401, 403):
                raise ErroSentido("O CorrerIA recusou o pedido: a chave não confere ou a central está desligada no CorrerIA.", e.code) from e
            if e.code == 429:
                raise ErroSentido("O CorrerIA pediu para esperar.", 429, espera) from e
            raise ErroSentido(str(d.get("erro") or f"O CorrerIA respondeu com erro {e.code}."), e.code) from e
        except (OSError, ValueError):
            continue
        texto = str((d or {}).get("texto") or "").strip() if isinstance(d, dict) else ""
        if not texto and not isinstance((d or {}).get("dados"), dict):
            raise ErroSentido("O CorrerIA respondeu sem o texto.")
        dados = d.get("dados") if isinstance(d.get("dados"), dict) else dados_do_texto(texto)
        return {"texto": texto, "dados": dados, "fontes": _fontes(d.get("fontes")), "modelo": str(d.get("modelo") or bus.get("modelo") or "")}
    raise ErroSentido("Sem conexão com o CorrerIA.")
