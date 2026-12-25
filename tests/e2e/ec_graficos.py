# EconomIA 1.112.0, os Gráficos e o Relatório. O dono: «Gostei de todas as sugestões, faça todas». Mais › Gráficos: cada
# gráfico com a frase boa ou ruim (o pago acima do menor preço, a economia de verdade, o gasto por mês e por loja, a
# Reposição real × planejada, o combustível); sem histórico, o que falta para o gráfico. Mais › Relatório (#/relatorio): o
# Baixar PDF e o Mostrar itens em cima (desligado de início; o aparelho guarda), o cartão do app, os números, os mesmos
# gráficos e a marca da CorrerIA Code. A página do add-on com a API de mentira; o que ela responde sai do graficos.py, com
# lojas e itens inventados.
import asyncio
import json
import os
import sys
from urllib.parse import parse_qs, urlsplit

from playwright.async_api import async_playwright

from api_falsa import URL, ApiFalsa
from base_e2e import abrir_mais, check, espera, pagina, resumo, shot

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "economia", "app"))
import graficos as G  # noqa: E402

HOJE = "2026-12-14"
PAGOS = {"cafe": [["2026-10-03", 18.9, "Mercado Sol"], ["2026-11-05", 21.5, "Mercado Lua"], ["2026-12-10", 19.0, "Mercado Sol"]],
         "arroz": [["2026-12-01", 30.0, "Mercado Lua"]]}
PRECOS = {"cafe": {"nome": "Café Serra Azul", "dias": {"2026-10-01": [18.9, "Mercado Sol", 20.5], "2026-11-04": [19.5, "Mercado Sol", 21.0],
                                                   "2026-12-09": [18.5, "Mercado Estrela", 19.9]}},
          "arroz": {"nome": "Arroz Doce Lar", "dias": {"2026-11-30": [27.0, "Mercado Sol"]}}}
GASTOS = {"dias": {"2026-08-10": [{"loja": "Mercado Estrela", "total": 150, "fonte": "item"}], "2026-09-10": [{"loja": "Solaris", "total": 50, "fonte": "item"}],
                   "2026-10-03": [{"loja": "Mercado Sol", "total": 210.5, "fonte": "nota"}], "2026-11-05": [{"loja": "Mercado Lua", "total": 180, "fonte": "item"}],
                   "2026-12-10": [{"loja": "Mercado Sol", "total": 95.2, "fonte": "nota"}]}}
REP = [{"nome": "Café", "cada": 30, "unidade": "dia"}, {"nome": "Sabão", "cada": 1, "unidade": "mes"}, {"nome": "Detergente", "cada": 2, "unidade": "semana"}]
COMPRAS = {"cafe": ["2026-10-01", "2026-10-20", "2026-11-08"], "sabao em po": ["2026-08-01", "2026-09-30", "2026-11-29"],
           "detergente": ["2026-11-01", "2026-11-15", "2026-11-28"]}
