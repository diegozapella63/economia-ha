# 1.109.0 (o dono, em Mais › Reposição: "Se tem a foto você mostra aqui?"): a foto do consumível do InventarIA à esquerda da
# linha, como a miniatura das linhas do InventarIA (48 px no celular, cantos de 6 px); sem foto (o da pessoa, o remédio do
# CronologIA, o consumível sem foto ou a que não carrega), a linha fica como era. O navegador só fala com o EconomIA. Em 390 e
# 320 px, o nome comprido quebra ao lado da foto e do − e + (ou do ⋯). O InventarIA de mentira e a foto gerada aqui; tudo inventado.
# E (o dono, com o print da lista vazia no computador: "deletar o nova reposição debaixo, já tem o de cima") a lista vazia
# sem a Nova reposição no fim: o cartão só com a frase; o do alto (no computador) e o + da barra (no celular) criam.
# 1.125.0 (o dono: "criar botão de deletar aqui da lista e deixar em 2 colunas dentro de cada card"; "na escolha do outro app
# colocar a imagem do consumivel aqui"; "e também mostrar a imagem do consumivel na tela"): o Apagar em cada linha, com o
# Desfazer; no computador, as linhas de cada cartão em duas colunas; a foto no Escolher de outro app; o item escolhido guarda o
# id do consumível (a foto vem por ele).
import asyncio
import datetime
import json
import os
import zoneinfo

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_mais, check, espera, pagina, resumo
from test_reposicao import InventarioFalso

HOJE = datetime.datetime.now(zoneinfo.ZoneInfo("America/Sao_Paulo")).date()
dia = lambda n: (HOJE + datetime.timedelta(days=n)).isoformat()
LONGO = "Sabão líquido Coral para roupas delicadas, refil de 3 litros"
FORA = "() => document.documentElement.scrollWidth - document.documentElement.clientWidth"


def config():
    return {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [], "repor": {"cronologia": True, "inventario": True},
            "reposicao": [{"id": "rf1", "nome": LONGO, "cada": 2, "unidade": "mes", "desde": dia(-10), "origem": "inventario"},
                          {"id": "rf2", "nome": "Ração Rex", "cada": 30, "unidade": "dia", "desde": dia(-5), "origem": "inventario"},
                          {"id": "rf3", "nome": "Café Sol 500 g", "cada": 1, "unidade": "semana", "desde": dia(-3)},
                          {"id": "rf4", "nome": "Vitamina D", "cada": 1, "unidade": "mes", "desde": dia(-3), "origem": "cronologia"},
                          {"id": "rf5", "nome": "Pilhas AA", "cada": 6, "unidade": "mes", "desde": dia(-3), "origem": "inventario"}]}


def casa(app, inv):
    raiz = os.path.dirname(os.path.join(app.pasta, "share"))
    for nome, dado in (("cronologia", {"app": "CronologIA", "versao": "1.106.0", "remedios": [{"nome": "Vitamina D", "dose": "1 cápsula", "vezes": 1}]}),
                       ("inventario", {"url": inv.url, "chave": inv.chave})):
        os.makedirs(os.path.join(raiz, nome), exist_ok=True)
        with open(os.path.join(raiz, nome, "integracao.json"), "w", encoding="utf-8") as f:
            json.dump(dado, f)


async def foto_gerada(p):
    """Um JPEG desenhado aqui (um degradê), nunca uma foto de verdade."""
    b = await p.chromium.launch()
    pg = await b.new_page(viewport={"width": 240, "height": 240})
    await pg.set_content('<body style="margin:0"><div style="width:240px;height:240px;background:linear-gradient(135deg,#e8a33d,#3d7be8)"></div></body>')
    d = await pg.screenshot(type="jpeg", quality=80)
    await b.close()
    return d


