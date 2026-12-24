"""SerpApi (Amazon Brasil e Google Shopping Brasil): busca de preços pela API, cota mensal, cache e rotas."""
import time
import json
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
        self.assertEqual(S._frete_serpapi(["Frete grátis em pedidos acima de R$ 79"], prime=False, tem_prime=False), 79.0)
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
        self.assertEqual(S.mkts_online(cfg), ["Mercado Livre"], "Amazon sai da IA quando vem pela API")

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

class SerpApiRotas(Servidor):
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
