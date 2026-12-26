# EconomIA 1.153.0 (EC-R44): o preço que não veio na última busca diz o dia em que foi visto («visto em 21/12»), em letra pequena,
# em cada lugar que mostra o preço: o mais barato, as outras opções, os tamanhos, o à parte, a sua escolha, a lista resumida e o
# Roteiro; o da última busca não diz nada. Em Mais › Lojas, a que não responde há duas buscas ou mais: «Sem resposta desde
# 20/12», também o marketplace; a desmarcada e a que falhou uma vez só, não. 390 px escuro, 320 px claro e 1280 px claro.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, abrir_mais, categoria, check, espera, fecha_janela, pagina, resumo, shot

BUSCA = "2026-12-22T13:00:00+00:00"
D20, D21 = "2026-12-20T13:00:00+00:00", "2026-12-21T13:00:00+00:00"


def vistos(**em):
    return {{"solaris": "merc-solaris", "lume": "merc-lume", "aurora": "merc-aurora", "amazon": "onli-amazon"}[r]: {"em": x, "via": "site"} for r, x in em.items()}


OFERTAS = {"versao": 2, "gerado_em": BUSCA, "categorias": [
    categoria("mercados", [("merc-solaris", "Mercado Solaris", 0.8, {"endereco": "Rua das Flores, 10", "horario": "Aberto até 22:00"}), ("merc-lume", "Mercado Lume", 1.2, {"endereco": "Rua das Rosas, 20"}),
                           ("merc-aurora", "Mercado Aurora", 1.9, {"endereco": "Rua dos Lírios, 30"}), ("merc-brisa", "Mercado Brisa", 2.0)]),
    categoria("online", [("onli-amazon", "Amazon", None)])],
    "lista": [
        {"produto": "Café Solar 500 g", "base": {"quantidade": 0.5, "unidade": "kg"}, "precos": {"merc-solaris": 18.5, "merc-lume": 17.9, "onli-amazon": {"preco": 19.0, "frete": 5.0, "prazo_dias": 2}},
         "tamanhos": [{"rede": "merc-aurora", "quantidade": 0.25, "preco": 9.9}],
         "vistos": vistos(solaris=BUSCA, lume=D21, amazon=D20, aurora=D21)},
        {"produto": "Leite integral 1 L", "base": {"quantidade": 1, "unidade": "L"}, "precos": {"merc-solaris": 5.2, "merc-lume": 5.6}, "vistos": vistos(solaris=BUSCA, lume=BUSCA)},
        {"produto": "Sabão em pó Flor 1 kg", "precos": {"merc-solaris": 14.0, "merc-lume": 9.0, "merc-aurora": 15.0}, "a_parte": {"merc-lume": "tamanho"},
         "vistos": vistos(solaris=BUSCA, lume=D21, aurora=D20)}]}
LISTA = [{"produto": "Café Solar 500 g"}, {"produto": "Leite integral 1 L"}, {"produto": "Sabão em pó Flor 1 kg", "escolha": {"rede": "merc-aurora", "q": None, "obs": ""}}]


def muda(vezes, desde="2026-12-20"):
    return {"desde": desde, "vezes": vezes, "em": "2026-12-22"}


def antes(S):
    S.gravar_json(S.OFERTAS, OFERTAS)
    S.grava_segredos({"serpapi": {"key": "k"}, "shopee": {"app_id": "1", "secret": "s"}})  # o preço dos marketplaces vem pela API
    S.gravar_json(S.MUDAS_FILE, {"mercado lume": muda(3), "mercado aurora": muda(1), "mercado brisa": muda(4), "amazon": muda(2, "2026-12-19"), "shopee": muda(2)})


CARTAO = """(i) => { const li = document.querySelectorAll('#wish li.item')[i], t = (e) => e ? e.textContent.replace(/\\s+/g, ' ').trim() : null;
  const v = (q) => [...li.querySelectorAll(q)].map(t);
  return {melhor: v('.i-best .i-visto'), outras: v('.i-others li').map((x) => x), tamanhos: v('.tam-list li'), aparte: v('.i-aparte'), linha: v('.i-mini-v small')}; }"""
FORA = """(raiz) => { const W = innerWidth, ruins = [];
  for (const e of document.querySelectorAll(raiz + ' *')) { const r = e.getBoundingClientRect(); if (r.width && (r.right > W + 1 || r.left < -1)) ruins.push(e.className || e.tagName); }
  if (document.documentElement.scrollWidth > W) ruins.push('página ' + document.documentElement.scrollWidth);
  return ruins.slice(0, 4); }"""
LOJAS = """() => Object.fromEntries([...document.querySelectorAll('#lojasCats li.row')].map((l) => [l.querySelector('.r-name').textContent.trim(), [...l.querySelectorAll('.r-preco > *')].map((x) => x.textContent.trim())]))"""


