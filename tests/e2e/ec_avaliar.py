# EconomIA 1.111.0, o Avaliar. O dono: um botão «Avaliar» com a estrela no cartão do item e em cada linha dos Similares e
# do Comparar tamanhos; o «Pôr na lista» e o «Trocar por este» viram botões com ícone, lado a lado e do mesmo tamanho; a
# janela «Avaliação» com o girando da família, a média e quantas avaliações em cada fonte, 3 prós e 3 contras, o que se
# repete, o veredito contra o item de agora, tudo com o link; «Não achei avaliações desse produto»; o Avaliar de novo; o
# Amar e o Odiar ali. A página do add-on com a API de mentira (api_falsa.py); produtos e marcas inventados.
import asyncio
import json

from playwright.async_api import async_playwright

from api_falsa import URL, ApiFalsa
from base_e2e import check, espera, pagina, resumo, shot

LEITE, SERRA, CAIXA = "Leite Vaca Feliz 1 L", "Leite Serra Azul 1 L", "Leite Vaca Feliz 1 L caixa com 12"
L = "https://avaliacoes.exemplo.test/"
PRONTA = {"produto": LEITE, "em": "2026-12-13T13:00:00+00:00", "media": 4.6, "total": 1560,
          "fontes": [{"site": "Mercado Livre", "nota": 4.7, "avaliacoes": 1250, "link": L + "ml"}, {"site": "Amazon", "nota": 4.4, "avaliacoes": 310, "link": L + "amazon"}],
          "pros": [{"texto": "Cremoso e sem gosto de caixa", "link": L + "ml#1"}, {"texto": "Rende bem no café", "link": L + "ml#2"}, {"texto": "Validade longa", "link": L + "amazon#1"}],
          "contras": [{"texto": "A tampa vaza às vezes", "link": L + "ml#3"}, {"texto": "Caixa amassa no transporte", "link": L + "amazon#2"}],
          "alertas": [{"texto": "Várias pessoas falam da tampa vazando", "link": L + "reclame"}],
          "veredito": {"comparado": "", "texto": "Vale a pena: boa nota e muitas avaliações.", "link": L + "ml"}, "nada": False, "estado": "pronto"}


def item(nome):
    return "#wish li.item[data-k=\"" + nome.lower() + "\"]"


class Casa:
    def __init__(self):
        self.posts, self.leituras, self.gostos_feitos, self.amados, self.recusa = [], 0, [], [], False

    def post_avaliar(self, req):
        b = json.loads(req.post_data)
        self.posts.append(b)
        if self.recusa:
            return 400, {"erro": "A IA está desligada. Para usar, ligue em Mais › Configurações › Integrações › Usar IA."}
        if b["produto"] == SERRA:  # a guardada: na hora
            return 200, dict(PRONTA, produto=SERRA, atual=LEITE, media=3.9, total=42, veredito={"comparado": "pior", "texto": "Nota menor e mais reclamações de gosto.", "link": L + "serra"})
        if b["produto"] == CAIXA:
            return 200, {"produto": CAIXA, "atual": LEITE, "estado": "pronto", "nada": True, "fontes": [], "pros": [], "contras": [], "alertas": [], "veredito": None, "em": PRONTA["em"]}
        self.leituras = 0
        return 202, {"produto": b["produto"], "estado": "buscando"}

    def get_avaliar(self, _req):
        self.leituras += 1
        return 200, ({"produto": LEITE, "estado": "buscando"} if self.leituras < 2 else PRONTA)

    def post_gosto(self, req):
        b = json.loads(req.post_data)
        self.gostos_feitos.append(b)
        self.amados = [{"nome": b["nome"], "tipo": "produto"}] if b["gosto"] == "amei" else []
        return 200, {"ok": True, "antes": {"gosto": ""}, "gostos": {"amados": self.amados, "odiados": []}}


