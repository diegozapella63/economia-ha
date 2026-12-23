# A tela numa aba nova pela barra lateral (o pagina/abanova.js, igual em todos os apps; PADROES.md, «Aba nova pela barra
# lateral»): dentro de um Home Assistant de mentira (o painel /a1b2c3d4_economia, com o app num iframe do ingress, na
# mesma origem), o botão do meio ou o Ctrl + clique numa linha da barra lateral abre a aba nova no painel do app, já na
# tela da linha (o Home Assistant passa o caminho por mensagem, home-assistant/properties); o clique comum fica no app.
# A página e a api/estado de uma casa vazia (api_falsa) são servidas pelo próprio Chromium: nenhum servidor nem porta
# (1.144.0: dentro do Home Assistant, a página espera os dados da casa; o Exemplo não entra no lugar).
import asyncio
import json
import os

from playwright.async_api import async_playwright

from api_falsa import ApiFalsa
from base_e2e import AQUI, SHOTS, check, espera, pagina, resumo

PAGINA = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "economia", "app", "www", "index.html")
PAINEL = "http://ha.test/a1b2c3d4_economia"

# o Home Assistant em volta: o iframe do ingress e, a quem pede (subscribe-properties), o caminho depois do painel
HA = """<!doctype html><html><body style="margin:0"><iframe id="app" src="/api/hassio_ingress/tok/" style="position:fixed;inset:0;width:100%;height:100%;border:0"></iframe>
<script>addEventListener("message", (e) => { if (!e.data || e.data.type !== "home-assistant/subscribe-properties") return;
  const p = location.pathname.replace(/^\\/(app\\/)?[^/]+/, "") || "/";
  e.source.postMessage({ type: "home-assistant/properties", route: { prefix: "", path: p } }, "*"); });</script></body></html>"""


async def no_painel(ctx, pg, caminho):
    """Abre o painel (com o caminho) e devolve o iframe do app pronto."""
    await pg.goto(PAINEL + caminho)
    await espera(pg, "() => { const f = document.getElementById('app'); const d = f && f.contentDocument; return d && d.getElementById('v-carga') && d.getElementById('v-carga').hidden; }")
    return pg.frame_locator("#app"), [f for f in pg.frames if "/api/hassio_ingress/" in f.url][0]


