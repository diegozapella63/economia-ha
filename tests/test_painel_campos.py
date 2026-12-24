"""1.77.0, três padrões da família (o PADROES.md), conferidos no código da página (economia/pagina/painel.html):

- «Toda busca igual» (o dono: "o buscar deve ser aquele com fundo mais cinza, isso vale para todos os apps"; "o padrão pode
  ser sempre procurar, não precisa ser procurar XXXXX"): dentro de todo campo de busca, só «Procurar»; a das ofertas e a
  das lojas com a lupa dentro, os cantos e a altura do Procurar das Configurações.
- «Campo obrigatório» (o dono: "campos obrigatórios deve ter talvez uma borda diferente"; "o foco deve ir para o campo
  obrigatório quando rodado em desktop, no celular nunca ir para o campo automático"): o item da Minha lista, o nome de uma
  lista, o item e o A cada da Reposição e o nome do item pelo código.
- O Tab não para no X da janela e da Conversa nem na lixeira de uma linha (a Memória da IA, a Reposição, o Histórico).
"""
import json
import os
import re
import shutil
import subprocess
import unittest

PAINEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "economia", "pagina", "painel.html")


def _ler():
    with open(PAINEL, encoding="utf-8") as f:
        return f.read()


TEXTO = _ler()


class Busca(unittest.TestCase):
    def test_so_procurar_dentro(self):
        buscas = re.findall(r'<input[^>]*type="search"[^>]*>', TEXTO)
        self.assertGreaterEqual(len(buscas), 4)
        for b in buscas:
            with self.subTest(b=b[:80]):
                self.assertIn('placeholder="Procurar"', b)
                self.assertRegex(b, r'aria-label="Procurar [^"]+"')
        self.assertNotRegex(TEXTO, r'placeholder="(Buscar|Filtrar|Procurar [^"]+)"')

    def test_a_lupa_e_os_cantos_do_procurar(self):
        for i in ("ofBusca", "lojaBusca"):
            with self.subTest(i=i):
                self.assertRegex(TEXTO, r'<div class="busca-lupa"[^>]*><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input class="field" type="search" id="%s"' % i)
        self.assertIn(".busca-lupa>input.field{display:block;width:100%;box-sizing:border-box;min-height:50px;border-radius:12px;padding-left:42px;font-size:16px}", TEXTO)
        # o mesmo canto e a mesma altura do Procurar das Configurações
        self.assertIn(".busca-rapida input.field{flex:1;min-height:50px;border-radius:12px;padding-left:42px", TEXTO)

    def test_1_106_o_fundo_cinza_de_toda_busca(self):
        # 1.106.0 (o dono: "tem diferença, o procurar, parece que os filtros"): o .field tem o fundo da página (var(--bg)), e a
        # busca ficava igual a uma caixa de seleção; toda busca (a lupa e a busca rápida) com o cinza dos outros apps
        regra = ".busca-lupa>input.field,.busca-rapida input.field{background:color-mix(in srgb,var(--surface) 95%,var(--ink))}"
        self.assertIn(regra, TEXTO)
        self.assertGreater(TEXTO.index(regra), TEXTO.index(".busca-lupa>input.field{display:block"))
        self.assertIn(".field{font:inherit;line-height:1.4;color:var(--ink);background:var(--bg);", TEXTO)
        # 1.136.2 (a skill padroes-tela, Campo): borda 1.5 px na cor forte, cantos 12, 12px 14px por dentro
        self.assertIn("border:1.5px solid color-mix(in srgb,var(--surface) 81%,var(--ink));border-radius:var(--r-ctl);padding:12px 14px;", TEXTO)


class Reposicao1106(unittest.TestCase):
    def test_as_linhas_como_as_outras_listas(self):
        # 1.106.0 (o dono: "acho que a tela tá fora dos padrões, tá estranho, compara com os outros"): 10 px e 14 px, como os postos
        self.assertIn(".rep-lista .hist-row{padding:10px 0}", TEXTO)
        self.assertIn(".rep-lista .hist-add small{font-size:14px}", TEXTO)
        self.assertIn(".comb-postos li{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:10px 0;", TEXTO)
        self.assertIn(".comb-p > span{font-size:14px;", TEXTO)


