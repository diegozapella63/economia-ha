"""1.152.0 (a ideia aprovada EC-R42): o «Quanto pagou?» do aviso do Comprei hoje e do Comprar agora (POST /api/pago): o preço de
um item (vezes a quantidade no gasto), o total de uma compra de vários (a fonte «compra»), o Desfazer que desfaz os dois e os
valores que não servem. E a ferramenta comprei do CorrerIA com vários itens (outros) e o total deles (total_pago); na 1.153.0, o
preço de um item só (preco_pago, preco_cada e quantidade) e a nota que diz quantos vieram."""
import base64
import os
import unittest.mock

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


class Comprei(Cenario):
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


class CompreiVarios(Comprei):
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
                           (dict(produto="café", outros=["leite"], preco_cada=5), "preco_cada é de um item só"),
                           (dict(produto="café", outros=["leite"], quantidade=2), "quantidade é de um item só"),
                           (dict(produto="café", outros=["leite"], dura_dias=5), "dura_dias é de um item só"),
                           (dict(produto="café", outros=["leite"], total_pago=0), "total_pago"), (dict(produto="café", outros=["leite"], total_pago="caro"), "total_pago")):
            with self.assertRaisesRegex(E, erro):
                self.usa(**args)
        self.assertEqual(self.compras(), antes)
        self.assertFalse(os.path.exists(self.S.GASTOS))
        self.assertNotIn("Total", self.usa(produto="café", outros=["leite"]), "sem o total, só as compras")


