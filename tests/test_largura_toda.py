"""EconomIA 1.84.0 (o dono: "quero que a tela inteira se adeque a tela do notebook, igual o correria faz"; "os outros ficam presos e sobram os lados"): no computador, a tela na largura toda ao lado da barra lateral, como a Conversa do
CorrerIA; nada de largura máxima.
"""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVOS = ["economia/pagina/painel.html", "economia/app/www/index.html"]


class TestLarguraToda(unittest.TestCase):
    def test_a_tela_na_largura_toda(self):
        for arq in ARQUIVOS:
            html = re.sub(r"\s+", " ", (RAIZ / arq).read_text(encoding="utf-8"))
            with self.subTest(arq=arq):
                self.assertIn(".wrap{max-width:none;padding:28px 40px 72px}", html)
                self.assertNotIn(".wrap{max-width:1120px", html)


if __name__ == "__main__":
    unittest.main()
