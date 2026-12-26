# A página sozinha, sem o add-on (o modo exemplo, como na demonstração): o api/estado não responde e a página mostra o
# exemplo embutido, com o aviso no alto; a leitura de uma mensagem, o Falar e a Conversa fingem a IA, sem servidor.
# A página é a montada (economia/app/www/index.html), servida pelo próprio Chromium: nenhum servidor nem porta.
import asyncio
import os

from playwright.async_api import async_playwright

from base_e2e import AQUI, SHOTS, abre_acoes, abrir_fontes, abrir_mais, check, espera, fecha_janela, novo_item, pagina, png_codigo, resumo

PAGINA = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "economia", "app", "www", "index.html")
URL = "http://exemplo.test/"


async def abrir(p, **kw):
    """A página do add-on num endereço de mentira; tudo o que ela pede (api/*, fontes) volta 404."""
    with open(PAGINA, "rb") as f:  # os bytes do arquivo, como o servidor manda (o mesmo script para a cobertura)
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


CORES_DIA = ["vermelho", "coral", "laranja", "ouro", "verde", "menta", "turquesa", "azul", "indigo", "lilas", "rosa"]
# o que o script do <head> pinta antes de a página existir (sem o #banner ainda): o tema e a cor guardados no aparelho
GRAVA = """(ui) => { try { if (ui !== null) localStorage.setItem('ofertas-bairro:ui', ui); } catch (e) {}
  window.__pinta = []; new MutationObserver((ms) => ms.forEach((m) => m.target === document.documentElement && window.__pinta.push([m.attributeName,
    document.documentElement.getAttribute(m.attributeName), !!document.getElementById('banner')])))
    .observe(document, {attributes: true, subtree: true, attributeFilter: ['data-theme', 'data-cor']}); }"""


async def primeira_pintura(p, ui):
    """O tema e a cor que o <head> põe antes do resto da página, com o ui guardado no aparelho (texto ou None)."""
    b, pg = await pagina(p)
    await pg.context.add_init_script(script="(" + GRAVA + ")(" + ("null" if ui is None else repr(ui)) + ")")
    with open(PAGINA, "rb") as f:
        html = f.read()
    await pg.context.route(URL + "**", lambda r: r.fulfill(body=html, content_type="text/html") if r.request.url.rstrip("/") == URL.rstrip("/") else r.fulfill(status=404, body=""))
    await pg.goto(URL)
    await espera(pg, "() => !document.getElementById('banner').hidden")
    antes = {a: v for a, v, depois in await pg.evaluate("window.__pinta") if not depois}
    dia = await pg.evaluate("(() => { const d = new Date(); return Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5); })()")
    await b.close()
    return antes, CORES_DIA[dia % 11]


