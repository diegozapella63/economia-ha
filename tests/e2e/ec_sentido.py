# EconomIA 1.116.0: Comparar pelo sentido. 1.121.0: só o Gemini pelo CorrerIA. 1.125.0 (o dono: "entendido, deixa então
# dentro do card da IA isto"): a caixa «Para achar parecidos» (1.134.1: «Para reconhecer o mesmo produto nas lojas e
# ofertas») no cartão da IA, com Gemini pelo CorrerIA ou Nenhuma; o cartão
# próprio saiu. Sem o CorrerIA, a caixa fica em Nenhuma, sem toque, e a frase diz o que fazer; com a central sem os vetores,
# o caminho no CorrerIA; com ela, o Gemini sozinho. Nenhuma grava «desligado»; o Gemini grava «correria» e testa um pedido.
import asyncio
import json
import os

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_mais, check, espera, pagina, resumo

AQUI = "Ligue o Usar com o CorrerIA, aqui em Integrações."
LA = "No CorrerIA, ligue Dividir com os outros apps em Configurações › Integrações › Chaves para os apps."
FRASE = "Acerta qual oferta é de cada item: «ovo» não traz «Ovomaltine»."
PEDIDOS = []


def prepara(lojas):
    def emb(p):
        PEDIDOS.append(p.cabecalhos.get("X-App"))
        return {"modelo": "gemini-embedding-001", "dim": 768, "vetores": [[0.1] * 768 for _ in json.loads(p.corpo)["textos"]]}
    lojas.rotas["/api/central/embeddings"] = emb


def central(app, com=True):
    arq = os.path.join(app.pasta, "correria", "central.json")
    os.makedirs(os.path.dirname(arq), exist_ok=True)
    with open(arq, "w", encoding="utf-8") as f:
        json.dump({"versao": 1, "url": app.lojas.base,
                   **({"embeddings": {"modelo": "gemini-embedding-001", "dim": 768, "rota": "/api/central/embeddings"}} if com else {})}, f)


async def caixa(pg):
    return await pg.evaluate("""() => { const s = document.getElementById('iaSentido'), t = document.getElementById('sentSt');
      return [s.value, s.disabled, t.textContent, t.classList.contains('erro')]; }""")


async def abre(pg, url):
    await pg.goto(url)
    await pg.wait_for_timeout(1200)
    await abrir_mais(pg, "integracoes")
    await pg.wait_for_timeout(600)


async def main():
    with App({"cep": CEP, "categorias": ["mercados"], "lista": []}, buscar=False, preparar=prepara, servicos=True) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await abre(pg, app.url)
            check(await pg.locator('#v-mais section[aria-labelledby="h-sentido"]').count() == 0 and await pg.locator("#sentOn").count() == 0,
                  "o cartão próprio saiu")
            nome = (await pg.text_content('label[for="iaSentido"]')).strip()
            ops = await pg.evaluate("[...document.querySelectorAll('#iaSentido option')].map(o => [o.value, o.textContent])")
            check(nome == "Para reconhecer o mesmo produto nas lojas e ofertas" and ops == [["correria", "Gemini pelo CorrerIA"], ["desligado", "Nenhuma"]], f"a caixa no cartão da IA ({nome} · {ops})")
            check(await pg.locator("#iaDet #iaSentido").count() == 1, "dentro do cartão da IA, com as outras escolhas")
            c = await caixa(pg)
            check(c == ["desligado", True, AQUI, True], f"sem o CorrerIA: Nenhuma, sem toque, e o que fazer ({c})")
            # ligar o CorrerIA aqui: sem a central, o caminho no CorrerIA (sem recarregar)
            await pg.click("#correria")
            await espera(pg, f"() => document.getElementById('sentSt').textContent === {json.dumps(LA)}")
            c = await caixa(pg)
            check(c == ["desligado", True, LA, True], f"o CorrerIA sem a central: o caminho de lá ({c})")
            central(app, com=False)
            await abre(pg, app.url)
            check((await caixa(pg))[2] == LA, "a central sem os vetores: o mesmo caminho")
            central(app)
            await abre(pg, app.url)
            c = await caixa(pg)
            check(c == ["correria", False, FRASE, False], f"com a central: o Gemini sozinho, com o que ele faz ({c})")
            await pg.locator('#v-mais section[aria-labelledby="h-ia"]').screenshot(path=SHOTS + "/ecs-sentido.png")
            await pg.select_option("#iaSentido", "desligado")
            await espera(pg, "() => document.getElementById('toast').textContent === 'IA para reconhecer o mesmo produto nas lojas e ofertas: Nenhuma'")
            check(app.config_salva().get("sentido") == "desligado", "Nenhuma grava «desligado»")
            await pg.select_option("#iaSentido", "correria")
            await espera(pg, "() => document.getElementById('sentSt').textContent === 'Pronto para comparar.'", 20000)
            check(app.config_salva().get("sentido") == "correria", "o Gemini grava «correria»")
            check("ok" in await pg.get_attribute("#sentSt", "class") and PEDIDOS and PEDIDOS[-1] == "economia", f"escolher testa um pedido pela central ({PEDIDOS})")
            check(await pg.text_content("#toast") == "IA para reconhecer o mesmo produto nas lojas e ofertas: Gemini pelo CorrerIA", "o aviso da escolha")
            await pg.set_viewport_size({"width": 320, "height": 700})
            larg = await pg.evaluate("(() => { const s = document.querySelector('#v-mais section[aria-labelledby=\"h-ia\"]'); return s.scrollWidth <= s.clientWidth + 1; })()")
            check(larg, "em 320 px o cartão cabe")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
