"""1.118.0: «Esse preço está bom?». O transporte (busca_web.py: o Gemini com a busca do Google e a central do CorrerIA),
a escolha (Pelo CorrerIA, Chave própria, Desligado), o histórico daqui primeiro e depois a faixa da web (guardada 7
dias), o veredito (bom, normal, caro) com a linha e as fontes, o Uso da IA, os erros, a ferramenta e as rotas. Só vão o
produto e o tamanho: nada do CEP, da casa ou da cidade. Tudo com o Gemini e a central falsos."""
import json
import os
import threading
import urllib.request

from apoio import CEP, Cenario

HOJE = "2026-11-02"
GER = "/gemini/models/gemini-2.5-flash:generateContent"
BUS = "/api/central/buscar"
FONTES = [{"web": {"uri": "https://loja-um.example/cafe", "title": "Loja Um"}}, {"web": {"uri": "https://loja-dois.example/c", "title": "Loja Dois"}},
          {"web": {"uri": "https://loja-um.example/cafe", "title": "Loja Um de novo"}}, {"retrievedContext": {"uri": "x"}}]


def gemini(lojas, pedidos, codigo=200, texto=None, cab=None):
    def f(p):
        pedidos.append((p.cabecalhos, json.loads(p.corpo)))
        if codigo != 200:
            return (codigo, {"error": {"message": "falso"}}, "application/json", cab or {})
        t = texto if texto is not None else 'Achei:\n```json\n{"min": 20, "max": 30, "tipico": 25, "resumo": "Entre R$ 20 e R$ 30."}\n```'
        return {"candidates": [{"content": {"parts": [{"text": t}]}, "groundingMetadata": {"groundingChunks": FONTES}}]}
    lojas.rotas[GER] = f


class Base(Cenario):
    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: HOJE
        self.ped = []
        gemini(self.lojas, self.ped)
        self.S.grava_segredos({"gemini": {"key": "AIza-teste-1234"}})
        self.config(preco_bom="chave")

    def central(self, com=True):
        os.makedirs(os.path.dirname(self.S.CENTRAL_ARQ), exist_ok=True)
        with open(self.S.CENTRAL_ARQ, "w", encoding="utf-8") as f:
            json.dump({"versao": 1, "url": "http://127.0.0.1:9", "ip_url": self.lojas.base,
                       **({"buscar": {"modelo": "gemini-2.5-flash", "rota": BUS}} if com else {})}, f)

    def pb(self, produto="Café Vale 500 g", preco=21.9, tam=None):
        return self.S.preco_bom(self.S.ler_config(), produto, preco, tam)


