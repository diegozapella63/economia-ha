"""1.118.0: «Esse preço está bom?». 1.125.0: pela IA de pesquisar na internet (a tarefa de IA do Home Assistant ou o Claude
e o Gemini do CorrerIA que pesquisa), com o Usar IA ligado; o histórico daqui primeiro e depois a faixa da web (guardada 7
dias), o veredito (bom, normal, caro) com a linha e as fontes, o Uso da IA, os erros, a ferramenta e as rotas. Só vão o
produto e o tamanho: nada do CEP, da casa ou da cidade. Tudo com o Home Assistant e o CorrerIA falsos."""
import json
import os
import threading
import urllib.request

from apoio import CEP, Cenario
from ha_falso import Erro
from test_central_ia import USO, CorreriaFalso, central

HOJE = "2026-11-02"
FONTES = [{"titulo": "Loja Um", "url": "https://loja-um.example/cafe"}, {"titulo": "Loja Dois", "url": "https://loja-dois.example/c"},
          {"titulo": "Loja Um de novo", "url": "https://loja-um.example/cafe"}, {"url": "x"}]
FAIXA = {"min": 20, "max": 30, "tipico": 25, "resumo": "Entre R$ 20 e R$ 30.", "fontes": FONTES}


class Base(Cenario):
    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: HOJE
        self.ha.tarefa_ia("ai_task.da_casa", "IA da casa")
        self.responde(FAIXA)
        self.config()

    def responde(self, resp):
        self.ha.regras_ia.clear()
        self.ha.responde_ia("se o preço está bom", resp)

    def pedidos(self):
        return [c for c in self.ha.chamadas_ia if c.get("task_name") == "EconomIA: Conferir se o preço está bom"]

    def pb(self, produto="Café Vale 500 g", preco=21.9, tam=None):
        return self.S.preco_bom(self.S.ler_config(), produto, preco, tam)


class Veredito(Base):
    def test_pela_web_e_guardada(self):
        S = self.S
        r = self.pb()
        self.assertEqual((r["ok"], r["veredito"], r["tamanho"]), (True, "bom", "500 g"))
        self.assertEqual(r["texto"], "R$ 21,90: abaixo do comum na web (de R$ 20,00 a R$ 30,00, em geral R$ 25,00).")
        self.assertEqual([f["titulo"] for f in r["fontes"]], ["Loja Um", "Loja Dois"], "sem repetir e só endereços")
        corpo = json.dumps(self.pedidos()[0], ensure_ascii=False)
        self.assertIn("«Café Vale 500 g», na embalagem de 500 g,", corpo)
        self.assertNotIn(CEP[:5], corpo, "nada do CEP")
        self.assertNotIn("cidade:", corpo.lower())
        self.assertEqual(S.uso_resumo()["hoje"]["tipos"].get("preco_bom"), 1, "conta no Uso da IA")
        self.assertEqual((self.pb(preco=25.5)["veredito"], self.pb(preco=27)["veredito"]), ("normal", "caro"))
        self.assertEqual(len(self.pedidos()), 1, "a faixa guardada: um pedido só")
        if os.name != "nt":
            self.assertEqual(os.stat(S.PRECO_BOM_ARQ).st_mode & 0o777, 0o600)
        S.hoje_br = lambda: "2026-11-09"
        self.pb()
        self.assertEqual(len(self.pedidos()), 2, "7 dias depois: de novo")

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
        self.responde(Erro(500, "falhou"))
        S.hoje_br = lambda: "2026-11-20"
        r = self.pb(preco=33)
        self.assertEqual((r["veredito"], r["fontes"], r["web"]), ("caro", [], None), "a web com erro: só o histórico")
        self.assertEqual(r["texto"], "R$ 33,00: acima do que o EconomIA viu (R$ 30,00, a mediana de 3 dias).")

    def test_respostas_que_nao_servem(self):
        S = self.S
        self.responde({"resumo": "não achei"})
        self.assertEqual(self.pb(produto="Feijão Serra 1 kg")["msg"], "A busca não achou o preço desse produto.")
        self.responde({"min": 30, "max": 20})
        self.assertEqual(self.pb(produto="Óleo Sol 900 ml", preco=25)["texto"], "R$ 25,00: perto do comum na web (de R$ 20,00 a R$ 30,00, em geral R$ 25,00).",
                         "o mínimo e o máximo trocados; sem o típico, o meio")
        self.responde({"tipico": 10, "fontes": "x"})
        r = self.pb(produto="Sal Mar 1 kg", preco=10)
        self.assertEqual((r["texto"], r["fontes"]), ("R$ 10,00: perto do comum na web (em geral R$ 10,00).", []))
        self.responde({"erro": "sem_busca"})
        self.assertTrue(self.pb(produto="Mel Flor 300 g")["msg"].startswith("A IA escolhida não usou a busca na web."))
        self.responde("sem JSON")
        self.assertTrue(self.pb(produto="Chá Erva 10 g")["msg"])
        self.assertEqual(self.pb(produto="", preco=1)["msg"], "Falta o produto ou o preço.")
        self.assertEqual(self.pb(preco="x")["msg"], "Falta o produto ou o preço.")
        S._PRECO_BOM.update(espera_ate=S.time.time() + 60, erro=None)
        n = len(self.pedidos())
        self.assertEqual(self.pb(produto="Aveia Grão 1 kg")["msg"], "O EconomIA não viu esse produto antes, e a busca não respondeu. Tente de novo.")
        self.assertEqual(len(self.pedidos()), n, "esperando: nenhum pedido")

    def test_sem_o_usar_ia_nada_roda(self):
        """1.125.0: o Esse preço está bom? vai com o Usar IA (a escolha própria e o Gemini fixo saíram)."""
        S = self.S
        self.config(usar_ia=False)
        self.assertEqual(self.pb(), {"ok": False, "msg": S.PRECO_BOM_DESLIGADO})
        self.assertEqual(self.pedidos(), [])
        self.assertNotIn("preco_bom", [f["nome"] for f in S.ferramentas_ligadas(S.ler_config())])
        self.assertFalse(S.recursos(S.ler_config())["preco_bom"])
        self.assertEqual(S.preco_bom_estado(S.ler_config())["modo"], "", "sem o botão")
        self.config(preco_bom="desligado")  # a escolha de antes não vale mais
        self.assertIn("preco_bom", [f["nome"] for f in S.ferramentas_ligadas(S.ler_config())])
        self.assertEqual(S.preco_bom_estado(S.ler_config()), {"modo": "ia", "erro": None})

    def test_a_ferramenta(self):
        t = self.S.usar_ferramenta("preco_bom", {"produto": "Café Vale 500 g", "preco": 21.9}, "Claude")
        self.assertEqual(t, "Bom. R$ 21,90: abaixo do comum na web (de R$ 20,00 a R$ 30,00, em geral R$ 25,00).\n"
                            "Fontes: Loja Um (https://loja-um.example/cafe); Loja Dois (https://loja-dois.example/c).")
        self.config(usar_ia=False)
        self.assertEqual(self.S._ferr_preco_bom({"produto": "Café", "preco": 1}, self.S.ler_config(), {}), self.S.PRECO_BOM_DESLIGADO)


