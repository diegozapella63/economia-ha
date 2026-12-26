# 1.144.0 (a revisão final), o acabamento das janelas: em todas, o título com a letra das janelas e o ícone em 32 px, 18 px dos
# quatro lados (iam de 4 a 28 px, conforme a janela), as escolhas sem espaço vazio no fim da linha e todo texto com contraste de
# 4,5 ou mais; a pergunta «Salvar as mudanças?» igual às outras janelas; os vãos da faixa Sem preços e das Oportunidades. Cada
# janela é aberta pela função dela (o por_dentro.py). Tudo inventado; nada sai para a internet.
import asyncio
import datetime
import json

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

LISTAS = [{"id": "semana", "nome": "Compra semanal"}, {"id": "mes", "nome": "Compra mensal"}, {"id": "festa", "nome": "Farmácia da Ana e do Beto"}]
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"], "opcoes": {"listas": True}, "listas": LISTAS,
       "lista": [{"produto": "Lysoform", "listas": ["semana"]}, {"produto": "Café Sol 500 g", "listas": ["semana"]}],
       "reposicao": [{"id": "r1", "nome": "Filtro de água", "dias": 180, "ultima": "2026-01-10"}]}
OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [categoria("mercados", [("merc-giassi", "Giassi", 1.0), ("merc-fort", "Fort", 2.0)]),
                                                                                  categoria("farmacias", [("farm-panvel", "Panvel", 1.0)])], "lista": [
    {"produto": "Lysoform", "precos": {"merc-giassi": 21.9, "merc-fort": 19.9}, "base": {"quantidade": 1, "unidade": "L"},
     "tamanhos": [{"rede": "merc-fort", "embalagem": "Galão 5 L", "quantidade": 5, "preco": 69.9}]},
    {"produto": "Café Sol 500 g", "precos": {"merc-giassi": 18.9, "merc-fort": 15.9}}]}
ONTEM = (datetime.datetime.now() - datetime.timedelta(days=1)).isoformat(timespec="seconds")
LINK = "https://exemplo.test/"


def linha(chave, nome, preco, contra, **mais):
    return {"chave": chave, "nome": nome, "marca": "", "preco": preco, "loja": "Mercado Sol", "lojas": 2, "quantidade": 1, "unidade": "L", "por_unidade": preco, "contra": contra, **mais}


def empresa(reputacao, nota, resolve, reclamacoes):
    return {"nome": "Loja Lume Online", "link": LINK, "site": "lojalume.com.br", "reputacao": reputacao, "nota": nota, "resolve": resolve, "reclamacoes": reclamacoes}


DADOS = {
    "AV": {"produto": "Café Sol 500 g", "estado": "pronto", "em": ONTEM, "media": 4.6, "total": 1560, "fontes": [{"site": "Loja Um", "nota": 4.7, "avaliacoes": 1250, "link": LINK}, {"site": "Loja Dois", "nota": 4.4, "avaliacoes": 310, "link": LINK}],
           "veredito": {"comparado": "", "texto": "Vale a pena.", "link": LINK}, "pros": [{"texto": "Rende bem", "link": LINK}], "contras": [{"texto": "A embalagem rasga", "link": LINK}], "alertas": [{"texto": "Pacote aberto", "link": LINK}]},
    "AVB": {"produto": "Café", "estado": "buscando"}, "AVN": {"produto": "Café", "estado": "pronto", "em": ONTEM, "nada": True},
    "MK": {"produto": "Leite", "estado": "pronto", "em": ONTEM, "gostos": {"amados": [], "odiados": [], "ligados": True}, "linhas": [
        linha("a", "Leite Vaca Feliz 1 L", 4.59, 2, amado={"tipo": "produto", "nome": "Leite Vaca Feliz 1 L"}), linha("b", "Leite Serra Azul 1 L", 4.49, 0), linha("c", "Leite Campo Verde 1 L", 5.29, 18, odiado={"tipo": "marca", "nome": "Campo Verde"})]},
    "MKN": {"produto": "Leite", "estado": "pronto", "em": ONTEM, "linhas": [], "lojas": ["Mercado Sol"], "gostos": {"amados": [], "odiados": [], "ligados": True}}}
