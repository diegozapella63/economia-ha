# O tema do Home Assistant quando ele não diz se está claro ou escuro (o pagina/hatema.js, igual em todos os apps): o
# app decide pela luz do fundo do tema (#rrggbb ou rgb()), usa o cartão do tema (--ha-card-background ou o do tema
# padrão), acompanha a troca de tema com o app aberto, volta ao tema padrão quando o Home Assistant não tem fundo e,
# dentro de outro app (a Tela cheia do CorrerIA), lê o tema do Home Assistant lá do alto. A página é a do modo exemplo
# (ec_exemplo), servida pelo próprio Chromium: nenhum servidor nem porta. O ec_tema_ha confere o modo dito pelo HA.
import asyncio
import os

from playwright.async_api import async_playwright

from base_e2e import AQUI, check, espera, pagina, resumo

PAGINA = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "economia", "app", "www", "index.html")
CORES = "() => ['--ha-bg-light', '--ha-card-light', '--ha-bg-dark', '--ha-card-dark'].map((v) => document.documentElement.style.getPropertyValue(v))"
# o Home Assistant em volta, sem o hass.themes (não diz o modo): só as cores do tema no <html>
HA = """<!doctype html><html style="%s"><body style="margin:0"><home-assistant></home-assistant>
<iframe id="app" src="%s" style="position:fixed;inset:0;width:100%%;height:100%%;border:0"></iframe></body></html>"""
OUTRO = """<!doctype html><html><body style="margin:0"><iframe id="app" src="/app/" style="position:fixed;inset:0;width:100%;height:100%;border:0"></iframe></body></html>"""


async def abrir(p, estilo, src="/app/"):
    with open(PAGINA, "rb") as f:
        html = f.read()
    b, pg = await pagina(p, escuro=False)

    async def servir(route):
        url = route.request.url.split("?")[0].split("#")[0]
        if url == "http://ha.test/":
            await route.fulfill(body=HA % (estilo, src), content_type="text/html")
        elif url == "http://ha.test/outro/":
            await route.fulfill(body=OUTRO, content_type="text/html")
        elif url == "http://ha.test/app/":
            await route.fulfill(body=html, content_type="text/html")
        else:
            await route.fulfill(status=404, body="")
    await pg.context.route("http://ha.test/**", servir)
    await pg.goto("http://ha.test/")
    await espera(pg, "() => [...document.querySelectorAll('iframe')].length > 0")
    fr = None
    for _ in range(80):
        fr = next((f for f in pg.frames if f.url == "http://ha.test/app/"), None)
        if fr:
            try:
                if await fr.evaluate("() => !!window.__haTema && !!document.getElementById('banner') && !document.getElementById('banner').hidden"):
                    break
            except Exception:  # noqa: BLE001 (o quadro ainda carregando)
                pass
        await pg.wait_for_timeout(100)
    return b, pg, fr


async def main():
    async with async_playwright() as p:
        # ----- um tema escuro, sem o modo: pela luz do fundo; o cartão do --ha-card-background -----
        b, pg, fr = await abrir(p, "--primary-background-color:#202833;--ha-card-background:#2b3542")
        check(await fr.evaluate("() => window.__haTema.doHA") == "dark", "sem o modo dito, o fundo escuro do tema faz o app escuro")
        check(await fr.evaluate(CORES) == ["#fafafa", "#ffffff", "#202833", "#2b3542"], f"as cores escuras do tema, as claras do padrão ({await fr.evaluate(CORES)})")
        # ----- a pessoa troca para um tema claro (em rgb, sem cartão), com o app aberto -----
        await pg.evaluate("() => { const s = document.documentElement.style; s.setProperty('--primary-background-color', 'rgb(240, 244, 250)'); s.removeProperty('--ha-card-background'); }")
        await espera(fr, "() => window.__haTema.doHA === 'light'")
        check(await fr.evaluate(CORES) == ["rgb(240, 244, 250)", "#ffffff", "#111111", "#1c1c1c"],
              f"o tema claro (em rgb) vale na hora; sem cartão no tema, o do padrão ({await fr.evaluate(CORES)})")
        # ----- o tema sem fundo: as cores do tema padrão -----
        await pg.evaluate("() => document.documentElement.style.removeProperty('--primary-background-color')")
        await espera(fr, "() => window.__haTema.doHA === null")
        check(await fr.evaluate(CORES) == ["#fafafa", "#ffffff", "#111111", "#1c1c1c"], "sem o fundo do tema, as cores do tema padrão")
        # ----- o tema volta; trocar o claro e o escuro do aparelho, ou voltar ao app, lê de novo -----
        await pg.evaluate("() => { const s = document.documentElement.style; s.setProperty('--primary-background-color', '#202833'); s.setProperty('--primary-background-color', '#1a1f26'); }")
        await espera(fr, "() => window.__haTema.doHA === 'dark' && window.__haTema.cores.dark.bg === '#1a1f26'")
        check(True, "duas trocas seguidas: vale a última")
        await pg.evaluate("() => document.documentElement.style.setProperty('--primary-background-color', '#f4f4f4')")
        await fr.evaluate("() => { window.__haTema.doHA = 'x'; }")
        await pg.emulate_media(color_scheme="dark")
        await espera(fr, "() => window.__haTema.doHA === 'light'")
        check(True, "trocar o claro e o escuro do aparelho lê o tema de novo")
        await fr.evaluate("() => { window.__haTema.doHA = 'x'; document.dispatchEvent(new Event('visibilitychange')); }")
        await espera(fr, "() => window.__haTema.doHA === 'light'")
        check(True, "voltar ao app (a aba à vista de novo) lê o tema de novo")
        check(pg.erros == [], f"sem erros na página ({pg.erros})")
        await b.close()

        # ----- dentro de outro app: o Home Assistant é o do alto -----
        b, pg, fr = await abrir(p, "--primary-background-color:#f2efe9;--card-background-color:#fffdf8", src="/outro/")
        check(fr is not None and await fr.evaluate("() => window.__haTema.doHA") == "light", "dentro de outro app, lê o tema do Home Assistant lá do alto")
        check(await fr.evaluate(CORES) == ["#f2efe9", "#fffdf8", "#111111", "#1c1c1c"], f"as cores do tema dele ({await fr.evaluate(CORES)})")
        await b.close()
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