async def main():
    async with async_playwright() as p:
        casa = Casa()
        api = ApiFalsa("vazio")
        api.estado["config"]["lista"] += [{"produto": LEITE, "compras": [], "similares": True}]
        api.estado["config"]["repor"] = {"inventario": True}
        api.estado["ofertas"]["lista"] += [
            {"produto": LEITE, "base": {"quantidade": 1, "unidade": "L"}, "precos": {"giassi": 4.49, "angeloni": 4.59},
             "similares": [{"nome": SERRA, "rede": "giassi", "preco": 4.29, "quantidade": 1, "unidade": "L"}],
             "tamanhos": [{"rede": "giassi", "quantidade": 12, "preco": 50.0, "embalagem": "caixa com 12"}]}]
        api.respostas["POST api/avaliar"] = casa.post_avaliar
        api.respostas["GET api/avaliar"] = casa.get_avaliar
        api.respostas["GET api/gostos"] = lambda _r: (200, {"ligados": True, "amados": casa.amados, "odiados": []})
        api.respostas["POST api/gostos"] = casa.post_gosto
        b, pg = await pagina(p, escuro=False, abertos=True)
        erros = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        await pg.context.route(URL + "**", api.servir)
        await pg.goto(URL)
        await espera(pg, "() => document.querySelectorAll('#wish li.item').length > 0")
        it = pg.locator(item(LEITE))

        # o Avaliar do cartão (a estrela), junto dos outros botões
        bt = it.locator(".i-botoes .i-avaliar")
        check(await bt.count() == 1 and (await bt.text_content()).strip() == "Avaliar" and await bt.locator("svg").count() == 1, "o Avaliar com a estrela no cartão")
        await bt.click()
        await espera(pg, "() => !document.getElementById('janela').hidden && document.getElementById('jnTitTxt').textContent === 'Avaliação'")
        anda = await pg.text_content("#jnCorpo")
        check("Procurando as avaliações de " + LEITE + " na internet" in anda and await pg.locator("#jnCorpo .marca-gira").count() == 1, "o girando da família")
        check(await pg.get_attribute('#jnCorpo [data-av="de-novo"]', "disabled") is not None, "procurando: o Avaliar de novo espera")
        check(casa.posts[0] == {"produto": LEITE, "atual": "", "de_novo": False}, f"o pedido ({casa.posts[0]})")
        await espera(pg, "() => !!document.querySelector('#jnCorpo .av-media')", 8000)
        corpo = await pg.text_content("#jnCorpo")
        check("4,6" in corpo and "1.560 avaliações" in corpo, f"a média e o total ({corpo[:120]})")
        fontes = await pg.eval_on_selector_all("#jnCorpo .av-fontes a", "as => as.map(a => [a.textContent, a.getAttribute('href'), a.target])")
        check(fontes == [["Mercado Livre4,7 de 5 · 1.250 avaliações", L + "ml", "_blank"], ["Amazon4,4 de 5 · 310 avaliações", L + "amazon", "_blank"]], f"cada fonte com a nota, quantas e o link ({fontes})")
        lis = await pg.eval_on_selector_all("#jnCorpo .av-bloco li", "ls => ls.map(l => !!l.querySelector('a.av-fonte[href^=\"https://\"]'))")
        check(len(lis) == 6 and all(lis), f"cada pró, contra e alerta com o link ({lis})")
        tits = await pg.eval_on_selector_all("#jnCorpo .av-bloco > b", "bs => bs.map(b => b.textContent)")
        check(tits == ["Prós", "Contras", "Atenção: se repete"], f"os blocos ({tits})")
        check("Veredito: Vale a pena: boa nota e muitas avaliações." in corpo, "o veredito do item de agora")
        check(await pg.locator("#jnCorpo .gosto-btn").count() == 2, "o Amar e o Odiar na janela")
        await shot(pg, "avaliacao")

        # o Amar marca no InventarIA e fica marcado
        await pg.click('#jnCorpo [data-gosto="amei"]')
        await espera(pg, "() => document.querySelector('#jnCorpo [data-gosto=\"amei\"]').getAttribute('aria-pressed') === 'true'")
        check(casa.gostos_feitos == [{"nome": LEITE, "tipo": "produto", "gosto": "amei"}], f"o Amar ({casa.gostos_feitos})")
        # o Avaliar de novo pergunta outra vez
        await pg.click('#jnCorpo [data-av="de-novo"]')
        await espera(pg, "() => !!document.querySelector('#jnCorpo .av-media')", 8000)
        check(casa.posts[-1] == {"produto": LEITE, "atual": "", "de_novo": True}, f"de novo ({casa.posts[-1]})")
        await pg.keyboard.press("Escape")
        await espera(pg, "() => document.getElementById('janela').hidden")

        # os Similares: o Pôr na lista, o Trocar por este e o Avaliar lado a lado, do mesmo tamanho
        await it.locator("summary", has_text="Similares").click()
        bs = it.locator(".sim-list .sim-acoes button")
        caixas = [await bs.nth(i).bounding_box() for i in range(await bs.count())]
        textos = [(await bs.nth(i).text_content()).strip() for i in range(await bs.count())]
        icones = [await bs.nth(i).locator("svg").count() for i in range(await bs.count())]
        check(textos == ["Pôr na lista", "Trocar por este", "Avaliar"] and icones == [1, 1, 1], f"os três botões com ícone ({textos}, {icones})")
        # 1.144.0 (a revisão final): dois por linha, com o ícone ao lado (eram três numa linha, com o ícone em cima e a letra de 13)
        check(round(caixas[0]["y"]) == round(caixas[1]["y"]) < round(caixas[2]["y"]) and abs(caixas[0]["width"] - caixas[1]["width"]) < 2 and abs(caixas[2]["width"] - caixas[0]["width"] * 2 - 8) < 2
              and all(round(c["height"]) == 50 for c in caixas), f"dois por linha, com 50 px, e o último na largura toda ({caixas})")
        await it.scroll_into_view_if_needed()
        await shot(pg, "avaliar-similares")
        await bs.nth(2).click()
        await espera(pg, "() => /Pior que o de agora:/.test(document.getElementById('jnCorpo').textContent)", 6000)
        check(casa.posts[-1] == {"produto": SERRA, "atual": LEITE, "de_novo": False}, f"o similar contra o item ({casa.posts[-1]})")
        check("Comparado com «" + LEITE + "», o item de agora" in await pg.text_content("#jnCorpo"), "a janela diz contra quem")
        await pg.keyboard.press("Escape")

        # o Comparar tamanhos: a estrela em cada linha; sem avaliações, o «Não achei»
        await it.locator("summary", has_text="Comparar tamanhos").click()
        est = it.locator('.i-tam [data-avaliar="' + CAIXA + '"]')
        check(await est.count() == 1 and await est.get_attribute("data-avaliar-atual") == LEITE, "a estrela na linha do tamanho")
        # 1.112.1: a estrela não é um Escolher (o .esc-btn é só o da escolha: o teste do Escolher acha um botão por linha)
        check("av-btn" in (await est.get_attribute("class")).split() and await pg.locator("#wish .esc-btn[data-avaliar]").count() == 0,
              "a estrela com a classe dela, não a do Escolher")
        await est.click()
        await espera(pg, "() => /Não achei avaliações desse produto\\./.test(document.getElementById('jnCorpo').textContent)", 6000)
        check(await pg.locator("#jnCorpo .av-media").count() == 0, "nada achado: sem média")
        # o erro (a IA desligada no servidor): o porquê, e dá para tentar de novo
        casa.recusa = True
        await pg.click('#jnCorpo [data-av="de-novo"]')
        await espera(pg, "() => /A IA está desligada/.test(document.getElementById('jnCorpo').textContent)", 6000)
        check(await pg.is_enabled('#jnCorpo [data-av="de-novo"]'), "o erro: dá para tentar de novo")
        await pg.keyboard.press("Escape")

        # sem a IA, nenhum Avaliar
        api.estado["config"]["usar_ia"] = False
        await pg.reload()
        await espera(pg, "() => document.querySelectorAll('#wish li.item').length > 0")
        check(await pg.locator("#wish [data-avaliar]").count() == 0, "sem a IA, sem o Avaliar")
        check(not erros, f"sem erros na página ({erros})")
        await b.close()
    resumo()


asyncio.run(main())
