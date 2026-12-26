# EconomIA 1.153.0 (EC-R46): no Comparar preço, a loja da internet é um botão com o escudo: abre a janela da loja com a nota do
# Reclame Aqui (a reputação, a nota de 0 a 10, quantas reclamações, quanto resolve e a empresa) e o Abrir na loja. A do bairro
# continua um link. Sem certeza da empresa, «Não achei essa loja»; com erro, o Tentar de novo; sem a chave do SerpApi, a janela
# diz só desde quando o site existe (1.156.0, ec_site_novo). 390 px escuro, 320 px claro e 1280 px claro. O SerpApi é de mentira.
import asyncio
import time

from playwright.async_api import async_playwright

from base_e2e import CEP, App, abrir_mais, categoria, check, espera, fecha_janela, pagina, resumo, shot

OFERTAS = {"versao": 2, "gerado_em": "2026-12-20T10:00:00-03:00", "lista": [], "categorias": [
    categoria("mercados", [("merc-solaris", "Mercado Solaris", 1.1)], ofertas=[
        {"id": "o-cafe", "rede": "merc-solaris", "produto": "Café Solar Tradicional 500 g", "preco_oferta": 21.9, "preco_normal": 26.9, "tipo": "promo", "tags": []}])]}
COMPARADO = {"o-cafe": {"em": "2026-12-20T13:00:00+00:00", "produto": "Café Solar Tradicional 500 g", "preco": 21.9, "precos": [
    {"loja": "Loja Lume", "preco": 17.9, "equivale": 17.9, "online": True, "carrinho": True, "fonte": "https://www.lojalume.com.br/cafe/p"},
    {"loja": "Mercado Livre", "preco": 19.9, "equivale": 19.9, "online": True, "fonte": "https://www.mercadolivre.com.br/p/MLB19000001"},
    {"loja": "Loja Neblina", "preco": 21.0, "equivale": 10.5, "quantidade": 1.0, "unidade": "kg", "online": True},
    {"loja": "Mercado Aurora", "preco": 23.5, "equivale": 23.5, "fonte": "https://mercadoaurora.com.br/cafe/p"}]}}


def empresa(nome, site, **mais):
    return dict({"name": nome, "shortname": "x", "website": site, "link": "https://www.reclameaqui.com.br/empresa/" + nome.lower().replace(" ", "-") + "/",
                 "reputation": "Ótima", "reputation_status": "great", "reputation_score": 8.4, "solved_rate": 90.2, "complaints": 1234}, **mais)


PEDIDOS, ERRO = [], {"v": True}


def serpapi(p):
    q = p.query["q"][0]
    PEDIDOS.append(q)
    time.sleep(0.5)  # a pessoa vê o «Procurando…»
    if q == "lojalume.com.br":
        return {"companies": [empresa("Loja Lume Online", "www.lojalume.com.br"), empresa("Lume Pneus", "lumepneus.com.br", reputation_score=2.0)]}
    if q == "mercadolivre.com.br":
        if ERRO["v"]:
            return {"error": "Your account has run out of searches."}
        return {"companies": [empresa("Mercado Livre", "mercadolivre.com.br", reputation="Não recomendada", reputation_status="not_recommended", reputation_score=3.9,
                                      solved_rate=0, complaints=1)]}
    return {"companies": [empresa("Neblina Turismo", "neblinaturismo.com.br")]}


def prepara(lojas):
    lojas.rotas["/serpapi"] = serpapi
    lojas.sites.update({"lojalume.com.br": "2012-05-10", "mercadolivre.com.br": "1999-08-02"})


def antes(S):
    S.gravar_json(S.OFERTAS, OFERTAS)
    S.gravar_json(S.COMPARACOES, COMPARADO)
    S.grava_segredos({"serpapi": {"key": "chave-serpapi"}})


FORA = """() => { const W = innerWidth, ruins = [];
  for (const e of document.querySelectorAll('#deals .cmp *, #janela .janela, #jnCorpo *')) { const r = e.getBoundingClientRect();
    if (r.width && (r.right > W + 1 || r.left < -1)) ruins.push(e.className || e.tagName); }
  if (document.documentElement.scrollWidth > W) ruins.push('página ' + document.documentElement.scrollWidth);
  return ruins.slice(0, 4); }"""


async def txt(loc):
    return " ".join((await loc.inner_text()).replace("\xa0", " ").split())


