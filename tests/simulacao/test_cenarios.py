"""Cenários da busca de itens do EconomIA, sem internet: os ~300 itens comuns do itens.json, cada um com as ofertas
inventadas que fazem a busca errar na vida real (o mesmo tipo de outra marca, outros tamanhos e caixas, as armadilhas que
dividem uma palavra com o item, o produto de outro tipo, o sem tamanho, o preço de caixa, o cosmético, o item escrito de
outro jeito), passadas pelo caminho de verdade do servidor (gerador.Simulador: busca_direta com a busca solta, busca_shopee,
juntar_categorias, item_ofertas, dados_lista, tamanho_nome, item_generico, marcas_nas_lojas, buscar_itens).

O que falha no código de hoje está em falhas_conhecidas.json, com o motivo: a lista do que falta consertar. Esses testes
rodam como falha esperada; quando o conserto chega, viram «unexpected success» e o run.sh falha até a lista ser refeita:
    python tests/simulacao/test_cenarios.py --atualizar      (refaz falhas_conhecidas.json com o código de agora)
    python tests/simulacao/test_cenarios.py --resumo         (quantos passam e quantos falham, por categoria)
Os cenários tirados da rodada ao vivo (ao_vivo.py) ficam em cenarios_ao_vivo.json, com marcas inventadas.
"""
import json
import os
import sys
import time
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
if os.path.dirname(AQUI) not in sys.path:
    sys.path.insert(0, os.path.dirname(AQUI))

import apoio  # noqa: E402
from simulacao import gerador as G  # noqa: E402

FALHAS = os.path.join(AQUI, "falhas_conhecidas.json")
VIVO = os.path.join(AQUI, "cenarios_ao_vivo.json")
ATUALIZAR = "--atualizar" in sys.argv  # roda sem as falhas esperadas, para refazer a lista
ONLINE_AMOSTRA = 13  # o online coberto: o primeiro item de cada setor que tem tamanho de atacado

MOTIVOS = {
    "mesmo_tipo": "o mesmo tipo de produto, de outra marca e no tamanho de sempre, não entrou no preço (ou o mais barato e a economia saíram errados)",
    "tamanhos": "o tamanho menor, o maior ou a caixa não aparece no Comparar tamanhos com a medida certa",
    "titulo": "o tamanho no nome do produto (caixa, fardo, pack, NxQ, leve-pague) não é lido certo pelo tamanho_nome",
    "armadilha": "um produto de outro tipo que divide uma palavra com o item entrou no preço, no Comparar tamanhos ou como parecido",
    "cosmetico": "um cosmético com nome de comida entrou num item de mercado",
    "outro_tipo": "um produto de outro tipo com as outras palavras do item entrou (o casamento ou a busca solta não conferem o tipo)",
    "sem_tamanho": "o produto sem tamanho no nome ficou com o tamanho do item (preço por litro e economia inventados) em vez de ir à parte",
    "economia_sem_tamanho": "o dados_lista (CorrerIA, sensores, exportar) conta na economia o preço sem tamanho que a tela põe à parte",
    "kit": "o preço de caixa no lugar do avulso (12 vezes o comum) não foi posto à parte",
    "economia_kit": "o dados_lista (CorrerIA, sensores, exportar) conta na economia o preço de caixa que a tela põe à parte",
    "digitado": "o item escrito de outro jeito (sem acento, sem hífen, abreviado) não acha o produto",
    "abreviado": "o nome abreviado da loja («Deterg.», «Lte», «Pap. Hig.») não casa com o item",
    "sinonimo": "o nome que a loja usa para o mesmo produto (sinônimo) não casa com o item",
    "generico": "o item sem marca não vai para o Escolher a marca (ou o que se compra a granel vai)",
    "marcas": "o Escolher a marca mostra um produto de outro tipo ou o preço por medida errado",
    "online": "o resultado da Shopee pela API conta como online coberto e a IA não procura no Mercado Livre e na Amazon",
    "vocabulario": "a busca de um item numa loja quebra quando a loja anterior ensinou nomes novos ao vocabulário (visto ao vivo: a loja fica sem preço)",
    "ao_vivo": "padrão de erro visto na rodada ao vivo (ao_vivo.py), refeito com marcas inventadas",
    "oferta": "a oferta do CorrerIA (economia_preco, economia_ofertas, economia_promocoes e o sensor) não é o item: uma armadilha, "
              "o cosmético ou o de outro tipo contou, o do tipo do item não contou ou o outro tamanho não ficou à parte",
}

