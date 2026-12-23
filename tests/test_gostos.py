"""1.105.0 (o dono, no InventarIA 1.178.0: "Amados e odiados"; "eu poder odiar uma marca um produto para nunca sugerir"): o
que a casa ama e o que odeia, lido do /api/integracao/consumiveis do InventarIA. Os amados ganham o coração, o porquê e a
conta do preço na lista; os odiados nunca são sugeridos (os preços, os tamanhos, os similares, as promoções, a busca, a
Conversa e as ferramentas). Uma casa inventada: as marcas Rex, Zeta e Ômega."""
import json
import threading
import time
import urllib.request
from unittest import mock

from apoio import Cenario, categoria
from test_api_fluxos import Servidor
from test_compras import InventarioFalso

GOSTOS = [
    {"nome": "Sabonete Rex Aveia", "categoria": "Higiene", "gosto": "amei", "porque": "Não resseca a pele"},
    {"nome": "Detergente Beta", "categoria": "Limpeza", "gosto": "odiei", "porque": "Cheiro forte"},
    {"nome": "Sabonete Rex Aveia", "gosto": "amei"},  # repetido: fica o primeiro
    {"nome": "", "gosto": "amei"}, {"nome": "Leite", "gosto": "talvez"}, "x",
]
ODIADOS = [{"tipo": "marca", "nome": "Zeta", "porque": "Mancha a roupa"}, {"tipo": "produto", "nome": "Amaciante Ômega"},
           {"tipo": "outro", "nome": "Nada"}, {"tipo": "marca", "nome": "Detergente Beta"}]


def casa(**kw):
    return dict({"cep": "01001000", "raio_km": 2, "categorias": ["mercados"], "repor": {"inventario": True},
                 "lista": [{"produto": "Sabonete", "compras": []}, {"produto": "Sabão em pó", "compras": []},
                           {"produto": "Sabão em pó Zeta", "compras": []}]}, **kw)


def ofertas():
    return {"categorias": [categoria("mercados", [("merc-a", "Mercado A", 1.0), ("merc-b", "Mercado B", 1.5), ("merc-c", "Mercado C", 2.0)],
                                     ofertas=[{"id": "o1", "rede": "merc-a", "produto": "Amaciante Ômega 2 L", "preco_oferta": 9},
                                              {"id": "o2", "rede": "merc-a", "produto": "Amaciante Alfa 2 L", "preco_oferta": 8}])],
            "lista": [{"produto": "Sabonete", "precos": {"merc-a": {"preco": 5.0, "obs": "Sabonete Rex Aveia 90 g"},
                                                         "merc-b": {"preco": 3.5, "obs": "Sabonete Gama 90 g"}, "merc-c": 4.0}},
                      {"produto": "Sabão em pó", "precos": {"merc-a": {"preco": 10.0, "obs": "Sabão em pó Zeta 1 kg"},
                                                            "merc-b": {"preco": 12.0, "obs": "Sabão em pó Alfa 1 kg"}},
                       "tamanhos": [{"rede": "merc-a", "embalagem": "Zeta 2 kg", "preco": 18}, {"rede": "merc-b", "embalagem": "Alfa 2 kg", "preco": 20}],
                       "similares": [{"rede": "merc-b", "nome": "Detergente Beta 500 ml", "preco": 3}, {"rede": "merc-b", "nome": "Lava-roupas Alfa", "preco": 15}]},
                      {"produto": "Sabão em pó Zeta", "precos": {"merc-a": {"preco": 10.0, "obs": "Sabão em pó Zeta 1 kg"}}}]}


