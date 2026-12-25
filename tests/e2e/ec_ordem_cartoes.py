# EconomIA 1.122.0, Mais › Gráficos › Ordem dos cartões. O dono: «falei para você fazer a ordem dos cards igual do resolvia
# que fica direto na aba lá embaixo num botão ordem dos cards»; «Tem que ficar na aba no botão lá debaixo»; «No resolvia
# também opção de inativar um card»; «E em todos os apps onde fizemos a ordem dos cards também deve ter o botão voltar ao
# original, o mesmo do resolvia». O botão no fim da própria tela e nada em Configurações; a janela do ResolvIA (o ícone, a
# frase, uma linha por cartão com o ícone, o nome, a alça e a chave Mostrar; o Voltar à ordem de sempre no fim); arrastar
# pela alça, recarregar e a ordem continua (o config.json, para todos os aparelhos); desligar: sai da tela e fica apagado na
# janela; o Voltar desativado na ordem de sempre e, depois de arrastar, volta sem ligar o escondido; todos escondidos; o erro
# ao gravar volta e avisa; sem os Postos, o Combustível fica fora da tela e da janela; no computador, a janela no meio.
# 1.151.0 (o dono: «RELATORIOS DEIXAR TER ORDEM DOS CARTÕES EM TODOS OS APPS»): o Relatório com a ordem dele (o Resumo, cada
# gráfico e, com o Mostrar itens, os Itens), sem mexer na dos Gráficos; o cabeçalho e a marca não mudam de lugar.
# 1.152.0: perto da borda, a janela rola sozinha; os vizinhos abrem o espaço da altura da linha levada; o cartão que não aparece
# agora guarda o lugar.
# O servidor de verdade, com gastos inventados.
import asyncio
import os
import shutil
from datetime import date, timedelta

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_mais, check, espera, fecha_janela, pagina, resumo, shot

SEMPRE = ["pago_acima", "economia", "gasto", "reposicao", "combustivel"]
NOMES = ["Pago acima do menor preço", "Economia de verdade", "Gasto por mês e por loja", "Reposição: real × planejada", "Combustível"]
PRINTS = os.environ.get("PRINTS_REVISAO")  # a pasta _revisao/prints, para os prints da janela (só quando pedido)


def antes(S):
    h = date.today()
    dias = {(h - timedelta(days=d)).isoformat(): [{"loja": loja, "total": v, "fonte": "nota"}]
            for d, loja, v in ((95, "Mercado Sol", 210.5), (63, "Mercado Lua", 180.0), (33, "Mercado Sol", 150.0), (2, "Mercado Lua", 95.2))}
    S.gravar_json(S.GASTOS, {"dias": dias})


async def na_tela(pg):
    return await pg.evaluate("[...document.querySelectorAll('#grCorpo .g-bloco')].map(b => b.dataset.g)")


async def no_relatorio(pg):
    """O que o Relatório mostra, de cima para baixo."""
    return await pg.evaluate("""() => [...document.querySelectorAll('#relCorpo > *')].map((e) => e.dataset.g || e.id || (e.matches('.panel') ? 'itens' : e.classList[0]))""")


async def na_janela(pg):
    return await pg.evaluate("""() => [...document.querySelectorAll('#jnCorpo .ord-linha')].map(li => ({id: li.dataset.cartao,
      nome: li.querySelector('.ord-nome').textContent, off: li.classList.contains('ord-off'), on: li.querySelector('[data-mostrar]').checked}))""")


async def voltar_off(pg):
    return await pg.evaluate("document.getElementById('ordVoltar').disabled")


async def abrir_ordem(pg, botao="#grOrdem"):
    await espera(pg, "() => !document.getElementById('grCorpo').hasAttribute('aria-busy')")  # os gráficos chegaram
    await pg.click(botao)
    await espera(pg, "() => !document.getElementById('janela').hidden && document.querySelectorAll('#jnCorpo .ord-linha').length > 0")


