# 1.109.0, os quadrinhos do Novo item. O dono: "botão de codigo de barras eu clico ele aparece, clico de novo ele some, porque
# colar mensagem não é a mesma coisa?": o Colar mensagem, o Histórico e o Código de barras abrem e fecham no mesmo toque,
# marcados enquanto abertos, e abrir um fecha os outros; o Voltar do celular fecha só a caixa aberta. E "pode tirar o LER
# COM IA… só de abrir novo item já mostra o digitalizar, mesmo sem eu clicar em colar mensagem": o alto sem o Ler com IA, a
# caixa sem o Fechar, e a janela abre sempre com tudo fechado (de novo, depois de fechar com uma aberta, e pelo
# ?novo=item&janela=1 do CorrerIA). Casa inventada.
import asyncio
import datetime
import zoneinfo

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, check, espera, fecha_janela, novo_item, pagina, resumo

HOJE = datetime.datetime.now(zoneinfo.ZoneInfo("America/Sao_Paulo")).date()
DIA = lambda n: (HOJE + datetime.timedelta(days=n)).isoformat()  # noqa: E731
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "usar_ia": True, "ia": {"entidade": "ai_task.exemplo"},
       "lista": [{"produto": "Café Sol 500 g"}], "historico": [{"produto": "Ração Rex", "compras": [DIA(-30)], "saiu": DIA(-3)}]}
ESTADO = """() => { const v = (id) => !document.getElementById(id).hidden, a = (id) => document.getElementById(id).getAttribute('aria-expanded');
  return {texto: v('fotoBox'), hist: v('histBox'), cod: v('codBox'), a: [a('textoBtn'), a('histBtn'), a('codBtn')],
          janela: !document.getElementById('janela').hidden}; }"""
FECHADO = {"texto": False, "hist": False, "cod": False, "a": ["false", "false", "false"], "janela": True}


async def main():
    with App(CFG, buscar=False) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, 390)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            check(await pg.locator('[data-acao="ler"]').count() == 0 and await pg.locator("#fotoFechar").count() == 0, "sem o Ler com IA e sem o Fechar da caixa")
            await novo_item(pg)
            check(await pg.evaluate(ESTADO) == FECHADO, f"a janela abre com tudo fechado ({await pg.evaluate(ESTADO)})")
            # cada quadrinho abre e fecha no mesmo toque, marcado enquanto aberto
            for tile, k, i in (("#textoBtn", "texto", 0), ("#histBtn", "hist", 1), ("#codBtn", "cod", 2)):
                await pg.click(tile)
                e = await pg.evaluate(ESTADO)
                check(e[k] and e["a"][i] == "true" and sum(e[x] for x in ("texto", "hist", "cod")) == 1, f"{tile}: o primeiro toque abre e marca ({e})")
                await pg.click(tile)
                check(await pg.evaluate(ESTADO) == FECHADO, f"{tile}: o segundo toque fecha ({await pg.evaluate(ESTADO)})")
            # abrir um fecha os outros
            await pg.click("#textoBtn")
            await pg.click("#histBtn")
            e = await pg.evaluate(ESTADO)
            check(e["hist"] and not e["texto"] and e["a"] == ["false", "true", "false"], f"o Histórico fecha o Colar mensagem ({e})")
            await pg.click("#codBtn")
            e = await pg.evaluate(ESTADO)
            check(e["cod"] and not e["hist"] and e["a"] == ["false", "false", "true"], f"o Código de barras fecha o Histórico ({e})")
            await pg.click("#textoBtn")
            e = await pg.evaluate(ESTADO)
            check(e["texto"] and not e["cod"] and e["a"] == ["true", "false", "false"], f"o Colar mensagem fecha o Código de barras ({e})")
            await pg.screenshot(path=SHOTS + "/ecq-colar.png")
            # o Voltar fecha só a caixa aberta; o seguinte, a janela
            await pg.go_back()
            await espera(pg, "() => document.getElementById('fotoBox').hidden")
            await pg.wait_for_timeout(300)
            check(await pg.evaluate(ESTADO) == FECHADO and await pg.evaluate("() => !!(history.state && history.state.janela)"),
                  f"o Voltar fecha o Colar mensagem e a janela fica ({await pg.evaluate(ESTADO)})")
            await pg.click("#histBtn")
            await pg.go_back()
            await espera(pg, "() => document.getElementById('histBox').hidden")
            await pg.wait_for_timeout(300)
            check(await pg.evaluate(ESTADO) == FECHADO, "o Voltar fecha o Histórico e a janela fica")
            await pg.go_back()
            await espera(pg, "() => document.getElementById('janela').hidden")
            check(await pg.evaluate("() => !(history.state && history.state.janela)"), "o Voltar seguinte fecha a janela")
            # fechada com uma caixa aberta, a janela abre de novo com tudo fechado
            await novo_item(pg)
            await pg.click("#textoBtn")
            await pg.fill("#fotoTxt", "leite e pão")
            await fecha_janela(pg)
            await novo_item(pg)
            check(await pg.evaluate(ESTADO) == FECHADO and await pg.input_value("#fotoTxt") == "", f"de novo, tudo fechado ({await pg.evaluate(ESTADO)})")
            await fecha_janela(pg)
            erros = list(pg.erros)
            await b.close()
            # pelo CorrerIA: a página é a janela Novo item
            b, pg = await pagina(p, 390)
            await pg.goto(app.url + "?novo=item&janela=1")
            await espera(pg, "() => { const i = document.querySelector('#jnCorpo #novoItem'); return !!(i && i.getClientRects().length); }")
            await pg.wait_for_timeout(400)
            check(await pg.evaluate(ESTADO) == FECHADO, f"?novo=item&janela=1: tudo fechado ({await pg.evaluate(ESTADO)})")
            await pg.click("#textoBtn")
            await pg.click("#textoBtn")
            check(await pg.evaluate(ESTADO) == FECHADO, "?novo=item&janela=1: o quadrinho fecha")
            erros += list(pg.erros)
            check(not erros, f"sem erro na página ({erros[:2]})")
            await b.close()
    resumo()


asyncio.run(main())
