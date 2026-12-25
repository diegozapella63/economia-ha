"""1.112.0 (o dono: «Gostei de todas as sugestões, faça todas»; «Pode seguir em todas»): os Gráficos e o Relatório do
EconomIA. Cada gráfico diz se a notícia é boa ou ruim, numa frase, e leva a uma ação: o que você pagou acima do menor preço
achado, a Reposição real × a planejada, o gasto por mês e por loja, a economia de verdade e o preço do combustível.

Tudo sai daqui: a tela (`/api/graficos`, o SVG pronto), o PDF (`gerar_pdf`, com o pdf.py) e a ferramenta `indicadores` do
CorrerIA. As funções recebem o que o server.py leu de /data (nada é lido aqui) e o dia de hoje; os desenhos são listas de
formas na largura do cartão ou da folha (o modelo do GerencIA): `svg` as escreve para a página e `no_pdf`, para o PDF."""
import html
import math
import unicodedata
from datetime import date, timedelta

import pdf

MESES = 12
MESES_CURTOS = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
MESES_LONGOS = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro",
                "dezembro")
DIAS_PERTO = 7  # o preço das lojas vale para uma compra de até 7 dias depois
MESMO_TAMANHO = (0.6, 1.6)  # pago ÷ menor fora disso: outro tamanho, ou mais de uma unidade (não se compara)
NO_MENOR = 1.02  # até 2% acima do menor ainda é o menor
REPOR_ANTES, REPOR_DEPOIS = 0.75, 1.33  # o real ÷ o planejado
REPOR_MAX = 8
UN_DIAS = {"dia": 1, "semana": 7, "mes": 30.44}
GASTO_RUIM, GASTO_BOM = 15, -10  # % contra a média dos 3 meses antes
COMB_PRODUTOS = (("gasolina", "Gasolina", "traco"), ("etanol", "Etanol", "etanol"))
ETANOL_VALE = 0.70  # o etanol compensa até 70% do preço da gasolina


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(s.split())


def num(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if v == v and abs(v) != float("inf") else None


def fmt_num(x, casas=2):
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def brl(x, casas=2):
    """1.144.0 (a revisão final: o «R$» ficava sozinho no fim da linha): com o espaço que não quebra."""
    return ("−" if x < 0 else "") + "R$\u00a0" + fmt_num(abs(x), casas)


def compacto(v):
    a = abs(v)
    t = (fmt_num(a / 1000, 1 if a % 1000 else 0) + " mil").replace(",0 mil", " mil") if a >= 1000 else fmt_num(a, 0)
    return ("−" if v < 0 else "") + t


def no_eixo(v):
    """1.144.0 (a revisão final: com o maior valor em 7, as linhas eram 0, 2,5, 5 e 7,5 e os números ao lado, 0, 2, 5 e 8): o número
    ao lado da linha é o valor dela, com as casas que ele tem."""
    a, mil = (abs(v) / 1000, " mil") if abs(v) >= 1000 else (abs(v), "")
    casas = next((c for c in (0, 1) if abs(a - round(a, c)) < 1e-6), 2)
    return ("−" if v < 0 else "") + fmt_num(a, casas) + mil


def curto(v):
    """O valor em cima da barra: com centavos abaixo de R$ 10, inteiro até mil, e «1,2 mil» depois."""
    a = abs(v)
    return ("−" if v < 0 else "") + (fmt_num(a, 2) if a < 10 else fmt_num(a, 0) if a < 1000 else compacto(a))


def _mes(iso):
    return iso[:7]


def meses_ate(hoje, n=MESES):
    """Os n meses que terminam no de hoje, em ordem: ["2026-01", ..., "2026-12"]."""
    a, m = int(hoje[:4]), int(hoje[5:7])
    out = []
    for _ in range(n):
        out.append(f"{a:04d}-{m:02d}")
        a, m = (a - 1, 12) if m == 1 else (a, m - 1)
    return out[::-1]


def rot_mes(mes):
    return MESES_CURTOS[int(mes[5:7]) - 1]


def nome_mes(mes):
    return MESES_LONGOS[int(mes[5:7]) - 1]


def _data_ok(d):
    try:
        date.fromisoformat(str(d))
        return len(str(d)) == 10
    except ValueError:
        return False


def _menos(hoje, dias):
    return (date.fromisoformat(hoje) - timedelta(days=dias)).isoformat()


def _juntar(nomes):
    nomes = list(nomes)
    return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]


# ---------------------------------------------------------------- os dados de cada gráfico

TIPOS_GASTO = ("mercado", "farmacia", "petshop")


def gasto(gastos, hoje, tipo_da_loja=None):
    """O gasto por mês e por loja, do registro de gastos (`/data/gastos.json`): {dias: {AAAA-MM-DD: [{loja, total, fonte,
    produto?}]}}. No mesmo dia e loja, a nota lida vale pelo todo e os itens dela não somam de novo (fonte «nota» × «item»).
    1.115.0: tipo_da_loja(nome) → «mercado», «farmacia», «petshop» ou None; cada mês ganha `tipos` com o gasto de cada tipo
    (a loja sem tipo fica só no total)."""
    meses = meses_ate(hoje)
    por_mes = {m: {} for m in meses}
    por_tipo = {m: {} for m in meses}
    dias = set()
    for d, es in ((gastos or {}).get("dias") or {}).items():
        if not _data_ok(d) or _mes(d) not in por_mes or not isinstance(es, list):
            continue
        grupos = {}
        for e in es:
            t = num(e.get("total")) if isinstance(e, dict) else None
            if t and t > 0:
                g = grupos.setdefault(norm(e.get("loja")), {"nome": " ".join(str(e.get("loja") or "").split()), "nota": 0.0, "item": 0.0})
                g["nota" if e.get("fonte") == "nota" else "item"] += t
        for k, g in grupos.items():
            v = g["nota"] or g["item"]
            por_mes[_mes(d)][g["nome"] if k else ""] = por_mes[_mes(d)].get(g["nome"] if k else "", 0) + v
            t = tipo_da_loja(g["nome"]) if tipo_da_loja and k else None
            if t in TIPOS_GASTO:
                por_tipo[_mes(d)][t] = por_tipo[_mes(d)].get(t, 0) + v
            dias.add(d)
    soma = {}
    for m in meses:
        for loja, v in por_mes[m].items():
            if loja:
                soma[loja] = soma.get(loja, 0) + v
    lojas = [x for x, _ in sorted(soma.items(), key=lambda kv: (-kv[1], norm(kv[0])))[:3]]
    linhas = []
    for m in meses:
        pl = {x: round(por_mes[m].get(x, 0), 2) for x in lojas}
        outras = round(sum(v for x, v in por_mes[m].items() if x not in lojas), 2)
        linhas.append({"mes": m, "total": round(sum(por_mes[m].values()), 2), "lojas": pl, "outras": outras,
                       "tipos": {t: round(v, 2) for t, v in por_tipo[m].items() if v}})
    ref, antes = linhas[-2], [x["total"] for x in linhas[-5:-2] if x["total"] > 0]
    media = round(sum(antes) / len(antes), 2) if antes else None
    pct = round((ref["total"] / media - 1) * 100) if media and ref["total"] > 0 else None
    sinal = "neutro" if pct is None else "ruim" if pct > GASTO_RUIM else "bom" if pct < GASTO_BOM else "neutro"
    return {"meses": linhas, "lojas": lojas, "dias": len(dias), "atual": linhas[-1]["total"], "ref": ref, "media": media, "pct": pct,
            "sinal": sinal}