async def arrastar(pg, de, para):
    """Segura a alça da linha de e solta no meio da linha para (de cima para baixo, um pouco além do meio)."""
    a = await pg.locator(f'#jnCorpo [data-cartao="{de}"] .grip').bounding_box()
    b = await pg.locator(f'#jnCorpo [data-cartao="{para}"]').bounding_box()
    x, y = a["x"] + a["width"] / 2, a["y"] + a["height"] / 2
    alvo = b["y"] + b["height"] / 2 + (8 if b["y"] > a["y"] else -8)
    await pg.mouse.move(x, y)
    await pg.mouse.down()
    for k in range(1, 11):
        await pg.mouse.move(x, y + (alvo - y) * k / 10)
        await pg.wait_for_timeout(20)
    await pg.mouse.up()


async def config_tem(app, pg, chave, valor):
    for _ in range(50):
        if app.config_salva().get(chave) == valor:
            return True
        await pg.wait_for_timeout(100)
    return False


async def relatorio(app, pg):
    """O Relatório, com a ordem e os escondidos dele."""
    CAB, FIM = ["rel-cab"], ["rel-marca", "relOrdem"]
    await abrir_mais(pg, "relatorio")
    await espera(pg, "() => document.querySelectorAll('#relCorpo .g-bloco').length === 5 && !!document.getElementById('relOrdem')")
    check(await no_relatorio(pg) == CAB + ["g-nums"] + SEMPRE + FIM, f"o Relatório na ordem de sempre, com o botão embaixo da marca ({await no_relatorio(pg)})")
    b = await pg.evaluate("""() => { const o = document.getElementById('relOrdem'), g = document.getElementById('grOrdem'); return [o.textContent, o.className === g.className, !!o.querySelector('svg'), Math.round(o.getBoundingClientRect().height)]; }""")
    check(b == ["Ordem dos cartões", True, True, 50], f"o mesmo botão dos Gráficos ({b})")
    await abrir_ordem(pg, "#relOrdem")
    cab = await pg.evaluate("[document.getElementById('jnTitTxt').textContent, document.querySelector('#jnCorpo .ord-nota').textContent]")
    check(cab == ["Ordem dos cartões", "A ordem do Relatório e do PDF e quais cartões aparecem, para todos da casa."], f"a mesma janela, com a frase do Relatório ({cab})")
    js = await na_janela(pg)
    check([x["id"] for x in js] == ["numeros"] + SEMPRE and [x["nome"] for x in js] == ["Resumo"] + NOMES and await voltar_off(pg), f"uma linha por cartão que ele tem agora, sem os Itens ({js})")
    await pg.screenshot(path=os.path.join(SHOTS, "ecord-relatorio-390.png"))

    # arrastar: só a do Relatório muda
    graf = [app.config_salva().get(k) for k in ("graficos_ordem", "graficos_ocultos")]
    await arrastar(pg, "numeros", "economia")
    nova = ["pago_acima", "economia", "numeros", "gasto", "reposicao", "combustivel", "itens"]
    check(await config_tem(app, pg, "relatorio_ordem", nova), f"arrastar grava a ordem do Relatório ({app.config_salva().get('relatorio_ordem')})")
    check(await no_relatorio(pg) == CAB + ["pago_acima", "economia", "g-nums", "gasto", "reposicao", "combustivel"] + FIM, f"a tela na ordem nova, com o cabeçalho e a marca no lugar ({await no_relatorio(pg)})")
    await pg.click('#jnCorpo [data-mostrar="economia"]')
    check(await config_tem(app, pg, "relatorio_ocultos", ["economia"]), "desligar grava o escondido do Relatório")
    check("economia" not in await no_relatorio(pg), "e ele sai do Relatório")
    check([app.config_salva().get(k) for k in ("graficos_ordem", "graficos_ocultos")] == graf and await na_tela(pg) == SEMPRE, f"os Gráficos continuam como estavam ({await na_tela(pg)})")
    await fecha_janela(pg)

    # com o Mostrar itens, os Itens entram na tela e na janela
    if await pg.get_attribute("#relFiltrosL", "aria-expanded") == "false":
        await pg.click("#relFiltrosL")
    await pg.click("#relFiltros .rel-itens")
    check(await no_relatorio(pg) == CAB + ["pago_acima", "g-nums", "gasto", "reposicao", "combustivel", "itens"] + FIM, f"com o Mostrar itens, os Itens no fim ({await no_relatorio(pg)})")
    await abrir_ordem(pg, "#relOrdem")
    check([(x["id"], x["nome"]) for x in await na_janela(pg)][-1] == ("itens", "Itens"), "e na janela também")
    await arrastar(pg, "itens", "pago_acima")
    check(await config_tem(app, pg, "relatorio_ordem", ["itens"] + nova[:-1]), f"os Itens no alto ({app.config_salva().get('relatorio_ordem')})")
    await fecha_janela(pg)
    await pg.reload()
    await espera(pg, "() => document.querySelectorAll('#relCorpo .g-bloco').length === 4")
    check(await no_relatorio(pg) == CAB + ["itens", "pago_acima", "g-nums", "gasto", "reposicao", "combustivel"] + FIM, f"depois de recarregar, a mesma ordem ({await no_relatorio(pg)})")

    # o Voltar à ordem de sempre volta só a ordem; com tudo escondido, a frase dos Gráficos
    await abrir_ordem(pg, "#relOrdem")
    await pg.click("#ordVoltar")
    check(await config_tem(app, pg, "relatorio_ordem", []) and app.config_salva().get("relatorio_ocultos") == ["economia"] and await voltar_off(pg), "o Voltar à ordem de sempre volta só a ordem")
    for i in ["numeros", "pago_acima", "gasto", "reposicao", "combustivel", "itens"]:
        await pg.click(f'#jnCorpo [data-mostrar="{i}"]')
    check(await config_tem(app, pg, "relatorio_ocultos", ["economia", "numeros", "pago_acima", "gasto", "reposicao", "combustivel", "itens"]), f"todos desligados ({app.config_salva().get('relatorio_ocultos')})")
    pdf = "() => { const x = document.getElementById('relPdf'); return [x.tagName, x.disabled === true, x.hasAttribute('href'), x.getClientRects().length, x.textContent.trim()]; }"
    v = [await pg.evaluate("document.querySelector('#relCorpo .ordem-vazio').textContent"), await pg.evaluate(pdf)]
    # 1.152.0: nada para baixar com tudo escondido: o Baixar PDF fica no lugar, desligado (como no ResolvIA e no OdisseIA)
    check(v == ["Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões.", ["BUTTON", True, False, 1, "Baixar PDF"]] and await no_relatorio(pg) == CAB + ["hint"] + FIM, f"todos escondidos: a mesma frase, com o Baixar PDF desligado ({v}, {await no_relatorio(pg)})")
    await pg.click('#jnCorpo [data-mostrar="gasto"]')
    await espera(pg, "() => document.querySelectorAll('#relCorpo .g-bloco').length === 1")
    v = await pg.evaluate(pdf)
    check(v == ["A", False, True, 1, "Baixar PDF"] and "api/" in await pg.get_attribute("#relPdf", "href"), f"um cartão de volta, o Baixar PDF também ({v})")
    await pg.click('#jnCorpo [data-mostrar="gasto"]')
    await fecha_janela(pg)
    app.S.gravar_config(dict(app.config_salva(), relatorio_ordem=[], relatorio_ocultos=[]))
    await pg.reload()
    await abrir_mais(pg, "graficos")
    await espera(pg, "() => document.querySelectorAll('#grCorpo .g-bloco').length === 5")


