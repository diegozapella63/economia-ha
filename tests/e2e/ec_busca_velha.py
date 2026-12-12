# EconomIA 1.31.0: a última busca completa com mais de 3 dias ficava em alerta no alto (Última busca há N dias, com Buscar
# agora). 1.98.0 (o dono, com o print da linha do alto: "tirar essa info daqui"; o PADROES.md: nenhuma linha de status
# embaixo do título): a linha saiu, também da barra lateral; o Buscar ofertas fica no alto, à vista. Lojas e preços inventados.
import asyncio
from datetime import date, timedelta

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo, shot


def ofertas(dias):
    d = (date.today() - timedelta(days=dias)).isoformat()
    return {"versao": 2, "gerado_em": f"{d}T16:38:00-03:00",
            "categorias": [categoria("mercados", [("merc-azul", "Mercado Azul", 1.0)])],
            "lista": [{"produto": "Café torrado em grãos", "precos": {"merc-azul": 81.9}}]}


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Café torrado em grãos"}]}
    with App(cfg, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, ofertas(9))) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            check(await pg.locator("#sync, #syncText, #syncBuscar").count() == 0, "9 dias: nenhuma linha da última busca no alto")
            check("Última busca" not in await pg.inner_text("header.cab"), "nem o texto dela")
            await shot(pg, "busca-velha")
            await b.close()
            b, pg = await pagina(p, 1280, 800)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            check(await pg.locator(".side-sync, .side-busca").count() == 0, "no computador, a barra lateral também sem ela")
            check(await pg.locator("#buscarTop").is_visible() and "Buscar ofertas" in await pg.inner_text("#buscarTop"), "o Buscar ofertas no alto")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()
    resumo()


asyncio.run(main())
