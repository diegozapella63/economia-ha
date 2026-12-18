"""1.137.0 (o dono: "se eu clico em expandir, o scroll sobe e some o uso da ia, tendo que ir no scroll de novo, pq? parece um bug
geral nos apps"): o título do cartão que fecha fica no mesmo lugar da tela, também no fim da página. O sempular.js é o mesmo
do ResolvIA e do MemorIA (tools/iguais.py; o teste do arquivo inteiro fica no tests/sempular.test.mjs deles); aqui, que a
página o carrega e o chama no toque do título, e o caso do fim da página no Node."""
import json
import os
import re
import shutil
import subprocess
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGINA = os.path.join(RAIZ, "economia", "pagina")


def _ler(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


class SemPular(unittest.TestCase):
    def test_a_pagina_carrega_e_chama(self):
        t = _ler(PAGINA, "painel.html")
        self.assertEqual(t.count('<script src="sempular.js"></script>'), 1)
        self.assertLess(t.index('<script src="semcorte.js"></script>'), t.index('<script src="sempular.js"></script>'))
        corpo = re.search(r"function alternaDobra\(alvo\)\{(.*?)\n  \}", t, re.S).group(1)
        self.assertLess(corpo.index("window.semPular.segurar(alvo);"), corpo.index("aplicaDobras();"), "segura antes de fechar")
        self.assertLess(corpo.index("aplicaDobras();"), corpo.index("window.semPular.acertar();"), "e acerta depois")
        self.assertIn('"sempular.js"', _ler(RAIZ, "tools", "montar_pagina.py"), "o montar_pagina põe o arquivo dentro da página")
        self.assertIn("window.semPular", _ler(RAIZ, "economia", "app", "www", "index.html"))

    @unittest.skipUnless(shutil.which("node"), "sem o Node")
    def test_no_fim_da_pagina_a_folga_segura_o_titulo(self):
        js = "const vm = require('vm'); let agora = 0, raf = [];\n"
        js += """const pag = { conteudo: 2000, clientHeight: 900, _t: 1100, style: { paddingBottom: '', removeProperty() { this.paddingBottom = ''; } },
  get extra() { return this.style.paddingBottom ? parseFloat(this.style.paddingBottom) : 0; },
  get scrollHeight() { return this.conteudo + this.extra; }, get scrollTop() { return this._t; },
  set scrollTop(v) { this._t = Math.max(0, Math.min(v, this.scrollHeight - this.clientHeight)); } };
const win = { addEventListener() {}, removeEventListener() {} };
const ctx = { window: win, performance: { now: () => agora }, requestAnimationFrame: (f) => raf.push(f), queueMicrotask: (f) => f(),
  setTimeout: () => 0, clearTimeout() {}, getComputedStyle: () => ({ overflowY: 'visible', paddingBottom: '0px' }),
  document: { scrollingElement: pag, documentElement: pag, body: pag } };
ctx.window = Object.assign(win, ctx);
"""
        js += "vm.runInNewContext(require('fs').readFileSync(%s, 'utf8'), ctx);\n" % json.dumps(os.path.join(PAGINA, "sempular.js"))
        js += """const t = { isConnected: true, parentElement: pag, getBoundingClientRect: () => ({ top: 1500 - pag.scrollTop }) };
const sp = ctx.window.semPular, y0 = t.getBoundingClientRect().top;
sp.segurar(t); pag.conteudo -= 200; pag.scrollTop = pag._t; const caiu = t.getBoundingClientRect().top;
sp.acertar(); const y1 = t.getBoundingClientRect().top, folga = pag.style.paddingBottom;
agora = 2000; sp.solta(); pag.conteudo += 200; pag.scrollTop = 900; sp.acertar(); const fim = pag.style.paddingBottom;
console.log(JSON.stringify([y0, caiu, y1, folga, fim]));
"""
        p = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        y0, caiu, y1, folga, fim = json.loads(p.stdout.strip().splitlines()[-1])
        self.assertEqual((y0, caiu), (400, 600), "sem a folga, o título desceria 200 px")
        self.assertEqual((y1, folga), (400, "200px"), "com a folga embaixo, o título fica no lugar")
        self.assertEqual(fim, "200px", "solto no fim da página, a folga fica (some ao rolar para cima)")


if __name__ == "__main__":
    unittest.main()
