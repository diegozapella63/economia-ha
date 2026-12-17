# EconomIA 1.35.0: a comparação é sempre por quilo, litro ou unidade (nunca pelo tamanho de sempre do item, 400 g ou
# 30 ml) e nada se compara entre setores: cada item fica no setor escolhido (Onde comprar, ao adicionar ou no pé do
# cartão) ou no das lojas em que ele mais aparece. Lojas e preços inventados.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, fecha_janela, novo_item, pagina, resumo, shot

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8), ("merc-sol", "Atacado Sol", 3.0)]),
    categoria("farmacias", [("farm-lua", "Farmácia Lua", 1.0), ("farm-mar", "Drogaria Mar", 1.5)])],
    "lista": [
        {"produto": "Peito de frango", "precos": {"merc-azul": 18.0, "merc-sol": 19.0}, "base": {"quantidade": 0.4, "unidade": "kg"},
         "tamanhos": [{"rede": "merc-sol", "embalagem": "Peito de frango 1,5 kg", "quantidade": 1.5, "preco": 14.4}]},
        {"produto": "Álcool 70", "precos": {"farm-lua": 6.26, "farm-mar": 6.28}, "base": {"quantidade": 0.03, "unidade": "L"},
         "tamanhos": [{"rede": "merc-sol", "embalagem": "Galão 5 L", "quantidade": 5, "preco": 42.98}]},
        {"produto": "Leite sem lactose", "precos": {"merc-azul": {"preco": 4.98, "obs": "Leite Vale Bom zero lactose 1 L"}, "merc-sol": 5.59, "farm-lua": 23.88}, "base": {"quantidade": 1, "unidade": "L"}},
        # 1.36.0: o tamanho de sempre achado pela busca (400 g) bem acima do comum: a referência é o preço comum do quilo
        {"produto": "Coxa de frango", "precos": {"merc-azul": 18.48, "merc-sol": 19.9}, "base": {"quantidade": 0.4, "unidade": "kg"},
         "tamanhos": [{"rede": "merc-azul", "embalagem": "Coxa 1 kg", "quantidade": 1, "preco": 15.9},
                      {"rede": "merc-sol", "embalagem": "Coxa bandeja 1 kg", "quantidade": 1, "preco": 17.98},
                      {"rede": "merc-sol", "embalagem": "Coxa congelada 1,5 kg", "quantidade": 1.5, "preco": 14.38}]}]}


