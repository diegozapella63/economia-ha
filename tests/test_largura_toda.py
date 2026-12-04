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

    def test_os_botoes_do_alto_com_a_mesma_altura(self):
        """1.84.1 (o dono: "os botoes tem tamanhos diferentes (altura diferente)"): 50 px, também redondos."""
        regra = "@media (min-width:1000px){.top-acts .mic-top{height:var(--altura);min-width:var(--altura)}.top-acts .btn,.top-acts .ghost.big{font-size:14px;font-weight:600}}"
        for arq in ARQUIVOS:
            html = re.sub(r"\s+", " ", (RAIZ / arq).read_text(encoding="utf-8"))
            with self.subTest(arq=arq):
                i = html.rindex(regra)
                self.assertNotRegex(html[i + len(regra):], r"\.mic-top[^{]*\{[^}]*height:4\d")


if __name__ == "__main__":
    unittest.main()