class PeloCorreria(Base):
    """1.125.0 (o dono: "nao aparece a opção no pesquisar na internet para o claude direto pelo correria"): com o Claude ou o
    Gemini do CorrerIA na IA de pesquisar, o pedido vai à central com o pesquisar."""

    def setUp(self):
        super().setUp()
        self.cr = CorreriaFalso(lambda c: (200, {"data": json.dumps(FAIXA), "uso": USO}, {}))
        self.addCleanup(self.cr.fechar)
        self.arq = central(self.S.CENTRAL_ARQ, self.cr.url, pesquisar=True)
        self.config(correria=True, ia={"busca": "correria.gemini"})

    def test_vai_a_central_com_o_pesquisar(self):
        S = self.S
        r = self.pb()
        self.assertEqual((r["veredito"], [f["titulo"] for f in r["fontes"]]), ("bom", ["Loja Um", "Loja Dois"]))
        caminho, cab, corpo = self.cr.pedidos[0]
        self.assertEqual((corpo["ia"], corpo.get("pesquisar"), corpo["task_name"]), ("correria.gemini", True, "EconomIA: Conferir se o preço está bom"))
        self.assertEqual(cab["Authorization"], "Bearer " + S.correria_chave())
        self.assertNotIn(CEP[:5], json.dumps(corpo))
        self.assertEqual(self.pedidos(), [], "o Home Assistant não é chamado")
        self.assertIn("correria.gemini", S.uso_resumo()["hoje"]["ias"], "no Uso da IA, pelo CorrerIA")

    def test_o_limite_do_dia(self):
        S = self.S
        self.cr.responder = lambda c: (429, {"erro": "Limite.", "espera": 60}, {})
        r = self.pb()
        self.assertEqual((r["ok"], r["msg"]), (False, "O limite do dia no CorrerIA acabou. Tente de novo em 1 min."))
        self.assertGreater(S._PRECO_BOM["espera_ate"], 0)
        self.assertEqual(S.uso_resumo()["hoje"]["cota"], 1)
        n = len(self.cr.pedidos)
        self.pb(produto="Arroz Campo 5 kg")
        self.assertEqual(len(self.cr.pedidos), n, "esperando: nenhum pedido")
        S._PRECO_BOM["espera_ate"] = 0
        central(self.arq, self.cr.url)
        self.assertIn("não está mais disponível", self.pb(produto="Mel Flor 1 kg")["msg"], "o CorrerIA deixou de pesquisar: a escolhida saiu")
        self.assertEqual(len(self.cr.pedidos), n)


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
        self.assertEqual(self.pede("GET", "/api/integracoes")["preco_bom"], {"modo": "ia", "erro": None})
        j = self.pede("POST", "/api/preco-bom", {"id": "of1"})
        self.assertEqual((j["veredito"], j["tamanho"]), ("bom", "500 g"))
        self.assertIn("«Café Vale», na embalagem de 500 g,", json.dumps(self.pedidos()[0], ensure_ascii=False))
        self.assertEqual(self.pede("POST", "/api/preco-bom", {"id": "sumiu"}), {"ok": False, "msg": S.OFERTA_SUMIU})
        self.assertEqual(self.pede("POST", "/api/preco-bom", {"produto": "Café Vale 500 g", "preco": 27})["veredito"], "caro")
        self.pede("PUT", "/api/integracoes", {"preco_bom": "desligado"})
        self.assertNotIn("preco_bom", S.ler_config(), "1.125.0: a escolha própria saiu")
        self.config(usar_ia=False)
        self.assertEqual(self.pede("GET", "/api/integracoes")["preco_bom"]["modo"], "", "sem o botão")
        self.assertEqual(self.pede("POST", "/api/preco-bom", {"id": "of1"}), {"ok": False, "msg": S.PRECO_BOM_DESLIGADO})
