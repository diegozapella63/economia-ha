# EconomIA 1.105.0 (o dono, no InventarIA 1.178.0: "Amados e odiados"): o que a casa ama vem do InventarIA (o servidor diz
# o item da lista e as lojas cujo preço é o amado, no amados do api/estado). O cartão mostra o coração com o porquê e,
# com preço, a conta contra o mais barato do item; a lista resumida, o coração ao lado do nome. Os odiados saem no
# servidor (tests/test_gostos.py). A página do add-on com a API de mentira (api_falsa.py), marcas inventadas.
import asyncio

from playwright.async_api import async_playwright

from api_falsa import URL, ApiFalsa, exemplo
from base_e2e import check, espera, pagina, resumo, shot

LISTA = [i["produto"] for i in exemplo()["lista"]]
LEITE, CREME, CAFE = (next(p for p in LISTA if p.startswith(c)) for c in ("Leite UHT", "Creme dental", "Café"))
AMADOS = {LEITE: {"nome": "Leite Rex Integral", "porque": "Não talha no café", "redes": ["giassi"]},
          CREME: {"nome": CREME, "redes": ["atacadao"]},
          CAFE: {"nome": "Café Zeta", "porque": "O cheiro", "redes": []}}

AMADO = """(k) => { const li = [...document.querySelectorAll('#wish li.item')].find(l => l.querySelector('.i-prod').textContent === k);
  return li ? [...li.querySelectorAll('.i-amado')].map(p => p.textContent.replace(/\\u00a0/g, ' ')) : null; }"""


async def main():
    async with async_playwright() as p:
        api = ApiFalsa("vazio")
        api.estado["amados"] = AMADOS
        b, pg = await pagina(p, escuro=False)
        await pg.context.route(URL + "**", api.servir)
        await pg.goto(URL)
        await espera(pg, "() => document.querySelectorAll('#wish li.item').length > 0")
        leite = await pg.evaluate(AMADO, LEITE)
        check(leite and leite[0] == "Vocês amam Leite Rex Integral: Não talha no café", f"o coração com o nome e o porquê ({leite})")
        check(leite and len(leite) == 2 and "sai R$ 5,49 (Giassi), 17% a mais que o mais barato: R$ 4,69" in leite[1],
              f"a conta: o amado (R$ 5,49) contra o mais barato (R$ 4,69, o do clube no Condor) ({leite})")
        creme = await pg.evaluate(AMADO, CREME)
        check(creme and creme[0] == "Vocês amam" and "O que vocês amam é o mais barato: R$ 8,99" in creme[1],
              f"o amado é o mais barato; com o mesmo nome do item, sem repetir o nome ({creme})")
        cafe = await pg.evaluate(AMADO, CAFE)
        check(cafe == ["Vocês amam Café Zeta: O cheiro"], f"sem uma loja com o amado: só o coração ({cafe})")
        outro = next(p for p in LISTA if p not in AMADOS)
        check(await pg.evaluate(AMADO, outro) == [], "o item sem amado: nada")
        check(await pg.evaluate("() => getComputedStyle(document.querySelector('.i-amado svg')).fill") != "none", "o coração cheio")
        await pg.evaluate("(k) => [...document.querySelectorAll('#wish li.item')].find(l => l.querySelector('.i-prod').textContent === k).scrollIntoView()", LEITE)
        await shot(pg, "amados-cartao")
        # a lista resumida: o coração ao lado do nome
        await pg.click('#visLista [data-vis="resumida"]')
        await espera(pg, "() => document.querySelector('#wish li.mini')")
        n = await pg.evaluate("() => [...document.querySelectorAll('#wish li.mini')].filter(l => l.querySelector('.i-mini-amado')).length")
        check(n == 3, f"resumida: o coração nos 3 amados ({n})")
        await shot(pg, "amados-resumida")
        await b.close()
    resumo()


asyncio.run(main())
