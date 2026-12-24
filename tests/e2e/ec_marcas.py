# EconomIA 1.110.0, o Escolher a marca. O dono: "quero comprar leite, mas não sei qual marca ainda, quero clicar e que ele
# busque os leites para vender, e traga as marcas disponíveis, daí eu escolho qual eu gostei e ele traz de volta para a
# lista"; "Na verdade o Buscar item já poderia entender e abrir para a marca ao invés de ter outro botão"; "E também que essa
# tela que você vai virar da marca mostre os odiados e amados"; "como conseguir integrar tipo eu escrevo leite, o sistema
# sugerir que eu tenho um produto "amo" ou que eu selecionei um produto "odiado""; e "Sim" (marcar ali mesmo). Confere: o
# Buscar item do item sem marca abre a janela (o com marca, a busca de sempre); o andamento; os amados no alto, os odiados no
# fim e em cinza; o preço por litro; o Amar e o Odiar (o mesmo toque tira, o Desfazer, a ordem na hora, o InventarIA fora);
# escolher troca o item da lista (com o Desfazer); o «não achei» e o «parecido»; e a dica do Novo item. A página do add-on
# com a API de mentira (api_falsa.py); marcas inventadas.
import asyncio
import base64
import json

from playwright.async_api import async_playwright

from api_falsa import URL, ApiFalsa
from base_e2e import check, espera, pagina, resumo, shot

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
VACA, CAMPO, SERRA, SOL = "Leite Integral Vaca Feliz 1 L", "Leite Desnatado Campo Verde 1 L", "Leite Integral Serra Azul 1 L", "Leite Integral Sol Nascente 1 L"
# as linhas guardadas, do mais barato por litro (o servidor ordena; aqui, os gostos são postos como o servidor faria)
LINHAS = [
    {"chave": "c-serra", "nome": SERRA, "marca": "Serra Azul", "preco": 4.49, "loja": "Mercado Azul", "lojas": 1, "quantidade": 1, "unidade": "L", "por_unidade": 4.49, "contra": 0},
    {"chave": "c-vaca", "nome": VACA, "marca": "Vaca Feliz", "preco": 4.59, "loja": "Mercado Verde", "lojas": 2, "quantidade": 1, "unidade": "L", "por_unidade": 4.59, "contra": 2, "foto": "0123456789abcdef"},
    {"chave": "c-sol", "nome": SOL, "marca": "Sol Nascente", "preco": 4.99, "loja": "Mercado Azul", "lojas": 1, "quantidade": 1, "unidade": "L", "por_unidade": 4.99, "contra": 11},
    {"chave": "c-campo", "nome": CAMPO, "marca": "Campo Verde", "preco": 5.29, "loja": "Mercado Azul", "lojas": 1, "quantidade": 1, "unidade": "L", "por_unidade": 5.29, "contra": 18},
]


