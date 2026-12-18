"""Dois padrões da família (PADROES.md) conferidos no código da página (economia/pagina/painel.html), sem navegador; o que
só se vê desenhado fica nos visuais (tests/e2e/ec_agrupar.py e ec_desktop.py).

1.74.0 (o dono: "se as opções aparecem na barra lateral na tela, não faz sentido aparecer no mais, ajustar isto em todos
os apps"): no computador, o Mais não repete as telas da barra lateral. Aqui a barra tem o Agora, o Roteiro, as Ofertas e
o Mais, e o Mais tem Lojas, Reposição, Combustíveis, Configurações e Sobre: nada se repete, e o Mais fica igual no celular e no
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
        self.assertEqual(chaves, ["lojas", "reposicao", "combustivel", "graficos", "relatorio", "config", "sobre"], "as linhas do Mais")  # 1.112.0
        self.assertEqual(nomes[-2:], ["Configurações", "Sobre"], "Configurações e Sobre por último")
        lado = _funcao(t, "pintaLado")
        self.assertIn("side-link", lado, "achou a barra lateral")
        telas = re.findall(r"link\('([a-z]+)'", lado)
        # 1.134.0 (o dono: "e cade no economia o reposição direto no menu da direita na tela grande?"): a Reposição na barra,
        # antes do Mais
        # 1.135.0 (o dono: "gráficos e relatório deve aparecer no menu da esquerda"): os Gráficos e o Relatório também
        self.assertEqual(telas, ["lista", "roteiro", "ofertas", "reposicao", "graficos", "relatorio", "mais"], "as telas da barra lateral")
        titulos = dict(re.findall(r"(\w+):'([^']+)'", re.search(r"var TITULOS = \{([^}]*)\}", t).group(1)))
        na_barra = {titulos[k] for k in telas if k in titulos} | {"Buscar ofertas"}
        msg = ("no computador, uma tela do Mais que está na barra lateral sai do Mais (PADROES.md, Navegação › Mais): "
               "esconda a linha dela a partir de 1000 px")
        do_mais = [k for k in telas if k in chaves]
        self.assertEqual(do_mais, ["reposicao", "graficos", "relatorio"], "da barra, as telas do Mais: Reposição, Gráficos e Relatório")
        esconde = re.search(r"@media \(min-width:1000px\)\{(#maisMenu li:has\(> #menu-[a-z]+\)(?:,#maisMenu li:has\(> #menu-[a-z]+\))*)\{display:none\}\}", t)
        self.assertTrue(esconde, msg)
        self.assertEqual(re.findall(r"#menu-([a-z]+)", esconde.group(1)), do_mais, msg)
        self.assertFalse(set(nomes) & na_barra, msg)
        clique = re.search(r"\$\('lado'\)\.addEventListener\('click'.*?\n  \}\);", t, re.S).group(0)
        self.assertIn("if (LADO_MAIS.indexOf(b.dataset.lado) >= 0){ abrirMais(b.dataset.lado); return; }", clique, msg + " (a barra lateral abre as telas do Mais que estão nela)")
        self.assertEqual(re.findall(r"'([a-z]+)'", re.search(r"var LADO_MAIS = \[([^\]]*)\]", t).group(1)), do_mais)


class AltoDaLista(unittest.TestCase):
    def test_o_agrupar_por_num_cartao_com_a_cara_dos_cartoes(self):
        t = _ler()
        self.assertIn('<div class="alto-lista" id="listaAlto" hidden><div class="agrupar" id="listaAgrupar" hidden></div><div class="agrupar" id="visLista" hidden></div></div>', t,
                      "o Agrupar por e o Ver como do Agora dentro do cartão do alto da lista")
        self.assertEqual(t.count('class="agrupar"'), t.count('<div class="alto-lista"') + t.count('<div class="panel alto-lista"') + 1,
                         "todo Agrupar por / Ver como num cartão")
        # 1.98.0 (o dono: "o procurar deve ficar no topo, com opção de abrir e fechar tudo"): o Agrupar por da Reposição
        # 1.108.0 (o dono: "Filtro está com altura muito alta fora do padrão"): o da Reposição sem o .panel, como o do ResolvIA
        self.assertIn('<div class="alto-lista" id="repAlto"><div class="agrupar" id="repAgrupar"></div></div>', t)
        painel, cartao = _regra(t, ".panel"), _regra(t, ".alto-lista")
        for k in ("background", "border", "border-radius"):
            self.assertEqual(cartao.get(k), painel.get(k), f"o {k} dos cartões do app")
        # o respiro de dentro: o do .panel, contado até o ícone de 18 px da linha de 40 px (11 px acima e 2 px ao lado)
        linha = _regra(t, ".agrupar-l")
        self.assertEqual((linha["min-height"], linha["padding"]), ("40px", "0 2px"))
        v, h = _px(cartao["padding"])
        (resp,) = _px(painel["padding"])
        self.assertEqual((v + 11, h + 2), (resp, resp), "o respiro do .panel no computador")
        # 1.136.2 (a skill padroes-tela, Cartão: 18 px dos lados): no celular, o .panel tem os 18 px do computador (saiu o
        # .panel{padding:15px} do @media (max-width:640px)); o .alto-lista fica com os 4 px de cima e de baixo (50 px fechado,
        # o pedido da 1.108.0) e os lados do .panel
        self.assertNotIn("  .panel{padding:15px}", t)
        v, h = _px(_regra(t, ".alto-lista", t.index("@media (max-width:640px){.alto-lista"))["padding"])
        self.assertEqual((v, h + 2), (4, resp), "o respiro do .panel nos lados, no celular")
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



class TestResumoComIcones196(unittest.TestCase):
    """1.96.0 (o dono: "faltou uns icones nesses cards de resumo, de todos os apps"; o PADROES.md, «Os números do resumo»):
    o Melhor cupom agora e o Destaque para você com o ícone num quadrado de 30 px e o nome em cima, o número embaixo."""

    def test_cada_quadro_do_resumo_com_o_icone(self):
        t = _ler()
        resumo = re.search(r'<section class="panel of-resumo" id="resumo"[^>]*>.*?<div class="summary">(.*?)\n      </div>', t, re.S).group(1)
        quadros = re.findall(r'<(?:div|button)[^>]*class="fact[^"]*"[^>]*>(<span class="fact-ic" aria-hidden="true"><svg viewBox="0 0 24 24">.*?</svg></span>)?<span class="k">([^<]+)', resumo)
        self.assertEqual([(bool(ic), nome) for ic, nome in quadros], [(True, "Melhor cupom agora"), (True, "Destaque para você")])
        fact = _regra(t, ".fact", t.index("\n.fact{"))
        self.assertEqual((fact["display"], fact["grid-template-columns"]), ("grid", "30px minmax(0,1fr)"), "o ícone e o nome lado a lado")
        self.assertEqual(_regra(t, ".fact .v,.fact .s")["grid-column"], "1/-1", "o número e a linha de baixo na largura toda")
        ic = _regra(t, ".fact-ic")
        self.assertEqual((ic["width"], ic["height"], ic["background"]), ("30px", "30px", "var(--accent-soft)"))
        self.assertEqual(_regra(t, ".fact .k")["font-size"], "14px", "o nome como nos outros apps")


class TestJanelasLargas196(unittest.TestCase):
    """1.96.0 (o dono: "acho que em telas maiores essas telas de adicionar de todos os apps poderiam ter largura pelo menos o
    dobro maior… isso vale para TODOS os APPS"; o PADROES.md, «Janelas largas»): o Novo item, a reposição e o Desconto fixo
    até 1280 px no computador; os Backups e as Versões com os 560 px."""

    def test_so_as_de_adicionar_e_editar_ficam_largas(self):
        t = _ler()
        abre = _funcao(t, "abreJanela")
        self.assertIn("function abreJanela(tit, icDe, html, aoClicar, larga){", abre)
        self.assertIn("document.querySelector('#janela .janela').classList.toggle('larga', !!larga);", abre)
        self.assertIn("abreJanela('Novo item', 'h-lista', '', null, true);", t)
        self.assertIn("abreJanela(r ? 'Editar reposição' : 'Nova reposição', 'menu-reposicao', '', null, true);", t)
        desc = t[t.index("abreJanela('Desconto fixo'"):]
        self.assertIn("}, true);", desc[:desc.index("JN.foto = fotoJn();")])
        for tit in ("Backups", "Versões anteriores"):
            for m in re.finditer(r"abreJanela\('" + tit + r"'[^\n]*", t):
                self.assertNotIn(", true)", m.group(0), tit + " fica estreita")

    def test_a_regra_so_no_computador(self):
        t = _ler()
        i = t.index(".janela.larga{")
        self.assertEqual(t.rindex("@media", 0, i), t.rindex("@media (min-width:1000px){", 0, i))
        self.assertEqual(_regra(t, ".janela.larga")["width"], "min(1280px,calc(100vw - var(--side-w) - 48px))")


if __name__ == "__main__":
    unittest.main()