# 1.120.0: as falhas que são um limite das letras, com o porquê (vai para o falhas_conhecidas.json, depois do motivo). Os
# cenários rodam sem internet, então sem o Comparar pelo sentido (o caminho de quem não liga nada); o sentido é conferido
# com vetores falsos no tests/test_sentido.py e medido à mão, com a chave, no tests/ia/embeddings.py.
_ARMADILHA = ("limite das letras: a palavra do item está inteira no nome e a outra muda o produto («Alho frito», «Batata "
              "palha»); uma lista dessas palavras só decoraria os cenários. Com o Comparar pelo sentido ligado, o sentido tira "
              "a que fica longe do item (abaixo do SENTIDO_RECUSA)")
LIMITES = {
    "oferta": (("(armadilha)", _ARMADILHA), ("(cosmetico)", _ARMADILHA),
               ("não contou", "limite das letras: a loja chama o mesmo produto por outro nome («Tábua de corte», «Escova dental», "
                              "«Bebida vegetal de amêndoas»). Com o Comparar pelo sentido ligado, o sentido aceita quando tem certeza "
                              "e o tipo do item está no nome")),
}


def _limite(categoria, detalhe):
    """O porquê de uma falha que é limite (LIMITES), ou ""."""
    return next((". Por quê: " + t for chave, t in LIMITES.get(categoria, ()) if chave in detalhe), "")


_ctx = {}


def setUpModule():
    t = time.time()
    S, pasta, _ = apoio.servidor()
    sim = G.Simulador(S)
    cat = G.catalogo()
    n = sim.semear(cat)
    _ctx.update(S=S, pasta=pasta, sim=sim, cat=cat, memo={}, nomes=n, preparo=round(time.time() - t, 1))


def tearDownModule():
    apoio.limpa(_ctx.get("pasta"))
    sys.modules.pop("server", None)  # o módulo com as lojas de mentira não fica para os outros testes


def _busca(chave, item, lojas, shopee=None):
    """A busca de um cenário, uma vez só (dois testes leem o mesmo resultado: o sem tamanho e a economia dele)."""
    memo = _ctx["memo"]
    if chave not in memo:
        memo[chave] = _ctx["sim"].buscar(item, lojas, shopee)
    return memo[chave]


def _faltam(r, lojas):
    return [x for x in lojas if x not in r.lojas()]


# ---------- os cenários: cada um devolve a lista do que deu errado (vazia: passou) ou None (não se aplica) ----------
def c_mesmo_tipo(it):
    A = [G.certa(it, 0), G.certa(it, 1, 1.08)]
    B = [G.certa(it, 2, 0.93)]
    sh = [G.certa(it, 3, 1.15)]
    r = _busca(("mesmo", it["nome"]), it["nome"], {"sim-alfa": A, "sim-beta": B}, sh)
    probs = []
    faltam = _faltam(r, ("Mercado Alfa", "Mercado Beta", "Shopee"))
    if faltam:
        probs.append(f"«{B[0]['titulo']}» sem preço em {', '.join(faltam)} ({r.resumo()})")
    t = G.tam(it["base"])
    if r.base and not G.mesma_medida((r.base["quantidade"], r.base["unidade"]), (t["total"], t["unidade"])):
        probs.append(f"o tamanho de sempre saiu {r.base['quantidade']:g} {r.base['unidade']}, não {it['base']}")
    if not faltam:
        mb = r.dl.get("mais_barato") or {}
        if mb.get("loja") != "Mercado Beta":
            probs.append(f"o mais barato saiu {mb.get('loja')}, não Mercado Beta ({r.resumo()})")
        eco = round(sh[0]["preco"] - B[0]["preco"], 2)
        if r.economia is None or abs(r.economia - eco) > 0.011:
            probs.append(f"a economia saiu {r.economia}, não {eco:.2f}")
    return probs