def texto_gasto(g):
    atual = g["meses"][-1]
    if g["pct"] is not None:
        r = g["ref"]
        rel = f"{abs(g['pct'])}% {'acima' if g['pct'] > 0 else 'abaixo'} da média dos meses antes" if g["pct"] else "na média dos meses antes"
        return f"Em {nome_mes(r['mes'])}, {brl(r['total'], 0)}: {rel}" + (f". Neste mês, {brl(atual['total'], 0)} até agora" if atual["total"] else "")
    return f"Neste mês, {brl(atual['total'], 0)} até agora" if atual["total"] else "Nenhum gasto anotado neste mês"


def comparacoes(pagos, precos_dia):
    """O que você pagou × o preço das lojas: para cada preço pago (`/data/pagos.json`: {item: [[data, preço, loja]]}), o
    menor (e a média, quando há) do histórico de preços (`/data/precos_dia.json`) no dia ou até 7 dias antes. Só o do mesmo
    tamanho: o pago entre 0,6 e 1,6 vezes o menor (os preços das lojas já são do mesmo tamanho, sem os à parte)."""
    out = []
    for k, ls in (pagos or {}).items():
        h = (precos_dia or {}).get(k)
        dias = h.get("dias") if isinstance(h, dict) and isinstance(h.get("dias"), dict) else {}
        if not dias or not isinstance(ls, list):
            continue
        ordem = sorted(d for d in dias if _data_ok(d))
        for x in ls:
            if not (isinstance(x, list) and len(x) >= 2 and _data_ok(x[0]) and num(x[1])):
                continue
            d, pago = x[0], num(x[1])
            perto = [dd for dd in ordem if _menos(d, DIAS_PERTO) <= dd <= d]
            v = dias[perto[-1]] if perto else None
            menor = num(v[0]) if isinstance(v, list) and v else None
            if not menor or not MESMO_TAMANHO[0] <= pago / menor <= MESMO_TAMANHO[1]:
                continue
            media = num(v[2]) if len(v) > 2 else None
            out.append({"data": d, "mes": _mes(d), "item": (h.get("nome") or k), "pago": pago, "menor": menor,
                        "media": media if media and media >= menor else None, "loja": str(x[2]) if len(x) > 2 else ""})
    return sorted(out, key=lambda c: (c["data"], norm(c["item"])))


def pago_acima(comps, hoje):
    meses = meses_ate(hoje)
    linhas = []
    for m in meses:
        cs = [c for c in comps if c["mes"] == m]
        linhas.append({"mes": m, "n": len(cs), "no_menor": sum(1 for c in cs if c["pago"] <= c["menor"] * NO_MENOR + 0.005),
                       "acima": round(sum(max(0.0, c["pago"] - c["menor"]) for c in cs if c["pago"] > c["menor"] * NO_MENOR + 0.005), 2)})
    rec = [c for c in comps if c["data"] > _menos(hoje, 90)]
    n, no_menor = len(rec), sum(1 for c in rec if c["pago"] <= c["menor"] * NO_MENOR + 0.005)
    acima = round(sum(c["pago"] - c["menor"] for c in rec if c["pago"] > c["menor"] * NO_MENOR + 0.005), 2)
    pct = round(no_menor / n * 100) if n else None
    caros = {}
    for c in rec:
        if c["pago"] > c["menor"] * NO_MENOR + 0.005:
            caros[c["item"]] = caros.get(c["item"], 0) + c["pago"] - c["menor"]
    sinal = "neutro" if n < 2 else "bom" if pct >= 70 else "ruim" if pct < 50 else "neutro"
    return {"meses": linhas, "n": n, "no_menor": no_menor, "acima": acima, "pct": pct, "sinal": sinal,
            "caros": [x for x, _ in sorted(caros.items(), key=lambda kv: -kv[1])[:2]], "total": len(comps)}


def texto_pago(p):
    if not p["n"]:
        return "Nenhuma compra com o preço pago nos últimos 3 meses"
    base = f"Nos últimos 3 meses, {p['no_menor']} de {p['n']} {'compra saiu' if p['n'] == 1 else 'compras saíram'} no menor preço achado"
    if p["acima"] > 0:
        base += f"; nas outras, você pagou {brl(p['acima'])} a mais"
        if p["caros"] and p["sinal"] != "bom":
            base += f" (mais em {_juntar(p['caros'])})"
    return base


def economia(comps, hoje):
    """A economia de verdade: a média das lojas (do mesmo tamanho) menos o que você pagou, em cada compra com o preço pago."""
    meses = meses_ate(hoje)
    cs = [c for c in comps if c["media"]]
    linhas = [{"mes": m, "valor": round(sum(c["media"] - c["pago"] for c in cs if c["mes"] == m), 2),
               "n": sum(1 for c in cs if c["mes"] == m)} for m in meses]
    rec = [c for c in cs if c["data"] > _menos(hoje, 90)]
    v90 = round(sum(c["media"] - c["pago"] for c in rec), 2)
    total = round(sum(x["valor"] for x in linhas), 2)
    sinal = "neutro" if len(rec) < 2 else "bom" if v90 > 0 else "ruim" if v90 < 0 else "neutro"
    return {"meses": linhas, "n": len(cs), "n90": len(rec), "v90": v90, "total": total, "sinal": sinal}


def texto_economia(e):
    if not e["n90"]:
        return "Nenhuma compra com o preço pago e a média das lojas nos últimos 3 meses"
    if e["v90"] >= 0:
        return f"Nos últimos 3 meses, você economizou {brl(e['v90'])} comprando abaixo da média das lojas" + (
            f"; em 12 meses, {brl(e['total'])}" if e["total"] > e["v90"] else "")
    return f"Nos últimos 3 meses, você pagou {brl(-e['v90'])} acima da média das lojas: compare antes de comprar"


def _compras_do(nome, compras):
    k = norm(nome)
    if k in compras:
        return compras[k]
    achados = [v for kk, v in compras.items() if k and (k in kk or kk in k)]
    return achados[0] if len(achados) == 1 else []


def reposicao(itens, compras):
    """A Reposição real × a planejada: para cada item da Reposição ({nome, cada, unidade}), o intervalo médio entre as
    últimas compras (até 6) das listas e do histórico (compras: {nome sem acento: [AAAA-MM-DD]})."""
    linhas = []
    for r in itens or []:
        cs = sorted({c for c in _compras_do(r.get("nome"), compras) if _data_ok(c)})[-6:]
        if len(cs) < 2:
            continue
        ds = [date.fromisoformat(c) for c in cs]
        real = sum((ds[i] - ds[i - 1]).days for i in range(1, len(ds))) / (len(ds) - 1)
        plano = (num(r.get("cada")) or 30) * UN_DIAS.get(r.get("unidade"), 1)
        q = real / plano if plano else 1
        linhas.append({"nome": str(r.get("nome")), "real": round(real), "plano": round(plano), "compras": len(cs),
                       "estado": "antes" if q < REPOR_ANTES else "depois" if q > REPOR_DEPOIS else "ok", "q": q})
    ordem = {"antes": 0, "depois": 1, "ok": 2}
    linhas.sort(key=lambda x: (ordem[x["estado"]], -abs(math.log(max(x["q"], 0.01))), norm(x["nome"])))
    antes = [x["nome"] for x in linhas if x["estado"] == "antes"]
    depois = [x["nome"] for x in linhas if x["estado"] == "depois"]
    sinal = "neutro" if not linhas else "ruim" if antes else "neutro" if depois else "bom"
    return {"itens": linhas[:REPOR_MAX], "n": len(linhas), "antes": antes, "depois": depois, "sinal": sinal}


