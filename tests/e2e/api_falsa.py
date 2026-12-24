"""A página do add-on com uma API de mentira, servida pelo próprio Chromium (sem servidor nem porta), para os testes de
tela que conferem o que a pessoa vê quando o Home Assistant falha: sem conexão (o pedido cai) ou com a resposta de erro.

    b, pg, api = await abrir_addon(p, modo="cai")      # cada api/* (menos o api/estado) cai
    api.respostas["api/testar-ia"] = (200, {...})        # uma resposta fixa para um caminho (None no lugar do 200: cai)
    api.respostas["PUT api/integracoes"] = (500, {...})  # ou só para um método
    api.respostas["api/ler-lista"] = em_ordem((200, {"status": "lendo"}), (200, {...}))  # uma resposta de cada vez
    api.pedidos                                          # [(método, caminho)] do que a página pediu

O api/estado é o do exemplo embutido na página (a config e as ofertas de exemplo), como se viesse do add-on.
"""
import json
import os
import re

from base_e2e import AQUI, espera, pagina

PAGINA = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "economia", "app", "www", "index.html")
URL = "http://addon.test/"


def em_ordem(*respostas):
    """Uma resposta a cada pedido, na ordem; a última fica para os seguintes."""
    fila = list(respostas)

    def responder(_pedido):
        return fila.pop(0) if len(fila) > 1 else fila[0]
    return responder


def exemplo():
    with open(PAGINA, encoding="utf-8") as f:
        html = f.read()
    return json.loads(re.search(r'<script type="application/json" id="dados">(.*?)</script>', html, re.S).group(1))


class ApiFalsa:
    def __init__(self, modo):
        self.modo = modo  # "cai": o pedido cai (sem conexão); "erro": 500 com {erro}; "vazio": 200 com {}; "pagina": 502 que não é JSON; "sessao": 401 que não é JSON
        self.respostas = {}
        self.pedidos = []
        ex = exemplo()
        cfg = dict(ex["config_exemplo"], cep="01001000")  # um CEP inventado: o Buscar e o Comparar vão à API
        self.estado = {"config": cfg, "ofertas": ex, "usuario": "Ana"}  # o nome, como o X-Remote-User-Display-Name

    async def servir(self, route):
        url = route.request.url
        caminho = url[len(URL):].split("#")[0]
        base = caminho.split("?")[0]
        if not base:
            with open(PAGINA, "rb") as f:
                await route.fulfill(body=f.read(), content_type="text/html")
            return
        if base.startswith("fonts/"):  # a letra do app: sem ela, cada máquina mede com a dela (a do Linux é bem mais larga)
            with open(os.path.join(os.path.dirname(PAGINA), *base.split("/")), "rb") as f:
                await route.fulfill(body=f.read(), content_type="font/woff")
            return
        self.pedidos.append((route.request.method, caminho))
        metodo = route.request.method
        for chave in (f"{metodo} {caminho}", f"{metodo} {base}", caminho, base):
            if chave in self.respostas:
                r = self.respostas[chave]
                st, corpo = r(route.request) if callable(r) else r
                if st is None:
                    await route.abort()
                else:
                    await route.fulfill(status=st, body=json.dumps(corpo), content_type="application/json")
                return
        if base == "api/estado":
            await route.fulfill(body=json.dumps(self.estado), content_type="application/json")
        elif not base.startswith("api/") or self.modo == "cai":
            await route.abort()
        elif self.modo == "erro":
            await route.fulfill(status=500, body=json.dumps({"erro": "O Home Assistant de teste recusou."}), content_type="application/json")
        elif self.modo == "pagina":  # 1.144.0: o que o Home Assistant responde enquanto o app reinicia
            await route.fulfill(status=502, body="502: Bad Gateway", content_type="text/plain")
        elif self.modo == "sessao":  # 1.144.0: e quando a sessão dele acabou (a aba aberta desde ontem)
            await route.fulfill(status=401, body="401: Unauthorized", content_type="text/plain")
        else:
            await route.fulfill(body="{}", content_type="application/json")


async def abrir_addon(p, modo="cai", **kw):
    api = ApiFalsa(modo)
    b, pg = await pagina(p, **kw)
    await pg.context.route(URL + "**", api.servir)
    await pg.goto(URL)
    await espera(pg, "() => document.querySelectorAll('#wish > li').length > 0")
    return b, pg, api
