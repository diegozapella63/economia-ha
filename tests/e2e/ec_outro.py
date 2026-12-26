# EconomIA 1.144.0 (o dono, com prints dos outros apps: "todos esses casos deve ter uma opção 'Outros' para que a pessoa tenha a
# libverdade total de indicar a cada quantos dias ela quer fazer/ quantas horas, etc..."; o PADROES.md, «O Outro em toda escolha de
# tempo»): toda escolha de prazo termina no Outro, com o lápis, que abre embaixo o número e a unidade. São cinco: o Encontrar lojas,
# o Procurar os benefícios e o Buscar o preço dos postos (Configurações › Opções), o Espaço para estoque (Configurações › Casa) e o
# Dura quanto tempo? (Agora). E as chaves de uma janela no campo Opções (a Lista padrão da Nova lista) e os botões de escolha até a
# borda do campo (o dono: "botões devem ocupar a largura inteira da tela."). 1.151.0: a Distância das lojas (era uma caixa fechada)
# também: 1, 2 e 5 km e o Outro, de 1 a 30 km, com a vírgula. Casa inventada.
import asyncio
import datetime
import json
import zoneinfo

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_mais, check, espera, pagina, resumo, shot

HOJE = datetime.datetime.now(zoneinfo.ZoneInfo("America/Sao_Paulo")).date()
dia = lambda n: (HOJE + datetime.timedelta(days=n)).isoformat()  # noqa: E731

# os botões de uma escolha: o texto, a marca e o lápis só no Outro; o que o Outro mostra
ESCOLHA = """(id) => { const v = (e) => e.getClientRects().length > 0, o = document.getElementById(id + 'Outro'), n = document.getElementById(id + 'N');
  return {ops: [...document.querySelectorAll('#' + id + ' .pick')].map((b) => b.textContent.trim()), marca: [...document.querySelectorAll('#' + id + ' .pick[aria-pressed="true"]')].map((b) => b.textContent.trim()),
    lapis: document.querySelector('#' + id + ' .pick:last-child svg').innerHTML.includes('M12 20h9'), aberto: v(o), n: n.value, ruim: n.getAttribute('aria-invalid') || '',
    faixa: document.getElementById(id + 'Faixa').textContent, un: [...o.querySelectorAll('.escolhas [aria-pressed="true"]')].map((b) => b.textContent.trim()), foco: document.activeElement.id || document.activeElement.textContent.trim()}; }"""
# as fileiras até a borda do campo, com 50 px e o texto inteiro
MEDIDAS = """(id) => { const c = document.getElementById(id).closest('.prazo').getBoundingClientRect(), bs = [...document.querySelectorAll('#' + id + ' .pick, #' + id + 'Outro :is(.escolhas button, .field)')].filter((e) => e.getClientRects().length), R = (e) => e.getBoundingClientRect();
  const lin = {}; bs.forEach((b) => { (lin[Math.round(R(b).top)] = lin[Math.round(R(b).top)] || []).push(b); });
  return {alt: [...new Set(bs.map((b) => Math.round(R(b).height)))], cortado: bs.filter((b) => b.scrollWidth > b.clientWidth + 1).map((b) => b.textContent.trim()), letra: [...new Set(bs.map((b) => getComputedStyle(b).fontSize))],
    sobra: Object.values(lin).filter((l) => l.length > 1 || !l[0].matches('.field') || !document.querySelector('#' + id + 'Outro .uma')).map((l) => Math.round(c.right - Math.max(...l.map((b) => R(b).right)))),
    vao: [...new Set(Object.keys(lin).map(Number).sort((a, b) => a - b).slice(1).map((t, i) => t - Object.keys(lin).map(Number).sort((a, b) => a - b)[i] - 50))]}; }"""