class Obrigatorio(unittest.TestCase):
    def test_os_campos_com_aria_required(self):
        for i in ("novoItem", "listaNome", "repNome", "repCada", "codNome"):
            with self.subTest(i=i):
                m = re.search(r'<input[^>]*id="%s"[^>]*>' % i, TEXTO)
                self.assertIsNotNone(m)
                self.assertIn('aria-required="true"', m.group(0))
        for r in ("recusar($('novoItem')); return; }", "if (!nome){ recusar($('listaNome')); return; }", "recusar($('repNome')); return; }",
                  "recusar($('repCada')); return; }", "recusar($('codNome')); return; }"):
            self.assertIn(r, TEXTO)

    def test_a_borda_na_cor_do_app_e_a_vermelha(self):
        self.assertIn('.field[aria-required="true"]{border-color:color-mix(in srgb,var(--accent) 55%,var(--line))}', TEXTO)
        self.assertIn('.field[aria-invalid="true"],.field[aria-invalid="true"]:focus{border-color:var(--deal)}', TEXTO)
        self.assertLess(TEXTO.index('.field[aria-required="true"]{'), TEXTO.index('.field[aria-invalid="true"],'))

    @unittest.skipUnless(shutil.which("node"), "sem o Node")
    def test_recusar_o_foco_so_no_computador(self):
        m = re.search(r"^  function recusar\(.*?^  \}", TEXTO, re.M | re.S)
        self.assertIsNotNone(m)
        js = m.group(0) + """
const campo = (top, bottom) => { const feito = [], attrs = {}, ouv = {}; return { feito, attrs, ouv, setAttribute: (k, v) => (attrs[k] = v), removeAttribute: (k) => delete attrs[k], addEventListener: (n, f) => (ouv[n] = f), focus: (o) => feito.push(['foco', o]), scrollIntoView: (o) => feito.push(['rolou', o]), getBoundingClientRect: () => ({ top, bottom }) }; };
const win = (fino) => ({ innerHeight: 800, matchMedia: (q) => ({ matches: q === '(hover: hover) and (pointer: fine)' && fino }) });
const pc = campo(100, 150), cel = campo(100, 150), fora = campo(-40, -5);
const r = [recusar(pc, win(true)), recusar(cel, win(false)), recusar(fora, win(false))];
const antes = pc.attrs['aria-invalid']; pc.ouv.input();
console.log(JSON.stringify({ r, pc: pc.feito, cel: cel.feito, fora: fora.feito, antes, depois: pc.attrs['aria-invalid'] || null }));
"""
        p = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        o = json.loads(p.stdout.strip().splitlines()[-1])
        self.assertEqual(o["r"], ["foco", "", "rolou"])
        self.assertEqual(o["pc"], [["foco", {"preventScroll": True}], ["rolou", {"block": "center"}]])
        self.assertEqual(o["cel"], [], "no celular, à vista: nem o foco")
        self.assertEqual(o["fora"], [["rolou", {"block": "center"}]], "fora da tela: só a rolagem")
        self.assertEqual((o["antes"], o["depois"]), ("true", None), "escrever tira o vermelho")


class Tab(unittest.TestCase):
    def test_fora_do_tab(self):
        for b in ('id="jnX" tabindex="-1" aria-label="Fechar"', 'id="chatFechar" tabindex="-1" aria-label="Fechar a conversa"',
                  'class="ghost mem-del" data-mem="\' + esc(x.id) + \'" tabindex="-1"', 'data-hist-rm="\' + i + \'" tabindex="-1"'):
            self.assertIn(b, TEXTO)

    @unittest.skipUnless(shutil.which("node"), "sem o Node")
    def test_o_abrir_tudo_e_o_fechar_tudo(self):
        dobrar = os.path.join(os.path.dirname(PAINEL), "dobrartudo.js")
        js = "const vm = require('vm'); const ctx = { window: { requestAnimationFrame: (f) => f() } };\n"
        js += "vm.runInNewContext(require('fs').readFileSync(%s, 'utf8'), ctx);\n" % json.dumps(dobrar)
        js += """const attrs = {};
const b = { classList: { contains: () => false }, hidden: true, title: '', innerHTML: '', getAttribute: (k) => (k in attrs ? attrs[k] : null), setAttribute: (k, v) => (attrs[k] = String(v)), hasAttribute: (k) => k in attrs };
const h = { getAttribute: () => 'true', hasAttribute: () => true, getClientRects: () => [1] };
ctx.window.dobrarTudo.rotular({ querySelectorAll: (sel) => (sel === '.dobrar-tudo' ? [b] : [h, h]) });
console.log(JSON.stringify({ tab: attrs.tabindex }));
"""
        p = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(json.loads(p.stdout.strip().splitlines()[-1]), {"tab": "-1"})


if __name__ == "__main__":
    unittest.main()
