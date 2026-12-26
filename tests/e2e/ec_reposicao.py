# EconomIA 1.46.0: Reposição. Mais › Reposição guarda o que se compra de tempos em tempos, cada item com o seu "A cada"
# (dias, semanas ou meses). Na hora, o item aparece no cartão Hora de repor, no alto da Minha lista, com Pôr na lista e
# Já tenho (os dois recomeçam a contagem). Em Opções › Reposição, as chaves Remédios do CronologIA e Consumíveis do
# InventarIA (desligadas de início) deixam escolher o item desses apps. Casa inventada; 390 px escuro, 320 px claro e o
# computador, sem nada passando da largura.
import asyncio
import datetime
import json
import os
import re
import zoneinfo

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_mais, check, espera, pagina, resumo
from test_reposicao import InventarioFalso

HOJE = datetime.datetime.now(zoneinfo.ZoneInfo("America/Sao_Paulo")).date()
dia = lambda n: (HOJE + datetime.timedelta(days=n)).isoformat()


def mais_meses(d, n):
    """O mesmo dia, n meses depois (ou o último dia desse mês), como a página."""
    m = d.month - 1 + n
    ano, mes = d.year + m // 12, m % 12 + 1
    fim = (datetime.date(ano + mes // 12, mes % 12 + 1, 1) - datetime.timedelta(days=1)).day
    return datetime.date(ano, mes, min(d.day, fim))


def config():
    return {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Leite integral"}],
            "reposicao": [{"id": "aaaa1", "nome": "Filtro de água", "cada": 6, "unidade": "mes", "desde": dia(-200)},
                          {"id": "bbbb2", "nome": "Leite integral", "cada": 1, "unidade": "semana", "desde": dia(-7)},
                          {"id": "cccc3", "nome": "Ração 15 kg", "cada": 30, "unidade": "dia", "desde": dia(-10)}]}


def casa(app, inv):
    """Os outros apps na pasta share da casa: o CronologIA com dois remédios e o InventarIA (de mentira) com dois consumíveis."""
    raiz = os.path.dirname(os.path.join(app.pasta, "share"))
    for nome, dado in (("cronologia", {"app": "CronologIA", "versao": "1.106.0", "remedios": [{"nome": "Vitamina D", "dose": "1 cápsula", "vezes": 1},
                                                                                           {"nome": "Antialérgico", "dose": "", "vezes": 2}]}),
                       ("inventario", {"url": inv.url, "chave": inv.chave})):
        os.makedirs(os.path.join(raiz, nome), exist_ok=True)
        with open(os.path.join(raiz, nome, "integracao.json"), "w", encoding="utf-8") as f:
            json.dump(dado, f)


async def tocar(pg, sel):
    loc = pg.locator(sel).first
    await loc.scroll_into_view_if_needed()
    bx = await loc.bounding_box()
    await pg.touchscreen.tap(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)
    await pg.wait_for_timeout(450)


LINHAS = "() => [...document.querySelectorAll('#repLista .hist-row')].map((l) => [l.querySelector('b').textContent, l.querySelector('small').textContent])"
VEZ = "() => [...document.querySelectorAll('#repAgoraLista .rep-vez')].map((l) => [l.querySelector('b').textContent, l.querySelector('small').textContent])"
FORA = "() => document.documentElement.scrollWidth - innerWidth"
JANELA = "() => !document.getElementById('janela').hidden && document.getElementById('jnCorpo').contains(document.getElementById('repForm'))"


async def nova(pg):
    """1.67.0: a Nova reposição abre o formulário na janela. 1.107.0 (o dono: "padronizar o botão novo lá embaixo e também lá
    em cima igual o resto dos apps"): o + do meio da barra no celular e o Adicionar do alto no computador. 1.109.0 (o dono:
    "deletar o nova reposição debaixo, já tem o de cima"): nem com a lista vazia há o botão do fim."""
    if await pg.locator('.top-acts [data-acao="adicionar"]').is_visible():
        await pg.click('.top-acts [data-acao="adicionar"]')
    else:
        await pg.click("#tabAdd")
    await espera(pg, JANELA)


async def fechada(pg):
    await espera(pg, "() => document.getElementById('janela').hidden && document.getElementById('repFormCasa').contains(document.getElementById('repForm'))")


async def aviso(pg, *tem):
    """O aviso na tela. Com as frases que ele traz, espera por elas até 8 s: o de antes fica até o servidor responder."""
    texto = ""
    for _ in range(32):
        await pg.wait_for_timeout(250)
        texto = (await pg.locator("#toast").inner_text()).strip()
        if all(t in texto for t in tem):
            break
    return texto


async def tudo(p, inv):
    """390 px, do começo ao fim."""
    with App(config(), buscar=False) as app:
        casa(app, inv)
        b, pg = await pagina(p)
        await pg.goto(app.url)
        await pg.wait_for_timeout(1200)
        # ---- a Minha lista: o cartão Hora de repor
        cartao = pg.locator("#repAgora")
        # 1.134.0: o cartão Para repor (até a 1.133.0, Hora de repor), com o quando em cada linha
        check(await cartao.is_visible() and (await pg.locator("#h-repagora").inner_text()).strip() == "Para repor"
              and await pg.locator("#h-repagora .h-ic svg").count() == 1, "o cartão Para repor na Minha lista, com o ícone")
        check((await pg.locator("#repAgoraN").inner_text()).strip().lower() == "2 itens", "a contagem: 2 itens")
        vez = await pg.evaluate(VEZ)
        venceu = mais_meses(HOJE - datetime.timedelta(days=200), 6).strftime("%d/%m")
        check(vez == [["Filtro de água", f"Venceu em {venceu}"], ["Leite integral", "Hora de repor"]], f"o vencido e o do dia, o mais atrasado primeiro; a ração, daqui a 20 dias, fica de fora ({vez})")
        # 1.133.0 (o PADROES.md, «O botão que põe também tira»): o que já está na lista tem o Tirar da lista, marcado
        lt = await pg.evaluate("() => { const b = document.querySelector('[data-rep-por=\"bbbb2\"]'); return [b.textContent.trim(), b.getAttribute('aria-pressed')]; }")
        check(lt == ["Tirar da lista", "true"] and await pg.locator("#repAgoraTodos").is_hidden(), f"o leite, já na lista: Tirar da lista; um só faltando, sem o Pôr todos ({lt})")
        ordem = await pg.evaluate("() => [...document.querySelectorAll('#v-lista > section')].filter((s) => s.getClientRects().length).map((s) => s.id || s.getAttribute('aria-labelledby') || s.className)")
        check(ordem.index("repAgora") < ordem.index("h-lista"), f"antes dos Itens da lista ({ordem})")
        bt = await pg.evaluate("() => [...document.querySelectorAll('#repAgoraLista .rep-vez:first-child button')].map((x) => { const r = x.getBoundingClientRect(); return [x.textContent.trim(), Math.round(r.width), Math.round(r.height), Math.round(r.top), !!x.querySelector('svg')]; })")
        check([x[0] for x in bt] == ["Pôr na lista", "Já tenho"] and abs(bt[0][1] - bt[1][1]) <= 1 and bt[0][2] == bt[1][2] == 50 and bt[0][3] == bt[1][3] and bt[0][4] and bt[1][4],
              f"Pôr na lista e Já tenho lado a lado, do mesmo tamanho, com 50 px e o ícone ({bt})")
        check(await pg.evaluate(FORA) <= 0, "nada passa da largura")
        await cartao.screenshot(path=f"{SHOTS}/ec-reposicao-agora-390.png")
        # Já tenho: sai do cartão e a contagem recomeça hoje
        await pg.click('[data-rep-tenho="bbbb2"]')
        check("em 7 dias" in await aviso(pg, "Leite integral", "em 7 dias"), f"Já tenho: o aviso diz quando volta ({await aviso(pg)})")
        await espera(pg, "() => document.querySelectorAll('#repAgoraLista .rep-vez').length === 1")
        check((await pg.locator("#repAgoraN").inner_text()).strip().lower() == "1 item", "ficou 1 item")
        await espera(pg, "() => true")
        await pg.wait_for_timeout(400)
        salvo = {r["id"]: r for r in app.config_salva()["reposicao"]}
        check(salvo["bbbb2"]["desde"] == dia(0) and salvo["aaaa1"]["desde"] == dia(-200), f"guardado: o tempo do leite conta de hoje ({salvo['bbbb2']})")
        # Pôr na lista: entra na lista, o cartão some
        await pg.click('[data-rep-por="aaaa1"]')
        check("entrou na lista" in await aviso(pg, "entrou na lista"), f"Pôr na lista: o aviso ({await aviso(pg)})")
        check(await cartao.is_hidden(), "nada mais na hora: o cartão some")
        await pg.wait_for_timeout(400)
        c = app.config_salva()
        check([i["produto"] for i in c["lista"]] == ["Leite integral", "Filtro de água"] and {r["id"]: r["desde"] for r in c["reposicao"]}["aaaa1"] == dia(0),
              f"o item entrou na lista e o tempo dele recomeçou ({[i['produto'] for i in c['lista']]})")
        check("Filtro de água" in await pg.locator("#wish").inner_text(), "e aparece nos Itens da lista")
        # ---- Mais › Reposição
        await pg.click('.tabbar [data-view="mais"]')
        linhas = await pg.evaluate("() => [...document.querySelectorAll('#maisMenu .menu-row')].map((r) => [r.dataset.mais, r.querySelector('.mb b').textContent, r.querySelector('.mb > span').textContent, !!r.querySelector('.h-ic svg')])")
        check(linhas[1] == ["reposicao", "Reposição", "O que comprar de novo de tempos em tempos.", True] and [x[0] for x in linhas] == ["lojas", "reposicao", "combustivel", "graficos", "relatorio", "config", "sobre"],
              f"Reposição no menu de Mais, depois de Lojas ({linhas})")
        await pg.click('#maisMenu [data-mais="reposicao"]')
        await espera(pg, "() => history.state && history.state.tela === 'reposicao'")
        check((await pg.locator("#screenTitle").inner_text()).strip() == "Reposição" and await pg.locator("#mp-reposicao").is_visible()
              and await pg.locator("#maisAbas").is_hidden(), "a tela Reposição, sem as abas de Configurações")
        # 1.67.0 (o PADROES.md): o título da tela com o ícone num quadrado de 44 px; o cabeçalho do cartão com 23 px, peso 700 e o quadrado de 38 px
        alto = await pg.evaluate("() => { const t = document.querySelector('#screenTitle .tela-ic'), h = document.querySelector('#repLista .rep-grp h2'), c = getComputedStyle(h); return [t ? Math.round(t.getBoundingClientRect().width) : 0, getComputedStyle(document.getElementById('screenTitle')).fontSize, c.fontSize, c.fontWeight, Math.round(h.querySelector('.h-ic').getBoundingClientRect().width)]; }")
        check(alto == [44, "34px", "23px", "700", 38], f"o título da tela e o cabeçalho no padrão da família ({alto})")
        # 1.98.0 (o dono: "criar o procurar, abrir e fechar, agrupar por para permitir agrupar as categorias dos itens adicionados
        # na reposição"): o Procurar e o Abrir tudo no alto, o Agrupar por (de início, Categoria) e cada grupo num cartão
        alto2 = await pg.evaluate("""() => { const l = document.getElementById('repLinha'), d = document.getElementById('repDobrar');
            return [!l.hidden, document.getElementById('repBusca').placeholder, !d.hidden && d.textContent.trim(), l.contains(d),
                    [...document.querySelectorAll('#repAgrupar [data-rep-agrupar]')].map((b) => [b.dataset.repAgrupar, b.getAttribute('aria-pressed')]),
                    [...document.querySelectorAll('#repLista .rep-grp')].map((g) => Number(g.querySelector('.sec-n').textContent)).reduce((a, b) => a + b, 0),
                    document.querySelectorAll('#repLista #repNova').length, document.getElementById('tabAdd').getAttribute('aria-label')]; }""")
        check(alto2 == [True, "Procurar", "Fechar tudo", True, [["categoria", "true"], ["quando", "false"], ["origem", "false"], ["nenhum", "false"]], 3, 0, "Adicionar: nova reposição"],
              f"o Procurar e o Fechar tudo na mesma linha, o Agrupar por na Categoria, os 3 itens nos grupos; sem a Nova reposição no fim, o + do meio é ela ({alto2})")
        # 1.107.0 (o dono: "Esse agrupar por com fonte menor está horrível, nem que separe em duas linhas"): no celular, as
        # quatro escolhas em duas linhas, com a letra de sempre (a do título do campo), o ícone e nada cortado
        ag = await pg.evaluate("""() => { const bs = [...document.querySelectorAll('#repAgrupar [data-rep-agrupar]')], tops = new Set(bs.map((b) => Math.round(b.getBoundingClientRect().top)));
            return [tops.size, bs.map((b) => getComputedStyle(b.querySelector('span')).fontSize), bs.every((b) => b.querySelector('svg') && getComputedStyle(b.querySelector('svg')).display !== 'none'),
                    bs.filter((b) => b.scrollWidth > b.clientWidth + 1).length, bs.every((b) => Math.round(b.getBoundingClientRect().height) >= 50)]; }""")
        check(ag[0] == 2 and len(set(ag[1])) == 1 and float(ag[1][0][:-2]) >= 14 and ag[2] and ag[3] == 0 and ag[4], f"o Agrupar por em duas linhas, a letra de 14 px, com o ícone, nada cortado, 50 px ({ag})")
        # 1.106.0 (o dono: "acho que a tela tá fora dos padrões… compara com os outros"): a linha como a dos postos (10 px em
        # cima e embaixo, a de baixo com 14 px) e o Procurar com o fundo cinza, não o da página
        lin = await pg.evaluate("""() => { const r = document.querySelector('#repLista .hist-row'), s = getComputedStyle(r), m = getComputedStyle(r.querySelector('.hist-add small'));
            const b = getComputedStyle(document.getElementById('repBusca')).backgroundColor, f = getComputedStyle(document.body).backgroundColor;
            return [s.paddingTop, s.paddingBottom, m.fontSize, b !== f]; }""")
        check(lin == ["10px", "10px", "14px", True], f"a linha da Reposição no padrão e o Procurar cinza ({lin})")
        await pg.fill("#repBusca", "leite")
        await espera(pg, "() => document.querySelectorAll('#repLista .hist-row').length === 1")
        check((await pg.evaluate(LINHAS))[0][0] == "Leite integral", "o Procurar deixa só o que casa")
        await pg.fill("#repBusca", "zzz")
        await espera(pg, "() => !document.getElementById('repNada').hidden")
        check(await pg.locator("#repLista .hist-row").count() == 0, "sem nada que case, o aviso")
        await pg.fill("#repBusca", "")
        await espera(pg, "() => document.querySelectorAll('#repLista .hist-row').length === 3")
        await pg.click('#repAgrupar [data-rep-agrupar="nenhum"]')
        await espera(pg, "() => document.querySelectorAll('#repLista .rep-grp').length === 1")
        check((await pg.locator("#repLista .rep-grp h2").inner_text()).replace("3", "").strip() == "Itens da reposição", "Nenhum: um cartão só, Itens da reposição")
        ls = await pg.evaluate(LINHAS)
        check(ls == [["Leite integral", "A cada 1 semana · em 7 dias"], ["Ração 15 kg", "A cada 30 dias · em 20 dias"], ["Filtro de água", "A cada 6 meses · em " + mais_meses(HOJE, 6).strftime("%d/%m")]],
              f"os itens, do que volta antes para o que volta depois ({ls})")
        # 1.107.0: com a lista, sem a Nova reposição no fim (o + do meio cria) e nenhum campo à vista
        nv = await pg.evaluate("""() => [document.querySelectorAll('#repNova').length, document.querySelectorAll('#mp-reposicao .field:not([type="search"])').length - document.querySelectorAll('#repFormCasa .field').length]""")
        check(nv == [0, 0], f"sem a Nova reposição no fim da lista; nenhum campo à vista ({nv})")
        await nova(pg)
        check((await pg.locator("#jnTitTxt").inner_text()).strip() == "Nova reposição" and await pg.locator("#jnIc svg").count() == 1, "a janela Nova reposição, com o ícone")
        check(await pg.locator("#repFonte").is_hidden(), "sem as chaves de Opções, nada de escolher de outro app")
        # 1.87.2: sem o Cancelar; 1.87.3 (o dono: "os botões verdes de gravar, devem mostrar Adicionar, se de fato estou
        # adicionando"): a nova com o Adicionar, com o ícone e 50 px
        bt = await pg.evaluate("() => { const x = document.getElementById('repSalvar'), r = x.getBoundingClientRect(); return [x.textContent.trim(), x.querySelectorAll('svg').length, Math.round(r.height), !!document.getElementById('repCancelar')]; }")
        check(bt == ["Adicionar", 1, 50, False], f"a Nova reposição com o Adicionar, um ícone e 50 px ({bt})")
        tit = await pg.evaluate("() => [...document.querySelectorAll('#repForm .jn-tit')].map((t) => { const c = getComputedStyle(t), i = t.querySelector('svg').getBoundingClientRect(); return [t.childNodes[1].textContent.trim(), c.fontSize, c.fontWeight, Math.round(i.width)]; })")
        check(tit == [["Item", "14px", "500", 18], ["A cada", "14px", "500", 18]], f"os títulos dos campos no padrão da família: 14 px, peso 500, o ícone de 18 px ({tit})")
        # o A cada fecha pelo título, com o escolhido ao lado; o Item (o nome) não fecha
        await pg.click("#repCadaTit")
        check(await pg.locator("#repCada").is_hidden() and (await pg.locator("#repCadaVal").inner_text()).strip() == "· 30 dias", "fechado, o A cada mostra «· 30 dias»")
        check("cada" in await pg.evaluate("localStorage.getItem('economia.campos')"), "o aparelho lembra")
        await pg.click("#repCadaTit")
        check(await pg.locator("#repCada").is_visible() and await pg.locator("#repCadaVal").is_hidden(), "aberto de novo")
        check(await pg.locator('#repForm label[for="repNome"] .seta').count() == 0, "o Item não fecha")
        await pg.screenshot(path=f"{SHOTS}/ec-reposicao-nova-390.png")
        # o Voltar do celular fecha a janela e fica na Reposição
        await pg.go_back()
        await fechada(pg)
        check(await pg.locator("#mp-reposicao").is_visible(), "o Voltar fecha a janela e fica na Reposição")
        await nova(pg)
        # o que não vale
        await pg.click("#repSalvar")
        check(await aviso(pg, "Escreva o item.") == "Escreva o item.", "sem nome: pede o item")
        await pg.fill("#repNome", "ração 15 KG")
        await pg.click("#repSalvar")
        check("já está na reposição" in await aviso(pg, "já está na reposição"), f"o mesmo item duas vezes: não ({await aviso(pg)})")
        await pg.fill("#repCada", "0")
        await pg.fill("#repNome", "Sabão em pó")
        await pg.click("#repSalvar")
        check(await aviso(pg, "A cada quanto? De 1 a 365.") == "A cada quanto? De 1 a 365.", "A cada 0: não")
        # um item digitado, a cada 2 semanas
        await pg.fill("#repCada", "2")
        check([t.strip() for t in await pg.locator("#repUnEsc button").all_inner_texts()] == ["Dias", "Semanas", "Meses"], "dias, semanas ou meses, em botões (1.144.0)")
        await tocar(pg, '#repUnEsc [data-v="semana"]')
        await pg.click("#repSalvar")
        check("em 14 dias" in await aviso(pg, "Sabão em pó", "em 14 dias"), f"adicionado: o aviso diz quando volta ({await aviso(pg)})")
        ls = await pg.evaluate(LINHAS)
        await fechada(pg)
        check(["Sabão em pó", "A cada 2 semanas · em 14 dias"] in ls and len(ls) == 4 and await pg.input_value("#repNome") == "" and await pg.input_value("#repCada") == "30",
              f"entrou na lista da tela, a janela fechou e o campo ficou limpo ({ls})")
        check(await pg.evaluate("() => !(history.state && history.state.janela)"), "sem a entrada da janela no histórico")
        await pg.wait_for_timeout(400)
        novo = [r for r in app.config_salva()["reposicao"] if r["nome"] == "Sabão em pó"][0]
        check((novo["cada"], novo["unidade"], novo["desde"], "origem" in novo) == (2, "semana", dia(0), False), f"guardado ({novo})")
        # 1.68.0 (o PADROES.md, «Mudanças sem salvar»): mudou e fechou sem salvar: a pergunta
        await nova(pg)
        await pg.click("#jnX")
        check(await pg.is_hidden("#janela"), "sem mudança, o X fecha direto")
        await nova(pg)
        await pg.fill("#repNome", "Detergente")
        await pg.click("#jnX")
        check(await pg.is_visible("#sairJn"), "mudou: o X pergunta Salvar as mudanças?")
        # o PADROES.md (o dono: "O voltar deve fechar a tela"): o Voltar com a pergunta aberta fecha a janela sem salvar
        await pg.go_back(); await pg.wait_for_timeout(300)
        check(await pg.is_hidden("#sairJn") and await pg.is_hidden("#janela") and not [r for r in app.config_salva()["reposicao"] if r["nome"] == "Detergente"],
              "o Voltar com a pergunta aberta fecha a janela sem salvar")
        await nova(pg)
        await pg.fill("#repNome", "Detergente")
        await pg.go_back(); await pg.wait_for_timeout(300)
        check(await pg.is_visible("#sairJn") and await pg.is_visible("#janela"), "o Voltar na janela com mudança pergunta, e a janela fica")
        await pg.click("#sairDescartar"); await pg.wait_for_timeout(300)
        check(await pg.is_hidden("#janela") and not [r for r in app.config_salva()["reposicao"] if r["nome"] == "Detergente"], "Descartar fecha sem salvar")
        # 1.105.0 (o dono: "Cadê os adicionar e abrir outra? Tem um monte de lugar faltando"): na nova, o Adicionar e abrir
        # outro à esquerda do Adicionar, do mesmo tamanho; grava e deixa a janela aberta, limpa, com o A cada de antes
        await nova(pg)
        bt = await pg.evaluate("""() => { const o = document.getElementById('repOutro'), a = document.getElementById('repSalvar'), ro = o.getBoundingClientRect(), ra = a.getBoundingClientRect();
          return [o.hidden, o.textContent.trim(), o.querySelectorAll('svg').length, Math.round(ro.width) === Math.round(ra.width), Math.round(ro.top) === Math.round(ra.top), ro.left < ra.left]; }""")
        check(bt == [False, "Adicionar e abrir outro", 1, True, True, True], f"o Adicionar e abrir outro, com o ícone, à esquerda do Adicionar ({bt})")
        await pg.fill("#repNome", "Esponja de aço")
        await pg.fill("#repCada", "3")
        await pg.click("#repOutro")
        check(await aviso(pg, "Adicionado. Pode adicionar o próximo.") == "Adicionado. Pode adicionar o próximo.", f"o aviso do próximo ({await aviso(pg)})")
        check(await pg.is_visible("#janela") and await pg.input_value("#repNome") == "" and await pg.input_value("#repCada") == "3", "a janela fica, sem o nome, com o A cada")
        await pg.wait_for_timeout(400)
        check([r for r in app.config_salva()["reposicao"] if r["nome"] == "Esponja de aço"], "guardada")
        await pg.click("#jnX")
        check(await pg.is_hidden("#janela"), "sem mudança depois, o X fecha direto")
        esp = [r for r in app.config_salva()["reposicao"] if r["nome"] == "Esponja de aço"][0]
        await pg.click(f'#repLista [data-rep="{esp["id"]}"]')
        await espera(pg, JANELA)
        check(await pg.locator("#repOutro").is_hidden(), "ao editar, sem o Adicionar e abrir outro")
        await pg.click("#repApagar")
        await fechada(pg)
        await pg.wait_for_timeout(400)
        # ---- Opções › Reposição: as chaves
        await abrir_mais(pg, "opcoes")
        await espera(pg, "() => document.getElementById('opRepCronSt').textContent !== ''")
        sec = pg.locator('section[aria-labelledby="h-oprep"]')
        await sec.scroll_into_view_if_needed()
        tit = await sec.evaluate("(s) => [...s.querySelectorAll('.set-t')].map((t) => [t.textContent.trim(), !!t.querySelector('svg')])")
        check(tit == [["Remédios do CronologIA", True], ["Consumíveis do InventarIA", True]] and (await pg.locator("#h-oprep").inner_text()).strip() == "Reposição",
              f"Opções › Reposição: as duas chaves, cada uma com o ícone ({tit})")
        check(not await pg.is_checked("#opRepCron") and not await pg.is_checked("#opRepInv")
              and [(await pg.locator(i).inner_text()).strip() for i in ("#opRepCronSt", "#opRepInvSt")] == ["Os remédios do CronologIA entram na escolha da Reposição.", "Os consumíveis do InventarIA entram na escolha da Reposição."], "desligadas de início: o que fazem")
        check(inv.pedidos == [], "desligado, o InventarIA nem é chamado")
        await pg.click("#opRepCron")
        await espera(pg, "() => document.getElementById('opRepCronSt').textContent === '2 remédios.'")
        check(await pg.get_attribute("#opRepCronSt", "class") == "ia-st ok" and await pg.get_attribute("#opRepInvSt", "class") == "ia-st", "Remédios do CronologIA ligado: 2 remédios., com o ponto aceso")
        await pg.click("#opRepInv")
        await espera(pg, "() => document.getElementById('opRepInvSt').textContent === '2 consumíveis.'")
        check(inv.pedidos and inv.pedidos[-1][1] == "Bearer " + inv.chave, "Consumíveis do InventarIA ligado: 2 consumíveis., pedidos com a chave")
        check(await pg.evaluate(FORA) <= 0, "Opções: nada passa da largura")
        await sec.screenshot(path=f"{SHOTS}/ec-reposicao-opcoes-390.png")
        check(app.config_salva()["repor"] == {"cronologia": True, "inventario": True, "memoria": False, "sair": False}, "as chaves ficam guardadas")
        # ---- 1.154.0: Opções › Lista de compras › Receitas do MemorIA
        lis = pg.locator("#opListaSec")
        check(not await pg.is_checked("#opReceitas") and await lis.locator(".set-t svg").count() == 1, "Receitas do MemorIA: desligada de início, com o ícone")
        await pg.click("#opReceitas")
        await espera(pg, "() => estado.repor.memoria === true") if await pg.evaluate("() => typeof estado !== 'undefined'") else await pg.wait_for_timeout(600)
        await pg.wait_for_timeout(500)
        check(app.config_salva()["repor"]["memoria"] is True, "Receitas do MemorIA ligada e guardada")
        await lis.scroll_into_view_if_needed()
        await lis.screenshot(path=f"{SHOTS}/ec-opcoes-receitas-390.png")
        # ---- escolher de outro app
        await abrir_mais(pg, "reposicao")
        await nova(pg)
        await espera(pg, "() => !document.getElementById('repFonte').hidden")
        await tocar(pg, "#repFonte")
        folha = pg.locator(".ss-wrap.in .ss-sheet")
        grupos = [(t or "").strip() for t in await folha.locator(".ss-group").all_text_contents()]
        ops = [t.strip() for t in await folha.locator(".ss-opt").all_inner_texts()]
        check(grupos == ["Remédios do CronologIA", "Consumíveis do InventarIA"]
              and ops == ["Escolher de outro app", "Vitamina D · 1 cápsula", "Antialérgico", "Pasta térmica · Informática", "Pilhas AA"], f"a janela do app, com os remédios e os consumíveis ({grupos} {ops})")
        await pg.screenshot(path=f"{SHOTS}/ec-reposicao-escolher-390.png")
        await tocar(pg, ".ss-opt >> nth=1")
        # 1.143.0 (o dono: "cada vez que eu inserir ali do escolher de outro app deve criar uma linha nova de item"): cada
        # escolhido vira uma linha em cima do campo; o repetido não; o X tira
        linhas = "() => [...document.querySelectorAll('#repVarios .rep-vario-n')].map((x) => x.textContent)"
        check(await pg.evaluate(linhas) == ["Vitamina D"] and await pg.input_value("#repNome") == "" and await pg.input_value("#repFonte") == "", "escolher cria a linha")
        await tocar(pg, "#repFonte")
        await tocar(pg, ".ss-opt >> nth=2")
        await tocar(pg, "#repFonte")
        await tocar(pg, ".ss-opt >> nth=1")
        check(await pg.evaluate(linhas) == ["Vitamina D", "Antialérgico"], "a segunda linha; a repetida não entra")
        alt = await pg.evaluate("() => [...document.querySelectorAll('#repVarios .rep-vario')].map((x) => Math.round(x.getBoundingClientRect().height))")
        check(alt == [50, 50], f"as linhas na altura dos campos ({alt})")
        await pg.screenshot(path=f"{SHOTS}/ec-reposicao-varios-390.png")
        await pg.click('#repVarios [data-rep-tira="1"]')
        check(await pg.evaluate(linhas) == ["Vitamina D"], "o X tira a linha")
        await pg.fill("#repCada", "2")
        await tocar(pg, '#repUnEsc [data-v="mes"]')
        await pg.click("#repSalvar")
        await fechada(pg)
        await pg.wait_for_timeout(300)
        vit = [r for r in app.config_salva()["reposicao"] if r["nome"] == "Vitamina D"][0]
        check((vit["cada"], vit["unidade"], vit.get("origem")) == (2, "mes", "cronologia"), f"guardado com o app de onde veio ({vit})")
        check(await pg.evaluate("() => [...document.querySelectorAll('#repLista .hist-row')].filter((l) => l.querySelector('.rep-de')).map((l) => l.querySelector('.rep-de').textContent)") == ["CronologIA"],
              "a linha diz de qual app é")
        # 1.108.0 (o dono: "Não faz sentido o editar com essa opção escolher outro app"): o Escolher de outro app só na Nova reposição
        await pg.locator("#repLista .hist-row", has_text="Vitamina D").locator("[data-rep]").click()
        await espera(pg, JANELA)
        check((await pg.locator("#jnTitTxt").inner_text()).strip() == "Editar reposição" and await pg.locator("#repFonte").is_hidden(), "o Editar reposição sem o Escolher de outro app")
        await pg.go_back()
        await fechada(pg)
        await nova(pg)
        check(await pg.locator("#repFonte").is_visible(), "a Nova reposição, com ele")
        await tocar(pg, "#repFonte")
        ops = [t.strip() for t in await pg.locator(".ss-wrap.in .ss-opt").all_inner_texts()]
        check("Vitamina D · 1 cápsula" not in ops and len(ops) == 4, f"o que já está na reposição sai da escolha ({ops})")
        await tocar(pg, ".ss-opt >> nth=3")
        check(await pg.evaluate(linhas) == ["Pilhas AA"], "um consumível do InventarIA")
        check((await pg.input_value("#repCada"), await pg.input_value("#repUn")) == ("6", "mes"), "1.46.3: o A cada já vem com a duração estimada do InventarIA (180 dias = 6 meses)")
        await pg.fill("#repNome", "Pilhas AAA")
        await pg.click("#repSalvar")
        await pg.wait_for_timeout(500)
        salvos = {r["nome"]: r for r in app.config_salva()["reposicao"]}
        pil = salvos["Pilhas AAA"]
        check("origem" not in pil and salvos["Pilhas AA"].get("origem") == "inventario", f"1.143.0: a linha e o escrito vão juntos; o escrito sem o app ({pil})")
        check((salvos["Pilhas AA"]["cada"], salvos["Pilhas AA"]["unidade"], pil["cada"], pil["unidade"]) == (6, "mes", 6, "mes"), "os dois com o mesmo A cada")
        # ---- editar e apagar
        await pg.click(f'#repLista [data-rep="{vit["id"]}"]')
        await espera(pg, JANELA)
        check(await pg.input_value("#repNome") == "Vitamina D" and await pg.input_value("#repCada") == "2" and await pg.input_value("#repUn") == "mes"
              and (await pg.locator("#jnTitTxt").inner_text()).strip() == "Editar reposição", "tocar no item abre a janela Editar reposição")
        check((await pg.locator("#repSalvar").inner_text()).strip() == "Salvar", "a que já existe com o Salvar (1.87.3)")
        await pg.click("#jnX")  # 1.87.2: sem o Cancelar, o X fecha
        await fechada(pg)
        check(await pg.input_value("#repNome") == "" and await pg.evaluate("() => !(history.state && history.state.janela)"), "o X fecha a janela, sem mudar nada")
        await pg.click(f'#repLista [data-rep="{vit["id"]}"]')
        await espera(pg, JANELA)
        await pg.fill("#repCada", "3")
        await pg.click("#repSalvar")
        await fechada(pg)
        await pg.wait_for_timeout(300)
        vit2 = [r for r in app.config_salva()["reposicao"] if r["nome"] == "Vitamina D"][0]
        check((vit2["id"], vit2["cada"], vit2["desde"], vit2.get("origem")) == (vit["id"], 3, vit["desde"], "cronologia"), f"editado: o mesmo item, a cada 3 meses, sem recomeçar o tempo ({vit2})")
        n = await pg.locator("#repLista .hist-row").count()
        # 1.98.0 (o dono: "excluir fora do padrão… igual dos outros apps que é dentro da tela"): o Apagar fica no Editar
        check(await pg.locator("[data-rep-rm]").count() == 0, "a linha não tem mais o X")
        await pg.click(f'#repLista [data-rep="{pil["id"]}"]')
        await espera(pg, JANELA)
        check(await pg.evaluate("(() => { const a = document.getElementById('repApagar'); return !a.hidden && a.classList.contains('perigo') && a.getAttribute('aria-label') === 'Apagar'; })()"), "o Apagar vermelho no Editar reposição")
        await pg.click("#repApagar")
        await fechada(pg)
        check("saiu da reposição" in await aviso(pg, "saiu da reposição") and await pg.locator("#repLista .hist-row").count() == n - 1, "Apagar tira da reposição")
        await pg.wait_for_timeout(400)
        check("Pilhas AAA" not in [r["nome"] for r in app.config_salva()["reposicao"]], "e do que está guardado")
        check(await pg.evaluate(FORA) <= 0, "Reposição: nada passa da largura")
        await pg.locator("#mp-reposicao").screenshot(path=f"{SHOTS}/ec-reposicao-390.png")
        # desligar a chave: a escolha some, os itens ficam
        await abrir_mais(pg, "opcoes")
        await pg.click("#opRepCron")
        await pg.click("#opRepInv")
        await espera(pg, "() => document.getElementById('opRepInvSt').textContent === 'Os consumíveis do InventarIA entram na escolha da Reposição.'")
        await abrir_mais(pg, "reposicao")
        await pg.wait_for_timeout(500)
        await nova(pg)
        check(await pg.locator("#repFonte").is_hidden() and "Vitamina D" in [x[0][:10] for x in await pg.evaluate(LINHAS)], "chaves desligadas: sem a escolha, e o item que veio de lá continua")
        await pg.click("#jnX")
        await fechada(pg)
        # o Voltar do celular volta ao menu
        await pg.go_back()
        await espera(pg, "() => !document.getElementById('maisMenu').hidden")
        check((await pg.locator("#screenTitle").inner_text()).strip() == "Mais", "o Voltar do celular volta ao menu de Mais")
        check(not pg.erros, f"sem erros na página {pg.erros}")
        await b.close()


async def outras(p, inv):
    """320 px claro e o computador: nada cortado nem fora da largura; sem os outros apps na casa, as chaves dizem."""
    for largura, escuro in ((320, False), (1280, True)):
        pc, tag = largura >= 1000, f"{largura} px"
        cfg = dict(config(), repor={"cronologia": True, "inventario": True})
        with App(cfg, buscar=False) as app:
            b, pg = await pagina(p, largura=largura, altura=900 if pc else 720, escuro=escuro, toque=not pc)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            check(await pg.locator("#repAgora").is_visible() and await pg.evaluate(FORA) <= 0, f"{tag}: o Hora de repor, sem passar da largura")
            cort = await pg.evaluate("() => [...document.querySelectorAll('#repAgora button')].filter((x) => x.scrollWidth > x.clientWidth + 1).map((x) => x.textContent)")
            bt = await pg.evaluate("() => [...document.querySelectorAll('#repAgoraLista .rep-vez:first-child button')].map((x) => { const r = x.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height), Math.round(r.top)]; })")
            check(cort == [] and abs(bt[0][0] - bt[1][0]) <= 1 and bt[0][1:] == bt[1][1:], f"{tag}: os botões inteiros, iguais e alinhados ({bt} {cort})")
            await pg.locator("#repAgora").screenshot(path=f"{SHOTS}/ec-reposicao-agora-{largura}.png")
            await abrir_mais(pg, "reposicao", pc)
            await pg.wait_for_timeout(500)
            check(len(await pg.evaluate(LINHAS)) == 3 and await pg.evaluate(FORA) <= 0, f"{tag}: a tela Reposição")
            nv = await pg.locator("#repNova").count()
            # 1.98.0 (o dono: "nova reposição deve sair daqui, já tem o adicionar lá em cima"); 1.107.0 (o dono: "padronizar o
            # botão novo lá embaixo e também lá em cima igual o resto dos apps"): sem o botão do fim; o Adicionar do alto (no
            # computador) e o + do meio da barra (no celular) são a Nova reposição
            if pc:
                alto = pg.locator('.top-acts [data-acao="adicionar"]')
                txt, lbl, tit = (await alto.inner_text()).strip(), await alto.get_attribute("aria-label"), await alto.get_attribute("title")
                check(nv == 0 and txt == "Adicionar" and lbl == "Adicionar: nova reposição" and tit == "Nova reposição",
                      f"{tag}: sem o botão do fim; o Adicionar do alto é a Nova reposição ({nv} {txt} {lbl} {tit})")
            else:
                lbl = await pg.get_attribute("#tabAdd", "aria-label")
                check(nv == 0 and lbl == "Adicionar: nova reposição" and await pg.locator("#tabAdd").is_visible(), f"{tag}: sem o botão do fim; o + do meio é a Nova reposição ({nv} {lbl})")
            await pg.locator("#mp-reposicao").screenshot(path=f"{SHOTS}/ec-reposicao-{largura}.png")
            await nova(pg)
            check(await pg.locator("#repFonte").is_hidden() and await pg.evaluate(FORA) <= 0, f"{tag}: sem os outros apps na casa, sem a escolha; a janela sem passar da largura")
            cab = await pg.evaluate("() => { const a = document.getElementById('repCada').getBoundingClientRect(), u = document.querySelector('#repUnEsc button').getBoundingClientRect(), n = document.getElementById('repNome').getBoundingClientRect(); return [Math.round(a.height), Math.round(u.height), Math.round(n.height), Math.round(a.top), Math.round(u.top), u.right <= n.right + 1]; }")
            # 1.144.0: a unidade em botões; no celular, embaixo do número (8 px), e no computador, na mesma linha
            check(cab[0] == cab[1] == cab[2] and cab[4] - cab[3] == (0 if largura >= 600 else 58) and cab[5], f"{tag}: o número e a unidade da altura do campo, na mesma linha no computador ({cab})")
            # 1.98.0 (o PADROES.md: o botão do pé na largura da janela, também no computador; o dono, com o print da janela
            # larga: o formulário preso em 560 px e o Adicionar com 280): o formulário e o Adicionar na largura da janela
            lg = await pg.evaluate("() => { const c = document.getElementById('jnCorpo').getBoundingClientRect(), f = document.getElementById('repForm').getBoundingClientRect(), s = document.getElementById('repSalvar').getBoundingClientRect(), o = document.getElementById('repOutro').getBoundingClientRect(); return [Math.round(c.width), Math.round(f.width), Math.round(s.right - o.left), Math.round(o.width - s.width)]; }")
            # 1.105.0: na nova, o Adicionar e abrir outro e o Adicionar dividem a largura, do mesmo tamanho
            check(lg[0] - lg[1] < 60 and abs(lg[1] - lg[2]) <= 1 and abs(lg[3]) <= 1, f"{tag}: o formulário, e o Adicionar e abrir outro com o Adicionar, na largura da janela ({lg})")
            await pg.screenshot(path=f"{SHOTS}/ec-reposicao-nova-{largura}.png")
            await pg.click("#jnX")
            await fechada(pg)
            await abrir_mais(pg, "opcoes", pc)
            await espera(pg, "() => document.getElementById('opRepCronSt').textContent !== ''")
            st = [(await pg.locator(i).inner_text()).strip() for i in ("#opRepCronSt", "#opRepInvSt")]
            check(st == ["O CronologIA não está neste Home Assistant.", "O InventarIA não está compartilhando: ligue em InventarIA › Opções."], f"{tag}: sem os apps na casa, as chaves dizem ({st})")
            # o CronologIA de antes da 1.106.0 e o InventarIA que não liga os consumíveis
            casa(app, inv)
            raiz = os.path.dirname(os.path.join(app.pasta, "share"))
            with open(os.path.join(raiz, "cronologia", "integracao.json"), "w", encoding="utf-8") as f:
                json.dump({"app": "CronologIA", "versao": "1.105.1"}, f)
            inv.resposta = (200, {"versao": "1.81.0", "ligado": False, "consumiveis": []})
            await abrir_mais(pg, "reposicao", pc)
            await abrir_mais(pg, "opcoes", pc)
            await espera(pg, "() => document.getElementById('opRepInvSt').textContent.indexOf('Ligue') === 0")
            st = [(await pg.locator(i).inner_text()).strip() for i in ("#opRepCronSt", "#opRepInvSt")]
            check(st == ["Atualize o CronologIA (1.106.0 ou mais novo).", "Ligue Usar consumíveis no InventarIA."], f"{tag}: o que falta no outro app ({st})")
            check(await pg.get_attribute("#opRepCronSt", "class") == "ia-st erro", f"{tag}: o que falta, em destaque")
            inv.resposta = None
            check(await pg.evaluate(FORA) <= 0, f"{tag}: Opções sem passar da largura")
            check(not pg.erros, f"{tag}: sem erros na página {pg.erros}")
            await b.close()


async def no_notebook(p):
    """1.144.0: em telas de 1000 a 1366 px, o Para repor em duas colunas escrevia o nome uma letra por linha, com os botões por
    cima. O nome fica inteiro, e os botões descem para baixo dele quando não cabem ao lado."""
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [], "reposicao": [
        {"id": "aaaa1", "nome": "Filtro de água da geladeira", "cada": 6, "unidade": "mes", "desde": dia(-200)},
        {"id": "bbbb2", "nome": "Ração para cachorro adulto 15 kg", "cada": 1, "unidade": "semana", "desde": dia(-7)},
        {"id": "cccc3", "nome": "Pilhas AA", "cada": 30, "unidade": "dia", "desde": dia(-31)}]}
    mede = """() => [...document.querySelectorAll('#repAgoraLista .rep-vez')].map((l) => { const q = l.getBoundingClientRect(), b = l.querySelector('b').getBoundingClientRect(),
      bt = [...l.querySelectorAll('.row-form > button')].map((x) => x.getBoundingClientRect());
      return {nome: Math.round(b.width), linhas: Math.round(b.height / 24), fora: bt.some((x) => x.right > q.right + 1 || x.left < q.left - 1), porCima: bt.some((x) => x.left < b.right && x.top < b.bottom && x.bottom > b.top), alt: bt.map((x) => Math.round(x.height)), lado: Math.round(q.left)}; })"""
    with App(cfg, buscar=False) as app:
        for largura in (1000, 1024, 1110, 1280, 1366, 1600):
            b, pg = await pagina(p, largura=largura, altura=900, toque=False)
            await pg.goto(app.url)
            await espera(pg, "() => document.querySelectorAll('#repAgoraLista .rep-vez').length === 3")
            m = await pg.evaluate(mede)
            check(all(x["linhas"] == 1 and x["nome"] >= 60 and not x["fora"] and not x["porCima"] and x["alt"] == [50, 50] for x in m), f"{largura} px: cada nome numa linha, com os botões inteiros ({m})")
            check(len({x["lado"] for x in m}) == 2, f"{largura} px: em duas colunas")
            await b.close()


async def exemplo(p):
    """Fora do add-on (a página sozinha, com o exemplo): a Reposição funciona, com uma casa inventada para escolher."""
    b, pg = await pagina(p)
    raiz = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    await pg.context.route(re.compile("^https?://"), lambda rota: rota.abort())  # 1.144.0: nada de fora (as letras do Google seguravam o carregar)
    await pg.goto("file://" + os.path.join(raiz, "economia", "pagina", "painel.html"))
    await pg.wait_for_timeout(3500)
    await abrir_mais(pg, "opcoes")
    await pg.click("#opRepCron")
    await abrir_mais(pg, "reposicao")
    await nova(pg)
    await espera(pg, "() => !document.getElementById('repFonte').hidden")
    await tocar(pg, "#repFonte")
    ops = [t.strip() for t in await pg.locator(".ss-wrap.in .ss-opt").all_inner_texts()]
    check(ops == ["Escolher de outro app", "Vitamina D · 1 cápsula", "Antialérgico · 1 comprimido"], f"no exemplo: os remédios de uma casa inventada ({ops})")
    await tocar(pg, ".ss-opt >> nth=2")
    await pg.click("#repSalvar")
    await fechada(pg)
    check([x[0] for x in await pg.evaluate(LINHAS)] == ["AntialérgicoCronologIA"], f"no exemplo: o item entra ({await pg.evaluate(LINHAS)})")
    check(not pg.erros, f"no exemplo: sem erros na página {pg.erros}")
    await b.close()


async def main():
    inv = InventarioFalso()
    try:
        async with async_playwright() as p:
            await tudo(p, inv)
            await outras(p, inv)
            await no_notebook(p)
            await exemplo(p)
    finally:
        inv.fecha()


asyncio.run(main())
resumo()
