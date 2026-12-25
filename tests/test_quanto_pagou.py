"""1.152.0 (a ideia aprovada EC-R42): o «Quanto pagou?» do aviso do Comprei hoje e do Comprar agora (POST /api/pago): o preço de
um item (vezes a quantidade no gasto), o total de uma compra de vários (a fonte «compra»), o Desfazer que desfaz os dois e os
valores que não servem. E a ferramenta comprei do CorrerIA com vários itens (outros) e o total deles (total_pago)."""
import os

from apoio import Cenario, categoria
from test_api_rotas import Rotas

HOJE = "2026-11-02"
CAFE, LEITE, ARROZ = "Café Pilão 500 g", "Leite integral", "Arroz 5 kg"


class Pago(Rotas):
    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: HOJE

    def paga(self, *itens, **kw):
        st, r = self.pede("POST", "/api/pago", dict({"data": HOJE, "loja": "Mercado Solaris", "itens": list(itens)}, **kw))
        self.assertEqual(st, 200, r)
        return r["id"]

    def desfaz(self, k):
        return self.pede("POST", "/api/pago", {"desfazer": k})

    def pagos(self):
        return self.S.ler_json(self.S.PAGOS, {})

    def gastos(self, dia=HOJE):
        return self.S.gastos_ler(HOJE)["dias"].get(dia, [])

    def test_um_item_o_preco_de_cada_um_e_o_gasto_vezes_a_quantidade(self):
        k = self.paga({"produto": LEITE, "preco": 4.5, "qtd": 6})
        self.assertEqual(self.pagos(), {"leite integral": [[HOJE, 4.5, "Mercado Solaris"]]})
        self.assertEqual(self.gastos(), [{"loja": "Mercado Solaris", "total": 27.0, "fonte": "item", "produto": LEITE}])
        self.assertEqual(self.desfaz(k), (200, {"ok": True}))
        self.assertEqual((self.pagos(), self.gastos()), ({}, []), "o Desfazer tira os dois")
        self.assertEqual(self.desfaz(k), (400, {"erro": "Este preço não dá mais para desfazer."}))

    def test_o_desfazer_poe_de_volta_o_que_havia(self):
        S = self.S
        S.anotar_pago(CAFE, "2026-10-20", 23.9, "Mercado Lume")
        S.anotar_pago(CAFE, HOJE, 21.5, "Mercado Solaris")
        S.gasto_registrar(HOJE, "Mercado Solaris", 21.5, "item", CAFE)
        antes = (self.pagos(), self.gastos())
        k = self.paga({"produto": CAFE, "preco": 18.9})
        self.assertEqual(self.pagos()["cafe pilao 500 g"], [["2026-10-20", 23.9, "Mercado Lume"], [HOJE, 18.9, "Mercado Solaris"]], "o preço do mesmo dia troca o de antes")
        self.assertEqual(self.gastos(), [{"loja": "Mercado Solaris", "total": 18.9, "fonte": "item", "produto": CAFE}])
        S.gasto_registrar(HOJE, "Farmácia Lar", 30, "item", "Vitamina D")
        self.desfaz(k)
        self.assertEqual(self.pagos(), antes[0])
        self.assertEqual(sorted(e["total"] for e in self.gastos()), [21.5, 30.0], "o que entrou depois fica")

    def test_a_compra_de_varios_com_o_total_da_lista(self):
        S = self.S
        S.anotar_pago(ARROZ, "2026-10-01", 22, "Mercado Lume")  # sem o gastos.json, ele começa destes preços
        k = self.paga({"produto": CAFE, "preco": 18.9, "qtd": 1}, {"produto": LEITE, "preco": 4.5, "qtd": 6}, total=45.9)
        self.assertEqual(self.gastos(), [{"loja": "Mercado Solaris", "total": 45.9, "fonte": "compra"}], "o total uma vez só")
        self.assertEqual(self.gastos("2026-10-01"), [{"loja": "Mercado Lume", "total": 22.0, "fonte": "item", "produto": "arroz 5 kg"}])
        self.assertEqual((self.pagos()["cafe pilao 500 g"], self.pagos()["leite integral"]), ([[HOJE, 18.9, "Mercado Solaris"]], [[HOJE, 4.5, "Mercado Solaris"]]))
        import graficos
        mes = next(m for m in graficos.gasto(S.gastos_ler(HOJE), HOJE)["meses"] if m["mes"] == "2026-11")
        self.assertEqual(mes["total"], 45.9, "e nos Gráficos")
        self.desfaz(k)
        self.assertEqual((self.gastos(), sorted(self.pagos())), ([], ["arroz 5 kg"]))

    def test_o_total_diferente_do_da_lista_fica_sem_o_preco_de_cada(self):
        self.paga({"produto": CAFE, "qtd": 1}, {"produto": LEITE, "qtd": 6}, total="52,30", loja="")
        self.assertEqual(self.gastos(), [{"loja": "", "total": 52.3, "fonte": "compra"}], "como se escreve, e sem a loja")
        self.assertEqual(self.pagos(), {})

    def test_o_mesmo_item_duas_vezes_volta_certo(self):
        self.S.anotar_pago(CAFE, HOJE, 30, "Mercado Lume")
        k = self.paga({"produto": CAFE, "preco": 18.9}, {"produto": CAFE, "preco": 17}, total=35.9)
        self.assertEqual(self.pagos()["cafe pilao 500 g"], [[HOJE, 17.0, "Mercado Solaris"]])
        self.desfaz(k)
        self.assertEqual(self.pagos()["cafe pilao 500 g"], [[HOJE, 30.0, "Mercado Lume"]])

    def test_o_dia_e_a_loja(self):
        self.paga({"produto": CAFE, "preco": 18.9}, data="2026-11-03", loja="  Mercado   Solaris ")
        self.assertEqual(self.pagos()["cafe pilao 500 g"], [[HOJE, 18.9, "Mercado Solaris"]], "o relógio do aparelho na frente: vale o dia daqui")
        self.paga({"produto": CAFE, "preco": 20}, data="2026-10-30")
        self.assertEqual(self.pagos()["cafe pilao 500 g"][0], ["2026-10-30", 20.0, "Mercado Solaris"])

    def test_o_que_nao_serve(self):
        frase = {"erro": "Escreva quanto pagou, em reais."}
        for corpo in ({"itens": [{"produto": CAFE}]}, {"itens": [{"produto": CAFE, "preco": 0}]}, {"itens": [{"produto": CAFE, "preco": -3}]},
                      {"itens": [{"produto": CAFE, "preco": True}]}, {"itens": [{"produto": CAFE, "preco": 1000000}]}, {"itens": [], "total": 10},
                      {"itens": [{"produto": " "}], "total": 10}, {"total": 10}, {"itens": "x", "total": 10}, {"itens": [7], "total": 10},
                      {"itens": [{"produto": CAFE, "preco": 5}, {"produto": LEITE, "preco": 5}]}, {"itens": [{"produto": CAFE, "preco": 5}], "data": "2026-1-1"}):
            self.assertEqual(self.pede("POST", "/api/pago", corpo), (400, frase), corpo)
        self.assertEqual((self.pagos(), self.gastos()), ({}, []))
        self.assertEqual(self.pede("POST", "/api/pago", bruto=b"")[0], 400, "o pedido vazio")
        self.assertEqual(self.desfaz("nada")[0], 400)

    def test_o_disco_cheio_e_as_ultimas_trinta(self):
        S, certo = self.S, self.S.gravar_json

        def cheio(caminho, *a, **kw):
            if caminho == S.GASTOS:
                raise OSError(28, "No space left on device")
            return certo(caminho, *a, **kw)
        S.gravar_json = cheio
        st, r = self.pede("POST", "/api/pago", {"itens": [{"produto": CAFE, "preco": 5}]})
        self.assertEqual(st, 500)
        self.assertTrue(r["erro"].startswith("Não consegui guardar o preço."), r)
        S.gravar_json = certo
        self.assertEqual(self.pagos(), {}, "nada pela metade")
        ks = [S.pago_guardar({"itens": [{"produto": CAFE, "preco": 5 + n}]})["id"] for n in range(32)]
        self.assertEqual(len(S.PAGO_FEITOS), 30)
        self.assertEqual(self.desfaz(ks[0])[0], 400)
        self.assertEqual(self.desfaz(ks[-1])[0], 200)