async def vai(pg, tela, largura):
    await pg.click(f'.tabbar [data-view="{tela}"]' if largura < 1000 else f'#lado .side-nav [data-lado="{tela}"]')


async def uma_largura(app, p, largura, escuro):
    b, pg = await pagina(p, largura=largura, altura=844, escuro=escuro, toque=largura < 1000, abertos=True)
    await pg.goto(app.url)
    await espera(pg, "() => document.querySelectorAll('#wish li.item').length === 3")
    await pg.evaluate("() => document.querySelectorAll('#wish details.i-det').forEach((d) => { d.open = true; })")
    cafe = await pg.evaluate(CARTAO, 0)
    check(cafe["melhor"] == ["visto em 21/12"], f"{largura} px: o mais barato veio ontem, e diz ({cafe['melhor']})")
    check(any("Mercado Solaris" in x and "visto" not in x for x in cafe["outras"]) and any("Amazon" in x and "c/ frete" in x and "visto em 20/12" in x for x in cafe["outras"]),
          f"{largura} px: nas outras opções, só o que não veio na última ({cafe['outras']})")
    check(any("Mercado Aurora" in x and "visto em 21/12" in x for x in cafe["tamanhos"]) and any("Mercado Solaris" in x and "visto" not in x for x in cafe["tamanhos"]),
          f"{largura} px: no Comparar tamanhos, também a loja que só tem outro tamanho ({cafe['tamanhos']})")
    leite = await pg.evaluate(CARTAO, 1)
    check(not leite["melhor"] and not any("visto" in x for x in leite["outras"]), f"{largura} px: tudo da última busca: nada escrito ({leite})")
    sabao = await pg.evaluate(CARTAO, 2)
    check(sabao["melhor"] == ["visto em 20/12"] and any("visto em 21/12" in x for x in sabao["aparte"]), f"{largura} px: na sua escolha e no preço à parte ({sabao})")
    letra = await pg.evaluate("""() => { const e = document.querySelector('#wish .i-visto'), c = getComputedStyle(e), r = document.createElement('i'); r.style.color = 'var(--muted)'; e.append(r);
      const m = getComputedStyle(r).color; r.remove(); return [c.fontSize, c.fontWeight, c.color === m, c.whiteSpace]; }""")
    check(letra == ["12px", "400", True, "nowrap"], f"{largura} px: letra pequena e cinza, numa linha só ({letra})")
    check(await pg.evaluate(FORA, "#wish") == [], f"{largura} px: nada passa da tela na lista ({await pg.evaluate(FORA, '#wish')})")
    await pg.evaluate("() => { document.querySelectorAll('#wish details.i-acoes-det').forEach((d) => d.remove()); document.querySelector('#wish li.item').scrollIntoView({block: 'start'}); scrollBy(0, -130); }")
    await shot(pg, f"visto-lista-{largura}")
    return b, pg


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "online"], "lista": LISTA, "online": {"marketplaces": ["amazon", "mercadolivre", "shopee"]}, "lojas": {"ignorar": ["merc-brisa"]}, "usar_ia": False}
    with App(cfg, buscar=False, antes=antes) as app:
        async with async_playwright() as p:
            for largura, escuro in ((390, True), (320, False), (1280, False)):
                b, pg = await uma_largura(app, p, largura, escuro)
                # a lista resumida: a linha do item tem o preço, a loja e o dia
                await pg.click('#visLista [data-vis="resumida"]')
                await espera(pg, "() => document.querySelectorAll('#wish li.item.mini').length === 3")
                linhas = [(await pg.evaluate(CARTAO, i))["linha"] for i in range(3)]
                check([x[1:] for x in linhas] == [["visto em 21/12"], [], ["visto em 20/12"]], f"{largura} px: na resumida, o dia embaixo da loja ({linhas})")
                check(await pg.evaluate(FORA, "#wish") == [], f"{largura} px: nada passa da tela na resumida")
                await shot(pg, f"visto-resumida-{largura}")
                # marcando vários (Selecionar), a linha também diz o dia
                await pg.click("#selBtn")
                await espera(pg, "() => document.querySelectorAll('#wish li.item.sel').length === 3")
                marcar = await pg.evaluate("() => [...document.querySelectorAll('#wish li.item.sel')].map((l) => [...l.querySelectorAll('.i-mini-v .i-visto')].map((x) => x.textContent))")
                check(marcar == [["visto em 21/12"], [], ["visto em 20/12"]] and await pg.evaluate(FORA, "#wish") == [], f"{largura} px: no Selecionar, o dia embaixo da loja ({marcar})")
                await pg.click("#selFim")
                await espera(pg, "() => !document.querySelector('#wish li.item.sel')")
                await pg.click('#visLista [data-vis="completa"]')
                # o Roteiro
                await vai(pg, "roteiro", largura)
                await espera(pg, "() => document.querySelector('#rotRes .parada')")
                rot = await pg.evaluate("() => [...document.querySelectorAll('#rotRes .parada ul li')].map((l) => l.textContent.replace(/\\s+/g, ' ').trim())")
                check(any(x.startswith("Café Solar 500 g") and "visto em 21/12" in x for x in rot) and any(x.startswith("Leite") and "visto" not in x for x in rot), f"{largura} px: no Roteiro ({rot})")
                check(await pg.evaluate(FORA, "#rotRes") == [], f"{largura} px: nada passa da tela no Roteiro")
                await pg.evaluate("() => document.querySelector('#rotRes .paradas').scrollIntoView({block: 'center'})")
                await shot(pg, f"visto-roteiro-{largura}")
                # o Comprar agora de uma parada
                for loja, tem in (("merc-aurora", {"Sabão em pó Flor 1 kg": ["visto em 20/12"]}), ("merc-solaris", {"Leite integral 1 L": []}), ("merc-lume", {"Café Solar 500 g": ["visto em 21/12"]})):
                    if not await pg.locator(f'[data-comprar="{loja}"]').count():
                        continue
                    await pg.click(f'[data-comprar="{loja}"]')
                    await espera(pg, "() => document.querySelector('#cpLista .cp-l')")
                    ls = await pg.evaluate("() => Object.fromEntries([...document.querySelectorAll('#cpLista .cp-l')].map((l) => [l.querySelector('.cp-t b').textContent, [...l.querySelectorAll('.i-visto')].map((x) => x.textContent)]))")
                    check(all(ls.get(n) == d for n, d in tem.items()) and await pg.evaluate(FORA, "#janela .janela") == [], f"{largura} px: no Comprar agora de {loja}, o dia embaixo do nome ({ls})")
                    await shot(pg, f"visto-comprar-{loja}-{largura}")
                    await fecha_janela(pg)
                # os itens no Relatório: o mais barato de cada um (o do sabão veio na última busca)
                await abrir_mais(pg, "relatorio", largura >= 1000)
                if not await pg.is_checked("#relItens"):
                    await pg.locator("#relItens").evaluate("(x) => x.click()")
                await espera(pg, "() => document.querySelectorAll('#relCorpo .rel-lista li').length === 3")
                rel = await pg.evaluate("() => [...document.querySelectorAll('#relCorpo .rel-lista li')].map((l) => [...l.querySelectorAll('.i-visto')].map((x) => x.textContent))")
                check(sorted(map(tuple, rel)) == [(), (), ("visto em 21/12",)] and await pg.evaluate(FORA, "#relCorpo") == [], f"{largura} px: no Relatório, o dia embaixo da loja ({rel})")
                await pg.evaluate("() => document.querySelector('#relCorpo .rel-lista').scrollIntoView({block: 'center'})")
                await shot(pg, f"visto-relatorio-{largura}")
                # Mais › Lojas
                await abrir_mais(pg, "lojas", largura >= 1000)
                await espera(pg, "() => document.querySelectorAll('#lojasCats li.row').length > 2")
                ls = await pg.evaluate(LOJAS)
                check(ls["Mercado Lume"] == ["Sem resposta desde 20/12"], f"{largura} px: a loja que parou ({ls['Mercado Lume']})")
                check(not any("Sem resposta" in x for n in ("Mercado Solaris", "Mercado Aurora", "Mercado Brisa") for x in ls[n]), f"{largura} px: a que respondeu, a que falhou uma vez e a desmarcada, não ({ls})")
                cor = await pg.evaluate("() => { const c = document.querySelector('#lojasCats .r-preco .chip'); return c.className; }")
                check(cor == "chip warn", f"{largura} px: com a cor de aviso das outras ({cor})")
                check(await pg.evaluate(FORA, "#mp-lojas") == [], f"{largura} px: nada passa da tela nas Lojas ({await pg.evaluate(FORA, '#mp-lojas')})")
                await pg.evaluate("() => document.querySelector('#lojasCats .group').scrollIntoView({block: 'center'})")
                await shot(pg, f"visto-lojas-{largura}")
                await pg.click('#lojasAbas [data-loja-aba="online"]')
                ls = await pg.evaluate(LOJAS)
                check(ls["Amazon"] == ["Sem resposta desde 19/12"] and ls["Shopee"] == ["Sem resposta desde 20/12"], f"{largura} px: também o marketplace, achado ou não na última busca ({ls})")
                check(not any("Sem resposta" in x for x in ls["Mercado Livre"]), f"{largura} px: o que respondeu, não ({ls['Mercado Livre']})")
                check(not pg.erros, f"{largura} px: sem erro na página ({pg.erros[:2]})")
                await b.close()


asyncio.run(main())
resumo()
