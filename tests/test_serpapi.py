"""SerpApi (Amazon Brasil, Google Shopping Brasil e Mercado Livre): busca de preços pela API, cota mensal, cache e rotas."""
import http.client
import http.server
import json
import re
import threading
import time
import unittest

from apoio import Cenario, categoria
from test_api_fluxos import Servidor


class SerpApiTestes(Cenario):
    def setUp(self):
        super().setUp()
        self.S.grava_segredos({"serpapi": {"key": "chave-serpapi", "amazon": True, "shopping": True}})

    def test_estado_cep_e_frete(self):
        S = self.S
        self.assertEqual(S.serpapi_cep({"cep": "01001000"}), "01001-000")
        self.assertIsNone(S.serpapi_cep({"cep": "123"}))
        self.assertEqual(S._frete_serpapi([], prime=True, tem_prime=True), 0)
        self.assertEqual(S._frete_serpapi(["Frete GRÁTIS"], prime=False, tem_prime=False), 0)
        # 1.153.0: o grátis com condição não é frete de R$ 79 nem grátis: só se vê no carrinho
        for t in (["Frete grátis em pedidos acima de R$ 79"], ["Entrega GRÁTIS: sáb., 27 de dez. em compras a partir de R$ 79"],
                  "Frete grátis na sua primeira compra", "FREE delivery Fri, Jan 2 on $35 of items shipped by Amazon"):
            self.assertEqual(S._frete_serpapi(t), "carrinho", t)
        # e sem a palavra frete, o R$ também é o da compra mínima
        for t in ("Grátis em pedidos acima de R$ 79", "Grátis a partir de R$ 199", "Entrega gratuita em pedidos acima de R$ 79"):
            self.assertEqual(S._frete_serpapi(t), "carrinho", t)
        self.assertEqual(S._frete_serpapi("Entrega gratuita"), 0)
        # o frete dito ao lado da condição continua sendo o frete
        for t, v in (("Frete R$ 12,90 ou grátis acima de R$ 79", 12.9), ("Entrega por R$ 9,90. Devolução em até 30 dias", 9.9),
                     ("Frete R$ 12,90. Retire hoje na loja", 12.9), ("Em compras de R$ 100, frete de R$ 7,50", 7.5)):
            self.assertEqual(S._frete_serpapi(t), v, t)
        self.assertEqual(S._frete_serpapi("Frete R$ 12,90"), 12.9)
        self.assertEqual(S._frete_serpapi("Entrega em 3 dias"), "carrinho")
        self.assertEqual(S._loja_shopping("Amazon.com.br"), "Amazon")
        self.assertEqual(S._loja_shopping("Magazine Luiza"), "Magalu")
        self.assertEqual(S._loja_shopping("Droga Raia"), "Droga Raia")
        self.assertEqual(S._loja_shopping(""), "")

    def test_conta_testar_e_erros(self):
        S, lj = self.S, self.lojas
        lj.rotas["/serpapi/account"] = lambda p: {
            "searches_per_month": 250, "this_month_usage": 12, "total_searches_left": 238, "plan_renewal_date": "2027-01-16"
        }
        r = S.testar_serpapi()
        self.assertTrue(r["ok"])
        self.assertIn("12 de 250", r["msg"])
        self.assertEqual(r["cota"]["restam"], 238)
        self.assertEqual(S.serpapi_estado()["cota"]["usadas"], 12)

        # fallback plan_searches_left sem this_month_usage e sem saldo
        lj.rotas["/serpapi/account"] = lambda p: {"searches_per_month": 250, "plan_searches_left": 0}
        r = S.testar_serpapi()
        self.assertFalse(r["ok"])
        self.assertIn("acabaram", r["msg"])

        # resposta sem mes
        lj.rotas["/serpapi/account"] = lambda p: {"account_status": "Active"}
        self.assertTrue(S.testar_serpapi()["ok"])

        # erros HTTP e JSON
        for cod, trecho in ((401, "recusou a chave"), (429, "limite"), (500, "não respondeu")):
            lj.rotas["/serpapi/account"] = lambda p, c=cod: (c, {"error": "falha"})
            r = S.testar_serpapi()
            self.assertFalse(r["ok"])
            self.assertIn(trecho, r["msg"])
        for msg_e, trecho in (("Invalid API key", "recusou a chave"), ("Your account has run out of searches", "limite"), ("Engine indisponível", "recusou a consulta")):
            lj.rotas["/serpapi/account"] = lambda p, m=msg_e: {"error": m}
            r = S.testar_serpapi()
            self.assertFalse(r["ok"])
            self.assertIn(trecho, r["msg"])

        # erro de conexão e sem chave
        antigo = S.SERPAPI_CONTA
        S.SERPAPI_CONTA = "http://127.0.0.1:1/fora"
        try:
            self.assertFalse(S.testar_serpapi()["ok"])
        finally:
            S.SERPAPI_CONTA = antigo
        S.grava_segredos({})
        self.assertFalse(S.testar_serpapi()["ok"])
        with self.assertRaises(S.ErroSerpApi):
            S.serpapi_busca({"engine": "amazon"})

    def test_amazon_prime_cache_e_mkts_online(self):
        S, lj = self.S, self.lojas
        lj.rotas["/serpapi/account"] = lambda p: {"searches_per_month": 250, "this_month_usage": 5, "total_searches_left": 245}
        S.testar_serpapi()
        chamadas = []

        def serp(p):
            chamadas.append(p.query)
            return {
                "organic_results": [
                    {"asin": "B012345678", "title": "Café Pilão Tradicional 500 g", "extracted_price": 17.90,
                     "extracted_old_price": 22.90, "rating": 4.7, "prime": True, "link_clean": "https://www.amazon.com.br/dp/B012345678/"},
                    {"asin": "B099999999", "title": "Café Pilão Tradicional 500 g", "extracted_price": 15.00,
                     "rating": 3.2, "prime": False},  # nota baixa: descartado
                    {"asin": "B088888888", "title": "Café Pilão Tradicional 1 kg", "extracted_price": 33.90,
                     "rating": 4.8, "prime": False, "delivery": ["Entrega em 4 dias"]},
                ]
            }

        lj.rotas["/serpapi"] = serp
        cfg = self.config(categorias=["online"], lista=[{"produto": "Café Pilão 500 g"}],
                          online={"marketplaces": ["mercadolivre", "amazon"], "assinaturas": ["prime"]})
        self.assertEqual(S.mkts_online(cfg), [], "a Amazon e o Mercado Livre saem da IA quando vêm pela API")

        res = S.busca_serpapi_amazon(cfg)
        self.assertEqual(len(res), 1)
        cat, parcial = res[0]
        self.assertEqual(chamadas[0]["amazon_domain"], ["amazon.com.br"])
        self.assertEqual(chamadas[0]["language"], ["pt_BR"])
        self.assertEqual(chamadas[0]["delivery_zip"], ["01001-000"])
        ent = parcial["Café Pilão 500 g"]
        self.assertEqual(ent["precos"]["onli-amazon"]["preco"], 17.9)
        self.assertEqual(ent["precos"]["onli-amazon"]["frete"], 0, "Prime dá frete grátis")
        self.assertEqual(ent["links"]["onli-amazon"], "https://www.amazon.com.br/dp/B012345678/")
        self.assertEqual(ent["vistos"]["onli-amazon"]["via"], "api")
        self.assertEqual(len(ent["tamanhos"]), 1)
        self.assertTrue(ent["tamanhos"][0].get("carrinho"), "item sem Prime fica + frete")
        self.assertEqual(len(cat["ofertas"]), 1, "old_price vira oferta")
        # cota atualizada localmente
        self.assertEqual(S.serpapi_estado()["cota"]["usadas"], 6)
        self.assertEqual(S.serpapi_estado()["cota"]["restam"], 244)

        # segunda chamada usa o cache (não faz novo pedido HTTP)
        S.busca_serpapi_amazon(cfg)
        self.assertEqual(len(chamadas), 1)

        # desmarcada em Online não consulta
        cfg_off = self.config(categorias=["online"], lista=[{"produto": "Café Pilão 500 g"}],
                              online={"marketplaces": ["mercadolivre"]})
        self.assertEqual(S.busca_serpapi_amazon(cfg_off), [])

        # cache sem cache_key e corte do cache no limite
        S.SERPAPI_MAX_CACHE = 1
        S.serpapi_busca({"engine": "amazon", "k": "leite"}, cache_key="k2")
        S.serpapi_busca({"engine": "amazon", "k": "leite"})
        c = S.ler_json(S.SERPAPI_CACHE, {})
        self.assertIn("_conta", c)
        self.assertEqual(len([k for k in c if k != "_conta"]), 1)

    def test_google_shopping_e_prioridade_em_busca_scripts(self):
        S, lj = self.S, self.lojas
        self.ofertas({"categorias": [categoria("farmacias", [("farm-droga-raia", "Droga Raia", 0.9)])]})

        def serp(p):
            eng = (p.query.get("engine") or [""])[0]
            if eng == "google_shopping":
                return {
                    "shopping_results": [
                        {"title": "Protetor Solar Facial FPS 50 40 g", "extracted_price": 62.90, "extracted_old_price": 74.90,
                         "source": "Droga Raia", "rating": 4.8, "product_link": "https://www.drogaraia.com.br/protetor"},
                        {"title": "Protetor Solar Facial FPS 50 40 g", "extracted_price": 59.90,
                         "source": "Mercado Livre", "rating": 4.7, "delivery": "Frete grátis",
                         "product_link": "https://www.mercadolivre.com.br/protetor"},
                        {"title": "Protetor Solar Facial FPS 50 40 g", "extracted_price": 65.00,
                         "source": "Amazon.com.br", "rating": 4.9, "product_link": "https://www.amazon.com.br/dp/B000000001/"},
                        {"title": "Protetor Solar Facial FPS 50 40 g", "extracted_price": 50.00,
                         "source": "Magalu", "rating": 4.8},  # fora dos marketplaces ativos
                        {"title": "Protetor Solar Facial FPS 50 40 g", "extracted_price": 45.00,
                         "source": "Loja Desconhecida", "rating": 4.8},  # fora das lojas acompanhadas
                    ]
                }
            return {
                "organic_results": [
                    {"asin": "B000000002", "title": "Protetor Solar Facial FPS 50 40 g", "extracted_price": 54.90,
                     "rating": 4.9, "prime": True, "link_clean": "https://www.amazon.com.br/dp/B000000002/"},
                ]
            }

        lj.rotas["/serpapi"] = serp
        cfg = self.config(categorias=["farmacias", "online"], lista=[{"produto": "Protetor Solar Facial FPS 50 40 g"}],
                          online={"marketplaces": ["mercadolivre", "amazon"], "assinaturas": ["prime"]},
                          lojas={"adicionar": [{"nome": "Drogaria Exemplo", "categoria": "farmacias"}], "ignorar": ["ignora"]})
        res, rel, ja = S.busca_scripts(cfg, ["farmacias", "online"], ler_folhetos=False)
        self.assertEqual(rel.get("google_shopping"), 2)
        self.assertEqual(rel.get("amazon"), 1)
        self.assertIn("Amazon", ja.get("online") or [])
        self.assertIn("Droga Raia", ja.get("farmacias") or [])
        junto = S.juntar_categorias([p for _, p in res])
        ent = junto["Protetor Solar Facial FPS 50 40 g"]
        # Amazon direto (54.90) prevalece sobre Google Shopping (65.00)
        self.assertEqual(ent["precos"]["onli-amazon"]["preco"], 54.9)
        self.assertEqual(ent["precos"]["onli-mercado-livre"]["preco"], 59.9)
        self.assertEqual(ent["precos"]["onli-mercado-livre"]["frete"], 0)
        self.assertEqual(ent["precos"]["farm-droga-raia"]["preco"], 62.9)
        self.assertNotIn("onli-magalu", ent["precos"])

        # erros durante a busca interrompem o laço sem travar
        S.gravar_json(S.SERPAPI_CACHE, {})
        lj.rotas["/serpapi"] = lambda p: {"error": "Your account has run out of searches"}
        self.assertEqual(S.busca_serpapi_amazon(cfg), [])
        self.assertEqual(S.busca_serpapi_shopping(cfg, ["online"]), [])
        lj.rotas["/serpapi"] = lambda p: {"error": "Erro pontual"}
        self.assertEqual(S.busca_serpapi_amazon(cfg), [])
        self.assertEqual(S.busca_serpapi_shopping(cfg, ["online"]), [])

    def test_a_chave_recusada_no_meio_de_uma_busca(self):
        """Conta como a recusada no Testar agora; o preço que veio na busca seguinte tira."""
        S, lj = self.S, self.lojas
        S.grava_segredos({"serpapi": {"key": "k"}})
        cfg = {"categorias": ["online"], "online": {"marketplaces": ["amazon"]}, "lista": [{"produto": CAFE}]}
        lj.rotas["/serpapi"] = lambda p: {"error": "Invalid API key. Your API key should be here: https://exemplo"}
        self.assertEqual(S.busca_serpapi_amazon(cfg), [])
        self.assertEqual(S.serpapi_estado()["recusada"], "O SerpApi recusou a chave. Confira em serpapi.com.")
        lj.rotas["/serpapi"] = lambda p: {"error": "Your account has run out of searches."}
        S.busca_serpapi_amazon(cfg)
        self.assertIn("recusada", S.serpapi_estado(), "acabar o limite não diz nada da chave")
        lj.rotas["/serpapi"] = lambda p: {"organic_results": [{"asin": "B012345678", "title": "Café Pilão Tradicional 500g", "extracted_price": 21.0, "rating": 4.8}]}
        self.assertEqual(len(S.busca_serpapi_amazon(cfg)), 1)
        self.assertNotIn("recusada", S.serpapi_estado())

    def test_as_cotas_com_a_chave_do_serpapi(self):
        """O economia_cotas do CorrerIA quebrava com a chave do SerpApi guardada."""
        S, lj = self.S, self.lojas
        S.grava_segredos({"serpapi": {"key": "k"}})
        cotas = lambda: {x["nome"]: (x["usadas"], x["limite"], x["restam"]) for x in json.loads(S.usar_ferramenta("cotas", {}))["apis"]}
        lj.rotas["/serpapi/account"] = lambda p: (500, {"erro": 1})
        self.assertEqual(cotas(), {"SerpApi": (None, None, None)})
        lj.rotas["/serpapi/account"] = lambda p: {"searches_per_month": 250, "this_month_usage": 3, "total_searches_left": 247}
        self.assertEqual(cotas(), {"SerpApi": (3, 250, 247)})
        lj.rotas["/serpapi/account"] = lambda p: (500, {"erro": 1})
        self.assertEqual(cotas(), {"SerpApi": (3, 250, 247)}, "sem resposta agora, a última conta")

    def test_cotas_brave_e_google(self):
        S, lj = self.S, self.lojas
        S.grava_segredos({"brave": {"key": "b-k"}, "google": {"key": "g-k"}})
        lj.rotas["/brave"] = lambda p: (200, {"web": {"results": [{"url": "https://www.giassi.com.br", "title": "Giassi"}]}},
                                        "application/json", {"X-RateLimit-Limit": "1, 2000", "X-RateLimit-Remaining": "0, 1985"})
        lj.rotas["/google/nearby"] = lambda p: {"places": [{"id": "1", "displayName": {"text": "Farmácia Exemplo"},
                                                            "types": ["pharmacy"], "location": {"latitude": -23.504, "longitude": -46.65}}]}
        r_b = S.testar_brave()
        self.assertTrue(r_b["ok"])
        self.assertEqual(r_b["cota"], {"limite": 2000, "restam": 1985, "usadas": 15})
        r_g = S.testar_google()
        self.assertTrue(r_g["ok"])
        self.assertGreaterEqual(r_g["cota"]["usadas"], 1)
        self.assertEqual(S.cota_ler("brave")["usadas"], 15)
        self.assertGreaterEqual(S.cota_ler("google")["usadas"], 1)
        cotas = json.loads(S.usar_ferramenta("cotas", {}))
        self.assertEqual(cotas["app"], "EconomIA")
        self.assertEqual({x["nome"] for x in cotas["apis"]}, {"Brave Search", "Google (Places/Routes)"})
        self.assertNotIn("b-k", str(cotas))
        self.assertNotIn("g-k", str(cotas))