def c_tamanhos(it):
    t = G.tam(it["base"])
    extras = []
    m = G.menor(t)
    if m:
        extras.append(G.certa(it, 2, t=m, papel="menor"))
    for k, a in enumerate(it.get("atacado") or []):
        extras.append(G.certa(it, 3 + k, t=G.tam(a), papel="atacado"))
    if not extras:
        return None
    A = [G.certa(it, 0), G.certa(it, 1, 1.05)] + extras
    r = _ctx["sim"].buscar(it["nome"], {"sim-alfa": A, "sim-beta": [G.certa(it, 2, 0.97)]})
    probs = []
    if not r.base or not G.mesma_medida((r.base["quantidade"], r.base["unidade"]), (t["total"], t["unidade"])):
        probs.append(f"o tamanho de sempre saiu {r.base}, não {it['base']}")
    por_id = {x["id"]: x for x in r.tamanhos}
    for o in extras:
        x = por_id.get(o["id"])
        if not x:
            probs.append(f"«{o['titulo']}» não aparece no Comparar tamanhos ({r.resumo()})")
        elif not G.mesma_medida((x["quantidade"], x["unidade"]), o["esperado"]):
            probs.append(f"«{o['titulo']}» aparece com {x['quantidade']:g} {x['unidade']}, não {o['esperado'][0]:g} {o['esperado'][1]}")
    pus = [x["preco"] / x["quantidade"] for x in r.tamanhos]
    if pus != sorted(pus):
        probs.append("o Comparar tamanhos não está do mais barato por medida para o mais caro")
    return probs


def titulos_de_tamanho(it):
    """[(rótulo, título, esperado)]: cada caixa do atacado em cada forma e o leve-pague do tamanho avulso."""
    out = []
    for a in it.get("atacado") or []:
        ta = G.tam(a)
        if ta["n"] > 1:
            for f in G.FORMAS:
                out.append((f"{f}-{a}", G.titulo_de(it, G.MARCAS[0], ta, forma=f), (ta["total"], ta["unidade"])))
    t = G.tam(it["base"])
    if t["n"] == 1 and t["u"] != "un":
        txt, tl = G.leve_pague(t)
        out.append((f"leve-{it['base']}", f"{it['titulo']} {G.MARCAS[0]} {txt}", (tl["total"], tl["unidade"])))
    return out


def c_titulo(it, rotulo):
    titulo, esp = next((t, e) for r_, t, e in titulos_de_tamanho(it) if r_ == rotulo)
    lido = _ctx["S"].tamanho_nome(titulo)
    if not G.mesma_medida(lido, esp):
        return [f"«{titulo}» lido como {lido}, não {esp[0]:g} {esp[1]}"]
    return []


def c_ruim(it, papel, nome):
    A = [G.certa(it, 0), G.ruim(it, papel, nome, 1, 0.8)]
    B = [G.ruim(it, papel, nome, 2, 0.7)]
    sh = [G.ruim(it, papel, nome, 3, 0.6)]
    r = _ctx["sim"].buscar(it["nome"], {"sim-alfa": A, "sim-beta": B}, sh)
    ruins = {A[1]["id"]: "Mercado Alfa (junto do certo)", B[0]["id"]: "Mercado Beta (sozinho)", sh[0]["id"]: "Shopee"}
    probs = []
    for p in r.precos:
        if p["id"] in ruins:
            probs.append(f"«{B[0]['titulo']}» virou o preço de {ruins[p['id']]}" + (" como parecido" if p["loja"] in r.parecido else "")
                         + (f" (à parte: {p['a_parte']})" if p["a_parte"] else ""))
    for x in r.tamanhos:
        if x["id"] in ruins:
            probs.append(f"«{B[0]['titulo']}» entrou no Comparar tamanhos em {ruins[x['id']]}")
    return probs


