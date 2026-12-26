# EconomIA 1.153.0 (EC-R43 e EC-R45): em Configurações › Integrações, as sete integrações de preço num cartão só, o Mais fontes de
# preço, fechado de início (o aparelho lembra que a pessoa o abriu), com uma linha por serviço e o estado em cinza; as ligadas no
# alto; o toque na linha abre o que era o cartão, sem o título sair do lugar. A busca das Configurações acha cada serviço pelo nome
# e abre a linha dele. O Mercado Livre com o cadastro de desenvolvedor só para quem já tem a chave. No SerpApi, a chave do
# Mercado Livre na busca de preços. 390 px escuro, 320 px claro e 1280 px claro; chaves inventadas.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_fontes, abrir_mais, check, espera, pagina, resumo, shot

CFG = {"cep": CEP, "categorias": ["mercados", "online"], "lista": [{"produto": "Café Solar 500 g"}], "online": {"marketplaces": ["mercadolivre", "amazon"]}}
CONTA = {"searches_per_month": 250, "this_month_usage": 40, "total_searches_left": 210}


def prepara(lojas):
    lojas.rotas["/serpapi/account"] = lambda p: CONTA if (p.query.get("api_key") or [""])[0] == "chave-serp" else (401, {"error": "Invalid API key"})
    lojas.rotas["/brave"] = lambda p: ({"web": {"results": [{"url": "https://www.mercado-lume.example.com", "title": "Lume"}]}}
                                       if p.cabecalhos.get("X-subscription-token", p.cabecalhos.get("X-Subscription-Token")) == "chave-brave" else (401, {"error": "nao"}))


def antes(S):
    S.grava_segredos({"serpapi": {"key": "chave-serp"}, "brave": {"key": "chave-brave"}})
    S.gravar_json(S.SERPAPI_CACHE, {"_conta": {"usadas": 40, "restam": 210, "mes": 250, "renova": None}})


CARTAO = """() => { const s = document.getElementById('h-fontes').closest('section'), t = (e) => e.textContent.replace(/\\s+/g, ' ').trim();
  return {altura: Math.round(s.getBoundingClientRect().height), fechada: s.classList.contains('fechada'), abre: document.getElementById('h-fontes').getAttribute('aria-expanded'),
    antes: s.previousElementSibling.querySelector('h2').id, depois: s.nextElementSibling.querySelector('h2').id, titulo: t(document.getElementById('h-fontes')), frase: t(s.querySelector('.set-head .sec-meta'))}; }"""
LINHAS = """() => [...document.querySelectorAll('#fontes > .fonte')].filter((l) => l.getClientRects().length).map((l) => { const b = l.firstElementChild, c = getComputedStyle(b), v = b.querySelector('.agrupar-val');
  return [b.children[1].textContent, v.textContent, b.getAttribute('aria-expanded'), Math.round(b.getBoundingClientRect().height), c.fontSize, c.fontWeight]; })"""
FORA = """() => { const W = innerWidth, ruins = [];
  for (const e of document.querySelectorAll('#mp-integracoes *')) { const r = e.getBoundingClientRect(); if (r.width && (r.right > W + 1 || r.left < -1)) ruins.push(e.id || e.className || e.tagName); }
  if (document.documentElement.scrollWidth > W) ruins.push('página ' + document.documentElement.scrollWidth);
  return ruins.slice(0, 4); }"""
GUARDADO = "() => JSON.parse(localStorage.getItem('economia.fechadas') || '[]').includes('h-fontes')"
NOMES = ["SerpApi", "Brave Search", "Shopee", "AliExpress", "Google Places", "Instagram"]