class Casa:
    """O servidor de mentira: os gostos (como o InventarIA guarda) e a busca das marcas."""

    def __init__(self):
        self.amados = [{"tipo": "produto", "nome": VACA}]
        self.odiados = [{"tipo": "marca", "nome": "Campo Verde"}]
        self.inventario = True  # False: o InventarIA fora do ar
        self.leituras = 0
        self.vazio = False
        self.parecido = False
        self.marcados = []
        self.recusa = False  # o Buscar de novo recusado
        self.cai = 0  # quantas leituras do andamento caem

    def gostos(self):
        return {"amados": list(self.amados), "odiados": list(self.odiados), "ligados": True}

    def linhas(self):
        out = []
        for l in LINHAS:
            x = dict(l)
            a = next((o for o in self.amados if o["nome"] in (l["nome"], l["marca"])), None)
            o = next((o for o in self.odiados if o["nome"] in (l["nome"], l["marca"])), None)
            if a:
                x["amado"] = a
            elif o:
                x["odiado"] = o
            out.append(x)
        return [x for x in out if "amado" in x] + [x for x in out if "amado" not in x and "odiado" not in x] + [x for x in out if "odiado" in x]

    def marcas(self, estado):
        d = {"item": "Leite", "estado": estado, "msg": "", "gostos": True}
        if getattr(self, "sem_inventario", False):  # 1.110.1: ligado no EconomIA, sem o InventarIA compartilhando
            d.update(gostos=False, aviso_gostos="O InventarIA não está compartilhando: ligue em InventarIA › Opções.")
        if estado == "pronto":
            d.update(em="2026-12-13T10:00:00-03:00", parecido=self.parecido, lojas=["Mercado Azul", "Mercado Verde"],
                     linhas=[] if self.vazio else self.linhas())
        return d

    def post_marcas(self, req):
        b = json.loads(req.post_data)
        if b["item"] != "Leite":
            return 200, {"item": b["item"], "generico": False}
        if self.recusa:
            return 400, {"erro": "Salve o CEP em Configurações › Casa antes de buscar."}
        self.leituras = 0
        return 202, dict(self.marcas("buscando"), generico=True)

    def get_marcas(self, _req):
        if self.cai:
            self.cai -= 1
            return None, None
        self.leituras += 1
        return 200, self.marcas("buscando" if self.leituras < 2 else "pronto")

    def post_gosto(self, req):
        b = json.loads(req.post_data)
        self.marcados.append(b)
        if not self.inventario:
            return 502, {"erro": "O InventarIA não respondeu. Tente de novo."}
        mesmo = lambda o: o["nome"] == b["nome"] and o["tipo"] == b["tipo"]  # noqa: E731
        antes = next(({"gosto": g} for g, ls in (("amei", self.amados), ("odiei", self.odiados)) for o in ls if mesmo(o)), {"gosto": ""})
        self.amados = [o for o in self.amados if not mesmo(o)]
        self.odiados = [o for o in self.odiados if not mesmo(o)]
        if b["gosto"]:
            (self.amados if b["gosto"] == "amei" else self.odiados).append({"tipo": b["tipo"], "nome": b["nome"]})
        return 200, {"ok": True, "antes": antes, "gostos": {"amados": self.amados, "odiados": self.odiados}}


ORDEM = "() => [...document.querySelectorAll('#jnCorpo .marca-l')].map(l => l.querySelector('.marca-txt b').textContent + (l.classList.contains('amada') ? ' +' : l.classList.contains('odiada') ? ' -' : ''))"