def texto_reposicao(r):
    if not r["n"]:
        return ""
    if r["antes"]:
        n = len(r["antes"])
        return (f"{_juntar(r['antes'][:3])}{' e mais ' + str(n - 3) if n > 3 else ''} {'acaba' if n == 1 else 'acabam'} antes do previsto: "
                "diminua o intervalo na Reposição")
    if r["depois"]:
        n = len(r["depois"])
        return f"{_juntar(r['depois'][:3])} {'dura' if n == 1 else 'duram'} mais que o previsto: aumente o intervalo na Reposição"
    return "As compras batem com a Reposição"


def combustivel(serie, hoje):
    """O preço médio da gasolina e do etanol por mês, na cidade da casa (a ANP, guardada a cada leitura em
    `/data/combustivel_mes.json`: {meses: {AAAA-MM: {produto: [média, postos]}}})."""
    meses = meses_ate(hoje)
    ms = (serie or {}).get("meses") or {}
    linhas = [{"mes": m, **{p: (num((ms.get(m) or {}).get(p, [None])[0]) if isinstance((ms.get(m) or {}).get(p), list) else None)
                            for p, _, _ in COMB_PRODUTOS}} for m in meses]
    com = [x for x in linhas if x["gasolina"]]
    pct, sinal, ref = None, "neutro", ""
    if len(com) >= 2:
        ult = com[-1]
        antes = [x for x in com if x["mes"] <= meses[max(0, meses.index(ult["mes"]) - 3)]] or com[:1]
        pct, ref = round((ult["gasolina"] / antes[-1]["gasolina"] - 1) * 100, 1), antes[-1]["mes"]
        sinal = "ruim" if pct > 2 else "bom" if pct < -2 else "neutro"
    ult = com[-1] if com else {}
    razao = round(ult["etanol"] / ult["gasolina"], 2) if ult and ult.get("etanol") else None
    return {"meses": linhas, "n": len(com), "pct": pct, "ref": ref, "sinal": sinal, "gasolina": ult.get("gasolina"), "etanol": ult.get("etanol"),
            "razao": razao, "cidade": (serie or {}).get("cidade") or ""}


def texto_combustivel(c):
    if not c["gasolina"]:
        return ""
    t = f"A gasolina está {brl(c['gasolina'])}"
    if c["pct"] is not None:
        t += (f", quase o mesmo de {nome_mes(c['ref'])}" if abs(c["pct"]) <= 2
              else f", {fmt_num(abs(c['pct']), 1).replace(',0', '')}% {'mais cara' if c['pct'] > 0 else 'mais barata'} que em {nome_mes(c['ref'])}")
    if c["razao"]:
        t += f". O etanol custa {round(c['razao'] * 100)}% dela: abasteça com {'etanol' if c['razao'] <= ETANOL_VALE else 'gasolina'}"
    return t


# ---------------------------------------------------------------- o desenho (o modelo do GerencIA)
# Cada gráfico vira uma lista de formas; a página as escreve em SVG (com as cores do tema) e o PDF, com o pdf.py. As cores pelo
# nome: a (a do app, nas barras), traco (a da letra, nas linhas finas), ruim, bom, mut, linha, txt e as fixas das lojas.
# 1.144.0 (a revisão final: numa caixa fixa de 360, a letra saía com 9 e 10 px no celular e 17 no computador): na página, o
# desenho tem a largura do cartão (o larg do pedido) e a letra é sempre de 12 px (a LETRA); no PDF, a largura da folha e as
# medidas do papel (letra=0). A margem é a do número mais largo da escala, e o mês e o número que não cabem são pulados.
W, LETRA = 360, 12
CORES_FIXAS = {"l0": "#3B8FD9", "l1": "#E8892B", "l2": "#8E6FD8", "outras": "#9AA5B1", "etanol": "#E8892B"}


def passo(x):
    """1, 2, 2,5, 5 ou 10 vezes uma potência de 10."""
    if x <= 0:
        return 1
    p = 10 ** math.floor(math.log10(x))
    f = x / p
    return (1 if f <= 1 else 2 if f <= 2 else 2.5 if f <= 2.5 else 5 if f <= 5 else 10) * p


def _margem(textos, letra):
    """A margem da escala: a do número mais largo, com o espaço até o gráfico."""
    return math.ceil(max(pdf.largura(t, letra) for t in textos)) + 8


def _meses_que_cabem(rotulos, vao, letra):
    """Os índices dos meses escritos: todos, ou de dois em dois (de três em três…), contando do último."""
    salto = max(1, math.ceil((max(pdf.largura(r, letra, True) for r in rotulos) + 4) / vao)) if rotulos else 1
    return {i for i in range(len(rotulos)) if (len(rotulos) - 1 - i) % salto == 0}


def _numeros_que_cabem(textos, xs, ys, caixas, letra):
    """Os índices dos números das barras (o texto, o meio, a linha de base e a caixa de cada barra) que cabem: do último mês, que
    fica sempre, para trás, o que não encosta noutro número nem cai em cima da barra do lado."""
    bate = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]  # noqa: E731
    vale, postos = set(), []
    for i in range(len(textos) - 1, -1, -1):
        if not textos[i]:
            continue
        meio = pdf.largura(textos[i], letra, True) / 2
        c = (xs[i] - meio - 2, ys[i] - letra, xs[i] + meio + 2, ys[i])
        if not postos or not (any(bate(c, p) for p in postos) or any(bate(c, b) for j, b in enumerate(caixas) if j != i)):
            vale.add(i)
            postos.append(c)
    return vale


def barras(rotulos, pilhas, H=170, fmt=no_eixo, topo=None, destaque=None, larg=W, letra=0):
    """Barras empilhadas por mês. pilhas: [[(valor, cor)], ...] de baixo para cima (o valor negativo desce do zero); topo: o
    texto em cima de cada barra (embaixo, na que desce); destaque: o índice do mês de agora; letra: a da tela (0: as do papel)."""
    pr, pt, pb = 6, 16, 20
    l_eixo, l_topo = letra or 11, letra or 10
    n = max(1, len(rotulos))
    tops = [sum(v for v, _ in p if v > 0) for p in pilhas]
    fundos = [sum(v for v, _ in p if v < 0) for p in pilhas]
    mx, mn = max(tops + [1]), min(fundos + [0])
    st = passo((mx - mn) / 3)
    alto, baixo = math.ceil(mx / st) * st, math.floor(mn / st) * st
    y = lambda v: pt + (1 - (v - baixo) / (alto - baixo)) * (H - pt - pb)  # noqa: E731
    marcas = [baixo + k * st for k in range(round((alto - baixo) / st) + 1)]
    pl = _margem([fmt(v) for v in marcas], l_eixo)
    f = []
    for v in marcas:
        f.append(("lin", pl, y(v), larg - pr, y(v), "linha", 1, False))
        f.append(("txt", pl - 6, y(v) + 4, fmt(v), l_eixo, "mut", "direita", False))
    banda = (larg - pl - pr) / n
    bw = min(22 * larg / W, banda * 0.62)
    meios = [pl + (i + 0.5) * banda for i in range(n)]
    # o número em cima da barra; na que desce, embaixo (e em cima do zero, se embaixo ficaria por cima do mês)
    bases = [y(t) - 4 if t or not b else y(b) + 2 + l_topo for t, b in zip(tops, fundos)]
    bases = [v if v <= H - pb else y(0) - 4 for v in bases]
    meses = _meses_que_cabem(rotulos, banda, l_eixo)
    numeros = _numeros_que_cabem(topo or [], meios, bases, [(m - bw / 2, y(t), m + bw / 2, y(b)) for m, t, b in zip(meios, tops, fundos)], l_topo)
    for i, p in enumerate(pilhas):
        x = meios[i] - bw / 2
        acc = neg = 0
        for val, cor in p:
            if val > 0:
                y0, y1 = y(acc + val), y(acc)
                acc += val
            elif val < 0:
                y0, y1 = y(neg), y(neg + val)
                neg += val
            else:
                continue
            f.append(("ret", x, y0, bw, max(0.5, y1 - y0), cor, 0, 1))
        if i in numeros:  # o último: com o fundo do cartão atrás, para a linha da escala não cortar o número
            f.append(("txt", meios[i], bases[i], topo[i], l_topo, "txt", "centro", True, True))
        if i in meses:
            f.append(("txt", meios[i], H - 6, rotulos[i], l_eixo, "txt" if i == destaque else "mut", "centro", i == destaque))
    return {"w": larg, "h": H, "formas": f}


