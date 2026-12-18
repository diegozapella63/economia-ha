# EconomIA 1.11.0: uma altura só, a mesma em todos os apps da família (50 px): botões, campos, caixas de seleção, botões
# de escolha (as abas de Configurações, o Tema) e as escolhas em botões na Minha lista, em Casa, em Lojas e nas quatro
# abas de Configurações (e no Roteiro), no celular (390 e 320 px) e no computador. Ficam de fora os botões só com ícone, os quadrinhos
# da IA, os botões pequenos das linhas da lista (Comprei hoje, remover), a linha da contagem (1.67.5), os preços das lojas, os interruptores e as cores.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, abrir_mais, categoria, check, pagina, resumo, shot

H = 50
CONTROLES = ".btn, .ghost.big, input.field, select.field, .seg, .pick, .mais-abas"
# 1.67.5 (o PADROES.md, «a linha da contagem»): na linha da contagem da Minha lista (.lista-barra), o modo de ver, o Comparar e
# o Selecionar ficam sem caixa, na cor do app, como o Selecionar dos outros apps: fora da conta dos 50 px
MEDIR = """(sel) => [...document.querySelectorAll(sel)].filter(e => e.offsetParent && e.getBoundingClientRect().width > 4 && !e.closest('.ler-tiles, .tabbar, #lado, .lista-barra'))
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


async def conferir(pg, onde):
    hs = await pg.evaluate(MEDIR, CONTROLES)
    fora = [x for x in hs if x[0] != H]
    check(hs and not fora, f"{onde}: {len(hs)} controles, todos com {H} px {fora[:4]}")
    cortados = await pg.evaluate(CORTADOS)
    check(not cortados, f"{onde}: nenhum botão com o texto cortado {cortados[:4]}")


# 1.134.0 (o dono: "botoes fora do padrão com esppamento desnecessário"): as Ações do item, na largura do cartão: duas colunas
# iguais em todas as linhas, o botão sozinho na largura toda e 8 px entre tudo (antes, o .i-tam encolhia cada grade)
ACOES = """async () => {
  const d = document.querySelector('#v-lista details.i-acoes-det'); if (!d) return null;
  d.open = true; await new Promise((r) => setTimeout(r, 150));
  const dd = document.querySelector('#v-lista details.i-acoes-det'), t = dd.querySelector('.i-tam').getBoundingClientRect();
  return [Math.round(t.width), [...dd.querySelectorAll('.i-actions > *, .i-botoes > *')].filter((e) => e.offsetParent).map((e) => {
    const r = e.getBoundingClientRect(); return [Math.round(r.left - t.left), Math.round(t.right - r.right), Math.round(r.top), Math.round(r.bottom), Math.round(r.width)]; })];
}"""


def acoes_ok(m):
    """Linhas de 1 ou 2 botões, da borda à borda do cartão, as colunas iguais, 8 px entre os do par e entre as linhas."""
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
            and all(b[0][2] - a[0][3] == 8 for a, b in zip(ls, ls[1:])))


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
    resumo()


asyncio.run(main())