COMB = {"cidade": "Exemplópolis", "meses": {"2026-09": {"gasolina": [6.05, 10], "etanol": [4.10, 8]}, "2026-12": {"gasolina": [6.29, 12], "etanol": [4.30, 9]}}}
LISTA = [{"produto": "Café Serra Azul", "loja": "Mercado Sol", "preco": 18.5}, {"produto": "Vela Flor"}]
CHEIO = json.loads(json.dumps(G.para_tela(G.dados(PAGOS, PRECOS, GASTOS, REP, COMPRAS, HOJE, comb=COMB, lista=LISTA, hora_de_repor=2, para_repor=3))))
VAZIO = json.loads(json.dumps(G.para_tela(G.dados({}, {}, {}, [], {}, HOJE, comb=None, lista=[]))))
IDS = ["pago_acima", "economia", "gasto", "reposicao", "combustivel"]
# 1.144.0: um ano cheio, com gastos em milhares, para o que não cabe lado a lado no celular
ANO = {"dias": {f"2026-{m:02d}-10": [{"loja": "Mercado Sol", "total": t, "fonte": "nota"}] for m, t in enumerate((1350, 1820, 990, 2140, 1760, 1240, 1980, 2310, 1450, 1120, 2650, 1430), 1)}}
CHEIO_ANO = G.dados(PAGOS, PRECOS, ANO, REP + [{"nome": "Filtro da geladeira da cozinha nova", "cada": 6, "unidade": "mes"}], dict(COMPRAS, **{"filtro da geladeira da cozinha nova": ["2025-12-01", "2026-06-01"]}), HOJE, comb=COMB, lista=LISTA, hora_de_repor=2, para_repor=3)
# as letras (o tamanho na tela), o desenho e o cartão, e os textos que encostam um no outro ou saem do cartão
DESENHOS = """(onde) => [...document.querySelectorAll(onde + ' .g-desenho svg.graf')].filter((s) => s.getClientRects().length).map((s) => {
  const R = (e) => e.getBoundingClientRect(), d = R(s.parentElement), c = R(s.closest('.panel')), ts = [...s.querySelectorAll('text')], rs = ts.map(R), bate = [];
  rs.forEach((a, i) => rs.slice(i + 1).forEach((b, j) => { if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 0.5 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 5) bate.push(ts[i].textContent + '×' + ts[i + 1 + j].textContent); }));
  return {g: s.closest('.panel').dataset.g, letras: [...new Set(ts.map((t) => Math.round(parseFloat(getComputedStyle(t).fontSize) * t.getScreenCTM().a * 10) / 10))], larg: Math.round(R(s).width - d.width),
    bate, fora: rs.filter((r) => r.left < c.left + 6 || r.right > c.right - 6).length, ultimo: ts.some((t) => t.textContent === 'dez')}; })"""
# os cartões dos gráficos, linha por linha: o topo, o fim e a largura
CAIXAS = "(onde) => [...document.querySelectorAll(onde + ' > .g-bloco')].map((e) => { const r = e.getBoundingClientRect(); return [Math.round(r.top + scrollY), Math.round(r.bottom + scrollY), Math.round(r.width)]; })"


def na_largura(dados):
    """O servidor de mentira que desenha na largura que a página pede (o larg e o cheia), como o server.py."""
    pedidos = []

    def responde(req):
        q = parse_qs(urlsplit(req.url).query)
        pedidos.append([(q.get(k) or [""])[0] for k in ("larg", "cheia")])
        return 200, G.para_tela(dados, *((q.get(k) or [None])[0] for k in ("larg", "cheia")))
    return pedidos, responde


async def blocos(pg, onde):
    return await pg.evaluate("""(onde) => Array.from(document.querySelectorAll(onde + ' .g-bloco')).map(function(b){
      var f = b.querySelector('.g-frase'), s = b.querySelector('.g-sinal');
      return {id: b.dataset.g, frase: f ? f.className : '', sinal: s ? s.textContent : '', svg: !!b.querySelector('.g-desenho svg.graf'),
              vazio: (b.querySelector('.g-vazio') || {}).textContent || '', leg: b.querySelectorAll('.g-leg li').length};
    })""", onde)


