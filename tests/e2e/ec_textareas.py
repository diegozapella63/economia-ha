# Os campos de texto que aumentam puxando o canto (o pagina/textareas.js, igual nos 8 apps), além do ec_exemplo: dentro
# do Shadow DOM (as telas em Lit), o campo que cresce sozinho (data-size="off") fica de fora, e sem como guardar (a
# navegação privada) ou sem o ResizeObserver a página segue sem erro. Na página sozinha (o modo exemplo do ec_exemplo):
# nenhum servidor nem porta.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import check, espera, novo_item, pagina, resumo
from ec_exemplo import PAGINA, URL, abrir

async def puxar(pg, alvo, dy=60):
    """Puxa o canto do campo com o mouse."""
    bx = await alvo.bounding_box()
    await pg.mouse.move(bx["x"] + bx["width"] - 3, bx["y"] + bx["height"] - 3)
    await pg.mouse.down()
    await pg.mouse.move(bx["x"] + bx["width"] - 3, bx["y"] + bx["height"] - 3 + dy, steps=5)
    await pg.mouse.up()
    return bx["height"]


async def main():
    async with async_playwright() as p:
        b, pg = await abrir(p)
        # ----- dentro do Shadow DOM: o campo também aumenta e o tamanho fica guardado -----
        await pg.evaluate("""() => { const h = document.createElement('div'); h.id = 'tHost'; h.style.cssText = 'position:fixed;top:120px;left:20px;z-index:99;background:#fff';
            document.body.appendChild(h); const r = h.attachShadow({mode: 'open'});
            r.innerHTML = '<textarea id="tObs" rows="2" style="width:300px">Ana</textarea><textarea data-size="off" id="tSo" rows="2"></textarea>'; }""")
        await pg.wait_for_timeout(200)
        estilos = await pg.evaluate("() => { const r = document.getElementById('tHost').shadowRoot; return [r.getElementById('tObs').style.resize, r.getElementById('tSo').style.resize]; }")
        check(estilos == ["vertical", ""], f"no Shadow DOM, o campo aumenta pelo canto; o que cresce sozinho fica de fora ({estilos})")
        antes = await puxar(pg, pg.locator("#tHost >> #tObs"))
        await espera(pg, "() => Object.keys(localStorage).some((k) => k.startsWith('textareas:') && k.endsWith(':tObs'))")
        depois = (await pg.locator("#tHost >> #tObs").bounding_box())["height"]
        check(depois > antes + 40, f"puxar o canto aumenta o campo do Shadow DOM, e o tamanho fica guardado ({round(antes)} → {round(depois)})")
        check(pg.erros == [], f"sem erros na página ({pg.erros})")
        await b.close()

        # ----- sem como guardar (navegação privada) e sem o ResizeObserver: a página segue -----
        b, pg = await pagina(p)
        await pg.context.add_init_script(script="""Storage.prototype.getItem = function (k) { if (String(k).startsWith('textareas:')) throw new Error('privada'); return null; };
            Storage.prototype.setItem = function (k) { if (String(k).startsWith('textareas:')) throw new Error('privada'); };""")
        with open(PAGINA, "rb") as f:
            html = f.read()
        await pg.context.route(URL + "**", lambda r: r.fulfill(body=html, content_type="text/html") if r.request.url.rstrip("/") == URL.rstrip("/") else r.fulfill(status=404, body=""))
        await pg.goto(URL)
        await espera(pg, "() => !document.getElementById('banner').hidden")
        await novo_item(pg)
        await pg.click("#textoBtn")
        await pg.locator("#fotoTxt").evaluate("(t) => t.scrollIntoView({block: 'center'})")
        antes = await puxar(pg, pg.locator("#fotoTxt"))
        await pg.wait_for_timeout(700)
        depois = (await pg.locator("#fotoTxt").bounding_box())["height"]
        check(depois > antes + 40 and pg.erros == [], f"sem como guardar, o campo aumenta e nada quebra ({round(antes)} → {round(depois)}, {pg.erros})")
        await b.close()

        b, pg = await pagina(p)
        await pg.context.add_init_script(script="delete window.ResizeObserver;")
        await pg.context.route(URL + "**", lambda r: r.fulfill(body=html, content_type="text/html") if r.request.url.rstrip("/") == URL.rstrip("/") else r.fulfill(status=404, body=""))
        await pg.goto(URL)
        await espera(pg, "() => !document.getElementById('banner').hidden")
        await novo_item(pg)
        await pg.click("#textoBtn")
        check(await pg.locator("#fotoTxt").evaluate("(t) => t.style.resize") == "vertical" and pg.erros == [],
              f"sem o ResizeObserver (um navegador antigo), o campo ainda aumenta pelo canto ({pg.erros})")
        await b.close()
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