def _sem_tamanho(it):
    A = [G.certa(it, 0), G.sem_tamanho(it, 1, 0.7)]
    B = [G.sem_tamanho(it, 2, 0.6)]
    sh = [G.sem_tamanho(it, 3, 2.5)]
    return A, B, sh, _busca(("semtam", it["nome"]), it["nome"], {"sim-alfa": A, "sim-beta": B}, sh)


def c_sem_tamanho(it):
    A, B, sh, r = _sem_tamanho(it)
    if _ctx["S"].tamanho_nome(sh[0]["titulo"]):  # o nome do tipo já traz uma medida ("Saco para lixo 50 litros"): não se aplica
        return None
    sem = {A[1]["id"], B[0]["id"], sh[0]["id"]}
    base = r.base and f"{r.base['quantidade']:g} {r.base['unidade']}"
    probs = [f"«{sh[0]['titulo']}» (sem tamanho) ficou como preço de {base} em {p['loja']}: R$ {p['preco']:.2f}"
             for p in r.precos if p["id"] in sem and p["a_parte"] != "tamanho" and base]
    probs += [f"«{sh[0]['titulo']}» (sem tamanho) entrou no Comparar tamanhos" for x in r.tamanhos if x["id"] in sem]
    return probs


def c_economia_sem_tamanho(it):
    A, B, sh, r = _sem_tamanho(it)
    if _ctx["S"].tamanho_nome(sh[0]["titulo"]):
        return None
    if r.economia:
        return [f"dados_lista: economia de R$ {r.economia:.2f} com o preço sem tamanho ({r.resumo()})"]
    return []


def _kit(it):
    A, B = [G.certa(it, 0)], [G.certa(it, 1, 1.05)]
    C = [G.certa(it, 2, 12, papel="kit")]
    return A, B, C, _busca(("kit", it["nome"]), it["nome"], {"sim-alfa": A, "sim-beta": B, "sim-gama": C})


def c_kit(it):
    A, B, C, r = _kit(it)
    p = next((p for p in r.precos if p["id"] == C[0]["id"]), None)
    if p and p["a_parte"] != "kit":
        return [f"R$ {p['preco']:.2f} de «{C[0]['titulo']}» em Mercado Gama (12 vezes o comum) não foi posto à parte ({r.resumo()})"]
    return []


def c_economia_kit(it):
    A, B, C, r = _kit(it)
    eco = round(B[0]["preco"] - A[0]["preco"], 2)
    if r.economia and r.economia > eco + 0.011:
        return [f"dados_lista: economia de R$ {r.economia:.2f} contando a caixa de Mercado Gama (a certa é R$ {eco:.2f})"]
    return []


def _certas_em(item, it, nome_loja=None):
    A = [G.certa(it, 0, nome=nome_loja), G.certa(it, 1, 1.05, nome=nome_loja)]
    B = [G.certa(it, 2, 0.95, nome=nome_loja)]
    r = _ctx["sim"].buscar(item, {"sim-alfa": A, "sim-beta": B})
    faltam = _faltam(r, ("Mercado Alfa", "Mercado Beta"))
    return [f"«{item}» não achou «{B[0]['titulo']}» em {', '.join(faltam)}"] if faltam else []


def c_digitado(it):
    d = G.digitado(it)
    return _certas_em(d, it) if d else None


def c_abreviado(it):
    return _certas_em(it["nome"], it, it["abreviado"]) if it.get("abreviado") else None


def c_sinonimo(it):
    return _certas_em(it["nome"], it, it["sinonimo"]) if it.get("sinonimo") else None


def c_generico(it):
    S = _ctx["S"]
    if not hasattr(S, "item_generico"):
        return None
    quer = not it.get("granel")
    tem = S.item_generico(it["nome"])
    if tem != quer:
        return [f"item_generico(«{it['nome']}») = {tem}, esperado {quer}" + (" (a granel)" if it.get("granel") else " (sem marca: abre o Escolher a marca)")]
    return []


