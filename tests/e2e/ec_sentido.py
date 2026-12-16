# EconomIA 1.116.0: Mais › Configurações › Integrações › Comparar pelo sentido. 1.121.0 (o dono: "pode tirar fora, ou usa
# do correria ou não usa"): sem a chave própria, a chave da família «Usar o Gemini pelo CorrerIA». Sem o CorrerIA, a chave
# fica desligada, sem toque, e a frase diz o que fazer; com a central sem os vetores, o caminho no CorrerIA; com ela,
# ligada sozinha. Desligar grava «desligado»; ligar grava «correria» e testa um pedido. Nada do campo, do ••••1234 nem dos
# passos do Google AI Studio.
import asyncio
import json
import os

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_mais, check, espera, pagina, resumo

AQUI = "Ligue o Usar com o CorrerIA, aqui em Integrações."
LA = "No CorrerIA, ligue Dividir com os outros apps em Configurações › Integrações › Chaves para os apps."
FRASE = "Os nomes dos produtos e das ofertas vão para o Google."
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


async def chave(pg):
    return await pg.evaluate("""() => { const s = document.getElementById('sentOn'), t = document.getElementById('sentTxt');
      return [s.checked, s.disabled, t.textContent, t.classList.contains('motivo'), document.getElementById('sentSt').hidden ? '' : document.getElementById('sentSt').textContent]; }""")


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
            card = pg.locator('#v-mais section[aria-labelledby="h-sentido"]')
            check(await card.locator("#sentModo, #geKey, #geComo, #geSalvar, #geApagar").count() == 0, "sem as três escolhas, o campo da chave e os passos")
            nome = await pg.text_content('label[for="sentOn"]')
            check(nome == "Usar o Gemini pelo CorrerIA", f"o nome da chave ({nome})")
            # 1.123.1 (o dono: "padronizar conforme skill"): o nome diz o que a pessoa ganha, sem o «pelo sentido»
            tit = (await card.locator("h2").inner_text()).strip()
            meta = (await card.locator(".set-head .sec-meta").inner_text()).strip()
            check(tit == "Achar as ofertas certas (opcional)" and meta.startswith("O item da lista não pega oferta de outra coisa")
                  and "sentido" not in (await card.inner_text()), f"o cartão Achar as ofertas certas ({tit} · {meta})")
            c = await chave(pg)
            check(c == [False, True, AQUI, True, ""], f"sem o CorrerIA: desligada, sem toque, e o que fazer ({c})")
            # ligar o CorrerIA aqui: sem a central, o caminho no CorrerIA (sem recarregar)
            await pg.click("#correria")
            await espera(pg, f"() => document.getElementById('sentTxt').textContent === {json.dumps(LA)}")
            c = await chave(pg)
            check(c == [False, True, LA, True, ""], f"o CorrerIA sem a central: o caminho de lá ({c})")
            central(app, com=False)
            await abre(pg, app.url)
            check((await chave(pg))[2] == LA, "a central sem os vetores: o mesmo caminho")
            central(app)
            await abre(pg, app.url)
            c = await chave(pg)
            check(c == [True, False, FRASE, False, ""], f"com a central: ligada sozinha, com o que vai para o Google ({c})")
            await card.screenshot(path=SHOTS + "/ecs-sentido.png")
            await pg.click("#sentOn")
            await espera(pg, "() => document.getElementById('toast').textContent === 'Gemini pelo CorrerIA desligado'")
            check(app.config_salva().get("sentido") == "desligado" and not await pg.is_checked("#sentOn"), "desligar grava «desligado»")
            await pg.click("#sentOn")
            await espera(pg, "() => document.getElementById('sentSt').textContent === 'Pronto para comparar.'", 20000)
            check(app.config_salva().get("sentido") == "correria" and await pg.is_checked("#sentOn"), "ligar grava «correria»")
            check("ok" in await pg.get_attribute("#sentSt", "class") and PEDIDOS and PEDIDOS[-1] == "economia", f"ligar testa um pedido pela central ({PEDIDOS})")
            check(await pg.text_content("#toast") == "Gemini pelo CorrerIA ligado", "o aviso de ligado")
            await pg.set_viewport_size({"width": 320, "height": 700})
            larg = await pg.evaluate("(() => { const s = document.querySelector('#v-mais section[aria-labelledby=\"h-sentido\"]'); return s.scrollWidth <= s.clientWidth + 1; })()")
            check(larg, "em 320 px o cartão cabe")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