async def main():
    with open(PAGINA, "rb") as f:
        html = f.read()
    estado = ApiFalsa("vazio").estado
    async with async_playwright() as p:
        b, pg = await pagina(p, largura=1280, altura=900, toque=False)
        ctx = pg.context

        async def servir(route):
            url = route.request.url.split("#")[0].split("?")[0]
            if url.startswith("http://ha.test/api/hassio_ingress/tok/") and url.rstrip("/").endswith("/tok"):
                await route.fulfill(body=html, content_type="text/html")
            elif url.startswith("http://ha.test/api/hassio_ingress/tok/api/"):
                await route.fulfill(body=json.dumps(estado if url.endswith("/api/estado") else {}), content_type="application/json")
            elif url.startswith("http://ha.test/api/hassio_ingress/outro/"):
                await route.fulfill(body="<!doctype html><iframe id='app' src='/api/hassio_ingress/tok/' style='width:1280px;height:900px;border:0'></iframe>",
                                    content_type="text/html")
            elif url == "http://ha.test/b9_economia":  # o painel lá no alto, com outra página no meio
                await route.fulfill(body="<!doctype html><iframe id='app' src='/x/meio/' style='width:1280px;height:900px;border:0'></iframe>", content_type="text/html")
            elif url == "http://ha.test/x/meio/":
                await route.fulfill(body="<!doctype html><iframe id='app' src='/api/hassio_ingress/tok/' style='width:1280px;height:900px;border:0'></iframe>", content_type="text/html")
            elif url.startswith(PAINEL):
                await route.fulfill(body=HA, content_type="text/html")
            else:
                await route.fulfill(status=404, body="")
        await ctx.route("http://ha.test/**", servir)

        _, fr = await no_painel(ctx, pg, "")
        check(await fr.text_content("#screenTitle") == "Agora", "no painel do Home Assistant, o app abre no Agora")
        check(await fr.evaluate("() => window.abaNova.endereco('/ofertas')") == PAINEL + "/ofertas", "o endereço da aba nova é o do painel do app")
        check(await fr.evaluate("() => window.abaNova.endereco('/')") == PAINEL and await fr.evaluate("() => window.abaNova.endereco('mais')") == PAINEL + "/mais",
              "o começo do app e um caminho sem a barra")

        # ----- o botão do meio: a aba nova, já nas Ofertas -----
        async with ctx.expect_page() as nova_info:
            await fr.click('#lado [data-caminho="/ofertas"]', button="middle")
        nova = await nova_info.value
        await nova.wait_for_load_state()
        check(nova.url == PAINEL + "/ofertas", f"o botão do meio abre a aba nova no painel do app ({nova.url})")
        await espera(nova, "() => { const f = document.getElementById('app'); const d = f && f.contentDocument; return d && d.getElementById('screenTitle') && d.getElementById('screenTitle').textContent === 'Ofertas'; }")
        check(True, "a aba nova abre nas Ofertas (o caminho que o Home Assistant passa)")
        await nova.screenshot(path=os.path.join(SHOTS, "ecabanova-ofertas.png"))
        await nova.close()
        check(await fr.text_content("#screenTitle") == "Agora", "o app de onde saiu continua no Agora")

        # ----- o Ctrl + clique: a aba nova; o app fica onde estava -----
        async with ctx.expect_page() as nova_info:
            await fr.click('#lado [data-caminho="/roteiro"]', modifiers=["Control"])
        nova = await nova_info.value
        check(nova.url == PAINEL + "/roteiro", f"o Ctrl + clique abre o Roteiro numa aba nova ({nova.url})")
        await nova.close()
        check(await fr.text_content("#screenTitle") == "Agora", "e o app fica no Agora")

        # ----- o clique comum: a tela no próprio app -----
        await fr.click('#lado [data-caminho="/roteiro"]')
        check(await fr.text_content("#screenTitle") == "Roteiro" and len(ctx.pages) == 1, "o clique comum abre o Roteiro no próprio app")

        # ----- uma categoria das Ofertas pelo caminho (a barra lateral não tem mais as categorias desde a 1.98.0: os links) -----
        cat = "/ofertas/mercados"
        _, fr = await no_painel(ctx, pg, cat)
        await espera(fr, "() => document.getElementById('screenTitle').textContent === 'Ofertas'")
        ativa = await fr.evaluate("() => (document.querySelector('#cats [aria-pressed=\"true\"], #cats .on') || {}).textContent || ''")
        nome = await fr.text_content('#cats [data-cat="mercados"]')
        check(ativa.strip() != "" and ativa.strip().split()[0] in nome, f"o caminho {cat} abre as Ofertas nessa categoria ({ativa.strip()} · {nome.strip()})")

        # ----- o botão do meio fora de uma linha da barra: nada abre -----
        await fr.click("#screenTitle", button="middle")
        await pg.wait_for_timeout(300)
        check(len(ctx.pages) == 1, "o botão do meio fora das linhas não abre aba")

        # ----- com outra página no meio, o painel do app é o lá do alto -----
        await pg.goto("http://ha.test/b9_economia")
        fr = None
        for _ in range(80):
            fr = next((f for f in pg.frames if f.url.endswith("/tok/")), None)
            if fr:
                try:
                    if await fr.evaluate("() => !!window.abaNova && !!document.getElementById('lado')"):
                        break
                except Exception:  # noqa: BLE001 (o quadro ainda carregando)
                    pass
            await pg.wait_for_timeout(100)
        check(await fr.evaluate("() => window.abaNova.endereco('/ofertas')") == "http://ha.test/b9_economia/ofertas", "com uma página no meio, a aba nova é a do painel lá do alto")
        # ----- dentro de outro app (a página em volta é um ingress): nada abre -----
        await pg.goto("http://ha.test/api/hassio_ingress/outro/")
        await espera(pg, "() => { const f = document.getElementById('app'); return f && f.contentDocument && f.contentDocument.getElementById('lado'); }")
        fr = [f for f in pg.frames if f.url.endswith("/tok/")][0]
        await espera(fr, "() => document.getElementById('v-carga').hidden")
        check(await fr.evaluate("() => window.abaNova.endereco('/ofertas')") is None, "dentro de outro app, não há aba nova")
        await fr.click('#lado [data-caminho="/roteiro"]', modifiers=["Control"])
        await pg.wait_for_timeout(300)
        check(len(ctx.pages) == 1 and await fr.text_content("#screenTitle") == "Roteiro", "e o Ctrl + clique fica no próprio app")
        check(pg.erros == [], f"sem erros na página ({pg.erros})")
        await b.close()
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