def linhas(rotulos, series, H=170, fmt=lambda v: fmt_num(v, 2), larg=W, letra=0):
    """Uma linha por série ([(valores, cor)]; o mês sem dado (None) fica sem ponto, e a linha liga os vizinhos), com os
    pontos e as marcas do eixo. letra: a da tela (0: a do papel)."""
    pr, pt, pb = 8, 12, 20
    l_eixo = letra or 11
    n = max(1, len(rotulos))
    vs = [v for vals, _ in series for v in vals if v is not None]
    lo, hi = (min(vs), max(vs)) if vs else (0, 1)
    st = math.ceil(round(passo((hi - lo) / 3 or max(hi, 1) / 10) * 100, 6)) / 100  # 1.144.0: em centavos inteiros, os do número ao lado
    lo, hi = math.floor(lo / st) * st, math.ceil(hi / st) * st
    if hi == lo:
        hi = lo + st
    y = lambda v: pt + (1 - (v - lo) / (hi - lo)) * (H - pt - pb)  # noqa: E731
    marcas = [lo + k * st for k in range(round((hi - lo) / st) + 1)]
    pl = _margem([fmt(v) for v in marcas], l_eixo)
    x = lambda i: pl + (i + 0.5) * (larg - pl - pr) / n  # noqa: E731
    f = []
    for v in marcas:
        f.append(("lin", pl, y(v), larg - pr, y(v), "linha", 1, False))
        f.append(("txt", pl - 6, y(v) + 4, fmt(v), l_eixo, "mut", "direita", False))
    for vals, cor in series:
        trecho = [(x(i), y(val)) for i, val in enumerate(vals) if val is not None]
        if len(trecho) > 1:
            f.append(("cam", trecho, cor, 2))
        for i, val in enumerate(vals):
            if val is not None:
                f.append(("cir", x(i), y(val), 3.4, cor))
    for i in sorted(_meses_que_cabem(rotulos, (larg - pl - pr) / n, l_eixo)):
        f.append(("txt", x(i), H - 6, rotulos[i], l_eixo, "mut", "centro", False))
    return {"w": larg, "h": H, "formas": f}


def _cortar(t, n):
    t = str(t)
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def pares(itens, larg=W, letra=0):
    """A Reposição real × a planejada: uma linha por item, a barra do intervalo real (vermelha quando acaba antes) e a marca
    do planejado; à direita, os dias. A barra ocupa o que o nome e os dias mais largos deixam. letra: a da tela (0: as do papel)."""
    lh, pt = 26, 4
    l_nome, l_dias = letra or 12, letra or 11
    H = pt + lh * max(1, len(itens)) + 4
    dias = [f"{i['real']} de {i['plano']} d" for i in itens]
    x0 = min(max([pdf.largura(i["nome"], l_nome) for i in itens] + [0]), larg * 0.4) + 12
    x1 = larg - max([pdf.largura(t, l_dias, True) for t in dias] + [0]) - 12
    mx = max([max(i["real"], i["plano"]) for i in itens] + [1])
    f = []
    for k, i in enumerate(itens):
        yc = pt + k * lh + lh / 2
        f.append(("txt", 0, yc + 4, pdf.cortar(i["nome"], x0 - 8, l_nome), l_nome, "txt", "esquerda", False))
        f.append(("ret", x0, yc - 5, x1 - x0, 10, "linha", 3, 1))
        w = (x1 - x0) * i["real"] / mx
        f.append(("ret", x0, yc - 5, max(2, w), 10, "ruim" if i["estado"] == "antes" else "a", 3, 1))
        xp = x0 + (x1 - x0) * i["plano"] / mx
        f.append(("lin", xp, yc - 9, xp, yc + 9, "txt", 2, False))
        f.append(("txt", larg, yc + 4, dias[k], l_dias, "ruim" if i["estado"] == "antes" else "mut", "direita", True))
    return {"w": larg, "h": H, "formas": f}


# as cores do tema na página (as variáveis do CSS do app) e no papel (sempre claro)
SVG_COR = {"a": "var(--accent)", "traco": "var(--accent-text)", "ruim": "var(--deal)", "bom": "var(--accent)", "mut": "var(--muted)",
           "linha": "var(--line)", "txt": "var(--ink)"}
PDF_COR = {"ruim": "#cf222e", "bom": "#1a7f37", "mut": "#5b6573", "linha": "#e3e7ec", "txt": "#141a22"}


def _svg_cor(c):
    return SVG_COR.get(c) or CORES_FIXAS.get(c) or c


def svg(g, rotulo=""):
    """As formas em SVG (a tela e o relatório da página)."""
    e = html.escape
    p = []
    for s in g["formas"]:
        k = s[0]
        if k == "lin":
            _, x1, y1, x2, y2, cor, esp, trac = s
            p.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{_svg_cor(cor)}" stroke-width="{esp}"'
                     + (' stroke-dasharray="5 4"' if trac else "") + "/>")
        elif k == "txt":
            _, x, y, t, tam, cor, al, neg, *atras = s
            anc = {"esquerda": "start", "centro": "middle", "direita": "end"}[al]
            p.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tam}" fill="{_svg_cor(cor)}" text-anchor="{anc}"'
                     + (' font-weight="700"' if neg else "") + (' stroke="var(--surface)" stroke-width="4" paint-order="stroke"' if atras else "") + f">{e(str(t))}</text>")
        elif k == "ret":
            _, x, y, w, h, cor, raio, op = s
            p.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{raio}" fill="{_svg_cor(cor)}"'
                     + (f' opacity="{op}"' if op != 1 else "") + "/>")
        elif k == "cam":
            _, pts, cor, esp = s
            p.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{_svg_cor(cor)}" '
                     f'stroke-width="{esp}" stroke-linejoin="round" stroke-linecap="round"/>')
        elif k == "cir":
            _, cx, cy, r, cor = s
            p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{_svg_cor(cor)}"/>')
    return (f'<svg class="graf" viewBox="0 0 {g["w"]} {g["h"]:.0f}" role="img" aria-label="{e(rotulo)}">{"".join(p)}</svg>')


def calc_rgb(hexa):
    h = str(hexa or "#000000").lstrip("#")
    try:
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) if len(h) == 6 else (0, 0, 0)
    except ValueError:
        return (0, 0, 0)


def _rgb(c, cor_app, tinta):
    return cor_app if c == "a" else tinta if c == "traco" else calc_rgb(PDF_COR.get(c) or CORES_FIXAS.get(c) or c)


