"""1.153.6: o InventarIA fechado (uma atualização, o Home Assistant subindo). Vale o que ele disse por último; a compra e o Desfazer
esperam e vão quando ele abre; e o que se compra anotando por lá recomeça a Reposição daqui. Casa de teste inventada."""
import datetime
import json
import os
import unittest
import urllib.parse
import urllib.request
from unittest import mock

from apoio import Cenario
from test_api_fluxos import Servidor
from test_compras import InventarioFalso, casa

HOJE = "2026-11-02"
DEPOIS = "O InventarIA não respondeu: a compra fica guardada e vai para lá depois."
CREME = {"id": "con-001", "nome": "Creme de mãos", "categoria": "Higiene", "duracao_dias": 180, "dura_ate": "2026-10-30"}
PILHA = {"id": "con-002", "nome": "Pilhas AA", "categoria": "Pilhas", "duracao_dias": 60, "dura_ate": "2026-11-20"}


class Fechado(Cenario):
    def setUp(self):
        super().setUp()
        S = self.S
        self.dia = HOJE
        S.hoje_br = lambda: self.dia
        S.INV_PAUSA = 0
        self.inv = InventarioFalso([dict(CREME), dict(PILHA)])
        self.inv.extra = {"gostos": [{"nome": "Sabonete Rex", "gosto": "amei"}], "odiados": [{"tipo": "marca", "nome": "Zeta"}]}
        self.inv.liga(S)
        self.addCleanup(self.inv.fecha)

    def foram(self):
        """O que chegou ao InventarIA: [(a ação, o corpo)]."""
        return [(p["caminho"].rsplit("/", 1)[1], p["corpo"]) for p in self.inv.pedidos]

    def fila(self):
        return [(x["acao"], x["corpo"]) for x in self.S._inv_fila()]

    def ate(self, nome="Creme de mãos"):
        return next(c.get("dura_ate") for c in self.S.consumiveis_inventario()["itens"] if c["nome"] == nome)

    def test_vale_o_que_ele_disse_por_ultimo(self):
        S = self.S
        self.config(**casa())
        antes = S.consumiveis_inventario()
        self.assertEqual((antes["aviso"], [c["nome"] for c in antes["itens"]]), ("", ["Creme de mãos", "Pilhas AA"]))
        self.inv.mudo = True
        agora = S.consumiveis_inventario()
        self.assertEqual((agora["itens"], agora["gostos"], agora["aviso"]), (antes["itens"], antes["gostos"], "O InventarIA não respondeu."))
        self.assertEqual(S.gostos_casa(esperar=True)["odiados"], [{"tipo": "marca", "nome": "Zeta"}], "a marca odiada segue fora das ofertas")
        self.assertEqual([c["nome"] for c in S._consumiveis_guardados()], ["Creme de mãos", "Pilhas AA"])
        f = S.reposicao_fontes()["inventario"]
        self.assertEqual((len(f["itens"]), f["aviso"]), (2, "O InventarIA não respondeu."), "as Opções dizem")
        self.dia = "2026-11-09"
        self.assertEqual(len(S.consumiveis_inventario()["itens"]), 2, "7 dias")
        self.dia = "2026-11-10"
        self.assertEqual(S.consumiveis_inventario(), {"itens": [], "aviso": "O InventarIA não respondeu."}, "depois, não vale mais")

    def test_lido_todo_dia_mesmo_sem_mudar_nada(self):
        S = self.S
        self.config(**casa())
        S.consumiveis_inventario()
        with mock.patch.object(S, "_inv_guarda", wraps=S._inv_guarda) as g:
            S.consumiveis_inventario()
            self.assertEqual(g.call_count, 0, "igual, no mesmo dia: nada a gravar")
            self.dia = "2026-11-08"
            S.consumiveis_inventario()
            self.assertEqual(g.call_count, 1)
        self.inv.mudo, self.dia = True, "2026-11-14"
        self.assertEqual(len(S.consumiveis_inventario()["itens"]), 2, "conta do dia em que ele respondeu, não do dia em que mudou")

    def test_a_compra_espera_e_vai_quando_ele_abre(self):
        S = self.S
        self.config(**casa())
        self.assertEqual(self.ate(), "2026-10-30")
        self.inv.mudo = True
        r = S.inventario_comprado("Creme de mãos", 90)
        self.assertEqual(r, {"ok": False, "dura_ate": "2027-01-31", "aviso": DEPOIS}, "o Dura até daqui, até ele abrir: 90 dias da compra")
        self.assertEqual(self.ate(), "2027-01-31", "e o que acabou sai do Acabando no InventarIA")
        self.assertEqual(S.consumiveis_acabando(S.ler_config(), S._consumiveis_guardados()), [])
        S.inventario_comprado("Pilhas AA")
        self.assertEqual(self.ate("Pilhas AA"), "2027-01-01", "sem a duração dita, a de lá: 60 dias")
        self.assertEqual(self.inv.pedidos, [])
        self.dia, self.inv.mudo = "2026-11-04", False
        self.inv.consumiveis[0]["dura_ate"] = "2027-01-31"
        self.assertEqual(self.ate(), "2027-01-31")
        self.assertEqual(self.foram(), [("comprado", {"nome": "Creme de mãos", "dias": 90, "em": HOJE}), ("comprado", {"nome": "Pilhas AA", "em": HOJE})],
                         "na ordem, com o dia da compra")
        self.assertEqual(self.fila(), [])
        S.consumiveis_inventario()
        self.assertEqual(len(self.inv.pedidos), 2, "uma vez só")

    def test_no_mesmo_dia_vai_sem_o_dia_e_na_frente_da_compra_nova(self):
        S = self.S
        self.config(**casa())
        S.consumiveis_inventario()
        self.inv.mudo = True
        S.inventario_comprado("Creme de mãos")
        self.inv.mudo = False
        self.assertEqual(S.inventario_comprado("Pilhas AA"), {"ok": True, "dura_ate": "2027-05-02", "aviso": ""})
        self.assertEqual(self.foram(), [("comprado", {"nome": "Creme de mãos"}), ("comprado", {"nome": "Pilhas AA"})])

    def test_calado_nao_espera_de_novo_a_cada_item(self):
        S = self.S
        self.config(**casa())
        S.consumiveis_inventario()
        self.inv.mudo, S.INV_PAUSA = True, 60
        with mock.patch.object(S, "_inventario_pede", wraps=S._inventario_pede) as pede:
            for nome in ("Creme de mãos", "Pilhas AA", "Creme de mãos"):
                self.assertEqual(S.inventario_comprado(nome)["aviso"], DEPOIS)
        self.assertEqual((pede.call_count, len(self.fila())), (1, 3), "três produtos de uma vez: um só espera por ele")

    def test_o_que_ele_recusa_sai_da_fila(self):
        S = self.S
        self.config(**casa())
        S.consumiveis_inventario()
        self.inv.mudo = True
        S.inventario_comprado("Creme de mãos")
        S.inventario_comprado("Pilhas AA")
        self.inv.mudo, self.inv.status = False, 500
        S.consumiveis_inventario()
        self.assertEqual(len(self.fila()), 2, "ele abriu, mas não gravou: a fila espera")
        self.inv.status = 404
        S.consumiveis_inventario()
        self.assertEqual(self.fila(), [], "não é mais um consumível de lá: não há o que esperar")
        self.assertEqual(S.inventario_comprado("Pilhas AA"), {"ok": False, "aviso": ""})
        self.assertEqual(self.fila(), [])

    def test_desfazer_a_compra_que_nem_chegou(self):
        S = self.S
        self.config(**casa())
        S.consumiveis_inventario()
        self.inv.mudo = True
        S.inventario_comprado("Pilhas AA")
        S.inventario_comprado("Creme de mãos")
        S.inventario_comprado("Creme de mãos", 90)  # a duração escolhida depois, da mesma compra
        self.assertEqual(S.inventario_desfazer("Creme de mãos", "2026-10-30"), {"ok": True, "dura_ate": "2026-10-30", "aviso": ""})
        self.assertEqual((self.ate(), self.fila()), ("2026-10-30", [("comprado", {"nome": "Pilhas AA", "em": HOJE})]))
        self.inv.mudo = False
        S.consumiveis_inventario()
        self.assertEqual(self.foram(), [("comprado", {"nome": "Pilhas AA"})], "o InventarIA nem fica sabendo")

    def test_desfazer_a_compra_que_foi_e_ficou_sem_resposta(self):
        """1.153.8: o InventarIA parou no meio: pode ter recebido a compra, e a atendia ao voltar, já desfeita aqui. O Desfazer vai atrás."""
        S = self.S
        self.config(**casa())
        S.consumiveis_inventario()
        tira = ("desfazer", {"nome": "Creme de mãos", "dura_ate": "2026-10-30", "em": HOJE, "se_chegou": True})
        self.inv.cai = True
        self.assertEqual(S.inventario_comprado("Creme de mãos")["aviso"], DEPOIS)
        self.assertEqual((len(self.foram()), S._inv_fila()[0]["saiu"]), (1, True))
        self.assertEqual(S.inventario_desfazer("Creme de mãos", "2026-10-30"), {"ok": True, "dura_ate": "2026-10-30", "aviso": ""})
        self.assertEqual((self.ate(), self.fila()), ("2026-10-30", [tira]))
        self.inv.cai = False
        S.consumiveis_inventario()
        self.assertEqual((self.foram()[-1], self.fila()), (("desfazer", {k: v for k, v in tira[1].items() if k != "em"}), []))
        # a que esperava e só ficou sem resposta ao ser mandada de novo; a que nem saiu daqui não leva o Desfazer
        self.inv.mudo = True
        S.inventario_comprado("Creme de mãos")
        self.assertNotIn("saiu", S._inv_fila()[0])
        self.inv.mudo, self.inv.cai = False, True
        S.consumiveis_inventario()
        S.consumiveis_inventario()
        self.assertEqual([x.get("saiu") for x in S._inv_fila()], [True])
        S.inventario_desfazer("Creme de mãos", "2026-10-30")
        self.assertEqual(self.fila(), [tira])
        S.gravar_json(S.INV_FILA, [])
        with mock.patch.object(S, "_SEM_PROXY") as px:
            px.open.side_effect = S.urllib.error.URLError("conexão recusada")
            S.inventario_comprado("Creme de mãos")
        self.assertNotIn("saiu", S._inv_fila()[0])
        S.inventario_desfazer("Creme de mãos", "2026-10-30")
        self.assertEqual(self.fila(), [])

    def test_desfazer_so_a_segunda_compra_do_dia(self):
        S = self.S
        self.config(**casa())
        S.consumiveis_inventario()
        self.inv.mudo = True
        S.inventario_comprado("Creme de mãos", 30)
        S.inventario_comprado("Creme de mãos", 90)
        S.inventario_desfazer("Creme de mãos", "2026-12-02")
        self.assertEqual((self.ate(), self.fila()), ("2026-12-02", [("comprado", {"nome": "Creme de mãos", "dias": 30, "em": HOJE})]))

    def test_desfazer_com_ele_fechado_a_compra_que_chegou(self):
        S = self.S
        self.config(**casa())
        S.consumiveis_inventario()
        self.assertTrue(S.inventario_comprado("Creme de mãos")["ok"])
        self.assertEqual(self.ate(), "2026-10-30", "a leitura nova traz o de lá")
        self.inv.mudo = True
        r = S.inventario_desfazer("Creme de mãos", "")
        self.assertEqual((r, self.ate()), ({"ok": False, "dura_ate": "", "aviso": DEPOIS}, None))
        self.inv.mudo = False
        S.consumiveis_inventario()
        self.assertEqual(self.foram()[-1], ("desfazer", {"nome": "Creme de mãos", "dura_ate": ""}))

    def test_desligado_nas_opcoes_nada_fica(self):
        S = self.S
        self.config(**casa())
        S.consumiveis_inventario()
        self.inv.mudo = True
        S.inventario_comprado("Creme de mãos")
        self.assertEqual((os.path.exists(S.INV_LIDO), os.path.exists(S.INV_FILA)), (True, True))
        self.config(**dict(casa(), repor={"inventario": False}))
        self.assertEqual((os.path.exists(S.INV_LIDO), os.path.exists(S.INV_FILA)), (False, False))
        self.assertEqual((S._inv_lido(), self.fila()), (None, []))

    def test_o_aviso_da_pagina_que_chega_depois(self):
        """1.153.9: tocado sem conexão, o aviso vem noutra hora, com o dia da compra; e o que ficou sem resposta vem outra vez, com o
        mesmo k: não vai duas vezes ao InventarIA, que apagaria a validade nova."""
        S = self.S
        self.config(**casa())
        ouviu = S.inventario_comprado("Creme de mãos", None, "2026-10-31", "aviso0001")
        self.assertEqual(self.foram(), [("comprado", {"nome": "Creme de mãos", "em": "2026-10-31"})], "o dia da compra")
        self.assertEqual((ouviu, S.inventario_comprado("Creme de mãos", None, "2026-10-31", "aviso0001")), ({"ok": True, "dura_ate": "2027-05-02", "aviso": ""},) * 2)
        self.assertEqual(len(self.foram()), 1, "o mesmo aviso não vai de novo")
        S.inventario_desfazer("Creme de mãos", "2026-10-30", "2026-10-31", "aviso0002")
        S.inventario_desfazer("Creme de mãos", "2026-10-30", "2026-10-31", "aviso0002")
        self.assertEqual(self.foram()[1:], [("desfazer", {"nome": "Creme de mãos", "dura_ate": "2026-10-30", "em": "2026-10-31"})])
        S.inventario_comprado("Creme de mãos", None, "2026-11-05", "aviso0003")
        self.assertEqual(self.foram()[2:], [("comprado", {"nome": "Creme de mãos"})], "o aparelho com o relógio adiantado: hoje")
        S.inventario_comprado("Creme de mãos", None, HOJE, "aviso0004")
        self.assertEqual(len(self.foram()), 4, "outra compra é outro aviso")

    def test_o_aviso_repetido_com_ele_fechado(self):
        S = self.S
        self.config(**casa())
        self.inv.mudo = True
        for _ in range(2):
            self.assertEqual(S.inventario_comprado("Creme de mãos", None, "2026-11-01", "aviso0001")["aviso"], DEPOIS)
        self.assertEqual(self.fila(), [("comprado", {"nome": "Creme de mãos", "em": "2026-11-01"})])
        S.INV_FEITOS_MAX = 2
        for n in range(2, 5):
            S.inventario_comprado("Pilhas AA", None, "", f"aviso000{n}")
        self.assertEqual([*S.ler_json(S.INV_FEITOS)], ["aviso0003", "aviso0004"], "só os últimos ficam")
        S._inv_esquece()
        self.assertFalse(os.path.exists(S.INV_FEITOS), "desligado nas Opções")

    def test_comecar_do_zero_tira_os_dois(self):
        S = self.S
        self.config(**casa())
        S.consumiveis_inventario()
        self.inv.mudo = True
        S.inventario_comprado("Creme de mãos", None, "", "aviso0001")
        self.assertTrue(os.path.exists(S.INV_FEITOS))
        S.zerar()
        self.assertEqual([os.path.exists(x) for x in (S.INV_LIDO, S.INV_FILA, S.INV_FEITOS)], [False] * 3)

    def test_sem_poder_guardar(self):
        S = self.S
        self.config(**casa())
        S.consumiveis_inventario()
        self.inv.mudo = True
        with mock.patch.object(S, "gravar_json", side_effect=OSError("disco cheio")):
            self.assertEqual(S.inventario_comprado("Creme de mãos"), {"ok": False, "aviso": "O InventarIA não respondeu."}, "não promete o que não guardou")
            self.inv.mudo, self.dia = False, "2026-11-03"
            self.assertEqual(len(S.consumiveis_inventario()["itens"]), 2, "e a leitura segue valendo")
        with open(S.INV_LIDO, "w", encoding="utf-8") as f:
            f.write('{"dia": "2026-11-02", "lido": []}')
        self.assertIsNone(S._inv_lido(), "um arquivo estragado é como nenhum")

    def test_a_cada_minuto_so_com_algo_esperando(self):
        S = self.S
        self.config(**casa())
        S.consumiveis_inventario()

        class Chega(Exception):
            pass
        with mock.patch.object(S, "consumiveis_inventario", wraps=S.consumiveis_inventario) as le, mock.patch.object(S.time, "sleep", side_effect=Chega):
            with self.assertRaises(Chega):
                S.laco_sincronizacao()
            self.assertEqual(le.call_count, 0)
            self.inv.mudo = True
            S.inventario_comprado("Creme de mãos")
            self.inv.mudo = False
            with self.assertRaises(Chega):
                S.laco_sincronizacao()
            self.assertEqual((le.call_count, self.foram()), (1, [("comprado", {"nome": "Creme de mãos"})]))
            S.inventario_comprado("Creme de mãos")
            self.inv.mudo = True
            S.inventario_comprado("Creme de mãos")
            le.side_effect = ValueError("torto")
            with self.assertRaises(Chega):
                S.laco_sincronizacao()
        self.assertIn("o InventarIA: torto", "\n".join(self.log) if isinstance(self.log, list) else str(self.log))

    def test_ele_voltou_e_a_compra_seguinte_vai_na_hora(self):
        """1.153.7: a pausa depois de um silêncio acaba na primeira resposta: a compra seguinte não fica para depois."""
        S = self.S
        self.config(**casa())
        S.INV_PAUSA = 20
        self.inv.mudo = True
        self.assertEqual(S.inventario_comprado("Creme de mãos")["aviso"], DEPOIS)
        self.inv.mudo = False
        self.assertEqual(S.inventario_comprado("Pilhas AA")["aviso"], DEPOIS, "na pausa, sem ter ouvido o InventarIA")
        S.consumiveis_inventario()
        self.assertEqual([c["nome"] for _, c in self.foram()], ["Creme de mãos", "Pilhas AA"])
        self.assertEqual((S.inventario_comprado("Pilhas AA")["ok"], len(self.foram())), (True, 3))

    def test_a_frase_do_correria(self):
        S = self.S
        self.config(**dict(casa(), lista=[{"produto": "Creme de mãos Nivea 50 g", "compras": []}, {"produto": "Pilhas AA", "compras": []}], historico=[]))
        S.consumiveis_inventario()
        self.inv.mudo = True
        texto = S.usar_ferramenta("comprei", {"produto": "Creme de mãos Nivea 50 g"}, "CorrerIA")
        self.assertTrue(texto.endswith(" " + DEPOIS), texto)
        self.inv.mudo = False
        texto = S.usar_ferramenta("comprei", {"produto": "Pilhas AA"}, "CorrerIA")
        self.assertTrue(texto.endswith(" O InventarIA já sabe."), texto)
        self.assertEqual([c["nome"] for _, c in self.foram()], ["Creme de mãos", "Pilhas AA"])


