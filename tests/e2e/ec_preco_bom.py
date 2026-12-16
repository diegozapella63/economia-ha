# EconomIA 1.118.0: «Esse preço está bom?». 1.121.0 (o dono: "pode tirar fora, ou usa do correria ou não usa"): em
# Integrações, a chave da família «Usar o Gemini pelo CorrerIA», sem a chave própria; sem o CorrerIA, desligada e a frase
# diz o que fazer, e nenhum botão nas ofertas; com a central, o botão na oferta e a resposta embaixo: o veredito, a linha
# com o porquê e os links das fontes. Só vão o produto e o tamanho: nada do CEP nem da cidade. Desligar tira o botão.
import asyncio
import json
import os

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_mais, categoria, check, espera, pagina, resumo

PEDIDOS = []
OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("aurora", "Mercado Aurora", 1.0)],
              ofertas=[{"id": "of1", "rede": "aurora", "produto": "Café Vale 500 g", "preco_normal": 24.9, "preco_oferta": 19.9}])],
    "lista": []}


def prepara(lojas):
    def bus(p):
        PEDIDOS.append(p.corpo)
        return {"texto": "", "dados": {"min": 20, "max": 30, "tipico": 25, "resumo": "Entre R$ 20 e R$ 30."}, "modelo": "gemini-2.5-flash",
                "fontes": [{"titulo": "Loja Um", "url": "https://loja-um.example/cafe"}, {"titulo": "Loja Dois", "url": "https://loja-dois.example/cafe"}]}
    lojas.rotas["/api/central/buscar"] = bus


def antes(S):
    S.gravar_json(S.OFERTAS, OFERTAS)


def central(app):
    arq = os.path.join(app.pasta, "correria", "central.json")
    os.makedirs(os.path.dirname(arq), exist_ok=True)
    with open(arq, "w", encoding="utf-8") as f:
        json.dump({"versao": 1, "url": app.lojas.base, "buscar": {"modelo": "gemini-2.5-flash", "rota": "/api/central/buscar"}}, f)


async def chave(pg):
    return await pg.evaluate("""() => { const s = document.getElementById('pbOn'), t = document.getElementById('pbTxt');
      return [s.checked, s.disabled, t.textContent]; }""")


async def abre(pg, url):
    await pg.goto(url)
    await pg.wait_for_timeout(1200)
    await abrir_mais(pg, "integracoes")
    await pg.wait_for_timeout(600)


async def main():
    with App({"cep": CEP, "categorias": ["mercados"], "lista": []}, buscar=False, preparar=prepara, antes=antes, servicos=True) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await abre(pg, app.url)
            card = pg.locator('section[aria-labelledby="h-precobom"]')
            check(await card.locator("#pbModo").count() == 0 and await pg.text_content('label[for="pbOn"]') == "Usar o Gemini pelo CorrerIA", "a chave no lugar das três escolhas")
            c = await chave(pg)
            check(c == [False, True, "Ligue o Usar com o CorrerIA, aqui em Integrações."], f"sem o CorrerIA: desligada e o que fazer ({c})")
            meta = await card.locator(".set-head .sec-meta").text_content()
            check(meta == "Nas ofertas, um botão diz se o preço está bom, comparado com o que o EconomIA já viu e com o resto do Brasil.", f"o texto de cima ({meta})")
            await pg.click('.tabbar [data-view="ofertas"]')
            await pg.wait_for_timeout(400)
            check(await pg.locator('[data-act="precobom"]').count() == 0, "sem o CorrerIA: nenhum botão nas ofertas")
            await abrir_mais(pg, "integracoes")
            await pg.click("#correria")
            await espera(pg, "() => document.getElementById('correria').checked")
            central(app)
            await abre(pg, app.url)
            c = await chave(pg)
            check(c == [True, False, "O nome do produto e o tamanho vão para o Google."], f"com a central: ligada sozinha e o que vai ({c})")
            await card.screenshot(path=SHOTS + "/ecs-preco-bom-cartao.png")
            await pg.click('.tabbar [data-view="ofertas"]')
            await pg.wait_for_timeout(600)
            bt = pg.locator('[data-oferta="of1"] [data-act="precobom"]')
            check(await bt.count() == 1, "o botão na oferta")
            await bt.click()
            await espera(pg, "() => !!document.querySelector('[data-oferta=\"of1\"] .pb .chip')", 15000)
            pb = (await pg.text_content('[data-oferta="of1"] .pb')).replace("\xa0", " ")
            check("Bom" in pb and "R$ 19,90: abaixo do comum na web (de R$ 20,00 a R$ 30,00, em geral R$ 25,00)." in pb, f"o veredito e o porquê ({pb})")
            links = await pg.evaluate("[...document.querySelectorAll('[data-oferta=\"of1\"] .pb a')].map(a => [a.textContent, a.getAttribute('href')])")
            check(links == [["Loja Um", "https://loja-um.example/cafe"], ["Loja Dois", "https://loja-dois.example/cafe"]], f"os links das fontes ({links})")
            corpo = " ".join(json.dumps(json.loads(x), ensure_ascii=False) for x in PEDIDOS)
            check(len(PEDIDOS) == 1 and "Café Vale" in corpo and CEP[:5] not in corpo, "um pedido, só com o produto e o tamanho")
            await pg.locator('[data-oferta="of1"]').screenshot(path=SHOTS + "/ecs-preco-bom-oferta.png")
            await abrir_mais(pg, "integracoes")
            await pg.click("#pbOn")
            await espera(pg, "() => document.getElementById('toast').textContent === 'Gemini pelo CorrerIA desligado'")
            await pg.click('.tabbar [data-view="ofertas"]')
            await pg.wait_for_timeout(400)
            check(await pg.locator('[data-act="precobom"]').count() == 0, "desligado: o botão some")
            check(app.S.ler_json(app.pasta + "/config.json").get("preco_bom") == "desligado", "a escolha fica guardada")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