class CompreiVarios(Cenario):
    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: HOJE
        self.config(categorias=["mercados"], correria=True, lista=[{"produto": CAFE, "compras": ["2026-10-05", "2026-10-19"]}, {"produto": LEITE}, {"produto": ARROZ}],
                    reposicao=[{"id": "r1", "nome": LEITE, "cada": 10, "unidade": "dia", "desde": "2026-10-20"}])
        self.ofertas({"versao": 2, "gerado_em": "2026-11-01T09:00:00-03:00", "categorias": [categoria("mercados", [("m-solaris", "Mercado Solaris", 0.8)])],
                      "lista": [{"produto": CAFE, "precos": {"m-solaris": 18.9}}]})

    def usa(self, **a):
        return self.S.usar_ferramenta("comprei", a, "Claude")

    def compras(self):
        return {i["produto"]: i.get("compras") or [] for i in self.S.ler_config()["lista"]}

    def test_varios_itens_e_o_total(self):
        S, rev = self.S, self.S.ler_config()["rev"]
        t = self.usa(produto="café", outros=["leite", "Café Pilão 500 g"], total_pago=45.9, loja="Mercado  Solaris").split("\n")
        self.assertEqual(len(t), 3, t)
        self.assertTrue(t[0].startswith(f"Anotei a compra de {CAFE} em 02/11/2026"), t)
        self.assertIn("Na Reposição, Leite integral volta em 12/11/2026.", t[1])
        self.assertEqual(t[2], "Total da compra: R$ 45,90 (Mercado Solaris).")
        self.assertEqual(self.compras(), {CAFE: ["2026-10-05", "2026-10-19", HOJE], LEITE: [HOJE], ARROZ: []})
        self.assertEqual(S.gastos_ler(HOJE)["dias"], {HOJE: [{"loja": "Mercado Solaris", "total": 45.9, "fonte": "compra"}]})
        # a página aberta com a lista de antes grava por cima: as duas compras voltam pelo diário
        velha = dict(S.ler_config(), lista=[{"produto": CAFE, "compras": ["2026-10-05", "2026-10-19"]}, {"produto": LEITE, "compras": []}, {"produto": ARROZ, "compras": []}])
        for d in S.DIARIO:
            if d["rev"] > rev:
                S.aplicar_diario(velha, d)
        self.assertEqual({i["produto"]: i["compras"] for i in velha["lista"]}, self.compras())
        t = self.usa(produto="café", outros=["arroz"], total_pago="30,00")
        self.assertIn("já estava anotada.", t)
        self.assertTrue(t.endswith("Total da compra: R$ 30,00."), t)
        self.assertEqual(self.compras()[ARROZ], [HOJE])

    def test_nada_pela_metade(self):
        E = self.S.ErroFerramenta
        antes = self.compras()
        for args, erro in ((dict(produto="café", outros=["leite", "sabão em pó"]), "sabão em pó"), (dict(produto="café", total_pago=10), "outros"),
                           (dict(produto="café", outros=["leite"], preco_pago=5), "preco_pago é de um item só"),
                           (dict(produto="café", outros=["leite"], dura_dias=5), "dura_dias é de um item só"),
                           (dict(produto="café", outros=["leite"], total_pago=0), "total_pago"), (dict(produto="café", outros=["leite"], total_pago="caro"), "total_pago")):
            with self.assertRaisesRegex(E, erro):
                self.usa(**args)
        self.assertEqual(self.compras(), antes)
        self.assertFalse(os.path.exists(self.S.GASTOS))
        self.assertNotIn("Total", self.usa(produto="café", outros=["leite"]), "sem o total, só as compras")