class Nomes(Cenario):
    """O item daqui e o consumível de lá, pelos nomes."""

    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: HOJE
        self.inv = InventarioFalso([{"id": "c1", "nome": "Shampoo Aurora", "duracao_dias": 30}, {"id": "c2", "nome": "Shampoo Aurora Kids", "duracao_dias": 60},
                                    {"id": "c3", "nome": "Creme para mãos", "duracao_dias": 180, "tambem": ["Creme Nuvem", "  ", 7]}])
        self.inv.liga(self.S)
        self.addCleanup(self.inv.fecha)

    def test_o_consumivel_de_um_item(self):
        S = self.S
        self.config(**casa())
        cons = S.consumiveis_inventario()["itens"]
        self.assertEqual(cons[2]["tambem"], ["Creme Nuvem", "7"])
        nome = lambda x: (S.consumivel_de(x, cons) or {}).get("nome")  # noqa: E731
        self.assertEqual([nome(x) for x in ("shampoo aurora", "Shampoo Aurora Kids 200 ml", "Creme nuvem", "Pão")],
                         ["Shampoo Aurora", "Shampoo Aurora Kids", "Creme para mãos", None])

    def test_o_nome_de_outro_consumivel_nao_e_um_parecido(self):
        """O Shampoo Aurora na lista não é o Shampoo Aurora Kids: o InventarIA dava como na lista, e o Tirar tirava o outro."""
        S = self.S
        self.config(**dict(casa(), lista=[{"produto": "Shampoo Aurora", "compras": []}], historico=[{"produto": "Creme Nuvem", "compras": ["2026-10-01"]}], reposicao=[]))
        S.consumiveis_inventario()
        self.assertEqual((S.compras_de("Shampoo Aurora")["na_lista"], S.compras_de("Shampoo Aurora Kids")["na_lista"]), (True, False))
        self.assertEqual(S.compras_fazer({"nome": "Shampoo Aurora Kids", "acao": "tirar_lista"})["texto"], "Shampoo Aurora Kids não está na lista.")
        self.assertEqual([i["produto"] for i in S.ler_config()["lista"]], ["Shampoo Aurora"])
        d = S.compras_de("Creme para mãos")
        self.assertEqual((d["item"], d["compras"]), ("Creme Nuvem", ["2026-10-01"]), "o de quem foi juntado, ou o nome de antes")
        S.compras_fazer({"nome": "Creme para mãos", "acao": "lista"})
        r = S.compras_fazer({"acao": "na_lista", "nomes": ["Shampoo Aurora", "Shampoo Aurora Kids", "Creme para mãos", "Creme para mãos", "", 7]})
        self.assertEqual((r["na_lista"], r["versao"]), (["Shampoo Aurora", "Creme para mãos"], S.VERSAO), "o carrinho de todos, de uma vez")
        self.assertEqual(S.compras_fazer({"acao": "na_lista"})["na_lista"], [])

    def test_o_remedio_do_cronologia_pode_ser_um_consumivel(self):
        """1.153.7: a Dipirona do CronologIA é a Dipirona 500 mg da lista, mesmo que ela seja também um consumível do InventarIA: o
        botão de lá dizia que faltava pôr, e punha uma segunda. Para o InventarIA, a Dipirona infantil é outro consumível."""
        S = self.S
        self.inv.consumiveis = [{"id": "d1", "nome": "Dipirona 500 mg"}, {"id": "d2", "nome": "Dipirona infantil"}]
        self.config(**dict(casa(), lista=[{"produto": "Dipirona 500 mg", "compras": []}], historico=[], reposicao=[]))
        S.consumiveis_inventario()
        self.assertEqual([S.compras_de(n, app=a)["na_lista"] for n, a in (("Dipirona", "CronologIA"), ("Dipirona infantil", "InventarIA"))], [True, False])
        d = S.compras_fazer({"nome": "Dipirona", "acao": "lista"}, "CronologIA")
        self.assertEqual((d["na_lista"], len(S.ler_config()["lista"])), (True, 1), d["texto"])
        S.compras_fazer({"nome": "Dipirona", "acao": "tirar_lista"}, "CronologIA")
        self.assertEqual(S.ler_config()["lista"], [])

    def test_a_compra_de_um_nao_recomeca_a_reposicao_do_outro(self):
        """1.153.7: comprado o Shampoo Aurora Kids, a Reposição do Shampoo Aurora continua contando de antes."""
        S, rep = self.S, {"id": "r1", "nome": "Shampoo Aurora", "cada": 30, "unidade": "dia", "desde": "2026-10-10", "origem": "inventario"}
        nomes = ("Shampoo Aurora Kids", "Shampoo Aurora Kids 200 ml", "Shampoo", "Creme Nuvem")
        cfg = dict(casa(), lista=[{"produto": n, "compras": []} for n in nomes], historico=[], reposicao=[rep, dict(rep, id="r2", nome="Creme para mãos")])
        for nome, desde in zip(nomes, (["2026-10-10"] * 2, ["2026-10-10"] * 2, [HOJE, "2026-10-10"], ["2026-10-10", HOJE])):
            self.config(**cfg)
            texto = S.usar_ferramenta("comprei", {"produto": nome}, "CorrerIA")
            self.assertEqual([r["desde"] for r in S.ler_config()["reposicao"]], desde, nome)
            self.assertEqual("Na Reposição" in texto, HOJE in desde, texto)
            self.assertTrue(texto.endswith("O InventarIA já sabe."), texto)
            r, volta = S._comprou_la(dict(S.ler_config(), reposicao=[dict(x) for x in cfg["reposicao"]]), nome, S.consumiveis_inventario()["itens"], HOJE)
            self.assertEqual((r is not None, "rep" in volta), (HOJE in desde,) * 2, "e o concluído na lista do Home Assistant")

    def test_o_parecido_do_consumivel_nao_e_o_produto(self):
        """1.153.8: comprado o Sabonete Dove (o consumível é o Sabonete), o Sabonete líquido da Reposição continua contando de antes."""
        S, rep = self.S, {"id": "r1", "nome": "Sabonete líquido", "cada": 30, "unidade": "dia", "desde": "2026-10-01"}
        self.inv.consumiveis = [{"id": "s1", "nome": "Sabonete", "duracao_dias": 30, "tambem": ["Sabão de banho"]}]
        for nome, reps, desde in (("Sabonete Dove", [rep], ["2026-10-01"]), ("Sabonete Dove", [rep, dict(rep, id="r2", nome="Sabonete")], ["2026-10-01", HOJE]),
                                  ("Sabonete Dove", [dict(rep, nome="Sabão de banho")], [HOJE]), ("Sabão de banho", [rep], [HOJE])):
            self.config(**dict(casa(), lista=[{"produto": nome, "compras": []}], historico=[], reposicao=reps))
            S.usar_ferramenta("comprei", {"produto": nome}, "CorrerIA")
            self.assertEqual([r["desde"] for r in S.ler_config()["reposicao"]], desde, (nome, reps))

    def test_o_desfazer_do_tirar_devolve_o_item_como_era(self):
        S, sabao = self.S, {"produto": "Sabão em pó", "compras": ["2026-10-01"], "qtd": 3, "setor": "mercados", "listas": ["mensal", "semanal"]}
        cfg = S.ler_config()
        S.gravar_config(dict(cfg, lista=[{"produto": "Arroz", "compras": []}, sabao, {"produto": "Café", "compras": []}]))
        antes = S.ler_config()["lista"]
        S.compras_fazer({"nome": "Sabão em pó", "acao": "tirar_lista"})
        self.assertEqual([S.nome_item(i) for i in S.ler_config()["lista"]], ["Arroz", "Café"])
        r = S.compras_fazer({"nome": "Sabão em pó", "acao": "lista", "desfazer": True})
        self.assertEqual((r["texto"], r["na_lista"]), ("Sabão em pó voltou para a lista.", True))
        self.assertEqual(S.ler_config()["lista"], antes, "a quantidade, o setor, as listas e o lugar")
        self.assertEqual([h["produto"] for h in S.ler_config().get("historico") or [] if h["produto"] == "Sabão em pó"], [])
        self.assertIn("já está na lista", S.compras_fazer({"nome": "Sabão em pó", "acao": "lista", "desfazer": True})["texto"], "uma vez só")
        S.compras_fazer({"nome": "Sabão em pó", "acao": "tirar_lista"})
        S._TIRADOS["sabao em po"] = (S.time.monotonic() - 1000, *S._TIRADOS["sabao em po"][1:])
        self.assertNotIn("voltou", S.compras_fazer({"nome": "Sabão em pó", "acao": "lista", "desfazer": True})["texto"], "passou do tempo: entra como novo")

    def test_o_desfazer_do_tirar_nao_perde_as_compras_do_historico(self):
        """1.153.8: o item pedido no Home Assistant entra na lista sem as compras, que seguem no histórico: o Tirar e o Desfazer as apagavam."""
        S, datas = self.S, ["2026-08-10", "2026-09-10", "2026-10-10"]
        S.gravar_config(dict(S.ler_config(), lista=[{"produto": "Detergente Ypê", "compras": ["2026-10-20"], "origem": "ha"}],
                             historico=[{"produto": "Detergente ype", "compras": datas, "saiu": "2026-10-11"}, {"produto": "Arroz", "compras": []}]))
        S.compras_fazer({"nome": "Detergente Ypê", "acao": "tirar_lista"})
        S.compras_fazer({"nome": "Detergente Ypê", "acao": "lista", "desfazer": True})
        c = S.ler_config()
        self.assertEqual((c["lista"][0]["compras"], [h["produto"] for h in c["historico"]]), ([*datas, "2026-10-20"], ["Arroz"]))

    def test_o_comprado_na_rodada_nao_esta_na_lista(self):
        S = self.S
        self.config(**dict(casa(), opcoes={"listas": True}, listas=[{"id": "l1", "nome": "Semanal", "comprados": []}],
                           lista=[{"produto": "Shampoo Aurora", "compras": [], "listas": ["l1"]}], historico=[], reposicao=[]))
        self.assertTrue(S.compras_de("Shampoo Aurora")["na_lista"])
        S.usar_ferramenta("comprei", {"produto": "Shampoo Aurora"}, "CorrerIA")
        self.assertFalse(S.compras_de("Shampoo Aurora")["na_lista"], "já comprado: não falta comprar")
        d = S.compras_fazer({"nome": "Shampoo Aurora", "acao": "lista"})
        self.assertEqual((d["texto"], d["na_lista"]), ("Pus Shampoo Aurora na lista Semanal.", True))