def no_pdf(doc, g, x0, y0, cor_app, tinta):
    """As formas no PDF, a partir de (x0, y0); cor_app e tinta: a cor do app e a da letra dela, já em RGB."""
    def X(v):
        return x0 + v

    def Y(v):
        return y0 + v
    for f in g["formas"]:
        k = f[0]
        if k == "lin":
            _, x1, y1, x2, y2, cor, esp, _trac = f
            doc.linha(X(x1), Y(y1), X(x2), Y(y2), _rgb(cor, cor_app, tinta), esp * 0.8)
        elif k == "txt":
            _, x, y, t, tam, cor, al, neg, *atras = f
            if atras:
                larg = pdf.largura(t, tam * 0.92, neg) + 3
                doc.retangulo(X(x) - larg / 2, Y(y) - tam * 0.76, larg, tam * 0.92, fundo=(1, 1, 1))
            doc.texto(X(x), Y(y), str(t), tam * 0.92, neg, _rgb(cor, cor_app, tinta), al)
        elif k == "ret":
            _, x, y, w, h, cor, raio, _op = f
            doc.retangulo(X(x), Y(y), w, h, fundo=_rgb(cor, cor_app, tinta), raio=raio)
        elif k == "cam":
            _, pts, cor, esp = f
            for (a, b), (c, e) in zip(pts, pts[1:]):
                doc.linha(X(a), Y(b), X(c), Y(e), _rgb(cor, cor_app, tinta), esp)
        elif k == "cir":
            _, cx, cy, r, cor = f
            doc.poligono([(X(cx + r * math.cos(t * math.pi / 8)), Y(cy + r * math.sin(t * math.pi / 8))) for t in range(16)], _rgb(cor, cor_app, tinta))


# ---------------------------------------------------------------- os blocos (a mesma ordem na tela, no relatório e no PDF)
ICONES = {  # os da tela (24 x 24), para o PDF
    "cesta": '<path d="M5 8h14l-1.2 12H6.2z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>',
    "seta": '<path d="M3 17l6-6 4 4 8-8"/><path d="M14 7h7v7"/>',
    "porco": '<path d="M19 9c1.5.5 2 2 2 3.5h-2a7 7 0 0 1-2.5 3.5V19h-3v-2h-3v2h-3v-3A6 6 0 0 1 5 9a6 6 0 0 1 6-3h3l3-2v3.5z"/>',
    "repor": '<path d="M17 2l4 4-4 4"/><path d="M3 11V9a3 3 0 0 1 3-3h15"/><path d="M7 22l-4-4 4-4"/><path d="M21 13v2a3 3 0 0 1-3 3H3"/>',
    "bomba": '<path d="M4 21V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16M3 21h12M6 8h6"/><path d="M14 11h2a2 2 0 0 1 2 2v3a1.5 1.5 0 0 0 3 0V9l-3-3"/>',
    "lista": '<path d="M9 6h11M9 12h11M9 18h11"/><path d="M4 6h.01M4 12h.01M4 18h.01"/>',
}
SINAL_TXT = {"ruim": "Atenção", "bom": "Bom"}


def blocos(d, larg=W, letra=0):
    """Os gráficos, na ordem da tela: [{id, titulo, ic, pergunta, sinal, texto, vazio, desenho, legenda, nota}]. vazio: o
    «Ainda juntando dados» no lugar do desenho; larg: a largura do desenho (a do cartão; no PDF, a da folha); letra: a da tela
    (0: as medidas do papel)."""
    out = []
    tela = {"larg": larg, "letra": letra}
    p = d["pago"]
    ms = p["meses"]
    out.append({
        "id": "pago_acima", "titulo": "Pago acima do menor preço", "ic": "cesta", "pergunta": "Você está pagando o menor preço que o app acha?",
        "sinal": p["sinal"], "texto": texto_pago(p) if p["total"] >= 2 else "",
        "vazio": "" if p["total"] >= 2 else "Ainda juntando dados: o gráfico aparece com 2 compras com o preço pago (diga quanto pagou ao CorrerIA ou mande a nota).",
        "desenho": barras([rot_mes(x["mes"]) for x in ms], [[(x["acima"], "ruim")] for x in ms],
                          topo=[(curto(x["acima"]) if x["acima"] >= 0.01 else "") for x in ms], destaque=len(ms) - 1, **tela),
        "legenda": [("ruim", "Pago a mais")],
        "nota": "O que você pagou contra o menor preço do mesmo tamanho que o app achou no dia (ou até 7 dias antes)."})
    e = d["economia"]
    ms = e["meses"]
    out.append({
        "id": "economia", "titulo": "Economia de verdade", "ic": "porco", "pergunta": "Quanto você economizou comprando onde é mais barato?",
        "sinal": e["sinal"], "texto": texto_economia(e) if e["n"] >= 2 else "",
        "vazio": "" if e["n"] >= 2 else "Ainda juntando dados: o gráfico aparece com 2 compras com o preço pago e o preço de mais de uma loja no dia.",
        "desenho": barras([rot_mes(x["mes"]) for x in ms], [[(x["valor"], "bom" if x["valor"] >= 0 else "ruim")] for x in ms],
                          topo=[(curto(x["valor"]) if abs(x["valor"]) >= 0.01 else "") for x in ms],
                          destaque=len(ms) - 1, **tela),
        "legenda": [("bom", "Abaixo da média das lojas"), ("ruim", "Acima")],
        "nota": "A média das lojas (do mesmo tamanho, sem os preços à parte) menos o que você pagou, em cada compra."})
    g = d["gasto"]
    ms = g["meses"]
    cores = [f"l{i}" for i in range(len(g["lojas"]))]
    out.append({
        "id": "gasto", "titulo": "Gasto por mês e por loja", "ic": "seta", "pergunta": "Você está gastando mais ou menos que antes?",
        "sinal": g["sinal"], "texto": texto_gasto(g) if g["dias"] >= 2 else "",
        "vazio": "" if g["dias"] >= 2 else "Ainda juntando dados: o gráfico aparece com 2 dias de compras com o valor (a nota lida pelo CorrerIA ou o preço pago).",
        "desenho": barras([rot_mes(x["mes"]) for x in ms], [[(x["lojas"][lj], c) for lj, c in zip(g["lojas"], cores)] + [(x["outras"], "outras")] for x in ms],
                          topo=[(curto(x["total"]) if x["total"] >= 0.01 else "") for x in ms], destaque=len(ms) - 1, **tela),
        "legenda": [(c, _cortar(lj, 18)) for lj, c in zip(g["lojas"], cores)] + ([("outras", "Outras")] if any(x["outras"] for x in ms) else []),
        "nota": "As notas lidas e as compras com o preço pago. No mesmo dia e loja, a nota vale pelo todo."})
    r = d["reposicao"]
    out.append({
        "id": "reposicao", "titulo": "Reposição: real × planejada", "ic": "repor", "pergunta": "Os itens duram o que a Reposição diz?",
        "sinal": r["sinal"], "texto": texto_reposicao(r),
        "vazio": "" if r["itens"] else "Ainda juntando dados: o gráfico aparece quando um item da Reposição tiver 2 compras.",
        "desenho": pares(r["itens"], **tela) if r["itens"] else None,
        "legenda": [("a", "Intervalo real"), ("ruim", "Acaba antes"), ("txt", "Planejado")],
        "nota": "O intervalo médio entre as últimas compras (até 6) contra o da Reposição. Em vermelho, o que acaba bem antes do que você marcou."})
    c = d.get("combustivel")
    if c is not None:
        ms = c["meses"]
        out.append({
            "id": "combustivel", "titulo": "Combustível", "ic": "bomba", "pergunta": "O combustível está subindo? Etanol ou gasolina?",
            "sinal": c["sinal"], "texto": texto_combustivel(c) if c["n"] >= 2 else "",
            "vazio": "" if c["n"] >= 2 else "Ainda juntando dados: o gráfico aparece com 2 meses de preços da ANP.",
            "desenho": linhas([rot_mes(x["mes"]) for x in ms], [([x[p] for x in ms], cor) for p, _, cor in COMB_PRODUTOS], **tela),
            "legenda": [(cor, nome) for _, nome, cor in COMB_PRODUTOS],
            "nota": "A média dos postos pesquisados pela ANP" + (f" em {c['cidade']}" if c["cidade"] else "") + ", por mês."})
    return out


