"""1.78.0, dois padrões da família (o PADROES.md) e o Abrir tudo do Agora, conferidos no código da página
(economia/pagina/painel.html), no teclas.js e no selectsheet.js:

- «O contorno do foco só com o teclado» (o dono: "percebi que o foco em vários campos fica muito estranho"): o teclas.js
  marca o jeito da última mexida no data-foco do <html>; o CSS só desenha o contorno com o teclado, e nas linhas por dentro.
- «Passar o mouse não pinta nada» (o dono: "olha a borda quando passo com mouse… revisar todos os apps"): nenhum :hover
  pinta, fora as linhas da barra lateral.
- No Agora, o Abrir tudo e o Fechar tudo dos cartões que fecham (o InventarIA 1.138.0: "opção para abrir e retrair tudo aqui").
"""
import os
import re
import unittest

PAGINA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "economia", "pagina")


def ler(nome):
    with open(os.path.join(PAGINA, nome), encoding="utf-8") as f:
        return f.read()


PODE = {"cursor", "text-decoration", "text-decoration-line", "text-underline-offset", "opacity"}
LATERAL = re.compile(r"^\.side-link:hover,\.side-item:hover$")


def hovers(css):
    """Cada regra com :hover: (seletor, [propriedades])."""
    for m in re.finditer(r":hover", css):
        i = m.start()
        a = max(css.rfind("}", 0, i), css.rfind("{", 0, i), css.rfind(";", 0, i), css.rfind("`", 0, i))
        b = css.find("{", i)
        c = css.find("}", b)
        sel = " ".join(css[a + 1:b].split())
        yield sel, [p.split(":")[0].strip() for p in css[b + 1:c].split(";") if ":" in p]


class Foco(unittest.TestCase):
    def test_o_teclas_marca_o_jeito_da_ultima_mexida(self):
        t = ler("teclas.js")
        self.assertIn('window.addEventListener("pointerdown", () => marcarFoco("ponteiro"), true);', t)
        self.assertIn('if (e.key === "Tab" || (/^(Arrow|Page)|^(Home|End)$/.test(e.key) && !escrevendo(ativo()))) marcarFoco("teclado");', t)

    def test_o_contorno_so_com_o_teclado(self):
        p = ler("painel.html")
        self.assertIn(":focus-visible{outline:2px solid var(--accent-text);outline-offset:2px}", p)
        self.assertIn('html:not([data-foco="teclado"]) :focus-visible,html:not([data-foco="teclado"]) :has(> input:focus-visible){outline:none!important}', p)
        self.assertIn(".menu-row:focus-visible,.side-link:focus-visible,.side-item:focus-visible,.row:focus-visible,.hist-row:focus-visible,.item:focus-visible,.deal:focus-visible{outline-offset:-2px}", p)
        self.assertIn('html[data-foco="teclado"] .ss-opt:focus-visible{background:var(--ss-soft2)}', ler("selectsheet.js"))


class Mouse(unittest.TestCase):
    def test_passar_o_mouse_nao_pinta_nada(self):
        css = ler("painel.html")
        css = css[:css.index("</style>")]
        for nome, texto in (("painel.html", css), ("selectsheet.js", ler("selectsheet.js"))):
            for sel, props in hovers(texto):
                if "@media (hover" in sel or LATERAL.search(sel):
                    continue
                with self.subTest(arquivo=nome, sel=sel):
                    self.assertEqual([x for x in props if x not in PODE], [])


class Agora(unittest.TestCase):
    def test_o_abrir_tudo_dos_cartoes(self):
        p = ler("painel.html")
        self.assertIn('<div class="dobrar-linha agora-dobrar"><button type="button" class="dobrar-tudo" data-cabecas=".panel.dobra > .sec-head" data-escopo="#v-lista" data-min="1" hidden></button></div>', p)
        lista = p[p.index('<section class="view" id="v-lista"'):]
        self.assertLess(lista.index("agora-dobrar"), lista.index('id="repAgora"'), "antes dos cartões")


if __name__ == "__main__":
    unittest.main()
