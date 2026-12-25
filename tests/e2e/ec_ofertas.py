# EconomIA 0.19.0: a tela Ofertas: categorias, resumo (melhor cupom e destaque), filtro por loja, ordem (o que
# está na lista primeiro), "Não mostrar" (só esta oferta ou o tipo inteiro) e "Mostrar de novo", escondidas pelo perfil
# (1.8.0: no fim, em Escondidas (N), recolhidas até um toque; os cupons vencidos também, em Vencidos (N)),
# receita, clube, cupons com a validade (vence em, não confirmado, vencido, até) e o Copiar, "Sem preços de", Online
# com frete, prazo e os mercados da região, pet shops só para o pet da casa e a categoria vazia.
import asyncio
from datetime import datetime, timedelta, timezone

from playwright.async_api import async_playwright

from base_e2e import ABAS, CEP, SHOTS, App, abre_acoes, abrir_mais, categoria, check, espera, pagina, resumo

HOJE = (datetime.now(timezone.utc) - timedelta(hours=3)).date()
D = lambda n: (HOJE + timedelta(days=n)).isoformat()  # noqa: E731


def oferta(i, rede, produto, por, de=None, **kw):
    return dict({"id": i, "rede": rede, "produto": produto, "preco_oferta": por, "preco_normal": de, "tipo": "promo" if de else "preco", "tags": []}, **kw)


OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "lista": [], "categorias": [
    categoria("farmacias", [("farm-panvel", "Panvel", 0.8), ("farm-nissei", "Farmácias Nissei", 1.4), ("farm-vida", "Farmácia Vida", 1.0)], ofertas=[
        oferta("o-cerveja", "farm-panvel", "Cerveja Heineken 350 ml", 4.49, 5.99, tags=["alcool"]),
        oferta("o-protetor", "farm-panvel", "Protetor solar Nivea FPS 50 · 200 ml", 59.9, 79.9, tags=["skincare"], fonte="https://www.panvel.com/panvel/protetor-solar-nivea-fps-50/p-12345"),
        oferta("o-dipirona", "farm-nissei", "Dipirona 1 g · 10 comprimidos", 8.9, 12.9, receita="mip", fonte="https://www.farmaciasnissei.com.br/"),
        oferta("o-fralda", "farm-nissei", "Fralda Pampers Confort Sec G", 79.9, 99.9, tags=["bebe"]),
        oferta("o-shampoo", "farm-panvel", "Shampoo Seda 325 ml", 11.9, 15.9, tipo="clube", fonte="https://www.panvel.com/ofertas/", tamanho={"quantidade": 0.325, "unidade": "L"}),
        oferta("o-rivotril", "farm-nissei", "Rivotril 2 mg", 9.9, receita="tarja")],
        cupons=[{"rede": "farm-panvel", "codigo": "PANVEL20", "valor": 20, "beneficio": "R$ 20 de desconto", "condicao": "Acima de R$ 100", "valido_ate": D(2), "status": "confirmado"},
                {"rede": "farm-nissei", "codigo": "NISSEI10", "valor": 10, "beneficio": "10% em tudo", "condicao": "No app", "valido_ate": None, "status": "testar"},
                {"rede": "farm-panvel", "codigo": "VELHO", "valor": 5, "beneficio": "R$ 5", "condicao": "", "valido_ate": D(-1), "status": "confirmado"},
                {"rede": "farm-nissei", "codigo": "NATAL", "valor": 15, "beneficio": "15% no Natal", "condicao": "", "valido_ate": D(60), "status": "confirmado"},
                # os que só estão no app da loja (duas vezes a Panvel): 1.144.0, um cartão só, com o nome das lojas
                {"rede": "farm-panvel", "codigo": None, "beneficio": "Cupons do app", "condicao": "Entra pelo print do app", "valido_ate": None, "status": "login"},
                {"rede": "farm-nissei", "codigo": None, "beneficio": "Cupons do app", "condicao": "Entra pelo print do app", "valido_ate": None, "status": "login"},
                {"rede": "farm-panvel", "codigo": None, "beneficio": "Clube no app", "condicao": "Entra pelo print do app", "valido_ate": None, "status": "login"}]),
    categoria("mercados", [("merc-giassi", "Giassi", 1.1, {"preco_fonte": {"como": "api", "exemplo": "Arroz 5 kg por R$ 21,90"}})]),
    categoria("petshops", [("pets-cobasi", "Cobasi", 1.0)], ofertas=[
        oferta("o-golden", "pets-cobasi", "Ração Golden Gatos Castrados 10 kg", 159.9, 189.9, tags=["pet", "gato"]),
        oferta("o-pedigree", "pets-cobasi", "Ração Pedigree Cães Adultos 15 kg", 139.9, 169.9, tags=["pet", "cachorro"])]),
    categoria("online", [("onli-amazon", "Amazon", None, {"horario": "Entrega no seu CEP"}), ("onli-bistek", "Bistek", None, {"regional": True})], ofertas=[
        oferta("o-cafe", "onli-amazon", "Café Pilão 500 g", 18.9, 22.9, frete=0, prazo_dias=2, vendedor="Amazon", oficial=True, tags=["cafe"]),
        oferta("o-arroz", "onli-bistek", "Arroz Tio João 5 kg", 24.9, 29.9, frete=None, frete_carrinho=True)])]}