class PelaRota(Servidor):
    """O que o InventarIA e a página pedem, no servidor de verdade."""
    @classmethod
    def prepara(cls):
        cls.S.gravar_config(dict(cls.S.ler_config(), **dict(casa(), lista=[{"produto": "Creme para mãos", "compras": []}], historico=[], reposicao=[])))
        cls.inv = InventarioFalso([dict(CREME), dict(PILHA)])
        cls.inv.liga(cls.S)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.inv.fecha()

    def lojinha(self, corpo=None, nome="", app="InventarIA"):
        """A rota das compras, com a chave: o que o InventarIA (ou o CronologIA) pergunta."""
        req = urllib.request.Request(f"http://127.0.0.1:{self.porta}/api/integracao/compras" + ("?" + urllib.parse.urlencode({"nome": nome}) if nome else ""),
                                     data=json.dumps(corpo).encode() if corpo else None,
                                     headers={"Authorization": f"Bearer {self.S.integracao_chave()}", "Content-Type": "application/json", "X-App": app})
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())

    def test_o_que_mudou_la_agora_mesmo(self):
        """1.153.7: o consumível criado ou com outro nome. 1.153.9: e o que ficou do Juntar, com o nome que o app já conhecia: a ficha
        dizia «Fora da lista», e o Pôr na lista punha um segundo item."""
        self.inv.consumiveis = [dict(CREME, nome="Creme para mãos"), {"id": "c9", "nome": "Hidratante da Ana", "duracao_dias": 60}]
        self.assertEqual([self.lojinha(nome=n)["na_lista"] for n in ("Creme para mãos", "Hidratante da Ana")], [True, False])
        self.inv.consumiveis = [{"id": "c9", "nome": "Hidratante da Ana", "duracao_dias": 60, "tambem": ["Creme para mãos"]}]
        self.assertTrue(self.lojinha(nome="Hidratante da Ana")["na_lista"], "juntados lá")
        self.assertEqual(self.lojinha({"nome": "Hidratante da Ana", "acao": "lista"})["texto"], "Creme para mãos já está na lista.")
        self.assertEqual([i["produto"] for i in self.S.ler_config()["lista"]], ["Creme para mãos"], "um item só")
        self.inv.consumiveis = [{"id": "c9", "nome": "Vela Solar", "tambem": ["Creme para mãos"]}, {"id": "c10", "nome": "Hidratante da Ana"}]
        self.assertEqual(self.lojinha({"acao": "na_lista", "nomes": ["Vela Solar", "Hidratante da Ana"]})["na_lista"], ["Vela Solar"], "a lista de uma vez")

    def test_o_aviso_da_pagina(self):
        """1.153.9: a página manda o dia da compra (em) e o nome do aviso (k); o que não é nem um nem outro não atrapalha a compra."""
        self.inv.pedidos.clear()
        ontem = (datetime.date.fromisoformat(self.S.hoje_br()) - datetime.timedelta(days=1)).isoformat()
        for rota, resto in (("comprado", {}), ("comprado", {}), ("desfeito", {"dura_ate": ""}), ("desfeito", {"dura_ate": ""})):
            st, r = self.pede("POST", "/api/reposicao/" + rota, dict(resto, nome="Pilhas AA", em=ontem, k="pagina01" + rota))[:2]
            self.assertEqual((st, r["ok"]), (200, True))
        for ruim in ({"em": "ontem", "k": "../x"}, {"em": 7, "k": ["a"]}, {}):
            self.assertEqual(self.pede("POST", "/api/reposicao/comprado", dict(ruim, nome="Pilhas AA"))[0], 200)
        self.assertEqual([p["corpo"] for p in self.inv.pedidos],
                         [{"nome": "Pilhas AA", "em": ontem}, {"nome": "Pilhas AA", "dura_ate": "", "em": ontem}] + [{"nome": "Pilhas AA"}] * 3)