CAFE = "Café Pilão 500 g"


def anuncio(titulo, preco, link="", **mais):
    """Um anúncio do Mercado Livre como o SerpApi manda (o organic_results do engine=mercado_libre)."""
    return dict({"position": 1, "title": titulo, "link": link or "https://www.mercadolivre.com.br/cafe-pilao/p/MLB19000001#polycard_client=search-nordic&position=1",
                 "product_id": "MLB19000001", "price": {"raw": f"R$ {preco:.2f}".replace(".", ","), "extracted": preco, "currency": "R$"}}, **mais)


class MercadoLivrePeloSerpApi(Cenario):
    """1.153.0 (EC-R45): o Mercado Livre pelo SerpApi, sem o cadastro de desenvolvedor."""

    def setUp(self):
        super().setUp()
        self.S.grava_segredos({"serpapi": {"key": "chave-serpapi", "amazon": False, "shopping": False, "ml": True}})
        self.pedidos = []
        self.anuncios = []

        def serp(p):
            self.pedidos.append(p.query)
            return {"organic_results": self.anuncios}
        self.lojas.rotas["/serpapi"] = serp

    def cfg(self, mkts=("mercadolivre", "amazon"), **kw):
        return self.config(**dict({"categorias": ["online"], "lista": [{"produto": CAFE}], "online": {"marketplaces": list(mkts)}}, **kw))

    def test_de_inicio_so_com_as_outras_duas(self):
        S = self.S
        for guardado, liga in (({}, True), ({"amazon": True, "shopping": True}, True), ({"amazon": False, "shopping": True}, False),
                               ({"amazon": True, "shopping": False}, False), ({"amazon": False, "shopping": False, "ml": True}, True),
                               ({"amazon": True, "shopping": True, "ml": False}, False)):
            with self.subTest(guardado):
                S.grava_segredos({"serpapi": dict(guardado, key="k")})
                self.assertEqual((S.serpapi_ml_opcao(), S.serpapi_estado()["ml"], S.serpapi_ml_ligado(self.cfg())), (liga, liga, liga))
        self.assertFalse(S.serpapi_ml_ligado(self.cfg(mkts=["amazon"])), "desmarcado em Mais › Lojas › Online, não procura")
        S.grava_segredos({})
        self.assertFalse(S.serpapi_ml_ligado(self.cfg()), "sem a chave")
        self.assertEqual(S.busca_serpapi_ml(self.cfg()), [])
        self.assertEqual(S.mkts_online(self.cfg()), ["Mercado Livre", "Amazon"], "sem a chave, a IA procura os dois")

    def test_precos_links_frete_e_ofertas(self):
        S = self.S
        self.anuncios = [
            anuncio("Café Pilão Tradicional 500g", 12.0, "https://click1.mercadolivre.com.br/mclics/clicks/external/MLB/count?a=abc"),  # propaganda
            anuncio("Café Pilão Tradicional 500g", 13.0, rating=3.1),  # nota baixa
            anuncio("Café Três Corações 500g", 11.0),  # outro café
            anuncio("Café Pilão Tradicional 500g", 14.0, "https://loja.exemplo.com.br/cafe", product_id=""),  # não leva ao Mercado Livre
            anuncio("Café Pilão Tradicional 500g", 0),  # sem preço
            anuncio("Café Pilão Tradicional 500g", 19.9, rating=4.8, old_price={"raw": "R$ 24,90", "extracted": 24.9}, shipping="Amanhã | Grátis"),
            anuncio("Café Pilão Tradicional 500g", 21.5),
            anuncio("Café Pilão Tradicional 1kg", 36.9, "https://produto.mercadolivre.com.br/MLB-1234567890-cafe-pilao-_JM", shipping="Grátis na primeira compra"),
        ]
        cfg = self.cfg()
        self.assertEqual(S.mkts_online(cfg), ["Amazon"], "o Mercado Livre sai da IA")
        [(cat, parcial)] = S.busca_serpapi_ml(cfg)
        q = self.pedidos[0]
        self.assertEqual((q["engine"], q["q"], q["filters"]), (["mercado_libre"], [CAFE], ["ITEM_CONDITION:2230284"]), "só produto novo")
        self.assertNotIn("amazon_domain", q)
        ent = parcial[CAFE]
        self.assertEqual((ent["precos"]["onli-mercado-livre"]["preco"], ent["precos"]["onli-mercado-livre"]["frete"]), (19.9, 0))
        self.assertEqual(ent["links"]["onli-mercado-livre"], "https://www.mercadolivre.com.br/cafe-pilao/p/MLB19000001", "sem o rastro do «#»")
        self.assertEqual(ent["vistos"]["onli-mercado-livre"]["via"], "api")
        [t] = ent["tamanhos"]
        self.assertEqual((t["quantidade"], t["preco"], t.get("carrinho")), (1.0, 36.9, True), "o grátis da primeira compra fica com «+ frete»")
        self.assertEqual([(o["preco_normal"], o["preco_oferta"]) for o in cat["ofertas"]], [(24.9, 19.9)])
        S.busca_serpapi_ml(cfg)
        self.assertEqual(len(self.pedidos), 1, "a mesma consulta fica guardada por 12 horas")

    def test_o_link(self):
        S = self.S
        for link, pid, sai in (("https://www.mercadolivre.com.br/x/p/MLB1?pdp_filters=item_id:MLB2#polycard", "", "https://www.mercadolivre.com.br/x/p/MLB1?pdp_filters=item_id:MLB2"),
                               ("https://mercadolivre.com.br/x/p/MLB1", "", "https://mercadolivre.com.br/x/p/MLB1"),
                               ("https://click1.mercadolivre.com.br/mclics/clicks/external/MLB/count?a=1", "MLB19000001", None),
                               ("https://www.mercadolivre.com.br/mclics/clicks/external/MLB/count?a=1", "MLB19000001", None),
                               ("https://falso-mercadolivre.com.br/x", "MLB19000001", "https://www.mercadolivre.com.br/p/MLB19000001"),
                               ("", "MLB19000001", "https://www.mercadolivre.com.br/p/MLB19000001"), ("https://[::1", "", None), (None, "../sair", None), ("https://exemplo.com/x", "", None)):
            self.assertEqual(S._link_ml({"link": link, "product_id": pid}), sai, link)

    def test_preco_em_outro_formato(self):
        self.anuncios = [anuncio("Café Pilão Tradicional 500g", 1, price=18.5), dict(anuncio("Café Pilão Tradicional 500g", 1), price={"raw": "R$ 17,40"})]
        [(_, parcial)] = self.S.busca_serpapi_ml(self.cfg())
        self.assertEqual(parcial[CAFE]["precos"]["onli-mercado-livre"]["preco"], 17.4)

    def test_na_busca_vale_mais_que_o_google_shopping(self):
        S = self.S
        S.grava_segredos({"serpapi": {"key": "k", "amazon": True, "shopping": True}})

        def serp(p):
            eng = p.query["engine"][0]
            if eng == "google_shopping":
                return {"shopping_results": [{"title": "Café Pilão Tradicional 500g", "extracted_price": 22.9, "source": "Mercado Livre", "rating": 4.8,
                                              "product_link": "https://www.mercadolivre.com.br/velho"}]}
            return {"organic_results": [anuncio("Café Pilão Tradicional 500g", 20.9)] if eng == "mercado_libre" else []}
        self.lojas.rotas["/serpapi"] = serp
        res, rel, ja = S.busca_scripts(self.cfg(), ["online"], ler_folhetos=False)
        self.assertEqual((rel["mercadolivre"], rel["google_shopping"], ja["online"]), (1, 1, ["Mercado Livre"]))
        self.assertEqual(S.juntar_categorias([p for _, p in res])[CAFE]["precos"]["onli-mercado-livre"]["preco"], 20.9)

    def test_um_erro_nao_para_a_busca_das_outras(self):
        S = self.S
        S.busca_serpapi_ml = lambda cfg, itens=None: 1 / 0
        res, rel, ja = S.busca_scripts(self.cfg(), ["online"], ler_folhetos=False)
        self.assertEqual((res, rel.get("mercadolivre"), ja.get("online")), ([], None, None))
        self.assertIn("serpapi Mercado Livre", "\n".join(self.log))


