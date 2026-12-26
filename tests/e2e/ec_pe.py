# EconomIA 1.151.0 (o dono: "Levar aos 7", o Salvar sempre à vista): os botões de baixo de toda janela que tem Salvar, Adicionar,
# Pronto ou outro, em 390, 320 e 1280 px (o tests/pe.py, igual nos 8 apps), cada uma aberta pelo botão dela. E o aviso (o toast)
# de um botão da janela, que nunca cobre os botões de baixo; e o celular deitado, onde eles voltam para o fim do texto. Tudo
# inventado (Mercado Solaris, Farmácia Lar); as janelas da marca, da avaliação e do Reclame Aqui respondem com um servidor de mentira.
import json
import sys

from playwright.sync_api import sync_playwright

from base_e2e import CEP, SHOTS, App, HAFalso, categoria, check, ean13, estado, png_codigo, resumo
from pe import Pe  # tests/, que o base_e2e põe no caminho

CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"], "ia": {"fotos": "ai_task.casa"}, "opcoes": {"listas": True, "repor_dias": True},
       "listas": [{"id": "semana", "nome": "Semanal", "padrao": True}, {"id": "mes", "nome": "Mensal"}, {"id": "festa", "nome": "Festa do Davi"}],
       "lista": [{"produto": n, "listas": ["semana"]} for n in ("Arroz 5 kg", "Café 500 g", "Leite integral", "Detergente", "Pão de forma", "Sabão em pó", "Azeite", "Vinho tinto")],
       "reposicao": [{"id": "aaaa1", "nome": "Filtro de água", "cada": 6, "unidade": "mes", "desde": "2099-01-01"}]}
OFERTAS = {"versao": 2, "gerado_em": "2026-12-20T10:00:00-03:00", "categorias": [categoria("mercados", [("merc-solaris", "Mercado Solaris", 0.5), ("merc-lume", "Mercado Lume", 1.2)],
                                                                                            ofertas=[{"id": "o-cafe", "rede": "merc-solaris", "produto": "Café Solar 500 g", "preco_oferta": 21.9, "preco_normal": 26.9, "tipo": "promo", "tags": []}]),
                                                                                  categoria("farmacias", [("farm-lar", "Farmácia Lar", 0.8)])],
           "lista": [{"produto": "Arroz 5 kg", "precos": {"merc-solaris": 24.9, "merc-lume": 26.5}}]}
LINK = "https://exemplo.test/"
# 1.153.0: a loja da internet do Comparar preço, com a nota do Reclame Aqui
COMPARADO = {"o-cafe": {"em": "2026-12-20T13:00:00+00:00", "produto": "Café Solar 500 g", "preco": 21.9,
                        "precos": [{"loja": "Loja Lume", "preco": 17.9, "equivale": 17.9, "online": True, "fonte": "https://www.lojalume.com.br/cafe/p"}]}}
RECLAME = {"ok": True, "em": "2026-12-20T13:00:00+00:00", "empresa": {"nome": "Loja Lume", "link": "https://www.reclameaqui.com.br/empresa/loja-lume/", "site": "lojalume.com.br",
                                                                      "reputacao": "Ótima", "nota": 8.4, "resolve": 90.2, "reclamacoes": 1234}}
FOTO = png_codigo(ean13("789100010001"))
AVALIACAO = {"produto": "Arroz 5 kg", "estado": "pronto", "em": "2026-12-20T10:00:00", "media": 4.6, "total": 1560,
             "fontes": [{"site": f"Loja {n}", "nota": 4.5, "avaliacoes": 300, "link": LINK} for n in ("Um", "Dois", "Três")],
             "veredito": {"comparado": "", "texto": "Vale a pena: cozinha solto e rende bem.", "link": LINK},
             "pros": [{"texto": t, "link": LINK} for t in ("Rende bem", "Fica solto", "Não empapa")], "contras": [{"texto": "O pacote rasga", "link": LINK}],
             "alertas": [{"texto": "Pacote aberto na entrega", "link": LINK}]}
MARCAS = {"produto": "Arroz 5 kg", "estado": "pronto", "em": "2026-12-20T10:00:00", "gostos": {"amados": [], "odiados": [], "ligados": True},
          "linhas": [{"chave": f"c{i}", "nome": f"Arroz {m} 5 kg", "marca": m, "preco": 20 + i, "loja": "Mercado Solaris", "lojas": 1, "quantidade": 5, "unidade": "kg", "por_unidade": 4 + i / 5, "contra": i}
                     for i, m in enumerate(("Serra Azul", "Doce Lar", "Vale Verde", "Sol Nascente", "Campo Belo", "Boa Mesa", "Lume"))]}