LINHAS = """() => [...document.querySelectorAll('#repLista .hist-row')].map((l) => {
  const im = l.querySelector('img.rep-foto'), b = l.querySelector('.hist-add b'), add = l.querySelector('.hist-add'), lr = l.getBoundingClientRect();
  const bts = [...l.querySelectorAll('.rep-dias > button')].filter((x) => x.getClientRects().length).map((x) => x.getBoundingClientRect());
  const ir = im && im.getBoundingClientRect(), br = b.getBoundingClientRect(), ar = add.getBoundingClientRect(), cs = im && getComputedStyle(im);
  return {nome: b.childNodes[0].textContent, foto:  // o nome, sem o «InventarIA» do .rep-de
    im ? [im.getAttribute('src'), Math.round(ir.width), Math.round(ir.height), cs.borderRadius, cs.objectFit,
            im.complete && im.naturalWidth > 0, Math.round(ir.left - lr.left), Math.round(ar.left - ir.right), Math.round(ir.top - lr.top), Math.round(lr.bottom - ir.bottom)] : null,
          esq: Math.round(ar.left - lr.left), linhas: Math.round(br.height / parseFloat(getComputedStyle(b).lineHeight || 20)),
          dir: Math.round((bts.length ? Math.min(...bts.map((r) => r.left)) : lr.right) - ar.right), bts: bts.length, alto: Math.round(lr.height),
          sai: l.scrollWidth - l.clientWidth}; })"""


async def tela(p, inv, largura):
    tag = f"[{largura}]"
    with App(config(), buscar=False) as app:
        casa(app, inv)
        b, pg = await pagina(p, largura=largura, altura=800)
        pedidos = []
        pg.on("request", lambda r: pedidos.append(r.url))
        await pg.goto(app.url)
        await pg.wait_for_timeout(800)
        await abrir_mais(pg, "reposicao")
        await espera(pg, "() => document.querySelectorAll('#repLista img.rep-foto').length === 1 && [...document.querySelectorAll('#repLista img.rep-foto')].every((i) => i.complete && i.naturalWidth > 0)")
        await pg.wait_for_timeout(300)
        ls = {x["nome"]: x for x in await pg.evaluate(LINHAS)}
        check(LONGO in ls, f"{tag} a linha do consumível ({list(ls)})")
        f = (ls.get(LONGO) or {}).get("foto")
        check(f and f[0] == "api/reposicao/foto?id=c1" and f[5], f"{tag} a foto do consumível, pela rota do EconomIA ({f})")
        check(f and f[1:5] == [48, 48, "6px", "cover"], f"{tag} 48 px, cantos de 6 px, sem deformar, como no InventarIA ({f and f[1:5]})")
        check(f and f[6] == 0 and f[7] == 12 and abs(f[8] - f[9]) <= 1, f"{tag} à esquerda, 12 px até o nome, no meio da linha ({f and f[6:]})")
        check([n for n, x in ls.items() if x["foto"]] == [LONGO], f"{tag} sem foto (o da pessoa, o remédio, o sem foto e a que não carregou), nada ({[n for n, x in ls.items() if x['foto']]})")
        check(all(x["esq"] == 0 for n, x in ls.items() if n != LONGO), f"{tag} as linhas sem foto como eram ({[x['esq'] for x in ls.values()]})")
        lg = ls.get(LONGO) or {"linhas": 0, "dir": 0, "esq": 0, "sai": 0, "alto": 0, "bts": 0}
        check(lg["linhas"] >= 2 and lg["dir"] >= 8 and lg["sai"] <= 0 and lg["bts"] == (3 if largura >= 380 else 2),
              f"{tag} o nome comprido quebra entre a foto e os botões ({lg})")
        check(all(x["sai"] <= 0 for x in ls.values()) and await pg.evaluate(FORA) <= 0, f"{tag} nada passa da largura")
        de_fora = [u for u in pedidos if u.startswith(inv.url)]
        check(not de_fora and any("api/reposicao/foto?id=c5" in u for u in pedidos), f"{tag} o navegador nunca fala com o InventarIA ({de_fora})")
        check([q for q in inv.pedidos if q[0].endswith("/foto")] and all(q[1] == "Bearer " + inv.chave for q in inv.pedidos), f"{tag} o servidor pede com a chave")
        await pg.locator("#repLista .hist-row", has_text="Sabão líquido").screenshot(path=os.path.join(SHOTS, f"ecc-rep-foto-{largura}.png"))
        if largura == 390:
            await pg.screenshot(path=os.path.join(SHOTS, "ecc-rep-foto.png"))
            # 1.130.1 (fotos em tamanho maior): o toque na foto abre a foto ampliada, que fecha no ×
            await pg.click("#repLista img.rep-foto")
            await espera(pg, "() => !document.getElementById('fotoLb').hidden")
            check("api/reposicao/foto?id=c1" in (await pg.get_attribute("#fotoLbImg", "src") or "") and await pg.locator("#janela").is_hidden(), "o toque na foto abre a foto ampliada")
            await pg.click("#fotoLbX")
            await espera(pg, "() => document.getElementById('fotoLb').hidden")
            # a foto que não carregou não é pedida de novo ao pintar a lista outra vez
            n = sum("id=c5" in u for u in pedidos)
            await pg.fill("#repBusca", "a")
            await pg.wait_for_timeout(400)
            check(sum("id=c5" in u for u in pedidos) == n and await pg.locator("#repLista img.rep-foto").count() == 1, "a foto que falhou não volta")
        check(not pg.erros, f"{tag} sem erros na página {pg.erros}")
        await b.close()


