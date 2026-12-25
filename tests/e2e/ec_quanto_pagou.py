# EconomIA 1.152.0 (a ideia aprovada EC-R42): o aviso do Comprei hoje ganha o Quanto pagou?: a janela com o preço da loja escolhida
# já preenchido (o de cada um, com 2 ou mais), a loja em botões e o Salvar, sem abrir o teclado sozinho. O preço vai para o
# Histórico de preços do item e o total para o gasto do mês; o Desfazer tira os dois; sem conexão, o preço vai quando ela volta.
# Casa inventada; 390 px claro, 1280 px escuro e 320 px claro.
import asyncio
import datetime
import zoneinfo

from playwright.async_api import async_playwright

from base_e2e import CEP, App, avisou, categoria, check, espera, fecha_janela, ouve_avisos, pagina, resumo, shot

HOJE = datetime.datetime.now(zoneinfo.ZoneInfo("America/Sao_Paulo")).date().isoformat()
LEITE, CAFE, PAO = "Leite integral Vale Verde 1 L", "Café Serra Azul 500 g", "Pão francês"
OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-solaris", "Mercado Solaris", 0.8), ("merc-lume", "Mercado Lume", 1.4), ("merc-bom", "Bom Dia Supermercados", 2.1)]),
    categoria("farmacias", [("farm-lar", "Farmácia Lar", 0.5)])],
    "lista": [{"produto": LEITE, "precos": {"merc-solaris": 4.5, "merc-lume": 4.9}}, {"produto": CAFE, "precos": {"merc-solaris": 18.9, "merc-lume": 21.5}}]}


