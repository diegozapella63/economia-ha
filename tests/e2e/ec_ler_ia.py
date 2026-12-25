# EconomIA 0.19.0: Ler com IA, com o Home Assistant falso: Colar mensagem (itens, "Já na lista", quantidade, ajustar o
# nome e desmarcar antes de adicionar), Escolher fotos (miniaturas, tirar uma, anexos para a IA de fotos), erro da IA,
# Falar com o microfone falso do Chromium (fala para texto do HA → a IA separa os itens), o encarte ou print de preços
# na tela Ofertas (as ofertas entram) e os prints da carteira de cupons do app em Mais › Lojas.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, Erro, HAFalso, abrir_mais, categoria, check, espera, estado, fecha_janela, novo_item, pagina, png_codigo, resumo

IMG = png_codigo("7891000100103", modulo=2, altura=80, fundo=(400, 300))
OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "lista": [], "categorias": [
    categoria("mercados", [("merc-giassi", "Giassi", 1.0)]), categoria("farmacias", [("farm-panvel", "Panvel", 1.2)])]}


def ler_lista(corpo):
    t = corpo["instructions"]
    if corpo.get("attachments"):
        return {"itens": [{"produto": "Arroz Tio João 5 kg", "quantidade": "2"}]}
    if "quebrar" in t:
        return Erro(500, "Internal Server Error")
    return {"itens": [{"produto": "leite integral", "quantidade": "2"}, {"produto": "Lysoform"}, {"produto": "Pão de forma"}]}


