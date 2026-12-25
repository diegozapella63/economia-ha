"""1.80.0, dois padrões da família (o PADROES.md), lidos no código da página (economia/pagina/painel.html):

- «Escolhas em botões» (o dono: "colocar os botões no modelo padrão… esse jeito sem borda não fica bom"; "Em todo lugar"):
  a barra .seg é feita de botões com a borda, a marcada cheia na cor do app; as grades de escolhas esticam até a borda.
- «O alto das telas» (o dono: "quando eu clicar no ícone (vale para todos apps) ir para a janela inicial"): o ícone e o
  nome do app, no alto e na barra lateral, são o botão que leva ao Agora.
"""
import os
import re
import unittest

PAINEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "economia", "pagina", "painel.html")
with open(PAINEL, encoding="utf-8") as f:
    P = f.read()


def regra(sel):
    """A primeira regra com exatamente este seletor, no começo de uma linha ou logo depois de outra regra."""
    m = re.search(r"(?:^|(?<=\}))" + re.escape(sel) + r"\{([^{}]*)\}", P, re.M)
    assert m, sel
    return m.group(1)


class Escolhas(unittest.TestCase):
    def test_a_barra_sem_fundo_cinza(self):
        seg = regra(".seg")
        self.assertNotIn("background", seg)
        self.assertNotIn("padding", seg)
        self.assertIn("gap:8px", seg)

    def test_cada_botao_com_borda_e_o_marcado_na_cor_do_app(self):
        # 1.123.0: a borda à vista, como nas escolhas do CorrerIA (a linha mais forte, 81%). 1.136.0 (a skill padroes-tela, Botão
        # de escolha): a borda de 1.5 px, 500 14px na cor secundária, e o marcado em 600
        for sel in (".seg button", ".pick"):
            r = regra(sel)
            self.assertIn("border:1.5px solid color-mix(in srgb,var(--surface) 81%,var(--ink))", r, sel)
            self.assertIn("font-weight:500", r, sel)
            self.assertIn("color:var(--muted)", r, sel)
        self.assertIn("font-size:14px", regra(".pick"))
        for sel in ('.seg button[aria-pressed="true"]', '.seg.temas button[aria-checked="true"]', '.pick[aria-pressed="true"]'):
            self.assertIn("font-weight:600", regra(sel), sel)
        self.assertNotIn('.pick[aria-pressed="true"] span::before', P, "a marcada sem o ✓ escrito")
        for sel in ('.seg button[aria-pressed="true"]', '.seg.temas button[aria-checked="true"]', '.pick[aria-pressed="true"]'):
            r = regra(sel)
            self.assertIn("background:var(--accent)", r, sel)
            self.assertIn("color:var(--on-accent)", r, sel)
            self.assertNotIn("box-shadow", r, sel)
        self.assertFalse('.seg.vis-lista button[aria-pressed="true"]{background:var(--surface)' in P)
        self.assertFalse('.seg.temas button[aria-checked="true"]{background:color-mix' in P)

    def test_as_grades_esticam_ate_a_borda(self):
        self.assertIn("repeat(auto-fit,", regra(".picks"))
        # 1.136.1: a fileira de botões de loja (.filters) virou a caixa de seleção #filters na 1.36.0; as regras mortas saíram
        self.assertNotIn(".filters", P)


class Marca(unittest.TestCase):
    def test_o_alto_e_a_barra_lateral_levam_ao_agora(self):
        attrs = 'tabindex="-1" aria-label="Ir para o Agora" title="Agora"'
        self.assertEqual(P.count('<button type="button" class="brand marca" data-acao="agora" ' + attrs + '>'), 2, "no alto da página e no nome desenhado de novo (o #hello)")
        self.assertIn("'<div class=\"side-alto\"><button type=\"button\" class=\"side-brand marca\" data-lado=\"lista\" " + attrs + ">'", P)
        self.assertIn("else if (a === 'agora'){ irPara('lista');", P)
        self.assertFalse('<span class="brand">' in P)
        self.assertFalse('<div class="side-brand">' in P)

    def test_o_botao_nao_muda_o_desenho(self):
        # 1.126.2: só na marca (.brand e .side-brand), para não tirar a borda do .loja-btn.marca (Entrega aqui)
        r = regra("button.brand.marca,button.side-brand.marca")
        self.assertIn("background:none", r)
        self.assertIn("border:0", r)
        self.assertNotIn("font", r)
        self.assertNotIn("button.marca{", P)


if __name__ == "__main__":
    unittest.main()
