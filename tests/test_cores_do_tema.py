"""1.152.0: o verde, o amarelo e o vermelho dos avisos se leem nos dois temas: 4,5 de contraste no cartão, em cima da faixa da
própria cor (o limite de uma integração) e do fundo suave de cada um, pela conta das cores do painel.html. O verde do limite era um
só nos dois temas (3,4 no escuro e 4,2 no claro)."""
import os, re, unittest

CSS = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "economia", "pagina", "painel.html"), encoding="utf-8").read()


def rgb(c):
    return [int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]


def mistura(cor, fundo, p):
    return [x * p + y * (1 - p) for x, y in zip(cor, fundo)]


def razao(a, b):
    def luz(c):
        r, g, b = (x / 255 / 12.92 if x / 255 <= 0.03928 else ((x / 255 + 0.055) / 1.055) ** 2.4 for x in c)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    a, b = sorted((luz(a), luz(b)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def bloco(seletor):
    """O que está entre as chaves deste seletor."""
    i = CSS.index("\n" + seletor + "{") + len(seletor) + 2
    return CSS[i:CSS.index("}", i)]


def cores(texto):
    """As cores de um tema: o nome e o hexadecimal, também o de início de um var(--ha-…)."""
    return {n: rgb(h) for n, h in re.findall(r"--([a-z0-9-]+):\s*(?:var\([^,()]+,\s*)?(#[0-9a-fA-F]{6})", texto)}


class CoresDoTema(unittest.TestCase):
    def test_o_verde_o_amarelo_e_o_vermelho_se_leem(self):
        claro = cores(bloco(":root"))
        for tema, c in (("claro", claro), ("escuro", {**claro, **cores(bloco(':root[data-theme="dark"]'))}),
                        ("escuro do aparelho", {**claro, **cores(bloco('  :root:not([data-theme="light"])'))})):
            for nome in ("ok", "warn", "deal"):
                with self.subTest(tema=tema, cor=nome):
                    self.assertGreaterEqual(razao(c[nome], c["surface"]), 4.5, "no cartão")
                    self.assertGreaterEqual(razao(c[nome], mistura(c[nome], c["bg"], 0.11)), 4.5, "em cima da faixa da própria cor")
                    if nome + "-soft" in c:
                        self.assertGreaterEqual(razao(c[nome], c[nome + "-soft"]), 4.5, "no fundo suave")

    def test_a_faixa_do_limite_usa_as_cores_do_tema(self):
        for sel, cor in ((".api-cota", "ok"), (".api-cota.aviso", "warn"), (".api-cota.erro", "deal")):
            self.assertIn(f"--c:var(--{cor})", bloco(sel), sel)

    def test_o_que_o_css_usa_existe(self):
        """O verde e a letra do limite tinham nomes que só existem noutro app da família: a cor era a de reserva, e o número perdia o
        tamanho e o negrito. De fora vêm só as cores do Home Assistant; a do botão principal e a do Nova têm a de reserva de propósito."""
        tem = set(re.findall(r"(--[a-z0-9-]+)\s*:", CSS)) | set(re.findall(r"setProperty\('(--[a-z0-9-]+)'", CSS))
        self.assertEqual(sorted(x for x in set(re.findall(r"var\((--[a-z0-9-]+)", CSS)) - tem if not x.startswith("--ha-")), ["--acao", "--nova"])


if __name__ == "__main__":
    unittest.main()