async def computador(p, inv):
    tag = "[1280]"
    cfg = dict(config(), reposicao=[r for r in config()["reposicao"] if r["id"] in ("rf2", "rf3", "rf4")])
    with App(cfg, buscar=False) as app:
        casa(app, inv)
        b, pg = await pagina(p, largura=1280, altura=900, toque=False)
        await pg.goto(app.url)
        await pg.wait_for_timeout(800)
        await abrir_mais(pg, "reposicao", True)
        await espera(pg, "() => document.querySelectorAll('#repLista .hist-row').length === 3")
        await pg.click('#repAgrupar [data-rep-agrupar="nenhum"]')
        await pg.wait_for_timeout(300)
        col = await pg.evaluate("""() => { const u = document.querySelector('#repLista .rep-lista'), ls = [...u.children].map((l) => l.getBoundingClientRect());
          return [getComputedStyle(u).gridTemplateColumns.split(' ').length, Math.round(ls[0].top) === Math.round(ls[1].top), Math.round(ls[1].left - ls[0].right),
                  getComputedStyle(u.children[1]).borderTopWidth, Math.round(ls[2].left) === Math.round(ls[0].left)]; }""")
        check(col == [2, True, 28, "0px", True], f"{tag} duas colunas no cartão, 28 px entre elas, a de cima de cada uma sem o traço ({col})")
        # o Apagar de cada linha: vermelho, com a lixeira; sai na hora, com o Desfazer
        # (o servidor dá ids novos aos itens: o botão é achado pelo nome)
        ap = pg.locator('#repLista [data-rep-apaga][aria-label="Apagar: Café Sol 500 g"]')
        cor = await ap.evaluate("(b) => [b.getAttribute('aria-label'), b.title, !!b.querySelector('svg'), getComputedStyle(b).color === getComputedStyle(document.querySelector('#repApagar')).color]")
        check(cor == ["Apagar: Café Sol 500 g", "Apagar", True, True], f"{tag} o Apagar da linha, só o ícone, em vermelho como o da janela ({cor})")
        await ap.click()
        await espera(pg, "() => /saiu da reposição/.test(document.getElementById('toast').textContent)")
        await pg.wait_for_timeout(500)
        check([r["nome"] for r in app.config_salva()["reposicao"]] == ["Ração Rex", "Vitamina D"] and await pg.locator("#repLista .hist-row").count() == 2, f"{tag} saiu da lista e fica salvo")
        await pg.click("#toast #selDesfazer")
        await espera(pg, "() => document.querySelectorAll('#repLista .hist-row').length === 3")
        await pg.wait_for_timeout(500)
        check(sorted(r["nome"] for r in app.config_salva()["reposicao"]) == ["Café Sol 500 g", "Ração Rex", "Vitamina D"], f"{tag} o Desfazer traz de volta")
        await pg.locator("#mp-reposicao").screenshot(path=os.path.join(SHOTS, "ecc-rep-duas-colunas.png"))
        # a foto no Escolher de outro app
        await pg.click('.top-acts [data-acao="adicionar"]')
        await espera(pg, "() => !document.getElementById('janela').hidden && !document.getElementById('repFonte').hidden")
        await pg.click("#repFonte", force=True)
        await espera(pg, "() => !!document.querySelector('.ss-wrap.in .ss-opt')")
        await pg.wait_for_timeout(600)
        ops = await pg.evaluate("""() => [...document.querySelectorAll('.ss-wrap.in .ss-opt')].map((o) => { const im = o.querySelector('img.ss-foto');
          return [o.innerText.trim(), im ? [im.getAttribute('src'), im.complete && im.naturalWidth > 0, Math.round(im.getBoundingClientRect().width)] : null]; })""")
        com = [o for o in ops if o[1]]  # a opção diz o nome e, com a categoria, «nome · categoria»
        check(len(com) == 1 and com[0][0].startswith(LONGO) and com[0][1] == ["api/reposicao/foto?id=c1", True, 40] and any(o[0] == "Pilhas AA" for o in ops),
              f"{tag} a foto do consumível na opção; a que não carrega sai ({ops})")
        await pg.locator(".ss-wrap.in .ss-sheet").screenshot(path=os.path.join(SHOTS, "ecc-rep-escolher-foto.png"))
        await pg.locator(".ss-wrap.in .ss-opt", has_text="Sabão").click()
        check(await pg.evaluate("() => [...document.querySelectorAll('#repVarios .rep-vario-n')].map((x) => x.textContent)") == [LONGO], f"{tag} escolher cria a linha do item (1.143.0)")
        await pg.click("#repSalvar")
        await espera(pg, "() => document.getElementById('janela').hidden")
        await pg.wait_for_timeout(500)
        novo = [r for r in app.config_salva()["reposicao"] if r["nome"] == LONGO]
        check(novo and novo[0].get("origem") == "inventario" and novo[0].get("foto") == "c1", f"{tag} o item guarda o id do consumível ({novo})")
        await espera(pg, "() => [...document.querySelectorAll('#repLista img.rep-foto')].some((i) => i.complete && i.naturalWidth > 0)")
        check(not pg.erros, f"{tag} sem erros na página {pg.erros}")
        await b.close()


