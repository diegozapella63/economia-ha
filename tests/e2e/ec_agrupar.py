# EconomIA 1.56.0 (o dono: "do mesmo jeito que criamos esse agrupar por… a gente precisa adicionar ele em outros locais"; o
# modelo é o dos Consumíveis do InventarIA): Minha lista › Agrupar por Nenhum (a ordem de sempre), Onde comprar (o setor de
# cada item, com mais de um setor ligado) e Loja (onde está o preço escolhido; sem preço no fim), numa barra só, do mesmo
# tamanho; cada grupo com o ícone, o nome e quantos, que fecha pelo nome; o título fecha o bloco; o aparelho lembra.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo, shot

OFERTAS = {"versao": 2, "gerado_em": "2026-11-01T10:00:00-03:00",
           "categorias": [categoria("mercados", [("merc-giassi", "Giassi", 1.0), ("merc-fort", "Fort", 2.0)]),
                          categoria("farmacias", [("farm-sol", "Farmácia Sol", 1.5)])],
           "lista": [{"produto": "Arroz 5 kg", "precos": {"merc-giassi": 24.9, "merc-fort": 22.9}},
                     {"produto": "Café torrado em grãos", "precos": {"merc-giassi": 81.9, "merc-fort": 95.8}},
                     {"produto": "Feijão preto 1 kg", "precos": {"merc-fort": 8.9, "merc-giassi": 9.5}},
                     {"produto": "Protetor solar", "precos": {"farm-sol": 59.9}}]}

# 1.74.0: o cartão do alto da lista (#listaAlto) com a cara do cartão da lista (o .panel): o fundo, a borda e os cantos; a
# linha e as escolhas (aberto) dentro dele; do cartão ao ícone de 18 px, o respiro do .panel (no alto e do lado). 1.136.2: o
# .panel tem 18 px também no celular; ao lado, o ícone continua no respiro do .panel; no alto, os 4 px do cartão (50 px fechado,
# o pedido da 1.108.0) mais os 11 px da linha de 40 px
CARTAO = """() => { const c = document.getElementById('listaAlto'), s = getComputedStyle(c), p = getComputedStyle(document.querySelector('section[aria-labelledby="h-lista"]'));
  const r = c.getBoundingClientRect(), dentro = [...c.querySelectorAll('#listaAgruparL, .agrupar-seg')].every(e => { const b = e.getBoundingClientRect(); return b.top >= r.top && b.bottom <= r.bottom && b.left >= r.left && b.right <= r.right; });
  const ic = c.querySelector('.agrupar-l svg').getBoundingClientRect(), resp = parseFloat(p.paddingTop), bw = parseFloat(s.borderTopWidth);
  return {cara: s.backgroundColor === p.backgroundColor && s.borderTopWidth === p.borderTopWidth && s.borderTopStyle === p.borderTopStyle && s.borderTopColor === p.borderTopColor && s.borderTopLeftRadius === p.borderTopLeftRadius,
          dentro: dentro, respiro: Math.abs(ic.top - r.top - bw - parseFloat(s.paddingTop) - 11) < 1.5 && Math.abs(ic.left - r.left - bw - resp) < 1.5, alto: Math.round(r.height)}; }"""
