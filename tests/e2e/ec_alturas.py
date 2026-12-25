# EconomIA 1.11.0: uma altura só, a mesma em todos os apps da família (50 px): botões, campos, caixas de seleção, botões
# de escolha (as abas de Configurações, o Tema) e as escolhas em botões na Minha lista, em Casa, em Lojas e nas quatro
# abas de Configurações (e no Roteiro), no celular (390 e 320 px) e no computador. Ficam de fora os botões só com ícone, os botões pequenos das linhas da lista (Comprei hoje, remover), a linha da contagem (1.67.5), os preços das lojas, os interruptores e as cores.
# 1.144.0 (a revisão final): e um desenho só para o botão de ação (a borda de 1,5 px, os cantos de 12, o ícone de 18 a 9 px do
# texto), nenhuma letra fora da tabela da família, e o toque de 40 px ou mais nos botões só com ícone do cartão do item.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, abrir_mais, categoria, check, pagina, resumo, shot

H = 50
CONTROLES = ".btn, .ghost.big, input.field, select.field, .seg:not(.escolhas), .seg.escolhas > button, .pick, .mais-abas"  # 1.144.0: as escolhas, botão por botão (em 320 px são duas linhas)
# 1.67.5 (o PADROES.md, «a linha da contagem»): na linha da contagem da Minha lista (.lista-barra), o modo de ver, o Comparar e
# o Selecionar ficam sem caixa, na cor do app, como o Selecionar dos outros apps: fora da conta dos 50 px
MEDIR = """(sel) => [...document.querySelectorAll(sel)].filter(e => e.offsetParent && e.getBoundingClientRect().width > 4 && !e.closest('.tabbar, #lado, .lista-barra'))
  .map(e => [e.offsetHeight, (e.className || e.tagName) + ' ' + (e.textContent || e.placeholder || '').replace(/\\s+/g, ' ').trim().slice(0, 30)])"""
OFERTAS = {"versao": 2, "gerado_em": "2026-11-01T10:00:00-03:00", "categorias": [categoria("mercados", [("merc-giassi", "Giassi", 1.0), ("merc-fort", "Fort", 2.0)])],
           "lista": [{"produto": "Arroz 5 kg", "precos": {"merc-giassi": 24.9, "merc-fort": 22.9}}]}


# 1.36.0: e nenhum texto cortado nos botões das linhas (o cartão do item, as lojas e as ofertas)
CORTADOS = """() => {
  const ctx = document.createElement('canvas').getContext('2d');
  const botoes = [...document.querySelectorAll('.i-botoes > button, .loja-botoes > button, .d-acts > .d-btn')].filter(e => e.offsetParent && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1))
    .map(e => e.textContent.replace(/\\s+/g, ' ').trim());
  // 1.36.1: a caixa de seleção fechada também (o Setor automático saía Setor auto...): a opção mais longa cabe
  const caixas = [...document.querySelectorAll('.i-botoes > select')].filter(e => e.offsetParent).flatMap(e => {
    const cs = getComputedStyle(e); ctx.font = cs.font;
    const livre = e.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    return [...e.options].filter(o => ctx.measureText(o.text).width > livre + 1).map(o => o.text);
  });
  return botoes.concat(caixas);
}"""


# o zoom de 2: sem ele, o Chrome do teste diz 1px para a borda de 1.5
DESENHO = """() => { const s = {}, z = document.documentElement.style; z.zoom = 2; [...document.querySelectorAll('.btn, .ghost.big')].filter((e) => e.offsetParent && !e.closest('.lista-barra, .top-acts, .tabbar, #lado')).forEach((e) => {
  const c = getComputedStyle(e), i = [...e.children].find((x) => x.tagName === 'svg' && x.getClientRects().length);
  s[[c.borderTopWidth, c.borderTopLeftRadius, i ? c.columnGap + ' ' + getComputedStyle(i).width : ''].join(' ').trim()] = e.textContent.replace(/\\s+/g, ' ').trim().slice(0, 30); }); z.zoom = ''; return s; }"""
LETRAS = """() => { const t = [34, 23, 22, 20, 17, 16, 15, 14, 13.5, 13, 12], fora = {}, w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
  while ((n = w.nextNode())) { const e = n.parentElement; if (!n.nodeValue.trim() || !e.offsetParent || e.closest('.recibo, .brand, .side-brand, [style*="font-size"]')) continue;
    const f = parseFloat(getComputedStyle(e).fontSize); if (!t.includes(f)) fora[f] = (e.className || e.tagName) + ': ' + n.nodeValue.trim().slice(0, 24); }
  return fora; }"""