async def main():
    async with async_playwright() as p:
        api = ApiFalsa("vazio")
        resp = {"dado": CHEIO}
        api.respostas["GET api/graficos"] = lambda _r: (200, resp["dado"])
        b, pg = await pagina(p, escuro=False)
        await pg.context.route(URL + "**", api.servir)
        await pg.goto(URL)
        await espera(pg, "() => !!document.querySelector('.tabbar [data-view=\"mais\"]')")

        # Mais › Gráficos
        check(await pg.text_content('#menu-graficos .mb b') == "Gráficos" and await pg.text_content('#menu-relatorio .mb b') == "Relatório",
              "o Gráficos e o Relatório no menu de Mais")
        await abrir_mais(pg, "graficos")
        await espera(pg, "() => document.querySelectorAll('#grCorpo .g-bloco').length === 5")
        bs = await blocos(pg, "#grCorpo")
        check([x["id"] for x in bs] == IDS, f"os gráficos, na ordem ({[x['id'] for x in bs]})")
        check(all(x["svg"] and not x["vazio"] and x["leg"] for x in bs), "cada um com o desenho e a legenda")
        check([x["frase"] for x in bs] == ["g-frase s-ruim", "g-frase s-bom", "g-frase s-ruim", "g-frase s-ruim", "g-frase s-ruim"],
              f"a frase com o sinal de cada um ({[x['frase'] for x in bs]})")
        check([x["sinal"] for x in bs] == ["Atenção", "Bom", "Atenção", "Atenção", "Atenção"], "Atenção e Bom no alto do cartão")
        frase = await pg.text_content('#grCorpo [data-g="combustivel"] .g-frase')
        check("abasteça com etanol" in frase, f"a frase leva a uma ação ({frase})")
        check(await pg.text_content("#screenTitle") == "Gráficos", "o título da tela")
        check(await pg.get_attribute("#grCorpo", "aria-busy") is None and not await pg.evaluate("document.getElementById('grCorpo').classList.contains('lendo')"),
              "carregado: sem o aria-busy")
        await shot(pg, "graficos", full_page=True)

        # Mais › Relatório
        await abrir_mais(pg, "relatorio")
        await espera(pg, "() => !!document.querySelector('#relCorpo .rel-cab')")
        check(await pg.evaluate("location.hash") == "#/relatorio", "a rota do Relatório")
        cab = await pg.eval_on_selector_all("#relCorpo .rel-cab .rel-app, #relCorpo .rel-cab .rel-tit, #relCorpo .rel-cab .rel-meta",
                                            "els => els.map(e => e.textContent.replace(/\\s+/g, ' ').trim())")
        check(cab == ["EconomIA · compras", "Relatório", "2 itens na lista · 14/12/2026"] and await pg.locator("#relCorpo .rel-ic svg").count() == 1,
              f"o cartão do app, com o ícone ({cab})")
        nums = await pg.eval_on_selector_all("#relCorpo .g-num", "els => els.map(e => e.querySelector('.k').textContent + '=' + e.querySelector('.v').textContent + (e.querySelector('.s') ? ' ' + e.querySelector('.s').textContent : ''))")
        # 1.144.0 (a revisão final): o R$ com o espaço que não quebra, o Para repor com o nome e a conta do Agora e o ícone de cada número
        check(nums == ["Gasto no mês=R$\u00a095", "Pago a mais=R$\u00a05,50 em 3 meses", "Economia=R$\u00a02,00 em 3 meses", "Para repor=3 itens", "Gasolina=R$\u00a06,29"], f"os números ({nums})")
        ics = await pg.eval_on_selector_all("#relCorpo .g-num .fact-ic", "els => els.map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height), e.querySelectorAll('svg > *').length > 0]; })")
        check(ics == [[30, 30, True]] * 5, f"o ícone de 30 px em cada número ({ics})")
        check([x["id"] for x in await blocos(pg, "#relCorpo")] == IDS, "os mesmos gráficos")
        check(await pg.locator("#relCorpo .rel-marca").count() == 1 and "CorrerIA Code" in await pg.text_content("#relCorpo .rel-marca"), "a marca da CorrerIA Code no fim")
        fim = await pg.evaluate("() => [...document.querySelectorAll('#relCorpo > *')].slice(-2).map((e) => e.id || e.className)")
        check(fim == ["rel-marca", "relOrdem"], f"e, embaixo dela, o Ordem dos cartões ({fim})")
        href = await pg.get_attribute("#relPdf", "href")
        # 1.144.0: as duas cores do app, a cheia (as faixas e as barras) e a da letra (o que se lê no papel), também no tema escuro
        cor, tinta = await pg.evaluate("['--accent', '--accent-ink'].map(v => getComputedStyle(document.documentElement).getPropertyValue(v).trim().replace('#', '%23'))")
        check(href == f"api/relatorio.pdf?itens=0&cor={cor}&tinta={tinta}" and cor != tinta and await pg.get_attribute("#relPdf", "download") is not None,
              f"o Baixar PDF, na cor do app ({href})")
        check(not await pg.is_checked("#relItens") and await pg.locator("#relCorpo .rel-lista").count() == 0, "o Mostrar itens começa desligado")
        # 1.145.5 (o dono: "cade opção de retrair? só dos filtros no caso dos relatórios"; "e o baixar pdf deve estar fora do
        # retrair"): o Mostrar itens no Filtros, que fecha pelo título; embaixo do cartão, na largura toda, o Baixar PDF
        fecha = "() => { const l = document.getElementById('relFiltrosL'); return [l.getAttribute('aria-expanded'), l.textContent.trim(), document.querySelector('#relFiltros .rel-itens').getClientRects().length > 0, document.getElementById('relPdf').getClientRects().length > 0]; }"
        await pg.click("#relFiltrosL")
        f = await pg.evaluate(fecha)
        check(f == ["false", "Filtros· Sem os itens", False, True], f"fechado, o Filtros diz o que está escolhido, e o Baixar PDF fica à vista ({f})")
        await shot(pg, "relatorio-fechado")
        await pg.click("#relFiltrosL")
        check((await pg.evaluate(fecha))[2], "aberto de novo")
        caixas = await pg.eval_on_selector_all(".rel-topo > *", "els => els.map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height), Math.round(r.left)]; })")
        check(len(caixas) == 2 and [caixas[0][0], caixas[0][2]] == [caixas[1][0], caixas[1][2]] and caixas[1][1] == 50, f"o cartão do Filtros e o Baixar PDF, um embaixo do outro, da mesma largura ({caixas})")
        await shot(pg, "relatorio", full_page=True)
        await pg.click("#relFiltros .rel-itens")
        await espera(pg, "() => document.querySelectorAll('#relCorpo .rel-lista li').length === 2")
        check(await pg.get_attribute("#relPdf", "href") == f"api/relatorio.pdf?itens=1&cor={cor}&tinta={tinta}", "o PDF sai igual à tela")
        linhas = await pg.eval_on_selector_all("#relCorpo .rel-lista li", "els => els.map(e => e.textContent)")
        check([" ".join(x.split()) for x in linhas] == ["Café Serra AzulMercado SolR$ 18,50", "Vela Flor—sem preço"], f"os itens com o mais barato ({linhas})")

        # o aparelho guarda; o endereço #/relatorio abre o Relatório
        await pg.reload()
        await espera(pg, "() => location.hash === '#/relatorio' && !document.getElementById('mp-relatorio').hidden && document.querySelectorAll('#relCorpo .rel-lista li').length === 2")
        check(await pg.is_checked("#relItens"), "o Mostrar itens ficou ligado neste aparelho")
        await pg.go_back()
        await espera(pg, "() => document.getElementById('mp-relatorio').hidden")
        check(True, "o Voltar sai do Relatório")

        # sem histórico: o que falta, sem gráfico falso (1.152.0: sem o «Ainda juntando dados»)
        resp["dado"] = VAZIO
        await abrir_mais(pg, "graficos")
        await espera(pg, "() => document.querySelectorAll('#grCorpo .g-bloco').length === 4")
        bs = await blocos(pg, "#grCorpo")
        check(all(x["vazio"].startswith("O gráfico aparece com 2 ") and not x["svg"] and not x["frase"] and not x["sinal"] for x in bs),
              f"sem histórico, o que falta, sem desenho ({[x['vazio'] for x in bs]})")
        check("combustivel" not in [x["id"] for x in bs], "Postos desligados: sem o combustível")
        await shot(pg, "graficos-vazio")

        # o servidor fora: diz, e o de antes fica
        resp["dado"] = CHEIO
        await abrir_mais(pg, "relatorio")
        await espera(pg, "() => document.querySelectorAll('#relCorpo .g-bloco').length === 5")
        api.respostas["GET api/graficos"] = lambda _r: (500, {"erro": "fora"})
        await abrir_mais(pg, "graficos")
        await espera(pg, "() => !document.getElementById('grCorpo').hasAttribute('aria-busy')")
        check(await pg.locator("#grCorpo .g-bloco").count() == 5, "o que já estava à vista fica")
        await b.close()

        # 1.144.0 (a revisão final: a tela dizia «Tente de novo» e não havia onde tocar): sem conexão, a frase da família e o botão;
        # com a conexão de volta, carrega sozinho
        b, pg = await pagina(p, escuro=True)
        fora = {"on": True, "n": 0}

        async def rede(r):
            fora["n"] += 1
            await (r.abort() if fora["on"] else r.fallback())
        await pg.context.route(URL + "**", api.servir)
        await pg.context.route("**/api/graficos*", rede)
        api.respostas["GET api/graficos"] = lambda _r: (200, CHEIO)
        await pg.goto(URL)
        await espera(pg, "() => !!document.querySelector('.tabbar [data-view=\"mais\"]')")
        for tela, corpo in (("graficos", "#grCorpo"), ("relatorio", "#relCorpo")):
            await abrir_mais(pg, tela)
            await espera(pg, f"() => !!document.querySelector('{corpo} [data-tenta]')")
            t = " ".join((await pg.inner_text(corpo)).split())
            check(t.startswith("Sem conexão com o Home Assistant. Tentar de novo") and "0 itens" not in t, f"{tela} sem conexão: a frase e o botão ({t[:90]})")
            cx = await pg.locator(corpo + " [data-tenta]").bounding_box()
            check(cx and cx["height"] >= 49.5, f"o botão com 50 px ({cx})")
            # 1.145.1: o app tenta sozinho a cada 5 s; com a mesma resposta, o botão é o mesmo: nem o toque nem o cursor se perdem
            await pg.focus(corpo + " [data-tenta]")
            await pg.evaluate("c => { window.oBotao = document.querySelector(c + ' [data-tenta]'); }", corpo)
            antes = fora["n"]
            await pg.evaluate("window.dispatchEvent(new Event('online'))")
            await espera(pg, f"() => !document.querySelector('{corpo}').hasAttribute('aria-busy')")
            check(fora["n"] > antes, f"{tela}: tentou de novo sozinho ({antes} → {fora['n']})")
            igual = await pg.evaluate("c => { const b = document.querySelector(c + ' [data-tenta]'); return b === window.oBotao && document.activeElement === b; }", corpo)
            check(igual, f"{tela}: o botão continua o mesmo, com o cursor nele")
        await shot(pg, "relatorio-sem-conexao")
        await pg.click("#relCorpo [data-tenta]")
        await espera(pg, "() => !!document.querySelector('#relCorpo [data-tenta]')")
        fora["on"] = False
        await pg.click("#relCorpo [data-tenta]")
        await espera(pg, "() => document.querySelectorAll('#relCorpo .g-bloco').length === 5")
        check(True, "o Tentar de novo carrega")
        fora["on"] = True
        await pg.reload()
        await espera(pg, "() => !!document.querySelector('#relCorpo [data-tenta]')")
        fora["on"] = False
        await pg.wait_for_function("() => document.querySelectorAll('#relCorpo .g-bloco').length === 5", timeout=9000)
        check(True, "com a conexão de volta, carrega sozinho")
        fora["on"] = True
        api.respostas["GET api/graficos"] = lambda _r: (500, {"erro": "fora"})
        fora["on"] = False
        await pg.reload()
        await espera(pg, "() => !!document.querySelector('#relCorpo [data-tenta]')")
        check((await pg.inner_text("#relCorpo .hint")).strip() == "Não consegui abrir agora.", "o erro do app não vira falta de conexão")
        await b.close()

        # escuro e no computador
        b, pg = await pagina(p, largura=1280, altura=900, escuro=True)
        api.respostas["GET api/graficos"] = lambda _r: (200, CHEIO)
        await pg.context.route(URL + "**", api.servir)
        await pg.goto(URL + "#/relatorio")
        await espera(pg, "() => document.querySelectorAll('#relCorpo .g-bloco').length === 5")
        await shot(pg, "relatorio-escuro-pc", full_page=True)
        await b.close()

        # 1.144.0 (a revisão final: a letra saía com 9 e 10 px no celular e com 17 no computador): o servidor desenha na largura do
        # cartão, com a letra de 12 px, e no computador os gráficos ficam em linhas de dois
        for w in (390, 320, 1000, 1280, 1920):
            pc = w >= 1000
            pedidos, api.respostas["GET api/graficos"] = na_largura(CHEIO_ANO)
            b, pg = await pagina(p, largura=w, altura=900 if pc else 844, escuro=w in (320, 1280), toque=not pc)
            await pg.context.route(URL + "**", api.servir)
            await pg.goto(URL)
            for tela, corpo in (("graficos", "#grCorpo"), ("relatorio", "#relCorpo")):
                await abrir_mais(pg, tela, computador=pc)
                await espera(pg, f"() => document.querySelectorAll('{corpo} .g-desenho svg.graf').length === 5 && !document.querySelector('{corpo}').hasAttribute('aria-busy')")
                ds = await pg.evaluate(DESENHOS, corpo)
                check(all(12 <= min(d["letras"]) and max(d["letras"]) <= 12.5 for d in ds), f"{w} · {tela}: toda letra dos gráficos com 12 px ({[d['letras'] for d in ds]})")
                check(all(d["larg"] == 0 and not d["bate"] and not d["fora"] for d in ds), f"{w} · {tela}: o desenho na largura do cartão, e nenhum texto em cima do outro nem fora ({[(d['g'], d['larg'], d['bate'], d['fora']) for d in ds]})")
                check(all(d["ultimo"] for d in ds if d["g"] != "reposicao"), f"{w} · {tela}: o mês de agora sempre escrito")
                sn = await pg.evaluate("""(onde) => [...document.querySelectorAll(onde + ' .g-sinal')].map((s) => { const a = s.getBoundingClientRect(), b = s.parentElement.querySelector('h2').getBoundingClientRect();
                  return Math.abs(a.top + a.bottom - b.top - b.bottom) <= 3 && a.left >= b.right; })""", corpo)
                check(len(sn) == 5 and all(sn), f"{w} · {tela}: o Atenção e o Bom ao lado do título ({sn})")
                cx = await pg.evaluate(CAIXAS, corpo)
                if pc:
                    check(cx[0][:2] == cx[1][:2] and cx[2][:2] == cx[3][:2] and cx[2][0] == cx[0][1] + 18 and cx[0][2] == cx[1][2], f"{w} · {tela}: em linhas de dois, os dois terminando juntos ({cx})")
                    check(cx[4][2] == cx[0][2] * 2 + 18, f"{w} · {tela}: o que sobra sozinho usa a largura toda ({cx[4]})")
                else:
                    check(len({c[2] for c in cx}) == 1 and all(cx[i + 1][0] - cx[i][1] == 18 for i in range(4)), f"{w} · {tela}: um embaixo do outro ({cx})")
                await shot(pg, f"{tela}-{w}", full_page=True)
            if w == 1280:
                # um fechado fica só com o título; com um a menos, ninguém sobra; e a janela que muda de tamanho pede de novo
                await abrir_mais(pg, "graficos", computador=True)
                await espera(pg, "() => !document.querySelector('#grCorpo').hasAttribute('aria-busy')")
                await pg.click('#grCorpo [data-g="pago_acima"] > .sec-head')
                cx = await pg.evaluate(CAIXAS, "#grCorpo")
                check(cx[0][1] - cx[0][0] < 90 < cx[1][1] - cx[1][0], f"o cartão fechado não estica até o do lado ({cx[:2]})")
                await pg.click('#grCorpo [data-g="pago_acima"] > .sec-head')
                n = len(pedidos)
                await pg.set_viewport_size({"width": 1284, "height": 900})
                await pg.wait_for_timeout(400)
                check(len(pedidos) == n, "4 px a mais não pedem tudo de novo")
                await pg.set_viewport_size({"width": 820, "height": 900})
                await espera(pg, f"() => document.querySelector('#grCorpo .g-desenho svg.graf').getAttribute('viewBox').startsWith('0 0 {820 - 32 - 38} ')")
                check(len(pedidos) == n + 1 and pedidos[-1][1] == "", f"a janela menor pede uma vez, na largura nova, sem a do que sobra ({pedidos[-1]})")
                ds = await pg.evaluate(DESENHOS, "#grCorpo")
                check(all(d["letras"] == [12] and d["larg"] == 0 for d in ds), f"e a letra continua com 12 px ({[(d['letras'], d['larg']) for d in ds]})")
            await b.close()
    resumo()


asyncio.run(main())
