#!/usr/bin/env python3
"""A lista da Farmácia Popular (1.157.0, EC-N03): o PDF do Ministério da Saúde vira o economia/app/farmacia_popular.json.

  1. Baixe a lista mais nova (com o código de barras) da página do programa, a pasta do ano:
     https://www.gov.br/saude/pt-br/composicao/sectics/farmacia-popular
  2. python3 -I tools/farmacia_popular.py lista.pdf

Precisa do pdftotext (o poppler-utils no Linux; no Windows, vem com o Git). O PDF é uma tabela de três colunas: o produto, a
indicação e o código de barras. Só grava quando a tabela inteira foi entendida: cada código uma vez só, e tantas linhas quantos
códigos há no texto. O código com o dígito final errado (a de outubro de 2026 tem um) fica fora: a câmera nunca o leria. No fim,
diz o que entrou e o que saiu desde a lista de antes. Uma indicação nova para aqui com o nome dela: confira na página e ponha em
INDICACOES.

Só biblioteca padrão do Python."""
import json
import os
import re
import subprocess
import sys

SAIDA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "economia", "app", "farmacia_popular.json")
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
# como está no PDF e como fica na tela; a mais comprida primeiro (DIABETES é o começo de outra)
INDICACOES = {"DIABETES MELLITUS + DOENÇA CARDIOVASCULAR": "diabetes mellitus com doença cardiovascular", "DOENÇA DE PARKINSON": "doença de Parkinson",
              "ANTICONCEPÇÃO": "anticoncepção", "OSTEOPOROSE": "osteoporose", "DISLIPIDEMIA": "dislipidemia", "HIPERTENSÃO": "hipertensão",
              "DIABETES": "diabetes", "GLAUCOMA": "glaucoma", "RINITE": "rinite", "ASMA": "asma"}
FORA = re.compile(r"Página \d+ de \d+|Lista de Medicamentos|PRODUTO( INDICAÇÃO)?|INDICAÇÃO|CÓDIGO DE( BARRAS)?|BARRAS|.*Atualizada em.*")


class ListaErrada(Exception):
    pass


def ean_certo(c):
    s = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(c[:12]))
    return len(c) == 13 and (10 - s % 10) % 10 == int(c[12])


def nome_da_tela(n):
    """«LOSARTANA POTÁSSICA 50MG» vira «Losartana potássica 50 mg»."""
    n = re.sub(r"(\d)\s*(mg|mcg|ui)\b", r"\1 \2", " ".join(n.lower().split())).replace(" ui/ml", " UI/ml").replace(" - ", ", ")
    return n[:1].upper() + n[1:]


def le_texto(t):
    """O texto do pdftotext vira {mes, atualizada, remedios}. ListaErrada quando algo não foi entendido."""
    rodape = re.search(r"(?i)\b(" + "|".join(MESES) + r")\b[^\n]{0,20}?(20\d\d) Atualizada em (\d\d)/(\d\d)/(20\d\d)", t)
    if not rodape:
        raise ListaErrada("Não achei o mês no pé da página (Outubro - 2026 Atualizada em 16/10/2026).")
    mes, ano, dd, mm, aa = rodape.groups()
    linhas, resto = [], []
    for linha in t.replace("\f", "\n").splitlines():
        linha = " ".join(linha.split())
        if not linha or FORA.fullmatch(linha):
            continue
        resto.append(linha)
        junto = " ".join(resto)
        m = re.fullmatch(r"(.+?) (\d{8,14})", junto)
        if not m:
            continue
        ind = next((i for i in INDICACOES if m.group(1).endswith(" " + i)), None)
        if not ind:
            raise ListaErrada(f"Não conheço a indicação desta linha: {junto[:160]}")
        if any(f" {i} " in m.group(1)[:-len(ind)] for i in INDICACOES):  # o código da linha de cima não veio, e as duas se juntaram
            raise ListaErrada(f"Duas linhas juntas, a primeira sem código: {junto[:160]}")
        linhas.append((nome_da_tela(m.group(1)[:-len(ind)]), INDICACOES[ind], m.group(2)))
        resto = []
    codigos = [c for _, _, c in linhas]
    if resto:
        raise ListaErrada(f"Sobrou texto sem código: {' '.join(resto)[:160]}")
    if len(set(codigos)) != len(codigos):
        raise ListaErrada("Há um código de barras repetido.")
    if len(codigos) != len(re.findall(r"(?<!\d)\d{13}(?!\d)", t)) or not codigos:
        raise ListaErrada("Nem todos os códigos do texto entraram na tabela.")
    por = {}
    for nome, para, c in linhas:
        if ean_certo(c):
            por.setdefault((nome, para), []).append(c)
    return {"mes": f"{ano}-{MESES.index(mes.lower()) + 1:02d}", "atualizada": f"{aa}-{mm}-{dd}", "errados": [c for c in codigos if not ean_certo(c)],
            "remedios": [{"nome": n, "para": p, "codigos": sorted(cs)} for (n, p), cs in sorted(por.items())]}


def grava(d, saida):
    """Um remédio por linha: a mudança de um mês para o outro aparece no git."""
    corpo = ",\n".join("  " + json.dumps(r, ensure_ascii=False) for r in d["remedios"])
    with open(saida, "w", encoding="utf-8", newline="\n") as f:
        f.write(f'{{"mes": "{d["mes"]}", "atualizada": "{d["atualizada"]}", "remedios": [\n{corpo}\n]}}\n')


def codigos_de(d):
    return {c for r in d["remedios"] for c in r["codigos"]}


def main(args):
    if len(args) not in (1, 2):
        print(__doc__)
        return 2
    saida = args[1] if len(args) == 2 else SAIDA
    r = subprocess.run(["pdftotext", "-raw", "-enc", "UTF-8", args[0], "-"], capture_output=True, check=True)
    try:
        novo = le_texto(r.stdout.decode("utf-8"))
    except ListaErrada as e:
        print(f"Nada mudou. {e}")
        return 1
    antes = set()
    if os.path.exists(saida):
        with open(saida, encoding="utf-8") as f:
            antes = codigos_de(json.load(f))
    grava(novo, saida)
    agora = codigos_de(novo)
    if novo["errados"]:
        print(f"Fora, com o dígito errado na lista oficial: {', '.join(novo['errados'])}")
    print(f"Lista de {novo['mes']}: {len(novo['remedios'])} remédios, {len(agora)} códigos ({len(agora - antes)} novos, {len(antes - agora)} saíram).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
