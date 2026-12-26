# EconomIA 1.15.0: as listas prontas (Compra semanal, Compra mensal…), ligadas em Mais › Configurações › Opções › Listas
# (desligadas de começo). Uma barra no alto da Minha lista: cada lista (com quantos itens) e + Nova. A tela toda (os itens,
# o cupom de economia) segue a lista aberta, que fica guardada no aparelho; em cada item, o nome de cada lista põe ou tira o
# item dela; o item novo entra na lista aberta; numa lista, "tirar desta lista" não apaga o item. Renomear e Apagar lista.
# No Roteiro, quais listas entram.
# 1.17.0: sem "Todas": Nenhuma mostra só os itens que não estão em lista nenhuma; Mover itens passa os itens escolhidos de
# uma lista para outra (ou para Nenhuma); no Roteiro, cada lista e Nenhuma, ao menos uma. Lojas, itens e preços inventados.
# 1.26.0: a lista pronta é fixa: Comprei hoje marca o item (Comprados (n), no fim e recolhido, com Desmarcar) e o cupom e o
# Roteiro olham só para o que falta; Começar de novo desmarca tudo, sem tirar item nenhum. Cada lista pode ter um ícone (Editar).
# 1.27.0: todo item fica numa lista: Nenhuma só aparece enquanto tem item (para passar para uma lista com Mover itens), não é
# destino do Mover, e sem lista aberta nada entra (Crie uma lista / Abra uma lista); tirar da única lista leva ao histórico;
# os itens não têm mais os botões das listas.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, abrir_mais, adicionar, categoria, check, espera, fecha_janela, novo_item, pagina, resumo, shot

OFERTAS = {"versao": 2, "gerado_em": "2026-11-01T10:00:00-03:00",
           "categorias": [categoria("mercados", [("merc-giassi", "Giassi", 1.0), ("merc-fort", "Fort", 2.0)])],
           "lista": [{"produto": "Café torrado em grãos", "precos": {"merc-giassi": 81.9, "merc-fort": 95.8}},
                     {"produto": "Arroz 5 kg", "precos": {"merc-giassi": 24.9, "merc-fort": 22.9}},
                     {"produto": "Pão de forma", "precos": {"merc-giassi": 9.9, "merc-fort": 8.5}}]}


def limpo(s):
    return " ".join(s.replace("\xa0", " ").split())


def sem_id(app):
    return app.config_salva()["listas"][0]["id"]


async def nomes(pg):
    return [limpo(x) for x in await pg.locator("#wish li.item .i-prod").all_inner_texts()]


async def barra(pg):
    # o emoji da lista (1.144.0: no lugar do ícone), o nome e a contagem; a padrão, o padrao() confere à parte
    return [limpo(x) for x in await pg.evaluate("""() => [...document.querySelectorAll('#listasBar .pick')].map((b) => {
      const c = b.cloneNode(true); c.querySelectorAll('.pick-em').forEach((t) => t.append(' ')); return c.innerText; })""")]


async def padrao(pg):
    return [limpo(x) for x in await pg.evaluate("() => [...document.querySelectorAll('#listasBar .pick')].filter((b) => b.title === 'Lista padrão').map((b) => b.querySelector('span:not(.pick-em)').innerText)")]


async def abre(pg, nome):
    await pg.locator("#listasBar .pick", has_text=nome).click()
    await pg.wait_for_timeout(300)


def de(app, lid):
    return [i["produto"] for i in app.config_salva()["lista"] if lid in (i.get("listas") or [])]


