# EconomIA 1.137.0 (o dono: "se eu clico em expandir, o scroll sobe e some o uso da ia, tendo que ir no scroll de novo, pq?
# parece um bug geral nos apps"): o título do cartão tocado fica no mesmo lugar da tela, no meio e no fim da página (o
# sempular.js, o mesmo do ResolvIA e do MemorIA; o modelo é o cr_sempular da CronologIA). No fim da página, fechar encurta a
# página: a folga embaixo segura o título, e sai quando o cartão abre de novo. Configurações › Integrações no computador e no
# celular (os Gráficos só têm cartões com dados), com a API de mentira.
import asyncio

from playwright.async_api import async_playwright

from api_falsa import URL, ApiFalsa
from base_e2e import abrir_mais, check, pagina, resumo

SEL = ".panel.dobra > .set-head > h2, .panel.dobra > .sec-head"
# a caixa que rola em volta dos cartões (a mesma conta do sempular.js), e os títulos à vista
JS = """window.__sp = { caixa(h) { for (let n = h; n; ) { n = n.parentElement || (n.parentNode && n.parentNode.host) || null;
    if (!n || n === document.body || n === document.documentElement) break; const o = getComputedStyle(n).overflowY;
    if ((o === 'auto' || o === 'scroll') && n.scrollHeight > n.clientHeight) return n; } return document.scrollingElement; },
  heads(sel) { return [...document.querySelectorAll(sel)].filter((h) => h.getBoundingClientRect().height > 0); },
  rola(sel) { const p = this.caixa(this.heads(sel)[0]); return [Math.round(p.scrollTop), Math.round(p.scrollHeight - p.clientHeight)]; },
  calmo(sel) { return new Promise((ok) => { let ant = '', iguais = 0, n = 0; const olha = () => { const H = this.heads(sel);
    const p = H.length ? this.caixa(H[0]) : document.scrollingElement;
    const agora = p.scrollHeight + ':' + p.scrollTop + ':' + H.map((x) => Math.round(x.getBoundingClientRect().top)).join(',');
    iguais = agora === ant ? iguais + 1 : 0; ant = agora; if (iguais >= 4 || ++n > 80) ok(iguais >= 4); else setTimeout(olha, 120); }; olha(); }); } };"""
TOPO = "(i) => Math.round(window.__sp.heads('" + SEL + "')[i].getBoundingClientRect().top)"
FOLGA = "() => { const f = window.semPular._estado().folga; return f ? f.px : 0; }"
CALMO = "(s) => window.__sp.calmo(s)"


async def main():
    folgas = []
    async with async_playwright() as p:
        for w, h, onde in ((1150, 800, "integracoes"), (390, 844, "integracoes"), (320, 640, "integracoes")):
            api = ApiFalsa("vazio")
            b, pg = await pagina(p, largura=w, altura=h, escuro=False, toque=w < 1000)
            await pg.context.route(URL + "**", api.servir)
            await pg.goto(URL); await pg.wait_for_timeout(1200)
            await abrir_mais(pg, onde, computador=w >= 1000); await pg.wait_for_timeout(600)
            await pg.evaluate(JS)
            try:  # os Gráficos chegam depois
                await pg.wait_for_function("(s) => window.__sp.heads(s).length >= 3", arg=SEL, timeout=8000)
            except Exception:
                pass  # o check dos cartões diz quantos vieram
            await pg.evaluate(CALMO, SEL)
            nome = f"{onde} {w}px"

            async def tocar(i):
                x, y = await pg.evaluate("([s, i]) => { const r = window.__sp.heads(s)[i].getBoundingClientRect(); return [r.left + 24, r.top + r.height / 2]; }", [SEL, i])
                alvo = await pg.evaluate("([s, i, x, y]) => { const t = document.elementFromPoint(x, y); return !!t && window.__sp.heads(s)[i].contains(t); }", [SEL, i, x, y])
                check(alvo, f"{nome}: o título {i} está à vista, nada por cima dele")
                await pg.mouse.click(x, y)
                await pg.wait_for_timeout(1100)  # o título fica preso por 1 s
                await pg.evaluate(CALMO, SEL)

            n = await pg.evaluate("(s) => window.__sp.heads(s).length", SEL)
            check(n >= 3, f"{nome}: cartões que fecham ({n})")
            if n < 3:
                await b.close()
                continue
            # no meio da página: fechar e abrir não mexe o título
            i = n // 2
            await pg.evaluate("([s, i]) => window.__sp.heads(s)[i].scrollIntoView({ block: 'center' })", [SEL, i])
            await pg.evaluate(CALMO, SEL)
            y0 = await pg.evaluate(TOPO, i); await tocar(i)
            y1 = await pg.evaluate(TOPO, i); await tocar(i)
            y2 = await pg.evaluate(TOPO, i)
            check(abs(y1 - y0) < 2 and abs(y2 - y0) < 2, f"{nome}: no meio, fechar e abrir sem pular ({y0}, {y1}, {y2})")
            # no fim da página: o último cartão aberto à vista
            await pg.evaluate("(s) => { const p = window.__sp.caixa(window.__sp.heads(s)[0]); p.scrollTop = p.scrollHeight; }", SEL)
            await pg.evaluate(CALMO, SEL)
            r0 = await pg.evaluate("(s) => window.__sp.rola(s)", SEL)
            vis = await pg.evaluate("""(s) => window.__sp.heads(s).map((h, i) => [i, h.getBoundingClientRect(), h.closest('.panel').classList.contains('fechada')])
              .filter(([, r, f]) => !f && r.top > 60 && r.bottom < innerHeight - 90).map(([i]) => i)""", SEL)
            check(r0[0] >= r0[1] - 1 and bool(vis), f"{nome}: no fim da página ({r0}), um cartão aberto à vista ({vis})")
            if vis:
                k = vis[-1]
                y0 = await pg.evaluate(TOPO, k); await tocar(k)
                y1 = await pg.evaluate(TOPO, k); f1 = await pg.evaluate(FOLGA); r1 = await pg.evaluate("(s) => window.__sp.rola(s)", SEL)
                await tocar(k)
                y2 = await pg.evaluate(TOPO, k); f2 = await pg.evaluate(FOLGA)
                check(abs(y1 - y0) < 2 and abs(y2 - y0) < 2, f"{nome}: no fim, fechar e abrir sem pular ({y0}, {y1}, {y2})")
                # no computador, os cartões em duas colunas: fechar um nem sempre encurta a página (aí não precisa de folga)
                curta = r1[1] - f1 < r0[0] - 1
                folgas.append(f1)
                check((f1 > 0) == curta and f2 == 0, f"{nome}: a folga embaixo só quando a página encurta, e sai quando o cartão abre ({f1}, {f2}; {r0}, {r1})")
            check(not pg.erros, f"{nome}: sem erro na página ({pg.erros[:3]})")
            await b.close()


    check(any(folgas), f"a folga segurou o título no fim da página em algum caso ({folgas})")


asyncio.run(main())
resumo()
