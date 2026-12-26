# EconomIA 1.153.0 (EC-R45): o Mercado Livre pelo SerpApi, da busca à tela, sem IA: o Buscar ofertas põe o preço no Agora, com o
# frete grátis e o link do anúncio (a propaganda, o usado e o de outro produto ficam de fora); em Mais › Lojas › Online, o Preço pela
# API e o Testar agora com o exemplo; desligado no Mais fontes de preço, a busca não pergunta mais. 390 px escuro, 320 px claro e
# 1280 px claro; o SerpApi é de mentira.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, abre_acoes, abrir_fontes, abrir_mais, check, espera, pagina, resumo, shot

CAFE, SABAO = "Café Solar 500 g", "Sabão em pó Lume 800 g"
CFG = {"cep": CEP, "categorias": ["mercados", "online"], "lista": [{"produto": CAFE}, {"produto": SABAO}], "usar_ia": False,
       "online": {"marketplaces": ["mercadolivre", "amazon"]}}
CONTA = {"searches_per_month": 250, "this_month_usage": 40, "total_searches_left": 210}
LINK = "https://www.mercadolivre.com.br/cafe-solar-500-g/p/MLB19000001"
PEDIDOS = []


def anuncio(titulo, preco, link=LINK + "#polycard_client=busca&position=2", **mais):
    return dict({"title": titulo, "link": link, "product_id": "MLB19000001", "price": {"raw": "R$ %.2f" % preco, "extracted": preco, "currency": "R$"}}, **mais)


def serp(p):
    eng, q = p.query["engine"][0], (p.query.get("q") or p.query.get("k") or [""])[0]
    PEDIDOS.append((eng, q, (p.query.get("filters") or [""])[0]))
    if eng != "mercado_libre" or "café" not in q.lower():
        return {"organic_results": []}
    return {"organic_results": [anuncio("Café Solar Torrado e Moído 500 g", 9.9, "https://click1.mercadolivre.com.br/mclics/clicks/external/MLB/count?a=propaganda"),
                                anuncio("Filtro de Papel Lume 30 unidades", 5.5, "https://www.mercadolivre.com.br/filtro/p/MLB19000002"),
                                anuncio("Café Solar Torrado e Moído 500 g", 21.9, shipping="Amanhã | Grátis", rating=4.8)]}


def prepara(lojas):
    lojas.rotas["/serpapi/account"] = lambda p: CONTA
    lojas.rotas["/serpapi"] = serp


