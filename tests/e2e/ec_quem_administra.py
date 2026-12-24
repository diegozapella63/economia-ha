# 1.145.0 (o combinado dos 8 apps; o dono: "sim para todos"): só quem administra o Home Assistant importa, restaura e apaga tudo.
# - quem não administra não vê o Importar, as Versões anteriores, o Começar do zero, o Ver backups nem o Importar lista do Vamos
#   começar; o Criar backup, sozinho, fica como os outros botões da aba; o aviso dos dados que não abriram diz a quem pedir;
# - quem administra, e quando o app não sabe quem é, vê tudo; aí o servidor confere, e a tela mostra a frase dele;
# - o .json do Exportar é juntado à lista pela tela: com a recusa, nada entra.
# O Home Assistant e o app ficam na mesma origem, como no Ingress. Casa, pessoas e itens inventados.
import asyncio
import json

from playwright.async_api import async_playwright

from base_e2e import CEP, App, HAFalso, abrir_mais, check, espera, pagina, resumo, shot

CASA = [{"id": "u-ana", "is_owner": True, "group_ids": ["system-admin"]}, {"id": "u-beto", "is_owner": False, "group_ids": ["system-users"]}]
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Arroz de Exemplo"}, {"produto": "Feijão de Exemplo"}]}
TODOS = ["Exportar", "Backup na pasta share", "Importar", "Versões anteriores", "Onde ficam os dados", "Começar do zero"]
SO = "Só quem administra o Home Assistant "
PEDE = "Quem administra o Home Assistant pode restaurar uma versão."
DADOS = """() => { const v = (e) => !!(e && e.getClientRects().length), q = (s) => [...document.querySelectorAll(s)].filter(v);
  const c = document.getElementById('bkCriar'), s = c.closest('section'), e = getComputedStyle(s), p = parseFloat(e.paddingLeft) + parseFloat(e.borderLeftWidth), r = c.getBoundingClientRect(), k = s.getBoundingClientRect();
  return {cartoes: q('#mp-dados > section').map((x) => x.querySelector('h2').textContent.trim()), bk: q('#bkCriar, #bkVer').map((x) => x.textContent.trim()),
    texto: document.getElementById('mp-dados').innerText, largura: Math.round(r.width), dentro: Math.round(k.width - 2 * p), direita: Math.round(k.right - p - r.right),
    aviso: v(document.getElementById('dadosNao')) ? document.querySelector('#dadosNao .sec-meta').textContent : '', sobra: document.documentElement.scrollWidth - innerWidth}; }"""
AGORA = """() => { const v = (e) => !!(e && e.getClientRects().length), c = document.getElementById('dadosAviso');
  return {txt: v(c) ? document.getElementById('dadosTxt').textContent : '', botoes: [...c.querySelectorAll('button')].filter(v).map((b) => b.textContent.trim()), linha: v(c.querySelector('.row-form')),
    comecar: [...document.querySelectorAll('#comecar button')].filter(v).map((b) => b.textContent.trim()), sobra: document.documentElement.scrollWidth - innerWidth}; }"""


async def na_casa(p, app, usuario, quem, largura=390, altura=844, escuro=False):
    """O EconomIA dentro do Home Assistant: usuario é o hass.user da página em volta; quem, a pessoa que o Ingress diz ao servidor."""
    b, pg = await pagina(p, largura, altura, escuro=escuro, toque=largura < 1000)
    base = app.url.rstrip("/")
    volta = f"""<!doctype html><html><body style="margin:0"><home-assistant></home-assistant><iframe src="/app/" style="position:fixed;inset:0;width:100%;height:100%;border:0"></iframe>
<script>document.querySelector("home-assistant").hass = {{ themes: {{ darkMode: {json.dumps(escuro)} }}, user: {json.dumps(usuario)} }};</script></body></html>"""

    async def servir(route):
        url = route.request.url
        if url.rstrip("/") == "http://ha.test":
            await route.fulfill(body=volta, content_type="text/html")
        elif url.startswith("http://ha.test/app/"):
            r = await route.fetch(url=base + "/" + url[len("http://ha.test/app/"):], headers={**route.request.headers, "x-remote-user-id": quem})
            await route.fulfill(response=r)
        else:
            await route.fulfill(status=404, body="")

    await pg.context.route("http://ha.test/**", servir)
    await pg.goto("http://ha.test/")
    for _ in range(100):
        if len(pg.frames) > 1 and pg.frames[1].url.startswith("http://ha.test/app/"):
            break
        await pg.wait_for_timeout(50)
    fr = pg.frames[1]
    await espera(fr, "() => document.getElementById('v-lista') && !document.getElementById('v-lista').hidden && !!document.getElementById('heroData').textContent")
    return b, pg, fr


