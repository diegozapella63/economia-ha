# EconomIA 1.116.0: Mais › Configurações › Integrações › Comparar pelo sentido: as três escolhas (Pelo CorrerIA, Chave
# própria, Desligado), o Pelo CorrerIA sem a central, a chave própria (Salvar e testar, só ••••1234, Apagar), os passos
# com o link do Google AI Studio (abertos sem a chave, fechados com ela) e o aviso do plano gratuito.
import asyncio
import json

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_mais, check, espera, pagina, resumo

CHAVE = "AIza-chave-de-teste-1234"


def prepara(lojas):
    def emb(p):
        if p.cabecalhos.get("X-Goog-Api-Key") != CHAVE:
            return 403, {"error": {"message": "API key not valid"}}
        return {"embeddings": [{"values": [0.1] * 768} for _ in json.loads(p.corpo)["requests"]]}
    lojas.rotas["/gemini/models/gemini-embedding-001:batchEmbedContents"] = emb


async def st(pg, txt, ms=20000):
    try:
        await espera(pg, f"() => document.getElementById('sentSt').textContent.indexOf({json.dumps(txt)}) >= 0", ms)
    except Exception as e:  # noqa: BLE001
        raise AssertionError(f"#sentSt não mostrou {txt!r} (está: {await pg.text_content('#sentSt')!r})") from e
    return await pg.text_content("#sentSt")


async def marcada(pg):
    return await pg.get_attribute('#sentModo [aria-checked="true"]', "data-v")


async def main():
    with App({"cep": CEP, "categorias": ["mercados"], "lista": []}, buscar=False, preparar=prepara, servicos=True) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await abrir_mais(pg, "integracoes")
            await st(pg, "Compara os nomes pelas letras, como antes.")
            check(await marcada(pg) == "desligado", "sem o CorrerIA e sem chave: Desligado marcado")
            nomes = [t.strip() for t in await pg.locator("#sentModo button").all_inner_texts()]
            check(nomes == ["Pelo CorrerIA", "Chave própria", "Desligado"], f"as três escolhas, nessa ordem ({nomes})")
            check(await pg.locator("#sentModo button svg").count() == 3, "cada escolha com o ícone")
            check(await pg.evaluate("document.getElementById('geComo').open"), "sem a chave, os passos abertos")
            links = await pg.evaluate("[...document.querySelectorAll('#geComo a')].map(a => a.getAttribute('href'))")
            check(links == ["https://aistudio.google.com/apikey"], f"o link do Google AI Studio ({links})")
            aviso = await pg.text_content("#geComo .hint")
            check("plano gratuito" in aviso and "faturamento" in aviso and "nomes de produtos e de ofertas" in aviso, f"o aviso do plano gratuito ({aviso})")
            check(await pg.locator("#geKey").is_hidden(), "a chave só aparece com Chave própria")
            await pg.click('#sentModo [data-v="correria"]')
            await st(pg, "Pelo CorrerIA: ligue o CorrerIA acima, em Integrações.")
            check(await marcada(pg) == "correria", "Pelo CorrerIA marcado, com o porquê de não dar")
            await pg.click('#sentModo [data-v="chave"]')
            await st(pg, "Cole a chave do Gemini.")
            check(await pg.locator("#geKey").is_visible(), "Chave própria: o campo aparece")
            await pg.fill("#geKey", "chave-errada")
            await pg.click("#geSalvar")
            await st(pg, "recusou a chave")
            check("erro" in await pg.get_attribute("#sentSt", "class"), "a chave errada em vermelho")
            await pg.fill("#geKey", CHAVE)
            await pg.click("#geSalvar")
            t = await st(pg, "Pronto")
            check(t == "Pronto: 768 números por nome pela chave própria.", f"Salvar e testar: um pedido ({t})")
            check(await pg.text_content("#geKeyOk") == "••••1234" and await pg.locator("#geKeyOk").is_visible(), "a chave aparece só como ••••1234")
            check(CHAVE not in await pg.content(), "a chave não está na página")
            check((app.S.ler_json(app.pasta + "/segredos.json") or {}).get("gemini") == {"key": CHAVE}, "a chave fica no Home Assistant")
            await pg.locator('#v-mais section[aria-labelledby="h-sentido"]').screenshot(path=SHOTS + "/ecs-sentido.png")
            await pg.reload()
            await pg.wait_for_timeout(1000)
            await abrir_mais(pg, "integracoes")
            await st(pg, "Ligado com a chave própria.")
            check(await marcada(pg) == "chave" and not await pg.evaluate("document.getElementById('geComo').open"), "com a chave, os passos fechados")
            await pg.click("#geApagar")
            await st(pg, "Cole a chave do Gemini.")
            check("gemini" not in (app.S.ler_json(app.pasta + "/segredos.json") or {}), "Apagar tira a chave")
            await pg.click('#sentModo [data-v="desligado"]')
            await st(pg, "Compara os nomes pelas letras")
            check(app.S.ler_json(app.pasta + "/config.json").get("sentido") == "desligado", "a escolha fica guardada")
            await pg.set_viewport_size({"width": 320, "height": 700})
            larg = await pg.evaluate("document.querySelector('#sentModo').scrollWidth <= document.querySelector('#sentModo').clientWidth + 1")
            check(larg, "em 320 px as três escolhas cabem")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
