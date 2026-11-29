"""Dois padrões da família (PADROES.md) conferidos no código da página (economia/pagina/painel.html), sem navegador; o que
só se vê desenhado fica nos visuais (tests/e2e/ec_agrupar.py e ec_desktop.py).

1.74.0 (o dono: "se as opções aparecem na barra lateral na tela, não faz sentido aparecer no mais, ajustar isto em todos
os apps"): no computador, o Mais não repete as telas da barra lateral. Aqui a barra tem o Agora, o Roteiro, as Ofertas e
o Mais, e o Mais tem Casa, Lojas, Reposição, Configurações e Sobre: nada se repete, e o Mais fica igual no celular e no
computador. Uma tela do Mais que for para a barra precisa sair do Mais no computador (este teste avisa).

1.74.0 (o dono: "colocar os filtros e o agrupar por dentro de algum card para ficar com as bordas padrões dos apps"): o
Filtros e o Agrupar por (aqui só há o Agrupar por, no Agora) num cartão só, o .alto-lista, com o fundo, a borda, os
cantos e o respiro de dentro dos cartões do app (o .panel)."""
import os
import re
import unittest

PAINEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "economia", "pagina", "painel.html")


def _ler():
    with open(PAINEL, encoding="utf-8") as f:
        return f.read()


def _regra(texto, seletor, depois=0):
    """As declarações da primeira regra com exatamente este seletor (a partir de `depois`), num dicionário."""
    m = re.compile(r"(?<![\w.#-])" + re.escape(seletor) + r"\{([^{}]*)\}").search(texto, depois)
    if not m:
        return None
    return {k.strip(): v.strip() for k, _, v in (d.partition(":") for d in m.group(1).split(";")) if k.strip()}


def _funcao(texto, nome):
    """O corpo de uma função do nível de cima do script (até a próxima declaração do mesmo nível)."""
    m = re.search(r"^  function " + re.escape(nome) + r"\(.*?(?=^  (?:function |var |\$\(|//))", texto, re.M | re.S)
    return m.group(0) if m else ""


def _px(v):
    return [int(x) for x in re.findall(r"(\d+)px", v)]


class MaisNoComputador(unittest.TestCase):
    def test_o_mais_nao_repete_as_telas_da_barra_lateral(self):
        t = _ler()
        menu = re.search(r'<nav id="maisMenu".*?</nav>', t, re.S).group(0)
        linhas = re.findall(r'class="menu-row"[^>]*data-mais="([a-z]+)"[^>]*>.*?<b>([^<]+)</b>', menu)
        chaves, nomes = [k for k, _ in linhas], [n for _, n in linhas]
        self.assertEqual(chaves, ["casa", "lojas", "reposicao", "config", "sobre"], "as linhas do Mais")
        self.assertEqual(nomes[-2:], ["Configurações", "Sobre"], "Configurações e Sobre por último")
        lado = _funcao(t, "pintaLado")
        self.assertIn("side-link", lado, "achou a barra lateral")
        telas = re.findall(r"link\('([a-z]+)'", lado)
        self.assertEqual(telas, ["lista", "roteiro", "ofertas", "mais"], "as telas da barra lateral")
        titulos = dict(re.findall(r"(\w+):'([^']+)'", re.search(r"var TITULOS = \{([^}]*)\}", t).group(1)))
        na_barra = {titulos[k] for k in telas} | {"Buscar ofertas"}
        msg = ("no computador, uma tela do Mais que está na barra lateral sai do Mais (PADROES.md, Navegação › Mais): "
               "esconda a linha dela a partir de 1000 px")
        self.assertFalse(set(chaves) & set(telas), msg)
        self.assertFalse(set(nomes) & na_barra, msg)
        clique = re.search(r"\$\('lado'\)\.addEventListener\('click'.*?\n  \}\);", t, re.S).group(0)
        self.assertNotIn("abrirMais", clique, msg + " (a barra lateral não abre nenhuma tela do Mais)")


class AltoDaLista(unittest.TestCase):
    def test_o_agrupar_por_num_cartao_com_a_cara_dos_cartoes(self):
        t = _ler()
        self.assertIn('<div class="alto-lista" id="listaAlto" hidden><div class="agrupar" id="listaAgrupar" hidden></div></div>', t,
                      "o Agrupar por do Agora dentro do cartão do alto da lista")
        self.assertEqual(t.count('class="agrupar"'), t.count('<div class="alto-lista"'), "todo Agrupar por num cartão")
        painel, cartao = _regra(t, ".panel"), _regra(t, ".alto-lista")
        for k in ("background", "border", "border-radius"):
            self.assertEqual(cartao.get(k), painel.get(k), f"o {k} dos cartões do app")
        # o respiro de dentro: o do .panel, contado até o ícone de 18 px da linha de 40 px (11 px acima e 2 px ao lado)
        linha = _regra(t, ".agrupar-l")
        self.assertEqual((linha["min-height"], linha["padding"]), ("40px", "0 2px"))
        v, h = _px(cartao["padding"])
        (resp,) = _px(painel["padding"])
        self.assertEqual((v + 11, h + 2), (resp, resp), "o respiro do .panel no computador")
        celular = t.index("@media (max-width:640px){.alto-lista")
        v, h = _px(_regra(t, ".alto-lista", celular)["padding"])
        (resp,) = _px(_regra(t, ".panel", t.index("@media (max-width:640px){\n  .summary"))["padding"])
        self.assertEqual((v + 11, h + 2), (resp, resp), "o respiro do .panel no celular")
        self.assertEqual(_regra(t, ".alto-lista > :last-child:not(.fechado)"), {"padding-bottom": "11px"},
                         "aberto, as escolhas ficam dentro, com o mesmo respiro embaixo")
        self.assertNotIn("gap", cartao, "sem vão entre o Filtros e o Agrupar por")

    def test_o_cartao_some_com_o_agrupar_por(self):
        t = _ler()
        corpo = _funcao(t, "pintaAgrupar")
        self.assertIn("$('listaAlto').hidden = !ok", corpo, "sem o Agrupar por (selecionando, lista vazia), sem o cartão")
        lista = _funcao(t, "pintaLista")
        self.assertLess(lista.index("pintaAgrupar(itens)"), lista.index("if (!itens.length && jaComprados.length)"),
                        "com a lista vazia também (antes ficava o da última vez)")


if __name__ == "__main__":
    unittest.main()
