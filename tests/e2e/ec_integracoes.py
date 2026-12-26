# EconomIA 0.18.0: Mais › Integrações › Mercado Livre (categorias): salvar com URL errada, salvar, Autorizar (link com o
# App ID), colar o endereço errado e o certo, Conectado com o teste, Testar, Apagar; chave guardada aparece só como ••••.
# 1.153.0 (EC-R43): a linha dele no Mais fontes de preço só existe com a chave guardada (o teste começa com um cadastro antigo,
# que falta autorizar), e sai com o Apagar.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_fontes, abrir_mais, check, pagina, resumo


async def abre_integracoes(pg):
    await abrir_mais(pg, "integracoes")
    await pg.wait_for_timeout(500)
    await abrir_fontes(pg)


async def main():
    def prepara(lojas):
        lojas.categorias_ml_padrao()
    def antes(S):
        S.grava_segredos({"ml": {"app_id": "999", "secret": "segredo-antigo", "url_retorno": "https://www.google.com"}})
    with App({"cep": CEP, "categorias": ["mercados"], "lista": []}, buscar=False, preparar=prepara, antes=antes) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await abre_integracoes(pg)
            check(await pg.locator("#iaGemini").count() == 0, "1.125.0: a nota fixa do Gemini saiu")
            # 1.125.0 (o dono: "esse ligado perdido lá embaixo… devem ficar no padrão acima da chave, igual no correria"): o estado
            # de cada chave logo embaixo do texto da linha, antes do primeiro campo
            ordem = await pg.evaluate("""() => ['shSt', 'alSt', 'spSt', 'gSt', 'bSt', 'mlSt', 'iSt'].map(id => {
                const st = document.getElementById(id), l = st.closest('.fonte'), campo = l.querySelector('input');
                return [id, st.previousElementSibling.matches('.sec-meta') && st.previousElementSibling === l.querySelector('.fonte-c').firstElementChild, !!(st.compareDocumentPosition(campo) & Node.DOCUMENT_POSITION_FOLLOWING)]; })""")
            check(all(a and b for _, a, b in ordem), f"o estado acima da chave, nas sete linhas ({ordem})")
            card = pg.locator('[data-fonte="ml"]')
            check(await card.is_visible() and await card.locator(".agrupar-val").text_content() == "· Com erro", "a linha do Mercado Livre, para quem já tem a chave")
            check("Falta autorizar" in await pg.text_content("#mlSt"), "o cadastro antigo: falta autorizar")
            await card.locator("details.ml-como summary").click()
            como = await card.locator("details.ml-como").inner_text()
            check("DevCenter do Mercado Livre" in como and "Refresh Token" in como and "Sem acesso" in como and "offline_access" not in como,
                  f"1.125.0: Como configurar, os passos do formulário novo ({como[:200]})")
            # 1.46.0: o site citado abre num toque, em outra janela (como nos outros apps)
            sites = await pg.evaluate("() => [...document.querySelectorAll('#mp-integracoes a.site')].map((x) => [x.closest('[aria-labelledby]').getAttribute('aria-labelledby'), x.textContent, x.getAttribute('href'), x.target, x.rel])")
            check([x[:3] for x in sites] == [["h-falar", "Home Assistant Cloud", "https://www.nabucasa.com/"], ["h-ml", "DevCenter do Mercado Livre", "https://developers.mercadolivre.com.br/devcenter"],
                                             ["h-shopee", "affiliate.shopee.com.br", "https://affiliate.shopee.com.br/"], ["h-ali", "openservice.aliexpress.com", "https://openservice.aliexpress.com/"],
                                             ["h-ali", "portals.aliexpress.com", "https://portals.aliexpress.com/"],
                                             ["h-serp", "serpapi.com", "https://serpapi.com/users/sign_up?plan=free"],
                                             ["h-google", "OpenStreetMap", "https://www.openstreetmap.org/"],
                                             ["h-google", "console.cloud.google.com", "https://console.cloud.google.com/"],
                                             ["h-google", "console.cloud.google.com", "https://console.cloud.google.com/"],  # 1.117.0: os passos
                                             ["h-brave", "api-dashboard.search.brave.com", "https://api-dashboard.search.brave.com/"],
                                             ["h-insta", "developers.facebook.com", "https://developers.facebook.com/tools/explorer"],
                                             ["h-ha", "Alexa Devices", "https://www.home-assistant.io/integrations/alexa_devices/"]]
                  and all(x[3] == "_blank" and "noopener" in x[4] for x in sites), f"1.46.0: cada site citado é um link que abre o site ({sites})")
            fechada = await pg.evaluate("() => { const s = document.querySelector('[data-fonte=\"ali\"]'), a = s.querySelector('a.site'); a.addEventListener('click', (e) => e.preventDefault(), {once: true}); a.click(); return s.classList.contains('fechado') || s.closest('section').classList.contains('fechada'); }")
            check(not fechada and await pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "tocar no site não fecha a linha nem o cartão, e nada passa da largura")
            # 1.46.1: os sites de encartes (Opções) e o OpenStreetMap (Lojas) também abrem
            outros = await pg.evaluate("() => [...document.querySelectorAll('#mp-opcoes a.site, #mp-lojas a.site')].map((x) => [x.textContent, x.getAttribute('href'), x.target])")
            check(outros == [["OpenStreetMap", "https://www.openstreetmap.org/", "_blank"], ["Registro.br", "https://registro.br/", "_blank"],
                             ["Kimbino", "https://www.kimbino.com.br/", "_blank"], ["Portafolhetos", "https://www.portafolhetos.com.br/", "_blank"],
                             ["Seus Folhetos", "https://seusfolhetos.com.br/", "_blank"], ["Catálogos Ofertas", "https://www.catalogosofertas.com.br/", "_blank"]], f"1.46.1: os sites de encartes e o mapa ({outros})")
            # URL de retorno sem https
            await pg.fill("#mlApp", "123456")
            await pg.fill("#mlSenha", "segredo-ml")
            await pg.fill("#mlUrl", "http://www.google.com")
            await pg.click("#mlSalvar")
            await pg.wait_for_timeout(300)
            check("começa com https://" in await pg.text_content("#mlSt"), "URL sem https: avisa")
            # salvar certo
            await pg.fill("#mlUrl", "https://www.google.com")
            await pg.fill("#mlSenha", "segredo-ml")
            await pg.click("#mlSalvar")
            await pg.wait_for_function("() => /Autorizar no Mercado Livre/.test(document.getElementById('mlSt').textContent)")
            href = await pg.get_attribute("#mlAutorizar", "href")
            check(await pg.locator("#mlAutorizar").is_visible() and "client_id=123456" in href and "redirect_uri=https%3A%2F%2Fwww.google.com" in href,
                  "Autorizar aponta para o app certo")
            check(await pg.locator("#mlSenhaOk").is_visible() and await pg.input_value("#mlSenha") == "••••••••••••••••", "a chave aparece só como ••••")
            seg = app.S.ler_json(app.pasta + "/segredos.json", {})
            check(seg.get("ml", {}).get("secret") == "segredo-ml", "a chave ficou no Home Assistant")
            # tocar em Autorizar mostra o passo 2 (o link abre outra aba; aqui só conferimos o passo)
            await pg.evaluate("document.getElementById('mlAutorizar').addEventListener('click', e => e.preventDefault(), {once: true})")
            await pg.click("#mlAutorizar")
            check(await pg.locator("#mlPasso2").is_visible(), "Autorizar mostra onde colar o endereço")
            await card.screenshot(path=SHOTS + "/eci-ml-autorizar.png")
            await pg.click("#mlConectar")
            check("Cole o endereço" in await pg.text_content("#mlSt"), "Conectar sem endereço: avisa")
            await pg.fill("#mlCodigo", "https://www.google.com/?code=TG-errado")
            await pg.click("#mlConectar")
            await pg.wait_for_function("() => /não aceitou/.test(document.getElementById('mlSt').textContent)")
            check(await pg.input_value("#mlCodigo") == "", "o campo do código é limpo depois de usar")
            await pg.fill("#mlCodigo", "https://www.google.com/?code=TG-abc123&state=x")
            await pg.click("#mlConectar")
            await pg.wait_for_function("() => /Conectado/.test(document.getElementById('mlSt').textContent)")
            st = await pg.text_content("#mlSt")
            check("carne moída → Carnes Bovinas; hambúrguer → Hambúrgueres" in st, f"conectado, com o teste ({st})")
            check(await pg.locator("#mlPasso2").is_hidden() and await pg.text_content("#mlAutorizar") == "Autorizar de novo", "passo 2 some; Autorizar de novo")
            await card.screenshot(path=SHOTS + "/eci-ml-conectado.png")
            # recarregar: continua conectado
            await pg.reload()
            await pg.wait_for_timeout(1200)
            await abre_integracoes(pg)
            check("Conectado: a categoria confere" in await pg.text_content("#mlSt"), "depois de recarregar: conectado")
            await pg.click("#mlTestar")
            await pg.wait_for_function("() => /Conectado. Teste/.test(document.getElementById('mlSt').textContent)")
            check(True, "Testar de novo")
            await pg.click("#mlApagar")
            await pg.wait_for_timeout(800)
            check("Desligado" in await pg.text_content("#mlSt") and await pg.input_value("#mlApp") == "", "Apagar desliga e limpa")
            check(await card.is_hidden() and await pg.locator('[data-fonte="insta"]').is_visible(), "e a linha do Mercado Livre sai: sem a chave, ninguém mais a usa")
            check("ml" not in app.S.ler_json(app.pasta + "/segredos.json", {}), "e tira a chave do Home Assistant")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