async def fecha(b, pg):
    await pg.context.unroute_all(behavior="ignoreErrors")  # um pedido que ainda estava no ar não derruba o teste
    await b.close()


def casa(app):
    return [i["produto"] for i in app.config_salva().get("lista", [])]


async def os_cartoes(p, app):
    for largura, altura, escuro in ((320, 700, False), (390, 844, True), (1280, 900, False)):
        for usuario, dono in (({"id": "u-beto", "is_admin": False}, False), ({"id": "u-ana", "is_admin": True}, True), (None, True)):
            if usuario is None and largura != 390:
                continue
            b, pg, fr = await na_casa(p, app, usuario, (usuario or CASA[0])["id"], largura, altura, escuro)
            quem = "quem administra" if usuario and dono else "sem saber quem é" if dono else "quem não administra"
            await abrir_mais(fr, "dados", largura > 999)
            d = await fr.evaluate(DADOS)
            check(d["cartoes"] == (TODOS if dono else ["Exportar", "Backup na pasta share", "Onde ficam os dados"]), f"[{largura}] {quem}: os cartões ({d['cartoes']})")
            check(d["bk"] == (["Criar backup", "Ver backups"] if dono else ["Criar backup"]) and d["sobra"] <= 0, f"[{largura}] {quem}: os botões do Backup ({d['bk']})")
            if not dono:
                falta = [t for t in ("Importar", "Versões anteriores", "Apagar tudo", "Ver backups") if t in d["texto"]]
                check(not falta, f"[{largura}] nada na aba fala do que a pessoa não vê ({falta})")
                check(d["largura"] == (280 if largura > 999 else d["dentro"]) and d["direita"] == 0, f"[{largura}] o Criar backup sozinho, como os outros botões ({d['largura']} de {d['dentro']}, {d['direita']} à direita)")
                await shot(pg, f"quem-administra-{largura}")
            check(not pg.erros, f"[{largura}] sem erros na página {pg.erros}")
            await fecha(b, pg)


