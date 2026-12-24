"""1.104.0 (o dono: "Só faz o item 3"): o carrinho de verdade no site da loja (VTEX). Os itens de uma parada do roteiro vão
para o /api/checkout/pub/orderForms/simulation pelo CEP da casa, com o SKU que o link da última busca diz, e voltam o preço
de agora, o que está fora do estoque, o frete de entregar e de retirar, o frete grátis e as promoções do carrinho."""
import json
import unittest

from apoio import CEP, LojasFalsas, limpa, servidor

SIM = "/giassi/api/checkout/pub/orderForms/simulation"


def catalogo(skus):
    """As rotas do catálogo da loja de mentira: /<slug>/p -> o SKU."""
    return {f"/giassi/api/catalog_system/pub/products/search/{s}/p": (lambda p, sku=sku: [{"items": [{"itemId": sku}]}]) for s, sku in skus.items()}


class Carrinho(unittest.TestCase):
    def setUp(self):
        self.lojas = LojasFalsas().__enter__()
        self.S, self.pasta, self.log = servidor(self.lojas.env())
        self.lojas.rotas.update(catalogo({"cafe-500g": "101", "leite-1l": "102", "arroz-5kg": "103"}))
        self.pedido = None

        def sim(p):
            self.pedido = json.loads(p.corpo)
            precos = {"101": (1990, 2290, "available"), "102": (458, 458, "available"), "103": (2599, 2599, "withoutStock")}
            return {"items": [{"id": i["id"], "quantity": i["quantity"], "seller": i["seller"], "price": precos[i["id"]][1],
                               "listPrice": precos[i["id"]][1], "sellingPrice": precos[i["id"]][0], "availability": precos[i["id"]][2]}
                              for i in self.pedido["items"]],
                    "logisticsInfo": [{"slas": [{"id": "Receba em Casa", "price": 496, "shippingEstimate": "1bd", "deliveryChannel": "delivery"},
                                                {"id": "Expressa", "price": 990, "shippingEstimate": "3h", "deliveryChannel": "delivery"},
                                                {"id": "r1", "name": "Retire na Loja (08)", "price": 0, "shippingEstimate": "2h", "deliveryChannel": "pickup-in-point"}]}],
                    "ratesAndBenefitsData": {"rateAndBenefitsIdentifiers": [{"name": "Frete Grátis acima de R$ 300"}, {"name": "Leve 3 pague 2 em cafés"},
                                                                           {"name": "Leve 3 pague 2 em cafés"}, {"nome": "sem name"}]}}
        self.lojas.rotas[SIM] = sim
        self.cfg = {"cep": CEP, "lista": [{"produto": "Café 500 g", "qtd": 2}, {"produto": "Leite 1 L"}, {"produto": "Arroz 5 kg"}, {"produto": "Feijão"}]}
        self.S.gravar_json(self.S.OFERTAS, {"lista": [
            {"produto": "Café 500 g", "links": {"giassi": "https://www.giassi.com.br/cafe-500g/p"}},
            {"produto": "Leite 1 L", "links": {"giassi": "https://www.giassi.com.br/leite-1l/p?x=1", "angeloni": "https://super.angeloni.com.br/outro/p"}},
            {"produto": "Arroz 5 kg", "links": {"giassi": "/arroz-5kg/p"}},
            {"produto": "Feijão", "links": {"giassi": "https://www.giassi.com.br/feijao"}}, "não é item"]})

    def tearDown(self):
        self.lojas.__exit__()
        limpa(self.pasta)

    def itens(self, *nomes):
        return [{"produto": n, "quantidade": 2 if n.startswith("Café") else 1} for n in nomes]

    def test_o_carrinho_da_parada(self):
        r = self.S.simular_carrinho(self.cfg, "giassi", self.itens("Café 500 g", "Leite 1 L", "Arroz 5 kg", "Feijão"))
        self.assertEqual(self.pedido, {"items": [{"id": "101", "quantity": 2, "seller": "giassi08"}, {"id": "102", "quantity": 1, "seller": "giassi08"},
                                                 {"id": "103", "quantity": 1, "seller": "giassi08"}], "postalCode": CEP, "country": "BRA"},
                         "o SKU de cada link, a loja do CEP e a quantidade")
        self.assertEqual(r["loja"], "Giassi")
        self.assertEqual(r["itens"], [{"produto": "Café 500 g", "quantidade": 2, "preco": 19.9, "total": 39.8, "disponivel": True, "de": 22.9},
                                      {"produto": "Leite 1 L", "quantidade": 1, "preco": 4.58, "total": 4.58, "disponivel": True}])
        self.assertEqual((r["fora"], r["sem_produto"], r["subtotal"]), (["Arroz 5 kg"], ["Feijão"], 44.38), "fora do estoque; sem o produto achado")
        self.assertEqual(r["entrega"], {"preco": 4.96, "prazo": "1bd"}, "a entrega mais barata")
        self.assertEqual(r["retirada"], {"preco": 0.0, "prazo": "2h", "onde": "Retire na Loja (08)"})
        self.assertEqual((r["frete_gratis"], r["promocoes"]), ("Frete Grátis acima de R$ 300", ["Leve 3 pague 2 em cafés"]))

    def test_o_nome_da_loja_e_o_id(self):
        self.assertEqual([self.S.loja_carrinho(x) for x in ("giassi", "Giassi", "merc-giassi", "super-angeloni", "Angeloni", "Bistek", "", None)],
                         ["giassi", "giassi", "giassi", "angeloni", "angeloni", None, None, None])

    def test_o_que_nao_da(self):
        S, c = self.S, self.cfg
        casos = [("bistek", c, self.itens("Café 500 g"), "não deixa simular"), ("giassi", {"cep": "123"}, self.itens("Café 500 g"), "Mais › Configurações › Casa"),
                 ("giassi", c, [], "Nenhum item"), ("giassi", c, "café", "Nenhum item"), ("giassi", c, self.itens("Feijão") + [None, {"produto": ""}], "Faça uma busca")]
        for loja, cfg, itens, frase in casos:
            with self.assertRaises(self.S.ErroBusca, msg=frase) as e:
                S.simular_carrinho(cfg, loja, itens)
            self.assertIn(frase, str(e.exception))
        self.lojas.regioes["giassi"] = None
        with self.assertRaises(self.S.ErroBusca) as e:
            S.simular_carrinho(c, "giassi", self.itens("Café 500 g"))
        self.assertIn("não entrega no seu CEP", str(e.exception))

    def test_o_site_que_responde_estranho(self):
        S = self.S
        self.lojas.rotas[SIM] = lambda p: (200, "null")
        with self.assertRaises(self.S.ErroBusca) as e:
            S.simular_carrinho(self.cfg, "giassi", self.itens("Café 500 g"))
        self.assertIn("não respondeu ao carrinho", str(e.exception))
        # 1.144.0: a página de erro do site no lugar do carrinho («Expecting value: line 1 column 1 (char 0)» na tela)
        self.lojas.rotas[SIM] = lambda p: (200, "<html>em manutenção</html>")
        with self.assertRaises(S.ErroFerramenta) as e:
            S.FERR_IMPL["carrinho"]({"loja": "Giassi", "produtos": ["Café 500 g"]}, self.cfg, {})
        self.assertEqual(str(e.exception), "O site da loja não respondeu. Tente de novo.")
        self.assertIn("Expecting value", self.log[-1], "o texto do programa só no Registro")
        self.lojas.rotas[SIM] = lambda p: {"items": ["x", {"id": "101", "price": 1000}], "logisticsInfo": ["x", {"slas": ["x"]}]}
        r = S.simular_carrinho(self.cfg, "giassi", self.itens("Café 500 g"))
        self.assertEqual((r["itens"][0]["preco"], "entrega" in r, "retirada" in r, "frete_gratis" in r), (10.0, False, False, False), "sem frete, sem o frete")
        self.lojas.rotas["/giassi/api/catalog_system/pub/products/search/cafe-500g/p"] = lambda p: [{"items": [{"itemId": "x y"}]}]
        with self.assertRaises(self.S.ErroBusca):
            S.simular_carrinho(self.cfg, "giassi", self.itens("Café 500 g"))

    def test_a_rota_e_a_ferramenta(self):
        S = self.S
        S.gravar_config(dict(S.ler_config(), **self.cfg))
        texto = S.FERR_IMPL["carrinho"]({"loja": "Giassi", "produtos": ["Café 500 g"]}, S.ler_config(), {})
        self.assertEqual(json.loads(texto)["itens"][0]["quantidade"], 2, "a quantidade da lista")
        toda = json.loads(S.FERR_IMPL["carrinho"]({"loja": "Giassi"}, S.ler_config(), {}))
        self.assertEqual((toda["fora"], toda["sem_produto"]), (["Arroz 5 kg"], ["Feijão"]), "sem produtos: a lista toda")
        with self.assertRaises(S.ErroFerramenta):
            S.FERR_IMPL["carrinho"]({"loja": "Bistek"}, S.ler_config(), {})
        with self.assertRaises(S.ErroFerramenta):
            S.FERR_IMPL["carrinho"]({"loja": "Giassi", "produtos": ["Feijão"]}, S.ler_config(), {})
        self.assertIn("carrinho", [f["nome"] for f in S.FERRAMENTAS_CORRERIA])


if __name__ == "__main__":
    unittest.main()
