# A página sozinha, sem o add-on (o modo exemplo, como na demonstração): o api/estado não responde e a página mostra o
# exemplo embutido, com o aviso no alto; a leitura de uma mensagem, o Falar e a Conversa fingem a IA, sem servidor.
# A página é a montada (economia/app/www/index.html), servida pelo próprio Chromium: nenhum servidor nem porta.
import asyncio
import os

from playwright.async_api import async_playwright

from base_e2e import AQUI, SHOTS, abrir_mais, check, espera, pagina, resumo

PAGINA = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "economia", "app", "www", "index.html")
URL = "http://exemplo.test/"


async def abrir(p, **kw):
    """A página do add-on num endereço de mentira; tudo o que ela pede (api/*, fontes) volta 404."""
    with open(PAGINA, encoding="utf-8") as f:
        html = f.read()
    b, pg = await pagina(p, **kw)

    async def servir(route):
        if route.request.url.split("#")[0].rstrip("/") == URL.rstrip("/"):
            await route.fulfill(body=html, content_type="text/html")
        else:
            await route.fulfill(status=404, body="")
    await pg.context.route(URL + "**", servir)
    await pg.goto(URL)
    await espera(pg, "() => !document.getElementById('banner').hidden")
    return b, pg


async def main():
    async with async_playwright() as p:
        b, pg = await abrir(p)
        # ----- o exemplo no alto -----
        check((await pg.text_content("#banner")).startswith("Exemplo."), "sem o add-on, o aviso «Exemplo.» no alto")
        check(await pg.text_content("#screenTitle") == "Agora", "abre no Agora")
        check(await pg.locator("#wish > li").count() > 0, f"a lista do exemplo ({await pg.locator('#wish > li').count()} itens)")
        check("Cupom de economia" in await pg.text_content("#recibo"), "o cupom de economia do exemplo")
        await pg.screenshot(path=os.path.join(SHOTS, "ecexemplo-agora.png"))

        # ----- Colar mensagem: no exemplo, a página separa os itens sozinha -----
        await pg.click("#textoBtn")
        check(await pg.locator("#fotoTxt").is_visible(), "Colar mensagem abre a caixa de texto")
        await pg.click("#fotoLer")
        check(await pg.text_content("#fotoMsg") == "Cole o texto da mensagem.", "vazio, pede o texto")
        await pg.fill("#fotoTxt", "Oi\ncompra 2 pacotes de café, pão de forma e - Lysoform\nObrigado")
        await pg.click("#fotoLer")
        check(await pg.text_content("#fotoMsg") == "A IA está lendo…", "lendo")
        await espera(pg, "() => document.querySelectorAll('#fotoItens li').length > 0")
        nomes = await pg.locator("#fotoItens textarea").evaluate_all("(ts) => ts.map((t) => t.value)")
        check(nomes == ["Café", "Pão de forma", "Lysoform"], f"os itens da mensagem, sem o oi e o obrigado ({nomes})")
        check(await pg.locator("#fotoItens .chip").all_text_contents() == ["Qtd. 2 pacotes", "Já na lista"],
              f"a quantidade e o que já está na lista ({await pg.locator('#fotoItens .chip').all_text_contents()})")
        check("No Home Assistant, a IA do seu HA lê a foto de verdade." in await pg.text_content("#fotoMsg"), "o aviso do exemplo")
        antes = await pg.locator("#wish > li").count()
        await pg.click("#fotoAdd")
        await pg.wait_for_timeout(300)
        lista = await pg.evaluate("() => JSON.parse(localStorage.getItem('ofertas-bairro:v3')).lista.map((x) => x.produto)")
        check(await pg.locator("#wish > li").count() == antes + 2 and "Café" in lista and "Pão de forma" in lista,
              f"Adicionar à lista põe os dois que faltavam ({antes} → {await pg.locator('#wish > li').count()})")

        # ----- Falar: no exemplo, sem microfone (http), a gravação é de mentira e a fala volta pronta -----
        await pg.click("#falarBtn")
        await espera(pg, "() => document.getElementById('vozMic').getAttribute('aria-label') === 'Pronto: enviar o que falei'")
        check("Ouvindo…" in await pg.text_content("#vozEstado"), "o Falar já começa ouvindo")
        await pg.wait_for_timeout(500)
        await pg.click("#vozMic")
        await espera(pg, "() => !document.getElementById('vozOuvido').hidden")
        check(await pg.text_content("#vozOuvido span") == "“Leite integral, 2 pacotes de café 500 g e detergente”", "mostra o que ouviu")
        await espera(pg, "() => document.getElementById('vozBox').hidden && document.querySelectorAll('#fotoItens li').length > 0")
        nomes = await pg.locator("#fotoItens textarea").evaluate_all("(ts) => ts.map((t) => t.value)")
        check(nomes == ["Leite integral", "Café 500 g", "Detergente"], f"separa os itens falados ({nomes})")
        check("o seu assistente de voz transcreve" in await pg.text_content("#fotoMsg"), "o aviso do exemplo no Falar")
        await pg.click("#fotoFechar")

        # ----- a Conversa finge a IA -----
        await pg.click('.cab-topo [data-acao="chat"]')
        await pg.fill("#chatTxt", "O que comprar hoje?")
        await pg.click("#chatEnv")
        await espera(pg, "() => document.querySelectorAll('.cm.ia:not(.pensando)').length === 1")
        txt = await pg.locator(".cm.ia").last.text_content()
        check(txt.startswith("No Home Assistant, a sua IA responde aqui"), f"a resposta do exemplo ({txt[:60]})")
        acoes = await pg.locator(".cm.ia button").all_text_contents()
        check(any("Detergente 500 ml" in a for a in acoes) and any("Ofertas" in a for a in acoes), f"as ações sugeridas ({acoes})")
        await pg.click("#chatFechar")
        await pg.wait_for_timeout(300)

        # ----- Integrações: o Uso da IA do exemplo, com o site de cada IA em uso -----
        await abrir_mais(pg, "integracoes")
        await espera(pg, "() => document.getElementById('usoCap').textContent !== ''")
        check(await pg.text_content("#usoCap") == "Hoje: 6 chamadas.", f"o Uso da IA do exemplo ({await pg.text_content('#usoCap')})")
        check((await pg.text_content("#usoProv")).startswith("Gemini: consumo e cota no Google AI Studio"), "o site da IA em uso (Gemini)")
        check("Busca de ofertas 20" in await pg.text_content("#usoTipos"), "os tipos da semana")
        check(pg.erros == [], f"sem erros na página ({pg.erros})")

        await b.close()
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