class NasLojas(Cenario):
    """1.153.0 (EC-R45): em Mais › Lojas › Online, a Amazon e o Mercado Livre com os preços pelo SerpApi."""

    def setUp(self):
        super().setUp()
        self.S.grava_segredos({"serpapi": {"key": "k"}})
        self.pedidos, self.resposta = [], {"organic_results": [anuncio("Café Pilão Tradicional 500g", 0), anuncio("Filtro de Papel 30 unidades", 5.5), anuncio("Café Pilão Tradicional 500g", 19.9)]}

        def serp(p):
            self.pedidos.append(p.query["engine"][0])
            return self.resposta
        self.lojas.rotas["/serpapi"] = serp
        for m in ("amazon", "mercadolivre"):  # o site de cada uma não deixa
            self.S.MKT_SITES[m] = self.lojas.base + "/" + m
            self.lojas.paginas[f"/{m}/robots.txt"] = (200, "User-agent: *\nDisallow: /\n", "text/plain")

    def cfg(self, **kw):
        return self.config(**dict({"categorias": ["online"], "lista": [{"produto": CAFE}], "online": {"marketplaces": ["mercadolivre", "amazon"]}, "usar_ia": False}, **kw))

    def test_testar_agora(self):
        S = self.S
        st = S.testa_marketplace(self.cfg(), "mercadolivre", "Mercado Livre", {})
        self.assertEqual((st["como"], st["exemplo"], st["passos"]), ("api", "Café Pilão Tradicional 500g por R$ 19,90", ['✓ SerpApi: "café", Café Pilão Tradicional 500g por R$ 19,90.']))
        self.resposta = {"organic_results": [{"title": "Café Pilão Tradicional 500g", "extracted_price": 21.5, "asin": "B000000001"}]}
        st = S.testa_marketplace(self.cfg(), "amazon", "Amazon", {})
        self.assertEqual((st["como"], st["exemplo"]), ("api", "Café Pilão Tradicional 500g por R$ 21,50"))
        self.assertEqual(self.pedidos, ["mercado_libre", "amazon"])
        S.testa_marketplace(self.cfg(), "amazon", "Amazon", {})
        self.assertEqual(len(self.pedidos), 2, "testar de novo não gasta outra busca do plano")

    def test_testar_agora_sem_preco(self):
        S = self.S
        self.resposta = {"organic_results": []}
        st = S.testa_marketplace(self.cfg(), "mercadolivre", "Mercado Livre", {})
        self.assertEqual((st["como"], st["passos"][0]), ("nenhum", "✗ O SerpApi não trouxe produtos no teste."))
        self.assertIn("pede para programas não consultarem", st["passos"][1])
        self.resposta = (401, {"error": "Invalid API key"})
        st = S.testa_marketplace(self.cfg(), "amazon", "Amazon", {})
        self.assertEqual((st["como"], st["passos"][0]), ("nenhum", "✗ SerpApi: O SerpApi recusou a chave. Confira em serpapi.com."))
        # com a chave, mas a Amazon desligada no cartão: não gasta e não manda ligar o que já está ligado
        S.grava_segredos({"serpapi": {"key": "k", "amazon": False}})
        self.pedidos.clear()
        st = S.testa_marketplace(self.cfg(), "amazon", "Amazon", {})
        self.assertEqual((self.pedidos, [p for p in st["passos"] if "SerpApi" in p]), ([], []))
        S.grava_segredos({})
        for m, de in (("amazon", "da Amazon"), ("mercadolivre", "do Mercado Livre")):
            self.assertEqual(S.testa_marketplace(self.cfg(), m, S.MARKETPLACES[m], {})["passos"][0],
                             f"O SerpApi traz os preços {de} sem IA: ligue em Mais › Configurações › Integrações › Mais fontes de preço.")

    def test_quem_tem_o_preco_pela_api(self):
        """Pela chave e pela opção guardadas, também antes da primeira busca: a tela Lojas mandava ligar a IA numa loja com a chave ligada."""
        S = self.S
        self.assertEqual(S.pela_api(), ["amazon", "mercadolivre"])
        for guardado, api in (({"serpapi": {"key": "k", "amazon": False, "shopping": True}}, []), ({"serpapi": {"key": "k", "amazon": False, "ml": True}}, ["mercadolivre"]),
                              ({"serpapi": {"amazon": True, "ml": True}}, []), ({}, []),
                              ({"shopee": {"app_id": "1", "secret": "s"}, "aliexpress": {"app_key": "2", "secret": "t"}}, ["shopee", "aliexpress"])):
            with self.subTest(guardado):
                S.grava_segredos(guardado)
                self.assertEqual(S.pela_api(), api)

    def test_sem_a_ia_o_relatorio_diz_de_onde_veio(self):
        """Com a IA desligada, só as lojas da Shopee, do AliExpress e dos sites ficavam no relatório, e as Lojas diziam que a Amazon não tinha de onde
        tirar o preço. O que uma busca de tudo não trouxe sai do relatório."""
        S = self.S
        cfg = self.cfg()
        self.ofertas({"relatorio": {"shopee": 4, "folhetos": [], "sem_preco": []}})
        S.mesclar_resultado([], cfg, {"mercadolivre": 1})
        self.assertEqual({k: v for k, v in S.ler_json(S.OFERTAS)["relatorio"].items() if k in ("shopee", "mercadolivre")}, {"shopee": 4, "mercadolivre": 1}, "a de um item só acrescenta")
        S.mesclar_resultado([], cfg, {"amazon": 2, "google_shopping": 3}, completa=True)
        rel = S.ler_json(S.OFERTAS)["relatorio"]
        self.assertEqual((rel.get("amazon"), rel.get("google_shopping"), rel.get("shopee"), rel.get("mercadolivre")), (2, 3, None, None))


