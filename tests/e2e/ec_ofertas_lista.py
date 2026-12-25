# EconomIA 1.151.0, o cartão Ofertas (o dono: "Limite zerado pode iniciar sub agentes e fazer todos os apps e todas as ideias"):
# o Ordenar por, na linha que dobra das outras listas, embaixo do Filtros (EC-R03): Para você (a de sempre), Maior desconto e
# Menor preço; e, no Filtros, a chave Só o que está na lista (EC-R04). O aparelho lembra os dois. Quais ofertas são um item da
# lista quem diz é o servidor (o /api/ofertas/da-lista, a regra do aviso de oferta): o «Está na sua lista», o Destaque e a ordem
# Para você também. Sem nenhuma, a lista vazia diz o que houve e tem o Ver todas as ofertas; sem resposta do servidor, vale a
# conta da página, sem pedir sem parar. Lojas, produtos e a casa inventados.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, adicionar, categoria, check, espera, pagina, resumo, shot


def of(i, rede, produto, de, por, **m):
    return dict({"id": i, "rede": rede, "produto": produto, "preco_normal": de, "preco_oferta": por, "tipo": "promo", "tags": []}, **m)


AZEITE, VINHO, CAFE, LEITE, DETERGENTE, ARROZ = ("Azeite Doce Lar Extra Virgem 500 ml", "Vinho Tinto Serra Alta 750 ml", "Café Serra Azul Torrado e Moído 500 g",
                                                "Leite UHT Integral Vale Verde 1 L", "Detergente Lume Neutro 500 ml", "Arroz Branco Doce Lar 5 kg")
OFERTAS = {"versao": 2, "gerado_em": "2026-12-20T08:00:00-03:00", "lista": [], "categorias": [
    categoria("mercados", [("merc-solaris", "Mercado Solaris", 0.8), ("merc-lume", "Mercado Lume", 1.4)], [
        of("azeite", "merc-solaris", AZEITE, 50, 20), of("vinho", "merc-lume", VINHO, 60, 30), of("cafe", "merc-solaris", CAFE, 20, 15),
        of("leite", "merc-lume", LEITE, 5, 4.5), of("detergente", "merc-solaris", DETERGENTE, None, 2), of("arroz", "merc-lume", ARROZ, 30, 24)]),
    categoria("farmacias", [("farm-lar", "Farmácia Lar", 0.5)], [of("vitamina", "farm-lar", "Vitamina D 60 cápsulas", 40, 30)])]}
CFG = {"cep": CEP, "raio_km": 2, "categorias": ["mercados", "farmacias"], "lista": [{"produto": "Café"}, {"produto": "Leite integral"}, {"produto": "Arroz 5 kg"}]}
VOCE = [CAFE, ARROZ, LEITE, AZEITE, VINHO, DETERGENTE]      # os três da lista, pelo desconto; depois os outros
DESCONTO = [AZEITE, VINHO, CAFE, ARROZ, LEITE, DETERGENTE]  # −60%, −50%, −25%, −20%, −10% e o que não tem desconto
PRECO = [DETERGENTE, LEITE, CAFE, AZEITE, ARROZ, VINHO]     # R$ 2, 4,50, 15, 20, 24 e 30
# as duas linhas que dobram: o texto, se está aberta, a altura e o vão de uma para a outra
LINHAS = """() => { const l = ['ofFiltros', 'ofOrdem'].map((i) => { const e = document.getElementById(i), b = e.querySelector('.agrupar-l'), r = b.getBoundingClientRect(), s = b.querySelector('svg').getBoundingClientRect();
    return {txt: b.innerText.replace(/\\s+/g, ' ').trim(), aberta: b.getAttribute('aria-expanded') === 'true', alto: Math.round(r.height), esq: Math.round(r.left), ic: Math.round(s.width), top: Math.round(r.top), fim: Math.round(e.getBoundingClientRect().bottom)}; });
  return {l, vao: l[1].top - l[0].fim}; }"""
BOTOES = """(s) => [...document.querySelectorAll(s)].map((b) => { const r = b.getBoundingClientRect(); return {txt: b.textContent.trim(), alto: Math.round(r.height), ic: !!b.querySelector('svg') && b.querySelector('svg').getClientRects().length > 0,
  cabe: b.scrollWidth <= b.clientWidth + 1 && b.scrollHeight <= b.clientHeight + 1, on: b.getAttribute('aria-pressed') === 'true', top: Math.round(r.top), larg: Math.round(r.width)}; })"""


