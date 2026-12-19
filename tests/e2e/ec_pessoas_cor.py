# EconomIA 1.139.0 (o dono: "igual fizemos nas cores dos comodos, também termos cores para as pessoas e pets e os botões se
# entenderem nessas cores em todos os apps"; a regra: "o tema é o que prevalece… serve somente para o botão"): no Quem
# recebe (Configurações › Opções › Lojas), a pessoa com a cor da CronologIA (a `cor` que o servidor põe, achada pelo nome)
# tem o pontinho na cor no lugar do ícone e, marcada, o fundo com 18% da cor e a borda na cor; a sem cor fica como antes.
# A régua contra a pessoa sem cor (o mesmo papel); a cor do app não muda; 390 e 1280 px, escuro e claro. As pessoas vêm de
# uma resposta de mentira (Ana, Beto).
import asyncio
import json

from playwright.async_api import async_playwright

from base_e2e import CEP, App, abrir_mais, check, espera, pagina, resumo, shot

PESSOAS = {"pessoas": [{"id": "person.ana", "nome": "Ana", "celular": True, "eu": True, "cor": "rosa"},
                       {"id": "person.beto", "nome": "Beto", "celular": True, "eu": False}]}
ROSA = "rgb(255, 119, 169)"
ANA, BETO = '#opLojasQuem .pick[data-v="person.ana"]', '#opLojasQuem .pick[data-v="person.beto"]'
BOTAO = """(sel) => { const e = document.querySelector(sel), d = e.querySelector('.pdot'), s = getComputedStyle(e);
  return { ponto: d ? getComputedStyle(d).backgroundColor : '', icone: !!e.querySelector('svg'), fundo: s.backgroundColor, borda: s.borderTopColor }; }"""
TINTA = """([cor, perto]) => { const t = document.createElement('span'); t.style.cssText = `display:block;border-top:1px solid ${cor};background:color-mix(in srgb, ${cor} 18%, transparent)`;
  document.querySelector(perto).append(t); const s = getComputedStyle(t), o = [s.borderTopColor, s.backgroundColor]; t.remove(); return o; }"""
REGUA = """([novo, ref]) => {
  const P = ['font-size', 'font-weight', 'line-height', 'font-family', 'text-transform', 'letter-spacing', 'padding-top',
    'padding-bottom', 'border-top-width', 'border-top-left-radius', 'column-gap', 'flex-direction'];
  const med = (e) => { const c = getComputedStyle(e), o = {}; for (const p of P) o[p] = c.getPropertyValue(p);
    o.altura = Math.round(e.getBoundingClientRect().height); return o; };
  const a = document.querySelector(novo), b = document.querySelector(ref), A = med(a), B = med(b);
  return Object.keys(A).filter(k => A[k] !== B[k]).map(k => `${k}: ${A[k]} ≠ ${B[k]} (referência)`);
}"""
APP_COR = "() => getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()"


async def main():
    cfg = {"cep": CEP, "raio_km": 2, "categorias": ["mercados"], "lista": []}
    async with async_playwright() as p:
        with App(cfg, buscar=False) as app:
            for w, escuro in ((390, True), (390, False), (1280, True)):
                pc = w >= 1000
                onde = f"{w} {'escuro' if escuro else 'claro'}"
                b, pg = await pagina(p, w, 900 if pc else 844, escuro=escuro, toque=not pc)
                await pg.route("**/api/avisos/pessoas", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(PESSOAS)))
                await pg.goto(app.url)
                await pg.wait_for_timeout(1000)
                await abrir_mais(pg, "opcoes", computador=pc)
                await pg.locator("#opLojasSec").scroll_into_view_if_needed()
                if await pg.locator("#opLojasAvisoOp").is_hidden():
                    await pg.click('#opLojasCada .pick[data-v="15"]')
                    await espera(pg, "() => !document.getElementById('opLojasAvisoOp').hidden")
                if not await pg.locator("#opLojasAviso").is_checked():
                    await pg.click("#opLojasAviso")
                await espera(pg, "() => document.querySelectorAll('#opLojasQuem .pick').length === 2")
                cor0 = await pg.evaluate(APP_COR)
                if await pg.get_attribute(ANA, "aria-pressed") == "true":  # o ligar começa com quem está usando: a Ana
                    await pg.click(ANA)
                    await espera(pg, f"() => document.querySelector('{ANA}').getAttribute('aria-pressed') === 'false'")
                if await pg.get_attribute(BETO, "aria-pressed") == "true":  # o Beto, da largura de antes
                    await pg.click(BETO)
                    await espera(pg, f"() => document.querySelector('{BETO}').getAttribute('aria-pressed') === 'false'")
                a, bt = await pg.evaluate(BOTAO, ANA), await pg.evaluate(BOTAO, BETO)
                check([a["ponto"], a["icone"], bt["ponto"], bt["icone"]] == [ROSA, False, "", True], f"{onde}: a Ana com o pontinho rosa, o Beto com o ícone ({a}, {bt})")
                r = await pg.evaluate(REGUA, [ANA, BETO])
                check(r == [], f"{onde}: a régua, a Ana igual ao Beto ({r})")
                await pg.click(ANA)
                await espera(pg, f"() => document.querySelector('{ANA}').getAttribute('aria-pressed') === 'true'")
                a, tinta = await pg.evaluate(BOTAO, ANA), await pg.evaluate(TINTA, [ROSA, "#opLojasQuem"])
                check([a["borda"], a["fundo"]] == tinta, f"{onde}: a Ana marcada no fundo e na borda rosa ({a}, {tinta})")
                await pg.click(BETO)
                await espera(pg, f"() => document.querySelector('{BETO}').getAttribute('aria-pressed') === 'true'")
                bt = await pg.evaluate(BOTAO, BETO)
                fundo_app = await pg.evaluate("(p) => { const t = document.createElement('span'); t.style.cssText = 'display:block;background:var(--accent)'; document.querySelector(p).append(t); const c = getComputedStyle(t).backgroundColor; t.remove(); return c; }", "#opLojasQuem")
                check(bt["fundo"] == fundo_app, f"{onde}: o Beto, sem cor, marcado na cor do app como antes ({bt['fundo']}, {fundo_app})")
                r = await pg.evaluate(REGUA, [ANA, BETO])
                check(r == [], f"{onde}: a régua, as duas marcadas ({r})")
                check(await pg.evaluate(APP_COR) == cor0, f"{onde}: a cor do app não muda")
                await pg.locator("#opLojasQuem").scroll_into_view_if_needed()
                await shot(pg, f"pessoas-cor-{'escuro' if escuro else 'claro'}-{w}")
                check(not await pg.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{onde}: nada passa da largura")
                check(not pg.erros, f"{onde}: sem erros na página {pg.erros}")
                await b.close()
    resumo()


asyncio.run(main())
