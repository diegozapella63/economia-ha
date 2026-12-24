# O arquivo dos dados que estragou (1.144.0, a revisão final): o config.json cortado pela metade não vira uma casa vazia.
# - com uma versão de antes que abre, o app volta a ela, e o alto do Agora conta: «Os dados não abriram», a data da versão, o
#   Ver versões e o Entendi, que tira o aviso para a casa toda;
# - sem nenhuma, o aviso com o Ver backups; o que a pessoa põe na lista espera na tela, nada é gravado por cima, e em
#   Configurações › Dados o Exportar e o Criar backup ficam apagados, com o porquê em cima; os Gráficos e o Relatório dizem o
#   mesmo, sem os zeros de uma casa vazia, e o Baixar PDF fica apagado;
# - o Restaurar traz a casa de volta, com o que esperava na tela junto; o Importar e o Começar do zero também saem dali.
# Casa e itens inventados.
import asyncio
import json
import os

from playwright.async_api import async_playwright

from base_e2e import CEP, App, abrir_mais, adicionar, check, espera, pagina, resumo, shot

CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Arroz de Exemplo"}, {"produto": "Feijão de Exemplo"}]}
NAO = "Não consegui abrir os dados guardados. Nada foi apagado. Restaure um backup ou importe um arquivo."
CARTAO = """() => { const c = document.getElementById('dadosAviso'), v = (e) => !!(e && e.getClientRects().length);
  const q = (s) => v(document.querySelector(s));
  return {tem: v(c), titulo: c.querySelector('h2').textContent.trim(), txt: document.getElementById('dadosTxt').textContent,
    botoes: [...c.querySelectorAll('button')].filter(v).map((b) => b.textContent.trim()), icones: [...c.querySelectorAll('button')].filter(v).every((b) => b.querySelector('svg')),
    primeiro: [...document.querySelectorAll('#v-lista .panel')].filter(v)[0] === c, abre: c.querySelector('.sec-head').getAttribute('role'),
    comecar: q('#comecar'), banner: q('#bannerAcao'), itens: [...document.querySelectorAll('#wish li[data-k]')].length,
    sobra: document.documentElement.scrollWidth - innerWidth}; }"""
REL = """(tela) => { const v = (e) => !!(e && e.getClientRects().length), c = document.getElementById(tela === 'graficos' ? 'grCorpo' : 'relCorpo'), a = document.getElementById('relPdf');
  return {frase: (c.querySelector('.hint') || {textContent: ''}).textContent, zeros: c.querySelectorAll('.g-num, .g-svg, .rel-cab').length, tentar: v(c.querySelector('[data-tenta]')),
    pdf: [a.getAttribute('href'), getComputedStyle(a).opacity < .6], sobra: document.documentElement.scrollWidth - innerWidth}; }"""
DADOS = """() => { const v = (e) => !!(e && e.getClientRects().length); const a = ['expXlsx', 'expJson', 'expOf'].map((i) => document.getElementById(i));
  return {aviso: v(document.getElementById('dadosNao')) ? document.querySelector('#dadosNao .sec-meta').textContent : '',
    baixar: a.filter((x) => x.getAttribute('href')).length, apagados: a.filter((x) => getComputedStyle(x).opacity < .6).length,
    criar: !document.getElementById('bkCriar').disabled, sobra: document.documentElement.scrollWidth - innerWidth}; }"""


