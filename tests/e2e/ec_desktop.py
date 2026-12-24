# EconomIA 0.19.0: no computador (1280 px): a barra lateral (telas, itens acabando, Buscar ofertas com o andamento, as
# ofertas por tipo de loja), sem a barra de abas de baixo, as ações no alto (Ler com IA, Adicionar) e as colunas
# lado a lado (Ofertas e cupons, Configurações › Casa).
import asyncio
import threading
from datetime import datetime, timedelta, timezone

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, HAFalso, abrir_mais, categoria, check, espera, fecha_janela, pagina, resumo

HOJE = (datetime.now(timezone.utc) - timedelta(hours=3)).date()
D = lambda n: (HOJE + timedelta(days=n)).isoformat()  # noqa: E731
OF = lambda i, rede, prod, por, de: {"id": i, "rede": rede, "produto": prod, "preco_oferta": por, "preco_normal": de, "tipo": "promo", "tags": []}  # noqa: E731
OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "lista": [{"produto": "Leite integral", "precos": {"merc-giassi": 4.89, "merc-fort": 4.49}}],
           "categorias": [categoria("mercados", [("merc-giassi", "Giassi", 1.0), ("merc-fort", "Fort", 2.0)],
                                    ofertas=[OF("a", "merc-giassi", "Arroz 5 kg", 21.9, 27.9), OF("b", "merc-fort", "Feijão 1 kg", 6.9, 8.9)],
                                    cupons=[{"rede": "merc-giassi", "codigo": "GI10", "valor": 10, "beneficio": "R$ 10", "condicao": "", "valido_ate": D(5), "status": "confirmado"}]),
                          categoria("farmacias", [("farm-panvel", "Panvel", 1.0)], ofertas=[OF("c", "farm-panvel", "Dipirona 1 g", 8.9, 12.9)])]}


async def caixa(pg, sel):
    return await pg.locator(sel).bounding_box()


