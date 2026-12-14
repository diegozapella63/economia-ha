"""A simulação da busca de itens do EconomIA: o catálogo (itens.json), as ofertas inventadas de cada cenário e o caminho
de verdade do servidor (busca_direta, busca_shopee, juntar_categorias, item_ofertas, dados_lista, marcas_nas_lojas),
com lojas falsas no lugar da internet. Usado pelos cenários (test_cenarios.py) e pela rodada ao vivo (ao_vivo.py).

As marcas das ofertas são inventadas (MARCAS); o catálogo só tem nomes genéricos. Nada aqui muda o server.py: as lojas
falsas entram pelo transporte (`http_json`, `_diretas_do_cep`, `shopee_produtos`), como as do tests/apoio.py.
"""
import hashlib
import json
import urllib.parse
import os
import re
import sys
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
TESTES = os.path.dirname(AQUI)
if TESTES not in sys.path:
    sys.path.insert(0, TESTES)

CATALOGO = os.path.join(AQUI, "itens.json")
CEP_TESTE = "01001000"  # o CEP dos exemplos (AGENTS.md: nunca dados da casa do dono)
MARCAS = ("Alvorix", "Bemtal", "Corvelo", "Dunalvi", "Estrevo", "Fazendix", "Gravelu", "Horizal")
LOJAS = {"sim-alfa": "Mercado Alfa", "sim-beta": "Mercado Beta", "sim-gama": "Mercado Gama"}
SECAO = {"mercearia": "Mercearia", "laticinios": "Frios e Laticínios", "carnes_frios": "Açougue e Frios", "hortifruti": "Hortifruti",
         "padaria": "Padaria", "bebidas": "Bebidas", "limpeza": "Limpeza", "lavanderia": "Lavanderia", "higiene": "Higiene",
         "beleza": "Beleza", "bebe": "Bebê", "pet": "Pet Shop", "utilidades": "Utilidades"}
MERCADO = {"mercearia", "laticinios", "carnes_frios", "hortifruti", "padaria", "bebidas"}  # onde o cosmético é armadilha
FORMAS = ("c", "cx", "x", "pack", "fardo")  # como a loja escreve uma caixa de N (veja txt_tam)


def norm(t):
    t = unicodedata.normalize("NFD", str(t)).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def slug(t, sep="-"):
    return re.sub(r"[^a-z0-9]+", sep, norm(t)).strip(sep)


def catalogo():
    with open(CATALOGO, encoding="utf-8") as f:
        return json.load(f)["itens"]


# ---------- tamanhos: o oráculo, escrito à parte do tamanho_nome do servidor ----------
TAM = re.compile(r"^(?:(\d+)\s*x\s*)?(\d+(?:,\d+)?)\s*(ml|l|kg|g|un|m)$", re.I)
UN = {"ml": ("L", 0.001), "l": ("L", 1), "g": ("kg", 0.001), "kg": ("kg", 1), "un": ("un", 1), "m": ("m", 1)}
ESCRITA = {"l": "L", "ml": "ml", "kg": "kg", "g": "g", "m": "m"}


def tam(txt):
    """"12x1 L" → {n: 12, cada: 1.0, u: "l", total: 12.0, unidade: "L"} (o total na unidade comum do app)."""
    m = TAM.match(str(txt).strip())
    if not m:
        raise ValueError("tamanho fora do formato: " + str(txt))
    n, cada, u = int(m.group(1) or 1), float(m.group(2).replace(",", ".")), m.group(3).lower()
    un, f = UN[u]
    return {"n": n, "cada": cada, "u": u, "total": round(n * cada * f, 4), "unidade": un}


def _q(v):
    return f"{v:g}".replace(".", ",")


def txt_cada(cada, u):
    if u == "un":
        return f"{_q(cada)} Unidade" + ("" if cada == 1 else "s")
    return _q(cada) + ESCRITA[u]


def txt_tam(t, forma="c"):
    """O tamanho como a loja escreve: "1L"; a caixa de N em cada forma ("1L c/ 12", "12x1L", "1L Pack 12 Unidades"…)."""
    c, n = txt_cada(t["cada"], t["u"]), t["n"]
    if n == 1:
        return c
    return {"c": f"{c} c/ {n}", "cx": f"{c} Caixa com {n}", "x": f"{n}x{c}", "pack": f"{c} Pack {n} Unidades",
            "fardo": f"Fardo {n} Unidades {c}"}[forma]