async def uma_largura(app, p, largura, escuro):
    b, pg = await pagina(p, largura=largura, altura=844, escuro=escuro, toque=largura < 1000)
    await pg.goto(app.url)
    await espera(pg, "() => !!document.querySelector('#wish li.item')")
    await abrir_mais(pg, "integracoes", largura >= 1000)
    await espera(pg, "() => document.querySelector('#fontes .agrupar-val').textContent !== ''")
    c = await pg.evaluate(CARTAO)
    check(c["altura"] == 78 or abs(c["altura"] - 80) <= 1, f"{largura} px: fechado de início, na altura de todo cartão fechado ({c})")
    check(c["fechada"] and c["abre"] == "false" and [c["antes"], c["depois"], c["titulo"]] == ["h-uso", "h-ha", "Mais fontes de preço"], f"{largura} px: um cartão só, depois do Uso da IA ({c})")
    check(await pg.locator("#mp-integracoes section.panel").count() == 8, f"{largura} px: nenhum dos sete cartões de antes")
    # abrir: o aparelho lembra
    await pg.click("#h-fontes")
    check(await pg.evaluate(GUARDADO) and (await pg.evaluate(CARTAO))["abre"] == "true", f"{largura} px: aberto, e o aparelho guarda")
    ls = await pg.evaluate(LINHAS)
    check([x[0] for x in ls] == NOMES, f"{largura} px: as ligadas no alto; sem o Mercado Livre, que ninguém tem ({[x[0] for x in ls]})")
    check([x[1] for x in ls] == ["· Ligado", "· Ligado"] + ["· Desligado"] * 4, f"{largura} px: o estado de cada uma ({[x[1] for x in ls]})")
    check(all(x[2:] == ["false", 40, "15px", "500"] for x in ls), f"{largura} px: linhas que dobram, de 40 px ({ls[0]})")
    cinza = await pg.evaluate("""() => { const v = document.querySelector('#fontes .agrupar-val'), r = document.createElement('i'); r.style.color = 'var(--muted)'; v.append(r); const m = getComputedStyle(r).color; r.remove();
      return getComputedStyle(v).color === m; }""")
    check(cinza and await pg.evaluate(FORA) == [], f"{largura} px: o estado em cinza, e nada passa da tela ({await pg.evaluate(FORA)})")
    await pg.locator('section[aria-labelledby="h-fontes"]').scroll_into_view_if_needed()
    await shot(pg, f"fontes-linhas-{largura}")
    # o toque na linha abre, e o nome tocado não sai do lugar
    y0 = await pg.evaluate("document.getElementById('h-serp').getBoundingClientRect().top")
    await pg.click('#fontes [data-fonte="serp"] > .agrupar-l')
    await pg.wait_for_timeout(120)
    y1 = await pg.evaluate("document.getElementById('h-serp').getBoundingClientRect().top")
    check(abs(y1 - y0) <= 2 and await pg.locator("#spKey").is_visible() and not await pg.locator("#shApp").is_visible(), f"{largura} px: a linha tocada abre, no mesmo lugar ({y0} → {y1})")
    check(await pg.text_content("#spSt") == "Ligado: Amazon, Google Shopping e Mercado Livre.", f"{largura} px: de onde vêm os preços ({await pg.text_content('#spSt')})")
    chaves = await pg.evaluate("() => [...document.querySelectorAll('#spOpts .set-row')].map((r) => [r.querySelector('label').textContent.trim(), r.querySelector('input').checked])")
    check(chaves == [["Google Shopping na busca de preços", True], ["Amazon Brasil na busca de preços", True], ["Mercado Livre na busca de preços", True]],
          f"{largura} px: com a chave e as outras duas ligadas, o Mercado Livre começa ligado ({chaves})")
    check(await pg.evaluate(FORA) == [], f"{largura} px: aberta, nada passa da tela ({await pg.evaluate(FORA)})")
    await pg.evaluate("() => { document.getElementById('h-serp').scrollIntoView({block: 'start'}); scrollBy(0, -90); }")
    await pg.wait_for_timeout(150)
    await shot(pg, f"fontes-serpapi-{largura}")
    # aberta, 18 px entre as partes e antes da linha de baixo; a chave do Mercado Livre como as outras duas
    vaos = await pg.evaluate("""() => { const c = document.querySelector('[data-fonte="serp"] > .fonte-c'), r = (e) => e.getBoundingClientRect();
      const ps = [...c.children].filter((e) => e.getClientRects().length); return [ps.slice(1).map((e, i) => Math.round(r(e).top - r(ps[i]).bottom)), Math.round(r(c.parentNode.nextElementSibling).top - r(ps[ps.length - 1]).bottom)]; }""")
    check(set(vaos[0]) == {18} and vaos[1] == 11, f"{largura} px: 18 px entre as partes, e o mesmo até o nome da linha de baixo ({vaos})")
    await pg.locator('section[aria-labelledby="h-fontes"]').screenshot(path=f"{SHOTS}/fontes-inteiro-{largura}.png")
    await pg.click('#fontes [data-fonte="serp"] > .agrupar-l')
    check(not await pg.locator("#spKey").is_visible(), f"{largura} px: o toque de novo fecha")
    return b, pg


