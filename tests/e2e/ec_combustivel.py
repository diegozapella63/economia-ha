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


# 1.100.0: os postos seguem a distância do Onde (5 km aqui); o mapa dos postos já guardado para ela
POSTOS = [{"nome": "Posto da Ana", "operador": "", "rua": "Rua das Flores", "numero": "10", "cidade": "Exemplópolis", "km": 1.2},
          {"nome": "Posto do Beto", "operador": "", "rua": "Rua do Sol", "numero": "20", "cidade": "Exemplópolis", "km": 3.4}]


CASA = {"cep": CEP.replace("-", ""), "cidade": "Exemplópolis", "uf": "EX"}  # 1.144.0: a cidade guardada só vale para o CEP salvo


def antes(S):
    S.gravar_json(S.FOLHETOS, {"_cep": CASA})
    S.gravar_json(S.COMBUSTIVEL, {"cidade": "Exemplópolis", "uf": "EX", "buscado_em": S.agora(), "linhas": LINHAS})
    S.gravar_json(S.POSTOS_MAPA, {"em": S.agora(), "raio_km": 5, "postos": POSTOS, "cidades": []})


def vazio(S):
    S.gravar_json(S.FOLHETOS, {"_cep": CASA})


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
                # 1.106.0 (o dono: "ter opção de abrir no mapa o endereço"): o Mapa de cada posto, pelo nome e o endereço
                mapa = await pg.evaluate("""() => [...document.querySelectorAll('.comb-card[data-produto="gasolina"] .comb-p')].map((p) => { const a = p.querySelector('a.map-a');
                    return a && [decodeURIComponent(a.getAttribute('href').split('query=')[1]), a.target, a.getAttribute('aria-label'), a.textContent.trim()]; })""")
                check(mapa == [["Posto Da Ana Ltda, Rua Das Flores 10, Centro, Exemplópolis, EX", "_blank", "Abrir Posto Da Ana Ltda no mapa", "Mapa"],
                               ["Posto Do Beto Comércio De Combustíveis Ltda, Rua Do Sol 20, Glória, Exemplópolis, EX", "_blank", "Abrir Posto Do Beto Comércio De Combustíveis Ltda no mapa", "Mapa"]]
                      and (await pg.locator(".comb-card a.map-a").first.get_attribute("href")).startswith("https://www.google.com/maps/search/?api=1&query="), f"{w}: o Mapa de cada posto ({mapa})")
                dica = (await pg.locator("#combHint").inner_text()).strip()
                check(dica == "Postos a até 5 km de casa na pesquisa semanal da ANP. Nem todo posto entra toda semana.", f"{w}: de onde vem, pela distância do Onde ({dica})")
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
                if pc:  # 1.144.0: a seta para baixo do Procurar vai ao posto achado
                    await pg.keyboard.press("ArrowDown")
                    check("Posto Do Beto" in await pg.evaluate("(document.activeElement.closest('#combCorpo li') || {textContent: ''}).textContent"), f"{w}: a seta para baixo vai ao posto achado")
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
            # 1.100.0: o Buscar o preço a cada, embaixo dos combustíveis (a distância é a do Onde)
            cada = await pg.evaluate("[...document.querySelectorAll('#opCombCada .pick')].map((x) => [x.textContent.trim(), x.getAttribute('aria-pressed')])")
            check([x[0] for x in cada] == ["Nunca", "7 dias", "15 dias", "30 dias", "Outro"] and cada[0][1] == "true", f"o Buscar o preço a cada, de início Nunca ({cada})")
            check(await pg.locator("#opCombRaio").count() == 0, "sem a Distância dos postos de antes")
            lbl = await pg.evaluate("(() => { const l = document.getElementById('lbl-combCada'), s = getComputedStyle(l); return [l.textContent.trim(), s.fontSize, s.fontWeight, l.querySelectorAll('svg').length]; })()")
            check(lbl == ["Buscar o preço a cada", "14px", "500", 1], f"o título do campo, com o ícone ({lbl})")
            await pg.click('#opCombCada .pick[data-v="15"]')
            await espera(pg, "() => document.querySelector('#opCombCada .pick[data-v=\"15\"]').getAttribute('aria-pressed') === 'true'")
            await pg.wait_for_timeout(500)
            check(app.config_salva().get("comb_cada") == 15, f"o prazo guardado ({app.config_salva().get('comb_cada')})")
            await abrir_mais(pg, "combustivel")
            await pg.wait_for_selector("#combCorpo .comb-card")
            check(await pg.evaluate(CARTOES) == ["Gasolina", "Pesquisa da ANP"], "na tela, só a gasolina")
            # 1.100.0 (o dono: "o range deve respeitar este daqui"): a distância nova no Onde, sem o mapa dela: a cidade toda, com o aviso
            await abrir_mais(pg, "casa")
            await pg.evaluate("(() => { const s = document.getElementById('raio'); s.value = '2'; s.dispatchEvent(new Event('change', {bubbles: true})); })()")
            await pg.wait_for_timeout(500)
            check(app.config_salva().get("raio_km") == 2, f"a distância nova guardada ({app.config_salva().get('raio_km')})")
            await abrir_mais(pg, "combustivel")
            await pg.wait_for_selector("#combCorpo .comb-card")
            try:
                await pg.wait_for_function("() => !document.getElementById('combHint').textContent.includes('5 km')", timeout=5000)
            except Exception:  # noqa: BLE001  (o check diz o que ficou)
                pass
            dica = (await pg.locator("#combHint").inner_text()).strip()
            check(dica.endswith("Toque em Atualizar para ver só os de até 2 km."), f"sem o mapa da distância nova, a cidade toda, com o aviso ({dica})")
            # 1.100.0 (o dono: "adicionar a opção de postos de combustiveis aqui"): os Postos de combustível no Onde
            await abrir_mais(pg, "casa")
            postos = pg.locator('#catsCfg .pick[data-v="postos"]')
            tipos = app.config_salva().get("categorias")
            check(await postos.get_attribute("aria-pressed") == "true" and (await postos.inner_text()).strip() == "Postos de combustível", "os Postos no Onde, de início ligados")
            await postos.click()
            await pg.wait_for_timeout(500)
            check(app.config_salva().get("postos") is False and app.config_salva().get("categorias") == tipos, f"desligados, sem mexer nos tipos ({app.config_salva().get('postos')}, {app.config_salva().get('categorias')} e {tipos})")
            check(await pg.evaluate("document.getElementById('menu-combustivel').parentNode.hidden && document.getElementById('opCombSec').hidden"), "sem o Combustíveis no Mais e nas Opções")
            await postos.click()
            await pg.wait_for_timeout(500)
            check(app.config_salva().get("postos") is True and not await pg.evaluate("document.getElementById('menu-combustivel').parentNode.hidden"), "ligados de novo")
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
