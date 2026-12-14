# EconomIA 1.118.0: «Esse preço está bom?». Em Integrações, o cartão com as três escolhas (Pelo CorrerIA, Chave própria,
# Desligado) e o porquê de cada uma; desligado, nenhum botão nas ofertas; com a chave própria do Gemini (a do Comparar
# pelo sentido), o botão na oferta e a resposta embaixo: o veredito, a linha com o porquê e os links das fontes. Só vão o
# produto e o tamanho: nada do CEP nem da cidade.
import asyncio
import json

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_mais, categoria, check, espera, pagina, resumo

PEDIDOS = []
OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("aurora", "Mercado Aurora", 1.0)],
              ofertas=[{"id": "of1", "rede": "aurora", "produto": "Café Vale 500 g", "preco_normal": 24.9, "preco_oferta": 19.9}])],
    "lista": []}


def prepara(lojas):
    def ger(p):
        PEDIDOS.append(p.corpo)
        return {"candidates": [{"content": {"parts": [{"text": '{"min": 20, "max": 30, "tipico": 25, "resumo": "Entre R$ 20 e R$ 30."}'}]},
                                "groundingMetadata": {"groundingChunks": [{"web": {"uri": "https://loja-um.example/cafe", "title": "Loja Um"}},
                                                                          {"web": {"uri": "https://loja-dois.example/cafe", "title": "Loja Dois"}}]}}]}
    lojas.rotas["/gemini/models/gemini-2.5-flash:generateContent"] = ger


def antes(S):
    S.gravar_json(S.OFERTAS, OFERTAS)


async def st(pg, txt, ms=15000):
    try:
        await espera(pg, f"() => document.getElementById('pbSt').textContent.indexOf({json.dumps(txt)}) >= 0", ms)
    except Exception as e:  # noqa: BLE001
        raise AssertionError(f"#pbSt não mostrou {txt!r} (está: {await pg.text_content('#pbSt')!r})") from e
    return await pg.text_content("#pbSt")


async def main():
    with App({"cep": CEP, "categorias": ["mercados"], "lista": []}, buscar=False, preparar=prepara, antes=antes, servicos=True) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await abrir_mais(pg, "integracoes")
            await st(pg, "Desligado: o botão não aparece nas ofertas.")
            nomes = [t.strip() for t in await pg.locator("#pbModo button").all_inner_texts()]
            check(nomes == ["Pelo CorrerIA", "Chave própria", "Desligado"], f"as três escolhas, nessa ordem ({nomes})")
            check(await pg.get_attribute('#pbModo [aria-checked="true"]', "data-v") == "desligado", "sem o CorrerIA e sem chave: Desligado")
            meta = await pg.text_content('section[aria-labelledby="h-precobom"] .sec-meta')
            check("nada da casa nem da cidade" in meta, f"diz o que vai ({meta})")
            await pg.click('#pbModo [data-v="correria"]')
            await st(pg, "Pelo CorrerIA: ligue o CorrerIA acima, em Integrações.")
            await pg.click('#pbModo [data-v="chave"]')
            await st(pg, "Cole a chave do Gemini em Comparar pelo sentido, acima")
            await pg.click('#sentModo [data-v="chave"]')
            await pg.fill("#geKey", "AIza-chave-de-teste-1234")
            app.lojas.rotas["/gemini/models/gemini-embedding-001:batchEmbedContents"] = lambda q: {"embeddings": [{"values": [0.1] * 768} for _ in json.loads(q.corpo)["requests"]]}
            await pg.click("#geSalvar")
            await st(pg, "Ligado com a chave própria do Gemini.")
            await pg.locator('section[aria-labelledby="h-precobom"]').screenshot(path=SHOTS + "/ecs-preco-bom-cartao.png")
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
            await pg.click('#pbModo [data-v="desligado"]')
            await st(pg, "Desligado")
            await pg.click('.tabbar [data-view="ofertas"]')
            await pg.wait_for_timeout(400)
            check(await pg.locator('[data-act="precobom"]').count() == 0, "desligado: o botão some")
            check(app.S.ler_json(app.pasta + "/config.json").get("preco_bom") == "desligado", "a escolha fica guardada")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