# cada oferta: a altura, o nome na largura toda, o preço, o «De» e o desconto numa linha, e nada para fora
OFERTA = """() => [...document.querySelectorAll('#deals .deal')].map((d) => { const r = d.getBoundingClientRect(), m = (s) => { const e = d.querySelector(s); return e && e.getBoundingClientRect(); };
  const t = m('.d-txt'), por = m('.por'), de = m('.price > .de'), off = m('.off'), un = d.querySelector('.por + .de');
  return {alto: Math.round(r.height), nome: t.width >= r.width - 2, preco: !off || off.top < por.bottom && off.bottom > por.top,
    selo: off ? Math.round(off.left - Math.max(por.right, de.right)) : 0, un: un ? un.textContent : '',
    cabe: [...d.querySelectorAll('*')].every((e) => { const q = e.getBoundingClientRect(); return !q.width || q.right <= r.right + 1 && q.left >= r.left - 1; })}; })"""


def antes(S):
    S.gravar_json(S.OFERTAS, OFERTAS)
    # 1.36.3: a busca do site da Panvel funcionou no teste da loja
    S.gravar_json(S.LOJAS_SITE, {"https://www.panvel.com": {"nome": "Panvel", "busca": "/busca?q={}"}})


async def deals(pg):
    return [t.strip() for t in await pg.locator("#deals .d-prod").all_inner_texts()]


