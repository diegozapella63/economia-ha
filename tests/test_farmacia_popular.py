"""1.157.0 (EC-N03, De graça na Farmácia Popular): a lista oficial dentro do app, a conferência pelo código de barras e pelo nome com a
dose, o que a página, a Conversa e o CorrerIA recebem, e o programa que monta a lista do PDF. A casa e as lojas são inventadas; os
códigos são os da lista oficial."""
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

from apoio import Cenario
from test_api_rotas import Rotas

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "economia", "app"))
import farmacia_popular as F  # noqa: E402

spec = importlib.util.spec_from_file_location("monta_lista", os.path.join(RAIZ, "tools", "farmacia_popular.py"))
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
LOSARTANA, METFORMINA_AP = "7891317425869", "7891721013201"


class Conferencia(unittest.TestCase):
    def casa(self, *nomes):
        self.assertEqual([n for n in nomes if not F.confere(n)], [])

    def nao_casa(self, *nomes):
        self.assertEqual([n for n in nomes if F.confere(n)], [])

    def test_a_lista_de_dentro_do_app(self):
        with open(F.ARQ, encoding="utf-8") as f:
            d = json.load(f)
        codigos = [c for r in d["remedios"] for c in r["codigos"]]
        self.assertEqual((d["mes"], len(d["remedios"]), len(codigos), len(set(codigos))), ("2026-10", 41, 656, 656))
        self.assertTrue(all(M.ean_certo(c) for c in codigos))
        self.assertEqual({r["para"] for r in d["remedios"]}, set(M.INDICACOES.values()))
        self.assertEqual(F.mes_da_lista(), "outubro de 2026")
        for r in d["remedios"]:  # cada remédio da lista se reconhece pelo próprio nome
            self.assertIn(r["para"], (F.confere(r["nome"]) or {"para": ""})["para"], r["nome"])

    def test_pelo_codigo_de_barras(self):
        self.assertEqual(F.confere("Caixinha azul", LOSARTANA), {"nome": "Losartana potássica 50 mg", "para": "hipertensão", "codigo": True})
        self.assertEqual(F.confere("", "0" + METFORMINA_AP)["nome"], "Cloridrato de metformina 500 mg, ação prolongada")
        self.assertIsNone(F.confere("Losartana 50 mg", "7891000100103"), "o código decide: este não está na lista")
        self.assertTrue(F.confere("Losartana 50 mg", "sem número"))

    def test_pelo_nome_com_a_dose(self):
        self.assertEqual(F.confere("Losartana 50 mg"), {"nome": "Losartana potássica 50 mg", "para": "hipertensão", "codigo": False})
        self.casa("LOSARTANA POTÁSSICA 50MG C/30 CP", "Losartana potássica 50 mg 30 comprimidos Lume", "Metformina 850mg", "Metformina 0,5 g",
                  "Cloridrato de metformina 500 mg XR", "Levodopa + benserazida 100/25 mg", "Levodopa 250 mg + Carbidopa 25 mg 30 comp", "Salbutamol 100 mcg/dose",
                  "Salbutamol 100 mcg spray 200 doses", "Beclometasona 50 microgramas", "Levonorgestrel 150 mcg + etinilestradiol 30 mcg", "Metoprolol 25 mg",
                  "Succinato de metoprolol 25 mg", "Alendronato 70 mg", "Timolol 5 mg/ml colírio 5 ml", "Captopril 25mg/30 comprimidos", "Atenolol 25 miligramas")
        self.assertEqual(F.confere("Beclometasona 50 mcg")["para"], "rinite e asma", "a mesma dose, em duas indicações")
        self.assertEqual(F.confere("Insulina humana regular 100 UI/ml 10 ml")["nome"], "Insulina humana regular 100 UI/ml")
        self.assertEqual(F.confere("Insulina humana NPH 100 UI/ml")["nome"], "Insulina humana 100 UI/ml")
        self.assertEqual(F.confere("Etinilestradiol 0,03 mg + Levonorgestrel 0,15 mg")["nome"], "Etinilestradiol 0,03 mg + levonorgestrel 0,15 mg")

    def test_na_duvida_nao_casa(self):
        self.nao_casa("", "Losartana", "Losartana 50", "Captopril 25 comprimidos")  # sem a dose
        self.nao_casa("Losartana 100 mg", "Metformina 1 g", "Budesonida 200 mcg", "Metformina 1.000 mg")  # outra dose
        self.nao_casa("Losartana 50 mg + Hidroclorotiazida 12,5 mg", "Losartana + HCT 50 mg", "Losartana e hidroclorotiazida 50 mg", "Olmesartana e anlodipino 5 mg",
                      "Vildagliptina + Metformina 50/850 mg", "Alendronato 70 mg + colecalciferol 5.600 UI", "Budesonida + Formoterol 50 mcg")  # combinação
        self.nao_casa("Carbidopa 25 mg", "Levodopa 250 mg")  # só um dos dois
        self.nao_casa("Tartarato de metoprolol 25 mg", "Levanlodipino 5 mg", "Insulina glargina 100 UI/ml", "Insulina 100 UI/ml")  # outro remédio
        self.nao_casa("Furosemida 20 mg/2 ml", "Losartana 50 mg/5 ml", "Timolol 0,5%")  # a concentração que não dá para comparar
        self.nao_casa("Furosemida 40 mg vet", "Sinvastatina 20 mg manipulada")
        self.nao_casa("Leite integral 1 L", "Arroz 5 kg", "Vitamina D 2.000 UI", "Dipirona 500 mg")


