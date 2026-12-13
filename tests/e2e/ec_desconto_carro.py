# EconomIA 1.70.0 (as ideias combinadas com o dono: os descontos fixos por loja e o custo do deslocamento no roteiro):
# Mais › Lojas › Desconto (a janela com o %, o Como, o Salvar e a pergunta de salvar), o preço com o desconto no cartão do
# item (o mais barato e o «−10%») e, no Roteiro, o carro: a chave, o quadro recuado e o total com o combustível.
# Lojas, preços e distâncias inventados.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, abrir_mais, categoria, check, espera, pagina, resumo, shot

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-giassi", "Giassi", 0.8, {"endereco": "Rua A, 10"}), ("merc-fort", "Fort Atacadista", 4.0, {"endereco": "Rua F, 400"})])],
    "lista": [{"produto": "Leite integral", "precos": {"merc-giassi": 4.89, "merc-fort": 4.29}},
              {"produto": "Arroz 5 kg", "precos": {"merc-giassi": 24.9, "merc-fort": 22.9}}]}


def antes(S):
    S.gravar_json(S.OFERTAS, OFERTAS)


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Leite integral"}, {"produto": "Arroz 5 kg"}],
           "lojas": {"adicionar": [{"nome": "Mercado Exemplo Novo", "categoria": "mercados"}]}}
    with App(cfg, buscar=False, antes=antes) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            arroz = pg.locator("#wish li.item", has_text="Arroz 5 kg")
            check("Fort" in await arroz.locator(".i-best").inner_text(), "sem desconto, o arroz mais barato é o do Fort")
            # ----- o desconto da loja -----
            await abrir_mais(pg, "lojas")
            bt = pg.locator('[data-desc="merc-giassi"]')
            check((await bt.inner_text()).strip() == "Desconto" and await bt.locator("svg").count() == 1, "o botão Desconto, com o ícone")
            await bt.click()
            await espera(pg, "() => !document.getElementById('janela').hidden")
            check((await pg.text_content("#jnTitTxt")) == "Desconto fixo", "a janela Desconto fixo")
            check(await pg.locator("#descTirar").count() == 0, "sem desconto ainda, sem o Tirar")
            await pg.click('#descPcts [data-pct="10"]')
            await pg.click("#jnX")
            check(not await pg.is_hidden("#sairJn"), "mudou e tocou no X: pergunta se salva")
            await pg.click("#sairSalvar")
            await espera(pg, "() => document.getElementById('janela').hidden")
            check((await bt.inner_text()).strip() == "Desconto 10%", f"o botão diz o desconto ({await bt.inner_text()})")
            await shot(pg, "desconto-lojas")
            await bt.click()
            await espera(pg, "() => !document.getElementById('janela').hidden")
            check(await pg.get_attribute('#descPcts [data-pct="10"]', "aria-pressed") == "true", "abre com o 10% marcado")
            await pg.click('#descPcts [data-pct="outro"]')
            check(await pg.is_visible("#descOutro"), "Outro: o campo do %")
            await pg.fill("#descOutro", "80")
            await pg.click("#descSalvar")
            check("de 0,5% a 50%" in await pg.text_content("#descErro"), "fora de 0,5 a 50: diz o que vale")
            await pg.fill("#descOutro", "10")
            await pg.fill("#descComo", "Cartão da loja")
            await pg.click("#descSalvar")
            await espera(pg, "() => document.getElementById('janela').hidden")
            # 1.100.0 (o dono: "essa opção do % desconto deve valer para qualquer loja"): também na loja posta à mão, pelo nome
            # na aba Online: a loja posta à mão sem localização e o marketplace que a busca ainda não trouxe
            await pg.click('#lojasAbas [data-loja-aba="online"]')
            await pg.wait_for_timeout(300)
            check(await pg.locator('[data-desc="nome:amazon"]').count() == 1, "o marketplace que a busca não trouxe com o Desconto")
            nova = pg.locator('[data-desc="nome:mercado exemplo novo"]')
            check(await nova.count() == 1 and (await nova.inner_text()).strip() == "Desconto", f"a loja posta à mão com o Desconto ({(await pg.inner_text('#lojasCats'))[-300:]})")
            await nova.click()
            await espera(pg, "() => !document.getElementById('janela').hidden")
            check("Mercado Exemplo Novo" in await pg.text_content("#janela .hint"), "a janela com o nome da loja")
            await pg.click('#descPcts [data-pct="5"]')
            await pg.click("#descSalvar")
            await espera(pg, "() => document.getElementById('janela').hidden")
            await pg.wait_for_timeout(500)
            check((app.config_salva().get("descontos") or {}).get("nome:mercado exemplo novo", {}).get("pct") == 5, f"guardado pelo nome ({app.config_salva().get('descontos')})")
            check((await nova.inner_text()).strip() == "Desconto 5%", "o botão diz o desconto")
            # ----- o preço com o desconto -----
            await pg.click('.tabbar [data-view="lista"]')
            await pg.wait_for_timeout(400)
            best = (await arroz.locator(".i-best").inner_text()).replace("\xa0", " ")
            check("R$ 22,41" in best and "Giassi" in best and "−10%" in best, f"com 10% no Giassi, o arroz sai a R$ 22,41 lá ({best})")
            # ----- o carro no Roteiro -----
            await pg.click('.tabbar [data-view="roteiro"]')
            await pg.wait_for_timeout(400)
            check(not await pg.is_checked("#rotCarro") and await pg.is_hidden("#rotCarroOp"), "de início, sem o carro")
            sem = (await pg.text_content("#rotRes .rot-total .por")).replace("\xa0", " ")
            # 1.79.3: a ANP sem preços (sem internet, como no GitHub): o Roteiro pergunta uma vez e para (antes, a cada
            # desenho, de novo, e a tela se desenhava sem parar: os botões saíam debaixo do dedo)
            pedidos = []
            pg.on("request", lambda r: pedidos.append(r.url) if "api/combustivel" in r.url else None)
            await pg.route("**/api/combustivel*", lambda r: r.fulfill(json={"produtos": [], "buscando": False}))
            await pg.click("#rotCarroRow")
            await espera(pg, "() => !document.getElementById('rotCarroOp').hidden")
            await pg.wait_for_timeout(1500)
            check(len(pedidos) == 1, f"sem os preços da ANP, o Roteiro pergunta uma vez só ({len(pedidos)})")
            check("Sem o preço da ANP" in await pg.text_content("#rotLitroHint"), "e diz para escrever o preço do litro")
            check([t.strip() for t in await pg.locator("#rotComb button").all_inner_texts()] == ["Gasolina", "Etanol", "Diesel"], "os combustíveis")
            check(await pg.input_value("#rotKml") == "10", "10 km por litro de início")
            await pg.fill("#rotLitro", "6")
            await pg.press("#rotLitro", "Tab")
            await espera(pg, "() => document.querySelectorAll('#rotRes .rot-total .rot-sub').length === 2")
            sub = (await pg.locator("#rotRes .rot-total .rot-sub").nth(1).inner_text()).replace("\xa0", " ")
            check("nos produtos + R$" in sub and "de combustível (" in sub and "ida e volta" in sub, f"o combustível no total ({sub})")
            com = (await pg.text_content("#rotRes .rot-total .por")).replace("\xa0", " ")
            check(com != sem, f"o total muda com o combustível ({sem} → {com})")
            await pg.click('#rotComb [data-v="etanol"]')
            check(await pg.get_attribute('#rotComb [data-v="etanol"]', "aria-pressed") == "true", "o etanol marcado")
            check(not await pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "nada passa da largura")
            await shot(pg, "desconto-roteiro-carro")
            await b.close()
    resumo()


asyncio.run(main())