async def procura(pg, q):
    """Escreve no Procurar das Configurações e devolve [os cartões à vista, se o de fontes está aberto, as linhas à vista e se cada uma está aberta]."""
    await pg.fill("#cfgBuscaIn", q)
    await pg.wait_for_timeout(120)
    return [await pg.evaluate("() => [...document.querySelectorAll('.mais-painel section.panel')].filter((s) => s.getClientRects().length).map((s) => s.querySelector('h2').id)"),
            (await pg.evaluate(CARTAO))["abre"] == "true", [[x[0], x[2] == "true"] for x in await pg.evaluate(LINHAS)]]


COTA = "() => [...document.querySelectorAll('#gr-cotas .vis-bar li')].map((l) => l.textContent.replace(/\\s+/g, ' ').trim()).filter((t) => t.startsWith('SerpApi'))"


async def nos_graficos(app, pg):
    """Nos Gráficos, o que resta do mês no SerpApi; sem o Testar, onde fica o botão."""
    await abrir_mais(pg, "graficos")
    await espera(pg, "() => !!document.querySelector('#gr-cotas .vis-bar li')")
    r = await pg.evaluate(COTA)
    check(len(r) == 1 and "40/250" in r[0] and "restam 210 buscas no mês" in r[0], f"nos Gráficos, o que resta do mês ({r})")
    r = await pg.evaluate("() => { const h = document.querySelector('#gr-cotas'), f = h.querySelector('.g-frase'); return [h.querySelector('h2').textContent, f.textContent, f.className, !!h.querySelector('p[style]')]; }")
    check(r[0] == "Cotas das integrações" and r[1].endswith("neste mês.") and r[2:] == ["g-frase s-neutro", False], f"1.153.0: a frase do cartão, com a letra dos outros gráficos ({r})")
    app.S.gravar_json(app.S.SERPAPI_CACHE, {})
    await pg.reload()
    await abrir_mais(pg, "graficos")
    await espera(pg, "() => !!document.querySelector('#gr-cotas .vis-bar li')")
    r = await pg.evaluate(COTA)
    check(len(r) == 1 and "Para ver o limite, toque em Testar no SerpApi, em Configurações › Integrações › Mais fontes de preço." in r[0], f"sem o Testar, o caminho certo ({r})")
    await abrir_mais(pg, "integracoes")
    await espera(pg, "() => document.querySelector('#fontes .agrupar-val').textContent !== ''")