async def rola_sozinha(app, pg):
    """Numa tela baixa, com a lista maior que a janela, a última linha vai ao alto num gesto só."""
    app.S.gravar_config(dict(app.config_salva(), relatorio_ordem=[], relatorio_ocultos=[]))
    await pg.set_viewport_size({"width": 390, "height": 520})
    await pg.reload()
    await abrir_mais(pg, "relatorio")
    await espera(pg, "() => document.querySelectorAll('#relCorpo .g-bloco').length === 5 && !!document.querySelector('#relCorpo .rel-lista')")
    await abrir_ordem(pg, "#relOrdem")
    await espera(pg, "() => document.querySelector('#janela .janela').getAnimations().length === 0")
    topo = lambda: pg.evaluate("Math.round(document.getElementById('jnCorpo').scrollTop)")  # noqa: E731
    fundo = await pg.evaluate("() => { const c = document.getElementById('jnCorpo'); c.scrollTop = 9999; return Math.round(c.scrollTop); }")
    check(fundo > 60, f"a lista é maior que a janela ({fundo})")
    antes, titulo = [x["id"] for x in await na_janela(pg)], await pg.locator("#janela .jn-cab").bounding_box()
    g = await pg.locator("#jnCorpo .ord-linha .grip").last.bounding_box()
    x, y, alto = g["x"] + g["width"] / 2, g["y"] + g["height"] / 2, titulo["y"] + titulo["height"] + 4
    await pg.mouse.move(x, y)
    await pg.mouse.down()
    await pg.wait_for_timeout(200)
    check(await topo() == fundo, "pegar a de baixo não rola nada")
    await pg.mouse.move(x, alto, steps=6)
    await espera(pg, "() => document.getElementById('jnCorpo').scrollTop === 0")
    # e até o fim de novo, sem a janela crescer com a linha levada
    await pg.mouse.move(x, 516, steps=6)
    await espera(pg, f"() => Math.round(document.getElementById('jnCorpo').scrollTop) >= {fundo}")
    await pg.wait_for_timeout(200)
    check(await topo() == fundo, f"a janela para no fim dela ({await topo()} de {fundo})")
    await pg.mouse.move(x, alto, steps=6)
    await espera(pg, "() => document.getElementById('jnCorpo').scrollTop === 0")
    await pg.screenshot(path=os.path.join(SHOTS, "ecord-rola-390.png"))
    await pg.mouse.up()
    check(await config_tem(app, pg, "relatorio_ordem", ["itens"] + antes[:-1]), f"a última linha no alto, num gesto só ({app.config_salva().get('relatorio_ordem')})")
    await pg.set_viewport_size({"width": 390, "height": 844})

    # os vizinhos abrem o espaço da altura da linha levada (com o nome em duas linhas, encostava)
    await pg.evaluate("document.querySelector('#jnCorpo [data-cartao=\"gasto\"] .ord-nome').textContent = 'Gasto por mês e por loja, com um nome de duas linhas'")
    a = await pg.locator('#jnCorpo [data-cartao="gasto"] .grip').bounding_box()
    alt = await pg.evaluate("[...document.querySelectorAll('#jnCorpo .ord-linha')].map(l => [l.dataset.cartao, l.getBoundingClientRect().height])")
    alt = dict(alt)
    await pg.mouse.move(a["x"] + 20, a["y"] + 20)
    await pg.mouse.down()
    await pg.mouse.move(a["x"] + 20, a["y"] + 20 - alt["gasto"] - 20, steps=8)
    await espera(pg, "() => document.querySelector('#jnCorpo [data-cartao=\"economia\"]').getAnimations().length === 0")
    dy = await pg.evaluate("new DOMMatrix(getComputedStyle(document.querySelector('#jnCorpo [data-cartao=\"economia\"]')).transform).m42")
    check(alt["gasto"] > alt["economia"] + 10 and abs(dy - alt["gasto"]) < 0.6, f"o vizinho abre o espaço da altura da linha levada ({dy} de {alt['gasto']}; a do vizinho tem {alt['economia']})")
    await pg.mouse.move(a["x"] + 20, a["y"] + 20, steps=4)
    await pg.mouse.up()
    await fecha_janela(pg)

    # com o Mostrar itens desligado, os Itens guardam o lugar quando outro é arrastado
    app.S.gravar_config(dict(app.config_salva(), relatorio_ordem=["pago_acima", "itens", "numeros", "economia", "gasto", "reposicao", "combustivel"]))
    await pg.reload()
    await espera(pg, "() => document.querySelectorAll('#relCorpo .g-bloco').length === 5")
    if await pg.get_attribute("#relFiltrosL", "aria-expanded") == "false":
        await pg.click("#relFiltrosL")
    await pg.click("#relFiltros .rel-itens")
    await espera(pg, "() => !document.querySelector('#relCorpo .rel-lista')")
    await abrir_ordem(pg, "#relOrdem")
    await arrastar(pg, "combustivel", "numeros")
    nova = ["pago_acima", "itens", "combustivel", "numeros", "economia", "gasto", "reposicao"]
    check(await config_tem(app, pg, "relatorio_ordem", nova), f"o que não aparece agora guarda o lugar ({app.config_salva().get('relatorio_ordem')})")
    await fecha_janela(pg)
    app.S.gravar_config(dict(app.config_salva(), relatorio_ordem=[]))
    await pg.reload()
    await abrir_mais(pg, "graficos")
    await espera(pg, "() => document.querySelectorAll('#grCorpo .g-bloco').length === 5")