async def nomes(pg):
    return [t.strip() for t in await pg.locator("#deals .deal .d-prod").all_text_contents()]


async def abre_ofertas(pg, pc):
    await pg.click('#lado [data-lado="ofertas"]' if pc else '.tabbar [data-view="ofertas"]')
    await espera(pg, "() => document.querySelectorAll('#deals .deal').length > 0")


async def celular(app, p, w):
    t = f"[{w}]"
    b, pg = await pagina(p, w, 844, escuro=w == 320, alto=False)
    await pg.goto(app.url)
    await espera(pg, "() => !!document.querySelector('.tabbar')")
    await abre_ofertas(pg, False)
    await espera(pg, "() => [...document.querySelectorAll('#deals .deal')].filter((d) => d.textContent.includes('Está na sua lista')).length === 3")
    check(await nomes(pg) == VOCE, f"{t} Para você, como sempre: os três da lista primeiro, pelo desconto ({await nomes(pg)})")
    m = await pg.evaluate(LINHAS)
    check([x["txt"] for x in m["l"]] == ["Filtros · Todas as lojas", "Ordenar por · Para você"] and not any(x["aberta"] for x in m["l"]), f"{t} na primeira vez, as duas linhas fechadas, com o escolhido ({m})")
    check({x["alto"] for x in m["l"]} == {40} and len({(x["esq"], x["ic"]) for x in m["l"]}) == 1 and m["vao"] == 0, f"{t} uma embaixo da outra, do mesmo desenho ({m})")

    # o Ordenar por
    await pg.click("#ofOrdemL")
    await pg.evaluate("() => semCorte.conferir(document)")  # os botões acabaram de aparecer: a conferida viria no quadro seguinte
    bs = await pg.evaluate(BOTOES, "#ofOrdem [data-ord]")
    check([x["txt"] for x in bs] == ["Para você", "Maior desconto", "Menor preço"] and [x["on"] for x in bs] == [True, False, False], f"{t} as três ordens à vista, com a Para você marcada ({bs})")
    # em 320 px, o nome em duas linhas fica no lugar do ícone (o semcorte.js, igual nos 8 apps)
    check(all(x["alto"] == 50 and x["cabe"] and (x["ic"] or w == 320) for x in bs), f"{t} com 50 px, o ícone e o nome inteiro ({bs})")
    await pg.click('#ofOrdem [data-ord="desconto"]')
    check(await nomes(pg) == DESCONTO, f"{t} Maior desconto ({await nomes(pg)})")
    await pg.click('#ofOrdem [data-ord="preco"]')
    check(await nomes(pg) == PRECO, f"{t} Menor preço ({await nomes(pg)})")
    check([x["txt"] for x in await pg.evaluate(BOTOES, "#ofOrdem [data-ord]") if x["on"]] == ["Menor preço"], f"{t} só a escolhida marcada")
    await shot(pg, f"of-ordem-{w}")

    # o Só o que está na lista
    await pg.click("#ofFiltrosL")
    ch = await pg.evaluate("""() => { const i = document.getElementById('ofSoLista'), l = i.closest('label'), g = document.getElementById('filters'), R = (e) => e.getBoundingClientRect(), n = [...l.childNodes].filter((x) => x.nodeType === 3 || x.nodeName === 'SPAN').map((x) => x.textContent).join('').trim();
      return {nome: n, primeira: g.querySelector('button, label') === l, papel: i.getAttribute('role'), dir: Math.round(R(l).right - R(i).right), alto: Math.round(R(l).height), larg: Math.round(R(g).width - R(l).width), on: i.checked}; }""")
    check(ch["nome"] == "Só o que está na lista" and ch["primeira"] and ch["papel"] == "switch" and not ch["on"], f"{t} a chave é a primeira do Filtros, desligada de início ({ch})")
    check(ch["alto"] == 50 and ch["larg"] == 0 and 10 <= ch["dir"] <= 18, f"{t} o nome à esquerda e a chave à direita, na largura toda ({ch})")
    await pg.click("#ofSoLista")
    check(await nomes(pg) == [LEITE, CAFE, ARROZ], f"{t} só o que está na lista, na ordem escolhida ({await nomes(pg)})")
    await shot(pg, f"of-so-lista-{w}")
    await pg.click('#filters [data-loja="merc-lume"]')
    check(await nomes(pg) == [LEITE, ARROZ], f"{t} a chave e a loja juntas ({await nomes(pg)})")
    await pg.click("#ofFiltrosL")
    await pg.click("#ofOrdemL")
    m = await pg.evaluate(LINHAS)
    check([x["txt"] for x in m["l"]] == ["Filtros · Mercado Lume, só o que está na lista", "Ordenar por · Menor preço"], f"{t} fechadas, o que está escolhido ({m})")
    fora = await pg.evaluate("() => { const c = document.getElementById('ofAlto').getBoundingClientRect().right; return [...document.querySelectorAll('#ofAlto *')].filter((e) => e.getClientRects().length && e.getBoundingClientRect().right > c + 0.5).map((e) => e.id || e.className); }")
    check(not fora and await pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{t} o escolhido que não cabe termina em «…», dentro do cartão ({fora})")

    # o Procurar dentro da lista; e as farmácias, sem nenhum item dela
    await pg.fill("#ofBusca", "vinho")
    check((await pg.inner_text("#deals")).strip().startswith("Nada com esse nome na sua lista."), f"{t} o Procurar com a chave ligada ({(await pg.inner_text('#deals')).strip()!r})")
    check(await pg.locator("#ofOrdem").is_hidden(), f"{t} sem nada para ordenar, o Ordenar por sai")
    await pg.fill("#ofBusca", "")
    check(await pg.locator("#ofOrdem").is_visible(), f"{t} e volta com as ofertas")
    await pg.click('#cats [data-cat="farmacias"]')
    v = await pg.evaluate("() => [document.querySelector('#deals').innerText.replace(/\\s+/g, ' ').trim(), document.querySelectorAll('#deals .deal').length, !!document.querySelector('#deals [data-todas-ofertas] svg')]")
    check(v == ["Nenhum item da sua lista está em oferta nas farmácias. Ver todas as ofertas", 0, True], f"{t} sem nenhuma, o que houve e o que fazer ({v})")
    await shot(pg, f"of-vazio-{w}")
    # o aparelho lembra os dois, e nada disso vai para a casa
    await pg.reload()
    await espera(pg, "() => !!document.querySelector('.tabbar')")
    await pg.click('.tabbar [data-view="ofertas"]')
    await espera(pg, "() => /Nenhum item da sua lista/.test(document.getElementById('deals').textContent)")
    check((await pg.evaluate(LINHAS))["l"][0]["txt"] == "Filtros · Só o que está na lista" and await pg.locator("#ofOrdem").is_hidden(),
          f"{t} depois de recarregar, a chave continua; com uma oferta só, sem o Ordenar por ({await pg.evaluate(LINHAS)})")
    await pg.click('#cats [data-cat="mercados"]')
    check(await nomes(pg) == [LEITE, CAFE, ARROZ] and (await pg.evaluate(LINHAS))["l"][1]["txt"] == "Ordenar por · Menor preço", f"{t} e a ordem também ({await nomes(pg)})")
    await pg.click('#cats [data-cat="farmacias"]')
    check("ofOrdem" not in str(app.config_salva()) and "ofSoLista" not in str(app.config_salva()), f"{t} é do aparelho, não da casa")
    # o Destaque leva a uma oferta fora da lista: a chave desliga
    await pg.click("#factTop")
    check(await nomes(pg) == ["Vitamina D 60 cápsulas"] and "achada" in (await pg.locator("#deals .deal").first.get_attribute("class")), f"{t} o Destaque mostra a oferta dele ({await nomes(pg)})")
    check((await pg.evaluate(LINHAS))["l"][0]["txt"] == "Filtros · Todas as lojas", f"{t} e a chave desliga ({await pg.evaluate(LINHAS)})")
    await pg.click("#ofFiltrosL")
    await pg.click("#ofSoLista")
    await pg.click("[data-todas-ofertas]")
    check(await nomes(pg) == ["Vitamina D 60 cápsulas"] and not await pg.is_checked("#ofSoLista"), f"{t} o Ver todas as ofertas desliga a chave ({await nomes(pg)})")
    check(not pg.erros, f"{t} sem erros na página ({pg.erros[:2]})")
    await b.close()


async def computador(app, p):
    t = "[1280]"
    b, pg = await pagina(p, 1280, 900, escuro=False, toque=False, alto=False)
    await pg.goto(app.url)
    await espera(pg, "() => document.querySelectorAll('#wish li[data-k]').length === 3")
    await abre_ofertas(pg, True)
    m = await pg.evaluate(LINHAS)
    check(all(x["aberta"] for x in m["l"]) and [x["txt"] for x in m["l"]] == ["Filtros", "Ordenar por"] and m["vao"] == 8, f"{t} no computador, as duas abertas, com 8 px entre elas ({m})")
    bs = await pg.evaluate(BOTOES, "#ofOrdem [data-ord]")
    check(len({x["top"] for x in bs}) == 1 and len({x["larg"] for x in bs}) == 1 and all(x["alto"] == 50 for x in bs), f"{t} as três numa linha, do mesmo tamanho ({bs})")
    sobra = await pg.evaluate("Math.round(document.getElementById('filters').getBoundingClientRect().width - document.getElementById('ofSoLista').closest('label').getBoundingClientRect().width)")
    check(sobra == 0, f"{t} a chave na largura dos botões do Filtros ({sobra})")
    # um item novo na lista: a oferta dele passa a ser da lista, sem recarregar
    await pg.click('#lado [data-lado="lista"]')
    await adicionar(pg, "Azeite 500 ml")
    await espera(pg, "() => document.querySelectorAll('#wish li[data-k]').length === 4")
    await abre_ofertas(pg, True)
    await espera(pg, "() => /Azeite/.test(document.querySelector('#deals .deal').textContent) && /Está na sua lista/.test(document.querySelector('#deals .deal').textContent)")
    check((await nomes(pg))[:4] == [AZEITE, CAFE, ARROZ, LEITE], f"{t} o item posto agora na lista já conta ({await nomes(pg)})")
    # pelo teclado: as setas andam entre as ordens e o Enter escolhe
    await pg.focus('#ofOrdem [data-ord="voce"]')
    await pg.keyboard.press("ArrowRight")
    await pg.keyboard.press("Enter")
    check(await nomes(pg) == DESCONTO and await pg.evaluate("document.activeElement.dataset.ord") == "desconto", f"{t} pelo teclado, com o foco no escolhido ({await nomes(pg)}, {await pg.evaluate('document.activeElement.outerHTML.slice(0, 90)')})")
    await shot(pg, "of-ordem-1280")
    check(not pg.erros, f"{t} sem erros na página ({pg.erros[:2]})")
    await b.close()


async def sem_servidor(app, p):
    """O servidor não responde quais são da lista: vale a conta da página, e ela não fica perguntando sem parar."""
    b, pg = await pagina(p, 390, 844, escuro=False)
    pedidos = []

    async def cai(r):
        pedidos.append(1)
        await r.fulfill(status=500, content_type="application/json", body='{"erro": "x"}')
    await pg.route("**/api/ofertas/da-lista", cai)
    await pg.goto(app.url)
    await espera(pg, "() => !!document.querySelector('.tabbar')")
    await abre_ofertas(pg, False)
    await pg.wait_for_timeout(2500)
    check(1 <= len(pedidos) <= 4, f"sem resposta, a página não pergunta sem parar ({len(pedidos)} pedidos em 2,5 s)")
    check(len(await nomes(pg)) == 6, f"e as ofertas continuam na tela ({await nomes(pg)})")
    check(not pg.erros, f"sem erros na página ({pg.erros[:2]})")
    await b.close()


async def lista_vazia(app, p):
    app.S.gravar_config(dict(app.config_salva(), lista=[]))
    b, pg = await pagina(p, 390, 844, escuro=False)
    await pg.goto(app.url)
    await espera(pg, "() => !!document.querySelector('.tabbar')")
    await abre_ofertas(pg, False)
    if await pg.get_attribute("#ofFiltrosL", "aria-expanded") == "false":
        await pg.click("#ofFiltrosL")
    await pg.click("#ofSoLista")
    v = await pg.evaluate("() => document.querySelector('#deals').innerText.replace(/\\s+/g, ' ').trim()")
    check(v == "Sua lista está vazia. Adicione os itens no Agora. Ver todas as ofertas", f"com a lista vazia, o que fazer ({v})")
    check(not pg.erros, f"sem erros na página ({pg.erros[:2]})")
    await b.close()


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            await celular(app, p, 390)
            await celular(app, p, 320)
            await sem_servidor(app, p)
            await computador(app, p)
            await lista_vazia(app, p)


asyncio.run(main())
resumo()