async def liga_e_desliga(app, pg):
    """A chave do Mercado Livre do SerpApi, a chave errada, o Apagar e a ordem na volta."""
    await abrir_fontes(pg, "serp")
    await pg.click("#spMl")
    await espera(pg, "() => document.getElementById('spSt').textContent === 'Ligado: Amazon e Google Shopping.'")
    seg = app.S.ler_json(app.pasta + "/segredos.json", {})["serpapi"]
    check(seg == {"key": "chave-serp", "amazon": True, "shopping": True, "ml": False}, f"a chave do Mercado Livre desliga só ele ({[k for k, v in seg.items() if v is False]})")
    app.S.gravar_config(dict(app.S.ler_config(), online={"marketplaces": ["amazon"]}))
    await pg.reload()
    await abrir_mais(pg, "integracoes")
    await espera(pg, "() => document.querySelector('#fontes .agrupar-val').textContent !== ''")
    check((await pg.evaluate(CARTAO))["abre"] == "true" and all(x[2] == "false" for x in await pg.evaluate(LINHAS)), "recarregado: o cartão continua aberto, e as linhas, fechadas")
    await abrir_fontes(pg, "serp")
    await pg.click("#spMl")
    await espera(pg, "() => document.getElementById('spSt').textContent === 'Ligado: Amazon, Google Shopping e Mercado Livre.'")
    for _ in range(80):
        if "mercadolivre" in app.config_salva()["online"]["marketplaces"]:
            break
        await pg.wait_for_timeout(100)
    check(app.config_salva()["online"]["marketplaces"] == ["amazon", "mercadolivre"], "ligado aqui, o Mercado Livre entra marcado em Mais › Lojas › Online")
    await abrir_fontes(pg, "brave")
    await pg.fill("#bKey", "chave-errada")
    await pg.click("#bSalvar")
    await espera(pg, "() => document.getElementById('bSt').className.includes('erro')")
    check(dict([x[:2] for x in await pg.evaluate(LINHAS)])["Brave Search"] == "· Com erro", "a chave recusada: a linha diz Com erro")
    await pg.locator('section[aria-labelledby="h-fontes"]').scroll_into_view_if_needed()
    await pg.click("#spApagar")
    await espera(pg, "() => document.querySelector('[data-fonte=\"serp\"] .agrupar-val').textContent === '· Desligado'")
    check([x[0] for x in await pg.evaluate(LINHAS)] == NOMES and await pg.locator("#spOpts").is_hidden(), "apagada com a linha aberta: nada muda de lugar")
    for f in ("serp", "brave"):
        await pg.click(f'#fontes [data-fonte="{f}"] > .agrupar-l')
    await pg.wait_for_timeout(3100)  # a mesma aba, de novo em menos de 3 s, não lê outra vez
    await abrir_mais(pg, "dados")
    await pg.click("#aba-integracoes")
    await espera(pg, "() => document.querySelector('#fontes > .fonte:not([hidden]) .agrupar-l').textContent.includes('Brave')")
    check([x[0] for x in await pg.evaluate(LINHAS)] == ["Brave Search", "Shopee", "AliExpress", "SerpApi", "Google Places", "Instagram"], "ao voltar para a aba, a desligada vai para o lugar dela")