def fecha(pg):
    """A janela aberta sai pelo X; o «Salvar as mudanças?», se vier, descarta."""
    if pg.locator("#janela").is_visible():
        pg.click("#jnX")
        if pg.locator("#sairJn").is_visible():
            pg.click("#sairDescartar")
        pg.wait_for_function("() => document.getElementById('janela').hidden && !(history.state && history.state.janela)")


def toca(pg, sel):
    """O toque no botão, esteja a barra dele à vista (o celular e o computador têm barras diferentes) ou não."""
    pg.wait_for_selector(sel, state="attached")
    pg.evaluate("(s) => document.querySelector(s).click()", sel)


def tela(pg, nome):
    """O Agora, o Roteiro, as Ofertas ou uma tela de Mais, sem nada aberto por cima nem a seleção ligada."""
    fecha(pg)
    if pg.locator("#selTopo").is_visible():
        toca(pg, "#selFim")
    if nome in ("lista", "ofertas", "roteiro"):
        toca(pg, f'.tabbar [data-view="{nome}"]')
        pg.wait_for_function("(v) => !document.getElementById('v-' + v).hidden", arg=nome)
    else:
        toca(pg, '.tabbar [data-view="mais"]')
        pg.wait_for_function("() => !(history.state && history.state.tela) && !document.getElementById('maisMenu').hidden")
        toca(pg, f'#maisMenu [data-mais="{nome}"]')
    pg.wait_for_timeout(120)


def abre(onde, *botoes):
    def vai(pg):
        tela(pg, onde)
        for b in botoes:
            toca(pg, b)
            pg.wait_for_timeout(80)
        pg.wait_for_selector("#jnCorpo .jn-acoes", state="attached")
    return vai


def novo_item_colado(pg):
    abre("lista", "#tabAdd", "#textoBtn")(pg)
    pg.fill("#fotoTxt", "Amor, traz arroz, café, leite, pão e sabão em pó. Beijo")


def encarte(pg):
    """O pé do encarte aparece com a foto escolhida (antes, só o Escolher fotos)."""
    tela(pg, "ofertas")
    toca(pg, "#tabAdd")
    pg.set_input_files("#encArq", [{"name": "encarte.png", "mimeType": "image/png", "buffer": FOTO}])
    pg.wait_for_selector("#encLer", state="visible")


def quanto_pagou(pg):
    """1.152.0: do aviso do Comprei hoje; o Desfazer devolve o item às outras janelas."""
    tela(pg, "lista")
    toca(pg, "#wish [data-comprei]")
    toca(pg, "#toastMais")
    pg.wait_for_selector("#jnCorpo #pagoForm", state="attached")


def compra(pg):
    """1.152.0: o Comprar agora do Roteiro; antes, o Comprei hoje da janela de cima volta."""
    fecha(pg)
    if pg.locator("#selDesfazer").is_visible():
        toca(pg, "#selDesfazer")
    abre("roteiro", "[data-comprar]")(pg)


def reclame(pg):
    tela(pg, "ofertas")
    toca(pg, '#deals [data-act="reclame"]')
    pg.wait_for_selector("#jnCorpo .av-media")


def antes(S):
    S.gravar_json(S.OFERTAS, OFERTAS)
    S.gravar_json(S.COMPARACOES, COMPARADO)
    S.grava_segredos({"serpapi": {"key": "chave-serpapi"}})


def depois(pg):
    """O que as janelas da marca, da avaliação e do Falar pedem lá fora, com resposta de mentira."""
    pg.route("**/api/marcas**", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(MARCAS)))
    pg.route("**/api/avaliar**", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(AVALIACAO)))
    pg.route("**/api/reclame-aqui", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(RECLAME)))
    pg.evaluate("() => { navigator.mediaDevices.getUserMedia = () => new Promise(() => {}); }")
    pg.wait_for_function("() => document.querySelectorAll('#wish [data-buscaitem]').length && !document.getElementById('falarBtn').hidden")