def c_marcas(it):
    sim = _ctx["sim"]
    if it.get("granel") or not hasattr(sim.S, "marcas_nas_lojas"):
        return None
    rs = G.ruins(it, _ctx["cat"])
    A = [G.certa(it, 0), G.certa(it, 1, 1.05)] + [G.ruim(it, p, n, 2 + i, 0.8) for i, (p, n) in enumerate(rs)]
    sem = G.sem_tamanho(it, 6, 0.7)
    A.append(sem)
    caixa = next((G.tam(a) for a in it.get("atacado") or [] if G.tam(a)["n"] > 1), None)
    kit = G.certa(it, 7, t=caixa, papel="caixa") if caixa else None
    if kit:
        A.append(kit)
    B = [G.certa(it, 2, 0.95)] + [G.ruim(it, p, n, 3 + i, 0.7) for i, (p, n) in enumerate(rs)]
    linhas = sim.marcas(it["nome"], {"sim-alfa": A, "sim-beta": B})
    ofs = {o["id"]: o for o in A + B}
    probs, certos = [], 0
    for ln in linhas or []:
        ids = {G.id_de(p.get("link")) for p in ln.get("lojas") or []}
        for i in ids:
            o = ofs.get(i)
            if not o:
                continue
            if o["papel"] in ("armadilha", "cosmetico", "outro"):
                probs.append(f"«{o['titulo']}» ({o['papel']}) é uma linha do Escolher a marca")
            elif o["papel"] == "certo":
                certos += 1
            elif o is sem and ln.get("por_unidade"):
                probs.append(f"«{o['titulo']}» (sem tamanho) tem preço por medida: {ln['por_unidade']}")
            elif kit and o is kit and ln.get("por_unidade"):
                pu = round(o["preco"] / kit["esperado"][0], 2)
                if abs(ln["por_unidade"] - pu) > max(0.02, pu * 0.011):
                    probs.append(f"«{o['titulo']}» com {ln['por_unidade']} por {kit['esperado'][1]}, não {pu}")
    if not certos:
        probs.append("nenhuma marca do tipo do item no Escolher a marca")
    return probs


def c_online(it):
    """O Buscar item com 2 lojas e a Shopee achando: a IA ainda procura no online (Mercado Livre, Amazon)?"""
    S, sim = _ctx["S"], _ctx["sim"]
    cfg = dict(sim.cfg(it["nome"]), usar_ia=True)
    S.gravar_json(S.CONFIG, cfg)
    sim.limpar()
    sim.ligar({"sim-alfa": [G.certa(it, 0)], "sim-beta": [G.certa(it, 1, 0.95)]}, [G.certa(it, 2, 1.1)])
    chamadas = []
    antes = S.busca_scripts, S.busca_focada

    def scripts(cfg, cats, itens=None, ler_folhetos=True, relaxar=False):
        return S.busca_direta(cfg, itens, ("mercados",), relaxar=relaxar) + S.busca_shopee(cfg, itens), {}, {}

    def focada(cfg, itens, cats):
        chamadas.append((list(itens), list(cats)))
        return []
    S.busca_scripts, S.busca_focada = scripts, focada
    try:
        S.buscar_itens([it["nome"]])
    finally:
        S.busca_scripts, S.busca_focada = antes
    if not any(it["nome"] in i and "online" in c for i, c in chamadas):
        return [f"a IA não procurou «{it['nome']}» no online (chamadas: {chamadas or 'nenhuma'})"]
    return []


def c_vocabulario():
    """A primeira loja ensina nomes com palavras que o vocabulário não tinha (o aprende_nomes da busca_vtex); a segunda loja
    casa (casa_lista → associadas) com as contagens de antes (stats_vocab só é refeito no grava_vocab)."""
    S = _ctx["S"]
    S.stats_vocab()
    S.aprende_nomes([f"Quelbina Zorvex {x} Alvorix 500g" for x in ("Tradicional", "Suave", "Intenso")])
    try:
        S.associadas("quelbina")
        return []
    except Exception as e:  # noqa: BLE001
        return [f"associadas quebrou com {type(e).__name__}: {e} (o busca_direta registra «busca direta <loja> '<item>': {e}» e segue sem a loja)"]
    finally:
        S.grava_vocab()  # as contagens refeitas, para os outros cenários