def leve_pague(t, n=3):
    """O "leve N pague N-1" de um tamanho avulso: o título e o tamanho esperado (N vezes)."""
    return f"{txt_cada(t['cada'], t['u'])} Leve {n} Pague {n - 1}", dict(t, n=t["n"] * n, total=round(t["total"] * n, 4))


def menor(t):
    """Um tamanho menor que o de sempre (a metade), para o Comparar tamanhos."""
    if t["n"] > 1:
        return dict(t, n=max(1, t["n"] // 2), total=round(t["total"] / t["n"] * max(1, t["n"] // 2), 4)) if t["n"] >= 2 else None
    meio = t["cada"] / 2
    if t["u"] == "un" and meio != int(meio):
        return None
    if t["u"] in ("l", "kg") and meio < 1:
        return dict(t, cada=meio * 1000, u="ml" if t["u"] == "l" else "g", total=round(t["total"] / 2, 4))
    return dict(t, cada=meio, total=round(t["total"] / 2, 4))


def mesma_medida(a, b):
    return a and b and a[1] == b[1] and abs(a[0] - b[0]) <= max(a[0], b[0]) * 0.011


# ---------- as ofertas inventadas ----------
def preco_base(it):
    h = int(hashlib.md5(it["nome"].encode("utf-8")).hexdigest()[:6], 16)
    return round(4 + (h % 2600) / 100, 2)


def preco_de(it, total, fator=1.0):
    """O preço de um tamanho: o grande sai mais barato por medida (o expoente 0,9)."""
    b = tam(it["base"])["total"]
    return round(preco_base(it) * (total / b) ** 0.9 * fator, 2)


def secao_certa(it):
    return SECAO[it["setor"]] + "/" + it["tipo"][:1].upper() + it["tipo"][1:]


def secao_ruim(it, nome):
    """A seção de um produto de outro tipo: uma palavra dele que o item não tem ("Leite de colônia" → Diversos/Colônia)."""
    ws_item = set(norm(it["nome"] + " " + it["tipo"]).split())
    for w in re.findall(r"[^\W\d_]{3,}", nome):
        if norm(w) not in ws_item and norm(w) not in ("para", "com", "sem", "sabor"):
            return "Diversos/" + w[:1].upper() + w[1:]
    return "Diversos/Outros"


def oferta(it, papel, titulo, preco, secao, marca, esperado=None, k=0, tag=""):
    return {"id": f"{slug(it['nome'])}-{papel}{'-' + slug(tag)[:24] if tag else ''}-{k}", "titulo": " ".join(titulo.split()),
            "preco": round(preco, 2), "secao": secao, "marca": marca, "papel": papel, "esperado": esperado}


def titulo_de(it, marca, t, forma="c", nome=None):
    return f"{nome or it['titulo']} {marca} {txt_tam(t, forma)}"


def certa(it, k, fator=1.0, nome=None, secao=True, papel="certo", t=None, forma="c"):
    """O produto do tipo do item, da marca k, no tamanho t (o de sempre, sem t), pelo preço do tamanho vezes o fator."""
    t = t or tam(it["base"])
    return oferta(it, papel, titulo_de(it, MARCAS[k % len(MARCAS)], t, forma=forma, nome=nome), preco_de(it, t["total"], fator),
                  secao_certa(it) if secao else None, MARCAS[k % len(MARCAS)], (t["total"], t["unidade"]), k,
                  tag=f"{forma}-{_q(t['n'])}x{_q(t['cada'])}{t['u']}" if t["n"] > 1 or t["total"] != tam(it["base"])["total"] else "")


def ruins(it, catalogo_todo=None):
    """[(papel, nome)]: as armadilhas, os cosméticos (num item de mercado) e o produto de outro tipo."""
    out = [("armadilha", a) for a in it.get("armadilhas") or []]
    if it["setor"] in MERCADO:
        out += [("cosmetico", c) for c in it.get("cosmeticos") or []]
    o = outro_tipo(it, catalogo_todo) if catalogo_todo else None
    if o:
        out.append(("outro", o))
    return out


def _cabeca(tipo):
    ws = tipo.split()
    a, _, b = ws[0].partition("-")
    return a, ([b.replace("-", " ")] if b else []) + ws[1:]


def _bate(a, b):
    return a == b or (len(a) >= 4 and len(b) >= 4 and (a.startswith(b) or b.startswith(a)))


def outro_tipo(it, catalogo_todo):
    """Um produto de outro tipo do mesmo setor com as outras palavras do item ("Lava-louças em pó" → "Saponáceo louças em
    pó"; "Leite" → "Iogurte de leite"): a cabeça de outro item do setor, na mesma medida, que o item não usa."""
    ws_item = set(norm(it["nome"] + " " + it["tipo"]).split())
    _, resto = _cabeca(it["tipo"])
    un = tam(it["base"])["unidade"]
    cands = []
    for o in catalogo_todo:
        if o is it or o["setor"] != it["setor"] or tam(o["base"])["unidade"] != un:
            continue
        cab, _ = _cabeca(o["tipo"])
        if any(_bate(norm(cab), w) for w in ws_item) or len(norm(cab)) < 3:
            continue
        cands.append(cab)
    if not cands:
        return None
    cands = sorted(set(cands))
    cab = cands[int(hashlib.md5(it["nome"].encode("utf-8")).hexdigest()[:4], 16) % len(cands)]
    cab = cab[:1].upper() + cab[1:]
    return f"{cab} {' '.join(resto)}" if resto else f"{cab} de {it['tipo']}"


def ruim(it, papel, nome, k, fator):
    t = tam(it["base"])
    return oferta(it, papel, f"{nome} {MARCAS[k % len(MARCAS)]} {txt_tam(t)}", preco_de(it, t["total"], fator), secao_ruim(it, nome),
                  MARCAS[k % len(MARCAS)], None, k, tag=nome)


def sem_tamanho(it, k, fator):
    return oferta(it, "sem_tamanho", f"{it['titulo']} {MARCAS[k % len(MARCAS)]}", preco_de(it, tam(it["base"])["total"], fator),
                  secao_certa(it), MARCAS[k % len(MARCAS)], None, k)


def digitado(it):
    """O item como a pessoa digita depressa: o `digitado` do catálogo ou sem acento e sem hífen. None se não muda."""
    if it.get("digitado"):
        return it["digitado"]
    d = unicodedata.normalize("NFD", it["nome"]).encode("ascii", "ignore").decode("ascii").replace("-", " ").lower()
    d = " ".join(d.split())
    return d if d != " ".join(it["nome"].lower().split()) else None


def titulos_do_item(it, catalogo_todo):
    """Todos os nomes de produto que a simulação mostra para o item (o vocabulário das lojas falsas)."""
    out = []
    t = tam(it["base"])
    for m in MARCAS:
        for nome in [it["titulo"]] + [it[k] for k in ("sinonimo", "abreviado") if it.get(k)]:
            out.append(titulo_de(it, m, t, nome=nome))
        for papel, nome in ruins(it, catalogo_todo):
            out.append(f"{nome} {m} {txt_tam(t)}")
    return out


# ---------- as lojas falsas ligadas ao servidor ----------
def casa_termo(termo, titulo):
    """A busca de mentira do site: o produto com alguma palavra do termo (a raiz de 4 letras: "açúcar" traz o refinado e o
    mascavo, "café" traz a cafeteira), como a busca de texto das lojas."""
    raizes = {w[:4] for w in norm(termo).split() if len(w) >= 3 and not w[0].isdigit()}
    return not raizes or bool(raizes & {w[:4] for w in norm(titulo).split()})


class Simulador:
    """Liga as lojas falsas ao módulo do servidor (o transporte) e roda o caminho de verdade de uma busca de item."""

    def __init__(self, S):
        from apoio import prod
        self.S, self.prod = S, prod
        self.lojas, self.shopee = {}, None
        for k, nome in LOJAS.items():
            S.VTEX_ACHADAS[k] = {"nome": nome, "site": f"https://{k}.exemplo", "categoria": "mercados"}
        self.cats = {}
        S.http_json = self._http_json
        S._diretas_do_cep = self._diretas
        S.shopee_pronta = lambda: self.shopee is not None
        S.shopee_produtos = lambda termo, limite=20: [x for x in self.shopee or [] if casa_termo(termo, x["productName"])][:limite]
        # o que a busca de um item aprende (códigos de barras, seções, parecidos, onde procurou) fica na memória: o mesmo
        # JSON, sem o disco (cada cenário começa do zero, e milhares de cenários não gravam milhares de arquivos)
        self.memoria = {getattr(S, k): None for k in ("CASADOS", "PARECIDOS", "PROCURADOS") if hasattr(S, k)}
        ler, gravar = S.ler_json, S.gravar_json

        def ler_json(path, padrao=None):
            if path in self.memoria:
                v = self.memoria[path]
                return json.loads(v) if v is not None else padrao
            return ler(path, padrao)

        def gravar_json(path, dado, modo=None):
            if path in self.memoria:
                self.memoria[path] = json.dumps(dado, ensure_ascii=False)
                return
            return gravar(path, dado, modo)
        S.ler_json, S.gravar_json = ler_json, gravar_json

    def semear(self, catalogo_todo):
        """O vocabulário das lojas (o que uma casa de verdade já viu nas buscas): todos os nomes da simulação."""
        nomes = [n for it in catalogo_todo for n in titulos_do_item(it, catalogo_todo)]
        self.S.aprende_nomes(nomes, MARCAS)
        self.S.stats_vocab()
        return len(nomes)

    def _http_json(self, url, timeout=15):
        for k in LOJAS:
            if url.startswith(f"https://{k}.exemplo/"):
                if "/intelligent-search/product_search/" in url:
                    # como a busca do site: o produto com alguma palavra do termo (a raiz de 4 letras: "açúcar" traz
                    # o refinado e o mascavo, "café" traz a cafeteira); o termo com marca ou variante traz o resto também
                    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("query", [""])[0]
                    return {"products": [p for p in self.lojas.get(k) or [] if casa_termo(q, p["productName"])]}
                return [{"id": "sim1", "sellers": [{"id": "1", "name": LOJAS[k]}]}]
        raise OSError("fora da simulação: " + url[:80])

    def _diretas(self, cfg, cats, todas):
        for k in LOJAS:
            if k in self.lojas and k in todas:
                yield k, todas[k], self.cats.get(k, "mercados"), "sim1", ""

    def _vtex(self, o):
        return self.prod(o["titulo"], o["preco"], secao=o.get("secao"), marca=o["marca"], link=f"/sim-{o['id']}/p")

    def _no(self, o):
        return {"productName": o["titulo"], "priceMin": str(o["preco"]), "ratingStar": "4.8",
                "productLink": f"https://shopee.exemplo/sim-{o['id']}"}

    def cfg(self, item):
        return {"cep": CEP_TESTE, "categorias": ["mercados", "online"], "lista": [{"produto": item}],
                "online": {"marketplaces": ["mercadolivre", "amazon", "shopee", "aliexpress"]}}

    def limpar(self):
        """Cada cenário começa sem o que o anterior ensinou (códigos de barras, seções e parecidos)."""
        for k in self.memoria:
            self.memoria[k] = None

    def ligar(self, lojas, shopee=None):
        self.cats = {}
        self.lojas = {k: [self._vtex(o) for o in ofs] for k, ofs in lojas.items()}
        self.shopee = [self._no(o) for o in shopee] if shopee is not None else None

    def buscar(self, item, lojas, shopee=None, relaxar=True, categorias=None):
        """A busca de um item (o Buscar item: busca direta com a busca solta, mais a Shopee) até o que a tela recebe.
        categorias: {loja: "farmacias" ou "petshops"} para a loja que faz o papel da farmácia ou do pet shop (as outras são
        mercados): cada categoria tem o seu tamanho de sempre, como no app."""
        S = self.S
        self.limpar()
        self.ligar(lojas, shopee)
        self.cats = dict(categorias or {})
        cfg = self.cfg(item)
        res = S.busca_direta(cfg, [item], tuple(dict.fromkeys(["mercados"] + list(self.cats.values()))), relaxar=relaxar)
        if shopee is not None:
            res += S.busca_shopee(cfg, [item])
        return Resultado(S, item, cfg, res)

    def marcas(self, item, lojas):
        """O Escolher a marca (1.110.0): as linhas de marcas_nas_lojas, ou None sem a função."""
        if not hasattr(self.S, "marcas_nas_lojas"):
            return None
        self.limpar()
        self.ligar(lojas)
        return self.S.marcas_nas_lojas(self.cfg(item), item, ("mercados",))[0]


ID = re.compile(r"sim-([a-z0-9_-]+?)(?:/p)?$")


def id_de(link):
    m = ID.search(str(link or ""))
    return m.group(1) if m else None


class Resultado:
    """O que a busca deixou para a tela: o preço de cada loja (com o id da oferta), os outros tamanhos, a base, os parecidos
    e, pelo dados_lista, o mais barato e a economia."""

    def __init__(self, S, item, cfg, res):
        self.item = item
        cats = [c for c, _ in res]
        self.rede = {r["id"]: r["nome"] for c in cats for r in c.get("redes") or []}
        ent = S.juntar_categorias([p for _, p in res]).get(item)
        io = S.item_ofertas(item, ent) if ent else None
        self.base = (io or {}).get("base")
        self.precos, self.tamanhos = [], []
        # 1.110.0: o preço "à parte" (sem tamanho, ou fora do comum: um kit) fica fora do mais barato e da economia da tela
        self.a_parte = {self.rede.get(r, r): m for r, m in ((io or {}).get("a_parte") or {}).items()}
        if io:
            links = io.get("links") or {}
            for rid, v in io["precos"].items():
                self.precos.append({"loja": self.rede.get(rid, rid), "preco": S.valor_total(v), "id": id_de(links.get(rid)),
                                    "a_parte": self.a_parte.get(self.rede.get(rid, rid))})
            for t in io.get("tamanhos") or []:
                self.tamanhos.append({"loja": self.rede.get(t["rede"], t["rede"]), "quantidade": t["quantidade"], "preco": t["preco"],
                                      "id": id_de(t.get("fonte")), "unidade": (self.base or {}).get("unidade")})
        of = {"categorias": cats, "lista": [io] if io else []}
        itens, _ = S.dados_lista(cfg, of)
        self.dl = itens[0] if itens else {}
        self.economia = self.dl.get("economia")
        self.parecido = list((S.ler_json(S.PARECIDOS, {}) or {}).get(norm(item)) or [])

    def ids(self):
        return {p["id"] for p in self.precos} | {t["id"] for t in self.tamanhos}

    def lojas(self):
        return {p["loja"] for p in self.precos}

    def resumo(self):
        ps = "; ".join(f"{p['loja']} R$ {p['preco']:.2f} ({p['id']}{', à parte: ' + p['a_parte'] if p['a_parte'] else ''})"
                       for p in self.precos) or "nenhum preço"
        ts = "; ".join(f"{t['loja']} {t['quantidade']:g} {t['unidade']} ({t['id']})" for t in self.tamanhos)
        return f"preços: {ps}" + (f" | tamanhos: {ts}" if ts else "") + (f" | parecido em {', '.join(self.parecido)}" if self.parecido else "")


# ---------- o juiz do tipo (para a rodada ao vivo: independente do casamento do app) ----------
def _raiz(w):
    return w[:-2] if w.endswith("es") and len(w) > 5 else w[:-1] if w.endswith("s") and len(w) > 3 else w


def _tem(w, pp):
    """A palavra está no nome? A raiz igual ou, de 6 letras para cima, as 5 primeiras ("recheado" e "recheio")."""
    r = _raiz(w)
    return any(_raiz(x) == r or (len(w) >= 6 and len(x) >= 6 and x[:5] == w[:5]) for x in pp)


def frase_em(frase, texto):
    """A frase (as palavras dela, em ordem, sem as de ligação) está no texto?"""
    f = [_raiz(w) for w in norm(frase).split() if w not in ("de", "da", "do", "para", "com", "em", "e", "a", "o")]
    t = [_raiz(w) for w in norm(texto).split() if w not in ("de", "da", "do", "para", "com", "em", "e", "a", "o")]
    return bool(f) and any(t[i:i + len(f)] == f for i in range(len(t) - len(f) + 1))


def mesmo_tipo(it, nome):
    """O produto é do tipo do item? As palavras do tipo (ou do sinônimo) no começo do nome, sem uma armadilha nem um
    cosmético do catálogo no nome. É um juiz à parte, só para o relatório ao vivo (não é o casamento do app)."""
    if armadilha_em(it, nome):
        return False
    pp = norm(nome).split()
    for tipo in [it["tipo"]] + [it[k] for k in ("sinonimo", "abreviado") if it.get(k)]:
        ws = [w for w in norm(tipo).split() if w not in LIGA]
        if ws and any(_raiz(ws[0]) == _raiz(x) for x in pp[:2]) and all(_tem(w, pp) for w in ws[1:]):
            return True
    return False


LIGA = ("de", "da", "do", "para", "com", "em", "e", "sem", "a", "o")


def armadilha_em(it, nome):
    """A armadilha, o cosmético ou o outro tipo do catálogo cujas palavras estão todas no nome (e que não é o próprio tipo)."""
    pp = norm(nome).split()
    for papel, r in ruins(it):
        ws = [w for w in norm(r).split() if w not in LIGA]
        if ws and all(_tem(w, pp) for w in ws) and not frase_em(r, it["tipo"]):
            return r
    return None
