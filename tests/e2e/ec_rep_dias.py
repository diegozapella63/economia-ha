# 1.108.0 (o dono: "Igual a parte de consumíveis ter botão para aumentar e diminuir o dia de reposição"; como o − e o + dos
# consumíveis do InventarIA 1.140.0): em Mais › Reposição, cada linha com um dia a menos e um a mais, fora do toque que abre o
# Editar; a linha muda na hora e o app grava uma vez, 900 ms depois do último toque, com o Desfazer; nunca menos de 1 dia. Com
# menos de 380 px, os dois viram o ⋯, que abre a janela com o Um dia a menos e o Um dia a mais. O item de outro app (CronologIA) também. E o
# cartão do Agrupar por na altura do ResolvIA (o .alto-lista: 50 px fechado; aberto, o mesmo vão em cima e embaixo). Casa inventada.
import asyncio
import datetime
import zoneinfo

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_mais, check, espera, pagina, resumo

HOJE = datetime.datetime.now(zoneinfo.ZoneInfo("America/Sao_Paulo")).date()
DIA = lambda n: (HOJE + datetime.timedelta(days=n)).isoformat()  # noqa: E731
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Café Sol 500 g"}],
       "reposicao": [{"id": "aaaa1", "nome": "Ração Rex", "cada": 30, "unidade": "dia", "desde": DIA(-10)},
                     {"id": "bbbb2", "nome": "Sabão Coral", "cada": 2, "unidade": "semana", "desde": DIA(-3)},
                     {"id": "cccc3", "nome": "Vitamina D", "cada": 2, "unidade": "dia", "desde": DIA(0), "origem": "cronologia"}]}
LINHA = "(id) => { const b = document.querySelector('#repLista [data-rep=\"' + id + '\"]'); return b ? b.querySelector('small').textContent : null; }"
ALTO = """() => { const c = document.getElementById('repAlto'), r = c.getBoundingClientRect(), bw = parseFloat(getComputedStyle(c).borderTopWidth);
  const ic = c.querySelector('.agrupar-l svg').getBoundingClientRect(), seg = c.querySelector('.seg'), s = seg && seg.getClientRects().length ? seg.getBoundingClientRect() : null;
  return {h: Math.round(r.height), cima: Math.round(ic.top - r.top - bw), baixo: s ? Math.round(r.bottom - bw - s.bottom) : null}; }"""


def item(app, id_):
    return next(r for r in app.config_salva()["reposicao"] if r["id"] == id_)