def dados(pagos, precos_dia, gastos, rep_itens, compras, hoje, comb=None, lista=None, hora_de_repor=0, tipo_da_loja=None, para_repor=0):
    """Tudo o que a tela, o relatório, o PDF e o CorrerIA mostram. comb: None com os Postos desligados (o gráfico some);
    lista: os itens da lista com o mais barato (o Mostrar itens); tipo_da_loja: o tipo de cada loja dos gastos (gasto);
    para_repor: quantos o Para repor do Agora mostra; hora_de_repor: os que já estão na hora e fora da lista (o sensor e o
    indicador do CorrerIA)."""
    comps = comparacoes(pagos, precos_dia)
    d = {"em": hoje, "pago": pago_acima(comps, hoje), "economia": economia(comps, hoje), "gasto": gasto(gastos, hoje, tipo_da_loja),
         "reposicao": reposicao(rep_itens, compras), "combustivel": combustivel(comb, hoje) if comb is not None else None,
         "lista": lista or [], "hora_de_repor": hora_de_repor, "para_repor": para_repor}
    d["blocos"] = blocos(d)
    d["resumo"] = resumo(d)
    return d


def resumo(d):
    """Os números do alto: [(nome, valor, sinal, ícone, a linha pequena)]. 1.144.0: cada um com o ícone do assunto (o do gráfico dele), na tela e no
    PDF, e o Para repor com o nome e a conta do Agora (antes, «Hora de repor», com outra conta no mesmo dia)."""
    g, p, e, r = d["gasto"], d["pago"], d["economia"], d["reposicao"]
    out = [("Gasto no mês", brl(g["atual"], 0), "neutro", "seta", ""),
           ("Pago a mais", brl(p["acima"]) if p["n"] else "—", p["sinal"], "cesta", "em 3 meses"),
           ("Economia", brl(e["v90"]) if e["n90"] else "—", e["sinal"], "porco", "em 3 meses"),
           ("Para repor", f"{d['para_repor']} {'item' if d['para_repor'] == 1 else 'itens'}", "neutro", "repor", "")]
    if d.get("combustivel") and d["combustivel"]["gasolina"]:
        out.append(("Gasolina", brl(d["combustivel"]["gasolina"]), d["combustivel"]["sinal"], "bomba", ""))
    return out


def _na_faixa(larg):
    """A largura pedida pela página, em px, dentro do que faz sentido; sem ela, None."""
    v = num(larg)
    return round(min(max(v, 200), 2400)) if v else None


def para_tela(d, larg=None, cheia=None):
    """O que a página recebe: os números, os blocos com o SVG pronto e os itens. larg: a largura do desenho no cartão; cheia: a
    do cartão que sobra sozinho na última linha (no computador, em linhas de dois), que vai no svg_cheia."""
    larg, cheia = _na_faixa(larg) or W, _na_faixa(cheia)
    desenho = lambda b: svg(b["desenho"], b["titulo"]) if b["desenho"] and not b["vazio"] else ""  # noqa: E731
    bs = [{k: b[k] for k in ("id", "titulo", "ic", "pergunta", "sinal", "texto", "vazio", "legenda", "nota")} | {"svg": desenho(b)} for b in blocos(d, larg, LETRA)]
    if cheia:
        for b, c in zip(bs, blocos(d, cheia, LETRA)):
            b["svg_cheia"] = desenho(c)
    return {"em": d["em"], "resumo": [{"nome": n, "valor": v, "sinal": s, "ic": ic, "sub": sub} for n, v, s, ic, sub in d["resumo"]],
            "blocos": bs, "itens": d["lista"]}


# ---------------------------------------------------------------- a Ordem dos cartões da tela Gráficos

# 1.122.0 (o dono: «falei para você fazer a ordem dos cards igual do resolvia que fica direto na aba lá embaixo num botão ordem
# dos cards»; «No resolvia também opção de inativar um card»): os cartões da tela Gráficos, na ordem de sempre (a do blocos;
# o CARTOES do painel.html). A Ordem dos cartões guarda no config.json a ordem (graficos_ordem; vazia, a de sempre) e os
# escondidos (graficos_ocultos), os mesmos no celular e no computador. 1.151.0 (o dono: «RELATORIOS DEIXAR TER ORDEM DOS
# CARTÕES EM TODOS OS APPS»): o Relatório tem a dele (relatorio_ordem e relatorio_ocultos), com os números e os itens, e o PDF
# sai nela. Um cartão novo entra aqui e no painel.html.
GRAF_CARTOES = ("pago_acima", "economia", "gasto", "reposicao", "combustivel")
REL_CARTOES = ("numeros",) + GRAF_CARTOES + ("itens",)
CARTOES = {"graficos": GRAF_CARTOES, "relatorio": REL_CARTOES}


def cartoes_graficos(lista, todos=GRAF_CARTOES):
    """Os ids guardados que existem, sem repetir (um desconhecido sai)."""
    return list(dict.fromkeys(x for x in lista if isinstance(x, str) and x in todos)) if isinstance(lista, list) else []


def ordem_graficos(salva, todos=GRAF_CARTOES):
    """A ordem guardada primeiro; um cartão que ela não tem (um novo) vai para o fim (o ordemCartoes do painel.html)."""
    fica = cartoes_graficos(salva, todos)
    return fica + [x for x in todos if x not in fica]


def cartoes_a_mostrar(cfg, tela="graficos", todos=None):
    """Os cartões dos Gráficos (ou do Relatório) na ordem da casa, sem os escondidos (um novo entra ligado; o cartoesAMostrar do
    painel)."""
    c, todos = cfg if isinstance(cfg, dict) else {}, todos or CARTOES[tela]
    ocultos = set(cartoes_graficos(c.get(f"{tela}_ocultos"), todos))
    return [x for x in ordem_graficos(c.get(f"{tela}_ordem"), todos) if x not in ocultos]


def ordem_para_guardar(lista, todos=GRAF_CARTOES):
    """O que vai para o graficos_ordem e o relatorio_ordem: só os que existem; a ordem de sempre fica vazia (assim um cartão novo
    vai para o lugar dele na ordem de sempre, não para o fim)."""
    ordem = cartoes_graficos(lista, todos)
    return [] if ordem_graficos(ordem, todos) == list(todos) else ordem


# ---------------------------------------------------------------- o CorrerIA: a ferramenta indicadores