async def buscando(app, pg):
    """A busca das Configurações acha cada serviço pelo nome, abre a linha dele e devolve tudo como estava."""
    await pg.click("#h-fontes")
    check(not await pg.evaluate(GUARDADO), "fechado: volta ao de início")
    cs, aberto, ls = await procura(pg, "brave")
    check(cs == ["h-fontes"] and aberto and ls == [["Brave Search", True]] and await pg.locator("#bKey").is_visible(), f"procurando brave: o cartão aberto só com a linha dele ({cs}, {ls})")
    check(not await pg.evaluate(GUARDADO), "e o aparelho não guarda que o cartão abriu")
    await shot(pg, "fontes-busca-390")
    cs, aberto, ls = await procura(pg, "mercado livre")
    check("h-fontes" in cs and aberto and ls == [["SerpApi", True]], f"procurando mercado livre: o SerpApi ({ls})")
    cs, aberto, ls = await procura(pg, "chave shopee")
    check("h-fontes" in cs and aberto and ls == [["Shopee", True]], f"palavras em qualquer ordem, também as do cartão ({ls})")
    cs, aberto, ls = await procura(pg, "app")
    check(aberto and [x[1] for x in ls] == [False] * len(ls) and [x[0] for x in ls][:2] == ["Shopee", "AliExpress"], f"mais de uma achada: as linhas, fechadas ({ls})")
    await pg.click("#h-fontes")
    check((await pg.evaluate(CARTAO))["abre"] == "false" and not await pg.evaluate(GUARDADO), "o toque no título fecha, sem guardar nada")
    cs, aberto, ls = await procura(pg, "fontes de preco")
    check("h-fontes" in cs and not aberto, f"procurando o nome do cartão: ele, fechado como estava ({cs})")
    await pg.click("#h-fontes")
    check(len(await pg.evaluate(LINHAS)) == 6 and await pg.evaluate(GUARDADO), "aberto, com todas as linhas")
    cs, aberto, ls = await procura(pg, "zzz")
    check(cs == [] and await pg.locator("#cfgBuscaNada").is_visible(), "nada achado: a frase")
    await procura(pg, "brave")
    await pg.click("#cfgBuscaX")
    ls = await pg.evaluate(LINHAS)
    check(len(ls) == 6 and all(x[2] == "false" for x in ls) and (await pg.evaluate(CARTAO))["abre"] == "true", f"limpando a busca, tudo volta a como estava ({ls})")
    await procura(pg, "brave")
    await pg.click("#h-fontes")
    check((await pg.evaluate(CARTAO))["abre"] == "false" and not await pg.evaluate(GUARDADO), "o cartão que a pessoa deixou aberto fecha no primeiro toque, também procurando")
    await pg.click("#cfgBuscaX")
    # o Abrir tudo e o Fechar tudo
    bt = pg.locator("#cfgDobrar")
    await bt.click()
    if (await bt.get_attribute("data-estado")) == "abrir":  # havia algum aberto: o primeiro toque fechou todos
        check((await pg.evaluate(CARTAO))["abre"] == "false", "o Fechar tudo deixa fechado")
        await bt.click()
    check((await pg.evaluate(CARTAO))["abre"] == "true" and all(x[2] == "false" for x in await pg.evaluate(LINHAS)), "o Abrir tudo abre o cartão, com as linhas fechadas")


async def sem_ler(app, pg):
    """Sem ler as chaves, nenhuma linha diz Desligado: o aviso e o Tentar de novo no alto do cartão."""
    await pg.route("**/api/integracoes", lambda r: r.abort())
    await pg.reload()
    await abrir_mais(pg, "integracoes")
    await espera(pg, "() => !document.getElementById('fontesSt').hidden")
    check(await pg.text_content("#fontesSt") == "Sem conexão com o Home Assistant." and {x[1] for x in await pg.evaluate(LINHAS)} == {""}, "sem conexão: o aviso no alto, e nenhum estado inventado")
    await pg.locator('section[aria-labelledby="h-fontes"]').scroll_into_view_if_needed()
    await shot(pg, "fontes-sem-conexao-390")
    await pg.unroute("**/api/integracoes")
    await pg.click('#fontesSt + .row-form [data-tenta="integ"]')
    await espera(pg, "() => document.getElementById('fontesSt').hidden")
    # a chave errada do Brave, de antes, segue com erro depois de recarregar (dizia «Ligado» de novo)
    check((await pg.evaluate(LINHAS))[0][:2] == ["Brave Search", "· Com erro"] and await pg.locator("#fontesSt + .row-form").count() == 0, "o Tentar de novo lê, e o aviso sai")


async def main():
    with App(CFG, buscar=False, preparar=prepara, antes=antes, servicos=True) as app:
        async with async_playwright() as p:
            for largura, escuro in ((320, False), (1280, False), (390, True)):
                b, pg = await uma_largura(app, p, largura, escuro)
                if largura != 390:
                    check(not pg.erros, f"{largura} px: sem erros na página {pg.erros}")
                    await b.close()
            await nos_graficos(app, pg)
            await liga_e_desliga(app, pg)
            await buscando(app, pg)
            check(not pg.erros, f"390 px: sem erros na página {pg.erros}")
            await sem_ler(app, pg)
            await b.close()
    resumo()


asyncio.run(main())
