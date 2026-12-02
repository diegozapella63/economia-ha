#!/usr/bin/env python3
"""Cobertura da tela do EconomIA (os scripts de economia/app/www/index.html, a página montada do painel.html): linhas,
caminhos e funções, pelos testes visuais que desenham a tela no Chromium (tests/e2e/ec_*.py, pelo tests/e2e/run.sh). A
medida é a do tests/cobertura_tela.py (o V8 pelo CDP, igual em todos os apps em Python da família), ligada no
tests/e2e/base_e2e.py (os testes daqui usam a API assíncrona do Playwright).

Os scripts vêm todos dentro da página, no mesmo endereço: cada um é reconhecido pelo código (o do <head>, os arquivos
iguais aos dos outros apps que o tools/montar_pagina.py embute e o da página, o painel.html).

    python3 tools/cobertura_tela.py                   roda os testes visuais e mostra a tabela
    python3 tools/cobertura_tela.py ec_lista ec_mais  só esses
    python3 tools/cobertura_tela.py --linhas          e as linhas e os caminhos que nenhum teste percorre
    python3 tools/cobertura_tela.py --funcoes         e as funções que nenhum teste chama
    python3 tools/cobertura_tela.py --juntar PASTA    só junta o que os testes já mediram (COBERTURA_TELA=PASTA tests/e2e/run.sh)
    python3 tools/cobertura_tela.py --minimo 95       falha (código 1) se linhas, caminhos ou funções ficarem abaixo de 95%
    python3 tools/cobertura_tela.py --resumo ARQ      também escreve a tabela em Markdown no ARQ (no GitHub: $GITHUB_STEP_SUMMARY)

Os testes visuais usam portas fixas da família: nunca dois ao mesmo tempo (veja o tests/README.md).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGINA = os.path.join(RAIZ, "economia", "app", "www", "index.html")
PASTA_FONTE = os.path.join(RAIZ, "economia", "pagina")
sys.path.insert(0, os.path.join(RAIZ, "tools"))
from montar_pagina import IGUAIS  # noqa: E402 (os arquivos que a página embute)

CABECA = "painel <head>"
PAINEL = "painel.html"
# (nome, padrão do endereço, arquivo): o endereço é o que o juntar() vê depois do _separar() (um por script); o arquivo
# é a página montada, que tem o código de todos (o juntar() fica só com o que está nela, se ela mudou no meio)
ALVOS = [(CABECA, r"^/cabeca$", PAGINA)]
ALVOS += [(n, "^/" + re.escape(n) + "$", PAGINA) for n in IGUAIS]
ALVOS += [(PAINEL, r"^/painel$", PAGINA)]


def _norm(s):
    return s.replace("\r\n", "\n").strip()


def scripts_da_pagina():
    """{código do script (normalizado): endereço} dos <script> da página montada."""
    with open(PAGINA, encoding="utf-8", newline="") as f:
        html = f.read()
    with open(os.path.join(PASTA_FONTE, "painel.html"), encoding="utf-8") as f:
        fonte = f.read()
    # a ordem dos scripts na página montada: o do <head>, os arquivos iguais na ordem dos <script src> da fonte e o da
    # página (pela ordem, e não pelo código: um arquivo igual mudado e ainda não montado continua com o nome dele)
    ordem = ["/cabeca"] + ["/" + n for n in sorted(IGUAIS, key=lambda n: fonte.find('<script src="%s">' % n))] + ["/painel"]
    corpos = [m.group(2) for m in re.finditer(r"<script([^>]*)>(.*?)</script>", html, re.S) if "src=" not in m.group(1)
              and "application/json" not in m.group(1)]
    if len(corpos) != len(ordem):
        raise SystemExit("A página montada não tem os scripts esperados: rode python3 tools/montar_pagina.py")
    return {_norm(c): u for c, u in zip(corpos, ordem)}


def _separar(pasta):
    """Uma cópia da medida com cada script da página no endereço dele (os outros, como a página do Home Assistant de
    mentira do ec_tema_ha, ficam de fora)."""
    conhecidos = scripts_da_pagina()
    destino = tempfile.mkdtemp(prefix="cobertura-tela-sep-")
    os.makedirs(os.path.join(destino, "fontes"))
    qual = {}
    for arq in sorted(os.listdir(pasta)):
        if not arq.endswith(".json"):
            continue
        with open(os.path.join(pasta, arq), encoding="utf-8") as f:
            itens = json.load(f)
        saida = []
        for s in itens:
            h = s["fonte"]
            if h not in qual:
                with open(os.path.join(pasta, "fontes", h + ".js"), encoding="utf-8", newline="", errors="surrogatepass") as f:
                    qual[h] = conhecidos.get(_norm(f.read()))
                if qual[h]:
                    shutil.copy(os.path.join(pasta, "fontes", h + ".js"), os.path.join(destino, "fontes", h + ".js"))
            if qual[h]:
                saida.append(dict(s, url="http://pagina" + qual[h]))
        with open(os.path.join(destino, arq), "w", encoding="utf-8") as f:
            json.dump(saida, f)
    return destino


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("nomes", nargs="*", help="os scripts de tests/e2e (sem o .py); sem nenhum, todos")
    ap.add_argument("--linhas", action="store_true")
    ap.add_argument("--funcoes", action="store_true")
    ap.add_argument("--minimo", type=float, default=0)
    ap.add_argument("--juntar", default="")
    ap.add_argument("--resumo", default="")
    a = ap.parse_args()

    sys.path.insert(0, os.path.join(RAIZ, "tests"))
    falhou = False
    pasta = a.juntar
    if not pasta:
        pasta = tempfile.mkdtemp(prefix="cobertura-tela-")
        env = dict(os.environ, COBERTURA_TELA=pasta)
        r = subprocess.run(["bash", os.path.join("tests", "e2e", "run.sh"), *a.nomes], cwd=RAIZ, env=env)
        falhou = r.returncode != 0
    import cobertura_tela  # sem COBERTURA_TELA aqui (só nos testes), o ligar() não faz nada
    sep = _separar(pasta)
    menor = cobertura_tela.imprimir(cobertura_tela.juntar(sep, ALVOS), a.linhas, a.funcoes, a.resumo)
    shutil.rmtree(sep, ignore_errors=True)
    if not a.juntar:
        shutil.rmtree(pasta, ignore_errors=True)
    if falhou:
        print("Algum teste visual falhou (acima).")
        sys.exit(1)
    if menor < a.minimo:
        print(f"Cobertura da tela {menor:.1f}% abaixo do mínimo de {a.minimo:g}%.")
        sys.exit(1)


if __name__ == "__main__":
    main()