async def main():
    async with async_playwright() as p:
        # ----- o script do <head>: o tema e a cor do aparelho antes de a página desenhar (sem piscar) -----
        antes, hoje = await primeira_pintura(p, '{"tema":"claro","cor":"amarelo","corDia":false}')
        check(antes == {"data-theme": "light", "data-cor": "ouro"}, f"o tema claro e a cor de antes (amarelo vira ouro) já no começo ({antes})")
        antes, hoje = await primeira_pintura(p, '{"tema":"escuro","cor":"bege","corDia":false}')
        check(antes == {"data-theme": "dark", "data-cor": "verde"}, f"o tema escuro; uma cor fora da paleta vira o verde ({antes})")
        antes, hoje = await primeira_pintura(p, '{"cor":"grafite","corDia":false}')
        check(antes == {"data-cor": "grafite"}, f"o tema do sistema (nada marcado) e o grafite ({antes})")
        antes, hoje = await primeira_pintura(p, None)
        check(antes == {"data-cor": hoje}, f"sem nada guardado, a Cor do dia ({antes}, hoje {hoje})")
        antes, hoje = await primeira_pintura(p, "{quebrado")
        check(antes == {}, f"o que está guardado não se lê: o <head> não pinta nada e a página segue ({antes})")

        b, pg = await abrir(p)
        # ----- o exemplo no alto -----
        check((await pg.text_content("#banner")).startswith("Exemplo."), "sem o add-on, o aviso «Exemplo.» no alto")
        check(await pg.text_content("#screenTitle") == "Agora", "abre no Agora")
        check(await pg.locator("#wish li.item").count() > 0, f"a lista do exemplo ({await pg.locator('#wish li.item').count()} itens)")
        check("Cupom de economia" in await pg.text_content("#recibo"), "o cupom de economia do exemplo")
        await pg.screenshot(path=os.path.join(SHOTS, "ecexemplo-agora.png"))

        # ----- Colar mensagem: no exemplo, a página separa os itens sozinha (1.108.0: na janela Novo item) -----
        await novo_item(pg)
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
        lin = await pg.evaluate("""() => [...document.querySelectorAll('#fotoItens li')].map((l) => { const q = l.querySelector('.qtd b'), c = l.querySelector('.chip'); return q ? Number(q.textContent) : c && c.textContent; })""")
        check(lin == [2, 1, "Já na lista"], f"a quantidade no − e + e o que já está na lista ({lin})")
        check("No Home Assistant, a IA do seu HA lê a foto de verdade." in await pg.text_content("#fotoMsg"), "o aviso do exemplo")
        antes = await pg.locator("#wish li.item").count()
        await pg.click("#fotoAdd")
        await pg.wait_for_timeout(300)
        lista = await pg.evaluate("() => JSON.parse(localStorage.getItem('ofertas-bairro:v3')).lista.map((x) => x.produto)")
        qs = await pg.evaluate("() => JSON.parse(localStorage.getItem('ofertas-bairro:v3')).lista.filter((x) => ['Café', 'Pão de forma'].includes(x.produto)).map((x) => x.qtd || 1)")
        check(qs == [2, 1], f"1.144.0: e com a quantidade lida ({qs})")
        check(await pg.locator("#wish li.item").count() == antes + 2 and "Café" in lista and "Pão de forma" in lista,
              f"Adicionar à lista põe os dois que faltavam ({antes} → {await pg.locator('#wish li.item').count()})")

        # ----- Falar: no exemplo, sem microfone (http), a gravação é de mentira e a fala volta pronta -----
        await novo_item(pg)
        await pg.click("#falarBtn")
        await espera(pg, "() => document.getElementById('vozMic').getAttribute('aria-label') === 'Pronto: enviar o que falei'")
        check("Ouvindo…" in await pg.text_content("#vozEstado"), "o Falar já começa ouvindo")
        # 1.121.0: no celular, a janela do Falar tem a largura da tela, como antes (só no computador ela é menor)
        larg = await pg.evaluate("() => [Math.round(document.querySelector('#janela .janela').getBoundingClientRect().width), document.documentElement.clientWidth]")
        check(larg[0] == larg[1], f"celular: o Falar com a largura da tela ({larg})")
        await pg.wait_for_timeout(500)
        await pg.click("#vozMic")
        await espera(pg, "() => !document.getElementById('vozOuvido').hidden")
        check(await pg.text_content("#vozOuvido span") == "“Leite integral, 2 pacotes de café 500 g e detergente”", "mostra o que ouviu")
        await espera(pg, "() => document.getElementById('vozBox').hidden && document.querySelectorAll('#fotoItens li').length > 0")
        nomes = await pg.locator("#fotoItens textarea").evaluate_all("(ts) => ts.map((t) => t.value)")
        check(nomes == ["Leite integral", "Café 500 g", "Detergente"], f"separa os itens falados ({nomes})")
        check("o seu assistente de voz transcreve" in await pg.text_content("#fotoMsg"), "o aviso do exemplo no Falar")
        await fecha_janela(pg)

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
        await espera(pg, "() => document.querySelectorAll('#usoChart .uso-bar').length === 7")
        # 1.144.0: o número de hoje aparece uma vez só, no quadrinho
        hoje = " ".join((await pg.inner_text("#usoTiles .uso-tile")).split())
        check(hoje.upper().startswith("HOJE 6") and await pg.locator("#usoCap").is_hidden(), f"o Uso da IA do exemplo ({hoje})")
        check(await pg.text_content("#usoProvNotas") == "Gemini: veja o consumo e o limite no Google AI Studio, em Dashboard › Usage. O saldo fica em Billing.", "o site da IA em uso (Gemini)")
        # 1.134.1 (o dono: "tirar fora esse em 7 dias de todos os apps")
        check("Em 7 dias" not in await pg.text_content("#usoCorpo"), "sem o Em 7 dias")
        check(pg.erros == [], f"sem erros na página ({pg.erros})")
        await b.close()

        # ----- o que só o Home Assistant faz: no exemplo, cada botão diz o que faria lá -----
        b, pg = await abrir(p)

        async def avisa(clique, texto, onde="#toast"):
            await pg.click(clique)
            try:
                await pg.wait_for_function("([o, t]) => { const e = document.querySelector(o); return !!e && !e.hidden && e.textContent.includes(t); }",
                                           arg=[onde, texto], timeout=8000)
                ok = True
            except Exception:  # noqa: BLE001 (o check diz o que apareceu)
                ok = False
            check(ok, f"{clique}: «{texto}» ({await pg.text_content(onde)})")

        await avisa("#buscar", "No Home Assistant, este botão busca as ofertas do seu CEP na hora.")
        await pg.locator("#wish details.i-acoes-det >> nth=0").evaluate("d => { d.open = true; }")  # 1.130.1: nas Ações
        await avisa("#wish [data-buscapreco] >> nth=0", "No Home Assistant, este botão procura o preço só deste item.")
        await novo_item(pg)
        await pg.click("#codBtn")
        await pg.fill("#codNum", "7891000100103")
        await avisa("#codProcura", "No Home Assistant, o EconomIA procura o nome do produto; aqui, escreva o nome.", "#codMsg")
        check(await pg.locator("#codRes").is_visible(), "o campo do nome para pôr na lista")
        await fecha_janela(pg)
        await pg.click('.tabbar [data-view="ofertas"]')
        await abre_acoes(pg.locator("#deals"))
        await avisa('#deals [data-act="comparar"] >> nth=0', "No Home Assistant, este botão procura o mesmo produto nas outras lojas.")
        await abrir_mais(pg, "lojas")
        await avisa("#acharLojas2", "No Home Assistant, este botão registra as lojas perto de casa pelo mapa.")
        await abrir_mais(pg, "dados")
        await avisa("#bkCriar", "No Home Assistant, este botão grava o backup na pasta share/economia.")
        await avisa("#expXlsx", "No Home Assistant, este botão baixa o arquivo da sua lista.")
        await pg.click("#bkVer")
        await espera(pg, "() => !document.getElementById('janela').hidden")
        check(await pg.text_content("#jnTitTxt") == "Backups" and "aparecem os backups da pasta share/economia" in await pg.text_content("#jnCorpo"),
              "Ver backups abre a janela com o aviso do exemplo")
        await pg.click("#jnX")
        await pg.click("#verBtn")
        await espera(pg, "() => !document.getElementById('janela').hidden && document.getElementById('jnTitTxt').textContent === 'Versões anteriores'")
        check("No Home Assistant, aqui aparecem as cópias." in await pg.text_content("#jnCorpo"), "Ver versões abre a janela com o aviso do exemplo")
        await pg.click("#jnX")
        n = await pg.locator("#wish li.item").count()
        await pg.click("#zeroBtn")
        await avisa("#zeroSim", "No Home Assistant, este botão apaga tudo (com uma cópia em Versões anteriores).")
        check(await pg.locator("#zeroBtn").is_visible() and await pg.locator("#zeroConf").is_hidden(), "a confirmação fecha e nada é apagado")
        check(pg.erros == [], f"sem erros na página ({pg.erros})")
        await pg.click('.tabbar [data-view="lista"]')
        check(await pg.locator("#wish li.item").count() == n, "a lista continua igual")

        # ----- Integrações, Opções, Casa e Lojas no exemplo -----
        await abrir_mais(pg, "integracoes")
        await abrir_fontes(pg)
        fontes = await pg.evaluate("() => [...document.querySelectorAll('#fontes > .fonte')].filter((l) => l.getClientRects().length).map((l) => l.querySelector('.agrupar-l').textContent.trim())")
        check(fontes == [n + "· Desligado" for n in ("Shopee", "AliExpress", "SerpApi", "Google Places", "Brave Search", "Instagram")], f"1.153.0: o Mais fontes de preço do exemplo ({fontes})")
        for k, nome in (("sh", "a loja com as chaves dela"), ("al", "a loja com as chaves dela"), ("sp", "a Amazon, o Google Shopping e o Mercado Livre com a chave do SerpApi"),
                        ("g", "o Google Maps com a chave"), ("b", "o Brave com a chave"), ("i", "o Instagram com a chave da Meta")):
            check(await pg.text_content(f"#{k}St") == f"No Home Assistant, aqui você liga {nome}.", f"{k}: o que a integração liga no Home Assistant")
            await avisa(f"#{k}Salvar", "Só no Home Assistant")
        check(await pg.text_content("#vozSt") == "Pronto para ouvir · Transcreve com Home Assistant Cloud.", "o Falar do exemplo, pelo Home Assistant Cloud")
        await pg.select_option("#iaVoz", "stt.google_generative_ai_stt")
        await espera(pg, "() => document.getElementById('vozSt').textContent.includes('Google Generative AI STT')")
        check(True, "escolher outra fala para texto muda o cartão")
        await abrir_mais(pg, "opcoes")
        check(await pg.text_content("#opDiretasSt") == "No Home Assistant, aqui aparece qual loja de cada mercado atende o seu CEP.", "a busca direta no exemplo")
        await pg.click("#opRepCron")
        await abrir_mais(pg, "casa")
        await avisa("#acharLojas", "No Home Assistant, este botão registra as lojas perto de casa pelo mapa.")
        # 1.98.0: o Combustível é a tela Mais › Combustíveis (um cartão por combustível)
        await abrir_mais(pg, "combustivel")
        await pg.click("#combBuscar")
        await espera(pg, "() => document.querySelectorAll('#combCorpo .comb-card').length > 0")
        check((await pg.text_content("#combHint")).startswith("Postos a até"), f"os postos do exemplo ({await pg.text_content('#combHint')})")
        await abrir_mais(pg, "lojas")
        await avisa("#benTodas", "No Home Assistant, a IA procura os benefícios do clube de todas as lojas.")
        check(pg.erros == [], f"sem erros na página ({pg.erros})")

        # ----- o campo de texto aumenta puxando o canto, e o tamanho fica guardado no aparelho (textareas.js) -----
        await pg.click('.tabbar [data-view="lista"]')
        await novo_item(pg)
        await pg.click("#textoBtn")
        await pg.locator("#fotoTxt").evaluate("(t) => t.scrollIntoView({block: 'center'})")
        cx = await pg.locator("#fotoTxt").bounding_box()
        await pg.mouse.move(cx["x"] + cx["width"] - 3, cx["y"] + cx["height"] - 3)
        await pg.mouse.down()
        await pg.mouse.move(cx["x"] + cx["width"] - 3, cx["y"] + cx["height"] + 77, steps=5)
        await pg.mouse.up()
        await espera(pg, "() => Object.keys(localStorage).some((k) => k.startsWith('textareas:') && k.endsWith(':fotoTxt'))")
        alto = (await pg.locator("#fotoTxt").bounding_box())["height"]
        check(alto > cx["height"] + 60, f"puxar o canto aumenta o campo ({round(cx['height'])} → {round(alto)} px)")
        await pg.reload()
        await espera(pg, "() => !document.getElementById('banner').hidden")
        await novo_item(pg)
        await pg.click("#textoBtn")
        de_novo = (await pg.locator("#fotoTxt").bounding_box())["height"]
        check(abs(de_novo - alto) < 2, f"aberto de novo, o campo volta do tamanho que ficou ({round(de_novo)} px)")
        await fecha_janela(pg)

        # ----- o encarte e os cupons do app pelos prints: no exemplo, a leitura é de mentira -----
        foto = {"name": "encarte.png", "mimeType": "image/png", "buffer": png_codigo("7891000100103", modulo=2, fundo=(300, 220))}
        await pg.click('.tabbar [data-view="ofertas"]')
        await pg.set_input_files("#encArq", foto)
        await espera(pg, "() => !document.getElementById('encBox').hidden && document.querySelectorAll('#encPrev img').length === 1")
        check(await pg.text_content("#encMsg") == "1 foto. Diga de qual loja é e toque em Ler com IA.", "o encarte: a foto e o que falta")
        await pg.fill("#encLoja", "Koch")
        await pg.click("#encLer")
        await espera(pg, "() => document.getElementById('encMsg').textContent.startsWith('No Home Assistant')")
        check(await pg.text_content("#encMsg") == "No Home Assistant, a IA lê o encarte do Koch e os preços entram nas ofertas e na sua lista.",
              "Ler com IA no exemplo diz o que faria com o encarte")
        await pg.click("#encFechar")
        check(await pg.locator("#encPrev img").count() == 0 and await pg.input_value("#encLoja") == "", "Fechar tira a foto e a loja")

        await abrir_mais(pg, "lojas")
        await pg.set_input_files("#cupArq", [dict(foto, name="cupom1.png"), dict(foto, name="cupom2.png")])
        await espera(pg, "() => document.querySelectorAll('#cupPrev img').length === 2")
        check(await pg.text_content("#cupMsg") == "2 prints. Junte todos e toque em Digitalizar com IA.", "os cupons do app: dois prints")
        await pg.click("#cupPrev .foto-rm >> nth=1")
        check(await pg.locator("#cupPrev img").count() == 1 and (await pg.text_content("#cupMsg")).startswith("1 print."), "o × tira um print")
        await pg.click("#cupLer")
        await espera(pg, "() => document.querySelectorAll('#cupItens li').length === 2")
        check((await pg.text_content("#cupMsg")).startswith("Achei 2 cupons.") and "No Home Assistant, a IA lê seus prints de verdade." in await pg.text_content("#cupMsg"),
              "Digitalizar com IA no exemplo: dois cupons de mentira")
        marcados = await pg.locator("#cupItens li input[type=checkbox]").evaluate_all("(cs) => cs.map((c) => c.checked)")
        check(marcados == [True, True], f"as duas lojas reconhecidas pelo nome, marcadas ({marcados})")
        await pg.click("#cupAdd")
        await pg.wait_for_timeout(300)
        meus = await pg.evaluate("() => JSON.parse(localStorage.getItem('ofertas-bairro:v3')).cupons_meus.map((c) => c.rede + ':' + c.beneficio + ':' + (c.codigo || ''))")
        check("atacadao:R$ 10 acima de R$ 150:MEUATAC10" in meus and "raia:15% em Neutrogena:" in meus, f"Guardar guarda os dois cupons, com o código ({meus})")
        await abre_acoes(pg.locator("#mp-lojas li.row", has=pg.locator('input[data-rede="panvel"]')))
        await avisa('[data-testar="panvel"]', "No Home Assistant, este botão testa o preço desta loja na hora.")
        await avisa('[data-clube-ben="panvel"]', "No Home Assistant, a IA procura os benefícios do clube desta loja.")

        # ----- a Memória da IA, o Testar a IA, a cor, a planilha e a Conversa falada no exemplo -----
        await abrir_mais(pg, "integracoes")
        await espera(pg, "() => document.querySelectorAll('#memLista [data-mem]').length === 1")
        check("O café é sempre o da marca azul" in await pg.text_content("#memLista"), "a Memória da IA do exemplo")
        await pg.fill("#memTexto", "oi")
        await avisa("#memSalvar", "Escreva o que é para lembrar.")
        await pg.fill("#memTexto", "Ana não come glúten")
        await pg.click("#memSalvar")
        await espera(pg, "() => document.querySelectorAll('#memLista [data-mem]').length === 2")
        check("Ana não come glúten" in await pg.text_content("#memLista") and await pg.input_value("#memTexto") == "", "Adicionar na memória põe a frase e limpa o campo")
        await pg.click("#memLista [data-mem] >> nth=0")
        await espera(pg, "() => document.querySelectorAll('#memLista [data-mem]').length === 1")
        check("O café é sempre" not in await pg.text_content("#memLista"), "a lixeira apaga a frase")
        await pg.click("#iaTestar")
        await espera(pg, "() => document.getElementById('iaBuscaSt').textContent === 'Pronta para buscar ofertas.'")
        check(await pg.text_content("#iaFotosSt") == "Pronta para ler fotos.", "Verificar de novo testa a IA de fotos e a de busca")
        await abrir_mais(pg, "aparencia")
        await pg.click('#mp-aparencia [data-v="azul"]')
        await espera(pg, "() => document.documentElement.getAttribute('data-cor') === 'azul'")
        check(await pg.evaluate("() => JSON.parse(localStorage.getItem('ofertas-bairro:v3')).cor") == "azul", "escolher o Azul pinta o app e fica guardado no exemplo")
        await abrir_mais(pg, "dados")
        await pg.set_input_files("#impArq", {"name": "lista.xlsx", "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "buffer": b"PK\x03\x04"})
        await espera(pg, "() => document.getElementById('impMsg').textContent !== ''")
        check(await pg.text_content("#impMsg") == "No Home Assistant, a planilha do Exportar volta para a lista.", "a planilha no Importar diz o que faria")
        await pg.click('.cab-topo [data-acao="chat"]')
        await pg.click("#chatMic")
        await espera(pg, "() => document.getElementById('chatMicN') && document.getElementById('chatMicN').textContent === 'Pronto'")
        await pg.wait_for_timeout(600)
        await pg.click("#chatMic")
        await espera(pg, "() => document.getElementById('chatTxt').value === 'Onde a compra fica mais barata?'")
        check(await pg.locator("#chatEnv").is_visible(), "falar na Conversa: a fala de mentira vai para a caixa, pronta para enviar")
        await pg.click("#chatEnv")
        await espera(pg, "() => document.querySelectorAll('.cm.ia:not(.pensando)').length >= 1")
        check((await pg.locator(".cm.eu").last.text_content()) == "Onde a compra fica mais barata?", "e o Enviar manda a pergunta, que a IA do exemplo responde")
        check(pg.erros == [], f"sem erros na página ({pg.erros})")

        await b.close()
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