def limpo(s):
    return " ".join(s.replace("\xa0", " ").split())


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"],
           "lista": [{"produto": "Peito de frango"}, {"produto": "Álcool 70"}, {"produto": "Leite sem lactose"}, {"produto": "Coxa de frango"}]}
    with App(cfg, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await pg.click('.tabbar [data-view="lista"]')
            await pg.wait_for_timeout(400)
            item = lambda nome: pg.locator("#wish li.item", has_text=nome).first  # noqa: E731
            # ----- por quilo, não por 400 g -----
            frango = item("Peito de frango")
            best = limpo(await frango.locator(".i-best").inner_text())
            check("R$ 9,60 por quilo" in best and "Peito de frango 1,5 kg por R$ 14,40 · Atacado Sol" in best and "400 g" not in best, f"Melhor compra por quilo ({best})")
            av = limpo(await frango.locator(".i-avulso").first.inner_text())
            check(av == "O próximo mais barato: R$ 45,00 por quilo · 400 g por R$ 18,00 (Mercado Azul)", f"1.36.8: contra o próximo mais barato, por quilo ({av})")
            eco = limpo(await frango.locator(".i-save").inner_text())
            check(eco == "economia de R$ 35,40/kg", f"a economia por quilo ({eco})")
            # 1.36.8: o porquê compara por quilo com o próximo mais barato, sem "Economia de R$ … em relação a comprar o de 400 g" nem "Rende N vezes"
            await frango.locator("details.i-det").first.evaluate("d => { d.open = true; }")
            nt = limpo(await frango.locator(".i-tam").first.inner_text())
            check("Sai R$ 9,60/kg, contra R$ 45,00/kg no próximo mais barato (400 g, Mercado Azul)." in nt and "em relação a" not in nt and "Rende" not in nt, f"frango: o porquê ({nt})")
            await frango.screenshot(path=__import__("os").path.join(__import__("base_e2e").SHOTS, "setor-frango.png"))
            # ----- 1.36.0: o pacote de 400 g a R$ 46/kg não é a referência: o comum das 5 opções (R$ 17,98/kg) -----
            coxa = item("Coxa de frango")
            best = limpo(await coxa.locator(".i-best").inner_text())
            check("R$ 9,59 por quilo" in best and "Coxa congelada 1,5 kg por R$ 14,38 · Atacado Sol" in best, f"a mais barata por quilo ({best})")
            av = limpo(await coxa.locator(".i-avulso").first.inner_text())
            check(av == "O próximo mais barato: R$ 15,90 por quilo · Coxa 1 kg por R$ 15,90 (Mercado Azul)", f"1.36.8: contra o próximo mais barato, não o comum ({av})")
            check(limpo(await coxa.locator(".i-save").inner_text()) == "economia de R$ 6,31/kg" and await coxa.locator(".i-others").count() == 0,
                  "a economia contra o próximo mais barato, sem os pacotes de 400 g soltos (estão no Comparar tamanhos)")
            await coxa.locator("details.i-det").first.evaluate("d => { d.open = true; }")
            det = limpo(await coxa.locator("details.i-det").first.inner_text())
            check("MAIS BARATO POR QUILO" in det.upper() and "Sai R$ 9,59/kg, contra R$ 15,90/kg no próximo mais barato (Coxa 1 kg, Mercado Azul)." in det and "o de 400 g" not in det, f"o porquê ({det[:200]})")
            # ----- automático: o álcool fica nas farmácias (onde mais aparece); o galão do atacado não entra -----
            alc = item("Álcool 70")
            t = limpo(await alc.inner_text())
            check("MAIS BARATO" in t.upper() and "Farmácia Lua" in t and "Atacado Sol" not in t and "Galão" not in t, f"álcool: só as farmácias ({t[:200]})")
            check(await alc.locator("details.i-det:not(.i-proc)").count() == 0, "sem Comparar tamanhos com o galão de outro setor")
            check("Em 2 farmácias" in await alc.locator(".i-foot").text_content(), "o pé conta só as farmácias")
            leite = item("Leite sem lactose")
            t = limpo(await leite.inner_text())
            check("Farmácia Lua" not in t and "economia de R$ 0,61" in t and "Em 2 mercados" in await leite.locator(".i-foot").text_content(), f"leite: só os mercados ({t[:200]})")
            # 1.36.7 + 1.129.0: o produto achado acima do cartão do preço; o Procurado em (com "Em 2 mercados · preços de…")
            # recolhido antes dos botões
            ordem = await leite.evaluate("""li => { const q = s => li.querySelector(s), segue = (a, b) => !!(a && b && (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING));
                return [q('.i-produto') && q('.i-produto').textContent, segue(q('.i-produto'), q('.i-best')), segue(q('.i-proc'), q('.i-botoes')), !!q('.i-proc .i-foot')]; }""")
            check(ordem == ["Produto: Leite Vale Bom zero lactose 1 L", True, True, True], f"o produto antes do preço e o Procurado em antes dos botões ({ordem})")
            cor = await leite.evaluate("""li => { const b = li.querySelector('[data-comprei]'), c = getComputedStyle(b);
                return [b.classList.contains('btn'), c.backgroundColor === getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || c.backgroundColor !== 'rgba(0, 0, 0, 0)', Math.round(b.getBoundingClientRect().height)]; }""")
            check(cor == [True, True, 50], f"Comprei hoje: o botão cheio, com 50 px ({cor})")
            await leite.screenshot(path=__import__("os").path.join(__import__("base_e2e").SHOTS, "setor-leite.png"))
            sel = alc.locator("select[data-setor]")
            ops = [limpo(x) for x in await sel.locator("option").all_inner_texts()]
            check(ops == ["Qualquer", "Mercado", "Farmácia"], f"o setor no pé do cartão, como ao adicionar ({ops})")
            # ----- só mercado: o galão vira o preço do item -----
            await sel.select_option("mercados")
            await pg.wait_for_timeout(700)
            check(next(i for i in app.config_salva()["lista"] if i["produto"] == "Álcool 70").get("setor") == "mercados", "o setor fica guardado")
            alc = item("Álcool 70")
            t = limpo(await alc.inner_text())
            check("R$ 42,98" in t and "Atacado Sol" in t and "Farmácia Lua" not in t and "Em 1 mercado" in await alc.locator(".i-foot").text_content(), f"só mercado: o galão do atacado ({t[:200]})")
            check(await alc.locator("select[data-setor]").input_value() == "mercados", "o pé mostra Mercado")
            await alc.locator("select[data-setor]").select_option("")
            await pg.wait_for_timeout(700)
            check("setor" not in next(i for i in app.config_salva()["lista"] if i["produto"] == "Álcool 70"), "de volta ao automático")
            # ----- Onde comprar, ao adicionar (1.108.0: um campo da janela Novo item, que fecha pelo título) -----
            await novo_item(pg)
            sel = pg.locator("#novoSetorEsc")  # 1.109.0: escolhas em botões
            check(await sel.is_visible() and (await pg.inner_text("#addOnde .jn-tit")).startswith("Onde comprar"), "Onde comprar aparece com mais de um setor ligado")
            ops = [limpo(x) for x in await sel.locator("button").all_inner_texts()]
            check(ops == ["Qualquer", "Mercado", "Farmácia"], f"as opções de onde comprar ({ops})")
            check(await sel.locator('button[aria-pressed="true"]').all_inner_texts() == ["Qualquer"], "Qualquer de começo")
            # o Item, embaixo o Onde comprar, embaixo os botões
            cx = {k: await pg.locator(s_).bounding_box() for k, s_ in (("nome", "#novoItem"), ("onde", "#novoSetorEsc"), ("add", "#addOk"))}
            check(cx["onde"]["y"] > cx["nome"]["y"] + cx["nome"]["height"] and cx["add"]["y"] > cx["onde"]["y"] + cx["onde"]["height"], f"o Item, o Onde comprar e os botões ({cx})")
            await pg.click('#novoSetorEsc [data-v="farmacias"]')
            check(await sel.locator('button[aria-pressed="true"]').all_inner_texts() == ["Farmácia"], "a escolhida, marcada")
            await pg.click("#addOnde .jn-tit")
            check(await sel.is_hidden() and limpo(await pg.inner_text("#addOnde .jn-tit")) == "Onde comprar · Farmácia", f"fechado, o título diz a escolha ({await pg.inner_text('#addOnde .jn-tit')})")
            await pg.fill("#novoItem", "Dipirona 1 g")
            await pg.click("#addOk")
            await pg.wait_for_timeout(700)
            novo = next(i for i in app.config_salva()["lista"] if i["produto"] == "Dipirona 1 g")
            check(novo.get("setor") == "farmacias" and await pg.locator("#janela").is_hidden(), f"o item novo entra com o setor ({novo})")
            await novo_item(pg)
            check(await pg.input_value("#novoSetor") == "" and await sel.is_hidden(), "o campo volta ao automático; o aparelho lembra o fechado")
            await pg.click("#addOnde .jn-tit")
            await fecha_janela(pg)
            check(await pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "nada passa da largura")
            await shot(pg, "setor-lista")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
