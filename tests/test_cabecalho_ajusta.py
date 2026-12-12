"""EconomIA 1.83.0 (o dono: "deixar o cabeçalho dos outros apps igual do correria, onde ele se adequa ao tamanho da tela,
do zoom"): no computador, os botões do alto à direita quebram a linha e, sem lugar para os nomes (a janela estreita, o
zoom), ficam só com o ícone. A coluna deles guarda o lugar dos botões só com o ícone, e um título comprido quebra em vez
de ficar embaixo deles. Vale na fonte e na página montada.
"""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVOS = ['economia/pagina/painel.html', 'economia/app/www/index.html']


class TestCabecalhoAjusta(unittest.TestCase):
    def test_o_alto_se_ajusta(self):
        for arq in ARQUIVOS:
            html = re.sub(r"\s+", " ", (RAIZ / arq).read_text(encoding="utf-8"))
            with self.subTest(arq=arq):
                self.assertIn("header.cab{display:grid;grid-template-columns:minmax(0,max-content) minmax(330px,1fr);", html)
                self.assertRegex(html, r"\.top-acts\{display:flex;grid-column:2;[^}]*flex-wrap:wrap;justify-content:flex-end;[^}]*min-width:0;container-type:inline-size\}")
                self.assertRegex(html, r"@container \(max-width:440px\)\{ ?\.top-acts \.mic-top\{width:44px;padding:0;")
                # 1.98.0: o Ler com IA é um botão do alto como o Conversar e o Falar (a cor do tema, o nome no .top-lbl)
                self.assertRegex(html, r"@container \(max-width:440px\)\{[^}]*\}\s?\.top-acts \.mic-top \.top-lbl\{display:none\}")
                self.assertRegex(html, r'class="mic-top so-ia ia-top" data-acao="ler" aria-label="Ler com IA" title="Ler com IA">.*?<span class="top-lbl">Ler com IA</span>')


if __name__ == "__main__":
    unittest.main()