def indicadores(d, com_graficos=False):
    """Para a ferramenta `indicadores` (o formato do CorrerIA): {app, em, itens, mensal[, graficos]}."""
    g, p, e, r, c = d["gasto"], d["pago"], d["economia"], d["reposicao"], d.get("combustivel")
    itens = [
        {"id": "gasto_mes", "titulo": "Gasto no mês", "valor": round(g["atual"], 2), "unidade": "R$", "sinal": g["sinal"], "detalhe": texto_gasto(g)},
        {"id": "pago_acima", "titulo": "Pago acima do menor preço (3 meses)", "valor": p["acima"], "unidade": "R$", "sinal": p["sinal"],
         "detalhe": texto_pago(p)},
        {"id": "economia", "titulo": "Economia de verdade (3 meses)", "valor": e["v90"], "unidade": "R$", "sinal": e["sinal"], "detalhe": texto_economia(e)},
        {"id": "repor_antes", "titulo": "Itens que acabam antes do previsto", "valor": len(r["antes"]), "unidade": "itens",
         "sinal": "ruim" if r["antes"] else "bom" if r["n"] else "neutro", "detalhe": texto_reposicao(r) or "Sem itens da Reposição com 2 compras"},
        {"id": "hora_de_repor", "titulo": "Hora de repor", "valor": d["hora_de_repor"], "unidade": "itens", "sinal": "neutro",
         "detalhe": "Itens da Reposição que já estão na hora e não estão na lista"},
    ]
    if c is not None and c["gasolina"]:
        itens.append({"id": "gasolina", "titulo": "Gasolina", "valor": round(c["gasolina"], 2), "unidade": "R$/L", "sinal": c["sinal"],
                      "detalhe": texto_combustivel(c)})
    mensal = []
    for k, m in enumerate(g["meses"]):
        x = {"mes": m["mes"]}
        if m["total"]:
            x["gasto_mes"] = m["total"]
        for t in TIPOS_GASTO:  # 1.115.0: o mercado e a farmácia do Orçamento × realizado do CorrerIA (e o pet shop)
            if (m.get("tipos") or {}).get(t):
                x[t] = m["tipos"][t]
        if p["meses"][k]["n"]:
            x["pago_acima"] = p["meses"][k]["acima"]
        if e["meses"][k]["n"]:
            x["economia"] = e["meses"][k]["valor"]
        if c is not None and c["meses"][k]["gasolina"]:
            x["gasolina"] = round(c["meses"][k]["gasolina"], 2)
        if len(x) > 1:
            mensal.append(x)
    out = {"app": "economia", "em": d["em"], "itens": itens, "mensal": mensal}
    if com_graficos:
        out["graficos"] = graficos_compactos(d)
    return out


def graficos_compactos(d):
    """Os números de cada gráfico, curtos (até 24 pontos por série), para as análises da conversa."""
    g, p, e, r, c = d["gasto"], d["pago"], d["economia"], d["reposicao"], d.get("combustivel")
    out = [
        {"id": "pago_acima", "titulo": "Pago acima do menor preço", "pergunta": "Você está pagando o menor preço?", "sinal": p["sinal"],
         "serie": [{"mes": x["mes"], "compras": x["n"], "no_menor": x["no_menor"], "acima": x["acima"]} for x in p["meses"] if x["n"]][-24:]},
        {"id": "economia", "titulo": "Economia de verdade", "pergunta": "Quanto economizou contra a média das lojas?", "sinal": e["sinal"],
         "serie": [{"mes": x["mes"], "valor": x["valor"]} for x in e["meses"] if x["n"]][-24:]},
        {"id": "gasto", "titulo": "Gasto por mês e por loja", "pergunta": "Está gastando mais ou menos?", "sinal": g["sinal"],
         "serie": [{"mes": x["mes"], "total": x["total"], **({"lojas": {k: v for k, v in x["lojas"].items() if v}} if any(x["lojas"].values()) else {}),
                    **({"outras": x["outras"]} if x["outras"] else {})} for x in g["meses"] if x["total"]][-24:]},
        {"id": "reposicao", "titulo": "Reposição: real × planejada", "pergunta": "Os itens duram o previsto?", "sinal": r["sinal"],
         "serie": [{"item": x["nome"], "real_dias": x["real"], "planejado_dias": x["plano"]} for x in r["itens"]][:24]},
    ]
    if c is not None:
        out.append({"id": "combustivel", "titulo": "Combustível", "pergunta": "O combustível está subindo?", "sinal": c["sinal"],
                    "serie": [{"mes": x["mes"], **{k: round(x[k], 2) for k, _, _ in COMB_PRODUTOS if x[k]}} for x in c["meses"] if x["gasolina"] or x["etanol"]][-24:]})
    return out


# ---------------------------------------------------------------- o PDF (sempre claro, A4 em pé)
PDF_TXT, PDF_MUT, PDF_LIN = (0.08, 0.10, 0.13), (0.36, 0.40, 0.45), (0.85, 0.87, 0.90)
RAIO = [(13, 2), (3, 14), (12, 14), (11, 22), (21, 10), (12, 10)]  # o zap do Lucide, numa caixa de 24 (a marca CorrerIA Code)
RECIBO = "M6 5h20v22.5l-2.5-2.2-2.5 2.2-2.5-2.2-2.5 2.2-2.5-2.2-2.5 2.2-2.5-2.2-2.5 2.2z"  # o ícone do app (32 x 32)


def nome_arquivo(d):
    return f"economia-relatorio-{d['em']}.pdf"


def _icone_app(doc, x, y, tam, cor):
    """O ícone do app (o recibo na cor do app, a barra em cima e o %, em escuro como na tela), numa caixa de 32."""
    s = tam / 32
    doc.icone(x, y, tam * 24 / 32, f'<path d="{RECIBO}" fill="#000"/>', cor, 0.01)
    doc.retangulo(x + 3 * s, y + 2.5 * s, 26 * s, 4 * s, fundo=PDF_TXT, raio=2 * s)
    for (a, b, c) in ((9, 10.5, 16), (9, 13.5, 14), (20.5, 10.5, 23), (19.5, 13.5, 23)):
        doc.linha(x + a * s, y + b * s, x + c * s, y + b * s, PDF_TXT, 1.6 * s)
    doc.texto(x + 16 * s, y + 24.6 * s, "%", 10.5 * s, True, PDF_TXT, "centro")


def _cartao(doc, M, W_, COR, TINTA, titulo, linha):
    """O alto da primeira página (o dos relatórios dos apps): a faixa na cor do app, o ícone, Econom IA · o que é, o título e
    a linha de baixo. Devolve onde o resto começa."""
    t0 = 32
    doc.retangulo(M, t0, W_, 88, borda=PDF_LIN, fundo=pdf.cor_rgb("#f6f7f9"), raio=10)
    doc.retangulo(M, t0, 5, 88, fundo=COR)
    _icone_app(doc, M + 18, t0 + 18, 52, COR)
    tx = M + 84
    doc.texto(tx, t0 + 24, "Econom", 15, True, PDF_TXT)
    w1 = pdf.largura("Econom", 15, True)
    doc.texto(tx + w1, t0 + 24, "IA", 15, True, TINTA)
    doc.texto(tx + w1 + pdf.largura("IA", 15, True) + 6, t0 + 24, "· compras", 10, False, PDF_MUT)
    doc.texto(tx, t0 + 52, titulo, 22, True, PDF_TXT)
    doc.texto(tx, t0 + 72, pdf.cortar(linha, W_ - 100, 10), 10, False, PDF_MUT)
    return t0 + 88 + 14


def _pe(doc, M, DIR, COR, TINTA):
    """No pé de cada página: a marca da CorrerIA Code como no Mais › Sobre e, com mais de uma página, o número dela."""
    n = len(doc.paginas)
    oque = "DESENVOLVIMENTO DE SOFTWARES"
    bloco = 16 + 8 + max(pdf.largura("CorrerIA Code", 10.5, True), pdf.largura(oque, 6, True) + 0.9 * (len(oque) - 1))
    ang = math.radians(-8)
    for k in range(n):
        doc.ir_para(k)
        fy = doc.altura_pagina - 30
        doc.linha(M, fy - 16, DIR, fy - 16, PDF_LIN, 0.8)
        bx = doc.largura_pagina / 2 - bloco / 2
        cx, cy = bx + 8, fy + 1

        def gira(px, py):
            return (cx + px * math.cos(ang) - py * math.sin(ang), cy + px * math.sin(ang) + py * math.cos(ang))
        quadrado = [gira(ox + 4 * math.cos(math.radians(ini + j * 15)), oy + 4 * math.sin(math.radians(ini + j * 15)))
                    for ox, oy, ini in ((4, 4, 0), (-4, 4, 90), (-4, -4, 180), (4, -4, 270)) for j in range(7)]
        doc.poligono(quadrado, COR)
        doc.poligono([gira((x - 12) * 0.46, (y - 12) * 0.46) for x, y in RAIO], (0.04, 0.06, 0.08))
        tx = bx + 24
        doc.texto(tx, fy, "Correr", 10.5, True, PDF_TXT)
        doc.texto(tx + pdf.largura("Correr", 10.5, True), fy, "IA", 10.5, True, TINTA)
        doc.texto(tx + pdf.largura("CorrerIA", 10.5, True), fy, " Code", 10.5, True, PDF_TXT)
        doc.texto(tx, fy + 9, oque, 6, True, PDF_MUT, espaco=0.9)
        if n > 1:
            doc.texto(DIR, fy + 4, f"página {k + 1} de {n}", 8, False, PDF_MUT, "direita")