async def main():
    ha = HAFalso()
    ha.tarefa_ia("ai_task.claude", "Claude")
    ha.estados["stt.home_assistant_cloud"] = estado("stt.home_assistant_cloud", "unknown", friendly_name="Home Assistant Cloud")
    ha.pipelines = {"pipelines": [{"id": "p1", "name": "Casa", "stt_engine": "stt.home_assistant_cloud", "stt_language": "pt-BR"}], "preferred_pipeline": "p1"}
    ha.responde_ia("foto ou mensagem", ler_lista)
    ha.responde_ia("lista de compras falada", {"itens": [{"produto": "Café 500 g", "quantidade": "2"}, {"produto": "Detergente"}]})
    ha.responde_ia(("Ler os encartes", "Mercado Solaris"), {"validade": None, "ofertas": [{"produto": "Café Pilão 500 g", "preco": 15.98}, {"produto": "Picanha kg", "preco": 59.9, "unidade": "kg"}],
                                              "lista": [{"item": 2, "precos": [{"preco": 15.98}]}]})
    ha.responde_ia("cupons de desconto", {"cupons": [{"loja": "Panvel", "beneficio": "20% em Colgate", "condicao": "Ativado no app", "valido_ate": "2099-01-31"},
                                             {"loja": "Loja Desconhecida", "codigo": "X10", "beneficio": "R$ 10 acima de R$ 80"}]})
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"], "ia": {"fotos": "ai_task.claude"},
           "lista": [{"produto": "Leite integral"}, {"produto": "Café Pilão 500 g"}]}
    with App(cfg, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS), ha=ha) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"], permissoes=["microphone", "camera"])
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await pg.click('.tabbar [data-view="lista"]')
            # ----- Colar mensagem (1.108.0: um dos quadrinhos da janela Novo item) -----
            await novo_item(pg)
            await pg.click("#textoBtn")
            check(await pg.locator("#fotoTxt").is_visible() and await pg.locator("#fotoLer").is_visible(), "Colar mensagem abre o campo")
            await pg.click("#fotoLer")
            check(await pg.text_content("#fotoMsg") == "Cole o texto da mensagem.", "sem texto: pede o texto")
            await pg.fill("#fotoTxt", "Amor, compra 2 leites, Lysoform e pão de forma. Bjs")
            await pg.click("#fotoLer")
            check(await pg.text_content("#fotoMsg") == "A IA está lendo…" and await pg.is_disabled("#fotoLer"), "lendo")
            await espera(pg, "() => document.querySelectorAll('#fotoItens li').length === 3")
            check(await pg.text_content("#fotoMsg") == "Achei 3 itens. Confira, ajuste o nome se precisar e adicione.", "achou 3 itens")
            leite = pg.locator("#fotoItens li").nth(0)
            check((await leite.inner_text()).upper().count("JÁ NA LISTA") == 1 and await leite.locator("input[type=checkbox]").is_disabled(), "o leite já está na lista")
            check(await leite.locator(".qtd").count() == 0 and await pg.locator("#fotoItens li .qtd b").all_inner_texts() == ["1", "1"], "1.144.0: o − e + só no que vai entrar")
            check('"""Amor, compra 2 leites, Lysoform e pão de forma. Bjs"""' in ha.chamadas_ia[-1]["instructions"], "o texto colado vai para a IA")
            await pg.locator("#fotoBox").screenshot(path=SHOTS + "/ecia-mensagem.png")
            await pg.locator("#fotoItens li").nth(1).locator("textarea").fill("Lysoform Original 500 ml")
            ta = pg.locator("#fotoItens li").nth(0).locator("textarea")
            check(await ta.evaluate("(e) => e.scrollHeight <= e.clientHeight + 2"), "1.20.0: o nome do item à vista, inteiro (a caixa cresce com o texto)")
            await pg.locator("#fotoItens li").nth(2).locator("input[type=checkbox]").uncheck()
            await pg.click("#fotoAdd")
            await pg.wait_for_timeout(800)
            check(await pg.text_content("#toast") == "1 item entrou na lista. Os preços aparecem depois da próxima busca." and await pg.locator("#janela").is_hidden(), "adicionado; a janela fecha")
            nomes = [i["produto"] for i in app.config_salva()["lista"]]
            check("Lysoform Original 500 ml" in nomes and "Pão de forma" not in nomes and nomes.count("Leite integral") == 1, f"o nome ajustado entra, o desmarcado não ({nomes})")
            check(await pg.locator("#fotoBox").is_hidden(), "a caixa fecha")
            # ----- Escolher fotos -----
            await novo_item(pg)
            await pg.set_input_files("#fotoArq", [{"name": "a.png", "mimeType": "image/png", "buffer": IMG}, {"name": "b.png", "mimeType": "image/png", "buffer": IMG}])
            await espera(pg, "() => document.querySelectorAll('#fotoPrev .foto-th').length === 2")
            check(await pg.text_content("#fotoMsg") == "", "2 fotos escolhidas (sem aviso redundante)")
            await pg.click('#fotoPrev .foto-rm[data-i="1"]')
            check(await pg.locator("#fotoPrev .foto-th").count() == 1 and await pg.text_content("#fotoMsg") == "", "tirar uma foto")
            await pg.locator("#fotoBox").screenshot(path=SHOTS + "/ecia-fotos.png")
            await pg.click("#fotoLer")
            await espera(pg, "() => /Arroz/.test(document.getElementById('fotoItens').innerHTML)")
            c = ha.chamadas_ia[-1]
            check(c["entity_id"] == "ai_task.claude" and len(c["attachments"]) == 1 and c["attachments"][0]["media_content_type"] == "image/jpeg",
                  "a foto vai reduzida, em JPEG, para a IA de fotos")
            check("1 imagem(ns) em anexo" in c["instructions"], "o pedido diz quantas fotos")
            # 1.144.0 (a revisão final: a tela dizia «Qtd. 2» e o item entrava com 1): a quantidade lida no − e +, e é ela que entra
            qt = pg.locator("#fotoItens li .qtd")
            check(await qt.locator("b").inner_text() == "2", "a quantidade lida na foto")
            await qt.locator('[data-fq="1"]').click()
            await qt.locator('[data-fq="1"]').click()
            await qt.locator('[data-fq="-1"]').click()
            await pg.locator("#fotoBox").screenshot(path=SHOTS + "/ecia-quantidade.png")
            await pg.click("#fotoAdd")
            await pg.wait_for_timeout(800)
            arroz = [i for i in app.config_salva()["lista"] if i["produto"] == "Arroz Tio João 5 kg"]
            check(arroz and arroz[0].get("qtd") == 3, f"o item da foto entrou, com a quantidade da tela ({arroz})")
            # ----- erro da IA -----
            await novo_item(pg)
            await pg.click("#textoBtn")
            await pg.fill("#fotoTxt", "quebrar tudo")
            await pg.click("#fotoLer")
            await espera(pg, "() => document.getElementById('fotoMsg').classList.contains('err')")
            check(await pg.text_content("#fotoMsg") == "A IA não respondeu. Tente de novo.", "erro da IA aparece")
            check(not await pg.is_disabled("#fotoLer"), "dá para tentar de novo")
            await pg.click("#textoBtn")  # 1.109.0: o quadrinho fecha a caixa (sem o Fechar)
            check(await pg.locator("#fotoBox").is_hidden(), "o Colar mensagem fecha no mesmo quadrinho")
            # ----- Falar -----
            await espera(pg, "() => !document.getElementById('falarBtn').hidden")
            check(await pg.locator(".cab-topo .mic-top.so-voz").is_visible(), "o microfone aparece no alto (o HA tem fala para texto)")
            # 1.107.0 (o dono: "no economia acho que o chat e o falar também estão fora do padrão, dos outros apps"): o Falar abre
            # a janela Falar, como nos outros apps: o título com o ícone, o círculo e, embaixo, só o Pronto verde
            await pg.click("#falarBtn")
            await espera(pg, "() => /Ouvindo/.test(document.getElementById('vozEstado').textContent)")
            jn = await pg.evaluate("""() => [!document.getElementById('janela').hidden, document.getElementById('jnTitTxt').textContent, document.querySelectorAll('#jnIc svg').length,
                !!document.querySelector('#jnCorpo #vozBox'), [...document.querySelectorAll('#jnCorpo button.btn, #jnCorpo .ghost')].map((b) => b.textContent.trim()),
                getComputedStyle(document.getElementById('vozPronto')).backgroundColor, Math.round(document.getElementById('vozPronto').getBoundingClientRect().height)]""")
            check(jn[:5] == [True, "Falar", 1, True, ["Pronto"]] and jn[5] == "rgb(26, 127, 55)" and jn[6] == 50, f"a janela Falar, com o ícone, o círculo e só o Pronto verde ({jn})")
            check(await pg.locator("#vozBox .vz-ok").is_visible() and await pg.locator("#vozBox .vz-mic").is_hidden(), "gravando: o botão vira o de pronto")
            await pg.locator("#vozBox").screenshot(path=SHOTS + "/ecia-ouvindo.png")
            await pg.screenshot(path=SHOTS + "/ecia-falar-janela.png")
            # o Voltar gravando só para de gravar; o seguinte fecha a janela
            await pg.go_back()
            await espera(pg, "() => !/Ouvindo/.test(document.getElementById('vozEstado').textContent)")
            check(not await pg.locator("#janela").is_hidden(), "o Voltar gravando: para, e a janela fica")
            await pg.go_back()
            # 1.108.0: aberto do Novo item, ele volta (com a entrada dele no histórico)
            await espera(pg, "() => !document.getElementById('janela').hidden && document.getElementById('jnTitTxt').textContent === 'Novo item'")
            check(await pg.evaluate("() => !!(history.state && history.state.janela && !history.state.gravando)") and await pg.locator("#fotoBox #vozBox").count() == 1
                  and await pg.locator("#fotoBox").is_hidden(), "o segundo Voltar fecha a janela Falar e o Novo item volta; o círculo volta para ele, com a caixa fechada")
            # o X gravando fecha a janela e tira as duas entradas do histórico (1.144.0: com o que já estava escrito no Item)
            await pg.fill("#novoItem", "Granola")
            await pg.click("#falarBtn")
            await espera(pg, "() => /Ouvindo/.test(document.getElementById('vozEstado').textContent)")
            await pg.click("#jnX")
            await espera(pg, "() => document.getElementById('jnTitTxt').textContent === 'Novo item'")
            await pg.wait_for_timeout(400)
            check(await pg.evaluate("() => !!(history.state && history.state.janela && !history.state.gravando)") and await pg.locator("#janela").is_visible(),
                  "o X gravando: fecha o Falar, o Novo item volta, e não sobra entrada da gravação no histórico")
            check(await pg.input_value("#novoItem") == "Granola", "o que já estava escrito no Item continua na volta do Falar")
            await pg.fill("#novoItem", "")
            # o Pronto: fecha a janela, e o que foi dito vai para o Adicionar item
            await pg.click("#falarBtn")
            await espera(pg, "() => /Ouvindo/.test(document.getElementById('vozEstado').textContent)")
            await pg.wait_for_timeout(1500)
            await pg.click("#vozPronto")
            await espera(pg, "() => document.getElementById('jnTitTxt').textContent === 'Novo item' && !!document.querySelector('#jnCorpo #fotoBox:not([hidden])')")
            await pg.wait_for_timeout(400)
            check(await pg.evaluate("() => !!(history.state && history.state.janela && !history.state.gravando)"), "o Pronto fecha o Falar; o Novo item volta com o que foi dito, sem sobrar entrada da gravação")
            await espera(pg, "() => !document.getElementById('vozOuvido').hidden")
            check(await pg.text_content("#vozOuvido span") == "“leite integral e café”", "mostra o que ouviu")
            await espera(pg, "() => /Detergente/.test(document.getElementById('fotoItens').innerHTML)")
            stt = ha.pedidos_de("/api/stt/")[-1]
            check(stt[1] == "/api/stt/stt.home_assistant_cloud" and len(stt[3]) >= 16000 * 2 * 1 and "sample_rate=16000" in stt[2]["X-Speech-Content"],
                  f"o áudio PCM vai para a fala para texto do assistente preferido ({len(stt[3])} bytes)")
            check(ha.chamadas_ia[-1]["task_name"] == "EconomIA: Ler a lista de compras falada" and "leite integral e café" in ha.chamadas_ia[-1]["instructions"], "a IA separa os itens da fala")
            await pg.locator("#fotoBox").screenshot(path=SHOTS + "/ecia-falar.png")
            await fecha_janela(pg)
            # ----- encarte ou print de preços (Ofertas) -----
            await pg.click('.tabbar [data-view="ofertas"]')
            await pg.set_input_files("#encArq", [{"name": "enc.png", "mimeType": "image/png", "buffer": IMG}])
            await espera(pg, "() => !document.getElementById('encBox').hidden")
            check(await pg.text_content("#encMsg") == "1 foto. Diga de qual loja é e toque em Ler com IA.", "encarte escolhido")
            await pg.click("#encLer")
            check(await pg.text_content("#encMsg") == "Diga de qual loja é o encarte.", "pede a loja")
            # 1.8.0: as lojas sugeridas no visual do app, logo abaixo do campo (nada de <datalist>, a lista do celular)
            check(await pg.evaluate("() => document.querySelectorAll('datalist, input[list]').length") == 0, "sem <datalist> na página")
            # no celular o app não põe o foco no campo sozinho (o teclado abriria): as sugestões vêm no toque
            await pg.locator("#encLoja").tap()
            await espera(pg, "() => document.querySelector('#encBox .sug-box')")
            sug = [t.strip() for t in await pg.locator("#encBox .sug-op").all_inner_texts()]
            check("Giassi" in sug and len(sug) <= 6, f"no campo, as lojas de mercado ({sug})")
            junto = await pg.evaluate("() => [document.getElementById('encLoja').getBoundingClientRect(), document.querySelector('#encBox .sug-box').getBoundingClientRect()].map((r) => [r.left, r.right, r.top, r.bottom])")
            check(0 <= junto[1][2] - junto[0][3] <= 12 and abs(junto[1][0] - junto[0][0]) < 2 and abs(junto[1][1] - junto[0][1]) < 2, f"embaixo do campo, da mesma largura ({junto})")
            await pg.fill("#encLoja", "xyz")
            check(await pg.locator("#encBox .sug-box").count() == 0, "nada combina: some")
            await pg.fill("#encLoja", "GIA")
            check([t.strip() for t in await pg.locator("#encBox .sug-op").all_inner_texts()] == ["Giassi"], "combina sem diferença de maiúsculas")
            await pg.locator("#encBox").screenshot(path=SHOTS + "/ecia-sugestoes.png")
            await pg.locator("#encBox .sug-op").first.tap()
            await pg.wait_for_timeout(400)
            check(await pg.input_value("#encLoja") == "Giassi" and await pg.locator("#encBox .sug-box").count() == 0, "tocar preenche o campo e fecha")
            check(await pg.text_content("#encMsg") == "Diga de qual loja é o encarte.", "o toque não cai no botão de baixo")
            await pg.fill("#encLoja", "Mercado Solaris")
            await pg.click("#encLer")
            await espera(pg, "() => /Li 2 ofertas/.test(document.getElementById('encMsg').textContent)")
            check(await pg.text_content("#encMsg") == "Li 2 ofertas do Mercado Solaris. 1 item da sua lista ganhou preço: Café Pilão 500 g.", f"resultado do encarte ({await pg.text_content('#encMsg')})")
            await espera(pg, "() => /Picanha/.test(document.getElementById('deals').textContent)")
            check("Mercado Solaris" in await pg.text_content("#deals"), "a loja do encarte entra nas Ofertas")
            # 1.151.0: com uma loja só, o Filtros não pergunta qual (fica o Só o que está na lista)
            check(await pg.locator("#filters [data-loja]").count() == 0 and await pg.locator("#ofSoLista").count() == 1, "com uma loja só, nenhum botão de loja no Filtros")
            await pg.locator("#v-ofertas").screenshot(path=SHOTS + "/ecia-encarte.png")
            # ----- prints da carteira de cupons -----
            await abrir_mais(pg, "lojas")
            # 1.107.0 (o dono: "Aqui nos cupons ter opção de tirar a foto"): o Tirar foto é a câmera do app, que fica aberta
            # para o próximo print até o Pronto; ao lado, o Escolher prints
            fontes = await pg.evaluate("() => [...document.querySelectorAll('#cupMeus .cup-fontes > *')].map((b) => [b.textContent.trim(), !!b.querySelector('svg'), Math.round(b.getBoundingClientRect().height)])")
            check(fontes == [["Tirar foto", True, 50], ["Escolher prints", True, 50]], f"o Tirar foto e o Escolher prints, com o ícone ({fontes})")
            await pg.click("#cupFoto")
            await espera(pg, "() => !document.getElementById('codCamUI').hidden && document.getElementById('codVideo').readyState >= 2")
            check(await pg.locator("#codCamGal").is_hidden() and await pg.get_attribute("#codCamUI", "aria-label") == "Tirar foto", "a câmera do app, sem o Escolher foto do código")
            await pg.click("#codCamFoto")
            await espera(pg, "() => !document.getElementById('codCamPronto').hidden")
            await pg.click("#codCamFoto")
            await espera(pg, "() => /^2 fotos/.test(document.getElementById('codCamDica').textContent)")
            check(await pg.locator("#codCamUI").is_visible(), "a câmera fica aberta para o próximo print")
            await pg.click("#codCamPronto")
            await espera(pg, "() => document.getElementById('codCamUI').hidden && document.querySelectorAll('#cupPrev .foto-th').length === 2")
            check(await pg.text_content("#cupMsg") == "2 prints. Junte todos e toque em Digitalizar com IA.", "as duas fotos nos prints, prontas para ler")
            document_hist = await pg.evaluate("() => !!(history.state && history.state.cam)")
            check(not document_hist, "o Pronto tira a entrada da câmera do histórico")
            await pg.click("#cupFechar")
            await pg.set_input_files("#cupArq", [{"name": "cup.png", "mimeType": "image/png", "buffer": IMG}])
            await espera(pg, "() => !document.getElementById('cupBox').hidden")
            await pg.click("#cupLer")
            await espera(pg, "() => document.querySelectorAll('#cupItens li').length === 2")
            check(await pg.text_content("#cupMsg") == "Achei 2 cupons. Confira a loja de cada um e guarde.", "achou os cupons")
            linhas = pg.locator("#cupItens li")
            check(await linhas.nth(0).locator("select").input_value() == "farm-panvel" and await linhas.nth(0).locator("input[type=checkbox]").is_checked(), "a loja conhecida já vem marcada")
            check(await linhas.nth(1).locator("select").input_value() == "" and not await linhas.nth(1).locator("input[type=checkbox]").is_checked(), "a desconhecida pede a loja")
            await linhas.nth(1).locator("select").select_option("merc-giassi")
            check(await linhas.nth(1).locator("input[type=checkbox]").is_checked(), "escolher a loja marca o cupom")
            await pg.locator("#cupMeus").screenshot(path=SHOTS + "/ecia-cupons.png")
            await pg.click("#cupAdd")
            await pg.wait_for_timeout(800)
            meus = app.config_salva().get("cupons_meus") or []
            check(sorted((c["rede"], c["beneficio"], c.get("codigo")) for c in meus) == [("farm-panvel", "20% em Colgate", None), ("merc-giassi", "R$ 10 acima de R$ 80", "X10")],
                  f"os cupons guardados ({meus})")
            check(await pg.locator("#cupLista li").count() == 2, "aparecem na lista de cupons")
            # 1.144.0 (a revisão final): o Apagar do cupom era uma palavra sublinhada; agora, o botão vermelho da lixeira, com o Desfazer
            lix = pg.locator("#cupLista .mem-del")
            med = await lix.evaluate_all("(bs) => bs.map((b) => { const r = b.getBoundingClientRect(), c = getComputedStyle(b); return [Math.round(r.width), Math.round(r.height), !!b.querySelector('svg'), c.borderTopColor === c.color || c.borderTopWidth, (b.getAttribute('aria-label') || '').indexOf('Apagar o cupom ') === 0]; })")
            check(len(med) == 2 and all(m[0] == 44 and m[1] == 44 and m[2] and m[4] for m in med), f"cada cupom com a lixeira de 44 px ({med})")
            await lix.nth(0).click()
            await pg.wait_for_timeout(700)
            check(len(app.config_salva().get("cupons_meus") or []) == 1 and "Cupom apagado" in await pg.text_content("#toast"), "apaga, com o aviso")
            await pg.click("#toast button")
            await espera(pg, "() => document.querySelectorAll('#cupLista li').length === 2")
            for _ in range(40):  # a gravação, com o computador ocupado, pode levar mais que um instante
                if len(app.config_salva().get("cupons_meus") or []) == 2:
                    break
                await pg.wait_for_timeout(100)
            check(len(app.config_salva().get("cupons_meus") or []) == 2, f"o Desfazer traz o cupom de volta ({app.config_salva().get('cupons_meus')})")
            # o vencido no fim, em Vencidos (N), recolhido (antes, a lista abria por ele)
            c = app.api("GET", "/api/estado")["config"]
            app.api("PUT", "/api/config", dict(c, cupons_meus=c["cupons_meus"] + [{"id": "meu-velho", "rede": "merc-giassi", "beneficio": "Brinde antigo", "codigo": None, "valido_ate": "2026-01-10"}]))
            await pg.reload()
            await pg.wait_for_timeout(1000)
            await abrir_mais(pg, "lojas")
            v = await pg.evaluate("() => { const d = document.querySelector('#cupVenc details'); return [document.getElementById('cupLista').textContent.indexOf('Brinde antigo') < 0, !!d && !d.open && d.querySelector('summary').textContent.trim(), !!d && d.textContent.indexOf('Brinde antigo') > 0]; }")
            check(v == [True, "Vencidos (1)", True], f"o vencido no fim, em Vencidos (1), recolhido ({v})")
            # sem a IA (que lê os prints), os cupons guardados continuam ali, sem os botões dela; sem nenhum, o cartão some
            c = app.api("GET", "/api/estado")["config"]
            for guardados in (c["cupons_meus"], []):
                c = app.api("GET", "/api/estado")["config"]
                app.api("PUT", "/api/config", dict(c, usar_ia=False, cupons_meus=guardados))
                await pg.reload()
                await pg.wait_for_timeout(1000)
                await abrir_mais(pg, "lojas")
                v = [await pg.locator("#cupSec").is_visible(), await pg.locator("#cupFoto").is_visible(), await pg.locator("#cupLista li").count()]
                check(v == ([True, False, 2] if guardados else [False, False, 0]), f"sem a IA, com {len(guardados)} guardados ({v})")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