async def main():
    ha = HAFalso()
    solta = threading.Event()
    ha.responde_ia(("Pesquisar preços", "de supermercados, hipermercados"), lambda c: (solta.wait(30), {"lojas": []})[1])
    ha.responde_ia(("Pesquisar preços", "de farmácias e drogarias"), {"lojas": []})
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"], "opcoes": {"itens_sem_preco": False},
           "lista": [{"produto": "Leite integral", "compras": [D(-14), D(-7)]}, {"produto": "Café"}]}
    with App(cfg, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS), ha=ha) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, largura=1280, altura=900, toque=False)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            check(await pg.locator("#lado").is_visible() and await pg.locator("#views").is_hidden(), "barra lateral no lugar da barra de abas")
            nav = [t.strip() for t in await pg.locator("#lado .side-link span:not(.sl-num):not(.side-badge)").all_inner_texts()]
            # 1.134.0 (o dono: "e cade no economia o reposição direto no menu da direita na tela grande?"): a Reposição, antes do Mais
            check(nav == ["Agora", "Roteiro", "Ofertas", "Reposição", "Gráficos", "Relatório", "Mais"], f"as telas na barra lateral ({nav})")
            # 1.144.0 (o PADROES.md, «O número do Agora»): só o que espera uma ação (era o item da lista acabando ou, em cinza, o total)
            check(await pg.locator('#lado [data-lado="lista"] :is(.side-badge, .sl-num)').count() == 0, "nada para repor nem acabando: o Agora sem número")
            # 1.98.0 (o dono: "aqui deve estar os itens nas listas para comprar com a opção de procurar"): Para comprar
            itens = [await x.locator(".sl-nome").inner_text() for x in await pg.locator("#lado .side-item").all()]
            check(sorted(itens) == ["Café", "Leite integral"] and await pg.text_content("#lado .side-h small") == "2", f"os itens para comprar ({itens})")
            check(await pg.locator("#ladoBuscaIn").is_visible(), "o Procurar dos itens à vista")
            check(await pg.locator(".top-acts").is_visible() and await pg.locator(".cab-topo .mic-top.so-voz").is_hidden(), "as ações no alto")
            # 1.103.0 (o dono: "padronizar o Agora do economia com base no que já padronizamos nos outros apps"): o cupom à
            # esquerda e as Oportunidades à direita, no alto, num cartão que fecha
            rc, op = await caixa(pg, "#v-lista .recibo-wrap"), await caixa(pg, "#heroChips")
            check(op["x"] > rc["x"] + rc["width"] - 1 and abs(op["y"] - rc["y"]) < 2 and "dobra" in await pg.get_attribute("#heroChips", "class"),
                  f"o cupom e as Oportunidades lado a lado, no alto ({rc}, {op})")
            await pg.screenshot(path=SHOTS + "/ecdk-lista.png")
            # ofertas pela barra lateral, com as colunas lado a lado
            await pg.click('#lado [data-lado="ofertas"]')
            await pg.click('#cats [data-cat="farmacias"]')
            check(await pg.locator("#v-ofertas").is_visible() and await pg.get_attribute('#cats [data-cat="farmacias"]', "aria-selected") == "true", "a categoria abre em Ofertas")
            await pg.click('#cats [data-cat="mercados"]')
            a, c = await caixa(pg, 'section[aria-labelledby="h-ofertas"]'), await caixa(pg, 'section[aria-labelledby="h-cupons"]')
            r = await caixa(pg, "#resumo")
            # 1.106.0 (o dono: "coloca acima resumo e cupons ou do lado do outro e ofertas abaixo ocupando a largura inteira"): o
            # Resumo e os Cupons lado a lado, da mesma altura; as Ofertas embaixo, da borda do Resumo à dos Cupons
            check(abs(r["y"] - c["y"]) < 2 and abs(r["height"] - c["height"]) < 2 and c["x"] > r["x"] + r["width"] - 1 and abs(r["width"] - c["width"]) < 2
                  and a["y"] > r["y"] + r["height"] and abs(a["x"] - r["x"]) < 1 and abs((a["x"] + a["width"]) - (c["x"] + c["width"])) < 1,
                  f"o Resumo e os Cupons no alto, lado a lado, e as Ofertas embaixo na largura toda ({r}, {c}, {a})")
            # 1.106.0 (o dono: "tem diferença, o procurar, parece que os filtros"): a busca com o fundo cinza, não o da página
            fundo = await pg.evaluate("[getComputedStyle(document.getElementById('ofBusca')).backgroundColor, getComputedStyle(document.body).backgroundColor, getComputedStyle(document.getElementById('resumo')).backgroundColor]")
            check(fundo[0] not in (fundo[1], fundo[2]), f"o Procurar cinza, nem o fundo da página nem o do cartão ({fundo})")
            # 1.128.0: Procurar acima das abas de categoria, da mesma largura
            k, v = await caixa(pg, "#cats"), await caixa(pg, "#ofLinha")
            check(abs(k["width"] - v["width"]) < 2 and v["y"] + v["height"] <= k["y"] + 2, f"Procurar acima das abas, na largura toda ({v}, {k})")
            await pg.screenshot(path=SHOTS + "/ecdk-ofertas.png")
            # 1.74.0 (PADROES.md, Navegação › Mais; o dono: "se as opções aparecem na barra lateral na tela, não faz sentido
            # aparecer no mais"): o Mais não repete as telas da barra lateral (1.134.0: a Reposição sai do Mais no computador;
            # 1.135.0: os Gráficos e o Relatório também)
            await pg.click('#lado [data-lado="mais"]')
            mais = await pg.evaluate("[...document.querySelectorAll('#maisMenu .menu-row')].filter(r => r.offsetParent).map(r => r.querySelector('.mb b').textContent)")
            check(mais == ["Lojas", "Combustíveis", "Configurações", "Sobre"] and not set(mais) & set(nav + ["Buscar ofertas"]), f"o Mais sem as telas da barra lateral ({mais})")
            await abrir_mais(pg, "casa", computador=True)
            a, c = await caixa(pg, 'section[aria-labelledby="h-onde"]'), await caixa(pg, 'section[aria-labelledby="h-restr"]')
            check(abs(a["y"] - c["y"]) < 2 and c["x"] > a["x"], "Configurações › Casa em duas colunas")
            # 1.102.0 (o dono: "amei a ideia de duas colunas nas config. faz em TODOS os apps na config."; "deixar os cards
            # sempre alinhados igual fizemos no ronda… eles sempre 'encerram' junto"): as outras abas em linhas de dois: as
            # colunas, no máximo dois por linha, os dois de cada linha (abertos) terminando juntos e uma linha de dois
            mede = """(id) => { const g = document.getElementById(id), cs = [...g.children].filter(c => c.getClientRects().length)
                .map(c => ({r: c.getBoundingClientRect(), f: c.classList.contains('fechada')}));
              const xs = new Set(cs.map(c => Math.round(c.r.left))).size, ls = {};
              cs.forEach(c => (ls[Math.round(c.r.top)] = ls[Math.round(c.r.top)] || []).push(c));
              const ps = Object.values(ls).filter(l => l.length === 2);
              return [xs, Object.values(ls).every(l => l.length <= 2), ps.filter(l => !l[0].f && !l[1].f).every(l => Math.abs(l[0].r.bottom - l[1].r.bottom) <= 1), ps.length > 0]; }"""
            # no cartão de meia largura, nenhum botão passa da borda dele (o Criar backup, os Baixar)
            fora = """(id) => [...document.getElementById(id).children].flatMap(p => { const c = p.getBoundingClientRect();
              return [...p.querySelectorAll('.btn, .ghost.big, button.ghost')].filter(b => b.getClientRects().length).map(b => b.getBoundingClientRect())
                .filter(r => r.left < c.left - 1 || r.right > c.right + 1).map(() => p.id || p.className); })"""
            for aba in ("dados", "integracoes", "opcoes"):
                await pg.click("#aba-" + aba)
                await espera(pg, f"() => !document.getElementById('mp-{aba}').hidden")
                await pg.wait_for_timeout(400)
                r = await pg.evaluate(mede, "mp-" + aba)
                check(r == [2, True, True, True], f"Configurações › {aba} em linhas de dois, cada par terminando junto ({r})")
                saem = await pg.evaluate(fora, "mp-" + aba)
                check(not saem, f"Configurações › {aba}: os botões dentro do cartão ({saem})")
                await pg.screenshot(path=SHOTS + f"/ecd-config-{aba}.png", full_page=True)
            # ações do alto
            await pg.click('.top-acts [data-acao="adicionar"]')
            check(await pg.text_content("#jnTitTxt") == "Novo item" and await pg.evaluate("document.activeElement.id") == "novoItem", "Adicionar abre a janela Novo item, no campo do item (1.108.0)")
            await fecha_janela(pg)
            # 1.121.0 (o dono: "na verdade em todos os apps o botão de adicionar lá do topo não pode ficar sendo renomeado, deve
            # sempre se chamar Adicionar"): em cada tela com o botão do alto, o texto visível é só Adicionar; o aria-label diz a coisa
            TOPO = """() => { const b = document.getElementById('adicionarTop'); return [!!b.getClientRects().length, b.innerText.trim(), b.getAttribute('aria-label'), b.title]; }"""
            vistos = {}
            for tela in ("lista", "ofertas", "roteiro"):
                await pg.click(f'#lado [data-lado="{tela}"]')
                await pg.wait_for_timeout(300)
                vistos[tela] = await pg.evaluate(TOPO)
            await abrir_mais(pg, "reposicao", computador=True)
            await pg.wait_for_timeout(300)
            vistos["reposicao"] = await pg.evaluate(TOPO)
            com = {k: v for k, v in vistos.items() if v[0]}
            check(len(com) >= 2 and all(v[1] == "Adicionar" for v in com.values()), f"o botão do alto diz só Adicionar em todas as telas ({vistos})")
            check(vistos["lista"][2:] == ["Adicionar: novo item", "Novo item"] and vistos["reposicao"][1:] == ["Adicionar", "Adicionar: nova reposição", "Nova reposição"],
                  f"o aria-label e o title dizem a coisa ({vistos['lista']} {vistos['reposicao']})")
            await pg.click('#lado [data-lado="lista"]')
            await pg.wait_for_timeout(300)
            # 1.109.0 (o dono: "pode tirar o LER COM IA, já que no adicionar já tem a opção"): o alto sem o Ler com IA
            check(await pg.locator('.top-acts [data-acao="ler"]').count() == 0, "sem o Ler com IA no alto")
            # 1.98.0 (o dono: "botão buscar ofertas deixa lá em cima"): o Buscar ofertas no alto
            await pg.click('#buscarTop')
            await espera(pg, "() => /Buscando…/.test(document.getElementById('buscarTop').textContent)")
            check(await pg.is_disabled("#buscarTop"), "Buscando… no alto, desligado")
            # antes dos mercados, as etapas sem a IA (os mercados da região, os sites, o mapa): aqui podem passar dos 8 s
            await espera(pg, "() => /Buscando mercados/.test(document.getElementById('buscaMsg').textContent) && /1 de 2/.test(document.getElementById('buscaMsg').textContent)", 25000)
            check(True, "o andamento com a categoria e quantas faltam")
            await pg.screenshot(path=SHOTS + "/ecdk-buscando.png")
            solta.set()
            await espera(pg, "() => /Buscar ofertas/.test(document.getElementById('buscarTop').textContent)", 20000)
            check(not await pg.is_disabled("#buscarTop"), "terminou: Buscar ofertas de novo")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()

    # 1.144.0 (a revisão final): com as listas prontas, o cupom e o cartão Listas terminam juntos e as Oportunidades vêm embaixo, na
    # largura toda (antes, um buraco embaixo do cupom); a barra Para comprar com o preço que a lista mostra e a conta na hora
    of = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": OFERTAS["categorias"], "lista": [
        {"produto": "Lysoform", "precos": {"merc-giassi": 21.9, "merc-fort": 19.9}, "base": {"quantidade": 1, "unidade": "L"},
         "tamanhos": [{"rede": "merc-fort", "embalagem": "Galão 5 L", "quantidade": 5, "preco": 69.9}]},
        {"produto": "Café Sol 500 g", "precos": {"merc-giassi": 18.9, "merc-fort": 15.9}}]}
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "opcoes": {"listas": True},
           "listas": [{"id": "semana", "nome": "Compra semanal", "icone": "🛒", "padrao": True}, {"id": "mes", "nome": "Compra mensal"}, {"id": "feira", "nome": "Farmácia da Ana e do Beto"}],
           "lista": [{"produto": "Lysoform", "listas": ["semana"], "compras": [D(-60), D(-30)]}, {"produto": "Café Sol 500 g", "listas": ["semana"], "compras": [D(-20), D(-10)]}]}
    with App(cfg, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, of)) as app:
        async with async_playwright() as p:
            for largura in (1280, 1000):
                b, pg = await pagina(p, largura=largura, altura=900, toque=False, escuro=largura == 1000)
                await pg.goto(app.url)
                await pg.wait_for_timeout(1200)
                await espera(pg, "() => !document.getAnimations().some((a) => a.effect.target.classList.contains('recibo') && a.playState === 'running')")  # o cupom saindo da impressora
                m = await pg.evaluate("""() => { const R = (s) => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map(Math.round); };
                  return {cupom: R('.recibo-wrap'), papel: R('.recibo'), listas: R('#listasWrap'), opps: R('#heroChips'), linhas: [...document.querySelectorAll('#heroChips .opp')].map((e) => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top)]; }),
                    cortado: [...document.querySelectorAll('#heroChips .opp-txt > *')].filter((e) => e.scrollWidth > e.clientWidth + 1).map((e) => e.textContent),
                    altos: [...document.querySelectorAll('#listasBar .pick')].map((e) => Math.round(e.getBoundingClientRect().height)), topo: new Set([...document.querySelectorAll('.top-acts > *')].filter((e) => e.offsetParent).map((e) => Math.round(e.getBoundingClientRect().top))).size}; }""")
                c, li, op = m["cupom"], m["listas"], m["opps"]
                check(li[0] > c[2] and abs(c[1] - li[1]) <= 1 and abs(c[3] - li[3]) <= 1 and abs(m["papel"][3] - li[3]) <= 1, f"[{largura}] o cupom e o cartão Listas começam e terminam juntos ({m})")
                check(op[1] - li[3] == 18 and op[0] == c[0] and op[2] == li[2], f"[{largura}] as Oportunidades embaixo, na largura toda, a 18 px ({m})")
                check(len({x[0] for x in m["linhas"]}) == 2 and not m["cortado"], f"[{largura}] em duas colunas, com os nomes inteiros ({m['linhas']}, {m['cortado']})")
                check(set(m["altos"]) == {50} and m["topo"] == 1, f"[{largura}] os botões das listas com 50 px e os do alto numa linha só ({m['altos']}, {m['topo']})")
                await pg.screenshot(path=SHOTS + f"/ecdk-agora-listas-{largura}.png", full_page=True)
                lado = {await x.locator(".sl-nome").inner_text(): " ".join((await x.locator(".sl-num").inner_text()).split()) for x in await pg.locator("#lado .side-item").all()}
                lista = {await x.locator(".i-prod").inner_text(): " ".join((await x.inner_text()).split()) for x in await pg.locator("#wish li.item").all()}
                check(lado == {"Lysoform": "R$ 69,90", "Café Sol 500 g": "R$ 15,90"} and all(v in lista[k] for k, v in lado.items()), f"[{largura}] a barra com o preço da lista ({lado}, {lista})")
                # comprado, o item sai da barra na hora; o Desfazer põe de volta
                await pg.evaluate("() => { document.querySelector('#wish li.item .i-acoes-det').open = true; }")
                await pg.locator("#wish li.item [data-comprei]").first.click()
                await pg.wait_for_timeout(500)
                check(await pg.text_content("#lado .side-h small") == "1" and await pg.locator("#lado .side-item").count() == 1, f"[{largura}] comprado, sai da barra na hora")
                await pg.click("#toast #selDesfazer")
                await pg.wait_for_timeout(600)
                check(await pg.text_content("#lado .side-h small") == "2" and not app.config_salva()["listas"][0].get("comprados"), f"[{largura}] o Desfazer põe de volta")
                check(not pg.erros, f"[{largura}] sem erros na página {pg.erros}")
                await b.close()


asyncio.run(main())
resumo()
