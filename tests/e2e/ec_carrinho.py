"""1.104.0 (o dono: "Só faz o item 3"): no Roteiro, a parada numa loja com o carrinho no site (VTEX) tem o Simular carrinho:
a janela com o preço de agora, o frete de entregar e de retirar, o frete grátis, as promoções e o que está fora do estoque."""
import asyncio
import json

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, check, pagina, prod, resumo

PEDIDOS = []


def prepara(lojas):
    g = [prod("Café Torrado e Moído 500g", 19.90, "Mercearia/Café"), prod("Leite Integral 1L", 4.58, "Laticínios/Leite")]
    lojas.catalogo["giassi"] = g
    skus = {}
    for i, p in enumerate(g):
        slug = p["link"].strip("/").split("/")[0]
        skus[str(11 + i)] = p
        lojas.rotas[f"/giassi/api/catalog_system/pub/products/search/{slug}/p"] = (lambda q, s=str(11 + i): [{"items": [{"itemId": s}]}])

    def sim(q):
        c = json.loads(q.corpo)
        PEDIDOS.append(c)
        preco = {"11": (1790, 1990, "available"), "12": (458, 458, "withoutStock")}
        return {"items": [{"id": x["id"], "quantity": x["quantity"], "price": preco[x["id"]][1], "listPrice": preco[x["id"]][1],
                           "sellingPrice": preco[x["id"]][0], "availability": preco[x["id"]][2]} for x in c["items"]],
                "logisticsInfo": [{"slas": [{"id": "Receba em Casa", "price": 496, "shippingEstimate": "1bd", "deliveryChannel": "delivery"},
                                            {"id": "r", "name": "Retire na Loja", "price": 0, "shippingEstimate": "2h", "deliveryChannel": "pickup-in-point"}]}],
                "ratesAndBenefitsData": {"rateAndBenefitsIdentifiers": [{"name": "Frete Grátis acima de R$ 300"}]}}
    lojas.rotas["/giassi/api/checkout/pub/orderForms/simulation"] = sim


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Café torrado 500 g", "qtd": 2}, {"produto": "Leite integral 1 L"}]}
    with App(cfg, preparar=prepara) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1500)
            await pg.click('.tabbar [data-view="roteiro"]')
            await pg.wait_for_timeout(1500)
            await pg.wait_for_selector("#rotRes [data-carrinho]", timeout=12000)
            bt = pg.locator("#rotRes [data-carrinho]")
            check(await bt.count() == 1, "a parada no Giassi tem o Simular carrinho")
            check("Simular carrinho" in (await bt.first.inner_text()), "o nome do botão")
            # 1.126.1 (o dono: "padronizar o tamanho dos botoes para que fiquem com mesmo tamanho"): o Simular carrinho e o
            # Abrir rota no Maps do mesmo tamanho, alinhados, os dois com o ícone
            dois = await pg.evaluate("""() => [...document.querySelectorAll('#rotRes [data-carrinho], #rotRes a.ghost.big')].map(e => { const r = e.getBoundingClientRect();
              return [Math.round(r.left), Math.round(r.width), Math.round(r.height), !!e.querySelector('svg')]; })""")
            check(len(dois) == 2 and dois[0] == dois[1] and dois[0][3], f"o Simular carrinho e o Abrir rota do mesmo tamanho, alinhados, com o ícone ({dois})")
            await bt.first.click()

            await pg.wait_for_selector("#janela:not([hidden])", timeout=8000)
            jn = await pg.inner_text("#janela")
            check("Carrinho no Giassi" in jn, f"a janela com a loja ({jn[:60]!r})")
            check(PEDIDOS and PEDIDOS[-1]["items"][0] == {"id": "11", "quantity": 2, "seller": "giassi08"} and PEDIDOS[-1]["postalCode"] == CEP,
                  f"o SKU, a quantidade, a loja e o CEP ({PEDIDOS[-1] if PEDIDOS else None})")
            for t in ("2 × Café torrado 500 g", "35,80", "Entregar", "Retirar", "grátis", "Frete Grátis acima de R$ 300", "Fora do estoque agora: Leite integral 1 L"):
                check(t in jn, f"na janela: {t}")
            check("Só uma simulação" not in jn, f"1.128.0: sem a frase 'Só uma simulação' ({jn})")
            await pg.locator("#janela .janela").screenshot(path=SHOTS + "/ec-carrinho.png")
            await pg.click("#jnX")
            # 1.128.0: opção ao lado do Pedir online para incluir no Acabando o que acabou no InventarIA
            check(await pg.locator("#rotInvAcabouRow").is_hidden(), "sem Consumíveis do InventarIA, a opção fica escondida")
            c2 = app.config_salva()
            c2["repor"] = {"cronologia": False, "inventario": True}
            app.api("PUT", "api/config", c2)
            await pg.reload()
            await pg.wait_for_timeout(800)
            await pg.click('.tabbar [data-view="roteiro"]')
            await pg.wait_for_timeout(400)
            check(await pg.locator("#rotInvAcabouRow").is_visible(), "com Consumíveis do InventarIA, a opção aparece ao lado do Pedir online")
            await pg.click("#rotInvAcabouRow")
            await pg.wait_for_timeout(500)
            check((app.config_salva().get("roteiro") or {}).get("acabou_inv") is True, "a opção fica gravada em roteiro.acabou_inv")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