async def abre_ofertas(app, p, largura, escuro):
    b, pg = await pagina(p, largura=largura, altura=844, escuro=escuro, toque=largura < 1000)
    await pg.goto(app.url)
    alvo = '.tabbar [data-view="ofertas"]' if largura < 1000 else '#lado [data-lado="ofertas"]'
    await pg.locator(alvo).wait_for()
    await pg.click(alvo)
    await espera(pg, "() => document.querySelector('#deals .cmp')")
    await pg.locator("#deals .cmp-t").click()
    return b, pg


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "online"], "lista": [], "usar_ia": False}
    with App(cfg, buscar=False, preparar=prepara, antes=antes, servicos=True) as app:
        async with async_playwright() as p:
            for largura, escuro in ((390, True), (320, False), (1280, False)):
                tag = f"{largura} px {'escuro' if escuro else 'claro'}"
                app.S.gravar_json(app.S.RECLAME_AQUI, {})  # cada tamanho pergunta de novo
                PEDIDOS.clear()
                ERRO["v"] = True
                b, pg = await abre_ofertas(app, p, largura, escuro)
                lojas = pg.locator("#deals .cmp li")
                check([await txt(x) for x in await lojas.all()] == ["Loja Lume R$ 17,90 + frete", "Mercado Livre R$ 19,90", "Loja Neblina R$ 21,00 1 kg", "Mercado Aurora R$ 23,50"],
                      f"{tag}: as lojas de sempre ({[await txt(x) for x in await lojas.all()]})")
                quais = await lojas.evaluate_all("ls => ls.map(l => l.firstElementChild.tagName + (l.querySelector('svg') ? '+escudo' : ''))")
                check(quais == ["BUTTON+escudo", "BUTTON+escudo", "BUTTON+escudo", "A"], f"{tag}: as da internet são botões com o escudo; a do bairro, o link ({quais})")
                alturas = await lojas.evaluate_all("ls => ls.map(l => Math.round(l.firstElementChild.getBoundingClientRect().height))")
                check(max(alturas) - min(alturas) <= 1 and await pg.evaluate(FORA) == [], f"{tag}: todas da mesma altura e dentro da tela ({alturas}, {await pg.evaluate(FORA)})")
                await lojas.last.evaluate("(l) => l.scrollIntoView({block: 'center'})")
                await pg.wait_for_timeout(200)
                await shot(pg, f"ra-lojas-{largura}")

                await lojas.nth(0).locator("button").click()
                await espera(pg, "() => /Procurando a loja no Reclame Aqui/.test(document.getElementById('jnCorpo').textContent)")
                check(await txt(pg.locator("#jnTitTxt")) == "Loja Lume" and await txt(pg.locator("#jnCorpo .av-prod").first) == "Café Solar Tradicional 500 g R$ 17,90 + frete",
                      f"{tag}: a janela da loja, com o produto e o preço")
                check([await txt(x) for x in await pg.locator("#jnCorpo .jn-acoes > *").all()] == ["Abrir na loja"], f"{tag}: enquanto procura, já dá para abrir a loja")
                await pg.locator("#jnCorpo a.btn").focus()
                await espera(pg, "() => document.querySelector('#jnCorpo .av-media')")
                check(await pg.evaluate("() => document.activeElement.matches('#jnCorpo a.btn')"), f"{tag}: a resposta que chega não tira o foco do botão")
                corpo = await txt(pg.locator("#jnCorpo .jn-campo", has_text="Reclame Aqui"))
                check(corpo == "Reclame Aqui 8,4 de 10 Ótima 1.234 reclamações · resolve 90,2% Loja Lume Online · lojalume.com.br", f"{tag}: a nota, a reputação, as reclamações e a empresa ({corpo})")
                check(await pg.locator("#jnCorpo .chip.selo").count() == 1, f"{tag}: a boa na cor do app")
                links = await pg.locator("#jnCorpo .jn-acoes a").evaluate_all("as => as.map(a => [a.textContent, a.href, a.target, Math.round(a.getBoundingClientRect().height)])")
                check(links == [["Ver reclamações", "https://www.reclameaqui.com.br/empresa/loja-lume-online/", "_blank", 50],
                                ["Abrir na loja", "https://www.lojalume.com.br/cafe/p", "_blank", 50]], f"{tag}: os dois botões ({links})")
                check(await pg.evaluate(FORA) == [], f"{tag}: nada fora da tela {await pg.evaluate(FORA)}")
                await pg.wait_for_timeout(200)
                await shot(pg, f"ra-nota-{largura}")
                await fecha_janela(pg)
                await lojas.nth(0).locator("button").click()
                await espera(pg, "() => document.querySelector('#jnCorpo .av-media')")
                check(PEDIDOS == ["lojalume.com.br"], f"{tag}: a mesma loja de novo não gasta outra busca ({PEDIDOS})")
                await fecha_janela(pg)

                # o limite do SerpApi acabou: diz o que houve, e o Tentar de novo tenta de verdade
                await lojas.nth(1).locator("button").click()
                await espera(pg, "() => document.querySelector('#jnCorpo .hint.err')")
                erro = await txt(pg.locator("#jnCorpo .hint.err"))
                check("limite" in erro and [await txt(x) for x in await pg.locator("#jnCorpo .jn-acoes > *").all()] == ["Tentar de novo", "Abrir na loja"], f"{tag}: o erro diz o que houve ({erro})")
                await shot(pg, f"ra-erro-{largura}")
                ERRO["v"] = False
                await pg.click('#jnCorpo [data-ra="de-novo"]')
                await espera(pg, "() => document.querySelector('#jnCorpo .av-media')")
                corpo = await txt(pg.locator("#jnCorpo .jn-campo", has_text="Reclame Aqui"))
                check(corpo == "Reclame Aqui 3,9 de 10 Não recomendada 1 reclamação · resolve 0% Mercado Livre · mercadolivre.com.br" and await pg.locator("#jnCorpo .chip.warn").count() == 1,
                      f"{tag}: a não recomendada em destaque ({corpo})")
                await shot(pg, f"ra-ruim-{largura}")
                await fecha_janela(pg)

                # sem certeza, nenhuma nota; e sem o endereço da loja, nenhum botão
                await lojas.nth(2).locator("button").click()
                await espera(pg, "() => /Não achei essa loja no Reclame Aqui/.test(document.getElementById('jnCorpo').textContent)")
                check(await pg.locator("#jnCorpo .av-media, #jnCorpo .jn-acoes").count() == 0 and "Neblina Turismo" not in await txt(pg.locator("#jnCorpo")),
                      f"{tag}: a empresa de nome parecido não aparece")
                check(await txt(pg.locator("#jnCorpo .av-prod")) == "Café Solar Tradicional 500 g R$ 21,00 · 1 kg", f"{tag}: o preço no tamanho da loja")
                await fecha_janela(pg)
                check(not pg.erros, f"{tag}: sem erros na página {pg.erros}")

                if largura == 390:  # as notas de antes: a guardada há dias diz quando foi vista, e as sem nota não inventam uma
                    g = app.S.ler_json(app.S.RECLAME_AQUI, {})
                    g["lojalume.com.br"].update(em="2026-12-02T15:00:00+00:00", hora=int(time.time()) - 86400)
                    g["lojalume.com.br"]["empresa"].update(reputacao="Sem reputação", nota=None, resolve=None, reclamacoes=0, site="")
                    g["mercadolivre.com.br"]["empresa"].update(reputacao="Suspensa", nota=None, resolve=None, reclamacoes=None)
                    app.S.gravar_json(app.S.RECLAME_AQUI, g)
                    for i, quer in ((0, "Reclame Aqui Sem reputação Nenhuma reclamação · visto em 02/12 Loja Lume Online"), (1, "Reclame Aqui Suspensa Mercado Livre · mercadolivre.com.br")):
                        await lojas.nth(i).locator("button").click()
                        await espera(pg, "() => document.querySelector('#jnCorpo .av-media')")
                        corpo = await txt(pg.locator("#jnCorpo .jn-campo", has_text="Reclame Aqui"))
                        check(corpo == quer, f"{tag}: sem nota, só o que o Reclame Aqui diz ({corpo})")
                        await fecha_janela(pg)
                    # o app fora do ar
                    await pg.route("**/api/reclame-aqui", lambda r: r.abort())
                    await lojas.nth(0).locator("button").click()
                    await espera(pg, "() => document.querySelector('#jnCorpo .hint.err')")
                    check(bool(await txt(pg.locator("#jnCorpo .hint.err"))), f"{tag}: sem conexão, diz ({await txt(pg.locator('#jnCorpo .hint.err'))})")
                    await fecha_janela(pg)
                    # fechar antes da resposta: a janela não volta
                    await pg.unroute("**/api/reclame-aqui")
                    app.S.gravar_json(app.S.RECLAME_AQUI, {})
                    await lojas.nth(0).locator("button").click()
                    await espera(pg, "() => /Procurando a loja/.test(document.getElementById('jnCorpo').textContent)")
                    await fecha_janela(pg)
                    await pg.wait_for_timeout(900)
                    check(await pg.locator("#janela").is_hidden() and not pg.erros, f"{tag}: fechada antes da resposta, fica fechada {pg.erros}")
                    # a chave do SerpApi apagada: a janela diz só desde quando o site existe, sem falar do Reclame Aqui
                    await abrir_mais(pg, "integracoes")
                    await espera(pg, "() => !document.getElementById('spApagar').hidden")
                    app.api("PUT", "/api/integracoes", {"serpapi": None})
                    await pg.reload()
                    await espera(pg, "() => document.querySelector('.tabbar [data-view=\"ofertas\"]')")
                    await pg.click('.tabbar [data-view="ofertas"]')
                    await espera(pg, "() => document.querySelector('#deals .cmp')")
                    await pg.locator("#deals .cmp-t").click()
                    quais = await lojas.evaluate_all("ls => ls.map(l => l.firstElementChild.tagName)")
                    check(quais == ["BUTTON", "BUTTON", "BUTTON", "A"], f"{tag}: sem a chave do SerpApi, a janela da loja continua ({quais})")
                    await lojas.nth(0).locator("button").click()
                    await espera(pg, "() => document.querySelector('#jnCorpo .jn-campo')")
                    corpo = await txt(pg.locator("#jnCorpo"))
                    check(corpo == "Café Solar Tradicional 500 g R$ 17,90 + frete Site da loja Existe desde 10/05/2012 lojalume.com.br Abrir na loja", f"{tag}: só o site ({corpo})")
                    await fecha_janela(pg)
                    app.api("PUT", "/api/integracoes", {"serpapi": {"key": "chave-serpapi"}})
                await b.close()