class LimiteAcabaNoMeio(Cenario):
    """1.153.0: o limite do SerpApi acaba no meio da busca: os itens que faltavam ficam com o preço de antes. A busca com a IA
    faz a lista de novo e tirava os deles, como se a loja tivesse dito que não tem."""
    ITENS = [{"produto": CAFE}, {"produto": "Leite Tirol 1 L"}]

    def serp(self, p):
        eng = p.query["engine"][0]
        self.vezes[eng] = self.vezes.get(eng, 0) + 1
        if self.acabou.get(eng) and self.vezes[eng] >= self.acabou[eng]:
            return {"error": "Your account has run out of searches."}
        nome, preco = ("Café Pilão Tradicional 500g", 20.0) if "Caf" in (p.query.get("q") or p.query.get("k"))[0] else ("Leite Tirol Integral 1L", 6.0)
        if eng == "google_shopping":
            return {"shopping_results": [{"title": nome, "extracted_price": preco + 2, "source": "Magalu", "rating": 4.8, "product_link": "https://www.magazineluiza.com.br/x"}]}
        if eng == "amazon":
            return {"organic_results": [{"asin": "B012345678", "title": nome, "extracted_price": preco + 1, "rating": 4.8, "link_clean": "https://www.amazon.com.br/dp/B012345678/"}]}
        return {"organic_results": [anuncio(nome, preco)]}

    def setUp(self):
        super().setUp()
        self.vezes, self.acabou = {}, {}
        self.lojas.rotas["/serpapi"] = self.serp
        self.S.grava_segredos({"serpapi": {"key": "k"}})
        self.ha.responde_ia("Pesquisar preços", {"lojas": [], "ofertas": [], "lista": []})
        self.config(categorias=["online"], lista=self.ITENS, opcoes={"itens_sem_preco": False},
                    online={"marketplaces": ["mercadolivre", "amazon", "magalu"], "mercados_entrega": False})

    def precos(self):
        return {i["produto"]: {r[5:]: self.S.valor_total(v) for r, v in i["precos"].items()} for i in self.S.ler_json(self.S.OFERTAS)["lista"]}

    def test_os_que_faltavam_ficam_como_antes(self):
        S = self.S
        S.buscar()
        tudo = {CAFE: {"magalu": 22.0, "amazon": 21.0, "mercado-livre": 20.0}, "Leite Tirol 1 L": {"magalu": 8.0, "amazon": 7.0, "mercado-livre": 6.0}}
        self.assertEqual((S.BUSCA["erro"], self.precos()), (None, tudo))
        for acabou in ({"google_shopping": 1, "amazon": 1, "mercado_libre": 1}, {"google_shopping": 2, "amazon": 2, "mercado_libre": 2}):
            with self.subTest(acabou):
                S.gravar_json(S.SERPAPI_CACHE, {})
                self.vezes, self.acabou = {}, acabou
                S.buscar()
                self.assertEqual((S.BUSCA["erro"], self.precos()), (None, tudo))
                self.assertEqual(set(self.vezes.values()), set(acabou.values()), "e para de perguntar")
        self.assertTrue(S._mudo("Leite Tirol 1 L", "Mercado Livre"))
        self.assertFalse(S._mudo(CAFE, "Mercado Livre"), "o café foi respondido")

    def test_a_resposta_cortada_no_meio(self):
        """A conexão cai com metade da resposta: conta como a loja que não respondeu, e a busca segue. Antes, o erro parava o
        Mercado Livre, jogava fora o preço que já tinha vindo e tirava o de antes dos outros."""
        S = self.S
        S.buscar()
        antes, abre = self.precos(), S.urllib.request.urlopen

        class Cortada:
            __enter__ = lambda r: r
            __exit__ = lambda r, *a: False

            def read(r, n=None):
                raise http.client.IncompleteRead(b'{"organic_results"')
        S.urllib.request.urlopen = lambda req, **k: Cortada() if "engine=mercado_libre" in req.full_url and "Leite" in req.full_url else abre(req, **k)
        self.addCleanup(setattr, S.urllib.request, "urlopen", abre)
        S.gravar_json(S.SERPAPI_CACHE, {})
        S.buscar()
        self.assertEqual((S.BUSCA["erro"], self.precos()), (None, antes))
        self.assertTrue(S._mudo("Leite Tirol 1 L", "Mercado Livre"))
        self.assertFalse(S._mudo(CAFE, "Mercado Livre"), "o café foi respondido")
        with self.assertRaisesRegex(OSError, "resposta cortada"):
            S._le(Cortada(), 10)

    def test_a_metade_tambem_e_conexao_que_caiu(self):
        """1.153.3: com um limite, o read devolve o que veio e não reclama: a página pela metade valia como a loja que respondeu, e a
        metade de cima de uma foto ficava guardada. Contra um servidor de mentira em 127.0.0.1."""
        S = self.S

        class Corta(http.server.BaseHTTPRequestHandler):
            log_message = lambda h, *a: None

            def do_GET(h):
                h.send_response(500 if h.path == "/recusa" else 200)
                h.send_header("Content-Length", "10" if h.path == "/inteira" else "5000")
                h.end_headers()
                h.wfile.write(b"0123456789")
            do_POST = do_GET
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Corta)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{srv.server_address[1]}"
        with S.urllib.request.urlopen(url + "/metade", timeout=5) as r, self.assertRaisesRegex(OSError, "resposta cortada: faltaram 4990 bytes"):
            S._le(r, 6000)
        for rota, limite, veio in (("/inteira", 6000, b"0123456789"), ("/inteira", None, b"0123456789"), ("/metade", 4, b"0123")):  # a grande demais é outra história
            with S.urllib.request.urlopen(url + rota, timeout=5) as r:
                self.assertEqual(S._le(r, limite), veio)

    def test_toda_leitura_da_rede_passa_pelo_le(self):
        with open(self.S.__file__, encoding="utf-8") as f:
            fonte = f.read()
        corpo = fonte[fonte.index("def _le("):fonte.index("def baixar(")]
        diretas = [x for x in re.findall(r"(?<![\w.])(?:r|e|resp|res)\.read\([^\n]*", fonte.replace(corpo, ""))]
        self.assertEqual(diretas, [], "a resposta cortada no meio só conta como a conexão que caiu pelo _le")

    def test_duas_consultas_ao_mesmo_tempo(self):
        """A nota de uma loja pedida no meio de uma busca: o que a busca guardou enquanto isso continua guardado e na conta do mês."""
        S = self.S
        S.gravar_json(S.SERPAPI_CACHE, {"_conta": {"mes": 250, "usadas": 10, "restam": 240}})

        def serp(p):
            if p.query["engine"][0] == "reclameaqui":
                S.serpapi_busca({"engine": "amazon", "k": "Café"}, "amz|cafe")
            return {"organic_results": []}
        self.lojas.rotas["/serpapi"] = serp
        S.serpapi_busca({"engine": "reclameaqui", "q": "Loja Lume"}, "ra|loja lume")
        d = S.ler_json(S.SERPAPI_CACHE)
        self.assertEqual((set(d), d["_conta"]["usadas"], d["_conta"]["restam"]), ({"_conta", "amz|cafe", "ra|loja lume"}, 12, 238))

    def test_a_loja_que_respondeu_que_nao_tem_sai(self):
        S = self.S
        S.buscar()
        S.gravar_json(S.SERPAPI_CACHE, {})
        self.vezes, self.acabou = {}, {"google_shopping": 1}
        de_antes = self.serp
        self.lojas.rotas["/serpapi"] = lambda p: {"organic_results": []} if p.query["engine"][0] == "amazon" else de_antes(p)
        S.buscar()
        self.assertEqual(self.precos(), {CAFE: {"magalu": 22.0, "mercado-livre": 20.0}, "Leite Tirol 1 L": {"magalu": 8.0, "mercado-livre": 6.0}},
                         "a Amazon respondeu sem o produto: sai; o da Magalu, que vinha do Google Shopping, fica")

    def test_consulta_recusada_so_pula_o_item(self):
        S = self.S
        de_antes = self.serp
        self.lojas.rotas["/serpapi"] = lambda p: {"error": "Engine indisponível"} if "Caf" in (p.query.get("q") or p.query.get("k"))[0] else de_antes(p)
        S.zera_consulta()
        res, _, _ = S.busca_scripts(S.ler_config(), ["online"], ler_folhetos=False)
        self.assertEqual(set(S.juntar_categorias([p for _, p in res])), {"Leite Tirol 1 L"})
        self.assertTrue(S._mudo(CAFE, "Mercado Livre"))
        self.assertFalse(S._mudo("Leite Tirol 1 L", "Mercado Livre"))