# as fileiras de botões de escolha que não chegam à borda do campo, ou que deixam um vão no fim (o − e o + da quantidade não são escolha)
VAOS = """() => { const v = (e) => e.getClientRects().length > 0, R = (e) => e.getBoundingClientRect(), fora = [], borda = (e) => { const c = getComputedStyle(e); return R(e).right - parseFloat(c.paddingRight) - parseFloat(c.borderRightWidth); };
  let n = 0;
  document.querySelectorAll('.picks, .seg.escolhas, .listas-bar, .lista-icones, [role="radiogroup"], [role="group"]:not(.qtd)').forEach((g) => {
    const bs = [...g.children].filter((b) => v(b) && b.matches('button, label')); if (!v(g) || bs.length < 2) return;
    n++;
    const lin = {}; bs.forEach((b) => { const t = Math.round(R(b).top / 4); lin[t] = Math.max(lin[t] || 0, R(b).right); });
    const sobra = Object.values(lin).map((x) => Math.round(borda(g) - x)).concat(Math.round(borda(g.parentElement) - R(g).right));
    if (Math.max(...sobra) > 1) fora.push((g.id || g.className) + ' ' + sobra.join('/') + ' ' + bs.map((b) => b.textContent.trim()).join('|')); });
  return [n, fora]; }"""


# a casa inventada, refeita antes de cada largura (um servidor só para o teste todo)
CASA = {"cep": CEP, "raio_km": 2, "categorias": ["mercados"], "lojas_cada": 0, "lojas_aviso": False, "ben_cada": 45, "comb_cada": 0, "cotidiano": {"estoque": "normal"},
        "opcoes": {"listas": True}, "listas": [{"id": "sem", "nome": "Semanal", "padrao": True}], "lista": [{"produto": "Filtro de água", "listas": ["sem"]}], "historico": [],
        "repor": {"inventario": True}, "reposicao": [{"id": "fff1", "nome": "Filtro de água", "cada": 40, "unidade": "dia", "desde": dia(-60)}]}
FONTES = {"cronologia": {}, "inventario": {"tem": True, "itens": [{"nome": "Filtro de água", "dias": 180, "dura_ate": dia(-1)}]}}


async def abre(app, p, w, **mais):
    """A casa como no começo, numa página nova; o InventarIA é de mentira, e o que ele recebe fica em `mandados`."""
    app.api("PUT", "/api/config", {**app.api("GET", "/api/estado")["config"], **CASA, **mais})
    pc = w >= 1000
    b, pg = await pagina(p, w, 900 if pc else 844, toque=not pc, escuro=w in (390, 1000), abertos=True)
    pg.mandados = []

    async def comprado(r):
        pg.mandados.append(json.loads(r.request.post_data))
        await r.fulfill(status=200, content_type="application/json", body="{}")
    await pg.route("**/api/reposicao/comprado", comprado)
    await pg.route("**/api/reposicao/fontes", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(FONTES)))
    await pg.goto(app.url)
    await pg.wait_for_selector("[data-comprei]")
    await pg.wait_for_timeout(500)
    return b, pg


async def aviso(pg):
    await pg.wait_for_timeout(250)
    return " ".join((await pg.locator("#toast").inner_text()).split())


async def escreve(pg, id, texto):
    """Toca no Outro e escreve o número. No celular, o teclado não abre sozinho (o teclado.js, igual em todos os apps): é o toque no campo."""
    await pg.click(f'#{id} [data-v="outro"]')
    if await pg.evaluate("document.activeElement.id") != id + "N":
        await pg.click(f"#{id}N")
    await pg.keyboard.type(texto)