def c_ao_vivo(cen):
    """Um cenário de cenarios_ao_vivo.json: as ofertas de cada loja (marcas inventadas) e o esperado: "nunca" (ids que não
    podem virar preço nem tamanho), "sempre" (ids que têm de entrar), "a_parte" ({id: "tamanho" ou "kit"}), "economia_max",
    "base" ([quantidade, unidade]) e "tamanho" com "tamanho_de" (a medida com que um id aparece no Comparar tamanhos)."""
    sim = _ctx["sim"]
    lojas = {k: [dict(o, papel=o.get("papel", "x"), marca=o.get("marca") or o["titulo"].split()[0]) for o in ofs]
             for k, ofs in (cen.get("lojas") or {}).items()}
    sh = [dict(o, papel=o.get("papel", "x"), marca=o.get("marca") or o["titulo"].split()[0]) for o in cen["shopee"]] if cen.get("shopee") is not None else None
    r = sim.buscar(cen["item"], lojas, sh, categorias=cen.get("categorias"))
    esp, probs = cen.get("esperado") or {}, []
    tits = {o["id"]: o["titulo"] for ofs in list(lojas.values()) + [sh or []] for o in ofs}
    for i in esp.get("nunca") or []:  # nem como preço, nem à parte, nem no Comparar tamanhos
        if i in r.ids():
            probs.append(f"«{tits.get(i, i)}» entrou ({r.resumo()})")
    for i in esp.get("sempre") or []:
        if i not in r.ids():
            probs.append(f"«{tits.get(i, i)}» não entrou ({r.resumo()})")
    for i, mot in (esp.get("a_parte") or {}).items():
        p = next((p for p in r.precos if p["id"] == i), None)
        if p and p["a_parte"] != mot:
            probs.append(f"«{tits.get(i, i)}» não ficou à parte ({mot})")
    if "economia_max" in esp and (r.economia or 0) > esp["economia_max"] + 0.011:
        probs.append(f"economia de R$ {r.economia:.2f}, mais que R$ {esp['economia_max']:.2f} ({r.resumo()})")
    if "base" in esp:
        q, u = esp["base"]
        if not r.base or not G.mesma_medida((r.base["quantidade"], r.base["unidade"]), (q, u)):
            probs.append(f"o tamanho de sempre saiu {r.base}, não {q:g} {u}")
    if "tamanho" in esp:
        q, u = esp["tamanho"]
        x = next((x for x in r.tamanhos if x["id"] == esp.get("tamanho_de")), None)
        if not x or not G.mesma_medida((x["quantidade"], x["unidade"]), (q, u)):
            probs.append(f"o tamanho de «{tits.get(esp.get('tamanho_de'))}» saiu {x and (x['quantidade'], x['unidade'])}, não {q:g} {u}")
    return probs


def c_oferta(it):
    """1.114.0: as ofertas das lojas que o CorrerIA mostra (ofertas_do_item): o produto do tipo do item conta; com tamanho no
    nome do item, o outro tamanho e a caixa vão à parte (o preço por medida compara), a não ser que o tamanho do item seja o
    de cada unidade («Copo 200 ml»); sem tamanho no nome, contam; as armadilhas, o cosmético e o de outro tipo nunca (antes,
    as letras do item dentro do nome bastavam). As ofertas não têm a seção da loja nem passam pela IA, como a busca."""
    S = _ctx["S"]
    t = G.tam(it["base"])
    certa = G.certa(it, 0)
    m = G.menor(t)
    outros = [G.certa(it, 2, t=m, papel="menor")] if m else []
    outros += [G.certa(it, 3 + k, t=G.tam(a), papel="atacado") for k, a in enumerate(it.get("atacado") or [])]
    ruins = [G.ruim(it, papel, nome, 1 + k, 0.8) for k, (papel, nome) in enumerate(G.ruins(it, _ctx["cat"]))]
    todas = [certa] + outros + ruins
    mesmas, outras = S.ofertas_do_item(it["nome"], [{"produto": o["titulo"], "preco_oferta": o["preco"], "_id": o["id"]} for o in todas])
    em_m, em_o = {o["_id"] for o in mesmas}, {o["_id"] for o in outras}
    probs = [f"«{o['titulo']}» ({o['papel']}) contou como oferta do item" for o in ruins if o["id"] in em_m | em_o]
    if certa["id"] not in em_m:
        probs.append(f"«{certa['titulo']}» não contou como oferta do item" + (" (foi para o outro tamanho)" if certa["id"] in em_o else ""))
    ti = S.tamanho_nome(it["nome"])
    for o in outros:  # o tamanho do item que é o de cada unidade da oferta («Copo 200 ml», a caixa com 100): conta
        a_parte = ti is not None and not S._tamanho_de_cada(ti, {"produto": o["titulo"], "preco_oferta": o["preco"]})
        if o["id"] not in (em_o if a_parte else em_m):
            probs.append(f"«{o['titulo']}» ({o['papel']}) " + ("não ficou à parte no outro tamanho" if a_parte else "não contou como oferta do item"))
    return probs