async def main():
    with App({"cep": CEP, "raio_km": 2, "categorias": ["mercados"], "lista": [{"produto": "Café Serra Azul"}]}, buscar=False, antes=antes) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, escuro=False)
            await pg.goto(app.url)
            await espera(pg, "() => !!document.querySelector('.tabbar [data-view=\"mais\"]')")
            await abrir_mais(pg, "graficos")
            await espera(pg, "() => document.querySelectorAll('#grCorpo .g-bloco').length === 5 && !!document.getElementById('grOrdem')")
            check(await na_tela(pg) == SEMPRE, "de início, a ordem de sempre, com todos")
            fim = await pg.evaluate("""() => { const o = document.getElementById('grOrdem'), c = document.getElementById('grCorpo');
              return [o === c.lastElementChild, o.previousElementSibling.dataset.g, o.textContent, !!o.querySelector('svg'),
                      Math.round(o.getBoundingClientRect().height), Math.round(o.getBoundingClientRect().width) === Math.round(c.getBoundingClientRect().width)]; }""")
            check(fim == [True, "combustivel", "Ordem dos cartões", True, 50, True], f"o botão Ordem dos cartões no fim da própria tela, com o ícone, na largura toda ({fim})")
            vaos = await pg.evaluate("() => { const b = [...document.querySelectorAll('#grCorpo > *')]; return b.slice(1).map((x, i) => Math.round(x.getBoundingClientRect().top - b[i].getBoundingClientRect().bottom)); }")
            check(set(vaos) == {18}, f"18 px entre os cartões e antes do botão ({vaos})")
            # nada em Configurações
            for aba in ("integracoes", "casa", "dados", "aparencia", "opcoes"):
                await abrir_mais(pg, aba)
            cfg = await pg.evaluate("[...document.querySelectorAll('.mais-painel:not(#mp-graficos,#mp-relatorio)')].map(x => x.textContent).join(' ')")
            check("Ordem dos cartões" not in cfg and "ordem dos cart" not in cfg.lower(), "nada da Ordem dos cartões em Configurações nem nas outras telas de Mais")
            await abrir_mais(pg, "graficos")
            await espera(pg, "() => document.querySelectorAll('#grCorpo .g-bloco').length === 5")

            # a janela
            await abrir_ordem(pg)
            cab = await pg.evaluate("[document.getElementById('jnTitTxt').textContent, !!document.querySelector('#jnIc svg circle'), document.querySelector('#jnCorpo .ord-nota').textContent]")
            check(cab == ["Ordem dos cartões", True, "A ordem dos Gráficos e quais cartões aparecem, para todos da casa."], f"o título com a alça e a frase do ResolvIA ({cab})")
            js = await na_janela(pg)
            check([x["id"] for x in js] == SEMPRE and [x["nome"] for x in js] == NOMES and all(x["on"] and not x["off"] for x in js), f"uma linha por cartão, na ordem, todas ligadas ({js})")
            linha = await pg.evaluate("""() => { const li = document.querySelector('#jnCorpo .ord-linha'), g = li.querySelector('.grip'), s = li.querySelector('[data-mostrar]');
              return [[...li.children].map(x => x.className), g.tabIndex, g.getAttribute('aria-label'), g.title, s.getAttribute('role'), s.getAttribute('aria-label'),
                      !!li.querySelector('.h-ic svg'), getComputedStyle(g).touchAction]; }""")
            check(linha == [["h-ic", "ord-nome", "grip", "switch"], -1, "Arrastar Pago acima do menor preço", "Arrastar para mudar a ordem", "switch",
                            "Mostrar Pago acima do menor preço", True, "none"], f"o ícone, o nome, a alça e a chave Mostrar ({linha})")
            vt = await pg.evaluate("""() => { const v = document.getElementById('ordVoltar'), c = document.getElementById('jnCorpo'), cs = getComputedStyle(c);
              return [v.parentElement === c.lastElementChild && getComputedStyle(v.parentElement).position === 'sticky', v.textContent, !!v.querySelector('svg'), v.classList.contains('ghost'), v.disabled, getComputedStyle(v).opacity,
                      Math.round(v.getBoundingClientRect().width) === Math.round(c.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight))]; }""")
            check(vt == [True, "Voltar à ordem de sempre", True, True, True, "0.45", True], f"o Voltar à ordem de sempre no pé da janela, preso, de contorno, na largura toda, desativado e apagado na ordem de sempre ({vt})")
            await pg.screenshot(path=os.path.join(SHOTS, "ecord-390.png"))
            if PRINTS:
                shutil.copy(os.path.join(SHOTS, "ecord-390.png"), os.path.join(PRINTS, "economia-ordem-390.png"))

            # arrastar pela alça: a ordem muda na janela e na tela, e fica gravada
            await arrastar(pg, "pago_acima", "gasto")
            nova = ["economia", "gasto", "pago_acima", "reposicao", "combustivel"]
            check(await config_tem(app, pg, "graficos_ordem", nova), f"arrastar grava a ordem nova ({app.config_salva().get('graficos_ordem')})")
            check([x["id"] for x in await na_janela(pg)] == nova, "a janela na ordem nova")
            check(await na_tela(pg) == nova, "a tela na ordem nova")
            check(not await voltar_off(pg), "fora da ordem de sempre, o Voltar liga")
            await arrastar(pg, "combustivel", "economia")
            nova = ["combustivel", "economia", "gasto", "pago_acima", "reposicao"]
            check(await config_tem(app, pg, "graficos_ordem", nova), f"de baixo para cima também ({app.config_salva().get('graficos_ordem')})")

            # desligar: sai da tela e fica apagado na janela
            await pg.click('#jnCorpo [data-mostrar="gasto"]')
            check(await config_tem(app, pg, "graficos_ocultos", ["gasto"]), "desligar grava o escondido")
            js = await na_janela(pg)
            check([x["id"] for x in js] == nova and [x["off"] for x in js] == [False, False, True, False, False] and not js[2]["on"], f"o desligado fica no lugar, apagado ({js})")
            cores = await pg.evaluate("""() => [getComputedStyle(document.querySelector('#jnCorpo [data-cartao="gasto"] .ord-nome')).color,
              getComputedStyle(document.querySelector('#jnCorpo [data-cartao="economia"] .ord-nome')).color, getComputedStyle(document.documentElement).getPropertyValue('--muted').trim()]""")
            check(cores[0] != cores[1], f"o nome do desligado na cor apagada ({cores})")
            # o desligado tem o mesmo desenho dos outros (o .off da página é o selo do desconto, de 4,4em: o nome ficava
            # uma letra por linha)
            alt = await pg.evaluate("""() => [...document.querySelectorAll('#jnCorpo .ord-linha')].map(li => [Math.round(li.getBoundingClientRect().height),
              Math.round(li.querySelector('.ord-nome').getBoundingClientRect().width), Math.round(li.getBoundingClientRect().width)])""")
            check(alt[2][0] <= max(a[0] for i, a in enumerate(alt) if i != 2) and alt[2][1] > 100 and alt[2][2] == alt[0][2], f"a linha desligada do tamanho das outras ({alt})")
            check(await na_tela(pg) == ["combustivel", "economia", "pago_acima", "reposicao"], "o desligado sai da tela")
            await fecha_janela(pg)

            # recarregar: a ordem e o escondido continuam
            await pg.reload()
            await espera(pg, "() => document.querySelectorAll('#grCorpo .g-bloco').length === 4")
            check(await na_tela(pg) == ["combustivel", "economia", "pago_acima", "reposicao"], "depois de recarregar, a mesma ordem, sem o escondido")
            await abrir_ordem(pg)
            js = await na_janela(pg)
            check([x["id"] for x in js] == nova and [x["off"] for x in js] == [False, False, True, False, False], "a janela também")

            # Voltar à ordem de sempre: volta só a ordem (o escondido continua escondido)
            await pg.click("#ordVoltar")
            check(await config_tem(app, pg, "graficos_ordem", []), "o Voltar grava a ordem de sempre (vazia)")
            check(app.config_salva().get("graficos_ocultos") == ["gasto"], "o escondido continua escondido")
            js = await na_janela(pg)
            check([x["id"] for x in js] == SEMPRE and [x["off"] for x in js] == [False, False, True, False, False], f"a janela na ordem de sempre, o Gasto apagado ({js})")
            check(await voltar_off(pg), "de volta à ordem de sempre, o Voltar desativa")
            check(await na_tela(pg) == ["pago_acima", "economia", "reposicao", "combustivel"], "a tela na ordem de sempre, sem o escondido")
            await pg.focus('#jnCorpo [data-mostrar="gasto"]')
            await pg.keyboard.press("Space")
            check(await config_tem(app, pg, "graficos_ocultos", []), "pelo teclado, a chave liga de novo")
            check(await pg.evaluate("document.activeElement.dataset.mostrar") == "gasto", "o foco fica na mesma chave")
            check(await na_tela(pg) == SEMPRE, "ligado, volta para a tela no lugar dele")

            # todos escondidos
            for i in SEMPRE:
                await pg.click(f'#jnCorpo [data-mostrar="{i}"]')
            check(await config_tem(app, pg, "graficos_ocultos", SEMPRE), "todos desligados")
            vazio = await pg.evaluate("[document.querySelectorAll('#grCorpo .g-bloco').length, (document.querySelector('#grCorpo .ordem-vazio') || {}).textContent, !!document.getElementById('grOrdem')]")
            check(vazio == [0, "Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões.", True], f"todos escondidos: a frase e o botão ficam ({vazio})")
            for i in SEMPRE:
                await pg.click(f'#jnCorpo [data-mostrar="{i}"]')
            check(await config_tem(app, pg, "graficos_ocultos", []), "todos ligados de novo")

            # o erro ao gravar: volta e avisa
            await pg.route("**/api/graficos/ordem", lambda r: r.abort())
            await pg.click('#jnCorpo [data-mostrar="economia"]')
            await espera(pg, "() => !document.getElementById('toast').hidden && /Sem conexão/.test(document.getElementById('toast').textContent)")
            check(await pg.is_checked('#jnCorpo [data-mostrar="economia"]') and await na_tela(pg) == SEMPRE, "sem conexão: a chave volta e o cartão também")
            check(app.config_salva().get("graficos_ocultos") == [], "nada gravado")
            await pg.unroute("**/api/graficos/ordem")
            await fecha_janela(pg)

            await relatorio(app, pg)
            await rola_sozinha(app, pg)

            # sem os Postos, o Combustível fica fora da tela e da janela (a regra dele)
            app.S.gravar_config(dict(app.config_salva(), postos=False))
            await pg.reload()
            await espera(pg, "() => document.querySelectorAll('#grCorpo .g-bloco').length === 4")
            await abrir_ordem(pg)
            check([x["id"] for x in await na_janela(pg)] == SEMPRE[:4], "sem os Postos, o Combustível nem aparece na janela")
            await arrastar(pg, "reposicao", "pago_acima")
            check(await config_tem(app, pg, "graficos_ordem", ["reposicao", "pago_acima", "economia", "gasto", "combustivel"]), "arrastar com ele fora: ele fica no lugar")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()

            # no computador: a janela no meio, com 560 px
            app.S.gravar_config(dict(app.config_salva(), postos=True, graficos_ordem=[], graficos_ocultos=["reposicao"]))
            b, pg = await pagina(p, largura=1280, altura=900, escuro=False)
            await pg.goto(app.url)
            await espera(pg, "() => !!document.querySelector('#lado [data-lado=\"mais\"]')")
            await abrir_mais(pg, "graficos", computador=True)
            await espera(pg, "() => document.querySelectorAll('#grCorpo .g-bloco').length === 4 && !!document.getElementById('grOrdem')")
            await pg.evaluate("document.getElementById('grOrdem').scrollIntoView({block: 'end'})")
            await abrir_ordem(pg)
            larg = await pg.evaluate("Math.round(document.querySelector('#janela .janela').getBoundingClientRect().width)")
            check(larg == 560, f"no computador, a janela de 560 px ({larg})")
            check([x["off"] for x in await na_janela(pg)] == [False, False, False, True, False], "o escondido de outro aparelho chega apagado")
            await pg.screenshot(path=os.path.join(SHOTS, "ecord-1280.png"))
            if PRINTS:
                shutil.copy(os.path.join(SHOTS, "ecord-1280.png"), os.path.join(PRINTS, "economia-ordem-1280.png"))
            await arrastar(pg, "gasto", "pago_acima")
            check(await config_tem(app, pg, "graficos_ordem", ["gasto", "pago_acima", "economia", "reposicao", "combustivel"]), "no computador, arrastar com o mouse")
            await fecha_janela(pg)
            # o Relatório: os gráficos dois a dois; o que sobra sozinho antes do Resumo (ou no fim) ocupa a linha
            app.S.gravar_config(dict(app.config_salva(), relatorio_ordem=["pago_acima", "numeros", "economia", "gasto", "reposicao", "combustivel", "itens"], relatorio_ocultos=["combustivel"]))
            await pg.reload()
            await abrir_mais(pg, "relatorio", computador=True)
            await espera(pg, "() => document.querySelectorAll('#relCorpo .g-bloco').length === 4")
            larg = await pg.evaluate("""() => { const c = document.getElementById('relCorpo').getBoundingClientRect().width; return [...document.querySelectorAll('#relCorpo > :is(.g-bloco, .g-nums)')].map((e) => [e.dataset.g || 'numeros', Math.round(e.getBoundingClientRect().width / c * 100)]); }""")
            check(larg == [["pago_acima", 100], ["numeros", 100], ["economia", 49], ["gasto", 49], ["reposicao", 100]], f"no computador, o que sobra sozinho ocupa a linha ({larg})")
            await pg.screenshot(path=os.path.join(SHOTS, "ecord-relatorio-1280.png"), full_page=True)
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
