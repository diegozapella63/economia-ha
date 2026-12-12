# EconomIA 1.63.0 (o dono: "Preço do combustível (ANP) no EconomIA. Pode seguir também"): os preços dos postos da cidade
# pela pesquisa semanal da ANP. 1.98.0 (o dono: "deve ir para o padrão que já temos do economia, nova sessão de
# combustiveis… poder configurar se é só gasolina nas configs"): a tela Mais › Combustíveis, um cartão por combustível
# (a média e os postos mais baratos), o Procurar e o Abrir tudo no alto, o cartão Pesquisa da ANP com o Atualizar e, em
# Configurações › Opções › Combustíveis, os que aparecem. Cidade, postos e preços inventados; nada é baixado (em dia).
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, abrir_mais, check, espera, pagina, resumo, shot

LINHAS = [{"posto": "Posto Da Ana Ltda", "bairro": "Centro", "rua": "Rua Das Flores 10", "bandeira": "Branca", "produto": "gasolina", "data": "2026-11-23", "preco": 5.99},
          {"posto": "Posto Do Beto Comércio De Combustíveis Ltda", "bairro": "Glória", "rua": "Rua Do Sol 20", "bandeira": "Branca", "produto": "gasolina", "data": "2026-11-23", "preco": 6.19},
          {"posto": "Posto Da Ana Ltda", "bairro": "Centro", "rua": "Rua Das Flores 10", "bandeira": "Branca", "produto": "etanol", "data": "2026-11-23", "preco": 4.19}]


def antes(S):
    S.gravar_json(S.FOLHETOS, {"_cep": {"cep": "89200000", "cidade": "Exemplópolis", "uf": "EX"}})
    S.gravar_json(S.COMBUSTIVEL, {"cidade": "Exemplópolis", "uf": "EX", "buscado_em": S.agora(), "linhas": LINHAS})


def vazio(S):
    S.gravar_json(S.FOLHETOS, {"_cep": {"cep": "89200000", "cidade": "Exemplópolis", "uf": "EX"}})