async def main():
    with App(CFG, buscar=False) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await abrir_mais(pg, "reposicao")
            await espera(pg, "() => document.querySelectorAll('#repLista .hist-row').length === 3")
            # o cartão do Agrupar por: 50 px fechado, como o do ResolvIA; aberto, o mesmo vão em cima e embaixo
            a = await pg.evaluate(ALTO)
            if a["baixo"] is None:
                await pg.click("#repAlto .agrupar-l")
                a = await pg.evaluate(ALTO)
            check(a["baixo"] == a["cima"], f"aberto, o vão embaixo das escolhas igual ao de cima ({a})")
            await pg.click("#repAlto .agrupar-l")
            await pg.wait_for_timeout(200)
            check((await pg.evaluate(ALTO))["h"] == 50, f"fechado, 50 px ({await pg.evaluate(ALTO)})")
            await pg.click("#repAlto .agrupar-l")
            # o − e o + na linha, fora do botão que abre o Editar
            # (1.125.0: o Apagar de cada linha também é um .rep-d, o .rep-dapaga, e fica em todas as larguras)
            bt = await pg.evaluate("() => [...document.querySelectorAll('#repLista .rep-d:not(.rep-dapaga)')].filter((b) => b.getClientRects().length).map((b) => [b.getAttribute('aria-label'), !!b.closest('[data-rep]'), Math.round(b.getBoundingClientRect().width)])")
            check(len(bt) == 6 and all(not x[1] and x[2] == 40 for x in bt) and bt[0][0].startswith("Um dia a menos: "), f"um dia a menos e um a mais em cada linha, fora do Editar ({bt})")
            check(await pg.locator("#repLista .rep-dapaga").count() == 3, "e o Apagar em cada linha")
            rev = app.config_salva()["rev"]
            for _ in range(3):
                await pg.click("#repLista [data-rep-dias='1'][data-id='aaaa1']")
            check(await pg.evaluate(LINHA, "aaaa1") == "A cada 33 dias · em 23 dias" and await pg.locator("#janela").is_hidden(), f"a linha muda na hora, sem abrir o Editar ({await pg.evaluate(LINHA, 'aaaa1')})")
            await pg.wait_for_timeout(400)
            check(app.config_salva()["rev"] == rev, "antes dos 900 ms, nada gravado")
            await espera(pg, "() => /Desfazer/.test(document.getElementById('toast').textContent)", 3000)
            await pg.wait_for_timeout(400)
            check(app.config_salva()["rev"] == rev + 1 and (item(app, "aaaa1")["cada"], item(app, "aaaa1")["unidade"]) == (33, "dia"), "grava uma vez só, com os 3 toques")
            check(await pg.text_content("#toast") == "Ração Rex: a cada 33 dias, em 23 dias Desfazer", f"o aviso, com o Desfazer ({await pg.text_content('#toast')})")
            await pg.click("#selDesfazer")
            await pg.wait_for_timeout(700)
            check((item(app, "aaaa1")["cada"], await pg.evaluate(LINHA, "aaaa1")) == (30, "A cada 30 dias · em 20 dias"), "o Desfazer volta o intervalo")
            # as semanas viram dias; o de outro app também; nunca menos de 1
            await pg.click("#repLista [data-rep-dias='-1'][data-id='bbbb2']")
            check(await pg.evaluate(LINHA, "bbbb2") == "A cada 13 dias · em 10 dias", f"2 semanas, um dia a menos: 13 dias ({await pg.evaluate(LINHA, 'bbbb2')})")
            await pg.click("#repLista [data-rep-dias='-1'][data-id='cccc3']")
            check(await pg.locator("#repLista [data-rep-dias='-1'][data-id='cccc3']").is_disabled(), "em 1 dia, o − fica apagado")
            await pg.wait_for_timeout(1300)
            v = item(app, "cccc3")
            check((v["cada"], v["unidade"], v.get("origem")) == (1, "dia", "cronologia") and item(app, "bbbb2")["cada"] == 13, f"o de outro app também, e continua dele ({v})")
            await pg.locator("#repLista").screenshot(path=SHOTS + "/ecr-dias-390.png")
            await b.close()

            # com menos de 380 px: o ⋯ abre a janela com o Um dia a menos e o Um dia a mais (1.144.0: os botões de ação da família, o ícone ao lado)
            b, pg = await pagina(p, 360)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await abrir_mais(pg, "reposicao")
            await espera(pg, "() => document.querySelectorAll('#repLista .hist-row').length === 3")
            vis = await pg.evaluate("() => [...document.querySelectorAll('#repLista .rep-d:not(.rep-dapaga)')].filter((b) => b.getClientRects().length).map((b) => b.getAttribute('aria-label'))")
            check(len(vis) == 3 and all(x.startswith("Mudar os dias: ") for x in vis), f"com menos de 380 px, só o ⋯ ({vis})")
            await pg.click("#repLista [data-rep-dmenu='aaaa1']")
            await espera(pg, "() => !document.getElementById('janela').hidden")
            g = await pg.evaluate("() => [...document.querySelectorAll('#jnCorpo .rep-dg')].map((b) => [b.textContent.trim(), Math.round(b.getBoundingClientRect().height), getComputedStyle(b).flexDirection])")
            check(await pg.text_content("#jnTitTxt") == "Ração Rex" and [x[0] for x in g] == ["Um dia a menos", "Um dia a mais"] and all(x[1:] == [50, "row"] for x in g), f"a janela com os dois, o ícone ao lado ({g})")
            await pg.click("#jnCorpo [data-rep-dias='1']")
            await pg.click("#jnCorpo [data-rep-dias='1']")
            check(" ".join((await pg.inner_text("#jnCorpo .rep-dias-val")).split()) == "A cada 32 dias em 22 dias" and await pg.evaluate(LINHA, "aaaa1") == "A cada 32 dias · em 22 dias",
                  "a janela e a linha mudam juntas")
            await pg.screenshot(path=SHOTS + "/ecr-dias-360.png")
            await pg.go_back()
            await espera(pg, "() => document.getElementById('janela').hidden")
            await pg.wait_for_timeout(1300)
            check(item(app, "aaaa1")["cada"] == 32, "fechada a janela, grava do mesmo jeito")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()

    # um de meses conta pelo calendário, como o repor_dias do CorrerIA: 1 mês de 1º de fevereiro a 1º de março são 28 dias
    with App(dict(CFG, reposicao=[{"id": "dddd4", "nome": "Ração Rex", "cada": 1, "unidade": "mes", "desde": "2026-02-01"}]), buscar=False) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await abrir_mais(pg, "reposicao")
            await espera(pg, "() => document.querySelectorAll('#repLista .hist-row').length === 1")
            await pg.click("#repLista [data-rep-dias='1'][data-id='dddd4']")
            await pg.wait_for_timeout(1300)
            v = item(app, "dddd4")
            check((v["cada"], v["unidade"]) == (29, "dia"), f"1 mês (fevereiro) e um dia a mais: 29 dias, pelo calendário ({v})")
            check(not pg.erros, f"meses: sem erros na página {pg.erros}")
            await b.close()
    resumo()


asyncio.run(main())