def config():
    return {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias", "online"], "lista": [{"produto": LEITE, "qtd": 6}, {"produto": CAFE}, {"produto": PAO}]}


async def comprei(pg, nome):
    await ouve_avisos(pg)
    await pg.locator("#wish .item", has_text=nome).locator("[data-comprei]").click()
    await espera(pg, "() => !document.getElementById('toast').hidden && !!document.getElementById('toastMais')")


async def quanto(pg):
    await pg.click("#toastMais")
    await espera(pg, "() => !document.getElementById('janela').hidden && !!document.getElementById('pagoForm')")


async def grava(cond, s=8):
    for _ in range(int(s * 10)):
        if cond():
            return True
        await asyncio.sleep(0.1)
    return False


async def main():
    async with async_playwright() as p:
        for largura, escuro in ((390, False), (1280, True), (320, False)):
            tag = f"{largura} px"
            with App(config(), buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
                pagos = lambda: app._salvo("pagos.json")  # noqa: E731, B023
                gastos = lambda: (app._salvo("gastos.json").get("dias") or {}).get(HOJE, [])  # noqa: E731, B023
                compras = lambda nome: next(i for i in app.config_salva()["lista"] if i["produto"] == nome).get("compras") or []  # noqa: E731, B023
                b, pg = await pagina(p, largura=largura, altura=844 if largura < 1000 else 900, escuro=escuro, toque=largura < 1000, abertos=True)
                await pg.goto(app.url)
                await pg.wait_for_selector("[data-comprei]")

                # o aviso: os dois botões inteiros, lado a lado, dentro da tela
                await comprei(pg, LEITE)
                g = await pg.evaluate("""() => { const t = document.getElementById('toast').getBoundingClientRect(), bs = [...document.querySelectorAll('#toast button')].map((x) => x.getBoundingClientRect());
                  return {rot: [...document.querySelectorAll('#toast button')].map((x) => x.textContent.trim()), ic: document.querySelectorAll('#toast button svg').length, dentro: t.left >= 0 && t.right <= innerWidth && bs.every((r) => r.left >= t.left && r.right <= t.right),
                    linha: Math.abs(bs[0].top - bs[1].top) < 1, alto: Math.min(...bs.map((r) => r.height)),
                    toque: [...document.querySelectorAll('#toast button')].every((x) => { const r = x.getBoundingClientRect(), m = r.left + r.width / 2; return [r.top - 6, r.bottom + 6].every((y) => x.contains(document.elementFromPoint(m, y))); })}; }""")
                check(" ".join((await pg.text_content("#toast")).split()) == f"Comprado: {LEITE} Quanto pagou? Desfazer", f"{tag}: lido em voz alta, cada parte separada")
                check(await avisou(pg, f"Comprado: {LEITE}") == f"Comprado: {LEITE}" and g["rot"] == ["Quanto pagou?", "Desfazer"] and g["ic"] == 2, f"{tag}: o aviso com os dois botões ({g['rot']})")
                check(g["dentro"] and g["linha"] and g["alto"] >= 32 and g["toque"], f"{tag}: numa linha, dentro da tela, fáceis de tocar ({g})")
                await shot(pg, f"pago-aviso-{largura}")

                # a janela: o preço da loja mais barata, a loja marcada, as outras em volta, sem o teclado
                await quanto(pg)
                g = await pg.evaluate("""() => { semCorte.conferir(document); const c = document.getElementById('jnCorpo'), r = (s) => c.querySelector(s).getBoundingClientRect(), bs = [...c.querySelectorAll('#pagoLojas button')];
                  return {tit: document.getElementById('jnTit').textContent, nome: c.querySelector('#pagoForm > .hint').textContent, tits: [...c.querySelectorAll('.jn-tit')].map((x) => x.textContent.trim()), v: c.querySelector('#pagoPreco').value,
                    vezes: c.querySelector('#pagoVezes').textContent.replace(/\\u00a0/g, ' '), lojas: bs.map((x) => x.textContent.trim()), marcada: bs.filter((x) => x.getAttribute('aria-pressed') === 'true').map((x) => x.textContent.trim()),
                    outra: c.querySelector('#pagoOutra').hidden, foco: document.activeElement.tagName, campo: Math.round(r('#pagoPreco').height), salvar: Math.round(r('#pagoSalvar').height), altos: [...new Set(bs.map((x) => Math.round(x.getBoundingClientRect().height)))],
                    vao: Math.round(r('.jn-campo:nth-of-type(2)').top - r('.jn-campo:nth-of-type(1)').bottom), passa: c.scrollWidth <= c.clientWidth, cortados: bs.filter((x) => x.scrollWidth > x.clientWidth + 1).length}; }""")
                check((g["tit"], g["nome"]) == ("Quanto pagou?", LEITE) and g["tits"] == ["Preço de cada um", "Loja"], f"{tag}: a janela do item ({g['tit']}, {g['tits']})")
                check((g["v"], g["vezes"]) == ("4,50", "6 unidades: R$ 27,00"), f"{tag}: o preço de cada um, e o das 6 ({g['v']}, {g['vezes']})")
                check(g["lojas"] == ["Mercado Solaris", "Mercado Lume", "Bom Dia Supermercados", "Outra"] and g["marcada"] == ["Mercado Solaris"], f"{tag}: a loja marcada, sem a farmácia ({g['lojas']}, {g['marcada']})")
                check(g["outra"] and g["foco"] not in ("INPUT", "TEXTAREA"), f"{tag}: nada abre o teclado sozinho ({g['foco']})")
                check((g["campo"], g["salvar"]) == (50, 50) and min(g["altos"]) >= 50 and g["vao"] == 18 and g["passa"] and not g["cortados"], f"{tag}: as medidas da família ({g})")
                await shot(pg, f"pago-janela-{largura}")

                # o preço acompanha a loja até a pessoa escrever o dela
                await pg.click('#pagoLojas [data-ploja="merc-lume"]')
                check(await pg.input_value("#pagoPreco") == "4,90", f"{tag}: na outra loja, o preço dela")
                await pg.fill("#pagoPreco", "5,10")
                await pg.click('#pagoLojas [data-ploja="merc-solaris"]')
                await pg.click('#pagoLojas [data-ploja="merc-lume"]')
                vezes = (await pg.text_content("#pagoVezes")).replace("\xa0", " ")
                check(await pg.input_value("#pagoPreco") == "5,10" and vezes == "6 unidades: R$ 30,60", f"{tag}: o que a pessoa escreveu fica ({vezes})")

                # sem o preço, ou sem o nome da outra loja, a frase diz o que falta
                await pg.fill("#pagoPreco", "")
                check(await pg.locator("#pagoVezes").is_hidden(), f"{tag}: sem preço, sem a conta das 6")
                await pg.click("#pagoSalvar")
                check(await pg.inner_text("#pagoErro") == "Escreva quanto pagou, em reais.", f"{tag}: sem o preço, diz o que falta")
                await pg.fill("#pagoPreco", "5,10")
                check(await pg.locator("#pagoErro").is_hidden(), f"{tag}: escrevendo, a frase sai")
                await pg.click('#pagoLojas [data-ploja=""]')
                check(await pg.locator("#pagoOutra").is_visible() and await pg.evaluate("document.activeElement.id") != "pagoOutra", f"{tag}: a Outra mostra o campo, sem o teclado")
                await pg.click("#pagoSalvar")
                check(await pg.inner_text("#pagoErro") == "Escreva o nome da loja.", f"{tag}: sem o nome da loja, diz o que falta")

                # fechada sem salvar, pergunta; descartada, o aviso volta com o Desfazer
                await ouve_avisos(pg)
                await fecha_janela(pg)
                await espera(pg, "() => !document.getElementById('toast').hidden && !!document.getElementById('toastMais')")
                check(await avisou(pg, f"Comprado: {LEITE}") == f"Comprado: {LEITE}" and pagos() == {}, f"{tag}: fechada sem salvar, o aviso volta e nada foi guardado")

                # salvo: o preço no histórico do item, o total no gasto do dia; o Desfazer tira os três
                await quanto(pg)
                await pg.click('#pagoLojas [data-ploja="merc-lume"]')
                await pg.fill("#pagoPreco", "5,10")
                await ouve_avisos(pg)
                await pg.press("#pagoPreco", "Enter")
                await espera(pg, "() => document.getElementById('janela').hidden")
                txt = await avisou(pg, f"{LEITE}: R$ 30,60 em Mercado Lume")
                check(txt == f"{LEITE}: R$ 30,60 em Mercado Lume" and await pg.locator("#toastMais").count() == 0 and await pg.locator("#selDesfazer").is_visible(), f"{tag}: diz o que guardou ({txt})")
                check(list(pagos().values()) == [[[HOJE, 5.1, "Mercado Lume"]]] and [(x["total"], x["fonte"]) for x in gastos()] == [(30.6, "item")], f"{tag}: no histórico do item e no gasto ({pagos()}, {gastos()})")
                check(await grava(lambda: compras(LEITE) == [HOJE]), f"{tag}: a compra de hoje")
                await shot(pg, f"pago-guardado-{largura}")
                await pg.click("#selDesfazer")
                check(await grava(lambda: pagos() == {} and not gastos() and not compras(LEITE)), f"{tag}: o Desfazer tira a compra, o preço e o gasto ({pagos()}, {gastos()}, {compras(LEITE)})")

                # o aviso que chega sozinho (a busca que acabou, outro aparelho) não passa por cima do que tem os botões
                await comprei(pg, CAFE)
                await grava(lambda: compras(CAFE) == [HOJE])
                await pg.evaluate("() => { window._antes = document.getElementById('toast').textContent; }")
                app.api("PUT", "/api/config", dict(app.config_salva(), raio_km=6))
                async with pg.expect_response("**/api/estado"):
                    await pg.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
                await pg.wait_for_timeout(400)
                check(await pg.evaluate("() => document.getElementById('toast').textContent === window._antes && !document.getElementById('toast').hidden"), f"{tag}: a mudança de outro aparelho não tira o aviso com os botões")
                await pg.click("#selDesfazer")
                await grava(lambda: not compras(CAFE))

                # um item só, noutra loja, que não está entre as do bairro
                await comprei(pg, CAFE)
                await quanto(pg)
                check([(await x.text_content()).strip() for x in await pg.locator("#jnCorpo .jn-tit").all()] == ["Preço", "Loja"] and await pg.locator("#pagoVezes").is_hidden(), f"{tag}: de um só, Preço")
                await pg.click('#pagoLojas [data-ploja=""]')
                await pg.fill("#pagoOutra", "  Empório   da Esquina ")
                await pg.fill("#pagoPreco", "1.017,9")
                await ouve_avisos(pg)
                await pg.click("#pagoSalvar")
                await espera(pg, "() => document.getElementById('janela').hidden")
                txt = await avisou(pg, f"{CAFE}: R$ 1.017,90 em Empório da Esquina")
                check(txt == f"{CAFE}: R$ 1.017,90 em Empório da Esquina", f"{tag}: a loja escrita, e o preço como se escreve ({txt})")
                check([x[1:] for x in list(pagos().values())[0]] == [[1017.9, "Empório da Esquina"]], f"{tag}: guardado ({pagos()})")
                await pg.click("#selDesfazer")
                await grava(lambda: pagos() == {})

                # o item sem preço nenhum: o campo vazio, a loja opcional
                await comprei(pg, PAO)
                await quanto(pg)
                g = await pg.evaluate("() => [document.getElementById('pagoPreco').value, document.querySelectorAll('#pagoLojas [aria-pressed=\"true\"]').length]")
                check(g == ["", 0], f"{tag}: sem preço, o campo vazio e nenhuma loja marcada ({g})")
                await pg.fill("#pagoPreco", "8")
                await ouve_avisos(pg)
                await pg.click("#pagoSalvar")
                await espera(pg, "() => document.getElementById('janela').hidden")
                check(await avisou(pg, f"{PAO}: R$ 8,00") == f"{PAO}: R$ 8,00" and list(pagos().values()) == [[[HOJE, 8.0, ""]]], f"{tag}: sem a loja também guarda ({pagos()})")
                await pg.click("#selDesfazer")
                await grava(lambda: pagos() == {})

                if largura == 390:
                    # sem conexão: o preço fica neste aparelho e vai quando ela volta; desfeito antes, não vai
                    await pg.wait_for_timeout(600)
                    await pg.context.set_offline(True)
                    await comprei(pg, CAFE)
                    await quanto(pg)
                    await pg.click("#pagoSalvar")
                    await espera(pg, "() => document.getElementById('janela').hidden")
                    fila = "() => JSON.parse(localStorage.getItem('ofertas-bairro:pago-por-salvar') || '[]').length"
                    frase = "Sem conexão. O preço vai quando a conexão voltar."
                    check(await avisou(pg, frase) == frase and await pg.evaluate(fila) == 1, f"{tag}: sem conexão, diz que vai depois")
                    await pg.click("#selDesfazer")
                    check(await pg.evaluate(fila) == 0, f"{tag}: desfeito, sai da fila")
                    await comprei(pg, CAFE)
                    await quanto(pg)
                    await pg.click("#pagoSalvar")
                    await espera(pg, "() => document.getElementById('janela').hidden")
                    await pg.context.set_offline(False)
                    check(await grava(lambda: list(pagos().values()) == [[[HOJE, 18.9, "Mercado Solaris"]]]) and await grava(lambda: compras(CAFE) == [HOJE]), f"{tag}: a conexão volta: o preço e a compra vão ({pagos()}, {compras(CAFE)})")
                    await espera(pg, "() => JSON.parse(localStorage.getItem('ofertas-bairro:pago-por-salvar') || '[]').length === 0")
                    if await pg.locator("#selDesfazer").is_visible():
                        await pg.click("#selDesfazer")
                        check(await grava(lambda: pagos() == {} and not compras(CAFE)), f"{tag}: e o Desfazer tira o que foi depois ({pagos()})")
                    # o servidor recusa: a janela fica, com a frase e o que a pessoa escreveu
                    await pg.route("**/api/pago", lambda r: r.fulfill(status=500, content_type="application/json", body='{"erro": "Não consegui guardar o preço. Tente de novo."}'))
                    await comprei(pg, CAFE)
                    await quanto(pg)
                    await pg.fill("#pagoPreco", "17,30")
                    await pg.click("#pagoSalvar")
                    await espera(pg, "() => !document.getElementById('pagoErro').hidden")
                    check(await pg.inner_text("#pagoErro") == "Não consegui guardar o preço. Tente de novo." and await pg.input_value("#pagoPreco") == "17,30" and await pg.is_enabled("#pagoSalvar"), f"{tag}: o servidor recusou: a frase, e o preço escrito fica")
                    await pg.unroute("**/api/pago")
                    await pg.click("#pagoSalvar")
                    await espera(pg, "() => document.getElementById('janela').hidden")
                    check([x[1] for x in list(pagos().values())[0]] == [17.3], f"{tag}: o Salvar de novo guarda")
                    # no Selecionar: com um item o aviso tem o Quanto pagou?; com dois, só o Desfazer
                    await pg.reload()
                    await pg.wait_for_selector("[data-comprei]")
                    for n in (1, 2):
                        await pg.click("#selBtn")
                        for nome in (LEITE, PAO)[:n]:
                            await pg.locator("#wish .item", has_text=nome).locator(".sel-marca, .item-nome, b").first.click()
                        await ouve_avisos(pg)
                        await pg.click("#selComprei")
                        await espera(pg, "() => !document.getElementById('toast').hidden && !!document.getElementById('selDesfazer')")
                        frase = "1 item comprado hoje" if n == 1 else "2 itens comprados hoje"
                        check(await avisou(pg, frase) == frase and await pg.locator("#toastMais").count() == (1 if n == 1 else 0), f"{tag}: no Selecionar com {n}")
                        await pg.click("#selDesfazer")
                        await pg.wait_for_timeout(500)
                check(not pg.erros, f"{tag}: sem erros na página {pg.erros}")
                await b.close()


asyncio.run(main())
resumo()