async def uma_largura(app, p, largura, escuro):
    app.S.grava_segredos({"serpapi": {"key": "chave-serp"}})
    for arq in (app.S.OFERTAS, app.S.SERPAPI_CACHE, app.S.SONDA_FILE):
        if app.S.ler_json(arq, None) is not None:
            app.S.gravar_json(arq, {})
    PEDIDOS.clear()
    b, pg = await pagina(p, largura=largura, altura=844, escuro=escuro, toque=largura < 1000)
    await pg.goto(app.url)
    await espera(pg, "() => document.querySelectorAll('#wish li.item').length === 2")
    await pg.click("#buscarTop" if largura >= 1000 else "#buscar")
    await espera(pg, "() => /21,90/.test(document.querySelector('#wish').textContent)", 60000)
    check({x[0] for x in PEDIDOS} == {"google_shopping", "amazon", "mercado_libre"} and {x[2] for x in PEDIDOS if x[0] == "mercado_libre"} == {"ITEM_CONDITION:2230284"},
          f"{largura} px: os três do SerpApi, e no Mercado Livre só produto novo ({sorted({(x[0], x[2]) for x in PEDIDOS})})")
    t = " ".join((await pg.locator("#wish li.item", has_text="Solar").first.inner_text()).split())
    check("Mercado Livre" in t and "R$ 21,90" in t and "9,90" not in t.replace("19,90", "") and "5,50" not in t, f"{largura} px: o preço do anúncio certo, sem a propaganda nem o outro produto ({t[:220]})")
    await espera(pg, "() => document.getElementById('toast').hidden", 15000)
    await pg.evaluate("() => { document.querySelector('#wish li.item').scrollIntoView({block: 'start'}); scrollBy(0, -150); }")
    await pg.wait_for_timeout(200)
    await shot(pg, f"ml-agora-{largura}")
    ls = await pg.evaluate("() => [...document.querySelectorAll('#wish a[href*=\"mercadolivre\"]')].map((a) => a.href)")
    check(LINK in ls and all("#" not in x and "mclics" not in x for x in ls), f"{largura} px: o link do anúncio, sem o rastro ({ls})")
    check(await pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{largura} px: nada passa da tela no Agora")
    # Mais › Lojas › Online
    await abrir_mais(pg, "lojas", largura >= 1000)
    if await pg.locator('#lojasAbas [data-loja-aba="online"]').is_visible():
        await pg.click('#lojasAbas [data-loja-aba="online"]')
    linha = pg.locator("#mp-lojas li.row", has=pg.locator(".r-nome", has_text="Mercado Livre")).first
    if not await linha.count():
        linha = pg.locator("#mp-lojas li.row", has_text="Mercado Livre").first
    await linha.scroll_into_view_if_needed()
    check(await linha.locator(".chip", has_text="Preço pela API").count() == 1, f"{largura} px: em Lojas, o Preço pela API ({' '.join((await linha.inner_text()).split())[:160]})")
    # a Amazon, com a chave ligada e sem achado na busca: a loja mandava ligar a IA
    t = " ".join((await pg.locator("#mp-lojas li.row", has_text="Amazon").first.inner_text()).split())
    check("Preço pela API" in t and "Sem fonte" not in t and "Ligue a IA" not in t, f"{largura} px: a Amazon sem achado também diz de onde vem o preço ({t[:120]})")
    antes = len(PEDIDOS)
    await abre_acoes(linha)
    await linha.locator("[data-testar]").first.click()
    await espera(pg, "() => /SerpApi: \"café/.test(document.querySelector('#mp-lojas').textContent)", 60000)
    t = " ".join((await linha.text_content()).split(" "))
    check("Café Solar Torrado e Moído 500 g por R$\u00a021,90" in t, f"{largura} px: o Testar agora traz o exemplo pelo SerpApi, sem separar o R$ do número ({t[-260:]!r})")
    check([x[0] for x in PEDIDOS[antes:]] == ["mercado_libre"], f"{largura} px: com uma busca do plano ({PEDIDOS[antes:]})")
    await linha.locator("details").last.evaluate("(d) => { d.open = true; }")
    await espera(pg, "() => document.getElementById('toast').hidden", 15000)
    await linha.evaluate("(e) => { e.scrollIntoView({block: 'start'}); scrollBy(0, -110); }")
    await pg.wait_for_timeout(250)
    await shot(pg, f"ml-lojas-{largura}")
    return b, pg


async def main():
    with App(CFG, buscar=False, preparar=prepara, servicos=True) as app:
        async with async_playwright() as p:
            for largura, escuro in ((320, False), (1280, False), (390, True)):
                b, pg = await uma_largura(app, p, largura, escuro)
                if largura != 390:
                    check(not pg.erros, f"{largura} px: sem erros na página {pg.erros}")
                    await b.close()
            # desligado no cartão, a busca não pergunta mais ao Mercado Livre
            await abrir_mais(pg, "integracoes")
            await abrir_fontes(pg, "serp")
            await pg.click("#spMl")
            await espera(pg, "() => document.getElementById('spSt').textContent === 'Ligado: Amazon e Google Shopping.'")
            await abrir_mais(pg, "lojas")
            if await pg.locator('#lojasAbas [data-loja-aba="online"]').is_visible():
                await pg.click('#lojasAbas [data-loja-aba="online"]')
            t = [" ".join((await pg.locator("#mp-lojas li.row", has_text=n).first.inner_text()).split()) for n in ("Mercado Livre", "Amazon")]
            check("Preço pela API" in t[1] and "Preço pela API" not in t[0] and "Sem fonte de preço Ligue a IA para ter o preço" in t[0], f"e as Lojas mudam na hora ({t})")
            app.S.gravar_json(app.S.SERPAPI_CACHE, {})
            PEDIDOS.clear()
            await pg.click('.tabbar [data-view="lista"]')
            await pg.click("#buscar")
            await espera(pg, "() => !document.getElementById('buscar').matches('.girando, [aria-busy=\"true\"], :disabled')", 60000)
            for _ in range(200):
                if len({x[0] for x in PEDIDOS}) >= 2 and not (app.api("GET", "/api/busca") or {}).get("rodando"):
                    break
                await pg.wait_for_timeout(100)
            check({x[0] for x in PEDIDOS} == {"google_shopping", "amazon"}, f"desligado: só as outras duas ({sorted({x[0] for x in PEDIDOS})})")
            check(not pg.erros, f"390 px: sem erros na página {pg.erros}")
            await b.close()
    resumo()


asyncio.run(main())