async def main():
    async with async_playwright() as p:
        casa = Casa()
        api = ApiFalsa("vazio")
        api.estado["config"]["lista"] += [{"produto": "Leite", "compras": []}, {"produto": "Sabão Brilhex 1 kg", "compras": []}]
        api.estado["config"]["repor"] = {"inventario": True}
        api.respostas["POST api/marcas"] = casa.post_marcas
        api.respostas["GET api/marcas"] = casa.get_marcas
        api.respostas["POST api/gostos"] = casa.post_gosto
        api.respostas["GET api/gostos"] = lambda _r: (200, casa.gostos())
        api.respostas["POST api/marcas/escolher"] = (200, {"ok": True, "produto": VACA})
        api.respostas["POST api/buscar-itens"] = lambda r: (202, {"ok": True, "itens": {json.loads(r.post_data)["itens"][0]: {"estado": "buscando", "msg": ""}}})
        b, pg = await pagina(p, escuro=False, abertos=True)
        erros = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        await pg.context.route(URL + "**", api.servir)
        await pg.context.route(URL + "api/marcas/foto**", lambda r: r.fulfill(body=PNG, content_type="image/png"))
        await pg.goto(URL)
        await espera(pg, "() => document.querySelectorAll('#wish li.item').length > 0")
        leite = pg.locator("#wish li.item", has_text="Leite").filter(has_not_text="UHT")

        # o Buscar item do «Leite» abre a janela; ela acompanha a busca sozinha
        await leite.locator("[data-buscaitem]").first.click()
        await espera(pg, "() => !document.getElementById('janela').hidden && document.getElementById('jnTitTxt').textContent === 'Escolher a marca'")
        anda = await pg.text_content("#jnCorpo .marca-anda")
        check("Buscando leite nas lojas com busca no site" in anda, f"o andamento ({anda})")
        check(await pg.get_attribute('#jnCorpo [data-marcas="de-novo"]', "disabled") is not None, "buscando: o Buscar de novo espera")
        check(not any(m == "POST" and c.startswith("api/buscar-itens") for m, c in api.pedidos), "sem a busca de preço de sempre")
        await espera(pg, "() => document.querySelectorAll('#jnCorpo .marca-l').length === 4", 6000)
        ordem = await pg.evaluate(ORDEM)
        check(ordem == [VACA + " +", SERRA, SOL, CAMPO + " -"], f"os amados no alto, os odiados no fim ({ordem})")
        # 1.110.0 (o dono: «Mais contexto?»): o tamanho, a loja e quanto a mais por litro
        serra = await pg.locator("#jnCorpo .marca-l", has_text=SERRA).text_content()
        campo = await pg.locator("#jnCorpo .marca-l", has_text=CAMPO).text_content()
        check("1 L · Mercado Azul" in serra and "o menor por litro" in serra and "+18% por litro" in campo, f"o contexto ({serra} | {campo})")
        vaca = pg.locator("#jnCorpo .marca-l").nth(0)
        txt = " ".join((await vaca.inner_text()).split())
        check("Vocês amam" in txt and "Mercado Verde e mais 1" in txt and "R$ 4,59/L" in txt, f"o coração, a loja e o preço por litro ({txt})")
        check(await vaca.locator("img.marca-foto").get_attribute("src") == "api/marcas/foto?id=0123456789abcdef", "a foto pela rota daqui")
        await espera(pg, "() => document.querySelector('#jnCorpo img.marca-foto').naturalWidth > 0")
        # 1.144.0: a foto grande por cima da janela; o Voltar do celular fecha só a foto, e a janela fica
        await vaca.locator("img.marca-foto").click()
        await espera(pg, "() => !document.getElementById('fotoLb').hidden")
        await pg.wait_for_timeout(200)
        await pg.evaluate("history.back()")
        await pg.wait_for_timeout(500)
        check(await pg.evaluate("[document.getElementById('fotoLb').hidden, document.getElementById('janela').hidden]") == [True, False], "o Voltar fecha a foto e deixa a janela")
        campo = pg.locator("#jnCorpo .marca-l").nth(3)
        check("Vocês não gostam" in await campo.inner_text(), "o odiado diz")
        f = await campo.locator(".marca-esc").evaluate("e => getComputedStyle(e).filter + ' ' + getComputedStyle(e).opacity")
        check("grayscale" in f, f"o odiado em cinza ({f})")
        btns = await pg.evaluate("() => [...document.querySelectorAll('#jnCorpo .marca-l')[1].querySelectorAll('.gosto-btn')].map(b => [b.getAttribute('aria-label'), b.getAttribute('aria-pressed'), Math.round(b.getBoundingClientRect().width)])")
        check(btns == [["Amar: " + SERRA, "false", 36], ["Odiar: " + SERRA, "false", 36]], f"o Amar e o Odiar, só com o ícone e o nome para quem não vê ({btns})")
        check(await pg.evaluate("() => { const c = document.getElementById('jnCorpo'); return c.scrollWidth <= c.clientWidth; }"), "nada passa da largura")
        check(await pg.evaluate("() => [...document.querySelectorAll('#jnCorpo .marca-l')].every(l => l.scrollWidth <= l.clientWidth + 1)"), "cada linha cabe")
        await shot(pg, "marcas-janela")
        # 1.144.0: a seta para baixo do Procurar vai ao produto achado (o Enter escolhe), e para cima volta ao campo
        await pg.fill("#marcaBuscaIn", " ".join(reversed(SERRA.split())))  # 1.145.2: as palavras em qualquer ordem
        await pg.keyboard.press("ArrowDown")
        check((await pg.evaluate("document.activeElement.getAttribute('aria-label') || ''")).startswith("Escolher " + SERRA), "a seta para baixo vai ao produto achado")
        await pg.keyboard.press("ArrowUp")
        check(await pg.evaluate("document.activeElement.id") == "marcaBuscaIn", "para cima, volta ao campo")
        await pg.fill("#marcaBuscaIn", "")

        # Amar: vai para o alto, na hora; o mesmo toque tira; o Desfazer volta
        await pg.locator("#jnCorpo .marca-l").nth(1).locator('[data-gosto="amei"]').click()
        await espera(pg, "() => document.querySelectorAll('#jnCorpo .marca-l.amada').length === 2")
        ordem = await pg.evaluate(ORDEM)
        check(ordem == [SERRA + " +", VACA + " +", SOL, CAMPO + " -"], f"amado: sobe (entre os amados, o mais barato por litro primeiro) ({ordem})")
        check(casa.marcados[-1] == {"nome": SERRA, "tipo": "produto", "gosto": "amei"}, f"só o nome, o tipo e a marcação ({casa.marcados[-1]})")
        toast = await pg.text_content("#toast")
        check(toast.startswith('"' + SERRA + '" entrou nos amados') and "Desfazer" in toast, f"o aviso com o Desfazer ({toast})")
        serra = pg.locator("#jnCorpo .marca-l", has_text=SERRA)
        check(await serra.locator('[data-gosto="amei"]').get_attribute("aria-pressed") == "true", "o coração marcado")
        await pg.click("#gostoDesfazer")
        await espera(pg, "() => document.querySelectorAll('#jnCorpo .marca-l.amada').length === 1")
        check(casa.marcados[-1] == {"nome": SERRA, "tipo": "produto", "gosto": ""}, f"o Desfazer manda o de antes ({casa.marcados[-1]})")
        # Odiar: vai para o fim, em cinza
        await pg.locator("#jnCorpo .marca-l", has_text=SOL).locator('[data-gosto="odiei"]').click()
        await espera(pg, "() => document.querySelectorAll('#jnCorpo .marca-l.odiada').length === 2")
        ordem = await pg.evaluate(ORDEM)
        check(ordem == [VACA + " +", SERRA, SOL + " -", CAMPO + " -"], f"odiado: desce ({ordem})")
        await shot(pg, "marcas-odiado")
        # o mesmo toque tira (o coração do amado)
        await pg.locator("#jnCorpo .marca-l", has_text=VACA).locator('[data-gosto="amei"]').click()
        await espera(pg, "() => document.querySelectorAll('#jnCorpo .marca-l.amada').length === 0")
        check(casa.marcados[-1] == {"nome": VACA, "tipo": "produto", "gosto": ""}, "tirar dos amados")
        check((await pg.text_content("#toast")).startswith('"' + VACA + '" saiu dos amados'), "o aviso de tirar")
        # o Desfazer com o InventarIA fora: o aviso de erro; de novo, volta
        casa.inventario = False
        await pg.click("#gostoDesfazer")
        await espera(pg, "() => document.getElementById('toast').textContent === 'O InventarIA não respondeu. Tente de novo.'")
        casa.inventario = True
        await pg.locator("#jnCorpo .marca-l", has_text=VACA).locator('[data-gosto="amei"]').click()
        await espera(pg, "() => document.querySelectorAll('#jnCorpo .marca-l.amada').length === 1")
        # o InventarIA fora: o aviso de erro e tudo como estava
        casa.inventario = False
        antes = await pg.evaluate(ORDEM)
        await pg.locator("#jnCorpo .marca-l", has_text=SERRA).locator('[data-gosto="amei"]').click()
        await espera(pg, "() => document.getElementById('toast').textContent === 'O InventarIA não respondeu. Tente de novo.'")
        check(await pg.evaluate(ORDEM) == antes and await serra.locator('[data-gosto="amei"]').get_attribute("aria-pressed") == "false"
              and await serra.locator('[data-gosto="amei"]').is_enabled(), "fora do ar: nada muda, e dá para tentar de novo")
        casa.inventario = True

        # escolher: a busca guardada sumiu (o aviso, e a janela fica); depois, o item da lista vira o produto; o Desfazer volta
        api.respostas["POST api/marcas/escolher"] = (400, {"erro": "Essa marca não está mais na busca. Toque em Buscar de novo."})
        await pg.locator("#jnCorpo .marca-l", has_text=VACA).locator(".marca-esc").click()
        await espera(pg, "() => document.getElementById('toast').textContent === 'Essa marca não está mais na busca. Toque em Buscar de novo.'")
        check(not await pg.evaluate("document.getElementById('janela').hidden"), "o erro de escolher: a janela fica")
        api.respostas["POST api/marcas/escolher"] = (200, {"ok": True, "produto": VACA})
        await pg.locator("#jnCorpo .marca-l", has_text=VACA).locator(".marca-esc").click()
        await espera(pg, "() => document.getElementById('janela').hidden")
        toast = await pg.text_content("#toast")
        check(toast.startswith('"Leite" trocado por "' + VACA + '"') and "Desfazer" in toast, f"trocado, com o Desfazer ({toast})")
        check(await pg.locator("#wish li.item", has_text=VACA).count() == 1, "o produto escolhido na lista")
        await pg.click("#selDesfazer")
        await espera(pg, "() => [...document.querySelectorAll('#wish li.item .i-prod')].some(e => e.textContent === 'Leite')")
        check(await pg.locator("#wish li.item", has_text=VACA).count() == 0, "o Desfazer volta o «Leite»")

        # o «não achei» e o «parecido», pelo Buscar de novo
        await leite.locator("[data-buscaitem]").first.click()
        await espera(pg, "() => document.querySelectorAll('#jnCorpo .marca-l').length === 4", 6000)
        casa.recusa = True
        await pg.click('#jnCorpo [data-marcas="de-novo"]')
        await espera(pg, "() => document.getElementById('toast').textContent === 'Salve o CEP em Configurações › Casa antes de buscar.'")
        check(await pg.is_enabled('#jnCorpo [data-marcas="de-novo"]'), "recusado: dá para tentar de novo")
        casa.recusa, casa.vazio, casa.cai = False, True, 1  # a primeira leitura do andamento cai: a janela segue
        await pg.click('#jnCorpo [data-marcas="de-novo"]')
        await espera(pg, "() => /Não achei Leite nas lojas com busca no site \\(Mercado Azul, Mercado Verde\\)/.test(document.getElementById('jnCorpo').textContent)", 12000)
        casa.vazio, casa.parecido, casa.sem_inventario = False, True, True
        await pg.click('#jnCorpo [data-marcas="de-novo"]')
        # 1.130.1: o parecido sem a frase «Parecido: as lojas não têm com esse nome»; a lista vem como as outras
        await espera(pg, "() => document.querySelectorAll('#jnCorpo .marca-l').length > 0 && /O InventarIA não está compartilhando/.test(document.getElementById('jnCorpo').textContent)", 6000)
        check(await pg.locator("#jnCorpo .marca-l").count() > 0 and "Parecido:" not in await pg.text_content("#jnCorpo"), "o não achei e o parecido, sem a frase")
        check("O InventarIA não está compartilhando: ligue em InventarIA › Opções." in await pg.text_content("#jnCorpo")
              and await pg.locator("#jnCorpo [data-gosto]").count() == 0, "sem o InventarIA: o porquê no lugar do amar e do odiar")
        casa.sem_inventario = False
        # 1.130.1: o Buscar preço do cartão busca só o preço, sem a janela (o Buscar item abre sempre o Escolher a marca)
        await pg.click("#jnX")
        await espera(pg, "() => document.getElementById('janela').hidden")
        async with pg.expect_request(lambda r: "api/buscar-itens" in r.url and r.method == "POST") as rq:
            await leite.locator("[data-buscapreco]").first.click()
        check(json.loads((await rq.value).post_data) == {"itens": ["Leite"]} and await pg.evaluate("document.getElementById('janela').hidden"), "só o preço, sem a janela")
        async with pg.expect_request(lambda r: "api/buscar-itens" in r.url and r.method == "POST") as rq:
            await pg.locator("#wish li.item", has_text="Sabão Brilhex").locator("[data-buscapreco]").first.click()
        check(json.loads((await rq.value).post_data) == {"itens": ["Sabão Brilhex 1 kg"]} and await pg.evaluate("document.getElementById('janela').hidden"),
              "com marca: a busca de sempre")

        # a dica do Novo item: o amado (tocar usa o nome) e o odiado em laranja; as marcações de agora já valem
        await pg.evaluate("() => { document.getElementById('toast').hidden = true; }")
        await pg.click("#tabAdd")
        await espera(pg, "() => document.getElementById('jnTitTxt').textContent === 'Novo item'")
        await pg.fill("#novoItem", "leite")
        await espera(pg, "() => !document.getElementById('addGosto').hidden")
        dica = await pg.evaluate("() => [...document.querySelectorAll('#addGosto > span')].map(s => s.textContent.replace(/\\s+/g, ' '))")
        check(dica == ["Vocês amam: " + VACA, "Vocês marcaram " + SOL + " como odiado."], f"o amado e o odiado de agora (o Odiar da janela já vale) ({dica})")
        await pg.locator("#addGosto [data-usar-gosto]").first.click()
        check(await pg.input_value("#novoItem") == VACA, "tocar usa o nome")
        await pg.fill("#novoItem", "Leite Campo Verde")
        await espera(pg, "() => /odiada/.test(document.getElementById('addGosto').textContent)")
        dica = " ".join((await pg.text_content("#addGosto")).split())
        check(dica == "Vocês marcaram a marca Campo Verde como odiada.", f"o aviso do odiado ({dica})")
        cor = await pg.evaluate("() => [getComputedStyle(document.querySelector('#addGosto .gd-odiado')).color, getComputedStyle(document.documentElement).getPropertyValue('--warn')]")
        check(cor[0] == "rgb(126, 83, 0)", f"em laranja, a cor de aviso do app ({cor})")
        check(await pg.is_enabled("#addOk"), "nunca impede de pôr")
        await shot(pg, "marcas-dica")
        await pg.fill("#novoItem", "Arroz")
        await espera(pg, "() => document.getElementById('addGosto').hidden")
        check(True, "sem amado nem odiado, sem dica")
        check(not erros, f"sem erro na página ({erros})")
        await b.close()

        # escuro, no computador: a janela larga
        api2 = ApiFalsa("vazio")
        casa2 = Casa()
        api2.estado = api.estado
        api2.respostas.update({"POST api/marcas": casa2.post_marcas, "GET api/marcas": casa2.get_marcas, "GET api/gostos": lambda _r: (200, casa2.gostos())})
        b, pg = await pagina(p, largura=1280, altura=800, escuro=True, toque=False, abertos=True)
        await pg.context.route(URL + "**", api2.servir)
        await pg.context.route(URL + "api/marcas/foto**", lambda r: r.fulfill(body=PNG, content_type="image/png"))
        await pg.goto(URL)
        await espera(pg, "() => document.querySelectorAll('#wish li.item').length > 0")
        await pg.locator("#wish li.item", has_text="Leite").filter(has_not_text="UHT").locator("[data-buscaitem]").first.click()
        await espera(pg, "() => document.querySelectorAll('#jnCorpo .marca-l').length === 4", 6000)
        check(await pg.evaluate("() => document.querySelector('#janela .janela').classList.contains('larga')"), "a janela larga")
        await shot(pg, "marcas-escuro")
        await b.close()
    resumo()


asyncio.run(main())
