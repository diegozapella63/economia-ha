# EconomIA 1.117.0: de carro, pelo Routes do Google (a chave do Google Places). No Roteiro, os km e o tempo de carro de
# cada parada e a melhor ordem pelo Google (ida e volta); na oferta comparada, o que a outra loja economiza e os km a mais
# (ida e volta); no cartão do Google Places, os passos com a Routes API. Com o Routes recusando: a linha que explica,
# no Roteiro e no cartão, e as distâncias em linha reta.
import asyncio
from datetime import datetime, timezone

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_fontes, abrir_mais, categoria, check, espera, pagina, resumo

LUGAR = {(-23.509, -46.65): (1400, 300), (-23.5, -46.664): (2100, 420), (-23.518, -46.65): (3000, 600)}
OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("aurora", "Mercado Aurora", 1.0, {"lat": -23.509, "lon": -46.65}),
                           ("brisa", "Mercado Brisa", 1.5, {"lat": -23.5, "lon": -46.664}),
                           ("cedro", "Mercado Cedro", 2.0, {"lat": -23.518, "lon": -46.65})],
              ofertas=[{"id": "of1", "rede": "aurora", "produto": "Café Vale 500 g", "preco_normal": 24.9, "preco_oferta": 19.9}])],
    "lista": [{"produto": "Café Vale 500 g", "precos": {"aurora": 10.0, "brisa": 20.0, "cedro": 20.0}},  # cada loja com o seu mais barato:
              {"produto": "Arroz Campo 5 kg", "precos": {"aurora": 30.0, "brisa": 20.0, "cedro": 30.0}},  # o Roteiro recomenda as três
              {"produto": "Feijão Serra 1 kg", "precos": {"aurora": 30.0, "brisa": 30.0, "cedro": 20.0}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "roteiro": {"paradas": 3},
       "lista": [{"produto": "Café Vale 500 g"}, {"produto": "Arroz Campo 5 kg"}, {"produto": "Feijão Serra 1 kg"}]}


def routes(recusa):
    def matriz(p):
        if recusa:
            return 403, {"error": {"code": 403, "message": "Routes API has not been used in project 1 before or it is disabled."}}
        out = []
        for i, d in enumerate(p.json()["destinations"]):
            ll = d["waypoint"]["location"]["latLng"]
            m, s = LUGAR[(round(ll["latitude"], 3), round(ll["longitude"], 3))]
            out.append({"originIndex": 0, "destinationIndex": i, "distanceMeters": m, "duration": f"{s}s", "condition": "ROUTE_EXISTS"})
        return out

    def rota(p):
        if recusa:
            return 403, {"error": {"code": 403}}
        n = len(p.json()["intermediates"])
        return {"routes": [{"distanceMeters": 7400, "duration": "1500s", "optimizedIntermediateWaypointIndex": list(range(n))[::-1]}]}

    def prepara(lojas):
        lojas.rotas["/rotas/matriz"], lojas.rotas["/rotas/rota"] = matriz, rota
    return prepara


def antes(S):
    S.gravar_json(S.OFERTAS, OFERTAS)
    S.grava_segredos({"google": {"key": "chave-google"}})
    S.gravar_json(S.COMPARACOES, {"of1": {"precos": [{"loja": "Mercado Cedro", "preco": 15.9, "equivale": 15.9}],
                                          "em": datetime.now(timezone.utc).isoformat(timespec="seconds")}})


def t(s):
    return (s or "").replace("\xa0", " ")


async def paradas(pg):
    return [t(await li.locator(".parada-h").inner_text()) for li in await pg.locator("#rotRes .parada").all()]


async def roteiro(pg):
    await pg.click('.tabbar [data-view="roteiro"]')
    await pg.wait_for_timeout(400)


async def main():
    with App(CFG, buscar=False, preparar=routes(False), antes=antes, servicos=True) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await roteiro(pg)
            await espera(pg, "() => /Ordem pelo Google/.test(document.getElementById('rotRes').textContent)", 10000)
            ps = await paradas(pg)
            check([x.split("\n")[0].strip() for x in ps] == ["1", "2", "3"] and len(ps) == 3, f"três paradas ({ps})")
            nomes = [await li.locator(".parada-h b").inner_text() for li in await pg.locator("#rotRes .parada").all()]
            check(nomes == ["Mercado Cedro", "Mercado Brisa", "Mercado Aurora"], f"na ordem do Google ({nomes})")
            ced = t(await pg.locator("#rotRes .parada", has_text="Mercado Cedro").locator(".sub").inner_text())
            check(ced.startswith("3,0 km · 10 min de carro · "), f"os km e o tempo de carro da parada ({ced})")
            dica = t(await pg.text_content("#rotRes"))
            check("Ordem pelo Google, de carro: 7,4 km e 25 min, ida e volta." in dica, "a ordem do Google, com o total de ida e volta")
            check("Routes API" not in dica, "sem a linha da recusa")
            await pg.locator("#roteiro").screenshot(path=SHOTS + "/ecs-rotas-roteiro.png")
            await pg.click('.tabbar [data-view="ofertas"]')
            await pg.wait_for_timeout(600)
            cmp = t(await pg.text_content('[data-cmpdet="of1"]'))
            check("Mercado Cedro: economiza R$ 4,00, mas são 3,2 km a mais (ida e volta)." in cmp, f"na oferta, o que economiza e os km a mais ({cmp})")
            await abrir_mais(pg, "integracoes")
            await abrir_fontes(pg, "google")
            passos = [t(x) for x in await pg.locator("#gComo ol.passos li").all_text_contents()]
            check(len(passos) == 4 and any("Ative também a Routes API e inclua na restrição da chave" in x for x in passos), f"o passo da Routes API ({passos})")
            check(not await pg.evaluate("document.getElementById('gComo').open"), "com a chave, os passos fechados")
            check(await pg.locator("#gRotasSt").is_hidden(), "o Routes respondeu: sem a linha da recusa")
            # 1.155.0: a Hora de sair do CronologIA, com a mesma chave: desligada de início; ligada, as consultas do mês
            check(await pg.locator("#gSair").is_visible() and not await pg.is_checked("#opSair") and await pg.locator("#gSairCota").is_hidden(),
                  "Hora de sair do CronologIA: à vista com a chave, desligada, sem as consultas")
            await pg.click("#opSair")
            await espera(pg, "() => !document.getElementById('gSairCota').hidden")
            ct = t(await pg.text_content("#gSairCota"))
            check("4.500" in ct and "consultas" in ct, f"ligada, as consultas do mês ({ct})")
            await pg.wait_for_timeout(700)
            check(app.config_salva()["repor"]["sair"] is True, "guardada")
            for larg, tema in ((390, "light"), (320, "light"), (1280, "dark")):
                await pg.set_viewport_size({"width": larg, "height": 900})
                await pg.emulate_media(color_scheme=tema)
                await pg.wait_for_timeout(300)
                check(await pg.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0, f"{larg} px: nada passa da largura")
                await pg.locator('#fontes [data-fonte="google"]').screenshot(path=f"{SHOTS}/ec-sair-{larg}.png")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()
    with App(CFG, buscar=False, preparar=routes(True), antes=antes, servicos=True) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1500)
            await roteiro(pg)
            await espera(pg, "() => /Routes API/.test(document.getElementById('rotRes').textContent)", 10000)
            dica = t(await pg.text_content("#rotRes"))
            check("O Google recusou o Routes: ative também a Routes API e inclua na restrição da chave do Google Places. As distâncias ficam em linha reta." in dica,
                  "a recusa explicada no Roteiro")
            check("Ordem sugerida:" not in dica, "sem a legenda de ordem sugerida")
            ced = t(await pg.locator("#rotRes .parada", has_text="Mercado Cedro").locator(".sub").inner_text())
            check(ced.startswith("2,0 km · "), f"a distância em linha reta ({ced})")
            await abrir_mais(pg, "integracoes")
            await abrir_fontes(pg, "google")
            st = await pg.text_content("#gRotasSt")
            check(await pg.locator("#gRotasSt").is_visible() and "Routes API" in st, f"a recusa no cartão do Google Places ({st})")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