class CompradoLa(Cenario):
    """O Comprei anotado no InventarIA também recomeça a Reposição que veio de lá."""

    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: HOJE
        self.inv = InventarioFalso([dict(CREME, dura_ate="2027-04-28")])  # comprado em 30/10/2026
        self.inv.liga(self.S)
        self.addCleanup(self.inv.fecha)

    def rep(self, **x):
        return dict({"id": "r1", "nome": "Creme de mãos", "cada": 6, "unidade": "mes", "desde": "2026-05-01", "origem": "inventario"}, **x)

    def test_conta_da_compra_de_la(self):
        S = self.S
        self.config(**dict(casa(), reposicao=[self.rep()]))
        self.assertEqual(S.repor_proxima(self.rep()), "2026-11-01", "antes de ler o InventarIA, o daqui")
        S.consumiveis_inventario()
        self.assertEqual((S.repor_desde(self.rep()), S.repor_proxima(self.rep())), ("2026-10-30", "2027-04-30"), "o A cada daqui, contado da compra de lá")
        self.assertFalse(S.repor_no_agora(self.rep(), HOJE))
        self.assertEqual(S.repor_desde(self.rep(desde="2026-11-01")), "2026-11-01", "o recomeço daqui, mais novo, vale")
        self.assertEqual(S.repor_desde({k: v for k, v in self.rep().items() if k != "origem"}), "2026-05-01", "o item da pessoa não olha o InventarIA")
        texto = S.usar_ferramenta("repor_dias", {"item": "Creme de mãos", "dias": 1}, "CorrerIA")
        self.assertIn("volta a cada 183 dias: a próxima em 01/05/2027", texto)

    def test_o_mesmo_item_com_outro_nome_la_aparece_uma_vez(self):
        S = self.S
        self.inv.consumiveis = [dict(CREME, nome="Creme para mãos", tambem=["Creme de mãos"])]
        self.config(**dict(casa(), lista=[], reposicao=[self.rep(cada=5)]))
        self.assertEqual([i["texto"] for i in json.loads(S.usar_ferramenta("agora", {}, "CorrerIA"))["linhas"]], ["Creme de mãos"])
        texto = S.usar_ferramenta("reposicao", {}, "CorrerIA")
        self.assertIn("1 para repor", texto)
        self.assertNotIn("Acabando no InventarIA", texto)
        self.assertIn("Pus 1 item na lista: Creme de mãos.", S.usar_ferramenta("por_acabando", {}, "CorrerIA"))

    def test_sem_a_duracao_ou_com_a_data_no_futuro_vale_o_daqui(self):
        S = self.S
        self.config(**dict(casa(), reposicao=[self.rep()]))
        for c in ({"dura_ate": ""}, {"duracao_dias": 0}, {"dura_ate": "2028-01-01"}):
            with self.subTest(c=c):
                self.inv.consumiveis = [dict(CREME, dura_ate="2027-04-28", **c)] if "dura_ate" not in c else [dict(CREME, **c)]
                S.consumiveis_inventario()
                self.assertEqual(S.repor_desde(self.rep()), "2026-05-01")
        self.inv.consumiveis = []
        S.consumiveis_inventario()
        self.assertEqual(S.repor_desde(self.rep()), "2026-05-01")


if __name__ == "__main__":
    unittest.main()