class Transporte(Base):
    def test_o_texto_vira_dados(self):
        bw = self.S.busca_web
        self.assertEqual(bw.dados_do_texto('```json\n{"a": 1}\n```'), {"a": 1})
        self.assertEqual(bw.dados_do_texto('A faixa: {"min": 2} e pronto.'), {"min": 2})
        self.assertIsNone(bw.dados_do_texto("sem nada"))
        self.assertIsNone(bw.dados_do_texto("{quebrado"))
        self.assertIsNone(bw.dados_do_texto("[1, 2]"))

    def test_pelo_gemini(self):
        bw = self.S.busca_web
        r = bw.pelo_gemini("Pergunta?", "Instruções.", "AIza-teste-1234")
        self.assertEqual(r["dados"]["tipico"], 25)
        self.assertEqual(r["fontes"], [{"titulo": "Loja Um", "url": "https://loja-um.example/cafe"}, {"titulo": "Loja Dois", "url": "https://loja-dois.example/c"}])
        cab, corpo = self.ped[0]
        self.assertEqual(corpo["tools"], [{"google_search": {}}])
        self.assertEqual(corpo["systemInstruction"]["parts"][0]["text"], "Instruções.")
        self.assertEqual({k.lower(): v for k, v in cab.items()}["x-goog-api-key"], "AIza-teste-1234")
        for codigo, trecho in ((403, "recusou a chave (403)"), (500, "erro 500")):
            gemini(self.lojas, [], codigo)
            with self.assertRaisesRegex(bw.ErroSentido, trecho.replace("(", r"\(").replace(")", r"\)")):
                bw.pelo_gemini("P", "I", "k")
        gemini(self.lojas, [], 429, cab={"Retry-After": "40"})
        with self.assertRaises(bw.ErroSentido) as e:
            bw.pelo_gemini("P", "I", "k")
        self.assertEqual((e.exception.codigo, e.exception.espera), (429, 40.0))
        gemini(self.lojas, [], texto="")
        with self.assertRaisesRegex(bw.ErroSentido, "sem o texto"):
            bw.pelo_gemini("P", "I", "k")
        self.lojas.rotas[GER] = lambda p: {"candidates": []}
        with self.assertRaisesRegex(bw.ErroSentido, "sem o texto"):
            bw.pelo_gemini("P", "I", "k")

    def test_pela_central(self):
        bw, ped = self.S.busca_web, []

        def central(p):
            ped.append((p.cabecalhos, json.loads(p.corpo)))
            return {"texto": "ok", "dados": {"min": 1, "max": 2, "tipico": 1.5}, "fontes": [{"titulo": "Fonte", "url": "https://fonte.example"}, {"url": "ftp://x"}],
                    "modelo": "gemini-x"}
        self.lojas.rotas[BUS] = central
        c = {"url": "http://127.0.0.1:9", "ip_url": self.lojas.base, "buscar": {"modelo": "m", "rota": BUS}}
        r = bw.pelo_correria("P?", "I.", c, "chave-app", "economia")
        self.assertEqual((r["dados"]["tipico"], r["fontes"], r["modelo"]), (1.5, [{"titulo": "Fonte", "url": "https://fonte.example"}], "gemini-x"))
        cab, corpo = ped[0]
        cab = {k.lower(): v for k, v in cab.items()}
        self.assertEqual((cab["authorization"], cab["x-app"]), ("Bearer chave-app", "economia"))
        self.assertEqual(corpo, {"pergunta": "P?", "instrucoes": "I.", "formato": "json"})
        self.lojas.rotas[BUS] = lambda p: {"texto": 'O JSON: {"tipico": 9}', "fontes": []}
        self.assertEqual(bw.pelo_correria("P", "I", c, "k", "economia")["dados"], {"tipico": 9}, "sem dados: o JSON do texto")
        for codigo, corpo_r, trecho in ((401, {}, "recusou o pedido"), (503, {"erro": "O CorrerIA ainda não tem a chave do Gemini."}, "ainda não tem"),
                                        (500, {}, "erro 500")):
            self.lojas.rotas[BUS] = lambda p, c_=codigo, r_=corpo_r: (c_, r_)
            with self.assertRaisesRegex(bw.ErroSentido, trecho):
                bw.pelo_correria("P", "I", c, "k", "economia")
        self.lojas.rotas[BUS] = lambda p: (429, {"espera": 12})
        with self.assertRaises(bw.ErroSentido) as e:
            bw.pelo_correria("P", "I", c, "k", "economia")
        self.assertEqual(e.exception.espera, 12.0)
        self.lojas.rotas[BUS] = lambda p: {"texto": ""}
        with self.assertRaisesRegex(bw.ErroSentido, "sem o texto"):
            bw.pelo_correria("P", "I", c, "k", "economia")
        with self.assertRaisesRegex(bw.ErroSentido, "ainda não busca"):
            bw.pelo_correria("P", "I", {"url": self.lojas.base}, "k", "economia")
        with self.assertRaisesRegex(bw.ErroSentido, "Sem conexão"):
            bw.pelo_correria("P", "I", {"url": "http://127.0.0.1:9", "buscar": {"rota": BUS}}, "k", "economia")