async def escondidas(pg):
    """Escondidas (N) no fim das ofertas: o título (ou None), se está aberta e os produtos dela."""
    d = pg.locator("#dealsInat details.inativas")
    if not await d.count():
        return None, False, []
    return ((await d.locator("summary").inner_text()).strip(), await d.evaluate("(e) => e.open"),
            [t.strip() for t in await d.evaluate("(e) => [...e.querySelectorAll('.d-prod')].map((x) => x.textContent)")])


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["farmacias", "mercados", "petshops", "online"],
           "lista": [{"produto": "Protetor solar Nivea FPS 50"}], "clubes": ["farm-panvel"],
           "perfil": {"adultos": 2, "criancas": 0, "bebes": 0, "pets": {"gato": 1, "cachorro": 0, "outros": 0}, "interesses": ["cafe"], "nunca": [], "restricoes": []},
           "cupons_meus": [{"id": "meu-1", "rede": "farm-panvel", "beneficio": "20% em protetor solar", "valido_ate": D(10), "produto": "Protetor solar"}]}
    with App(cfg, buscar=False, antes=antes) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, permissoes=["clipboard-read", "clipboard-write"])
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await pg.click('.tabbar [data-view="ofertas"]')
            await espera(pg, "() => document.querySelectorAll('#deals .deal').length > 0")
            cats = [t.strip() for t in await pg.locator("#cats button").all_inner_texts()]
            check(cats == ["Farmácias", "Mercados", "Pet shops", "Online"], f"categorias ({cats})")
            # 1.144.0 (a revisão final: as categorias eram outro desenho, e a última saía da tela no celular): as abas da família, com
            # 50 px, inteiras no celular (só o nome) e com o ícone no computador
            for larg in (390, 320, 1280):
                await pg.set_viewport_size({"width": larg, "height": 844})
                await pg.wait_for_timeout(200)
                ab = await pg.evaluate(ABAS, "#cats")
                check(ab["papel"] == ["tablist", "tab"] and ab["marcadas"] == 1 and ab["alto"] == 50 and ab["cabe"] and ab["icones"] == (0 if larg < 600 else 4)
                      and ab["letra"] == ("13px" if larg < 600 else ab["letra"]), f"{larg} px: as abas das categorias inteiras, com 50 px ({ab})")
            await pg.set_viewport_size({"width": 390, "height": 844})
            check(await pg.text_content("#screenTitle") == "Ofertas", "título da tela")
            # ordem: a da lista primeiro; a fralda (sem crianças no perfil) fica escondida
            d = await deals(pg)
            check(d[0] == "Protetor solar Nivea FPS 50 · 200 ml" and "Fralda Pampers Confort Sec G" not in d, f"o item da lista primeiro e a fralda escondida ({d})")
            check("Está na sua lista" in await pg.locator("#deals .deal").first.inner_text(), "diz por que está em primeiro")
            # resumo
            check(await pg.text_content("#sumCupom") == "PANVEL20", "melhor cupom: o confirmado de maior valor, dentro da validade")
            check("Panvel · R$ 20 de desconto · vence em 2 dias" in await pg.text_content("#sumCupomS"), f"cupom com loja e validade ({await pg.text_content('#sumCupomS')})")
            check(await pg.text_content("#sumTop") == "−25%", f"destaque: −25% ({await pg.text_content('#sumTop')})")
            tit, aberta, prods = await escondidas(pg)
            check(tit == "Escondidas (1)" and not aberta and prods == ["Fralda Pampers Confort Sec G"], f"a escondida pelo perfil no fim, recolhida, com o nome e a contagem ({tit}, {aberta}, {prods})")
            check(await pg.locator("#factHid, #sumHid").count() == 0, "sem a faixa das escondidas no alto")
            fim = await pg.evaluate("() => [document.querySelector('#deals').getBoundingClientRect().bottom, document.querySelector('#dealsInat').getBoundingClientRect().top]")
            check(fim[1] >= fim[0], f"depois das outras ofertas ({fim})")
            # receita, clube, preço atual
            dip = pg.locator("#deals .deal", has_text="Dipirona")
            check("Sem receita" in await dip.inner_text(), "remédio sem receita marcado")
            riv = (await pg.locator("#deals .deal", has_text="Rivotril").inner_text()).replace("\xa0", " ")
            check("Tarja vermelha · com receita" in riv and "Preço atual" in riv, "tarja vermelha e preço sem o 'de'")
            sh = (await pg.locator("#deals .deal", has_text="Shampoo").inner_text()).replace("\xa0", " ")
            check("SEU CLUBE" in sh.upper() and "Sem clube R$ 15,90" in sh, f"oferta de clube de quem é do clube ({sh[:80]})")
            check(await pg.locator('#deals .deal', has_text="Protetor").locator('a[href="https://www.panvel.com/panvel/protetor-solar-nivea-fps-50/p-12345"]').count() == 1, "link da fonte")
            # 1.36.1: a fonte é a página das ofertas (não a do produto): o Abrir na loja procura o produto no site da loja,
            # 1.36.3: pela busca do próprio site, quando ela funcionou no teste da loja; só sem ela, no Google
            href = await pg.locator('#deals .deal', has_text="Shampoo").locator(".d-acts a").get_attribute("href")
            check(href == "https://www.panvel.com/busca?q=Shampoo%20Seda%20325%20ml", f"procura o produto na busca do site da loja ({href})")
            href = await pg.locator('#deals .deal', has_text="Dipirona").locator(".d-acts a").get_attribute("href")
            check(href == "https://www.google.com/search?q=site%3Afarmaciasnissei.com.br%20Dipirona%201%20g", f"sem a busca do site: no Google ({href})")
            await pg.locator("#v-ofertas").screenshot(path=SHOTS + "/eco-farmacias.png")
            # sem preços: a loja do raio sem nada
            sp = await pg.text_content("#semPrecos")
            check("Sem preços" in sp and "Farmácia Vida" in sp and "Mandar encarte" in sp and "Adicionar site" in sp, f"loja sem preços ({sp})")
            # 1.54.4 (o padrão da família: todo botão com texto tem ícone)
            check(await pg.locator("#semPrecos button:not(:has(svg))").count() == 0, "os botões do Sem preços de com o ícone")
            # 1.134.0 (o dono: "deixa ocupar a largura inteira"): a faixa na largura da linha das abas, no celular e no computador
            sp_w = "() => { const s = document.getElementById('semPrecos').getBoundingClientRect(), c = document.querySelector('#v-ofertas .catbar').getBoundingClientRect(); return [Math.round(s.width), Math.round(c.width), Math.round(s.left - c.left)]; }"
            for larg in (390, 1280):
                await pg.set_viewport_size({"width": larg, "height": 844})
                await pg.wait_for_timeout(200)
                w = await pg.evaluate(sp_w)
                check(w[0] == w[1] and w[2] == 0 and w[0] > larg / 2, f"{larg} px › o Sem preços na largura inteira ({w})")
            await pg.set_viewport_size({"width": 390, "height": 844})
            await pg.wait_for_timeout(200)
            # filtro por loja
            # 1.150.1 (o dono, com o print da caixa fechada de um filtro: "deveria aparecer todas na tela, conforme padrão"): no
            # Filtros, um botão por loja; no celular ele começa fechado, com a escolhida ao lado do nome
            fl = pg.locator("#ofFiltrosL")
            check(await fl.get_attribute("aria-expanded") == "false" and " ".join((await fl.inner_text()).split()) == "Filtros · Todas as lojas" and await pg.locator("#filters").is_hidden(), f"o Filtros fechado no celular ({await fl.inner_text()!r})")
            await fl.click()
            filtros = [t.strip() for t in await pg.locator("#filters .pick").all_inner_texts()]
            check(filtros == ["Todas", "Panvel", "Farmácias Nissei"], f"filtros: só as lojas com oferta, sem a Farmácia Vida ({filtros})")
            med = await pg.locator("#filters .pick").evaluate_all("(x) => x.map((b) => { const r = b.getBoundingClientRect(), g = b.parentElement.getBoundingClientRect(), u = [...b.parentElement.children].filter((c) => Math.abs(c.getBoundingClientRect().top - r.top) < 2).pop().getBoundingClientRect(); return [Math.round(r.height), Math.round(g.right - u.right), b.scrollWidth <= b.clientWidth, !!b.querySelector('svg')]; })")
            check(all(m[0] == med[0][0] >= 48 and m[2] and m[3] for m in med), f"os botões da mesma altura, com o ícone e o nome inteiro ({med})")
            await pg.screenshot(path=f"{SHOTS}/ec-ofertas-filtros.png")
            await pg.click('#filters [data-loja="farm-nissei"]')
            check(await pg.locator('#filters .pick[aria-pressed="true"]').all_inner_texts() == ["Farmácias Nissei"], "só a Nissei marcada")
            check(await deals(pg) == ["Dipirona 1 g · 10 comprimidos", "Rivotril 2 mg"], f"só a Nissei ({await deals(pg)})")
            await pg.click('#filters [data-loja="todas"]')
            await pg.fill("#ofBusca", "dipirona")
            check(await deals(pg) == ["Dipirona 1 g · 10 comprimidos"], f"a busca nas ofertas ({await deals(pg)})")
            await pg.fill("#ofBusca", "xyz")
            check(await pg.text_content("#deals .busca-nada p") == "Nada com esse nome. Tente outra palavra.", "nada com a palavra")
            # 1.103.0 (o dono: "o botão procurar deve estar lá no topo com opção de abrir e fechar, nosso padrão"): o Procurar
            # no alto da tela, fora do cartão das Ofertas, com o Abrir tudo ao lado; vale também para os cupons
            check(await pg.locator("#ofLinha #ofBusca").count() == 1 and await pg.locator('section[aria-labelledby="h-ofertas"] #ofBusca').count() == 0
                  and await pg.locator("#ofLinha #ofDobrar").is_visible(), "o Procurar no alto, com o Abrir tudo ao lado")
            check(await pg.text_content("#tickets") == "Nada com esse nome. Tente outra palavra.", "os cupons também pelo Procurar")
            await pg.fill("#ofBusca", "nissei")
            cups = [t.replace("\xa0", " ") for t in await pg.locator("#tickets .ticket").all_inner_texts()]
            check(len(cups) == 3 and all("nissei" in c.lower() and "panvel" not in c.lower() for c in cups), f"só os cupons da Nissei, com o que está no app dela ({cups})")
            await pg.fill("#ofBusca", "")
            check(await pg.locator("#tickets .ticket").count() >= 3, "sem nada escrito, os cupons de volta")
            await pg.click('#filters [data-loja="farm-nissei"]')
            # o Destaque leva à oferta: volta para Todas e a linha pisca no meio da tela
            await pg.click("#factTop")
            check(await pg.locator('#filters .pick[aria-pressed="true"]').all_inner_texts() == ["Todas"], "o Destaque volta para Todas")
            linha = pg.locator('#deals .deal', has_text="Protetor solar")
            check("achada" in (await linha.get_attribute("class")), "a oferta do Destaque fica marcada")
            await pg.wait_for_timeout(900)
            caixa = await linha.bounding_box()
            check(0 < caixa["y"] < 844 - caixa["height"], f"e aparece na tela ({caixa})")
            # 1.103.0 (o dono: "nao consigo retrair o destaque para você.. mesmo tendo o botão"): o Resumo é um cartão que fecha
            # pelo título; a seta do Destaque é a de ir (→), não a de fechar
            await pg.click("#h-ofresumo")
            check(await pg.locator("#factTop").is_hidden() and await pg.locator("#factCupom").is_hidden()
                  and "fechada" in await pg.get_attribute("#resumo", "class"), "o Resumo fecha pelo título")
            await pg.click("#h-ofresumo")
            check(await pg.locator("#factTop").is_visible(), "e abre de novo")
            check(await pg.locator('#factTop .k svg path[d="M9 6l6 6-6 6"]').count() == 0, "o Destaque sem a seta de fechar")
            # 1.144.0 (a revisão final: quatro botões iguais em cada oferta e o nome numa coluna estreita, nem três por tela): à vista,
            # o Abrir na loja e as Ações; o resto abre embaixo, num toque nas Ações, e fecha no outro
            check(await pg.locator('#deals .abre-acoes[aria-expanded="false"]').count() == len(await deals(pg)) and await pg.locator('#deals [data-act="avaliar"]').count() == 0,
                  "cada oferta com as Ações, fechadas")
            alt = await pg.evaluate(OFERTA)
            check(all(x["alto"] <= 215 and x["nome"] and x["preco"] for x in alt), f"390 px: o nome na largura toda, o preço e o desconto numa linha e a oferta baixa ({alt})")
            check(all(x["selo"] <= 14 for x in alt) and [x["un"].replace("\xa0", " ") for x in alt if x["un"]] == ["R$ 36,62/L"],
                  f"390 px: o desconto ao lado do preço, também na oferta com o preço por litro na linha de baixo ({[(x['selo'], x['un']) for x in alt]})")
            bts = linha.locator(".d-acts .d-btn")
            check([x.strip() for x in await bts.all_inner_texts()] == ["Abrir na loja", "Ações"], "Abrir na loja e Ações")
            await abre_acoes(linha)
            acts = [x.strip() for x in await bts.all_inner_texts()]
            check(acts == ["Abrir na loja", "Ações", "Comparar preço", "Vale a pena?", "Não mostrar"], f"nas Ações, Comparar preço, Vale a pena? e Não mostrar ({acts})")
            check(await pg.locator('#deals .abre-acoes[aria-expanded="true"]').count() == 1, "só as desta oferta")
            # 1.36.0: botões do app, dois por linha, do mesmo tamanho, com 50 px (o link da oferta virou o Abrir na loja)
            cx = [await bts.nth(i).bounding_box() for i in range(5)]
            check(abs(cx[0]["y"] - cx[1]["y"]) < 2 and abs(cx[2]["y"] - cx[3]["y"]) < 2 and cx[2]["y"] > cx[0]["y"] + 10
                  and abs(cx[0]["width"] - cx[3]["width"]) < 2 and all(abs(c["height"] - 50) < 1 for c in cx), f"dois por linha, com 50 px ({cx})")
            await linha.locator('[data-act="menu"]').click()
            check(await linha.locator(".hide-menu").count() == 1, "o Não mostrar abre as escolhas dele")
            await linha.locator(".abre-acoes").click()
            check(await bts.count() == 2 and await linha.locator(".hide-menu").count() == 0, "outro toque nas Ações fecha tudo")
            for larg in (320, 1000, 1280):
                await pg.set_viewport_size({"width": larg, "height": 844})
                await pg.wait_for_timeout(200)
                alt = await pg.evaluate(OFERTA)
                check(all(x["alto"] <= (250 if larg == 320 else 160) and x["cabe"] for x in alt), f"{larg} px: cada oferta baixa e sem estourar ({alt})")
            await pg.set_viewport_size({"width": 390, "height": 844})
            await pg.evaluate("window.scrollTo(0, 0)")
            # Não mostrar: o tipo inteiro (bebidas alcoólicas), ver as escondidas e mostrar de novo
            cerveja = pg.locator("#deals .deal", has_text="Cerveja")
            await abre_acoes(cerveja)
            await cerveja.locator('[data-act="menu"]').click()
            menu = await pg.locator("#deals .hide-menu").inner_text()
            check("Só esta oferta" in menu and "Nada de bebidas alcoólicas" in menu, f"menu de esconder ({menu})")
            await pg.click('#deals [data-act="nunca"]')
            await pg.wait_for_timeout(800)
            check("alcool" in app.config_salva()["perfil"]["nunca"], "gravado em Nunca mostrar")
            tit, aberta, prods = await escondidas(pg)
            check("Cerveja Heineken 350 ml" not in await deals(pg) and tit == "Escondidas (2)" and "Cerveja Heineken 350 ml" in prods, f"some e conta nas escondidas ({tit}, {prods})")
            await pg.click("#dealsInat summary")
            check((await escondidas(pg))[1], "um toque abre as escondidas")
            await pg.locator("#dealsInat").screenshot(path=SHOTS + "/eco-escondidas.png")
            muted = pg.locator("#dealsInat .deal.muted", has_text="Cerveja")
            check(await muted.count() == 1 and "Você pediu para não mostrar bebidas alcoólicas" in await muted.inner_text(), "escondida aparece apagada, com o motivo")
            fralda = pg.locator("#dealsInat .deal.muted", has_text="Fralda")
            check("Não há crianças no seu perfil" in await fralda.inner_text() and await fralda.locator('[data-act="perfil"]').count() == 1, "a do perfil: Ajustar no perfil")
            await muted.locator('[data-act="mostrar"]').click()
            await pg.wait_for_timeout(800)
            check("alcool" not in app.config_salva()["perfil"]["nunca"], "Mostrar de novo tira de Nunca mostrar")
            check("Cerveja Heineken 350 ml" in await deals(pg) and (await escondidas(pg))[:2] == ("Escondidas (1)", True), "volta para as ofertas; as escondidas continuam abertas")
            await pg.click("#dealsInat summary")
            check(not (await escondidas(pg))[1], "outro toque recolhe")
            # Só esta oferta
            await abre_acoes(pg.locator("#deals .deal", has_text="Dipirona"))
            await pg.locator("#deals .deal", has_text="Dipirona").locator('[data-act="menu"]').click()
            await pg.click('#deals [data-act="esconder"]')
            await pg.wait_for_timeout(800)
            check(app.config_salva().get("ocultas") == ["o-dipirona"], "Só esta oferta: o id fica em ocultas")
            check("Dipirona 1 g · 10 comprimidos" not in await deals(pg) and "Dipirona 1 g · 10 comprimidos" in (await escondidas(pg))[2], "e ela vai para as escondidas")
            # 1.11.0: Nunca uma palavra (em qualquer loja e tamanho), trocando a palavra antes; fica em Configurações › Casa › Nunca mostrar
            await abre_acoes(pg.locator("#deals .deal", has_text="Cerveja"))
            await pg.locator("#deals .deal", has_text="Cerveja").locator('[data-act="menu"]').click()
            termo = pg.locator('#deals [data-act="termo"]')
            check((await termo.inner_text()).strip() == "Nunca “cerveja”", f"a palavra sugerida é a do produto ({await termo.inner_text()})")
            await termo.click()
            campo = pg.locator("#termoIn")
            # o PADROES.md, «Nada abre o teclado sozinho»: o campo vem com a palavra, e o teclado só abre no toque nele
            check(await campo.input_value() == "cerveja" and await campo.is_editable(), "dá para trocar a palavra")
            await pg.locator("#deals .termo-form").screenshot(path=SHOTS + "/eco-nunca-palavra.png")
            await campo.fill("Heineken")
            await campo.press("Enter")
            await pg.wait_for_timeout(800)
            check(app.config_salva()["perfil"].get("nunca_produtos") == ["Heineken"], "a palavra fica em Nunca mostrar")
            check("Cerveja Heineken 350 ml" not in await deals(pg) and "Cerveja Heineken 350 ml" in (await escondidas(pg))[2], "a oferta some e vai para as escondidas")
            await pg.click("#dealsInat summary")
            mt = pg.locator("#dealsInat .deal.muted", has_text="Cerveja")
            check("Você pediu para nunca mostrar “Heineken”" in await mt.inner_text(), "com o motivo")
            await pg.click("#dealsInat summary")
            await abrir_mais(pg, "casa")
            chips = [t.strip() for t in await pg.locator("#pNuncaProd .nunca-t").all_inner_texts()]
            check(chips == ["Heineken"], f"em Configurações › Casa › Nunca mostrar ({chips})")
            await pg.fill("#nuncaProdIn", "  ")
            await pg.press("#nuncaProdIn", "Enter")
            await pg.wait_for_timeout(300)
            check(app.config_salva()["perfil"]["nunca_produtos"] == ["Heineken"], "vazio não entra")
            await pg.fill("#nuncaProdIn", "Energético")
            await pg.press("#nuncaProdIn", "Enter")
            await pg.wait_for_timeout(800)
            check(app.config_salva()["perfil"]["nunca_produtos"] == ["Heineken", "Energético"] and await pg.input_value("#nuncaProdIn") == "", "e dá para escrever uma aqui")
            await pg.evaluate("document.getElementById('h-nunca').scrollIntoView({block: 'start'})")
            await pg.wait_for_timeout(3000)  # o aviso some
            await pg.locator("#h-nunca").locator("xpath=ancestor::section[1]").screenshot(path=SHOTS + "/eco-nunca-casa.png")
            await pg.locator('#pNuncaProd [data-termo="Heineken"]').click()
            await pg.wait_for_timeout(800)
            check(app.config_salva()["perfil"]["nunca_produtos"] == ["Energético"], "um toque tira a palavra")
            await pg.click('.tabbar [data-view="ofertas"]')
            await pg.wait_for_timeout(500)
            check("Cerveja Heineken 350 ml" in await deals(pg), "e a oferta volta")
            # cupons e validade
            t = pg.locator("#tickets .ticket")
            textos = [x.replace("\xa0", " ").upper() for x in await t.all_inner_texts()]  # os selos são em maiúsculas
            check(len(textos) == 5 and "SEU CUPOM" in textos[0] and "JÁ ESTÁ NO APP DA LOJA" in textos[0], f"o seu cupom do app primeiro ({textos[:1]})")
            # 1.144.0 (a revisão final: «pelo print do app» vinha três vezes no cartão de cada loja): os do app da loja num cartão só, no
            # fim, com o nome delas (uma vez cada) e o botão que leva aos Cupons do app
            check(" ".join(textos[4].split()) == "NO APP DA LOJA PANVEL E FARMÁCIAS NISSEI MANDAR PRINT" and not any("PELO PRINT" in x for x in textos), f"os do app da loja, juntos ({textos[4]})")
            chip = lambda cod: next((x for x in textos if cod in x), "")  # noqa: E731
            check("VENCE EM 2 DIAS" in chip("PANVEL20"), "vence em 2 dias")
            check("NÃO CONFIRMADO" in chip("NISSEI10"), "cupom a testar: não confirmado")
            # 1.8.0: o vencido no fim, em Vencidos (1), recolhido até um toque
            venc = pg.locator("#ticketsInat details.inativas")
            check(chip("VELHO") == "" and await venc.count() == 1 and (await venc.locator("summary").inner_text()).strip() == "Vencidos (1)" and not await venc.evaluate("(e) => e.open"),
                  "o vencido fora dos outros, em Vencidos (1), recolhido")
            await venc.locator("summary").click()
            v = (await venc.locator(".ticket").inner_text()).replace("\xa0", " ").upper()
            check(await venc.evaluate("(e) => e.open") and "VELHO" in v and "VENCIDO" in v, f"um toque mostra o vencido ({v[:60]})")
            await venc.locator("summary").click()
            fim = (HOJE + timedelta(days=60))
            check(f"ATÉ {fim:%d/%m/%Y}" in chip("NATAL"), f"longe: a data ({chip('NATAL')[-30:]})")
            await pg.locator('#tickets .copy[data-code="PANVEL20"]').click()
            await espera(pg, "() => /Copiado|Selecionado/.test(document.querySelector('#tickets .copy[data-code=\"PANVEL20\"]').textContent)")
            check(True, "Copiar o código")
            forma = await pg.locator("#tickets .chip.deal").evaluate_all("es => es.map(e => [getComputedStyle(e).display, Math.round(e.getBoundingClientRect().height)])")
            check(len(forma) == 1 and all(d in ("flex", "inline-flex") and h < 30 for d, h in forma), f"o selo de validade urgente é um selo, não uma linha de oferta ({forma})")
            await pg.locator("#tickets").screenshot(path=SHOTS + "/eco-cupons.png")
            await pg.click('#tickets [data-ir="cupons"]')
            await pg.wait_for_timeout(700)
            onde = await pg.evaluate("() => { const r = document.getElementById('cupMeus').getBoundingClientRect(); return [document.getElementById('screenTitle').textContent, r.top >= 0 && r.top < innerHeight - 120]; }")
            check(onde == ["Lojas", True], f"o Mandar print leva aos Cupons do app, em Lojas ({onde})")
            await pg.click('.tabbar [data-view="ofertas"]')
            await pg.wait_for_timeout(300)
            # Online: frete, prazo, loja oficial, mercado da região
            await pg.click('#cats [data-cat="online"]')
            await pg.wait_for_timeout(300)
            check(await pg.text_content("#ofertasMeta") == "Preço com frete para o seu CEP.", "online: preço com frete")
            grupo = pg.locator('#filters [aria-label="Mercados da região que entregam"]')
            soltas = [t.strip() for t in await pg.locator('#filters [aria-label="Loja"] .pick').all_inner_texts()]
            check(await grupo.count() == 1 and "Bistek" in await grupo.text_content() and "Amazon" in soltas, f"os mercados da região separados ({soltas})")
            cafe = (await pg.locator("#deals .deal", has_text="Café").inner_text()).replace("\xa0", " ")
            check("Frete grátis" in cafe and "Chega em 2 dias" in cafe and "Loja oficial" in cafe and "Você se interessa por café" in cafe, f"café na Amazon ({cafe[:120]})")
            arroz = await pg.locator("#deals .deal", has_text="Arroz").inner_text()
            check("Frete no carrinho" in arroz and "Mercado da região" in arroz, "arroz no Bistek: frete no carrinho")
            await pg.locator("#v-ofertas").screenshot(path=SHOTS + "/eco-online.png")
            # Pet shops: só o do gato da casa; Mercados sem ofertas
            await pg.click('#cats [data-cat="petshops"]')
            check(await deals(pg) == ["Ração Golden Gatos Castrados 10 kg"], f"pet shop: só a ração de gato ({await deals(pg)})")
            check((await escondidas(pg))[::2] == ("Escondidas (1)", ["Ração Pedigree Cães Adultos 15 kg"]), f"a de cachorro escondida ({await escondidas(pg)})")
            await pg.click('#cats [data-cat="mercados"]')
            check("Nenhuma oferta nas lojas que você acompanha." in await pg.text_content("#deals"), "categoria sem ofertas")
            check(await pg.locator("#resumo").is_hidden(), "sem nada: o resumo some")
            # 1.21.1: o Testar agora achou o preço no site: não é "Sem preços de" (os preços vêm na próxima busca)
            check(await pg.locator("#semPrecos").is_hidden(), "loja testada com fonte de preço: fora do Sem preços de")
            # desligados em Online: o marketplace fora da busca e os mercados da região somem das ofertas e dos filtros
            st = app.api("GET", "/api/estado")
            app.api("PUT", "/api/config", dict(st["config"], online={"marketplaces": ["mercadolivre"], "mercados_entrega": False}))
            await pg.reload()
            await pg.wait_for_timeout(1200)
            await pg.click('.tabbar [data-view="ofertas"]')
            await pg.click('#cats [data-cat="online"]')
            check("Nenhuma oferta nas lojas que você acompanha." in await pg.text_content("#deals") and await pg.locator("#ofFiltros").is_hidden(),
                  "Amazon fora da busca e Bistek com os mercados da região desligados: sem ofertas nem filtros")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