JANELAS = [
    ("Avaliação", "ECO_T.abreJanela('Avaliação', 'h-lista', ECO_T.htmlAvaliacao({produto: AV.produto, dado: AV}), null, true)"),
    ("Avaliação procurando", "ECO_T.abreJanela('Avaliação', 'h-lista', ECO_T.htmlAvaliacao({produto: 'Café', atual: 'Café Lua', dado: AVB}), null, true)"),
    ("Avaliação sem nada", "ECO_T.abreJanela('Avaliação', 'h-lista', ECO_T.htmlAvaliacao({produto: 'Café', dado: AVN}), null, true)"),
    ("Escolher a marca", "ECO_T.abreMarcas('Leite', MK)"),
    ("Escolher a marca sem nada", "ECO_T.abreMarcas('Leite', MKN)"),
    ("Novo item", "ECO_T.abreItemJn()"),
    ("Nova reposição", "ECO_T.abreRep()"),
    ("um item da Reposição", "ECO_T.abreRepDias(ECO_T.estado.reposicao[0].id)"),
    ("Nova loja", "ECO_T.abreLoja()"),
    ("Encarte", "ECO_T.abreEnc()"),
    ("Ordem dos cartões", "ECO_T.abreOrdem('graficos')"),
    ("Ordem dos cartões do Relatório", "ECO_T.abreOrdem('relatorio')"),
    ("Desconto fixo", "ECO_T.abreDesconto(Object.keys(ECO_T.G)[0])"),
    ("Falar", "(ECO_T.iaOn = () => true, ECO_T.VOZ_ST = {pronta: true}, ECO_T.abreFala())"),
    ("Versões anteriores", "ECO_T.abreJanela('Versões anteriores', 'h-ver', ECO_T.htmlVersoes({t: 'Sem cópias.'}))"),
    ("Backups", "ECO_T.abreJanela('Backups', 'h-bk', ECO_T.htmlBackups({t: 'Sem backups.'}))"),
    ("Nova lista", "document.querySelector('#listasBar [data-lnova]').click()"),
    ("Mover itens", "document.querySelector('#listasExtra [data-lmover]').click()"),
    ("Alterar", "(document.querySelector('#selBtn').click(), document.querySelector('#selTodos').click(), ECO_T.abreAlt())"),
    # 1.153.0: a loja da internet, com a nota do Reclame Aqui, a que não resolve nada, a que não achou e com erro
    *[(f"Loja da internet, {n}", f"ECO_T.abreJanela('Loja Lume', 'h-lojas', ECO_T.htmlReclame(loja({json.dumps(d, ensure_ascii=False)})))") for n, d in (
        ("com a nota", {"em": ONTEM, "empresa": empresa("Ótima", 8.4, 90.2, 1234)}), ("não recomendada", {"em": ONTEM, "empresa": empresa("Não recomendada", 0, 0, 37)}),
        ("sem achar", {"em": ONTEM, "empresa": None}), ("com erro", {"msg": "O SerpApi não respondeu. Tente de novo."}))],
]
# o alto (da linha do título ao primeiro texto, campo ou caixa), o pé, o título, a sobra no fim da última linha de escolhas e os
# textos com pouco contraste (a opacidade de quem está em volta conta)
MEDE = """() => {
  const c = document.getElementById('jnCorpo'), jn = document.querySelector('#janela .janela'), cab = jn.querySelector('.jn-cab').getBoundingClientRect();
  const vis = (e) => { const s = getComputedStyle(e); return e.getClientRects().length && s.visibility !== 'hidden' && +s.opacity > .01; };
  const caixa = (e) => { const s = getComputedStyle(e); return /^(INPUT|SELECT|TEXTAREA|BUTTON|IMG)$/.test(e.tagName) || parseFloat(s.borderTopWidth) > 0; };
  let alto = 1e9; for (const e of c.querySelectorAll('*')) { if (!vis(e) || e.closest('svg')) continue; const t = [...e.childNodes].some((x) => x.nodeType === 3 && x.nodeValue.trim()); if (!t && !caixa(e)) continue; alto = Math.min(alto, e.getBoundingClientRect().top - cab.bottom); }
  c.scrollTop = 1e6; const fundo = Math.max(...[...c.querySelectorAll('*')].filter((e) => vis(e) && !e.closest('svg') && caixa(e) || e.tagName === 'P' && vis(e)).map((e) => e.getBoundingClientRect().bottom)); const pe = jn.getBoundingClientRect().bottom - fundo; c.scrollTop = 0;
  const h = jn.querySelector('.jn-cab h2'), hs = getComputedStyle(h), ic = jn.querySelector('.jn-cab .h-ic').getBoundingClientRect();
  const sobra = [...c.querySelectorAll('.escolhas')].filter(vis).map((g) => { const bs = [...g.children].filter(vis); return bs.length ? Math.round(g.getBoundingClientRect().right - bs[bs.length - 1].getBoundingClientRect().right) : 0; });
  const cv = document.createElement('canvas').getContext('2d', {willReadFrequently: true}); cv.canvas.width = cv.canvas.height = 1;
  const rgba = (s) => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = s; cv.fillRect(0, 0, 1, 1); const d = cv.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const mix = (a, b) => [0, 1, 2].map((i) => a[i] * a[3] + b[i] * (1 - a[3])).concat(1), lum = (k) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(k[0]) + .7152 * f(k[1]) + .0722 * f(k[2]); };
  const fracos = []; const w = document.createTreeWalker(jn, NodeFilter.SHOW_TEXT); let n;
  while ((n = w.nextNode())) { const e = n.parentElement, t = n.nodeValue.trim(); if (!t || !vis(e) || e.closest('[disabled]')) continue; let op = 1, cheio = false; const fs = [];
    for (let x = e; x; x = x.parentElement) { const s = getComputedStyle(x); if (!cheio) { const b = rgba(s.backgroundColor); if (b[3] > 0) fs.push(b); cheio = b[3] >= 1; } op *= +s.opacity; }
    let bg = [255, 255, 255, 1]; for (const b of fs.reverse()) bg = mix(b, bg); const cs = getComputedStyle(e), k = rgba(cs.color); k[3] *= op; const a = lum(mix(k, bg)), b = lum(bg), r = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
    if (r < (parseFloat(cs.fontSize) >= 20 ? 3 : 4.5)) fracos.push(t.slice(0, 24) + ' ' + r.toFixed(1)); }
  return {alto: Math.round(alto), pe: Math.round(pe), titulo: [hs.fontSize, hs.fontWeight, hs.fontFamily.includes('Condensed')], ic: Math.round(ic.width), sobra, fracos}; }"""