class Veredito(Base):
    def test_pela_web_e_guardada(self):
        S = self.S
        r = self.pb()
        self.assertEqual((r["ok"], r["veredito"], r["tamanho"]), (True, "bom", "500 g"))
        self.assertEqual(r["texto"], "R$ 21,90: abaixo do comum na web (de R$ 20,00 a R$ 30,00, em geral R$ 25,00).")
        self.assertEqual([f["titulo"] for f in r["fontes"]], ["Loja Um", "Loja Dois"])
        corpo = json.dumps(self.ped[0][1], ensure_ascii=False)
        self.assertIn("«Café Vale 500 g», na embalagem de 500 g,", corpo)
        self.assertNotIn(CEP[:5], corpo, "nada do CEP")
        self.assertNotIn("cidade:", corpo.lower())
        self.assertEqual(S.uso_resumo()["hoje"]["tipos"].get("preco_bom"), 1, "conta no Uso da IA")
        self.assertEqual((self.pb(preco=25.5)["veredito"], self.pb(preco=27)["veredito"]), ("normal", "caro"))
        self.assertEqual(len(self.ped), 1, "a faixa guardada: um pedido só")
        if os.name != "nt":
            self.assertEqual(os.stat(S.PRECO_BOM_ARQ).st_mode & 0o777, 0o600)
        S.hoje_br = lambda: "2026-11-09"
        self.pb()
        self.assertEqual(len(self.ped), 2, "7 dias depois: de novo")

    def test_o_historico_daqui_primeiro(self):
        S = self.S
        S.gravar_json(S.PRECOS_DIA, {
            "café vale 500 g": {"nome": "Café Vale 500 g", "dias": {"2026-10-01": [30.0, "Mercado Aurora"], "2026-10-08": [31.0, "Mercado Aurora"],
                                                                     "2026-10-15": [29.0, "Mercado Brisa"], "2025-01-01": [5.0, "Mercado Aurora"]}},
            "café vale 1 kg": {"nome": "Café Vale 1 kg", "dias": {"2026-10-01": [50.0, "Mercado Aurora"]}}})
        r = self.pb(preco=25)
        self.assertEqual(r["veredito"], "bom", "pela mediana daqui (30), não pela web (25)")
        self.assertEqual(r["hist"], {"media": 30.0, "dias": 3, "menor": 29.0}, "sem o de mais de 6 meses nem o de outro tamanho")
        self.assertEqual(r["texto"], "R$ 25,00: abaixo do que o EconomIA viu (R$ 30,00, a mediana de 3 dias); na web, de R$ 20,00 a R$ 30,00, em geral R$ 25,00.")
        gemini(self.lojas, [], 500)
        S.hoje_br = lambda: "2026-11-20"
        r = self.pb(preco=33)
        self.assertEqual((r["veredito"], r["fontes"], r["web"]), ("caro", [], None), "a web com erro: só o histórico")
        self.assertEqual(r["texto"], "R$ 33,00: acima do que o EconomIA viu (R$ 30,00, a mediana de 3 dias).")

    def test_sem_resposta(self):
        S = self.S
        gemini(self.lojas, [], 429, cab={"Retry-After": "60"})
        r = self.pb()
        self.assertEqual((r["ok"], r["msg"]), (False, "O Gemini pediu para esperar (a cota acabou por agora)."))
        self.assertGreater(S._PRECO_BOM["espera_ate"], 0)
        self.assertEqual(S.uso_resumo()["hoje"]["cota"], 1)
        n = len(self.lojas.pedidos)
        self.pb(produto="Arroz Campo 5 kg")
        self.assertEqual(len(self.lojas.pedidos), n, "esperando: nenhum pedido")
        S._PRECO_BOM["espera_ate"] = 0
        gemini(self.lojas, [], texto='{"resumo": "não achei"}')
        self.assertEqual(self.pb(produto="Feijão Serra 1 kg")["msg"], "A busca não achou o preço desse produto.")
        gemini(self.lojas, [], texto='{"min": 30, "max": 20}')
        self.assertEqual(self.pb(produto="Óleo Sol 900 ml", preco=25)["texto"], "R$ 25,00: perto do comum na web (de R$ 20,00 a R$ 30,00, em geral R$ 25,00).",
                         "o mínimo e o máximo trocados; sem o típico, o meio")
        gemini(self.lojas, [], texto='{"tipico": 10}')
        self.assertEqual(self.pb(produto="Sal Mar 1 kg", preco=10)["texto"], "R$ 10,00: perto do comum na web (em geral R$ 10,00).")
        self.assertEqual(self.pb(produto="", preco=1)["msg"], "Falta o produto ou o preço.")
        self.assertEqual(self.pb(preco="x")["msg"], "Falta o produto ou o preço.")

    def test_desligado_nada_roda(self):
        S = self.S
        self.config(preco_bom="desligado")
        self.assertEqual(self.pb(), {"ok": False, "msg": S.PRECO_BOM_DESLIGADO})
        self.assertEqual(self.ped, [])
        self.assertNotIn("preco_bom", [f["nome"] for f in S.ferramentas_ligadas(S.ler_config())])
        self.assertFalse(S.recursos(S.ler_config())["preco_bom"])
        self.config(preco_bom="chave")
        self.assertIn("preco_bom", [f["nome"] for f in S.ferramentas_ligadas(S.ler_config())])
        S.grava_segredos({"gemini": None})
        self.assertIsNone(S.preco_bom_modo(S.ler_config()), "chave própria sem a chave")

    def test_a_escolha_e_o_correria(self):
        S, ped = self.S, []
        self.config()
        self.assertIsNone(S.preco_bom_modo(S.ler_config()), "sem escolha e sem o CorrerIA: desligado")
        self.assertEqual(S.preco_bom_estado(S.ler_config())["correria"]["msg"], "Pelo CorrerIA: ligue o CorrerIA acima, em Integrações.")
        self.config(correria=True)
        self.central(com=False)
        self.assertEqual(S.preco_bom_estado(S.ler_config())["correria"]["msg"], "Pelo CorrerIA: o CorrerIA ainda não busca na web.")
        self.central()
        self.assertEqual(S.preco_bom_modo(S.ler_config()), "correria", "sem escolha, o CorrerIA quando dá")

        def central(p):
            ped.append((p.cabecalhos, json.loads(p.corpo)))
            return {"texto": "{}", "dados": {"min": 20, "max": 30, "tipico": 25}, "fontes": [{"titulo": "Fonte", "url": "https://fonte.example"}], "modelo": "gemini-x"}
        self.lojas.rotas[BUS] = central
        r = self.pb()
        self.assertEqual((r["veredito"], r["fontes"]), ("bom", [{"titulo": "Fonte", "url": "https://fonte.example"}]))
        cab = {k.lower(): v for k, v in ped[0][0].items()}
        self.assertEqual(cab["authorization"], "Bearer " + S.correria_chave())
        self.assertNotIn(CEP[:5], json.dumps(ped[0][1]))
        self.assertIn("Gemini pelo CorrerIA", S.uso_resumo()["hoje"]["ias"])
        self.assertEqual(self.ped, [], "nada pela chave própria")

    def test_a_ferramenta(self):
        t = self.S.usar_ferramenta("preco_bom", {"produto": "Café Vale 500 g", "preco": 21.9}, "Claude")
        self.assertEqual(t, "Bom. R$ 21,90: abaixo do comum na web (de R$ 20,00 a R$ 30,00, em geral R$ 25,00).\n"
                            "Fontes: Loja Um (https://loja-um.example/cafe); Loja Dois (https://loja-dois.example/c).")
        self.config(preco_bom="desligado")
        self.assertEqual(self.S._ferr_preco_bom({"produto": "Café", "preco": 1}, self.S.ler_config(), {}), self.S.PRECO_BOM_DESLIGADO)