class CompreiOPreco(Comprei):
    """1.153.0: o preco_pago é o total do item, e o histórico de preços compara o preço de um com o das lojas: o total de 3 leites
    entrava nele como o preço de um."""

    def pagos(self, produto=LEITE):
        return self.S.pagos_de(produto)

    def gastos(self):
        return [(e["loja"], e["total"], e["fonte"], e["produto"]) for e in self.S.gastos_ler(HOJE)["dias"].get(HOJE, [])]

    def na_lista(self, qtd):
        c = self.S.ler_config()
        next(i for i in c["lista"] if i["produto"] == LEITE)["qtd"] = qtd
        self.S.gravar_config(c)

    def test_o_total_o_de_um_e_a_quantidade(self):
        self.na_lista(3)
        solaris = {"produto": "leite", "loja": "Mercado Solaris"}
        for args, frase, um, total in (
                # só o total, como o CorrerIA de antes manda: a quantidade é a do item na lista
                (dict(preco_pago=15), "Pago: R$ 15,00 por 3, R$ 5,00 cada (Mercado Solaris).", 5.0, 15.0),
                (dict(preco_cada=5.5), "Pago: R$ 16,50 por 3, R$ 5,50 cada (Mercado Solaris).", 5.5, 16.5),
                (dict(preco_pago="11,00", quantidade=2), "Pago: R$ 11,00 por 2, R$ 5,50 cada (Mercado Solaris).", 5.5, 11.0),
                (dict(preco_cada=4.99, quantidade="12"), "Pago: R$ 59,88 por 12, R$ 4,99 cada (Mercado Solaris).", 4.99, 59.88),
                (dict(preco_pago=6, quantidade=1), "Pago: R$ 6,00 (Mercado Solaris).", 6.0, 6.0),
                # o vendido por peso: a quantidade em quilos
                (dict(preco_pago=7.27, quantidade=1.215), "Pago: R$ 7,27 por 1,215 kg, R$ 5,98 o quilo (Mercado Solaris).", 5.98, 7.27),
                (dict(preco_cada=39.9, quantidade="0,532"), "Pago: R$ 21,23 por 0,532 kg, R$ 39,90 o quilo (Mercado Solaris).", 39.9, 21.23),
                # os dois ditos: cada um no seu lugar
                (dict(preco_pago=10, preco_cada=5), "Pago: R$ 10,00, R$ 5,00 cada (Mercado Solaris).", 5.0, 10.0),
                (dict(preco_pago=10, preco_cada=5, quantidade=3), "Pago: R$ 10,00 por 3, R$ 5,00 cada (Mercado Solaris).", 5.0, 10.0),
                (dict(preco_pago=5, preco_cada=5), "Pago: R$ 5,00 (Mercado Solaris).", 5.0, 5.0)):
            with self.subTest(args):
                self.assertIn(frase, self.usa(**solaris, **args))
                self.assertEqual(self.pagos(), [[HOJE, um, "Mercado Solaris"]])
                self.assertEqual(self.gastos(), [("Mercado Solaris", total, "item", LEITE)], "o gasto é o total, uma vez só")
        self.S.gravar_json(self.S.PRECOS_DIA, {"leite integral": {"nome": LEITE, "dias": {"2026-10-30": [4.79, "Mercado Lume"], HOJE: [4.89, "Mercado Lume"]}}})
        self.assertIn("Você pagou: R$ 5,00 em 02/11/2026 (Mercado Solaris).", self.S.usar_ferramenta("historico_precos", {"produto": LEITE}, "Claude"))

    def test_a_quantidade_sem_o_preco_so_anota_a_compra(self):
        self.assertNotIn("Pago", self.usa(produto="leite", quantidade=2))
        self.assertEqual((self.compras()[LEITE], self.pagos(), os.path.exists(self.S.GASTOS)), ([HOJE], [], False))

    def test_o_item_antigo_em_texto(self):
        self.config(lista=[LEITE], correria=True)
        self.assertIn(" Pago: R$ 5,00.", self.usa(produto="leite", preco_pago=5))
        self.assertEqual(self.pagos(), [[HOJE, 5.0, ""]])

    def test_o_valor_que_nao_serve_nao_anota_nada(self):
        E, antes = self.S.ErroFerramenta, self.compras()
        for campo, ruins in (("preco_pago", (0, -1, "-3,00", "caro", True, 1000000)), ("preco_cada", (0, -2, "-2,00", "caro", True, 1000000)),
                             ("quantidade", (0, -1, "muitos", True, 1000, [2], float("nan"), float("inf")))):
            for v in ruins:
                with self.subTest(campo=campo, v=v), self.assertRaisesRegex(E, f"^{campo}: "):
                    self.usa(**dict({"produto": "leite", "preco_pago": 9}, **{campo: v}))
        self.assertEqual((self.compras(), self.pagos(), os.path.exists(self.S.GASTOS)), (antes, [], False))

    def test_a_ferramenta_diz_qual_campo_serve(self):
        f = next(x for x in self.S.FERRAMENTAS_CORRERIA if x["nome"] == "comprei")
        campos = f["entrada"]["properties"]
        self.assertIn("preco_pago é o total do item, e preco_cada, o de uma unidade", f["descricao"])
        self.assertIn("no total, com todas as unidades", campos["preco_pago"]["description"])
        self.assertIn("O preço de uma unidade", campos["preco_cada"]["description"])
        self.assertIn("vale a quantidade do item na lista", campos["quantidade"]["description"])

    def le_nota(self, **nota):
        foto = {"tipo": "image/png", "nome": "nota.png", "b64": base64.b64encode(b"\x89PNG" + b"x" * 50).decode()}
        with unittest.mock.patch.object(self.S, "chamar_ai_task", return_value=nota):
            return self.S.usar_ferramenta("ler_arquivo", {"nota": True}, "Claude", anexo=foto).split("\n")

    def test_a_nota_diz_quantos_vieram(self):
        """A lista pede 1 leite, e vieram 3: o preço de um sai da nota."""
        linhas = self.le_nota(loja="Mercado Solaris", data=HOJE, total=22.27, itens=[
            {"produto": LEITE, "quantidade": 3, "preco": 15}, {"produto": "Banana prata", "quantidade": 1.215, "preco": 7.27}])
        self.assertEqual(linhas[1:3], [f"- {LEITE} (3): R$ 15,00 [na lista: «{LEITE}»]", "- Banana prata (1,215): R$ 7,27"])
        self.assertIn("preco_pago (o valor da linha), quantidade (o número entre parênteses; sem ele, 1), loja e a data da nota", linhas[3])
        self.usa(produto=LEITE, preco_pago=15, quantidade=3, loja="Mercado Solaris", data=HOJE)
        self.assertEqual(self.pagos(), [[HOJE, 5.0, "Mercado Solaris"]])

    def test_a_nota_com_os_numeros_em_texto(self):
        """A IA às vezes manda «43,00» no lugar de 43: a leitura inteira parava. O desconto não vira um item."""
        linhas = self.le_nota(loja="Mercado Solaris", data=HOJE, total="61,40", itens=[
            {"produto": CAFE, "quantidade": "2", "preco": "43,00"}, {"produto": "Biscoito", "quantidade": "um", "preco": "R$ 21,40"},
            {"produto": "Desconto", "quantidade": 1, "preco": "-3,00"}])
        self.assertEqual(linhas[0], f"Nota de compra (lida pela IA do EconomIA; loja: Mercado Solaris; data: {HOJE}; total: R$ 61,40), 2 itens:")
        self.assertEqual(linhas[1:3], [f"- {CAFE} (2): R$ 43,00 [na lista: «{CAFE}»]", "- Biscoito: R$ 21,40"])
