"""Rodada ao vivo da busca de itens do EconomIA: roda à mão, nunca no CI (pede às lojas de verdade).

    python tests/simulacao/ao_vivo.py --cep 01001-000 [--saida PASTA] [--itens 40] [--setor limpeza] [--vtex nome=https://site]

Só as lojas com busca no site (sem IA): as fixas do app (LOJAS_DIRETAS), as redes conhecidas (SITES_REDES) que passam no
mesmo teste do app (testa_site: o robots.txt deixa e o site é VTEX) e atendem o CEP, e as que vierem em --vtex. A Shopee e
o AliExpress pedem as chaves do dono, que só ficam no servidor dele: aqui não são consultados (o relatório diz isso).

Cada item do itens.json passa pelo caminho de verdade (busca_direta com a busca solta, juntar_categorias, item_ofertas), e
um juiz à parte (gerador.mesmo_tipo) diz se o que o app escolheu é do tipo do item. O CEP vem só pela linha de comando:
não fica em arquivo do repositório. As respostas das lojas ficam guardadas em <saida>/cache (a segunda rodada não pede de
novo), e o relatório sai em <saida>/relatorio_<data>.json e .md.

Educado com as lojas: no máximo --conc pedidos ao mesmo tempo (4), uma pausa entre eles e o robots.txt de cada site.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import statistics
import sys
import tempfile
import threading
import time
import urllib.parse
from collections import Counter
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.dirname(AQUI)
APP = os.path.join(os.path.dirname(TESTS), "economia", "app")
if TESTS not in sys.path:
    sys.path.insert(0, TESTS)

from simulacao import gerador as G  # noqa: E402

FARMACIAS = {"raia", "drogasil", "pague menos", "nissei", "panvel", "catarinense", "sao joao", "farmasesi", "sesi"}
PET = {"cobasi", "petz"}
CATS = ("mercados", "farmacias", "petshops")
SEM_CHAVE = ("Shopee", "AliExpress", "Mercado Livre")  # pedem as chaves do dono: só no servidor dele
KIT = 3  # o preço por medida acima de 3 vezes a mediana do tipo: kit ou caixa
FLAGS = {
    "sem_resultado": "nenhuma loja trouxe nada que o app aceitasse",
    "sem_mesmo_tipo": "o app aceitou produtos, mas nenhum do tipo do item",
    "so_parecido": "só parecidos (a busca solta), em todas as lojas",
    "tipo_errado": "o preço escolhido numa loja (que conta no mais barato e na economia) é de outro tipo de produto",
    "outro_tipo_a_parte": "um produto de outro tipo aparece à parte (sem tamanho ou fora do comum) numa loja",
    "armadilha_aceita": "o preço escolhido é uma armadilha do catálogo (outro produto com uma palavra do item)",
    "preco_de_kit": "o preço por medida escolhido passa de 3 vezes a mediana do tipo (kit ou caixa no lugar do avulso)",
    "tamanho_desconhecido": "o preço escolhido (que conta) é de um produto sem tamanho no nome",
    "uma_fonte": "o tipo do item em uma só loja",
    "perdeu": "a loja mostrou o tipo do item e o app não aceitou nenhum",
    "sem_atacado": "a loja mostrou a embalagem grande do tipo e ela não está no Comparar tamanhos",
    "erro_interno": "a busca do app quebrou numa loja (exceção no busca_direta: a loja fica sem preço para o item)",
    "economia_inflada": "a economia compara preços do mesmo tamanho com o mais caro passando de 2,5 vezes o mais barato",
}


def carregar_servidor(dados):
    """O server.py do repositório, com a pasta de dados da rodada (sem tocar na do app) e sem o Home Assistant."""
    os.makedirs(dados, exist_ok=True)
    os.environ.update({"OFERTAS_DATA": dados, "OFERTAS_MEDIA": os.path.join(dados, "media"), "OFERTAS_SHARE": os.path.join(dados, "share"),
                       "OFERTAS_HA_API": "http://127.0.0.1:9/api", "OFERTAS_HA_WS": "ws://127.0.0.1:9/websocket"})
    for k in ("OFERTAS_VTEX_TESTE", "OFERTAS_SHOPEE_API", "OFERTAS_ML_API", "SUPERVISOR_TOKEN", "HASSIO_TOKEN"):
        os.environ.pop(k, None)
    if APP not in sys.path:
        sys.path.insert(0, APP)
    import server as S  # noqa: E402
    S.log = LOG.append
    return S


LOG = []


class Rede:
    """O http_json do app com o robots.txt, o limite de pedidos, a pausa e as respostas guardadas em disco."""

    def __init__(self, S, pasta, conc, pausa):
        self.S, self.pasta, self.pausa = S, pasta, pausa
        self.orig = S.http_json
        self.sem = threading.BoundedSemaphore(conc)
        self.robots, self.trava = {}, threading.Lock()
        self.conta = Counter()
        os.makedirs(pasta, exist_ok=True)
        S.http_json = self.http_json

    def _arq(self, url):
        k = hashlib.sha1(url.encode("utf-8")).hexdigest()
        return os.path.join(self.pasta, k[:2], k + ".json")

    def regras(self, origem):
        with self.trava:
            if origem in self.robots:
                return self.robots[origem]
        try:
            txt = self.S.pagina_txt(origem + "/robots.txt")
        except Exception as e:  # noqa: BLE001
            txt = "" if getattr(e, "code", None) == 404 else None
        r = self.S.robots_regras(txt) if txt is not None else None
        with self.trava:
            self.robots[origem] = r
        return r

    def permite(self, url):
        sp = urllib.parse.urlsplit(url)
        r = self.regras(f"{sp.scheme}://{sp.netloc}")
        return r is not None and self.S.robots_permite(r, sp.path + (("?" + sp.query) if sp.query else ""))

    def http_json(self, url, timeout=15):
        arq = self._arq(url)
        try:
            with open(arq, encoding="utf-8") as f:
                d = json.load(f)
            self.conta["cache"] += 1
            if "erro" in d:
                raise OSError(d["erro"])
            return d["dado"]
        except (OSError, ValueError) as e:
            if os.path.exists(arq) and isinstance(e, OSError) and not isinstance(e, FileNotFoundError):
                raise
        if not self.permite(url):
            self.conta["robots"] += 1
            raise OSError("o robots.txt do site não deixa")
        with self.sem:
            time.sleep(self.pausa)
            try:
                dado = self.orig(url, timeout)
                self.conta["rede"] += 1
            except Exception as e:  # noqa: BLE001
                self.conta["erro"] += 1
                code = getattr(e, "code", None)
                if code in (400, 404):  # a resposta é essa mesma: guarda
                    self._grava(arq, {"url": url, "erro": f"HTTP {code}"})
                raise
        self._grava(arq, {"url": url, "dado": dado})
        return dado

    def _grava(self, arq, d):
        os.makedirs(os.path.dirname(arq), exist_ok=True)
        tmp = arq + f".{threading.get_ident()}"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
        os.replace(tmp, arq)


class Captura:
    """O que a busca de um item viu: os resultados crus de cada loja e os candidatos que o app aceitou."""

    def __init__(self, S):
        self.S, self.crus, self.aceitos, self.erros = S, {}, {}, Counter()
        vtex, montar = S.busca_vtex, S.montar_item

        def busca_vtex(chave, termo, regiao, count=12, facetas=None):
            try:
                res = vtex(chave, termo, regiao, count, facetas)
            except Exception:
                self.erros[chave] += 1
                raise
            self.crus.setdefault(chave, []).append((termo, res))
            return res

        def montar_item(nome, por_rede, *a, **kw):
            for loja, cands in por_rede.items():
                self.aceitos.setdefault(loja, []).extend(cands)
            return montar(nome, por_rede, *a, **kw)
        S.busca_vtex, S.montar_item = busca_vtex, montar_item

    def limpar(self):
        self.crus, self.aceitos, self.erros = {}, {}, Counter()


def por_medida(preco, tam):
    return round(preco / tam[0], 4) if tam and tam[0] else None


def lojas_da_rodada(S, rede, cep, extras):
    """{chave: loja} das lojas com busca no site que atendem o CEP e deixam consulta, e o que aconteceu com cada uma."""
    for k, url in extras:
        S.VTEX_ACHADAS[k] = {"nome": k.title(), "site": url.rstrip("/"), "categoria": "mercados", "fixa": True}
    fixas = {v["site"] for v in S.LOJAS_DIRETAS.values()}
    for nome, site in S.SITES_REDES.items():
        if site in fixas or any(v.get("site") == site for v in S.VTEX_ACHADAS.values()):
            continue
        k = nome.replace(" ", "-")
        S.VTEX_ACHADAS[k] = {"nome": nome.title(), "site": site, "fixa": True,
                             "categoria": "farmacias" if nome in FARMACIAS else "petshops" if nome in PET else "mercados"}
    estado = {}
    for k, loja in list(S.todas_diretas().items()):
        e = {"nome": loja["nome"], "site": loja["site"], "categoria": loja.get("categoria") or "mercados"}
        if rede.regras(loja["site"]) is None:
            e["estado"] = "robots.txt não respondeu"
        elif not all(S.robots_permite(rede.regras(loja["site"]), c) for c in S.CAMINHOS_VTEX):
            e["estado"] = "o robots.txt não deixa a busca"
        else:
            try:
                reg, unidade = S.regiao_direta(k, cep)
                e["estado"] = "atende" if reg else "não atende o CEP"
                e["unidade"] = unidade or None
            except Exception as ex:  # noqa: BLE001
                e["estado"] = f"não respondeu ({type(ex).__name__})"
        if e["estado"] != "atende":
            S.VTEX_ACHADAS.pop(k, None)
            S.LOJAS_DIRETAS.pop(k, None)
        estado[k] = e
    return estado


def aquecer(S, itens, lojas, cep, conc):
    """A primeira busca de cada item em cada loja, até --conc ao mesmo tempo: guarda as respostas e ensina o vocabulário."""
    regs = {k: S.regiao_direta(k, cep)[0] for k in lojas}
    tarefas = [(k, it["nome"]) for it in itens for k in lojas]
    feitos = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=conc) as ex:
        for f in concurrent.futures.as_completed([ex.submit(_um, S, k, n, regs[k]) for k, n in tarefas]):
            feitos += 1
            if feitos % 100 == 0:
                print(f"  aquecendo: {feitos}/{len(tarefas)}", flush=True)
            f.result()
    if hasattr(S, "stats_vocab"):
        S.stats_vocab()


def _um(S, k, nome, reg):
    try:
        S.busca_vtex(k, nome, reg)
    except Exception:  # noqa: BLE001
        pass


def julgar(S, it, cap, io, lojas, nomes_loja, log=()):
    """O relatório de um item: cada loja (respondeu, vazia, erro), o melhor do tipo em cada uma e as bandeiras."""
    links = (io or {}).get("links") or {}
    rede_nome = {}
    a_parte = (io or {}).get("a_parte") or {}
    par = set((S.ler_json(S.PARECIDOS, {}) or {}).get(S.norm(it["nome"])) or [])
    escolhido = {}
    for rid, v in ((io or {}).get("precos") or {}).items():
        link = links.get(rid)
        loja = next((n for n, cs in cap.aceitos.items() if any(c.get("link") == link for c in cs)), None)
        c = next((c for c in cap.aceitos.get(loja) or [] if c.get("link") == link), None)
        if loja and c:
            rede_nome[rid] = loja
            escolhido[loja] = {"nome": c["nome"], "preco": S.valor_total(v), "tam": c.get("tam"), "secao": c.get("secao"),
                               "a_parte": a_parte.get(rid), "parecido": loja in par, "link": link}
    fontes, flags, medidas = {}, [], []
    tipo_em = []
    for k in lojas:
        nome = nomes_loja[k]
        crus = [c for _, res in cap.crus.get(k) or [] for c in res]
        uniq = {c["link"]: c for c in crus}.values()
        do_tipo = [c for c in uniq if G.mesmo_tipo(it, c["nome"])]
        medidas += [por_medida(c["preco"], c["tam"]) for c in do_tipo if c.get("tam") and c["tam"][1] == (G.tam(it["base"])["unidade"])]
        aceitos = cap.aceitos.get(nome) or []
        estado = "erro" if cap.erros.get(k) and not crus else "achou" if aceitos else "vazia" if not crus else "nada aceito"
        f = {"estado": estado, "crus": len(list(uniq)), "crus_do_tipo": len(do_tipo), "aceitos": len(aceitos)}
        aceitos_tipo = [c for c in aceitos if G.mesmo_tipo(it, c["nome"])]
        if aceitos_tipo:
            b = min(aceitos_tipo, key=lambda c: por_medida(c["preco"], c.get("tam")) or 1e9)
            f["melhor_do_tipo"] = {"nome": b["nome"], "preco": b["preco"], "tam": b.get("tam"), "por_medida": por_medida(b["preco"], b.get("tam"))}
        if nome in escolhido:
            e = escolhido[nome]
            f["escolhido"] = {x: e[x] for x in ("nome", "preco", "tam", "a_parte", "parecido")}
            e["do_tipo"] = f["escolhido"]["do_tipo"] = G.mesmo_tipo(it, e["nome"])
            if e["do_tipo"] and not e["a_parte"] and not e["parecido"]:
                tipo_em.append(nome)
        if do_tipo and not aceitos_tipo:
            try:
                rec = S.casa_lista(it["nome"], [c["busca_em"] for c in do_tipo])
            except Exception as e:  # noqa: BLE001
                rec, f["casa_lista_quebrou"] = [False] * len(do_tipo), f"{type(e).__name__}: {e}"
            f["perdeu"] = {"exemplos": [c["nome"] for c in do_tipo[:3]],
                           "por": "aceitou outro tipo e não este" if aceitos else
                           "casa_lista recusou" if not any(rec) else "filtra_secao tirou (seção ou código de barras)",
                           "casa_lista_aceita": [c["nome"] for c, ok in zip(do_tipo, rec) if ok][:3]}
            flags.append("perdeu")
        if do_tipo and it.get("atacado"):
            maior_cru = max((c for c in do_tipo if c.get("tam")), key=lambda c: c["tam"][0], default=None)
            base = G.tam(it["base"])
            if maior_cru and maior_cru["tam"][1] == base["unidade"] and maior_cru["tam"][0] >= 2 * base["total"]:
                ts = [t for t in (io or {}).get("tamanhos") or [] if rede_nome.get(t.get("rede")) == nome or t.get("fonte") == maior_cru["link"]]
                if not any(abs(t["quantidade"] - maior_cru["tam"][0]) < 1e-6 for t in (io or {}).get("tamanhos") or []):
                    f["sem_atacado"] = {"nome": maior_cru["nome"], "tam": maior_cru["tam"], "comparar": [(t["quantidade"], t.get("preco")) for t in ts][:4]}
                    flags.append("sem_atacado")
        f["categoria"] = lojas[k]["categoria"]
        erro = next((m.split("': ", 1)[1] for m in log if m.startswith(f"busca direta {nome} '{it['nome']}': ")), None)
        if erro:  # a busca do app quebrou nesta loja (o busca_direta segue com as outras)
            f["erro_interno"] = erro[:160]
            flags.append("erro_interno")
        fontes[nome] = f
    medidas = [m for m in medidas if m]
    mediana = statistics.median(medidas) if medidas else None
    for loja, e in escolhido.items():
        if not e["do_tipo"] and e["a_parte"]:
            flags.append("outro_tipo_a_parte")
        elif not e["do_tipo"]:
            flags.append("tipo_errado")
            arm = G.armadilha_em(it, e["nome"])
            if arm:
                flags.append("armadilha_aceita")
                fontes[loja]["armadilha"] = arm
        if not e["tam"] and not e["a_parte"]:
            flags.append("tamanho_desconhecido")
        pm = por_medida(e["preco"], e["tam"])
        if pm and mediana and pm > KIT * mediana and not e["a_parte"]:
            flags.append("preco_de_kit")
            fontes[loja]["kit"] = {"por_medida": pm, "mediana": round(mediana, 4)}
    if not escolhido:
        flags.append("sem_resultado")
    elif not any(e["do_tipo"] and not e["a_parte"] for e in escolhido.values()):
        flags.append("sem_mesmo_tipo")
    ps = [e["preco"] for e in escolhido.values() if not e["a_parte"]]
    if len(ps) > 1 and max(ps) > 2.5 * min(ps):
        flags.append("economia_inflada")
    if escolhido and all(e["parecido"] for e in escolhido.values()):
        flags.append("so_parecido")
    if len(tipo_em) == 1:
        flags.append("uma_fonte")
    return {"nome": it["nome"], "setor": it["setor"], "base_app": (io or {}).get("base"), "fontes": fontes,
            "tipo_em": tipo_em, "flags": sorted(set(flags)),
            "economia": _economia(escolhido), "tamanhos": [(t["quantidade"], t.get("preco")) for t in (io or {}).get("tamanhos") or []][:6]}


def _economia(escolhido):
    ps = [e["preco"] for e in escolhido.values() if not e["a_parte"]]
    return round(max(ps) - min(ps), 2) if len(ps) > 1 else None


def padroes(rel):
    """Os padrões de falha mais comuns: a bandeira e, quando dá, o porquê (o mesmo porquê junta itens diferentes)."""
    pad = Counter()
    ex = {}
    for r in rel:
        for fl in r["flags"]:
            subs = []
            for loja, f in r["fontes"].items():
                cat = {"farmacias": "farmácia", "petshops": "pet shop"}.get(f.get("categoria"), "mercado")
                if fl == "perdeu" and f.get("perdeu"):
                    subs.append(f["perdeu"]["por"])
                if fl == "armadilha_aceita" and f.get("armadilha"):
                    subs.append("armadilha")
                e = f.get("escolhido")
                if fl in ("tipo_errado", "outro_tipo_a_parte") and e and not e["do_tipo"] and bool(e["a_parte"]) == (fl != "tipo_errado"):
                    subs.append(("parecido" if e["parecido"] else "casamento firme") + " em " + cat)
                if fl == "erro_interno" and f.get("erro_interno"):
                    subs.append(f["erro_interno"].split(":")[0][:40])
                if fl == "tamanho_desconhecido" and e and not e["tam"] and not e["a_parte"]:
                    subs.append(cat)
            for s in set(subs) or {""}:
                k = fl + (f" ({s})" if s else "")
                pad[k] += 1
                ex.setdefault(k, []).append(r["nome"])
    return [{"padrao": k, "itens": n, "exemplos": ex[k][:8]} for k, n in pad.most_common()]


def markdown(dado):
    t = dado["totais"]
    out = [f"# Busca de itens ao vivo — {dado['gerado_em'][:16]}", "",
           f"Itens: {t['itens']} · com o tipo do item em 2 ou mais lojas: {t['dois_ou_mais_pct']}% · em 1: {t['uma_pct']}% · "
           f"em nenhuma: {t['nenhuma_pct']}%", "", "## Lojas", ""]
    for k, e in dado["lojas"].items():
        out.append(f"- {e['nome']} ({e['categoria']}): {e['estado']}")
    out.append(f"- {', '.join(SEM_CHAVE)}: não consultados (as chaves ficam só no servidor do dono)")
    out += ["", f"Pedidos: {dict(dado['pedidos'])}", "", "## Bandeiras", ""]
    for k, n in t["por_flag"].items():
        out.append(f"- **{k}** ({n}): {FLAGS.get(k, '')}")
    out += ["", "## Padrões de falha", ""]
    for p in dado["padroes"][:25]:
        out.append(f"- {p['padrao']}: {p['itens']} itens — {', '.join(p['exemplos'])}")
    out += ["", "## Exemplos", ""]
    for r in dado["itens"]:
        if not r["flags"]:
            continue
        linhas = []
        for loja, f in r["fontes"].items():
            e = f.get("escolhido")
            s = f"{loja}: {f['estado']}"
            if e:
                s += f", escolheu «{e['nome']}» R$ {e['preco']:.2f}" + (" (parecido)" if e["parecido"] else "") + (f" (à parte: {e['a_parte']})" if e["a_parte"] else "")
            if f.get("perdeu"):
                s += f"; perdeu «{f['perdeu']['exemplos'][0]}» ({f['perdeu']['por']})"
            if f.get("sem_atacado"):
                s += f"; sem o grande «{f['sem_atacado']['nome']}»"
            linhas.append(s)
        out.append(f"- **{r['nome']}** [{', '.join(r['flags'])}]: " + " | ".join(linhas))
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cep", required=True, help="o CEP da rodada (só aqui: não vai para arquivo nenhum do repositório)")
    ap.add_argument("--saida", default=os.path.join(tempfile.gettempdir(), "economia_simulacao"))
    ap.add_argument("--itens", type=int, default=0, help="só os N primeiros itens (0: todos)")
    ap.add_argument("--setor", action="append", default=[], help="só os itens deste setor (pode repetir)")
    ap.add_argument("--vtex", action="append", default=[], help="nome=https://site: outra loja VTEX para a rodada")
    ap.add_argument("--conc", type=int, default=4)
    ap.add_argument("--pausa", type=float, default=0.25)
    ap.add_argument("--sem-redes", action="store_true", help="só as lojas fixas do app e as de --vtex")
    a = ap.parse_args(argv)
    cep = re.sub(r"\D", "", a.cep)
    if len(cep) != 8:
        ap.error("CEP com 8 números")
    a.conc = max(1, min(a.conc, 4))
    os.makedirs(a.saida, exist_ok=True)
    S = carregar_servidor(os.path.join(a.saida, "dados"))
    rede = Rede(S, os.path.join(a.saida, "cache"), a.conc, a.pausa)
    if a.sem_redes:
        S.SITES_REDES = {}
    extras = [tuple(x.split("=", 1)) for x in a.vtex if "=" in x]
    t0 = time.time()
    estado = lojas_da_rodada(S, rede, cep, extras)
    lojas = {k: e for k, e in estado.items() if e["estado"] == "atende"}
    print("lojas:", {e["nome"]: e["estado"] for e in estado.values()}, flush=True)
    itens = [it for it in G.catalogo() if not a.setor or it["setor"] in a.setor]
    itens = itens[:a.itens] if a.itens else itens
    if not lojas:
        print("nenhuma loja com busca no site atende o CEP")
        return 1
    print(f"{len(itens)} itens em {len(lojas)} lojas; aquecendo (até {a.conc} pedidos ao mesmo tempo)", flush=True)
    aquecer(S, itens, lojas, cep, a.conc)
    cap = Captura(S)
    nomes_loja = {k: S.todas_diretas()[k]["nome"] for k in lojas}
    rel = []
    for i, it in enumerate(itens, 1):
        cap.limpar()
        n_log = len(LOG)
        for arq in (S.PARECIDOS, S.CASADOS):
            try:
                os.remove(arq)
            except OSError:
                pass
        cfg = {"cep": cep, "categorias": list(CATS), "lista": [{"produto": it["nome"]}]}
        try:
            res = S.busca_direta(cfg, [it["nome"]], CATS, relaxar=True)
            ent = S.juntar_categorias([p for _, p in res]).get(it["nome"])
            io = S.item_ofertas(it["nome"], ent) if ent else None
        except Exception as e:  # noqa: BLE001
            rel.append({"nome": it["nome"], "setor": it["setor"], "erro": f"{type(e).__name__}: {e}", "flags": ["erro"], "fontes": {}})
            continue
        rel.append(julgar(S, it, cap, io, lojas, nomes_loja, LOG[n_log:]))
        if i % 25 == 0:
            print(f"  {i}/{len(itens)} itens ({round(time.time() - t0)} s; pedidos {dict(rede.conta)})", flush=True)
    n = len(rel) or 1
    conta_tipo = Counter(min(len(r.get("tipo_em") or []), 2) for r in rel)
    por_flag = Counter(f for r in rel for f in r["flags"])
    dado = {"gerado_em": datetime.now().isoformat(timespec="seconds"), "segundos": round(time.time() - t0),
            "lojas": estado, "sem_chave": list(SEM_CHAVE), "pedidos": dict(rede.conta),
            "totais": {"itens": len(rel), "dois_ou_mais_pct": round(100 * conta_tipo[2] / n, 1), "uma_pct": round(100 * conta_tipo[1] / n, 1),
                       "nenhuma_pct": round(100 * conta_tipo[0] / n, 1), "por_flag": dict(por_flag.most_common()),
                       "por_setor": {s: round(100 * sum(1 for r in rel if r["setor"] == s and len(r.get("tipo_em") or []) >= 2)
                                                 / max(1, sum(1 for r in rel if r["setor"] == s)), 1)
                                     for s in sorted({r["setor"] for r in rel})}},
            "padroes": padroes(rel), "itens": rel}
    data = datetime.now().strftime("%Y-%m-%d_%H%M")
    arq = os.path.join(a.saida, f"relatorio_{data}.json")
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(dado, f, ensure_ascii=False, indent=1)
    with open(arq[:-5] + ".md", "w", encoding="utf-8") as f:
        f.write(markdown(dado))
    print(f"pronto em {dado['segundos']} s: {arq} (e .md)")
    print(json.dumps(dado["totais"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