async def voltar(p, inv):
    """1.144.0 (a revisão final: com a foto aberta, o Voltar do celular saía do app): o Voltar fecha só a foto."""
    aberta = "() => !document.getElementById('fotoLb').hidden"
    fechada = "() => document.getElementById('fotoLb').hidden"
    with App(dict(config(), lista=[{"produto": LONGO}]), buscar=False) as app:
        casa(app, inv)
        b, pg = await pagina(p, altura=800)
        await pg.goto(app.url)
        await espera(pg, "() => { const i = document.querySelector('#wish .i-foto-btn img'); return !!i && i.complete && i.naturalWidth > 0; }")
        n0 = await pg.evaluate("history.length")
        # no Agora, que é a primeira tela: o Voltar saía do app
        await pg.click("#wish .i-foto-btn")
        await espera(pg, aberta)
        await pg.wait_for_timeout(200)
        await pg.evaluate("history.back()")
        await pg.wait_for_timeout(600)
        check(pg.url.split("#")[0] == app.url and await pg.evaluate(fechada) and await pg.locator("#wish").is_visible(), f"no Agora, o Voltar fecha a foto e o app fica ({pg.url})")
        # o × e o Esc não deixam uma entrada a mais para trás
        for jeito in ("x", "esc", "fora"):
            await pg.click("#wish .i-foto-btn")
            await espera(pg, aberta)
            await pg.wait_for_timeout(200)
            if jeito == "x":
                await pg.click("#fotoLbX")
            elif jeito == "esc":
                await pg.keyboard.press("Escape")
            else:
                await pg.mouse.click(6, 6)
            await espera(pg, fechada)
            await pg.wait_for_timeout(300)
            st = await pg.evaluate("[!!(history.state && history.state.fotoLb), history.length]")
            check(st[0] is False and st[1] <= n0 + 1, f"fechada pelo {jeito}, sem entrada a mais ({st}, {n0})")
        # numa tela do Mais: o Voltar fecha a foto e a tela fica
        await abrir_mais(pg, "reposicao")
        await espera(pg, "() => { const i = document.querySelector('#repLista img.rep-foto'); return !!i && i.complete && i.naturalWidth > 0; }")
        antes = await pg.evaluate("[...document.querySelectorAll('.view')].filter((v) => v.getClientRects().length).map((v) => v.id).join() + document.getElementById('mp-reposicao').hidden")
        await pg.click("#repLista img.rep-foto")
        await espera(pg, aberta)
        await pg.wait_for_timeout(200)
        await pg.evaluate("history.back()")
        await pg.wait_for_timeout(600)
        depois = await pg.evaluate("[...document.querySelectorAll('.view')].filter((v) => v.getClientRects().length).map((v) => v.id).join() + document.getElementById('mp-reposicao').hidden")
        check(await pg.evaluate(fechada) and antes == depois and await pg.locator("#repLista img.rep-foto").is_visible(), f"na Reposição, o Voltar fecha só a foto ({antes}, {depois})")
        check(not pg.erros, f"voltar: sem erros na página {pg.erros}")
        await b.close()