async def nova(pg, nome):
    await pg.click('#listasBar [data-lnova]')
    await pg.fill("#listaNome", nome)
    await pg.click('#listaForm button.btn[type="submit"]')
    await pg.wait_for_timeout(400)


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"],
           "lista": [{"produto": "Café torrado em grãos"}, {"produto": "Arroz 5 kg"}, {"produto": "Pão de forma"}]}
    with App(cfg, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, abertos=True)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await pg.click('.tabbar [data-view="lista"]')
            await pg.wait_for_timeout(300)
            check(await pg.locator("#listasWrap").is_hidden() and await pg.locator("#wish .i-listas").count() == 0, "desligadas de começo: nada de listas")
            # ligar em Mais › Configurações › Opções
            await abrir_mais(pg, "opcoes")
            await pg.wait_for_timeout(300)
            check(not await pg.is_checked("#opListas"), "a opção começa desligada")
            await pg.locator('label[for="opListas"]').click()
            await pg.wait_for_timeout(400)
            check(app.config_salva().get("opcoes", {}).get("listas") is True, "ligada e guardada")
            await pg.click('.tabbar [data-view="lista"]')
            await pg.wait_for_timeout(300)
            # 1.132.0: ligar cria a lista Compras, que é a padrão
            check(await barra(pg) == ["Nenhuma 3", "Compras 0", "Nova lista"] and await padrao(pg) == ["Compras"],
                  f"a barra: Nenhuma (os de antes, sem Todas), a Compras padrão e Nova lista ({await barra(pg)}, {await padrao(pg)})")
            # 1.107.0 (o dono: "Botão nova deve estar alinhado com os outros botões"): os botões numa grade, do mesmo tamanho,
            # 50 px; o Nova lista é um deles, com o +. 1.126.0 (o dono: "Deixa o nova lista na cor normal"): de contorno, com a
            # borda e a cor de uma lista não marcada. 1.145.2 (o dono: "botões devem ocupar a largura inteira da tela"): o que sobra sozinho
            # na última linha ocupa a linha toda
            gr = await pg.evaluate("""() => { const bs = [...document.querySelectorAll('#listasBar .pick')].map((b) => b.getBoundingClientRect()), n = document.querySelector('#listasBar .lista-nova');
                // 1.136.0: a cor de uma lista não marcada é a secundária (a skill padroes-tela, Botão de escolha), e a borda de 1.5 px sai 1 px numa tela de densidade 1
                const cn = getComputedStyle(n), co = getComputedStyle([...document.querySelectorAll('#listasBar .pick:not(.lista-nova)')].find((b) => b.getAttribute('aria-pressed') !== 'true'));
                const u = bs[bs.length - 1], so = bs.filter((r) => Math.abs(r.top - u.top) < 2).length === 1, linha = Math.max(...bs.map((r) => r.right)) - Math.min(...bs.map((r) => r.left));
                return [new Set((so ? bs.slice(0, -1) : bs).map((r) => Math.round(r.width))).size, bs.every((r) => Math.round(r.height) === 50), !!n.querySelector('svg'), cn.backgroundColor, cn.borderTopStyle === 'solid' && ['1px', '1.5px'].includes(cn.borderTopWidth) && cn.borderTopColor === co.borderTopColor, cn.color === co.color || cn.color, !so || Math.abs(u.width - linha) < 1]; }""")
            check(gr[:4] == [1, True, True, "rgba(0, 0, 0, 0)"] and gr[4] and gr[5] is True and gr[6], f"a grade: do mesmo tamanho (o que sobra sozinho, na linha toda), 50 px, o Nova lista com o + e de contorno ({gr})")
            # 1.103.0 (o dono: "colocar a lista ao lado direito em card acima das oportunidades para escolher a lista"): o
            # cartão Listas, que fecha pelo título; no celular, antes do cupom
            ordem = await pg.evaluate("() => [...document.querySelector('#v-lista .hero').children].filter(e => !e.hidden).map(e => e.id || e.className)")
            check(ordem[:2] == ["listasWrap", "recibo-wrap"] and await pg.inner_text("#h-listas") == "Listas"
                  and "panel" in await pg.get_attribute("#listasWrap", "class"), f"o cartão Listas antes do cupom ({ordem})")
            check(await pg.locator("#listasExtra [data-lmover]").count() == 1, "em Nenhuma, o Mover itens passa para a Compras")
            # 1.108.0: o Adicionar é a janela Novo item (o + de baixo); 1.132.0: em Nenhuma, ela abre na lista padrão
            check(await pg.locator("#addArea").is_hidden() and await pg.locator(".panel #addArea, .panel #novoItem").count() == 0, "o cartão Itens da lista sem o Adicionar")
            await pg.click("#tabAdd")
            await pg.wait_for_timeout(300)
            check(await pg.locator("#janela").is_visible() and await pg.input_value("#novoLista") == "compras", "em Nenhuma, o Novo item abre na lista padrão")
            await fecha_janela(pg)
            await shot(pg, "listas-sem-lista")
            # a Compras vira a Compra semanal pelo Editar; aberta, vazia
            await abre(pg, "Compras")
            await pg.click('#listasExtra [data-lren]')
            await pg.fill("#listaNome", "Compra semanal")
            await pg.click('#listaForm button.btn[type="submit"]')
            await pg.wait_for_timeout(400)
            check(await barra(pg) == ["Nenhuma 3", "Compra semanal 0", "Nova lista"] and await padrao(pg) == ["Compra semanal"], f"renomeada e aberta, ainda a padrão ({await barra(pg)})")
            check(await pg.get_attribute('#listasBar [data-la]:not([data-la=""])', "aria-pressed") == "true", "a lista nova fica aberta")
            check((await pg.inner_text("#wish")).strip() == "Nada em Compra semanal. Adicione o que falta comprar.", f"vazia, sem o «aqui» ({await pg.inner_text('#wish')})")
            await novo_item(pg)
            check(await pg.input_value("#novoLista") == sem_id(app) and await pg.locator("#addLista").is_hidden(), "a janela abre na lista aberta (uma só: sem o campo Lista)")
            check(await pg.locator("#limpar").is_hidden(), "numa lista pronta, sem Limpar lista")
            # o item novo entra na lista aberta; um que está em Nenhuma também entra (e sai de Nenhuma)
            await adicionar(pg, "Leite integral")
            await pg.wait_for_timeout(300)
            check("Adicionado a Compra semanal" in await pg.text_content("#toast"), "o aviso diz a lista")
            await adicionar(pg, "Pão de forma")
            await pg.wait_for_timeout(400)
            check(sorted(await nomes(pg)) == ["Leite integral", "Pão de forma"], f"a semanal com o novo e o de Nenhuma ({await nomes(pg)})")
            sem = app.config_salva()["listas"][0]
            check(sem["nome"] == "Compra semanal" and de(app, sem["id"]) == ["Pão de forma", "Leite integral"], "guardado em cada item")
            check(await barra(pg) == ["Nenhuma 2", "Compra semanal 2", "Nova lista"], f"o pão saiu de Nenhuma ({await barra(pg)})")
            # o cupom de economia segue a lista aberta: só o pão (8,50 contra 9,90)
            eco = limpo(await pg.inner_text("#heroValor"))
            check(eco == "R$ 1,40", f"o cupom só com a semanal ({eco})")
            await shot(pg, "listas-semanal")
            # Nenhuma: só os que não estão em lista nenhuma; nada entra nela, e o Mover passa para uma lista
            await abre(pg, "Nenhuma")
            check(await nomes(pg) == ["Café torrado em grãos", "Arroz 5 kg"] and limpo(await pg.inner_text("#heroValor")) != "R$ 1,40", f"Nenhuma: os 2 sem lista ({await nomes(pg)})")
            await novo_item(pg)  # 1.108.0: em Nenhuma, nada entra: a janela abre na primeira lista
            check(await pg.input_value("#novoLista") == sem_id(app), "em Nenhuma, o Novo item abre numa lista")
            await fecha_janela(pg)
            check(await pg.locator("#wish .i-listas, #wish .lst-b").count() == 0, "os itens sem os botões das listas")
            await pg.click("#listasExtra [data-lmover]")
            await pg.wait_for_timeout(200)
            await pg.locator("#jnCorpo .lm-itens label", has_text="Café torrado").click()
            await pg.locator("#jnCorpo .lm-alvos button", has_text="Compra semanal").click()
            await pg.click("#jnCorpo [data-lmok]")
            await pg.wait_for_timeout(400)
            check(await barra(pg) == ["Nenhuma 1", "Compra semanal 3", "Nova lista"] and await nomes(pg) == ["Arroz 5 kg"], f"o café foi para a semanal ({await barra(pg)})")
            # numa lista, "tirar desta lista": sem outra lista, o item sai da lista e fica no histórico (nada vai para Nenhuma)
            await abre(pg, "Compra semanal")
            leite = pg.locator("#wish li.item", has_text="Leite integral")
            check((await leite.locator('[data-rm]').inner_text()).strip() == "Tirar desta lista", "o remover vira tirar desta lista")
            await leite.locator('[data-rm]').click()
            await pg.wait_for_timeout(300)
            c = app.config_salva()
            check("Leite integral" not in await nomes(pg) and await barra(pg) == ["Nenhuma 1", "Compra semanal 2", "Nova lista"]
                  and not any(i["produto"] == "Leite integral" for i in c["lista"]) and any(h["produto"] == "Leite integral" for h in c["historico"]),
                  f"saiu da lista e ficou no histórico ({await barra(pg)})")
            await adicionar(pg, "Leite integral")
            await pg.wait_for_timeout(300)
            check(await barra(pg) == ["Nenhuma 1", "Compra semanal 3", "Nova lista"], "de volta do histórico, na semanal")
            # a lista aberta fica guardada no aparelho
            await pg.reload()
            await pg.wait_for_timeout(1200)
            await pg.click('.tabbar [data-view="lista"]')
            await pg.wait_for_timeout(300)
            check(sorted(await nomes(pg)) == ["Café torrado em grãos", "Leite integral", "Pão de forma"], "depois de abrir de novo, continua na semanal")
            # o Roteiro escolhe a lista (1.23.0: uma só, como Paradas e O que comprar; 1.25.1: sem Todas): cada uma e Nenhuma
            await pg.click('.tabbar [data-view="roteiro"]')
            await pg.wait_for_timeout(300)
            rl = [limpo(x) for x in await pg.locator("#rotListas button").all_inner_texts()]
            check(rl == ["Compra semanal", "Nenhuma"], f"no Roteiro: as listas e Nenhuma, sem Todas ({rl})")
            check(await pg.locator('#rotListas [aria-pressed="true"]').all_inner_texts() == ["Compra semanal"], "de começo, a lista aberta na Minha lista")
            hs = await pg.evaluate("[...document.querySelectorAll('#rotListas button, #rotEscopo button')].map(b => b.offsetHeight)")
            check(len(set(hs)) == 1, f"do tamanho das outras escolhas ({hs})")
            await pg.click('#rotParadas [data-v="1"]')
            await pg.wait_for_timeout(300)
            so = limpo(await pg.locator("#rotRes .rot-total .por").inner_text())
            check(so == "R$ 91,80", f"só a semanal: o café e o pão no Giassi ({so})")
            await pg.click('#rotListas [data-rl="_nenhuma"]')
            await pg.wait_for_timeout(400)
            check(app.config_salva()["roteiro"]["listas"] == ["_nenhuma"], "Nenhuma: os itens sem lista, guardado no roteiro")
            check(await pg.locator('#rotListas [aria-pressed="true"]').all_inner_texts() == ["Nenhuma"], "uma escolha só")
            nenhuma = limpo(await pg.locator("#rotRes .rot-total .por").inner_text())
            check(nenhuma != so, f"Nenhuma: outro total ({nenhuma})")
            await pg.click(f'#rotListas [data-rl="{sem["id"]}"]')
            await pg.wait_for_timeout(300)
            check(app.config_salva()["roteiro"]["listas"] == [sem["id"]], "de volta à semanal")
            await shot(pg, "listas-roteiro")
            # Mover itens: da semanal para a mensal, só os marcados
            await pg.click('.tabbar [data-view="lista"]')
            await pg.wait_for_timeout(300)
            await nova(pg, "Compra mensal")
            men = app.config_salva()["listas"][1]
            await abre(pg, "Compra semanal")
            await pg.click("#listasExtra [data-lmover]")
            await pg.wait_for_timeout(300)
            alvos = [limpo(x) for x in await pg.locator("#jnCorpo .lm-alvos button").all_inner_texts()]
            check(alvos == ["Compra mensal"], f"Mover para: as outras listas, sem Nenhuma ({alvos})")
            check(await pg.locator("#jnCorpo [data-lmok]").is_disabled(), "sem item marcado, o Mover espera")
            await pg.locator("#jnCorpo .lm-itens label", has_text="Pão de forma").click()
            await pg.locator("#jnCorpo .lm-alvos button", has_text="Compra mensal").click()
            await pg.wait_for_timeout(200)
            check(await pg.inner_text("#jnCorpo [data-lmok]") == "Mover 1 item", "o botão diz quantos")
            # 1.107.0 (o dono: "Parece que tá tudo fora do padrão"): o Mover itens numa janela da família: o título com o
            # ícone, o Mover para e os Itens que fecham pelo título, e só o Mover verde na largura (sem o Cancelar)
            med = await pg.evaluate("""() => [document.getElementById('jnTitTxt').textContent, document.querySelectorAll('#jnIc svg').length,
                [...document.querySelectorAll('#jnCorpo .jn-campo.dobravel > .jn-tit')].map((t) => t.childNodes[1].textContent.trim()),
                [...document.querySelectorAll('#jnCorpo .lm-fim > *')].map(e => { const r = e.getBoundingClientRect(); return [e.textContent.trim(), Math.round(r.height)]; }),
                document.querySelectorAll('#jnCorpo [data-lx]').length]""")
            check(med == ["Mover itens", 1, ["Mover para", "Itens"], [["Mover 1 item", 50]], 0], f"a janela Mover itens, com os campos e só o Mover ({med})")
            await shot(pg, "listas-mover")
            await pg.click("#jnCorpo [data-lmok]")
            await pg.wait_for_timeout(400)
            check(de(app, sem["id"]) == ["Café torrado em grãos", "Leite integral"] and de(app, men["id"]) == ["Pão de forma"], "o pão foi para a mensal e saiu da semanal")
            check(await barra(pg) == ["Nenhuma 1", "Compra semanal 2", "Compra mensal 1", "Nova lista"] and sorted(await nomes(pg)) == ["Café torrado em grãos", "Leite integral"],
                  f"a barra conta ({await barra(pg)})")
            # 1.153.0: em 320 px, o Definir como padrão quebrava em três linhas e a fileira dele ficava mais alta: no máximo duas, com a
            # letra de sempre em todos
            await abre(pg, "Compra mensal")
            for larg in (320, 360, 390):
                await pg.set_viewport_size({"width": larg, "height": 844})
                await espera(pg, f"() => innerWidth === {larg}")
                ac = await pg.evaluate("""() => { semCorte.conferir(document); return [...document.querySelectorAll('#listasExtra .listas-acoes > *')].map((b) => {
                    const r = document.createRange(), ys = new Set(), q = b.getBoundingClientRect(); r.selectNodeContents(b.lastChild);
                    [...r.getClientRects()].forEach((x) => ys.add(Math.round(x.top)));
                    return [b.textContent.trim(), ys.size, Math.round(q.height), getComputedStyle(b).fontSize, b.querySelectorAll('svg').length, b.scrollWidth <= b.clientWidth]; }); }""")
                check([x[0] for x in ac] == ["Mandar a lista", "Mover itens", "Definir como padrão", "Editar", "Apagar lista"]
                      and max(x[1] for x in ac) <= 2 and all(x[2:] == [50, "15px", 1, True] for x in ac), f"{larg} px: as ações da lista em até duas linhas, do mesmo tamanho ({ac})")
                if larg == 320:
                    await shot(pg, "listas-acoes-320")
            # de Nenhuma, Marcar todos para a semanal: vazia, Nenhuma some e a semanal fica aberta
            await abre(pg, "Nenhuma")
            # 1.107.0 (o dono: "Se eu aperto em voltar aqui não deve sair do app e sim apertar o cancelar"): o Voltar do
            # celular no Mover itens faz o Cancelar, sem sair do app; o Mover pelo botão tira a entrada do histórico
            antes = await pg.evaluate("history.length")
            await pg.click("#listasExtra [data-lmover]")
            await espera(pg, "() => !!document.querySelector('#jnCorpo .lista-mover') && !!(history.state && history.state.janela)")
            await pg.go_back()
            await espera(pg, "() => document.getElementById('janela').hidden")
            check(await pg.locator("#listasBar").is_visible() and not await pg.evaluate("!!(history.state && history.state.janela)"),
                  "o Voltar fecha o Mover itens e fica no app")
            await pg.click("#listasExtra [data-lmover]")
            await pg.click("#jnCorpo [data-lmtodos]")
            await pg.locator("#jnCorpo .lm-alvos button", has_text="Compra semanal").click()
            await pg.wait_for_timeout(200)
            check(await pg.inner_text("#jnCorpo [data-lmok]") == "Mover 1 item", "Marcar todos")
            await pg.click("#jnCorpo [data-lmok]")
            await pg.wait_for_timeout(400)
            check(not await pg.evaluate("!!(history.state && history.state.janela)") and await pg.evaluate("history.length") >= antes and await pg.locator("#janela").is_hidden(),
                  "o Mover pelo botão fecha a janela e tira a entrada")
            check(sorted(de(app, sem["id"])) == ["Arroz 5 kg", "Café torrado em grãos", "Leite integral"] and await barra(pg) == ["Compra semanal 3", "Compra mensal 1", "Nova lista"],
                  f"Nenhuma ficou vazia e some ({await barra(pg)})")
            check(await pg.get_attribute('#listasBar [aria-pressed="true"]', "data-la") == sem["id"], "abre a primeira lista")
            await pg.click('.tabbar [data-view="roteiro"]')
            await pg.wait_for_timeout(300)
            rl = [limpo(x) for x in await pg.locator("#rotListas button").all_inner_texts()]
            check(rl == ["Compra semanal", "Compra mensal"], f"no Roteiro, sem Nenhuma vazia ({rl})")
            await pg.click('.tabbar [data-view="lista"]')
            await pg.wait_for_timeout(300)
            # 1.26.0: comprar na lista fixa: o item vai para Comprados (no fim, recolhido) e a análise olha só para o resto
            await abre(pg, "Compra semanal")
            check(await pg.locator("#listasExtra [data-lrecomecar]").count() == 0 and await pg.locator("#wishComprados details").count() == 0,
                  "nada comprado: sem Comprados nem Começar de novo")
            check(limpo(await pg.inner_text("#heroValor")) == "R$ 15,90", f"o cupom com o arroz e o café ({await pg.inner_text('#heroValor')})")
            await pg.locator("#wish li.item", has_text="Café torrado").locator("[data-comprei]").click()
            await pg.wait_for_timeout(400)
            semc = next(x for x in app.config_salva()["listas"] if x["id"] == sem["id"])
            check(len(semc.get("comprados") or []) == 1 and sorted(await nomes(pg)) == ["Arroz 5 kg", "Leite integral"], f"o café saiu do que falta ({await nomes(pg)})")
            check(await pg.inner_text("#wishComprados summary") == "Comprados (1)" and not await pg.locator("#wishComprados details").evaluate("d => d.open"),
                  "no fim, recolhido: Comprados (1)")
            check(any(i["produto"] == "Café torrado em grãos" and i.get("compras") for i in app.config_salva()["lista"]), "a data da compra fica no histórico")
            check(sorted(de(app, sem["id"])) == ["Arroz 5 kg", "Café torrado em grãos", "Leite integral"], "nenhum item sai da lista")
            check(limpo(await pg.inner_text("#heroValor")) == "R$ 2,00", f"o cupom sem o que já foi comprado ({await pg.inner_text('#heroValor')})")
            await pg.click('.tabbar [data-view="roteiro"]')
            await pg.wait_for_timeout(300)
            rt = await pg.inner_text("#rotRes")
            check("Arroz 5 kg" in rt and "Café torrado" not in rt, "o Roteiro sem o que já foi comprado")
            await pg.click('.tabbar [data-view="lista"]')
            await pg.wait_for_timeout(300)
            # Desmarcar volta para o que falta
            await pg.click("#wishComprados summary")
            await pg.locator("#wishComprados [data-descomprar]").click()
            await pg.wait_for_timeout(400)
            check(len(await nomes(pg)) == 3 and await pg.locator("#wishComprados details").count() == 0, "Desmarcar: de volta ao que falta")
            # tudo comprado; Começar de novo desmarca tudo
            for nome in ("Café torrado", "Arroz 5 kg", "Leite integral"):
                await pg.locator("#wish li.item", has_text=nome).locator("[data-comprei]").click()
                await pg.wait_for_timeout(300)
            check("Tudo comprado" in await pg.inner_text("#wish") and await pg.inner_text("#wishComprados summary") == "Comprados (3)", "tudo comprado")
            check(await pg.inner_text("#heroSub") == "Farmácias, mercados e pet shops perto de casa", f"1.153.0: nada a comprar, o cupom não manda buscar ({await pg.inner_text('#heroSub')})")
            check(await barra(pg) == ["Compra semanal 3", "Compra mensal 1", "Nova lista"], f"a lista continua com os 3 ({await barra(pg)})")
            await shot(pg, "listas-comprados")
            await pg.click("#listasExtra [data-lrecomecar]")
            await pg.wait_for_timeout(400)
            semc = next(x for x in app.config_salva()["listas"] if x["id"] == sem["id"])
            check(not semc.get("comprados") and len(await nomes(pg)) == 3 and await pg.locator("#listasExtra [data-lrecomecar]").count() == 0,
                  "Começar de novo: tudo para comprar de novo")
            # Editar (o nome e o ícone) e apagar
            await abre(pg, "Compra semanal")
            check(await pg.inner_text('#listasExtra [data-lren]') == "Editar", "Editar")
            await pg.click('#listasExtra [data-lren]')
            await pg.fill("#listaNome", "Semanal")
            ics = await pg.evaluate("[...document.querySelectorAll('#listaForm .lista-icones .pick')].map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.width), Math.round(r.height)]; })")
            check(len(ics) == 12 and len({t for t, _, _ in ics}) == 2 and len({(w, h) for _, w, h in ics}) == 1 and ics[0][2] == 50,
                  f"12 ícones, seis por linha, do mesmo tamanho ({ics})")
            await pg.click('#listaForm [data-lic="🥦"]')
            await pg.click('#listaForm [data-lic="🛒"]')
            check(await pg.input_value("#listaNome") == "Semanal" and await pg.locator('#listaForm [data-lic][aria-pressed="true"]').all_inner_texts() == ["🛒"],
                  "um ícone só, e o nome digitado fica")
            await pg.click('#listaForm [data-lic="🛒"]')
            check(await pg.locator('#listaForm [data-lic][aria-pressed="true"]').count() == 0, "tocar de novo tira o ícone")
            await pg.click('#listaForm [data-lic="🛒"]')
            med = await pg.evaluate("[...document.querySelectorAll('#listaForm .row-form > *')].map(e => { const r = e.getBoundingClientRect(); return [e.textContent.trim(), Math.round(r.height)]; })")
            check(med == [["Salvar", 50]] and await pg.inner_text("#jnTitTxt") == "Editar lista", f"a janela Editar lista, só o Salvar na largura, sem o Cancelar ({med})")
            await shot(pg, "listas-editar")
            await pg.click('#listaForm button.btn[type="submit"]')
            await pg.wait_for_timeout(300)
            check(await barra(pg) == ["🛒 Semanal 3", "Compra mensal 1", "Nova lista"], f"com o nome e o ícone novos ({await barra(pg)})")
            check(app.config_salva()["listas"][0].get("icone") == "🛒", "o ícone fica guardado na lista")
            # 1.144.0 (a revisão final): o emoji no lugar do ícone e a etiqueta Padrão fora do botão, que quebrava o nome em três
            # linhas; as ações da lista são botões com o ícone (eram palavras sublinhadas de 20 px), o Apagar lista por último, em
            # vermelho; o Limpar lista, no fim dos itens, também
            m = await pg.evaluate("""() => { const R = (e) => e.getBoundingClientRect(), bs = [...document.querySelectorAll('#listasBar .pick')], em = bs.find((b) => b.querySelector('.pick-em'));
              const ac = [...document.querySelectorAll('#listasExtra .listas-acoes > *')], verm = (b) => getComputedStyle(b).color === getComputedStyle(document.querySelector('#limparConf .btn.perigo')).color;
              return {altos: [...new Set(bs.map((b) => Math.round(R(b).height)))], icones: em.querySelectorAll('svg').length, etiqueta: bs.some((b) => /Padrão/.test(b.innerText)),
                acoes: ac.map((b) => b.textContent.trim()), botoes: ac.every((b) => b.tagName === 'BUTTON' && Math.round(R(b).height) === 50 && !!b.querySelector('svg')), verm: ac.map(verm)}; }""")
            check(m["altos"] == [50] and m["icones"] == 0 and not m["etiqueta"], f"as listas do mesmo tamanho, um ícone por botão, sem a etiqueta ({m})")
            check(m["botoes"] and m["acoes"] == ["Mandar a lista", "Mover itens", "Editar", "Apagar lista"] and m["verm"] == [False, False, False, True], f"as ações em botões, o Apagar lista por último, em vermelho ({m})")
            await pg.click('#listasExtra [data-ldel]')
            check("Os itens não são apagados" in await pg.inner_text("#jnCorpo") and await pg.inner_text("#jnTitTxt") == "Apagar lista", "Apagar pergunta antes, numa janela")
            await pg.click('#jnCorpo [data-lapagar]')
            await pg.wait_for_timeout(400)
            c = app.config_salva()
            # 1.132.0: apagada a padrão, a Compra mensal passa a ser a padrão e fica aberta
            check(await barra(pg) == ["Nenhuma 3", "Compra mensal 1", "Nova lista"] and await padrao(pg) == ["Compra mensal"] and [x["nome"] for x in c["listas"]] == ["Compra mensal"]
                  and c["listas"][0].get("padrao") is True and c["roteiro"]["listas"] == [] and "agora é a padrão" in await pg.text_content("#toast"),
                  f"apagada: a Compra mensal vira a padrão ({await barra(pg)}, {await padrao(pg)})")
            await abre(pg, "Nenhuma")
            check(len(await nomes(pg)) == 3, f"os itens dela vão para Nenhuma, para passar a outra lista ({await nomes(pg)})")
            await abre(pg, "Compra mensal")
            check(await pg.locator("#listasExtra [data-ldel]").count() == 0 and await pg.locator("#listasExtra [data-lren]").count() == 1, "a última lista não tem o Apagar lista")
            check(await pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "nada passa da largura")
            await b.close()
            b, pg = await pagina(p, 320, 700, escuro=False)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await pg.click('.tabbar [data-view="lista"]')
            await pg.click('#listasBar [data-lnova]')
            await pg.fill("#listaNome", "Compra mensal do mercado")
            await pg.click('#listaForm [data-lic="🧴"]')
            check(await pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "320 px: os ícones cabem")
            await shot(pg, "listas-nova-320")
            await pg.click('#listaForm button.btn[type="submit"]')
            await pg.wait_for_timeout(400)
            check("🧴 Compra mensal do mercado 0" in await barra(pg), f"criada com o ícone ({await barra(pg)})")
            await abre(pg, "Nenhuma")
            await pg.click("#listasExtra [data-lmover]")
            await pg.wait_for_timeout(300)
            check(await pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "320 px: a barra rola de lado, nada passa da largura")
            await shot(pg, "listas-320")
            await pg.go_back()
            await espera(pg, "() => document.getElementById('janela').hidden")
            # desligar esconde tudo, sem apagar
            await abrir_mais(pg, "opcoes")
            await pg.locator('label[for="opListas"]').click()
            await pg.wait_for_timeout(300)
            await pg.click('.tabbar [data-view="lista"]')
            await pg.wait_for_timeout(300)
            check(await pg.locator("#listasWrap").is_hidden() and len(await nomes(pg)) == 4 and len(app.config_salva()["listas"]) == 2,
                  "desligadas: a lista toda, e as listas continuam guardadas")
            await b.close()
    resumo()


asyncio.run(main())