SAIR = """() => { const h = document.getElementById('sairTit'), s = getComputedStyle(h); return [document.getElementById('sairJn').hidden, s.fontSize, s.fontWeight, s.fontFamily.includes('Condensed'), Math.round(h.querySelector('.h-ic').getBoundingClientRect().width), document.querySelector('.sair-caixa p').textContent]; }"""
VAOS = """() => { const R = (s) => document.querySelector(s).getBoundingClientRect(), f = R('#semPrecos > *'); return [Math.round(f.top - R('#cats').bottom), Math.round(R('#v-ofertas .of-grade').top - f.bottom)]; }"""


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            for largura, escuro in ((390, False), (320, True), (1000, True), (1280, False)):
                tag = f"[{largura} {'escuro' if escuro else 'claro'}]"
                b, pg = await pagina(p, largura, 900, escuro=escuro, toque=largura < 1000, sem_csp=True, args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"], permissoes=["microphone"])
                await por_dentro(pg, app.url)
                await pg.wait_for_timeout(900)
                await pg.evaluate("(d) => { Object.assign(window, d); window.loja = (r) => ({produto: 'Café Sol 500 g', p: {preco: 15.9, carrinho: true, fonte: 'https://exemplo.test/'}, dado: r}); }", DADOS)
                for nome, js in JANELAS:
                    await pg.evaluate("() => { " + js + "; }")
                    await pg.wait_for_timeout(250)
                    if nome == "Falar":
                        await pg.wait_for_timeout(500)
                        d = await pg.evaluate("[...document.querySelectorAll('#vozPronto path')].map((x) => x.getAttribute('d')).join()")
                        check(d == "M5 12.5l4.5 4.5L19 7.5", f"{tag} Falar: o Pronto com o ícone de certo ({d})")
                    m = await pg.evaluate(MEDE)
                    check(17 <= m["alto"] <= 20 and 17 <= m["pe"] <= 19, f"{tag} {nome}: 18 px em cima e embaixo ({m['alto']} e {m['pe']})")
                    check(m["titulo"] == ["22px", "600", True] and m["ic"] == 32, f"{tag} {nome}: o título das janelas ({m['titulo']}, ícone {m['ic']})")
                    check(all(x <= 2 for x in m["sobra"]), f"{tag} {nome}: as escolhas até a borda ({m['sobra']})")
                    check(not m["fracos"], f"{tag} {nome}: todo texto dá para ler ({m['fracos']})")
                    if largura in (390, 1280) and nome in ("Avaliação", "Escolher a marca", "Alterar"):
                        await pg.screenshot(path=SHOTS + f"/ecjan-{nome.split()[0]}-{largura}.png")
                    await pg.evaluate("() => { if (ECO_T.JN) ECO_T.JN.foto = null; ECO_T.fechaJanela(); }")
                    await pg.wait_for_timeout(200)
                # a pergunta ao sair, com a letra das janelas
                await pg.evaluate("document.getElementById('sairJn').hidden = false")
                s = await pg.evaluate(SAIR)
                check(s == [False, "22px", "600", True, 32, "Você mudou e não salvou."], f"{tag} Salvar as mudanças?: igual às outras janelas ({s})")
                await pg.evaluate("document.getElementById('sairJn').hidden = true")
                # as Oportunidades no recuo dos outros cartões; a faixa Sem preços a 18 px das abas e do Resumo
                x = await pg.evaluate("""() => ['.opps', '#listasWrap'].map((s) => { const c = document.querySelector(s), h = c.querySelector('h2 .h-ic'); return Math.round(h.getBoundingClientRect().left - c.getBoundingClientRect().left); })""")
                check(x == [19, 19], f"{tag} Agora: o título das Oportunidades no lugar do das Listas ({x})")
                await pg.evaluate("() => { ECO_T.semPrecos = () => [{rede: Object.keys(ECO_T.G)[0]}]; ECO_T.pintaOfertasTela(); }")
                await pg.click('[data-lado="ofertas"]' if largura >= 1000 else '.tabbar [data-view="ofertas"]')
                await pg.wait_for_timeout(400)
                v = await pg.evaluate(VAOS)
                check(v == [18, 18], f"{tag} Ofertas: a faixa Sem preços a 18 px das abas e do Resumo ({v})")
                check(not pg.erros, f"{tag} sem erro na página ({pg.erros[:2]})")
                await b.close()
    resumo()


asyncio.run(main())