class NaCasa(Cenario):
    LISTA = [{"produto": "Losartana 50 mg"}, {"produto": "Caixinha azul", "ean": METFORMINA_AP}, {"produto": "Sinvastatina"},
             {"produto": "Furosemida 40 mg", "setor": "petshop"}, "Café Solar 500 g"]
    REP = [{"id": "aaaa1", "nome": "Captopril 25 mg", "cada": 30, "unidade": "dia", "desde": "2026-12-01"},
           {"id": "aaaa2", "nome": "Vidrinho verde", "cada": 30, "unidade": "dia", "desde": "2026-12-01"},
           {"id": "aaaa3", "nome": "Furosemida 40 mg", "cada": 30, "unidade": "dia", "desde": "2026-12-01"}]
    OFERTAS = {"gerado_em": "2026-12-26T08:00:00-03:00", "lista": [{"produto": "Losartana 50 mg", "precos": {}}], "categorias": [
        {"id": "farmacias", "redes": [{"id": "farm-lume", "nome": "Farmácia Lume", "lojas": []}],
         "ofertas": [{"id": "o1", "rede": "farm-lume", "produto": "Atenolol 25 mg 30 comprimidos", "preco_oferta": 8.5, "preco_normal": 14},
                     {"id": "o2", "rede": "farm-lume", "produto": "Sabonete Neblina", "preco_oferta": 2}]},
        {"id": "petshops", "redes": [{"id": "pets-lume", "nome": "Pet Lume", "lojas": []}],
         "ofertas": [{"id": "o3", "rede": "pets-lume", "produto": "Atenolol 25 mg", "preco_oferta": 9}]}, "estragada"]}

    def setUp(self):
        super().setUp()
        self.cfg = self.config(lista=self.LISTA, reposicao=self.REP, historico=[{"produto": "Vidrinho verde", "compras": [], "ean": LOSARTANA}])

    def test_os_itens_e_as_ofertas(self):
        g = self.S.de_graca_da_casa(self.S.ler_config())
        self.assertEqual({k: (x["nome"], x["codigo"]) for k, x in g.items()}, {
            "losartana 50 mg": ("Losartana potássica 50 mg", False), "caixinha azul": ("Cloridrato de metformina 500 mg, ação prolongada", True),
            "captopril 25 mg": ("Captopril 25 mg", False), "vidrinho verde": ("Losartana potássica 50 mg", True)})
        t = self.S.de_graca_tela(self.S.ler_config(), self.OFERTAS)
        self.assertEqual((t["lista"], t["farmacias"], list(t["ofertas"])), ("outubro de 2026", F.FARMACIAS, ["Atenolol 25 mg 30 comprimidos"]))
        self.assertEqual(self.S.de_graca_tela({}, None)["itens"], {})

    def test_a_conversa_e_o_correria(self):
        S, cfg = self.S, self.S.ler_config()
        nome = "de graça na Farmácia Popular pela lista de outubro de 2026 (para hipertensão; levar documento com foto e CPF e a receita médica na validade; achado pelo nome e pela dose, confirmar na farmácia)"
        codigo = "de graça na Farmácia Popular pela lista de outubro de 2026 (para diabetes; levar documento com foto e CPF e a receita médica na validade)"
        for t in (S.contexto_chat("lista", cfg, self.OFERTAS), S._ferr_lista({}, cfg, self.OFERTAS)):
            linhas = {ln[2:].split(":")[0].split(";")[0]: ln for ln in t.splitlines() if ln.startswith("- ")}
            self.assertIn(nome, linhas["Losartana 50 mg"])
            self.assertIn(codigo, linhas["Caixinha azul"])
            self.assertNotIn("de graça", linhas["Sinvastatina"] + linhas["Furosemida 40 mg"])
        t = S._ferr_reposicao({}, cfg, self.OFERTAS)
        self.assertIn(nome, next(ln for ln in t.splitlines() if ln.startswith("- Captopril 25 mg")))
        self.assertNotIn("de graça", next(ln for ln in t.splitlines() if ln.startswith("- Furosemida")))
        self.assertIn(f"Losartana 50 mg: {nome}.", S._ferr_preco({"produto": "Losartana 50 mg"}, cfg, self.OFERTAS))
        self.assertNotIn("de graça", S._ferr_preco({"produto": "Sinvastatina"}, cfg, self.OFERTAS))
        base = {"_loja": "Lume", "preco_oferta": 8.5, "produto": "Atenolol 25 mg"}
        self.assertIn(", " + nome, S._linha_oferta(dict(base, _cat="farmacias")))
        self.assertNotIn("de graça", S._linha_oferta(dict(base, _cat="petshops")))


