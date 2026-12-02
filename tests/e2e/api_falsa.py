"""A página do add-on com uma API de mentira, servida pelo próprio Chromium (sem servidor nem porta), para os testes de
tela que conferem o que a pessoa vê quando o Home Assistant falha: sem conexão (o pedido cai) ou com a resposta de erro.

    b, pg, api = await abrir_addon(p, modo="cai")      # cada api/* (menos o api/estado) cai
    api.respostas["api/testar-ia"] = (200, {...})        # uma resposta fixa para um caminho
    api.pedidos                                          # [(método, caminho)] do que a página pediu

O api/estado é o do exemplo embutido na página (a config e as ofertas de exemplo), como se viesse do add-on.
"""
import json
import os
import re

from base_e2e import AQUI, espera, pagina

PAGINA = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "economia", "app", "www", "index.html")
URL = "http://addon.test/"


def exemplo():
    with open(PAGINA, encoding="utf-8") as f:
        html = f.read()
    return json.loads(re.search(r'<script type="application/json" id="dados">(.*?)</script>', html, re.S).group(1))


class ApiFalsa:
    def __init__(self, modo):
        self.modo = modo  # "cai": o pedido cai (sem conexão); "erro": 500 com {erro}; "vazio": 200 com {}
        self.respostas = {}
        self.pedidos = []
        ex = exemplo()
        cfg = dict(ex["config_exemplo"], cep="89216120")  # um CEP inventado: o Buscar e o Comparar vão à API
        self.estado = {"config": cfg, "ofertas": ex, "usuario": {"nome": "Ana"}}

    async def servir(self, route):
        url = route.request.url
        caminho = url[len(URL):].split("#")[0]
        base = caminho.split("?")[0]
        if not base:
            with open(PAGINA, "rb") as f:
                await route.fulfill(body=f.read(), content_type="text/html")
            return
        self.pedidos.append((route.request.method, caminho))
        for chave in (caminho, base):
            if chave in self.respostas:
                st, corpo = self.respostas[chave]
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
        else:
            await route.fulfill(body="{}", content_type="application/json")


async def abrir_addon(p, modo="cai", **kw):
    api = ApiFalsa(modo)
    b, pg = await pagina(p, **kw)
    await pg.context.route(URL + "**", api.servir)
    await pg.goto(URL)
    await espera(pg, "() => document.querySelectorAll('#wish > li').length > 0")
    return b, pg, api