async def vazia(p):
    for largura in (1280, 390):
        pc, tag = largura >= 1000, f"[vazia {largura}]"
        with App(dict(config(), reposicao=[]), buscar=False) as app:
            b, pg = await pagina(p, largura=largura, altura=800, toque=not pc)
            await pg.goto(app.url)
            await pg.wait_for_timeout(600)
            await abrir_mais(pg, "reposicao", pc)
            await espera(pg, "() => !!document.querySelector('#repLista .rep-grp .sec-meta')")
            r = await pg.evaluate("""() => { const c = document.querySelector('#repLista .rep-grp'); return [c.querySelector('h2').textContent.trim(),
              c.querySelector('.sec-meta').textContent, c.querySelectorAll('button').length, document.querySelectorAll('#repNova, [data-rep-nova]').length]; }""")
            check(r == ["Itens da reposição", "O que você compra de tempos em tempos. Na hora de comprar, o item aparece no Agora.", 0, 0],
                  f"{tag} o cartão só com a frase, sem a Nova reposição no fim ({r})")
            if largura == 1280:
                await pg.locator("#mp-reposicao").screenshot(path=os.path.join(SHOTS, "ecc-rep-vazia-pc.png"))
            bt = '.top-acts [data-acao="adicionar"]' if pc else "#tabAdd"
            check(((await pg.inner_text(bt)).strip() == "Adicionar" if pc else True) and await pg.get_attribute(bt, "aria-label") == "Adicionar: nova reposição",
                  f"{tag} o {'do alto' if pc else '+ da barra'} é a Nova reposição")
            await pg.click(bt)
            await espera(pg, "() => !document.getElementById('janela').hidden")
            check((await pg.text_content("#jnTitTxt")).strip() == "Nova reposição", f"{tag} e abre a janela")
            check(not pg.erros, f"{tag} sem erros na página {pg.erros}")
            await b.close()


async def main():
    inv = InventarioFalso()
    inv.resposta = (200, {"versao": "1.179.2", "ligado": True, "consumiveis": [
        {"id": "c1", "nome": LONGO, "categoria": "Limpeza", "duracao_dias": 60, "foto": True},
        {"id": "c2", "nome": "Ração Rex", "categoria": "Pet", "duracao_dias": 30},
        {"id": "c5", "nome": "Pilhas AA", "categoria": "", "foto": True}]})
    try:
        async with async_playwright() as p:
            inv.fotos = {"c1": await foto_gerada(p)}
            for largura in (390, 320):
                await tela(p, inv, largura)
            await computador(p, inv)
            await voltar(p, inv)
            await vazia(p)
    finally:
        inv.fecha()


asyncio.run(main())
resumo()