# onde um toque a d px do meio do botão, para cima e para baixo, ainda é do botão
TOQUE = """([sel, d]) => { const e = [...document.querySelectorAll(sel)].find((x) => x.offsetParent); if (!e) return null; e.scrollIntoView({block: 'center'});
  const r = e.getBoundingClientRect(), x = (r.left + r.right) / 2, y = (r.top + r.bottom) / 2, em = (a, b) => { const p = document.elementFromPoint(a, b); return !!p && e.contains(p); };
  return [Math.round(r.width), Math.round(r.height), em(x, y - d), em(x, y + d)]; }"""


async def conferir(pg, onde):
    des = await pg.evaluate(DESENHO)
    check(set(des) <= {"1.5px 12px 9px 18px", "1.5px 12px"}, f"{onde}: um desenho só para o botão de ação ({des})")
    letras = await pg.evaluate(LETRAS)
    check(not letras, f"{onde}: nenhuma letra fora da tabela ({letras})")
    hs = await pg.evaluate(MEDIR, CONTROLES)
    fora = [x for x in hs if x[0] != H]
    check(hs and not fora, f"{onde}: {len(hs)} controles, todos com {H} px {fora[:4]}")
    cortados = await pg.evaluate(CORTADOS)
    check(not cortados, f"{onde}: nenhum botão com o texto cortado {cortados[:4]}")


# 1.134.0 (o dono: "botoes fora do padrão com esppamento desnecessário"): as Ações do item, na largura do cartão: duas colunas
# iguais em todas as linhas, o botão sozinho na largura toda e 8 px entre tudo (antes, o .i-tam encolhia cada grade). 1.144.0: no
# meio delas, o Onde comprar em botões, com o título e 18 px em cima e embaixo
ACOES = """async () => {
  const d = document.querySelector('#v-lista details.i-acoes-det'); if (!d) return null;
  d.open = true; await new Promise((r) => setTimeout(r, 150));
  const dd = document.querySelector('#v-lista details.i-acoes-det'), t = dd.querySelector('.i-tam').getBoundingClientRect();
  return [Math.round(t.width), [...dd.querySelectorAll('.i-actions > *, .i-botoes > *')].filter((e) => e.offsetParent).map((e) => {
    const r = e.getBoundingClientRect(); return [Math.round(r.left - t.left), Math.round(t.right - r.right), Math.round(r.top), Math.round(r.bottom), Math.round(r.width)]; }),
    (() => { const o = dd.querySelector('.i-onde'); if (!o) return null; const r = o.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom)]; })()];
}"""


def acoes_ok(m):
    """Linhas de 1 ou 2 botões, da borda à borda do cartão, as colunas iguais, 8 px entre os do par e entre as linhas (18 até
    o Onde comprar, em cima e embaixo dele)."""
    if not m or len(m[1]) < 3:
        return False
    w, linhas = m[0], {}
    for c in m[1]:
        linhas.setdefault(c[2], []).append(c)
    ls = [linhas[k] for k in sorted(linhas)]
    pares = [l for l in ls if len(l) == 2]
    col = pares[0][0][4] if pares else 0
    return (all(l[0][0] == 0 and l[-1][1] == 0 and len(l) <= 2 for l in ls)
            and all(abs(x[4] - col) <= 1 and l[1][0] - (l[0][0] + l[0][4]) == 8 for l in pares for x in l)
            and all(l[0][4] == w for l in ls if len(l) == 1)
            and all(b[0][2] - a[0][3] == 8 if not m[2] or not a[0][3] < m[2][0] < b[0][2] else (m[2][0] - a[0][3], b[0][2] - m[2][1]) == (18, 18)
                    for a, b in zip(ls, ls[1:])))


# "Igualar nos 8": o cartão com 20 px de canto; o botão, a escolha e o campo com 12; a chave de ligar 50×30, com a bolinha
# branca de 24, no claro e no escuro
CANTOS = """() => { const um = (s) => [...document.querySelectorAll(s)].filter((e) => e.checkVisibility());
  const r = (s) => um(s).map((e) => getComputedStyle(e).borderTopLeftRadius);
  return [r('.panel, .menu-list, .opps, .alto-lista'), r('.btn, .ghost.big'), r('.seg button, .pick'), r('input.field, select.field'),
    um('input.switch').map((s) => { const c = getComputedStyle(s, '::after'); return [s.offsetWidth, s.offsetHeight, c.width, c.height, c.top, c.left, c.backgroundColor].join(' '); })]; }"""


