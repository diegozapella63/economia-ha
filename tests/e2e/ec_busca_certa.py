# 1.110.0, os casos do dono no cartão do item: o preço sem tamanho (a Shopee sem tamanho no título saía «R$ 108,31/L») e o
# fora do comum (um kit) numa linha à parte, fora da economia; o parecido que nunca é o «Mais barato»; o «Procurado em»
# (as lojas que acharam, as que não acharam nada, as que não responderam e a IA no online); e o «Buscando online…» com os
# preços dos sites já na tela. Produtos e marcas inventados.
import asyncio
import json

from playwright.async_api import async_playwright

from api_falsa import URL, ApiFalsa
from base_e2e import check, espera, pagina, resumo, shot

DESINF, SABAO, LEITE = "Desinfetante Serra Azul 360 ml", "Sabao em po Brilhex 1 kg", "Leite Vaca Feliz 1 L"
AZEITE, CHA = "Azeite Serra Azul 500 ml", "Cha Flor 100 g"


def item(nome):
    return "#wish li.item[data-k=\"" + nome.lower() + "\"]"


async def main():
    async with async_playwright() as p:
        api = ApiFalsa("vazio")
        api.estado["config"]["lista"] += [{"produto": n, "compras": []} for n in (DESINF, SABAO, LEITE, AZEITE, CHA)]
        api.estado["ofertas"]["lista"] += [
            {"produto": DESINF, "base": {"quantidade": 0.36, "unidade": "L"}, "a_parte": {"shopee": "tamanho"},
             "precos": {"giassi": 9.9, "angeloni": 10.5, "shopee": {"preco": 38.99, "frete": None, "carrinho": True}}},
            {"produto": SABAO, "base": {"quantidade": 1, "unidade": "kg"}, "precos": {"condor": 39.9}},
            {"produto": LEITE, "base": {"quantidade": 1, "unidade": "L"}, "a_parte": {"mercadolivre": "kit"},
             "precos": {"giassi": 4.49, "angeloni": 4.59, "mercadolivre": {"preco": 30.31, "frete": 0}}},
            {"produto": AZEITE, "base": {"quantidade": 0.5, "unidade": "L"}, "a_parte": {"angeloni": "baixo"}, "precos": {"giassi": 39.9, "angeloni": 3.99}},
            {"produto": CHA, "base": {"quantidade": 0.1, "unidade": "kg"}, "a_parte": {"giassi": "confira"}, "precos": {"giassi": 39.9, "angeloni": 7.9}}]
        api.estado["parecidos"] = {SABAO.lower(): ["Condor"]}
        api.estado["procurados"] = {
            DESINF.lower(): {"achou": ["Giassi", "Angeloni"], "nada": ["Shopee"], "falhou": ["Condor"], "ia": {"mkts": ["Mercado Livre", "Amazon"], "estado": "ok"}},
            SABAO.lower(): {"achou": ["Condor"], "nada": ["Giassi"], "falhou": [], "ia": {"mkts": [], "estado": "sem_online"}},
            LEITE.lower(): {"achou": ["Giassi", "Angeloni"], "nada": [], "falhou": [], "ia": {"mkts": ["Mercado Livre"], "estado": "falhou"}},
            AZEITE.lower(): {"achou": ["Giassi", "Mercado Livre"], "nada": ["Amazon"], "falhou": [], "ia": {"mkts": [], "estado": "pela_api"}},
            CHA.lower(): {"achou": ["Angeloni"], "nada": [], "falhou": [], "ia": {"mkts": [], "estado": "nenhuma"}}}
        b, pg = await pagina(p, escuro=False, abertos=True)
        erros = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        await pg.context.route(URL + "**", api.servir)
        await pg.goto(URL)
        await espera(pg, "() => document.querySelectorAll('#wish li.item').length > 0")

        d = pg.locator(item(DESINF))
        best = await d.locator(".i-best").first.text_content()
        check("Mais barato" in best and "9,90" in best, f"o mais barato é o do tamanho certo ({best.strip()[:60]})")
        ap = await d.locator(".i-aparte").text_content()
        check("Shopee" in ap and "38,99" in ap and "tamanho não informado" in ap, f"a Shopee sem tamanho à parte ({ap.strip()})")
        check(await d.locator(".i-save").count() == 0, "1.130.0: sem o «economia de …» ao lado do nome")
        proc = await d.locator(".i-procurado").text_content()
        check(proc == "Giassi, Angeloni, Shopee (nada), Condor (sem resposta) · Mercado Livre e Amazon pela IA", f"o procurado ({proc})")
        # 1.129.0 (o dono: "essa info precisa estar retraida, abaixo do similares, algo como > Procurado em"): recolhido,
        # com o «Em … · preços de…» dentro
        pd = d.locator("details.i-proc")
        check(await pd.count() == 1 and not await pd.evaluate("x => x.open"), "o Procurado em fechado")
        check((await pd.locator("summary").text_content()).strip() == "Procurado em", "o título é Procurado em")
        check(not await d.locator(".i-procurado").is_visible(), "fechado, a lista das lojas não aparece")
        check(await pd.locator(".i-foot").count() == 1, "o Em … · preços de… dentro do Procurado em")
        await pd.locator("summary").click()
        check(await d.locator(".i-procurado").is_visible(), "aberto, a lista das lojas aparece")
        await d.scroll_into_view_if_needed()
        await shot(pg, "busca-certa-aparte")

        s = pg.locator(item(SABAO))
        best = await s.locator(".i-best").first.text_content()
        check("Parecido" in best and "Mais barato" not in best, f"só o parecido: sem o «Mais barato» ({best.strip()[:50]})")
        proc = await s.locator(".i-procurado").text_content()
        check(proc.endswith("Condor, Giassi (nada) · online pela IA: desligado (Mais › Lojas)"), f"o procurado sem o online ({proc})")

        l = pg.locator(item(LEITE))
        ap = await l.locator(".i-aparte").text_content()
        check("Mercado Livre" in ap and "pode ser um kit" in ap, f"o kit à parte ({ap.strip()})")
        check((await l.locator(".i-procurado").text_content()).endswith("· a IA não respondeu"), "a IA não respondeu")
        # 1.153.0: as lojas online todas pela API não são «a IA desligada», e nenhuma marcada diz isso
        procs = [await pg.locator(item(n)).locator(".i-procurado").text_content() for n in (AZEITE, CHA)]
        check(procs == ["Giassi, Mercado Livre, Amazon (nada)", "Angeloni · nenhuma loja online marcada (Mais › Lojas)"], f"o procurado das lojas pela API e sem nenhuma marcada ({procs})")
        # 1.144.0: o preço baixo demais também fica à parte, com o porquê; o muito diferente do único outro pede para conferir
        a = pg.locator(item(AZEITE))
        best, ap = await a.locator(".i-best").first.text_content(), await a.locator(".i-aparte").text_content()
        check("39,90" in best and "Angeloni" in ap and "3,99" in ap and ap.endswith("preço baixo demais: confira na loja"), f"o preço errado não ganha ({best.strip()[:40]} | {ap.strip()})")
        await a.scroll_into_view_if_needed()
        await shot(pg, "busca-certa-baixo")
        ap = await pg.locator(item(CHA)).locator(".i-aparte").text_content()
        check("Giassi" in ap and ap.endswith("os preços estão muito diferentes: confira"), f"dois preços muito diferentes ({ap.strip()})")

        # o Buscar de novo (1.130.1: o data-buscapreco): os sites acharam e a IA procura no online («Buscando online…»), com os preços dos sites já na tela
        api.respostas["POST api/marcas"] = (200, {"item": DESINF, "generico": False})
        api.respostas["POST api/buscar-itens"] = (202, {"ok": True, "itens": {DESINF: {"estado": "buscando", "msg": ""}}})
        api.respostas["GET api/busca"] = (200, {"rodando": True, "tipo": "itens", "fila": 0, "itens": {DESINF: {"estado": "buscando", "msg": ""}}})
        antes = sum(1 for m, c in api.pedidos if c.startswith("api/estado"))
        await d.locator("[data-buscapreco]").first.click()
        await espera(pg, "() => /Buscando…/.test(document.querySelector('" + item(DESINF).replace('"', '\\"') + " [data-buscapreco]').textContent)", 6000)
        api.respostas["GET api/busca"] = (200, {"rodando": True, "tipo": "itens", "fila": 0, "itens": {DESINF: {"estado": "buscando", "msg": "online"}}})
        await espera(pg, "() => /Buscando online…/.test(document.querySelector('" + item(DESINF).replace('"', '\\"') + " [data-buscapreco]').textContent)", 8000)
        await pg.wait_for_timeout(300)
        depois = sum(1 for m, c in api.pedidos if c.startswith("api/estado"))
        check(depois > antes, f"os sites acharam: a página recarrega já ({antes} → {depois})")
        api.respostas["GET api/busca"] = (200, {"rodando": False, "tipo": "itens", "fila": 0, "itens": {DESINF: {"estado": "pronto", "msg": ""}}})
        await espera(pg, "() => !/Buscando/.test(document.querySelector('" + item(DESINF).replace('"', '\\"') + " [data-buscapreco]').textContent)", 8000)
        check(not erros, f"sem erro na página ({erros[:1]})")
        await b.close()
    resumo()


asyncio.run(main())