def gerar_pdf(d, cor="#8BD45F", itens=False, quando="", tinta=None, cartoes=REL_CARTOES):
    """O Relatório em PDF (A4 em pé, sempre claro): o cartão do alto e, na ordem de cartoes (o cartoes_a_mostrar), os números,
    os gráficos e, com o Mostrar itens, a lista com o mais barato. 1.144.0 (a revisão final, nos 8 apps): cor é a cheia, das
    faixas e das barras, e tinta, a da letra (a que se lê no branco; sem ela, a cheia escurecida); os gráficos na largura da
    folha (paravam em dois terços) e, da segunda folha em diante, o Relatório · EconomIA no alto."""
    doc = pdf.Documento("Relatório · EconomIA", autor="EconomIA")
    COR = pdf.cor_rgb(cor)
    TINTA = pdf.cor_rgb(tinta) if tinta else tuple(c * 0.55 for c in COR)

    def tom(a, c=COR):
        return tuple(1 - a * (1 - x) for x in c)

    def reto(t):  # numa linha só, o espaço comum (a largura do que não quebra é outra no pdf.py)
        return str(t).replace("\u00a0", " ")

    M = 36
    W_ = doc.largura_pagina - 2 * M
    DIR, FIM = M + W_, doc.altura_pagina - 62
    n_itens = len(d["lista"])
    linha = f"{n_itens} {'item' if n_itens == 1 else 'itens'} na lista" + (f" · {quando}" if quando else "")

    def folha():  # a outra folha: de que relatório é e onde o resto começa
        doc.nova_pagina()
        doc.texto(M, 42, "Relatório · EconomIA", 9, False, PDF_MUT)
        return 72

    def numeros(y):
        if y + 64 > FIM:
            y = folha()
        rs = d["resumo"]
        por = min(len(rs), 5)
        larg = (W_ - 8 * (por - 1)) / por
        for k, (n, v, s, ic, sub) in enumerate(rs[:5]):
            x = M + k * (larg + 8)
            doc.retangulo(x, y, larg, 64, borda=PDF_LIN, raio=8)
            ruim = pdf.cor_rgb(PDF_COR["ruim"])
            doc.icone_quadro(x + 9, y + 8, 17, ICONES[ic], ruim if s == "ruim" else TINTA, tom(0.14, ruim if s == "ruim" else COR))
            doc.texto(x + 31, y + 20, pdf.cortar(n, larg - 36, 8), 8, False, PDF_TXT)
            doc.texto(x + 10, y + 43, pdf.cortar(reto(v), larg - 20, 14, True), 14, True,
                      ruim if s == "ruim" else pdf.cor_rgb(PDF_COR["bom"]) if s == "bom" else PDF_TXT)
            if sub:
                doc.texto(x + 10, y + 55, sub, 7.5, False, PDF_MUT)
        return y + 64 + 22

    def vazio(b):  # 1.151.0: a frase inteira, em até três linhas (acabava em «…»)
        return pdf.quebrar(b["vazio"], W_, 9.5)[:3]

    def alto(b):
        corpo = 3 + 13 * len(vazio(b)) if b["vazio"] or not b["desenho"] else b["desenho"]["h"] + (16 if b["legenda"] else 0)
        return 30 + (13 * len(pdf.quebrar(b["texto"], W_, 9.5)[:3]) if b["texto"] else 0) + corpo + 28

    def grafico(b, y):
        if y + alto(b) > FIM:
            y = folha()
        doc.icone_quadro(M, y - 13, 18, ICONES.get(b["ic"], ICONES["lista"]), TINTA, tom(0.14))
        doc.texto(M + 25, y, b["titulo"], 12.5, True, PDF_TXT)
        if b["sinal"] in SINAL_TXT and not b["vazio"]:
            doc.texto(DIR, y, SINAL_TXT[b["sinal"]], 9.5, True, pdf.cor_rgb(PDF_COR[b["sinal"]]), "direita")
        doc.linha(M, y + 6, DIR, y + 6, COR, 1.4)
        y += 22
        if b["texto"]:
            for t in pdf.quebrar(b["texto"], W_, 9.5)[:3]:
                doc.texto(M, y, t, 9.5, False, PDF_TXT)
                y += 13
            y += 2
        if b["vazio"] or not b["desenho"]:
            for t in vazio(b):
                doc.texto(M, y + 6, t, 9.5, False, PDF_MUT)
                y += 13
            y += 3
        else:
            no_pdf(doc, b["desenho"], M, y, COR, TINTA)
            y += b["desenho"]["h"]
            lx = M
            for c, t in b["legenda"]:
                doc.retangulo(lx, y + 4, 8, 8, fundo=_rgb(c, COR, TINTA), raio=2)
                doc.texto(lx + 12, y + 11, t, 8.5, False, PDF_MUT)
                lx += 24 + pdf.largura(t, 8.5)
            y += 16
        for t in pdf.quebrar(b["nota"], W_, 7.5)[:2]:
            doc.texto(M, y + 8, t, 7.5, False, PDF_MUT)
            y += 10
        return y + 22

    def lista(y):
        if y + 60 > FIM:
            y = folha()
        doc.icone_quadro(M, y - 13, 18, ICONES["lista"], TINTA, tom(0.14))
        doc.texto(M + 25, y, "Itens", 12.5, True, PDF_TXT)
        doc.linha(M, y + 6, DIR, y + 6, COR, 1.4)
        y += 24
        cols = [(M + 4, "Item", "esquerda"), (M + W_ * 0.55, "Mais barato", "esquerda"), (DIR - 4, "Preço", "direita")]
        for cx, t, al in cols:
            doc.texto(cx, y, t.upper(), 7.5, True, PDF_MUT, al)
        for i in d["lista"]:
            y += 16
            if y > FIM:
                y = folha()
            doc.texto(M + 4, y, pdf.cortar(i.get("produto", ""), W_ * 0.5, 9), 9, False, PDF_TXT)
            doc.texto(M + W_ * 0.55, y, pdf.cortar(i.get("loja") or "—", W_ * 0.3, 9), 9, False, PDF_MUT)
            doc.texto(DIR - 4, y, reto(brl(i["preco"])) if num(i.get("preco")) else "sem preço", 9, False, PDF_TXT, "direita")
        return y + 35  # o próximo cartão, a 22 do fim da última linha (a letra dele fica 13 embaixo do alto)

    y, inicio = [_cartao(doc, M, W_, COR, TINTA, "Relatório", linha)] * 2

    def titulo(y):  # logo embaixo do cartão do alto: o quadro do ícone sobe 13 acima da letra (os números começam no y)
        return y + 13 if y == inicio else y
    bs = {b["id"]: b for b in blocos(d, W_)}
    for c in cartoes:
        if c == "numeros":
            y = numeros(y)
        elif c in bs:
            y = grafico(bs[c], titulo(y))
        elif c == "itens" and itens and d["lista"]:
            y = lista(titulo(y))
    if y == inicio:
        doc.texto(M, y + 12, "Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões.", 9.5, False, PDF_MUT)
    _pe(doc, M, DIR, COR, TINTA)
    return doc.bytes()
