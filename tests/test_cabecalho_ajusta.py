"""EconomIA 1.83.0 (o dono: "deixar o cabeçalho dos outros apps igual do correria, onde ele se adequa ao tamanho da tela,
do zoom"): no computador, os botões do alto à direita quebram a linha e, sem lugar para os nomes (a janela estreita, o
zoom), ficam só com o ícone. A coluna deles guarda o lugar dos botões só com o ícone, e um título comprido quebra em vez
de ficar embaixo deles. Vale na fonte e na página montada.
1.144.0 (a revisão final: de 1000 a 1100 px, o Adicionar caía sozinho para a segunda linha): sem lugar para os quatro nomes,
o Conversar e o Falar viram ícone primeiro; mais estreito, o Buscar ofertas também.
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
                for larg, quais in ((499, r"\.mic-top:not\(\.busca-top\)"), (389, r"\.busca-top")):
                    self.assertRegex(html, r"@container \(max-width:%dpx\)\{ ?\.top-acts %s\{width:44px;padding:0;" % (larg, quais))
                    self.assertRegex(html, r"@container \(max-width:%dpx\)\{[^}]*\}\s?\.top-acts %s \.top-lbl\{display:none\}" % (larg, quais))
                # 1.109.0 (o dono: "pode tirar o LER COM IA, já que no adicionar já tem a opção"): o alto sem o Ler com IA
                self.assertNotIn('data-acao="ler"', html)


if __name__ == "__main__":
    unittest.main()