async def o_servidor_recusa(p, app):
    """Sem saber quem é, os botões aparecem; o servidor diz não, e a tela mostra a frase dele, sem mudar nada."""
    outra = {"lista": [{"produto": "Detergente de Exemplo"}]}
    arq = {"name": "economia.json", "mimeType": "application/json", "buffer": json.dumps(outra).encode()}
    versao = app.api("POST", "/api/versoes/guardar", {"motivo": "limpar"})["nome"]
    check(bool(versao), "há uma versão para restaurar")
    antes = casa(app)
    b, pg, fr = await na_casa(p, app, None, "u-beto")
    await abrir_mais(fr, "dados")
    await fr.set_input_files("#impArq", arq)
    await espera(fr, "() => document.getElementById('impMsg').textContent !== ''")
    check(await fr.text_content("#impMsg") == SO + "importa dados." and await fr.locator("#impMsg.err").count() == 1, f"o .json: a frase do servidor ({await fr.text_content('#impMsg')})")
    await fr.evaluate("() => { document.getElementById('impMsg').textContent = ''; }")
    await fr.set_input_files("#impArq", {"name": "lista.xlsx", "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "buffer": b"PK"})
    await espera(fr, "() => document.getElementById('impMsg').textContent !== ''")
    check(await fr.text_content("#impMsg") == SO + "importa dados.", "a planilha: a mesma frase")
    await fr.click("#zeroBtn")
    await fr.click("#zeroSim")
    await espera(fr, "() => document.getElementById('zeroMsg').textContent !== ''")
    check(await fr.text_content("#zeroMsg") == SO + "apaga tudo.", f"o Apagar tudo ({await fr.text_content('#zeroMsg')})")
    await fr.click("#verBtn")
    await fr.click('#verLista [data-ver="0"]')
    await fr.click('#verLista [data-ver-sim="0"]')
    await espera(fr, "() => !!document.querySelector('#jnCorpo .hint.err')")
    check(await fr.text_content("#jnCorpo .hint.err") == SO + "restaura uma cópia.", "o Restaurar de uma versão")
    check(casa(app) == antes and await fr.evaluate("() => document.querySelectorAll('#wish li[data-k]').length") == 2, f"e a lista continua a mesma ({casa(app)})")
    check(not pg.erros, f"sem erros na página {pg.erros}")
    await fecha(b, pg)
    # quem administra importa
    b, pg, fr = await na_casa(p, app, {"id": "u-ana", "is_admin": True}, "u-ana")
    await abrir_mais(fr, "dados")
    await fr.set_input_files("#impArq", arq)
    await espera(fr, "() => /entrou na lista/.test(document.getElementById('impMsg').textContent)")
    await espera(fr, "() => document.getElementById('toast').textContent === 'Lista importada'")
    check(casa(app) == antes + ["Detergente de Exemplo"], f"quem administra importa ({casa(app)})")
    await fecha(b, pg)


async def o_agora(p):
    for usuario in ({"id": "u-beto", "is_admin": False}, {"id": "u-ana", "is_admin": True}):
        dono, ha = usuario["is_admin"], HAFalso()
        ha.usuarios = CASA
        with App({}, buscar=False, ha=ha) as app:  # a casa nova: o Vamos começar
            b, pg, fr = await na_casa(p, app, usuario, usuario["id"], 320, 700)
            await espera(fr, "() => !document.getElementById('comecar').hidden")
            v = await fr.evaluate(AGORA)
            check(v["comecar"] == ["Salvar o CEP", "Adicionar item"] + (["Importar lista"] if dono else []) and v["sobra"] <= 0, f"Vamos começar, administra {dono}: {v}")
            await fecha(b, pg)
        ha = HAFalso()
        ha.usuarios = CASA
        with App(CFG, buscar=False, ha=ha) as app:  # os dados que não abriram, sem nenhuma versão
            with open(app.S.CONFIG, "rb") as f:
                inteiro = f.read()
            with open(app.S.CONFIG, "wb") as f:
                f.write(inteiro[:len(inteiro) // 2])
            b, pg, fr = await na_casa(p, app, usuario, usuario["id"])
            await espera(fr, "() => !document.getElementById('dadosAviso').hidden")
            v = await fr.evaluate(AGORA)
            como = "Restaure um backup ou importe um arquivo." if dono else PEDE
            check(v["txt"] == "Não consegui abrir os dados guardados. Nada foi apagado. " + como and v["botoes"] == (["Ver backups"] if dono else []) and v["linha"] == dono, f"não abriram, administra {dono}: {v}")
            await shot(pg, f"quem-administra-nao-abriu-{'ana' if dono else 'beto'}")
            await abrir_mais(fr, "dados")
            d = await fr.evaluate(DADOS)
            check(como in d["aviso"] and "ficam desligados" in d["aviso"], f"e em Dados ({d['aviso']})")
            # com uma versão boa: o app já voltou a ela
            with open(app.S.CONFIG, "wb") as f:
                f.write(inteiro)
            app.S.guardar_versao("importar", forcar=True)
            with open(app.S.CONFIG, "wb") as f:
                f.write(inteiro[:len(inteiro) // 2])
            await fecha(b, pg)
            b, pg, fr = await na_casa(p, app, usuario, usuario["id"])
            await espera(fr, "() => !document.getElementById('dadosAviso').hidden")
            v = await fr.evaluate(AGORA)
            check("Voltei à versão" in v["txt"] and v["botoes"] == (["Ver versões", "Entendi"] if dono else ["Entendi"]), f"voltou a uma versão, administra {dono}: {v}")
            await fecha(b, pg)


async def main():
    ha = HAFalso()
    ha.usuarios = CASA
    async with async_playwright() as p:
        with App(CFG, buscar=False, ha=ha) as app:
            await os_cartoes(p, app)
            await o_servidor_recusa(p, app)
        await o_agora(p)
    resumo()


asyncio.run(main())