class NaPagina(Rotas):
    def test_o_estado_e_o_gravar(self):
        fp = self.pede("GET", "/api/estado")[1]["farmacia_popular"]
        self.assertEqual((fp["lista"], fp["itens"], fp["ofertas"]), ("outubro de 2026", {}, {}))
        cfg = self.S.ler_config()
        st, d = self.pede("PUT", "/api/config", dict(cfg, lista=[{"produto": "Sinvastatina 20 mg"}]))
        self.assertEqual((st, d["de_graca"]), (200, {"sinvastatina 20 mg": {"nome": "Sinvastatina 20 mg", "para": "dislipidemia", "codigo": False}}))


PE = "C:\\Casa\\Lista - EAN Novembro - 2026 Atualizada em 13/11/2026\n"
TEXTO = ("Página 1 de 2\nPRODUTO INDICAÇÃO\nCÓDIGO DE\nBARRAS\nLOSARTANA POTÁSSICA 50MG HIPERTENSÃO 7891317425869\n"
         "DAPAGLIFLOZINA 10 MG\nDIABETES MELLITUS + DOENÇA\nCARDIOVASCULAR\n7896004778846\nLista de Medicamentos\n" + PE + "\f"
         "Página 2 de 2\nINSULINA HUMANA 100UI/ML DIABETES 7896382700583\nLOSARTANA POTÁSSICA 50MG HIPERTENSÃO 5000456095373\n" + PE)


class DoPdf(unittest.TestCase):
    def test_a_tabela_do_pdf(self):
        d = M.le_texto(TEXTO)
        self.assertEqual((d["mes"], d["atualizada"], d["errados"]), ("2026-11", "2026-11-13", ["5000456095373"]))
        self.assertEqual(d["remedios"], [
            {"nome": "Dapagliflozina 10 mg", "para": "diabetes mellitus com doença cardiovascular", "codigos": ["7896004778846"]},
            {"nome": "Insulina humana 100 UI/ml", "para": "diabetes", "codigos": ["7896382700583"]},
            {"nome": "Losartana potássica 50 mg", "para": "hipertensão", "codigos": ["7891317425869"]}])

    def test_o_que_nao_entende_nao_grava(self):
        for ruim, porque in ((TEXTO.replace("Novembro", "Mês"), "mês"), (TEXTO.replace("50MG HIPERTENSÃO", "50MG GRIPE"), "indicação"),
                             (TEXTO.replace("7896382700583", "789638"), "sem código"), (TEXTO.replace("7896382700583", "7891317425869"), "repetido"),
                             (TEXTO.replace("7896382700583", "78963827005834"), "Nem todos"), (PE, "Nem todos")):
            with self.assertRaisesRegex(M.ListaErrada, porque):
                M.le_texto(ruim)

    def roda(self, texto, *args):
        saida = io.StringIO()
        with mock.patch.object(M.subprocess, "run", lambda *a, **k: mock.Mock(stdout=texto.encode("utf-8"))), contextlib.redirect_stdout(saida):
            r = M.main(["lista.pdf", *args])
        return r, saida.getvalue()

    def test_o_programa(self):
        with tempfile.TemporaryDirectory() as pasta:
            arq = os.path.join(pasta, "lista.json")
            r, t = self.roda(TEXTO, arq)
            self.assertEqual((r, "Lista de 2026-11: 3 remédios, 3 códigos (3 novos, 0 saíram)." in t, "5000456095373" in t), (0, True, True))
            with open(arq, encoding="utf-8") as f:
                self.assertEqual((json.load(f)["mes"], sum(1 for _ in open(arq, encoding="utf-8"))), ("2026-11", 5))
            menos = TEXTO.replace("INSULINA HUMANA 100UI/ML DIABETES 7896382700583\n", "").replace("LOSARTANA POTÁSSICA 50MG HIPERTENSÃO 5000456095373\n", "")
            r, t = self.roda(menos, arq)
            self.assertEqual((r, "(0 novos, 1 saíram)" in t, "Fora" in t), (0, True, False))
            r, t = self.roda(PE, arq)
            self.assertEqual((r, t.startswith("Nada mudou.")), (1, True))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(M.main([]), 2)


if __name__ == "__main__":
    unittest.main()