def corta(app):
    with open(app.S.CONFIG, "rb") as f:
        b = f.read()
    with open(app.S.CONFIG, "wb") as f:
        f.write(b[:len(b) // 2])
    return b[:len(b) // 2]


def arquivo(app):
    with open(app.S.CONFIG, "rb") as f:
        return f.read()


def nomes(app):
    return [i["produto"] for i in app.config_salva()["lista"]]


async def voltou(p):
    for largura, altura, escuro in ((390, 844, True), (1280, 900, False)):
        with App(CFG, buscar=False) as app:
            nome = app.S.guardar_versao("importar", forcar=True)
            app.S.gravar_config(dict(app.config_salva(), lista=CFG["lista"] + [{"produto": "Depois da versão"}]))
            corta(app)
            b, pg = await pagina(p, largura, altura, escuro=escuro, toque=largura < 1000)
            await pg.goto(app.url)
            await espera(pg, "() => !document.getElementById('dadosAviso').hidden")
            v = await pg.evaluate(CARTAO)
            d = app.S.datetime.strptime(nome[7:22], "%Y%m%d-%H%M%S")
            check(v["titulo"] == "Os dados não abriram" and v["txt"] == f"O arquivo dos dados estragou. Voltei à versão de {d:%d/%m/%Y, %H:%M}. O que mudou depois dela se perdeu.",
                  f"[{largura}] o aviso diz a que versão voltou ({v['txt']})")
            check(v["primeiro"] and v["botoes"] == ["Ver versões", "Entendi"] and v["icones"] and not v["abre"], f"[{largura}] é o 1º cartão do Agora, com os dois botões, e não fecha pelo título ({v})")
            check(v["itens"] == 2 and not v["comecar"] and v["sobra"] <= 0, f"[{largura}] a lista da versão, sem o Vamos começar ({v})")
            await shot(pg, f"dados-voltou-{largura}")
            await pg.click("#dadosVer")
            await espera(pg, "() => document.querySelectorAll('#verLista li').length === 1")
            check((await pg.inner_text("#jnTitTxt")).strip() == "Versões anteriores", f"[{largura}] o Ver versões abre a janela")
            await pg.keyboard.press("Escape")
            await espera(pg, "() => document.getElementById('janela').hidden")
            await pg.click("#dadosEntendi")
            await espera(pg, "() => document.getElementById('dadosAviso').hidden")
            await pg.reload()
            await espera(pg, "() => document.querySelectorAll('#wish li[data-k]').length === 2")
            check(not (await pg.evaluate(CARTAO))["tem"], f"[{largura}] o Entendi tira o aviso, também depois de abrir de novo")
            check(not pg.erros, f"[{largura}] sem erros na página {pg.erros}")
            await b.close()


async def nao_abriu(p):
    for largura, altura, escuro in ((390, 844, False), (1280, 900, True)):
        with App(CFG, buscar=False) as app:
            app.S.criar_backup()
            cortado = corta(app)
            b, pg = await pagina(p, largura, altura, escuro=escuro, toque=largura < 1000)
            await pg.goto(app.url)
            await espera(pg, "() => !document.getElementById('dadosAviso').hidden")
            v = await pg.evaluate(CARTAO)
            check(v["txt"] == NAO and v["botoes"] == ["Ver backups"] and v["primeiro"], f"[{largura}] sem versão: o aviso com o Ver backups ({v})")
            check(not v["comecar"] and not v["banner"] and v["itens"] == 0 and v["sobra"] <= 0, f"[{largura}] sem o Vamos começar nem o Salvar o CEP ({v})")
            await shot(pg, f"dados-nao-abriu-{largura}")
            await adicionar(pg, "Café de Exemplo")
            await espera(pg, "() => /por salvar/.test(document.getElementById('porSalvar').textContent)")
            check(arquivo(app) == cortado, f"[{largura}] o item posto espera na tela e nada é gravado por cima")
            await abrir_mais(pg, "dados", largura > 999)
            d = await pg.evaluate(DADOS)
            check(d["aviso"].startswith(NAO) and "ficam desligados" in d["aviso"], f"[{largura}] em Dados, o porquê em cima ({d['aviso']})")
            check(d["baixar"] == 0 and d["apagados"] == 3 and not d["criar"] and d["sobra"] <= 0, f"[{largura}] o Exportar e o Criar backup apagados ({d})")
            await pg.evaluate("() => window.scrollTo(0, 0)")
            await shot(pg, f"dados-nao-abriu-config-{largura}")
            for tela in ("graficos", "relatorio"):
                await abrir_mais(pg, tela, largura > 999)
                await espera(pg, f"() => document.querySelector('#{'grCorpo' if tela == 'graficos' else 'relCorpo'} [data-tenta]')")  # o Carregando… também é uma .hint
                r = await pg.evaluate(REL, tela)
                check(r["frase"] == app.S.NAO_ABRIU_TXT and r["zeros"] == 0 and r["tentar"] and r["sobra"] <= 0, f"[{largura}] {tela}: o porquê, sem os zeros de uma casa vazia ({r})")
            check(r["pdf"] == [None, True], f"[{largura}] o Baixar PDF apagado ({r['pdf']})")
            await shot(pg, f"dados-nao-abriu-relatorio-{largura}")
            await abrir_mais(pg, "dados", largura > 999)
            await pg.click("#bkVer")
            await pg.click('#bkLista [data-bk="0"]')
            await pg.click('#bkLista [data-bk-sim="0"]')
            await espera(pg, "() => document.getElementById('janela').hidden && document.getElementById('dadosAviso').hidden")
            await espera(pg, "() => document.getElementById('porSalvar').hidden")
            check(sorted(nomes(app)) == ["Arroz de Exemplo", "Café de Exemplo", "Feijão de Exemplo"], f"[{largura}] o backup volta, com o que esperava na tela ({nomes(app)})")
            check(app.config_salva()["cep"] == CEP, f"[{largura}] e o CEP da casa")
            d = await pg.evaluate(DADOS)
            check(not d["aviso"] and d["baixar"] == 3 and d["criar"], f"[{largura}] o Exportar e o Criar backup voltam ({d})")
            await abrir_mais(pg, "relatorio", largura > 999)
            await espera(pg, "() => document.querySelector('#relCorpo .rel-cab')")
            r = await pg.evaluate(REL, "relatorio")
            check(r["zeros"] > 1 and not r["frase"] and r["pdf"][0].startswith("api/relatorio.pdf?") and not r["pdf"][1], f"[{largura}] e o Relatório, com o Baixar PDF ({r})")
            check(not pg.erros, f"[{largura}] sem erros na página {pg.erros}")
            await b.close()


async def importar_e_zerar(p):
    with App(CFG, buscar=False) as app:
        exportado = json.dumps(app.api("GET", "/api/exportar/lista.json"))
        cortado = corta(app)
        b, pg = await pagina(p)
        await pg.goto(app.url)
        await espera(pg, "() => !document.getElementById('dadosAviso').hidden")
        await abrir_mais(pg, "dados")
        await pg.set_input_files("#impArq", {"name": "economia.json", "mimeType": "application/json", "buffer": exportado.encode()})
        await espera(pg, "() => document.getElementById('dadosAviso').hidden")
        check(nomes(app) == ["Arroz de Exemplo", "Feijão de Exemplo"] and "importar" not in app.config_salva(), f"o Importar grava a casa de volta ({nomes(app)})")
        check(cortado in [open(os.path.join(app.S.DATA, f), "rb").read() for f in os.listdir(app.S.DATA) if ".ruim-" in f], "e a cópia do arquivo estragado continua ao lado")
        # de novo sem abrir: o Começar do zero
        corta(app)
        await pg.reload()
        await espera(pg, "() => !document.getElementById('dadosAviso').hidden")
        await abrir_mais(pg, "dados")
        await pg.click("#zeroBtn")
        t = await pg.inner_text("#zeroTxt")
        check("continua guardado" in t and "Versões" not in t, f"o Começar do zero não promete uma cópia que não há ({t})")
        await pg.click("#zeroSim")
        await espera(pg, "() => document.getElementById('dadosAviso').hidden && document.getElementById('zeroConf').hidden")
        check(app.config_salva().get("lista", []) == [], "e a casa começa vazia")
        check(not pg.erros, f"sem erros na página {pg.erros}")
        await b.close()


async def main():
    async with async_playwright() as p:
        await voltou(p)
        await nao_abriu(p)
        await importar_e_zerar(p)
    resumo()


asyncio.run(main())
