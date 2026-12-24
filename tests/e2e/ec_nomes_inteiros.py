# EconomIA 1.145.3 (o dono: "os nomes principais de algo nunca podem ser retraidos, pois eles são o minimo básico, revisar em
# todos os APPS"): o nome de cada item, de cada grupo e de cada linha sai inteiro, em quantas linhas precisar, na Minha lista
# resumida, no Agrupar por, no Novo da Reposição e na barra do lado; no celular de 390 e no de 320 px e no computador, também
# com a letra um pouco mais larga (a do iPhone). Itens e lojas inventados.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, abrir_mais, categoria, check, espera, pagina, resumo, shot

PAPEL, CAFE, LOJA = "Papel higiênico folha dupla neutro 30 metros leve 12 pague 11", "Café torrado em grãos", "Supermercado Boa Compra do Bairro Novo"
OFERTAS = {"versao": 2, "gerado_em": "2026-11-01T10:00:00-03:00",
           "categorias": [categoria("mercados", [("merc-boa", LOJA, 1.0), ("merc-fort", "Fort", 2.0)])],
           "lista": [{"produto": PAPEL, "precos": {"merc-boa": 24.9, "merc-fort": 32.9}}, {"produto": CAFE, "precos": {"merc-boa": 81.9, "merc-fort": 95.8}}]}
# os nomes à vista que não cabem na linha ou que ficaram cortados
CORTADOS = """(s) => [...document.querySelectorAll(s)].filter((e) => e.getClientRects().length && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 2))
  .map((e) => e.className + ': ' + e.textContent.trim())"""
LARGA = "* { letter-spacing: .3px !important }"


async def inteiros(pg, sel, quantos, onde):
    for letra in ("de costume", "larga"):
        if letra == "larga":
            await pg.add_style_tag(content=LARGA)
        n = await pg.evaluate("(s) => [...document.querySelectorAll(s)].filter((e) => e.getClientRects().length).length", sel)
        check(n >= quantos, f"{onde}: {n} nomes à vista")
        check(await pg.evaluate(CORTADOS, sel) == [], f"{onde}: cada nome inteiro (letra {letra}) {await pg.evaluate(CORTADOS, sel)}")
        check(await pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{onde}: nada passa da largura (letra {letra})")


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": PAPEL}, {"produto": CAFE}]}
    with App(cfg, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            for w, pc in ((390, False), (320, False), (1280, True)):
                b, pg = await pagina(p, w, 844, agrupar="loja", toque=not pc)
                await pg.goto(app.url)
                await pg.click('#lado [data-lado="lista"]' if pc else '.tabbar [data-view="lista"]')
                await espera(pg, "() => document.querySelectorAll('#wish li.item').length === 2")
                await pg.click('#visLista [data-vis="resumida"]')
                await espera(pg, "() => document.querySelectorAll('#wish li.mini').length === 2")
                await shot(pg, f"nomes-{w}")
                await inteiros(pg, "#wish .i-mini .i-prod, #wish .grp-h b" + (", #lado .sl-nome" if pc else ""), 5 if pc else 3, f"{w} px, a Minha lista")
                check(not pg.erros, f"{w} px: sem erros na página {pg.erros}")
                await b.close()
    resumo()


asyncio.run(main())