GRUPOS = "() => [...document.querySelectorAll('#wish > li.wish-grp')].map(g => [g.querySelector('b').textContent, g.querySelector('.grp-n').textContent, [...g.querySelectorAll(':scope > .grp-itens > li .i-prod')].map(p => p.textContent)])"  # 1.88.0: os itens dentro do cartão do grupo


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"],
           "lista": [{"produto": "Arroz 5 kg"}, {"produto": "Café torrado em grãos", "escolha": {"rede": "merc-giassi", "q": None, "obs": ""}},
                     {"produto": "Feijão preto 1 kg"}, {"produto": "Protetor solar"}, {"produto": "Bolacha recheada"}]}
    with App(cfg, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            for w, escuro in ((390, True), (320, False)):
                b, pg = await pagina(p, w, 844, escuro=escuro, agrupar=None)
                await pg.goto(app.url)
                await pg.wait_for_timeout(1200)
                await pg.click('.tabbar [data-view="lista"]')
                await pg.wait_for_timeout(300)
                ops = [t.strip() for t in await pg.locator("#listaAgrupar .agrupar-seg button").all_inner_texts()]
                # 1.57.0 (PADROES.md): de início, a que mais ajuda (Onde comprar); o Nenhum por último
                check(ops == ["Onde comprar", "Loja", "Nenhum"], f"{w}: Onde comprar, Loja e Nenhum ({ops})")
                check(await pg.get_attribute('#listaAgrupar [data-agrupar="setor"]', "aria-pressed") == "true" and await pg.locator("#wish > li.wish-grp").count() >= 1, f"{w}: por Onde comprar de início")
                fs = await pg.evaluate("(() => { const e = document.querySelector('#listaAgrupar .agrupar-l'); const r = e.getBoundingClientRect(); return [getComputedStyle(e).fontSize, Math.round(r.height)]; })()")
                check(fs == ["15px", 40], f"{w}: a linha do Agrupar por, 15 px e 40 px ({fs})")
                # 1.74.0 (o dono: "colocar os filtros e o agrupar por dentro de algum card para ficar com as bordas padrões
                # dos apps"): num cartão com o fundo, a borda e os cantos dos cartões do app; as escolhas dentro dele
                cart = await pg.evaluate(CARTAO)
                check(cart["cara"] and cart["dentro"] and cart["respiro"], f"{w}: o Agrupar por num cartão do app, as escolhas dentro ({cart})")
                cx = await pg.evaluate("[...document.querySelectorAll('#listaAgrupar .agrupar-seg button')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.top)]; })")
                check(len({c[0] for c in cx}) == 1 and len({c[1] for c in cx}) == 1, f"{w}: numa linha, do mesmo tamanho ({cx})")
                # Onde comprar
                await pg.click('#listaAgrupar [data-agrupar="setor"]')
                await pg.wait_for_timeout(300)
                gs = await pg.evaluate(GRUPOS)
                check([g[0] for g in gs] == ["Mercado", "Farmácia", "Qualquer lugar"] and gs[1][2] == ["Protetor solar"] and gs[2][2] == ["Bolacha recheada"],
                      f"{w}: Onde comprar: Mercado, Farmácia e, sem setor, Qualquer lugar ({gs})")
                check(gs[0][1] == "3 itens" and gs[1][1] == "1 item", f"{w}: quantos no título")
                # Loja: a sua escolha vale (o café no Giassi); o mais cheio primeiro; sem preço no fim
                await pg.click('#listaAgrupar [data-agrupar="loja"]')
                await pg.wait_for_timeout(300)
                gs = await pg.evaluate(GRUPOS)
                check([g[0] for g in gs] == ["Fort", "Farmácia Sol", "Giassi", "Sem preço"] and sorted(gs[0][2]) == ["Arroz 5 kg", "Feijão preto 1 kg"] and gs[2][2] == ["Café torrado em grãos"],
                      f"{w}: Loja: a sua escolha vale, o mais cheio primeiro e sem preço no fim ({gs})")
                check(await pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{w}: nada passa da largura")
                # 1.88.0: cada grupo é um cartão, com o título dentro
                check(await pg.evaluate("(g => { const c = getComputedStyle(g); return c.borderTopStyle !== 'none' && parseFloat(c.borderTopLeftRadius) > 0 && !!g.querySelector(':scope > .grp-h') && !!g.querySelector(':scope > .grp-itens'); })(document.querySelector('#wish > li.wish-grp'))"),
                      f"{w}: cada grupo é um cartão, com o título e os itens dentro")
                await shot(pg, f"agrupar-loja-{w}")
                # um grupo fecha pelo nome
                await pg.locator("#wish > li.wish-grp .grp-h").first.click()
                await pg.wait_for_timeout(300)
                gs = await pg.evaluate(GRUPOS)
                check(gs[0][2] == [] and await pg.get_attribute("#wish > li.wish-grp:first-child .grp-h", "aria-expanded") == "false", f"{w}: o grupo fecha pelo nome")
                # o bloco fecha pelo título, com o escolhido ao lado; o aparelho lembra
                await pg.click("#listaAgruparL")
                await pg.wait_for_timeout(200)
                check(await pg.locator("#listaAgrupar .agrupar-seg").count() == 0 and (await pg.locator("#listaAgrupar .agrupar-val").inner_text()).strip() == "· Loja", f"{w}: fechado, o escolhido ao lado")
                cart = await pg.evaluate(CARTAO)
                check(cart["cara"] and cart["dentro"] and cart["respiro"], f"{w}: fechado, o cartão fica só com a linha ({cart})")
                await pg.reload()
                await pg.wait_for_timeout(1200)
                await pg.click('.tabbar [data-view="lista"]')
                await pg.wait_for_timeout(300)
                check(await pg.locator("#listaAgrupar.fechado").count() == 1 and (await pg.evaluate(GRUPOS))[0][2] == [], f"{w}: o aparelho lembra a escolha, o bloco e o grupo fechados")
                await pg.click("#listaAgruparL")
                # selecionando, o bloco sai e a lista não se agrupa
                await pg.click("#selBtn")
                await pg.wait_for_timeout(300)
                check(await pg.locator("#listaAgrupar").is_hidden() and await pg.locator("#listaAlto").is_hidden() and await pg.locator("#wish > li.wish-grp").count() == 0, f"{w}: selecionando, sem o Agrupar nem o cartão")
                await pg.go_back()
                await pg.wait_for_timeout(300)
                await pg.click('#listaAgrupar [data-agrupar="nenhum"]')
                await pg.wait_for_timeout(300)
                # 1.105.0 (o dono: "Abrir e fechar tudo deve sempre aparecer, mesmo quando marcado nenhum"): um cartão só, Itens
                gs = await pg.evaluate(GRUPOS)
                check(len(gs) == 1 and gs[0][0] == "Itens" and gs[0][1] == "5 itens" and await pg.locator("#wish li.item").count() == 5, f"{w}: de volta ao Nenhum, um cartão só ({gs})")
                check(await pg.locator("#listaDobrar:not([hidden])").count() == 1, f"{w}: no Nenhum, o Abrir tudo à vista")
                await pg.click("#listaDobrar")
                await pg.wait_for_timeout(300)
                check((await pg.evaluate(GRUPOS))[0][2] == [] and await pg.get_attribute("#wish > li.wish-grp .grp-h", "aria-expanded") == "false", f"{w}: o Fechar tudo fecha o Itens")
                await pg.click("#listaDobrar")
                await pg.wait_for_timeout(300)
                check(len((await pg.evaluate(GRUPOS))[0][2]) == 5, f"{w}: o Abrir tudo abre de novo")
                await b.close()
    resumo()


asyncio.run(main())