async def opcoes(app, pg, w):
    """Os três «a cada» de Configurações › Opções, em dias."""
    pc = w >= 1000
    await abrir_mais(pg, "opcoes", computador=pc)
    for k, ops in (("opLojasCada", ["Nunca", "7 dias", "15 dias", "30 dias", "Outro"]), ("opBenCada", ["Nunca", "30 dias", "60 dias", "90 dias", "Outro"]), ("opCombCada", ["Nunca", "7 dias", "15 dias", "30 dias", "Outro"])):
        e = await pg.evaluate(ESCOLHA, k)
        check(e["ops"] == ops and e["lapis"], f"{w} {k}: o Outro no fim, com o lápis ({e['ops']})")
    e = await pg.evaluate(ESCOLHA, "opBenCada")
    check(e["marca"] == ["Outro"] and e["aberto"] and e["n"] == "45", f"{w}: o guardado que não é um dos prontos abre no Outro ({e})")
    e = await pg.evaluate(ESCOLHA, "opLojasCada")
    check(e["marca"] == ["Nunca"] and not e["aberto"], f"{w}: de início, Nunca, com o Outro fechado ({e})")

    # tocar no Outro abre o número (no computador, já com o foco) e ainda não muda nada
    await pg.click('#opLojasCada [data-v="outro"]')
    e = await pg.evaluate(ESCOLHA, "opLojasCada")
    check(e["marca"] == ["Outro"] and e["aberto"] and e["n"] == "" and (not pc or e["foco"] == "opLojasCadaN"), f"{w}: o Outro abre o número, vazio ({e})")
    await pg.wait_for_timeout(400)
    check(not app.config_salva().get("lojas_cada") and await pg.locator("#opLojasAvisoOp").is_hidden(), f"{w}: sem o número, nada muda")
    m = await pg.evaluate(MEDIDAS, "opLojasCada")
    check(m["alt"] == [50] and not m["cortado"] and max(m["sobra"]) <= 1 and set(m["vao"]) == {8}, f"{w}: as fileiras até a borda, 50 px e 8 px entre elas ({m})")
    await escreve(pg, "opLojasCada", "10")
    await pg.keyboard.press("Tab")
    check(await aviso(pg) == "Encontrar lojas a cada 10 dias", f"{w}: o aviso diz o escolhido ({await aviso(pg)})")
    await pg.wait_for_timeout(300)
    check(app.config_salva().get("lojas_cada") == 10 and await pg.locator("#opLojasAvisoOp").is_visible(), f"{w}: guardado, e o Avisar aparece ({app.config_salva().get('lojas_cada')})")

    # fora da faixa: a tela diz qual é, e o guardado fica
    await pg.fill("#opLojasCadaN", "400")
    await pg.keyboard.press("Enter")
    e = await pg.evaluate(ESCOLHA, "opLojasCada")
    check(e["faixa"] == "De 1 a 365 dias." and e["ruim"] == "true" and e["marca"] == ["Outro"], f"{w}: fora da faixa, a tela diz qual é ({e})")
    await pg.locator("#opLojasAviso").click()  # a tela se refaz, e o que a pessoa está arrumando fica
    await pg.wait_for_timeout(400)
    e = await pg.evaluate(ESCOLHA, "opLojasCada")
    check(e["n"] == "400" and e["faixa"] == "De 1 a 365 dias." and app.config_salva().get("lojas_cada") == 10, f"{w}: nada gravado, e o número fica para arrumar ({e})")
    await shot(pg, f"outro-opcoes-{w}")

    # um dos prontos, escrito no Outro: marca o botão dele, com o foco
    await pg.fill("#opLojasCadaN", "15")
    await pg.keyboard.press("Enter")
    e = await pg.evaluate(ESCOLHA, "opLojasCada")
    check(e["marca"] == ["15 dias"] and not e["aberto"] and e["foco"] == "15 dias" and e["faixa"] == "", f"{w}: escrito 15, fica o botão de 15 dias ({e})")
    # escrever e tocar logo em outro botão: o toque não se perde
    await escreve(pg, "opLojasCada", "20")
    await pg.click('#opLojasCada [data-v="7"]')
    await pg.wait_for_timeout(500)
    e = await pg.evaluate(ESCOLHA, "opLojasCada")
    check(e["marca"] == ["7 dias"] and app.config_salva().get("lojas_cada") == 7, f"{w}: escrito 20 e tocado em 7 dias, valem os 7 ({e['marca']}, {app.config_salva().get('lojas_cada')})")
    # abrir o Outro e sair da tela sem o número: na volta, a escolha de antes
    await pg.click('#opLojasCada [data-v="outro"]')
    await pg.click("#aba-casa")
    await pg.click("#aba-opcoes")
    e = await pg.evaluate(ESCOLHA, "opLojasCada")
    check(e["marca"] == ["7 dias"] and not e["aberto"], f"{w}: aberto e largado, volta a escolha de antes ({e})")
    await pg.click('#opLojasCada [data-v="0"]')
    check(await aviso(pg) == "Encontrar lojas só quando você pedir", f"{w}: o Nunca ({await aviso(pg)})")

    await pg.fill("#opBenCadaN", "1")
    await pg.keyboard.press("Enter")
    check(await aviso(pg) == "Procurar os benefícios a cada 1 dia", f"{w}: 1 dia, no singular ({await aviso(pg)})")
    await pg.click('#opCombCada [data-v="outro"]')
    await pg.fill("#opCombCadaN", "120")
    await pg.keyboard.press("Enter")
    check(await aviso(pg) == "O preço a cada 120 dias", f"{w}: o preço dos postos ({await aviso(pg)})")
    await pg.wait_for_timeout(400)
    c = app.config_salva()
    check((c.get("ben_cada"), c.get("comb_cada")) == (1, 120), f"{w}: os dois guardados ({c.get('ben_cada')}, {c.get('comb_cada')})")
    await pg.reload()
    await pg.wait_for_timeout(900)
    await abrir_mais(pg, "opcoes", computador=pc)
    e = await pg.evaluate(ESCOLHA, "opCombCada")
    check(e["marca"] == ["Outro"] and e["n"] == "120", f"{w}: recarregada, o Outro com o número ({e})")
    check(not await pg.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{w}: nada passa da largura em Opções")


async def estoque(app, pg, w):
    """O Espaço para estoque: 1 mês, 2 meses, 6 meses, 1 ano e o Outro, em dias, semanas ou meses."""
    pc = w >= 1000
    await abrir_mais(pg, "casa", computador=pc)
    guardado = lambda: app.config_salva()["cotidiano"]["estoque"]  # noqa: E731
    e = await pg.evaluate(ESCOLHA, "estoque")
    check(e["ops"] == ["1 mês", "2 meses", "6 meses", "1 ano", "Outro"] and e["marca"] == ["6 meses"], f"{w}: os prazos do estoque em botões ({e})")
    await escreve(pg, "estoque", "45")
    await pg.keyboard.press("Enter")
    check(await aviso(pg) == "Espaço para estoque: 45 dias", f"{w}: 45 dias ({await aviso(pg)})")
    await pg.wait_for_timeout(300)
    check(guardado() == "45dia", f"{w}: guardado ({guardado()})")
    m = await pg.evaluate(MEDIDAS, "estoque")
    check(m["alt"] == [50] and not m["cortado"] and max(m["sobra"]) <= 1 and set(m["vao"]) == {8}, f"{w}: o número e as unidades até a borda, 50 px ({m})")
    await shot(pg, f"outro-estoque-{w}")
    # escrever e tocar na unidade: o toque não se perde
    await pg.fill("#estoqueN", "6")
    await pg.click('#estoqueOutro [data-v="semana"]')
    check(await aviso(pg) == "Espaço para estoque: 6 semanas", f"{w}: 6 semanas ({await aviso(pg)})")
    await pg.wait_for_timeout(300)
    check(guardado() == "6semana", f"{w}: guardado ({guardado()})")
    await pg.fill("#estoqueN", "105")
    await pg.keyboard.press("Enter")
    e = await pg.evaluate(ESCOLHA, "estoque")
    check(e["faixa"] == "De 1 a 104 semanas." and guardado() == "6semana", f"{w}: a faixa de cada unidade ({e['faixa']})")
    await pg.reload()
    await pg.wait_for_timeout(900)
    await abrir_mais(pg, "casa", computador=pc)
    e = await pg.evaluate(ESCOLHA, "estoque")
    check(e["marca"] == ["Outro"] and e["n"] == "6" and e["un"] == ["Semanas"], f"{w}: recarregada, o Outro com as 6 semanas ({e})")
    await pg.fill("#estoqueN", "12")
    await pg.click('#estoqueOutro [data-v="mes"]')
    await pg.wait_for_timeout(500)
    e = await pg.evaluate(ESCOLHA, "estoque")
    check(e["marca"] == ["1 ano"] and not e["aberto"] and guardado() == "bastante", f"{w}: 12 meses é o 1 ano ({e['marca']}, {guardado()})")
    check(not await pg.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{w}: nada passa da largura na Casa")


async def distancia(app, pg, w):
    """A Distância das lojas (Configurações › Casa › Onde): os km de sempre em botões e o Outro com o número."""
    pc = w >= 1000
    await abrir_mais(pg, "casa", computador=pc)
    guardado = lambda: app.config_salva()["raio_km"]  # noqa: E731
    onde = lambda: [app.config_salva()["cep"].replace("-", ""), app.config_salva()["categorias"]]  # noqa: E731 (o CEP ganha o traço)
    antes = onde()
    e = await pg.evaluate(ESCOLHA, "raio")
    check(e["ops"] == ["1 km", "2 km", "5 km", "Outro"] and e["marca"] == ["2 km"] and e["lapis"] and not e["aberto"], f"{w}: a distância em botões, com o Outro no fim ({e})")
    check(await pg.locator("#ondeForm select").count() == 0, f"{w}: nenhuma caixa fechada no Onde")
    await escreve(pg, "raio", "3,5")
    await pg.keyboard.press("Enter")
    await espera(pg, "() => document.getElementById('toast').textContent === 'Distância salva'")  # gravado no servidor
    check(guardado() == 3.5, f"{w}: 3,5 km, guardado com o meio ({guardado()})")
    m = await pg.evaluate(MEDIDAS, "raio")
    check(m["alt"] == [50] and not m["cortado"] and max(m["sobra"]) <= 1 and set(m["vao"]) == {8}, f"{w}: até a borda do campo, 50 px ({m})")
    await shot(pg, f"outro-distancia-{w}")
    # fora da faixa: a tela diz qual é, e o guardado fica
    for ruim in ("31", "0"):
        await pg.fill("#raioN", ruim)
        await pg.keyboard.press("Enter")
        e = await pg.evaluate(ESCOLHA, "raio")
        check(e["faixa"] == "De 1 a 30 km." and e["ruim"] == "true" and guardado() == 3.5, f"{w}: {ruim} km não vale ({e}, {guardado()})")
    await pg.reload()
    await pg.wait_for_timeout(900)
    await abrir_mais(pg, "casa", computador=pc)
    e = await pg.evaluate(ESCOLHA, "raio")
    check(e["marca"] == ["Outro"] and e["aberto"] and e["n"] == "3,5", f"{w}: recarregada, o Outro aberto com os 3,5 ({e})")
    # um dos prontos, escrito no Outro, marca o botão dele; o toque no botão vale na hora
    await pg.fill("#raioN", "5")
    await pg.keyboard.press("Enter")
    await pg.wait_for_timeout(300)
    e = await pg.evaluate(ESCOLHA, "raio")
    check(e["marca"] == ["5 km"] and not e["aberto"] and guardado() == 5, f"{w}: escrito 5, fica o botão de 5 km ({e}, {guardado()})")
    await pg.click('#raio [data-v="1"]')
    await pg.wait_for_timeout(500)
    check((await pg.evaluate(ESCOLHA, "raio"))["marca"] == ["1 km"] and guardado() == 1, f"{w}: o toque em 1 km ({guardado()})")
    check(onde() == antes and antes[0] == CEP, f"{w}: o CEP e os tipos de loja como estavam ({antes}, {onde()})")


async def dura(app, pg, w):
    """O Dura quanto tempo? do Agora: o pronto vale no toque; o Outro, no Salvar, e o InventarIA fica sabendo dos dias."""
    await pg.locator('#wish li[data-k="filtro de agua"] [data-comprei]').click()
    await pg.wait_for_selector("#repComprou:not([hidden])")
    e = await pg.evaluate(ESCOLHA, "repComprouOp")
    check(e["ops"][-2:] == ["2 anos", "Outro"] and e["marca"] == ["Outro"] and e["n"] == "40" and e["un"] == ["Dias"], f"{w}: o de hoje, 40 dias, vem no Outro ({e})")
    m = await pg.evaluate(MEDIDAS, "repComprouOp")
    check(m["alt"] == [50] and not m["cortado"] and max(m["sobra"]) <= 1 and set(m["vao"]) == {8}, f"{w}: as fileiras até a borda, 50 px ({m})")
    await pg.locator("#repComprou").screenshot(path=f"{SHOTS}/ec-outro-dura-{w}.png")
    await pg.click('#repComprouOp [data-v="outro"]')
    await pg.fill("#repComprouOpN", "")
    await pg.click("#repComprouOk")
    e = await pg.evaluate(ESCOLHA, "repComprouOp")
    check(e["faixa"] == "De 1 a 365 dias." and await pg.locator("#repComprou").is_visible(), f"{w}: sem o número, o Salvar diz a faixa ({e['faixa']})")
    await pg.fill("#repComprouOpN", "10")
    await pg.click('#repComprouOpOutro [data-v="semana"]')
    check(app.config_salva()["reposicao"][0]["cada"] == 40, f"{w}: escolher a unidade ainda não grava: é o Salvar")
    await pg.click("#repComprouOk")
    await espera(pg, "() => document.getElementById('repComprou').hidden")
    await pg.wait_for_timeout(500)
    rep = app.config_salva()["reposicao"][0]
    check((rep["cada"], rep["unidade"], rep["desde"]) == (10, "semana", dia(0)), f"{w}: o A cada vira 10 semanas, a contar de hoje ({rep})")
    check({k: v for k, v in pg.mandados[-1].items() if k != "k"} == {"nome": "Filtro de água", "dias": 70, "em": dia(0)}, f"{w}: e o InventarIA fica sabendo: 70 dias ({pg.mandados})")


async def janela_da_lista(app, pg, w):
    """O dono: "colocar em um retraivel Opções no final da tela": a Lista padrão num campo Opções que fecha, o último antes do pé."""
    await pg.click("[data-lnova]")
    await pg.wait_for_selector("#listaForm")
    r = await pg.evaluate("""() => { const f = document.getElementById('listaForm'), k = [...f.children], o = f.querySelector('[data-lcampo="opcoes"]'), s = document.getElementById('listaPadrao'), R = (e) => e.getBoundingClientRect();
      return {ordem: k.map((e) => e.dataset.lcampo || (e.querySelector('#listaNome') ? 'nome' : e.className.includes('jn-acoes') ? 'pe' : '?')), tit: o.querySelector('.jn-tit').textContent.replace(/\\s+/g, ' ').trim(), ic: !!o.querySelector('.jn-tit > svg:not(.seta)'),
        dir: Math.round(R(o).right - R(s).right), chave: [Math.round(R(s).width), Math.round(R(s).height)], vaos: k.slice(1).map((e, i) => Math.round(R(e).top - R(k[i]).bottom)), soltas: [...f.querySelectorAll('.switch')].filter((e) => !e.closest('[data-lcampo="opcoes"]')).length}; }""")
    check(r["ordem"] == ["nome", "icone", "opcoes", "pe"] and r["soltas"] == 0 and r["ic"], f"{w}: o Nome, o Ícone, as Opções e o pé, sem chave solta ({r})")
    check(r["tit"] == "Opções· Nenhuma" and r["dir"] == 0 and r["chave"] == [50, 30] and set(r["vaos"]) == {18}, f"{w}: a chave no fim da linha, 18 px entre os campos ({r})")
    await pg.click("#listaPadrao")
    await pg.click('[data-ldobra="opcoes"]')
    f = await pg.evaluate("() => { const o = document.querySelector('[data-lcampo=\"opcoes\"]'); return [o.classList.contains('fechado'), o.querySelector('.fl-val').textContent, o.querySelector('.fl-val').getClientRects().length > 0, document.getElementById('listaPadrao').getClientRects().length]; }")
    check(f == [True, "· Lista padrão", True, 0], f"{w}: fechado, o campo diz a chave ligada ({f})")
    await shot(pg, f"opcoes-lista-{w}")
    await pg.fill("#listaNome", "Mensal")
    await pg.click('#listaForm button.btn[type="submit"]')
    await pg.wait_for_timeout(600)
    ls = [(x["nome"], bool(x.get("padrao"))) for x in app.config_salva()["listas"]]
    check(ls == [("Semanal", False), ("Mensal", True)], f"{w}: com o campo fechado, a chave ligada vale ({ls})")


async def medidas(app, pg, w):
    """O celular mais estreito e o notebook: as seis escolhas com o Outro aberto, sem nada cortado."""
    pc = w >= 1000
    await pg.locator('#wish li[data-k="filtro de agua"] [data-comprei]').click()
    await pg.wait_for_selector("#repComprou:not([hidden])")
    for onde, ks in (("", ["repComprouOp"]), ("opcoes", ["opLojasCada", "opBenCada", "opCombCada"]), ("casa", ["raio", "estoque"])):
        if onde:
            await abrir_mais(pg, onde, computador=pc)
            await pg.wait_for_timeout(200)
        for k in ks:
            e, m = await pg.evaluate(ESCOLHA, k), await pg.evaluate(MEDIDAS, k)
            check(e["marca"] == ["Outro"] and e["n"] in ("40", "10", "100", "365", "104", "12,5"), f"{w} {k}: o guardado abre no Outro ({e['n']}, {e['un']})")
            check(m["alt"] == [50] and not m["cortado"] and max(m["sobra"]) <= 1 and set(m["vao"]) == {8} and sorted(m["letra"]) == ["14px", "16px"],
                  f"{w} {k}: até a borda do campo, 50 px, a letra inteira e do mesmo tamanho ({m})")
        n, fora = await pg.evaluate(VAOS)
        check(n >= (3 if onde else 2) and not fora, f"{w} {onde or 'agora'}: as {n} fileiras de escolhas até a borda, sem vão no fim ({fora})")
        await shot(pg, f"outro-{onde or 'agora'}-{w}")
        check(not await pg.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{w} {onde or 'agora'}: nada passa da largura")


async def main():
    with App(CASA, buscar=False) as app:
        async with async_playwright() as p:
            for w in (390, 1280):
                b, pg = await abre(app, p, w)
                await dura(app, pg, w)
                await janela_da_lista(app, pg, w)
                await opcoes(app, pg, w)
                await estoque(app, pg, w)
                await distancia(app, pg, w)
                check(not pg.erros, f"{w}: sem erros na página ({pg.erros})")
                await b.close()
            listas = [{"id": "sem", "nome": "Semanal", "padrao": True}, {"id": "men", "nome": "Mensal"}, {"id": "far", "nome": "Farmácia da Ana"}]
            for w in (320, 1000, 1600):  # com quatro botões nas Listas e seis combustíveis: no monitor, sobravam na última fileira
                b, pg = await abre(app, p, w, **{"raio_km": 12.5, "lojas_cada": 10, "ben_cada": 100, "comb_cada": 365, "cotidiano": {"estoque": "104semana"}, "listas": listas})
                await medidas(app, pg, w)
                check(not pg.erros, f"{w}: sem erros na página ({pg.erros})")
                await b.close()


asyncio.run(main())
resumo()
