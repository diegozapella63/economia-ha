"""1.81.0 (o dono: "hora uma tela mostra o botão de selecionar na esquerda, hora na direita… padronizar tudo na esquerda,
em todos os apps"): na linha da contagem da Minha lista, o Selecionar na ponta esquerda e a contagem à direita."""
import os
import re
import unittest

PAINEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "economia", "pagina", "painel.html")


class LinhaDaContagem(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(PAINEL, encoding="utf-8") as f:
            cls.html = f.read()

    def test_o_selecionar_primeiro_e_a_contagem_por_ultimo(self):
        barra = re.search(r'<div class="lista-barra">(.*?)</div>\s*\n\s*<ul class="wish-grid"', self.html, re.S).group(1)
        ids = re.findall(r'id="(selBtn|cmpBtn|visLista|listaN)"', barra)
        self.assertEqual(ids, ["selBtn", "cmpBtn", "visLista", "listaN"])

    def test_a_contagem_a_direita(self):
        regra = re.search(r"^\.lista-n\{([^}]*)\}", self.html, re.M).group(1)
        self.assertIn("text-align:right", regra)
        self.assertIn("flex:1 1 auto", regra)


if __name__ == "__main__":
    unittest.main()