CARTOES = "[...document.querySelectorAll('#combCorpo > section h2')].map((h) => h.textContent.trim())"


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": []}
    async with async_playwright() as p:
        with App(cfg, buscar=False, antes=antes) as app:
            for w, escuro in ((390, False), (320, True), (1280, False)):
                pc = w >= 1000
                b, pg = await pagina(p, w, 900 if pc else 844, escuro=escuro, toque=not pc)
                await pg.goto(app.url)
                await pg.wait_for_timeout(1000)
                await abrir_mais(pg, "combustivel", computador=pc)
                await pg.wait_for_selector("#combCorpo .comb-card")
                check(await pg.text_content("#screenTitle") == "Combustíveis", f"{w}: a tela Combustíveis")
                check(await pg.evaluate(CARTOES) == ["Gasolina", "Etanol", "Pesquisa da ANP"], f"{w}: um cartão por combustível e o da ANP")
                gas = (await pg.locator('.comb-card[data-produto="gasolina"]').inner_text()).replace("\u00a0", " ")  # o R$ do Intl vem com o espaço fixo
                check("Média de R$ 6,09 em 2 postos, coleta de 23/11." in gas and "R$ 5,99" in gas and "Posto Da Ana Ltda" in gas and "Centro · Rua Das Flores 10" in gas,
                      f"{w}: a gasolina com a média e os postos ({gas})")
                dica = (await pg.locator("#combHint").inner_text()).strip()
                check(dica == "Postos de Exemplópolis na pesquisa semanal da ANP. Nem todo posto entra toda semana.", f"{w}: de onde vem ({dica})")
                check(await pg.locator('#combHint a.site').get_attribute("href") == "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis", f"{w}: a ANP é um link")
                bt = pg.locator("#combBuscar")
                check((await bt.inner_text()).strip() == "Atualizar" and await bt.locator("svg").count() == 1, f"{w}: o Atualizar com ícone")
                check(round((await bt.bounding_box())["height"]) == 50, f"{w}: o botão com 50 px")
                # o Procurar e o Abrir tudo no alto, na mesma linha
                linha = await pg.evaluate("""() => ['combBusca', 'combDobrar'].map((id) => { const r = document.getElementById(id).getBoundingClientRect(); return [Math.round(r.top + r.height / 2), r.width > 0]; })""")
                check(linha[1][1] and abs(linha[0][0] - linha[1][0]) <= 4, f"{w}: o Procurar e o Fechar tudo na mesma linha ({linha})")
                if pc:
                    pos = await pg.evaluate("[...document.querySelectorAll('#combCorpo > section')].map((s) => { const r = s.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.height)]; })")
                    check(pos[0][0] == pos[1][0] and pos[0][1] == pos[1][1] and pos[2][0] > pos[0][0], f"{w}: dois por linha, da mesma altura, e o da ANP embaixo ({pos})")
                check(not await pg.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{w}: nada passa da largura")
                await shot(pg, f"combustivel-{w}")
                await pg.fill("#combBusca", "glória")
                check(await pg.evaluate(CARTOES) == ["Gasolina", "Pesquisa da ANP"] and "Posto Do Beto" in await pg.inner_text("#combCorpo") and "Posto Da Ana" not in await pg.inner_text("#combCorpo"),
                      f"{w}: o Procurar acha pelo bairro, sem acento")
                await pg.fill("#combBusca", "nada disso")
                check(await pg.locator("#combNada").is_visible(), f"{w}: nada casa: o aviso")
                await pg.fill("#combBusca", "")
                await pg.click("#combDobrar")
                check(await pg.locator("#combCorpo .comb-card.fechada").count() == 2, f"{w}: o Fechar tudo fecha os cartões")
                await pg.click("#combDobrar")
                await bt.click()
                await pg.wait_for_timeout(600)
                check(await pg.locator("#combCorpo .comb-card").count() == 2, f"{w}: em dia, o Atualizar não muda nada")
                check(not pg.erros, f"{w}: sem erros na página {pg.erros}")
                await b.close()
            # Configurações › Opções › Combustíveis: só a gasolina
            b, pg = await pagina(p, 390, 844)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1000)
            await abrir_mais(pg, "opcoes")
            picks = await pg.evaluate("[...document.querySelectorAll('#opComb .pick')].map((x) => [x.dataset.v, x.getAttribute('aria-pressed')])")
            check(len(picks) == 6 and all(x[1] == "true" for x in picks), f"de início, todos ({picks})")
            for v in ("gasolina aditivada", "etanol", "diesel", "diesel s10", "gnv"):
                await pg.click(f'#opComb .pick[data-v="{v}"]')
            await espera(pg, "() => document.querySelectorAll('#opComb .pick[aria-pressed=\"true\"]').length === 1")
            await pg.click('#opComb .pick[data-v="gasolina"]')
            check(await pg.text_content("#toast") == "Deixe pelo menos um combustível.", "o último não sai")
            await pg.wait_for_timeout(500)
            check(app.config_salva().get("combustiveis") == ["gasolina"], f"guardado ({app.config_salva().get('combustiveis')})")
            # 1.99.0: a Distância dos postos, embaixo dos combustíveis
            dist = await pg.evaluate("[...document.querySelectorAll('#opCombRaio .pick')].map((x) => [x.textContent.trim(), x.getAttribute('aria-pressed')])")
            check([x[0] for x in dist] == ["A cidade toda", "Até 2 km", "Até 5 km", "Até 10 km", "Até 20 km"] and dist[0][1] == "true", f"a Distância, de início a cidade toda ({dist})")
            lbl = await pg.evaluate("(() => { const l = document.getElementById('lbl-combRaio'), s = getComputedStyle(l); return [l.textContent.trim(), s.fontSize, s.fontWeight, l.querySelectorAll('svg').length]; })()")
            check(lbl == ["Distância dos postos", "14px", "500", 1], f"o título do campo, com o ícone ({lbl})")
            await pg.click('#opCombRaio .pick[data-v="5"]')
            await espera(pg, "() => document.querySelector('#opCombRaio .pick[data-v=\"5\"]').getAttribute('aria-pressed') === 'true'")
            await pg.wait_for_timeout(500)
            check(app.config_salva().get("comb_raio_km") == 5, f"a Distância guardada ({app.config_salva().get('comb_raio_km')})")
            await abrir_mais(pg, "combustivel")
            await pg.wait_for_selector("#combCorpo .comb-card")
            check(await pg.evaluate(CARTOES) == ["Gasolina", "Pesquisa da ANP"], "na tela, só a gasolina")
            dica = (await pg.locator("#combHint").inner_text()).strip()
            check(dica.endswith("Toque em Atualizar para ver só os de até 5 km."), f"sem o mapa da distância nova, a cidade toda, com o aviso ({dica})")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()
        with App(cfg, buscar=False, antes=vazio) as app:
            b, pg = await pagina(p, 390, 844)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1000)
            await abrir_mais(pg, "combustivel")
            await pg.wait_for_selector("#combBuscar")
            check((await pg.locator("#combBuscar").inner_text()).strip() == "Ver preços dos postos", "sem nada guardado: Ver preços dos postos")
            check((await pg.locator("#combHint").inner_text()).strip() == "Os preços dos postos da cidade, pela pesquisa semanal da ANP.", "o texto de antes de buscar")
            check(await pg.locator("#combCorpo .comb-card").count() == 0 and await pg.locator("#combLinha").is_hidden(), "nenhum cartão, sem o Procurar")
            await b.close()
    resumo()


asyncio.run(main())
