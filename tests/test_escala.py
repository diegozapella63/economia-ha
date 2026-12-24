"""1.138.0 (a skill padroes-tela, «A escala das letras»: 34 título da tela, 23 título do cartão, 20, 16 corpo, 15 linha da lista,
14, 13.5, 13 e 12; o número de destaque sai da escala, sempre com tabular-nums): na página, as letras na escala; o número
grande (o valor da etiqueta, o do cupom, o melhor preço, o total da rota, a média, os dias da reposição) com o tabular-nums.
As maiúsculas que ficam são marcas: o «OLÁ, NOME» do alto, o Cupom de economia, o Sobre e a marca do relatório.
E o vão entre o que fica dentro do cartão: 18 px (o .panel)."""
import importlib.util
import os
import re
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("estilo", os.path.join(RAIZ, "tools", "estilo.py"))
estilo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(estilo)
with open(os.path.join(RAIZ, "economia", "pagina", "painel.html"), encoding="utf-8") as f:
    T = f.read()


def _regra(sel):
    """As declarações de todas as regras só desse seletor, juntas (a de depois vale)."""
    out = {}
    for m in re.finditer(r"(?m)^[ \t]*" + re.escape(sel) + r"\{([^}]*)\}", T):
        out.update(dict(x.split(":", 1) for x in m.group(1).split(";") if ":" in x))
    return out or None


class Escala(unittest.TestCase):
    def test_letras_na_escala(self):
        # 1.144.0 (a escala nova da família, igual nos 8 apps): o 17 é o nome da linha do Mais, e o 22, o título da janela
        fora = sorted({o for t, o, _ in estilo.casos(T) if t == "letra"} - {"17px", "22px"})
        self.assertEqual(fora, ["10.5px"], "só o desenho do ícone do app (o SVG) fica de fora")

    def test_numero_de_destaque_com_tabular_nums(self):
        # 1.144.0: o número do alto dos Gráficos e do Relatório é o do quadro das Ofertas (o .fact .v)
        self.assertIn('class="fact g-num', T)
        for sel in (".rc-v", ".av-media b", ".rep-dias-val b", ".i-best .por", ".rot-total .por", ".fact .v", ".rc-itens .v"):
            self.assertEqual((_regra(sel) or {}).get("font-variant-numeric"), "tabular-nums", sel)

    def test_papeis(self):
        self.assertEqual(_regra(".jn-cab h2")["font-size"], "22px", "o título da janela")
        self.assertEqual(_regra(".chat-cab h2")["font-size"], "22px", "o da Conversa também")
        self.assertEqual(_regra(".menu-row b")["font-size"], "17px", "a linha do Mais")
        self.assertEqual(_regra(".sb-nome")["font-size"], "34px", "o nome no Sobre")

    def test_so_as_marcas_em_maiusculas(self):
        donos = []
        for t, _, pos in estilo.casos(T):
            if t == "maiúsculas":
                a = T.rfind("\n", 0, pos) + 1
                donos.append(T[a:T.find("{", a)].strip())
        self.assertEqual(donos, [".eyebrow", ".rc-top", ".rc-k", ".sb-oque", ".rel-marca small"])

    def test_18_px_entre_o_que_fica_no_cartao(self):
        self.assertEqual(_regra(".panel")["gap"], "18px")


if __name__ == "__main__":
    unittest.main()