class Gostos(Cenario):
    def setUp(self):
        super().setUp()
        self.inv = InventarioFalso([])
        self.inv.extra = {"gostos": GOSTOS, "odiados": ODIADOS}
        self.inv.liga(self.S)
        self.addCleanup(self.inv.fecha)

    def test_os_gostos_limpos_do_inventario(self):
        self.config(**casa())
        g = self.S.gostos_casa(esperar=True)
        self.assertEqual(g["amados"], [{"nome": "Sabonete Rex Aveia", "porque": "Não resseca a pele", "categoria": "Higiene"}])
        self.assertEqual(g["odiados"], [{"tipo": "produto", "nome": "Detergente Beta", "porque": "Cheiro forte"},
                                        {"tipo": "marca", "nome": "Zeta", "porque": "Mancha a roupa"},
                                        {"tipo": "produto", "nome": "Amaciante Ômega"}],
                         "o tipo que não vale sai; a marca com o nome de um produto já odiado não repete")
        self.config(**casa(repor={"inventario": False}))
        self.assertEqual(self.S.gostos_casa(), self.S.SEM_GOSTOS, "com os Consumíveis do InventarIA desligados, nada")
        self.assertEqual(self.S.gostos_casa(ja=True), self.S.SEM_GOSTOS, "e nada a esperar")

    def test_a_abertura_da_pagina_nao_espera_o_inventario(self):
        """1.144.0: o InventarIA que aceita a conexão e não responde segurava o api/estado por até 12 segundos."""
        S, solta, vezes = self.S, threading.Event(), []
        self.config(**casa())
        de_verdade = S.consumiveis_inventario

        def lento():
            vezes.append(1)
            solta.wait(10)
            return de_verdade()
        with mock.patch.object(S, "consumiveis_inventario", lento):
            t = time.time()
            self.assertIsNone(S.gostos_casa(ja=True), "ainda não veio")
            self.assertIsNone(S.gostos_casa(ja=True))
            self.assertLess(time.time() - t, 2)
            self.espera(lambda: vezes)
            self.assertEqual(len(vezes), 1, "uma leitura só, em segundo plano")
            solta.set()
            g = self.espera(lambda: S.gostos_casa(ja=True))
        self.assertEqual([a["nome"] for a in g["amados"]], ["Sabonete Rex Aveia"])

    def test_a_leitura_que_falha_nao_trava_as_proximas(self):
        S = self.S
        self.config(**casa())
        with mock.patch.object(S, "consumiveis_inventario", side_effect=RuntimeError("x")):
            with self.assertRaises(RuntimeError):
                S.gostos_casa()
        self.assertFalse(S.GOSTOS["lendo"])
        self.assertEqual(S.gostos_casa(ja=True), S.SEM_GOSTOS, "até a leitura seguinte, sem amados nem odiados")

    def test_os_odiados_nunca_sao_sugeridos(self):
        self.config(**casa())
        of = ofertas()
        self.ofertas(of)
        s = self.S.sem_odiados(self.S.ler_json(self.S.OFERTAS), self.S.ler_config())
        l = {i["produto"]: i for i in s["lista"]}
        self.assertEqual(sorted(l["Sabão em pó"]["precos"]), ["merc-b"], "o preço da marca odiada sai")
        self.assertEqual([t["embalagem"] for t in l["Sabão em pó"]["tamanhos"]], ["Alfa 2 kg"])
        self.assertEqual([t["nome"] for t in l["Sabão em pó"]["similares"]], ["Lava-roupas Alfa"])
        self.assertEqual(sorted(l["Sabonete"]["precos"]), ["merc-a", "merc-b", "merc-c"], "o preço sem o nome fica")
        self.assertEqual(sorted(l["Sabão em pó Zeta"]["precos"]), ["merc-a"], "a marca escrita no próprio item: a pessoa pediu")
        self.assertEqual([o["id"] for o in s["categorias"][0]["ofertas"]], ["o2"], "a promoção do produto odiado sai")
        self.assertEqual(self.S.ler_json(self.S.OFERTAS), of, "o ofertas.json não muda")
        self.assertIs(self.S.sem_odiados(None, gostos=self.S.SEM_GOSTOS), None)
        # a busca não traz; a Conversa sabe dos dois
        # a Zeta fica de fora do «Não traga»: o Sabão em pó Zeta da lista pede ela
        self.assertIn("Não traga: o produto Detergente Beta, o produto Amaciante Ômega.", self.S.instrucoes_focada(self.S.ler_config(), ["Sabonete"], ["mercados"]))
        ctx = self.S.contexto_chat("lista")
        self.assertIn("Vocês amam: Sabonete Rex Aveia (Não resseca a pele).", ctx)
        self.assertIn("Nunca sugira (odiados): Detergente Beta; a marca Zeta; Amaciante Ômega.", ctx)
        self.assertNotIn("Zeta 1 kg", ctx.split("Lista de compras")[1].split("Sabão em pó Zeta")[0], "o preço odiado não vai à IA")

    def test_o_amado_de_cada_item(self):
        self.config(**casa())
        cfg = self.S.ler_config()
        am = self.S.amados_da_lista(cfg, ofertas())
        self.assertEqual(am, {"Sabonete": {"nome": "Sabonete Rex Aveia", "porque": "Não resseca a pele", "redes": ["merc-a"]}},
                         "o item parecido com o amado, e as lojas cujo preço é ele")
        self.assertEqual(self.S.amados_da_lista(cfg, {}), {"Sabonete": {"nome": "Sabonete Rex Aveia", "porque": "Não resseca a pele", "redes": []}}, "sem preço: o coração e o porquê")
        self.assertEqual(self.S.amados_da_lista(cfg, ofertas(), gostos=self.S.SEM_GOSTOS), {})
        # o que a IA e o CorrerIA leem da lista: o amado, com a loja e o preço dele
        itens, _ = self.S.dados_lista(cfg, ofertas())
        am = {i["produto"]: i.get("amado") for i in itens}
        self.assertEqual(am["Sabonete"]["nome"], "Sabonete Rex Aveia")
        self.assertEqual((am["Sabonete"]["porque"], am["Sabonete"]["preco"]), ("Não resseca a pele", 5.0))
        self.assertIsNone(am["Sabão em pó"])
        self.assertEqual(am["Sabonete"]["loja"], "Mercado A")
        self.ofertas(ofertas())
        self.assertIn("vocês amam Sabonete Rex Aveia (Não resseca a pele), R$ 5,00 no Mercado A", self.S.contexto_chat("lista"))


class GostosPelaAPI(Servidor):
    @classmethod
    def prepara(cls):
        cls.inv = InventarioFalso([])
        cls.inv.extra = {"gostos": GOSTOS, "odiados": ODIADOS}
        cls.inv.liga(cls.S)
        cls.S.gravar_config(casa())
        cls.S.gravar_json(cls.S.OFERTAS, ofertas())

    @classmethod
    def tearDownClass(cls):
        cls.inv.fecha()
        super().tearDownClass()

    def get(self, caminho):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.porta}{caminho}", timeout=10) as r:
            return json.loads(r.read())

    def test_a_tela_recebe_os_amados_e_as_ofertas_sem_os_odiados(self):
        g = self.get("/api/gostos")
        self.assertEqual([a["nome"] for a in g["amados"]], ["Sabonete Rex Aveia"])
        e = self.get("/api/estado")
        self.assertEqual(e["amados"]["Sabonete"]["redes"], ["merc-a"])
        l = {i["produto"]: i for i in e["ofertas"]["lista"]}
        self.assertEqual(sorted(l["Sabão em pó"]["precos"]), ["merc-b"])