JANELAS = [
    ("Novo item", abre("lista", "#tabAdd")),
    ("Novo item com a mensagem", novo_item_colado),
    ("Falar", abre("lista", "#falarBtn")),
    ("Nova lista", abre("lista", "#listasBar [data-lnova]")),
    ("Editar lista", abre("lista", '#listasBar [data-la="semana"]', "#listasExtra [data-lren]")),
    ("Mover itens", abre("lista", '#listasBar [data-la="semana"]', "#listasExtra [data-lmover]")),
    ("Apagar lista", abre("lista", '#listasBar [data-la="mes"]', "#listasExtra [data-ldel]")),
    ("Alterar itens", abre("lista", '#listasBar [data-la="semana"]', "#selBtn", "#selTodos", "#selAlterar")),
    ("Escolher a marca", abre("lista", "#wish [data-buscaitem]")),
    ("Avaliação", abre("lista", "#wish [data-avaliar]")),
    ("Encarte", encarte),
    ("Nova reposição", abre("reposicao", "#tabAdd")),
    ("Um item da Reposição", abre("reposicao", '#repLista [data-rep="aaaa1"]')),
    ("Nova loja", abre("lojas", "#tabAdd")),
    ("Desconto fixo", abre("lojas", "#lojasCats .abre-acoes", "#lojasCats [data-desc]")),
    ("Ordem dos Gráficos", abre("graficos", "#grOrdem")),
    ("Ordem do Relatório", abre("relatorio", "#relOrdem")),
    ("Quanto pagou", quanto_pagou),
    ("Comprar agora", compra),
    ("Loja no Reclame Aqui", reclame),
]

# o aviso de um botão da janela não cobre os botões de baixo nem o título dela
AVISO = """() => { const t = document.getElementById('toast').getBoundingClientRect(), p = document.querySelector('#jnCorpo .jn-acoes').getBoundingClientRect(), x = document.getElementById('jnX').getBoundingClientRect();
  const cruza = (r) => t.left < r.right && t.right > r.left && t.top < r.bottom && t.bottom > r.top;
  return {alto: Math.round(t.top), pe: Math.round(p.top), cobre: cruza(p), fora: t.top < 0 || t.bottom > innerHeight || t.left < 0 || t.right > innerWidth, x: cruza(x)}; }"""


def avisos(url):
    with sync_playwright() as p:
        b = p.chromium.launch()
        for largura, altura in ((390, 844), (320, 568), (844, 390), (1280, 720)):
            tag = f"[{largura}×{altura}]"
            ctx = b.new_context(viewport={"width": largura, "height": altura}, has_touch=largura < 1000, is_mobile=largura < 1000, locale="pt-BR", timezone_id="America/Sao_Paulo")
            ctx.set_default_timeout(9000)
            pg = ctx.new_page()
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            pg.goto(url)
            depois(pg)
            abre("lista", "#tabAdd")(pg)
            pg.wait_for_timeout(300)
            if altura < 420:
                m = pg.evaluate("() => [getComputedStyle(document.querySelector('#jnCorpo .jn-acoes')).position, getComputedStyle(document.querySelector('#jnCorpo .jn-acoes')).boxShadow]")
                check(m[0] == "static", f"{tag} com a tela baixa, os botões ficam no fim do texto, não por cima dos campos ({m})")
                ctx.close()
                continue
            pg.dispatch_event("#novoItem", "pointerdown", {"pointerType": "touch"})
            pg.fill("#novoItem", f"Biscoito {largura}")
            pg.click("#addOutro")
            pg.wait_for_function("() => !document.getElementById('toast').hidden")
            pg.wait_for_timeout(450)
            m = pg.evaluate(AVISO)
            check(not m["cobre"] and not m["fora"], f"{tag} o aviso aparece inteiro e não cobre os botões de baixo ({m})")
            check(pg.locator("#addOk").is_visible(), f"{tag} o Adicionar e abrir outro deixa a janela aberta, com o Adicionar à vista")
            pg.screenshot(path=SHOTS + f"/ecpe-aviso-{largura}.png")
            check(not erros, f"{tag} sem erro na página ({erros[:2]})")
            ctx.close()
        b.close()


def main():
    ha = HAFalso()
    ha.tarefa_ia("ai_task.casa", "Casa")
    ha.estados["stt.casa"] = estado("stt.casa", "unknown", friendly_name="Casa")
    ha.pipelines = {"pipelines": [{"id": "p1", "name": "Casa", "stt_engine": "stt.casa", "stt_language": "pt-BR"}], "preferred_pipeline": "p1"}
    with App(CFG, buscar=False, antes=antes, ha=ha) as app:
        regua = Pe(app.url, JANELAS, janela=".jn-corpo", pe=".jn-acoes", pronto=".tabbar:visible, #lado:visible", antes=depois, espera=350)
        erros = regua.medir()
        for (nome, largura), r in regua.vistos.items():
            meus = [e for e in erros if e.startswith(f"{nome} ({largura} px)")]
            check(not meus, f"[{largura}] {nome}: os botões de baixo à vista, no fim da janela ({'; '.join(meus) or 'vão de ' + str(r.get('vao')) + ' px, ' + str(round(r.get('alto', 0))) + ' px para rolar'})")
        rolam = sorted({n for (n, _), r in regua.vistos.items() if r.get("alto", 0) > 60})
        check(len(rolam) >= 5, f"janelas compridas para medir com os botões presos ({rolam})")
        avisos(app.url)
    resumo()


main()
sys.exit(0)
