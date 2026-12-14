"""Uma pergunta com a busca do Google, pelo Gemini (chave própria) ou pela central do CorrerIA («Buscar pelo CorrerIA
v1»). Só biblioteca padrão e nada do app, como o sentido.py: pode virar um arquivo igual nos apps que quiserem.

- pelo_gemini(pergunta, instrucoes, chave): POST <GEMINI>/models/<MODELO>:generateContent com a ferramenta google_search;
  as fontes vêm do groundingMetadata.groundingChunks.
- pelo_correria(pergunta, instrucoes, central, chave, app): POST <url><rota> (de reserva o ip_url), com a chave do app
  (Authorization: Bearer) e X-App; {"pergunta", "instrucoes", "formato": "json"} → {"texto", "dados"?, "fontes", "modelo"}.

Os dois devolvem {"texto", "dados" (o JSON da resposta, ou None), "fontes": [{"titulo", "url"}], "modelo"}; os erros
são sentido.ErroSentido (com o código e, no 429, a espera em segundos)."""
import json
import os
import re
import urllib.error
import urllib.request

from sentido import _SEM_PROXY, ErroSentido, _espera

MODELO = "gemini-2.5-flash"  # o que aceita a busca do Google no plano gratuito; trocar aqui troca em tudo
GEMINI = "https://generativelanguage.googleapis.com/v1beta"  # BUSCA_GEMINI no ambiente troca (os testes)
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


def pelo_gemini(pergunta, instrucoes, chave, modelo=MODELO, timeout=60):
    base = os.environ.get("BUSCA_GEMINI") or GEMINI
    corpo = {"contents": [{"role": "user", "parts": [{"text": str(pergunta)[:MAX_PERGUNTA]}]}],
             "systemInstruction": {"parts": [{"text": str(instrucoes)[:MAX_PERGUNTA]}]},
             "tools": [{"google_search": {}}]}
    req = urllib.request.Request(f"{base}/models/{modelo}:generateContent", data=json.dumps(corpo).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": str(chave)})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read(5_000_000).decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        espera, _ = _espera(e)
        if e.code == 429:
            raise ErroSentido("O Gemini pediu para esperar (a cota acabou por agora).", 429, espera) from e
        if e.code in (400, 401, 403):
            raise ErroSentido(f"O Gemini recusou a chave ({e.code}). Confira a chave no Google AI Studio.", e.code) from e
        raise ErroSentido(f"O Gemini respondeu com erro {e.code}.", e.code) from e
    except (OSError, ValueError) as e:
        raise ErroSentido("Sem conexão com o Gemini.") from e
    cand = (d.get("candidates") or [None])[0] if isinstance(d, dict) else None
    if not isinstance(cand, dict):
        raise ErroSentido("O Gemini respondeu sem o texto.")
    partes = ((cand.get("content") or {}).get("parts") or []) if isinstance(cand.get("content"), dict) else []
    texto = "".join(str(p.get("text") or "") for p in partes if isinstance(p, dict)).strip()
    if not texto:
        raise ErroSentido("O Gemini respondeu sem o texto.")
    chunks = (cand.get("groundingMetadata") or {}).get("groundingChunks") or [] if isinstance(cand.get("groundingMetadata"), dict) else []
    fontes = _fontes([{"titulo": (c.get("web") or {}).get("title"), "url": (c.get("web") or {}).get("uri")}
                      for c in chunks if isinstance(c, dict) and isinstance(c.get("web"), dict)])
    return {"texto": texto, "dados": dados_do_texto(texto), "fontes": fontes, "modelo": modelo}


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
