"""Vetores de sentido (embeddings) para comparar nomes de produto pelo sentido, não pelas letras.

Dois caminhos, o mesmo resultado ({"modelo", "dim", "vetores"}):
- pelo CorrerIA (a central da casa, «Embeddings pelo CorrerIA v1»): share/correria/central.json diz o endereço
  (`url`, de reserva `ip_url`) e a rota; o app manda a chave que já grava no share/<app>/correria.json;
- pela chave do Gemini (Google AI Studio): batchEmbedContents, com o x-goog-api-key. 1.121.0 (o dono: "pode tirar fora,
  ou usa do correria ou não usa"): o app usa só o CorrerIA; este caminho fica só para a calibragem à mão
  (tests/ia/embeddings.py, com a chave numa variável).

Só a biblioteca padrão e nada do app: pode ser copiado igual para os outros apps da família (tools/iguais.py). Quem
chama guarda os vetores (Cache) e decide o que fazer quando dá erro (a comparação pelas letras, sem quebrar).
"""
import base64
import hashlib
import json
import math
import os
import struct
import threading
import urllib.error
import urllib.request

MODELO = "gemini-embedding-001"  # o estável de embeddings do Gemini; trocar aqui troca em tudo (o cache refaz sozinho)
DIM = 768
TIPO = "SEMANTIC_SIMILARITY"
LOTE = 100  # o máximo de textos por pedido, nos dois caminhos
MAX_TEXTO = 2000
GEMINI = "https://generativelanguage.googleapis.com/v1beta"  # SENTIDO_GEMINI no ambiente troca (os testes)
_SEM_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # a central fica dentro do Home Assistant


class ErroSentido(Exception):
    """codigo: o HTTP (401, 403, 429, 503…) ou None (sem conexão); espera: os segundos para tentar de novo (429)."""

    def __init__(self, msg, codigo=None, espera=None):
        super().__init__(msg)
        self.codigo, self.espera = codigo, espera


def texto_limpo(t):
    return " ".join(str(t or "").split())[:MAX_TEXTO]


def chave_cache(modelo, dim, texto):
    """sha256 do modelo, da dimensão e do texto normalizado (minúsculas, espaços simples)."""
    return hashlib.sha256(f"{modelo}\n{dim}\n{texto_limpo(texto).lower()}".encode("utf-8")).hexdigest()


