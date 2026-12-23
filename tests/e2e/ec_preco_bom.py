# EconomIA 1.118.0: «Esse preço está bom?». 1.125.0 (o dono: "O botão do EconomIA ficou preso ao Gemini só porque… pode
# ajustar então"): vai pela IA de pesquisar na internet, com o Usar IA; o cartão próprio em Integrações saiu. O botão na oferta e
# a resposta embaixo: o veredito, a linha com o porquê e os links das fontes. Só vão o produto e o tamanho: nada do CEP nem da
# cidade. Desligar o Usar IA tira o botão.
import asyncio
import json

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, HAFalso, abre_acoes, abrir_mais, categoria, check, espera, pagina, resumo

PEDIDOS = []
OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("aurora", "Mercado Aurora", 1.0)],
              ofertas=[{"id": "of1", "rede": "aurora", "produto": "Café Vale 500 g", "preco_normal": 24.9, "preco_oferta": 19.9}])],
    "lista": []}


def responde(corpo):
    PEDIDOS.append(corpo)
    return {"min": 20, "max": 30, "tipico": 25, "resumo": "Entre R$ 20 e R$ 30.",
            "fontes": [{"titulo": "Loja Um", "url": "https://loja-um.example/cafe"}, {"titulo": "Loja Dois", "url": "https://loja-dois.example/cafe"}]}


def antes(S):
    S.gravar_json(S.OFERTAS, OFERTAS)


async def main():
    ha = HAFalso()
    ha.tarefa_ia("ai_task.busca", "Busca")
    ha.responde_ia("se o preço está bom", responde)
    with App({"cep": CEP, "categorias": ["mercados"], "lista": []}, buscar=False, antes=antes, ha=ha) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await abrir_mais(pg, "integracoes")
            check(await pg.locator('section[aria-labelledby="h-precobom"]').count() == 0 and await pg.locator("#pbOn").count() == 0,
                  "1.125.0: o cartão próprio saiu de Integrações")
            check(await pg.locator("#iaGemini").count() == 0, "1.125.0: a nota fixa do Gemini saiu")
            await pg.click('.tabbar [data-view="ofertas"]')
            await pg.wait_for_timeout(600)
            await abre_acoes(pg.locator('[data-oferta="of1"]'))
            bt = pg.locator('[data-oferta="of1"] [data-act="precobom"]')
            check(await bt.count() == 1, "com o Usar IA, o botão nas Ações da oferta")
            await bt.click()
            await espera(pg, "() => !!document.querySelector('[data-oferta=\"of1\"] .pb .chip')", 15000)
            pb = (await pg.text_content('[data-oferta="of1"] .pb')).replace("\xa0", " ")
            check("Bom" in pb and "R$ 19,90: abaixo do comum na web (de R$ 20,00 a R$ 30,00, em geral R$ 25,00)." in pb, f"o veredito e o porquê ({pb})")
            links = await pg.evaluate("[...document.querySelectorAll('[data-oferta=\"of1\"] .pb a')].map(a => [a.textContent, a.getAttribute('href')])")
            check(links == [["Loja Um", "https://loja-um.example/cafe"], ["Loja Dois", "https://loja-dois.example/cafe"]], f"os links das fontes ({links})")
            corpo = " ".join(json.dumps(x, ensure_ascii=False) for x in PEDIDOS)
            check(len(PEDIDOS) == 1 and "Café Vale" in corpo and CEP[:5] not in corpo, "um pedido, só com o produto e o tamanho")
            await pg.locator('[data-oferta="of1"]').screenshot(path=SHOTS + "/ecs-preco-bom-oferta.png")
            await abrir_mais(pg, "integracoes")
            await pg.click("#usarIA")
            await espera(pg, "() => document.documentElement.classList.contains('sem-ia')")
            await pg.wait_for_timeout(600)
            await pg.click('.tabbar [data-view="ofertas"]')
            await pg.wait_for_timeout(400)
            await abre_acoes(pg.locator('[data-oferta="of1"]'))
            check(await pg.locator('[data-act="comparar"]').count() == 1 and await pg.locator('[data-act="precobom"]').count() == 0, "sem o Usar IA: o botão some")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