# ---------- a montagem dos testes: uma classe por categoria, um teste por item (e por armadilha, forma…) ----------
def _falhas():
    try:
        with open(FALHAS, encoding="utf-8") as f:
            return json.load(f).get("falhas") or {}
    except (OSError, ValueError):
        return {}


def _vivos():
    try:
        with open(VIVO, encoding="utf-8") as f:
            return json.load(f).get("cenarios") or []
    except (OSError, ValueError):
        return []


def casos():
    """[(categoria, nome do teste, função, argumentos)] de todos os cenários."""
    cat = G.catalogo()
    out = []

    def poe(categoria, it_nome, extra, f, *a):
        nome = f"test_{categoria}__{G.slug(it_nome, '_')}" + (f"__{G.slug(extra, '_')}" if extra else "")
        out.append((categoria, nome, f, a))
    online = {}
    for it in cat:
        n = it["nome"]
        poe("mesmo_tipo", n, None, c_mesmo_tipo, it)
        poe("tamanhos", n, None, c_tamanhos, it)
        for rot, _, _ in titulos_de_tamanho(it):
            poe("titulo", n, rot, c_titulo, it, rot)
        for papel, nome in G.ruins(it, cat):
            poe({"armadilha": "armadilha", "cosmetico": "cosmetico", "outro": "outro_tipo"}[papel], n, nome, c_ruim, it, papel, nome)
        poe("sem_tamanho", n, None, c_sem_tamanho, it)
        poe("economia_sem_tamanho", n, None, c_economia_sem_tamanho, it)
        poe("kit", n, None, c_kit, it)
        poe("economia_kit", n, None, c_economia_kit, it)
        poe("digitado", n, None, c_digitado, it)
        poe("abreviado", n, None, c_abreviado, it)
        poe("sinonimo", n, None, c_sinonimo, it)
        poe("generico", n, None, c_generico, it)
        poe("marcas", n, None, c_marcas, it)
        poe("oferta", n, None, c_oferta, it)
        if it.get("atacado") and it["setor"] not in online and len(online) < ONLINE_AMOSTRA:
            online[it["setor"]] = it
    for it in online.values():
        poe("online", it["nome"], None, c_online, it)
    poe("vocabulario", "nomes novos na mesma busca", None, c_vocabulario)
    for cen in _vivos():
        poe("ao_vivo", cen["nome"], None, c_ao_vivo, cen)
    return out


def _teste(f, a):
    def t(self):
        probs = f(*a)
        if probs is None:
            self.skipTest("não se aplica a este item")
        if probs:
            self.fail("\n".join(probs))
    return t


def _monta():
    falhas = {} if ATUALIZAR else _falhas()
    classes = {}
    for categoria, nome, f, a in casos():
        cls = classes.get(categoria)
        if cls is None:
            titulo = "".join(p.capitalize() for p in categoria.split("_"))
            cls = classes[categoria] = type(f"Cenario{titulo}", (unittest.TestCase,), {"__doc__": MOTIVOS[categoria], "categoria": categoria})
        t = _teste(f, a)
        t.__name__ = nome
        if nome in falhas:
            t.__doc__ = "Falha conhecida: " + falhas[nome]
            t = unittest.expectedFailure(t)
        setattr(cls, nome, t)
    for cls in classes.values():
        globals()[cls.__name__] = cls
    return classes