async def nome_comprido():
    """O nome comprido de uma loja da internet não alarga a oferta: o selo do desconto ia para cima do preço, e o cartão passava da tela."""
    nomes = ["Mercado Livre", "Supermercado Boa Vista", "Distribuidora Boa Vista Alimentos"]
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "online"], "lista": [], "usar_ia": False}
    comparado = {"o-cafe": dict(COMPARADO["o-cafe"], precos=[{"loja": n, "preco": 17.9 + i, "equivale": 17.9 + i, "online": True, "carrinho": True, "quantidade": 1.0, "unidade": "kg",
                                                              "fonte": f"https://www.loja{i}.com.br/cafe"} for i, n in enumerate(nomes)])}

    def poe(S):
        antes(S)
        S.gravar_json(S.COMPARACOES, comparado)
    with App(cfg, buscar=False, preparar=prepara, antes=poe, servicos=True) as app:
        async with async_playwright() as p:
            for largura in (320, 390, 1280):
                b, pg = await abre_ofertas(app, p, largura, False)
                m = await pg.evaluate("""() => { const li = document.querySelector('#deals li.deal'), r = (e) => e.getBoundingClientRect(), L = r(li);
                  const p = document.createRange(); p.selectNodeContents(li.querySelector('.por')); const preco = p.getBoundingClientRect(), selo = r(li.querySelector('.off'));
                  return {sobre: !(selo.left >= preco.right || selo.top >= preco.bottom || preco.top >= selo.bottom), fora: [...li.querySelectorAll('*')].filter((e) => r(e).width && r(e).right > L.right + 1).length,
                          cortado: [...li.querySelectorAll('.i-others .i-chip')].filter((e) => e.scrollWidth > e.clientWidth + 1).length, n: li.querySelectorAll('.i-others .i-chip').length}; }""")
                check(m == {"sobre": False, "fora": 0, "cortado": 0, "n": 3} and await pg.evaluate(FORA) == [], f"{largura} px, nome comprido: o selo não cobre o preço, e tudo cabe ({m})")
                await pg.evaluate("() => document.querySelector('#deals .cmp').scrollIntoView({block: 'center'})")
                await pg.wait_for_timeout(200)
                await shot(pg, f"ra-comprido-{largura}")
                await b.close()


asyncio.run(main())
asyncio.run(nome_comprido())
resumo()