class Rotas(Base):
    def setUp(self):
        super().setUp()
        S = self.S
        self.srv = S.ThreadingHTTPServer(("127.0.0.1", 0), S.Painel)
        self.srv.daemon_threads = True
        self.porta = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        self.ofertas({"versao": 2, "categorias": [{"id": "mercados", "nome": "Mercados", "redes": [{"id": "aurora", "nome": "Mercado Aurora"}], "lojas": [],
                                                   "ofertas": [{"id": "of1", "rede": "aurora", "produto": "Café Vale · 500 g", "preco_oferta": 21.9}]}]})

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        super().tearDown()

    def pede(self, metodo, caminho, corpo=None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.porta}{caminho}", data=json.dumps(corpo).encode() if corpo is not None else None,
                                     method=metodo, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read())

    def test_as_rotas(self):
        S = self.S
        j = self.pede("GET", "/api/integracoes")
        self.assertEqual((j["preco_bom"]["escolha"], j["preco_bom"]["modo"], j["preco_bom"]["tem_chave"]), ("chave", "chave", True))
        j = self.pede("POST", "/api/preco-bom", {"id": "of1"})
        self.assertEqual((j["veredito"], j["tamanho"]), ("bom", "500 g"))
        self.assertIn("«Café Vale», na embalagem de 500 g,", json.dumps(self.ped[0][1], ensure_ascii=False))
        self.assertEqual(self.pede("POST", "/api/preco-bom", {"id": "sumiu"}), {"ok": False, "msg": S.OFERTA_SUMIU})
        self.assertEqual(self.pede("POST", "/api/preco-bom", {"produto": "Café Vale 500 g", "preco": 27})["veredito"], "caro")
        rev = S.ler_config()["rev"]
        j = self.pede("PUT", "/api/integracoes", {"preco_bom": "desligado"})
        self.assertEqual(j["preco_bom"]["modo"], "")
        cfg = dict(S.ler_config(), rev=rev)
        cfg.pop("preco_bom")
        self.assertTrue(self.pede("PUT", "/api/config", cfg).get("ok"), "a página com a revisão de antes: sem conflito")
        self.assertEqual(S.ler_config()["preco_bom"], "desligado", "a escolha fica (o diário)")