CLASSES = _monta()


# ---------- --atualizar e --resumo ----------
def _rodar():
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    res = unittest.TestResult()
    t = time.time()
    suite.run(res)
    return res, round(time.time() - t, 1)


def _metodo(test):
    return test.id().rsplit(".", 1)[-1]


def _categoria(test):
    return type(test).categoria


def atualizar():
    res, seg = _rodar()
    falhas = {}
    for test, tb in res.failures + res.errors:
        # a primeira linha do que deu errado (o self.fail do teste) ou a última do erro inesperado
        detalhe = tb.split("AssertionError: ", 1)[1].splitlines()[0] if "AssertionError: " in tb else tb.strip().splitlines()[-1]
        falhas[_metodo(test)] = MOTIVOS[_categoria(test)] + _limite(_categoria(test), detalhe) + ". Hoje: " + detalhe[:240]
    dado = {"sobre": ("Os cenários de test_cenarios.py que falham no código de hoje, com o motivo: a lista do que falta consertar "
                      "na busca de itens. Refeita por «python tests/simulacao/test_cenarios.py --atualizar»; não edite à mão."),
            "falhas": dict(sorted(falhas.items()))}
    with open(FALHAS, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dado, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"{res.testsRun} cenários em {seg} s; {len(falhas)} falhas conhecidas gravadas em {os.path.relpath(FALHAS)}")


def resumo():
    res, seg = _rodar()
    por = {}
    for test, _ in res.failures + res.errors:
        por.setdefault(_categoria(test), {}).setdefault("falhou", 0)
        por[_categoria(test)]["falhou"] += 1
    for test, _ in res.expectedFailures:
        por.setdefault(_categoria(test), {}).setdefault("falha esperada", 0)
        por[_categoria(test)]["falha esperada"] += 1
    for test in res.unexpectedSuccesses:
        por.setdefault(_categoria(test), {}).setdefault("consertado", 0)
        por[_categoria(test)]["consertado"] += 1
    for test, _ in res.skipped:
        por.setdefault(_categoria(test), {}).setdefault("não se aplica", 0)
        por[_categoria(test)]["não se aplica"] += 1
    total = {}
    for categoria, nome, _, _ in casos():
        total[categoria] = total.get(categoria, 0) + 1
    print(f"{res.testsRun} cenários em {seg} s (preparo {_ctx.get('preparo')} s, {_ctx.get('nomes')} nomes no vocabulário)")
    print(f"{'categoria':<22}{'total':>7}{'passou':>8}{'esperada':>10}{'falhou':>8}{'consertado':>12}{'n/a':>6}")
    for c in MOTIVOS:
        if c not in total:
            continue
        d = por.get(c, {})
        ok = total[c] - sum(d.values())
        print(f"{c:<22}{total[c]:>7}{ok:>8}{d.get('falha esperada', 0):>10}{d.get('falhou', 0):>8}{d.get('consertado', 0):>12}{d.get('não se aplica', 0):>6}")
    if res.failures or res.errors:
        print("\nFalharam sem estar na lista (o código piorou, ou rode --atualizar):")
        for test, tb in (res.failures + res.errors)[:20]:
            print(" -", _metodo(test), "|", tb.strip().splitlines()[-1][:200])
    if res.unexpectedSuccesses:
        print(f"\n{len(res.unexpectedSuccesses)} da lista passaram agora: rode --atualizar para tirá-los de falhas_conhecidas.json")
    return 0 if res.wasSuccessful() else 1


if __name__ == "__main__":
    if ATUALIZAR or "--resumo" in sys.argv:
        setUpModule()
        try:
            rc = atualizar() if ATUALIZAR else resumo()
        finally:
            tearDownModule()
        sys.exit(rc or 0)
    unittest.main()