class SerpApiRotas(Servidor):
    def test_a_chave_do_mercado_livre(self):
        S = self.S
        st, d = self.pede("PUT", "/api/integracoes", {"serpapi": {"key": "minha-chave"}})
        self.assertEqual((st, d["serpapi"]["amazon"], d["serpapi"]["shopping"], d["serpapi"]["ml"]), (200, True, True, True))
        # desligar a Amazon não desliga o Mercado Livre junto
        st, d = self.pede("PUT", "/api/integracoes", {"serpapi": {"amazon": False}})
        self.assertEqual((d["serpapi"]["amazon"], d["serpapi"]["ml"]), (False, True))
        st, d = self.pede("PUT", "/api/integracoes", {"serpapi": {"ml": False}})
        self.assertEqual((d["serpapi"]["shopping"], d["serpapi"]["ml"]), (True, False))
        self.assertEqual(S.serpapi_conf(), {"key": "minha-chave", "amazon": False, "shopping": True, "ml": False})
        # quem já usava com uma das duas desligada: o Mercado Livre começa desligado, e fica assim ao mudar a outra
        S.grava_segredos({"serpapi": {"key": "k", "amazon": False, "shopping": True}})
        self.assertFalse(self.pede("GET", "/api/integracoes")[1]["serpapi"]["ml"])
        st, d = self.pede("PUT", "/api/integracoes", {"serpapi": {"amazon": True}})
        self.assertEqual((d["serpapi"]["amazon"], d["serpapi"]["ml"]), (True, False))

    def test_a_chave_recusada_continua_com_erro(self):
        """O «Com erro» das Integrações vale também ao reabrir o app e ao mexer nas opções, até a chave passar ou mudar."""
        S, lj = self.S, self.lojas
        recusa, frase = {"error": "Invalid API key. Your API key should be here: https://exemplo"}, "O SerpApi recusou a chave. Confira em serpapi.com."
        conta = {"searches_per_month": 250, "this_month_usage": 3, "total_searches_left": 247}
        testa, le = lambda: self.pede("POST", "/api/integracoes/testar", {"servico": "serpapi"})[1], lambda: self.pede("GET", "/api/integracoes")[1]["serpapi"].get("recusada")
        self.pede("PUT", "/api/integracoes", {"serpapi": {"key": "chave-errada"}})
        self.assertIsNone(le())
        lj.rotas["/serpapi/account"] = lambda p: recusa
        self.assertEqual((testa()["recusada"], le()), (frase, frase))
        self.assertNotIn("chave-errada", str(S.ler_json(S.RECUSADAS)))
        self.assertEqual(self.pede("PUT", "/api/integracoes", {"serpapi": {"ml": False}})[1]["serpapi"]["recusada"], frase, "mexer na opção não é outra chave")
        lj.rotas["/serpapi/account"] = lambda p: (500, {"erro": 1})
        self.assertNotIn("recusou a chave", testa()["msg"])
        self.assertEqual(le(), frase, "sem resposta não quer dizer que passou")
        self.pede("PUT", "/api/integracoes", {"serpapi": {"key": "outra-chave"}})
        self.assertIsNone(le(), "outra chave: ninguém recusou")
        lj.rotas["/serpapi/account"] = lambda p: recusa
        self.assertEqual(testa()["recusada"], frase)
        lj.rotas["/serpapi/account"] = lambda p: dict(conta, total_searches_left=0)
        self.assertNotIn("recusada", testa(), "a chave vale, só acabaram as buscas")
        lj.rotas["/serpapi/account"] = lambda p: recusa
        testa()
        lj.rotas["/serpapi/account"] = lambda p: conta
        self.assertNotIn("recusada", testa())
        self.assertIsNone(le())

    def test_rotas_http_integracoes(self):
        S, lj = self.S, self.lojas
        lj.rotas["/serpapi/account"] = lambda p: {"searches_per_month": 250, "this_month_usage": 3, "total_searches_left": 247}
        S.grava_segredos({})
        # PUT sem chave -> 400
        st, d = self.pede("PUT", "/api/integracoes", {"serpapi": {"amazon": True}})
        self.assertEqual(st, 400)
        # PUT salva chave
        st, d = self.pede("PUT", "/api/integracoes", {"serpapi": {"key": "minha-chave", "amazon": True, "shopping": False}})
        self.assertEqual(st, 200)
        self.assertTrue(d["serpapi"]["tem_chave"])
        self.assertFalse(d["serpapi"]["shopping"])
        # PUT muda só opção, mantendo a chave
        st, d = self.pede("PUT", "/api/integracoes", {"serpapi": {"shopping": True}})
        self.assertEqual(st, 200)
        self.assertTrue(d["serpapi"]["shopping"])
        self.assertEqual(S.serpapi_chave(), "minha-chave")
        # POST testar
        st, d = self.pede("POST", "/api/integracoes/testar", {"servico": "serpapi"})
        self.assertEqual(st, 200)
        self.assertTrue(d["ok"])
        self.assertEqual(d["cota"]["restam"], 247)
        # GET /api/integracoes devolve tem_chave e cota, nunca a chave
        st, d = self.pede("GET", "/api/integracoes")
        self.assertEqual(st, 200)
        self.assertTrue(d["serpapi"]["tem_chave"])
        self.assertEqual(d["serpapi"]["cota"]["usadas"], 3)
        self.assertNotIn("minha-chave", str(d))
        # PUT null apaga chave e cache
        st, d = self.pede("PUT", "/api/integracoes", {"serpapi": None})
        self.assertEqual(st, 200)
        self.assertFalse(d["serpapi"]["tem_chave"])
        self.assertIsNone(S.serpapi_chave())


if __name__ == "__main__":
    unittest.main()