async def cantos(p, url):
    for escuro in (False, True):
        b, pg = await pagina(p, 390, 844, escuro=escuro)
        await pg.goto(url)
        await pg.wait_for_timeout(1200)
        vistos = [set(), set(), set(), set(), set()]
        for onde in (None, "casa", "integracoes", "dados", "aparencia", "opcoes"):
            if onde:
                await abrir_mais(pg, onde)
                await pg.wait_for_timeout(400)
            for i, v in enumerate(await pg.evaluate(CANTOS)):
                vistos[i].update(v)
        check(vistos == [{"20px"}, {"12px"}, {"12px"}, {"12px"}, {"50 30 24px 24px 3px 3px rgb(255, 255, 255)"}],
              f"{'escuro' if escuro else 'claro'}: cartão, botão, escolha, campo e chave ({vistos})")
        await b.close()


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"], "lista": [{"produto": "Arroz 5 kg"}, {"produto": "Bolacha"}]}
    with App(cfg, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            for largura, altura in ((390, 844), (320, 700), (1280, 860)):
                pc = largura >= 1000
                b, pg = await pagina(p, largura, altura, toque=not pc)
                await pg.goto(app.url)
                await pg.wait_for_timeout(1200)
                await pg.click('#lado [data-lado="lista"]' if pc else '.tabbar [data-view="lista"]')
                await pg.wait_for_timeout(400)
                await conferir(pg, f"{largura} px › Minha lista")
                m = await pg.evaluate(ACOES)
                check(acoes_ok(m), f"{largura} px › as Ações do item na largura do cartão, duas colunas iguais, 8 px entre tudo ({m})")
                await pg.evaluate("() => { const d = document.querySelector('#v-lista details.i-outras'); if (d) d.open = true; }")
                await pg.wait_for_timeout(200)
                for sel in (".i-limpa-preco", ".esc-btn"):  # 22 e 30 px desenhados
                    t = await pg.evaluate(TOQUE, [sel, 19])
                    check(t and t[1] <= 30 and t[2:] == [True, True], f"{largura} px › {sel}: o mesmo desenho, com 40 px de toque ({t})")
                if not pc:  # o Roteiro (a Compra rápida, de 1.16.0 a 1.25, saiu na 1.26.0)
                    await pg.click('.tabbar [data-view="roteiro"]')
                    await pg.wait_for_timeout(300)
                    await conferir(pg, f"{largura} px › Roteiro")
                # 1.128.0: Encarte ou print de preços abre na janela pelo + Adicionar / + da barra (não fica solto em Ofertas)
                await pg.click('#lado [data-lado="ofertas"]' if pc else '.tabbar [data-view="ofertas"]')
                await pg.wait_for_timeout(400)
                check(await pg.locator("#v-ofertas #encBtn").count() == 0, f"{largura} px › sem o botão Encarte solto em Ofertas")
                await pg.click("#adicionarTop" if pc else "#tabAdd")
                await pg.wait_for_timeout(300)
                await conferir(pg, f"{largura} px › a janela do Adicionar nas Ofertas")
                ic = await pg.evaluate("() => { const f = (s) => { const e = document.querySelector(s + ' svg'); return e ? e.innerHTML : s; }; return [f('#jnIc'), f('#v-ofertas .h-ic')]; }")
                check("M21 15l-5-5L5 21" in ic[0] and ic[0] != ic[1], f"{largura} px › a janela do Encarte com o ícone dela, não o do Resumo ({ic[0][:60]})")
                w = await pg.evaluate("() => { const b = document.getElementById('encBtn'); return b && b.checkVisibility() ? [Math.round(b.getBoundingClientRect().width), Math.round(b.closest('.row-form').getBoundingClientRect().width), b.offsetHeight] : null; }")
                check(w and w[2] == H and (w[0] == 280 if pc else abs(w[0] - w[1]) <= 1), f"{largura} px › Encarte ou print de preços na janela, altura padrão ({w})")
                await pg.click("#jnX")
                await pg.wait_for_timeout(200)
                for onde in ("casa", "lojas", "integracoes", "dados", "aparencia", "opcoes"):
                    await abrir_mais(pg, onde, computador=pc)
                    await pg.wait_for_timeout(400)
                    await conferir(pg, f"{largura} px › {onde}")
                    if onde == "casa":  # 1.21.1: o Espaço para estoque na largura do cartão, como os outros campos
                        w = await pg.evaluate("() => { const e = document.getElementById('estoque'); return [Math.round(e.getBoundingClientRect().width), Math.round(e.parentElement.getBoundingClientRect().width)]; }")
                        check(abs(w[0] - w[1]) <= 1, f"{largura} px › Espaço para estoque na largura toda ({w})")
                await shot(pg, f"alturas-{largura}")
                await b.close()
            await cantos(p, app.url)
    resumo()


asyncio.run(main())