def unitario(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def cosseno(a, b):
    """Os vetores já unitários (Cache.poe guarda assim): o produto escalar."""
    return sum(x * y for x, y in zip(a, b))


def _espera(e, padrao=30):
    try:
        d = json.loads(e.read(20000).decode("utf-8") or "{}")
    except (OSError, ValueError):
        d = {}
    try:
        s = float((d if isinstance(d, dict) else {}).get("espera") or e.headers.get("Retry-After") or padrao)
    except (TypeError, ValueError):
        s = padrao
    return max(1.0, min(s, 3600.0)), d if isinstance(d, dict) else {}


def pelo_gemini(textos, chave, modelo=MODELO, dim=DIM, timeout=20):
    """A chave do Gemini (só a calibragem à mão, tests/ia/embeddings.py): um batchEmbedContents (até LOTE textos).
    → (modelo, [vetores])."""
    corpo = {"requests": [{"model": f"models/{modelo}", "content": {"parts": [{"text": texto_limpo(t)}]}, "taskType": TIPO,
                           "outputDimensionality": dim} for t in textos[:LOTE]]}
    base = os.environ.get("SENTIDO_GEMINI") or GEMINI
    req = urllib.request.Request(f"{base}/models/{modelo}:batchEmbedContents", data=json.dumps(corpo).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": chave})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read(20_000_000).decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise ErroSentido("O Gemini pediu para esperar (limite da chave).", 429, _espera(e)[0]) from e
        if e.code in (400, 401, 403):
            raise ErroSentido(f"O Gemini recusou a chave ({e.code}). Confira a chave no Google AI Studio.", e.code) from e
        raise ErroSentido(f"O Gemini respondeu com erro {e.code}.", e.code) from e
    except (OSError, ValueError) as e:
        raise ErroSentido("Sem conexão com o Gemini.") from e
    vs = [x.get("values") for x in (d.get("embeddings") or []) if isinstance(x, dict)]
    if len(vs) != len(corpo["requests"]) or not all(isinstance(v, list) and v for v in vs):
        raise ErroSentido("O Gemini respondeu sem os vetores.")
    return modelo, vs


def pelo_correria(textos, central, chave, app, timeout=20):
    """A central do CorrerIA: POST <url><rota> (de reserva o ip_url) com a chave do app. → (modelo, [vetores])."""
    emb = (central or {}).get("embeddings") if isinstance(central, dict) else None
    if not isinstance(emb, dict) or not str(emb.get("rota") or "").startswith("/"):
        raise ErroSentido("O CorrerIA ainda não tem a chave do Gemini.", 503)
    corpo = json.dumps({"textos": [texto_limpo(t) for t in textos[:LOTE]], "tipo": TIPO}).encode("utf-8")
    ultimo = ErroSentido("Sem conexão com o CorrerIA.")
    for base in (central.get("url"), central.get("ip_url")):
        if not str(base or "").startswith(("http://", "https://")):
            continue
        req = urllib.request.Request(str(base).rstrip("/") + emb["rota"], data=corpo, method="POST",
                                     headers={"Content-Type": "application/json", "Authorization": "Bearer " + str(chave), "X-App": app})
        try:
            with _SEM_PROXY.open(req, timeout=timeout) as r:
                d = json.loads(r.read(20_000_000).decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            espera, d = _espera(e)
            if e.code in (401, 403):
                raise ErroSentido("O CorrerIA recusou o pedido: a chave não confere ou a central está desligada no CorrerIA.", e.code) from e
            if e.code == 429:
                raise ErroSentido("O CorrerIA pediu para esperar.", 429, espera) from e
            raise ErroSentido(str(d.get("erro") or f"O CorrerIA respondeu com erro {e.code}."), e.code) from e
        except (OSError, ValueError):
            continue
        vs = d.get("vetores") if isinstance(d, dict) else None
        if not isinstance(vs, list) or len(vs) != len(textos[:LOTE]) or not all(isinstance(v, list) and v for v in vs):
            raise ErroSentido("O CorrerIA respondeu sem os vetores.")
        return str(d.get("modelo") or emb.get("modelo") or MODELO), vs
    raise ultimo


class Cache:
    """Os vetores já pedidos, em /data (600): {"versao": 1, "v": {sha256: base64 de float16}}, os mais novos no fim
    (MAX entradas). Cada nome é pedido uma vez por modelo e dimensão."""
    MAX = 4000

    def __init__(self, arq):
        self.arq, self.trava, self.d = arq, threading.Lock(), None

    def _ler(self):
        if self.d is None:
            try:
                with open(self.arq, encoding="utf-8") as f:
                    d = json.load(f)
                self.d = d["v"] if isinstance(d, dict) and isinstance(d.get("v"), dict) else {}
            except (OSError, ValueError):
                self.d = {}
        return self.d

    def pega(self, modelo, dim, texto):
        b = self._ler().get(chave_cache(modelo, dim, texto))
        if not b:
            return None
        try:
            raw = base64.b64decode(b, validate=True)
            return list(struct.unpack(f"<{len(raw) // 2}e", raw)) or None
        except (ValueError, struct.error):
            return None

    def poe(self, modelo, dim, pares):
        with self.trava:
            d = self._ler()
            for texto, v in pares:
                k = chave_cache(modelo, dim, texto)
                d.pop(k, None)
                d[k] = base64.b64encode(struct.pack(f"<{len(v)}e", *unitario(v))).decode("ascii")
            for k in list(d)[:-self.MAX]:
                del d[k]
            tmp = self.arq + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"versao": 1, "v": d}, f)
            try:
                os.chmod(tmp, 0o600)
            except OSError:
                pass
            os.replace(tmp, self.arq)


def vetores(textos, pedir, cache, modelo, dim=DIM):
    """{texto: vetor unitário} de todos os textos: os do cache e, os que faltam, por pedir(lote) → (modelo, vetores), de
    LOTE em LOTE. modelo: o que o caminho usa (o do CorrerIA vem na resposta; muda a chave do cache). Erro: ErroSentido."""
    unicos = list(dict.fromkeys(texto_limpo(t) for t in textos if texto_limpo(t)))
    out, faltam = {}, []
    for t in unicos:
        v = cache.pega(modelo, dim, t)
        (out.__setitem__(t, v) if v else faltam.append(t))
    for i in range(0, len(faltam), LOTE):
        lote = faltam[i:i + LOTE]
        mod, vs = pedir(lote)
        cache.poe(mod, dim, list(zip(lote, vs)))
        for t, v in zip(lote, vs):
            out[t] = unitario(v)
    return out
