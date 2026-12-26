# EconomIA 1.152.0 (a ideia aprovada EC-R05): o Mandar a lista: um texto simples, por loja, com o preço e o total (sem preço, a lista
# corrida). No celular, o compartilhar do aparelho; sem ele, e no computador, copia e diz «Lista copiada» (também com o app
# aberto em http, onde o navegador não tem o clipboard). O compartilhar e o copiar são de mentira. Casa inventada.
import asyncio
import datetime
import zoneinfo

from playwright.async_api import async_playwright

from base_e2e import CEP, App, avisou, categoria, check, espera, ouve_avisos, pagina, resumo, shot

HOJE = datetime.datetime.now(zoneinfo.ZoneInfo("America/Sao_Paulo")).date().isoformat()
CAFE, LEITE, QUEIJO, VITA, CAPS, PAO = "Café Serra Azul 500 g", "Leite integral Vale Verde 1 L", "Queijo minas frescal", "Vitamina D 60 cápsulas", "Cápsulas de café 10 un", "Pão francês"
OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-solaris", "Mercado Solaris", 0.8), ("merc-lume", "Mercado Lume", 1.4)]), categoria("farmacias", [("farm-lar", "Farmácia Lar", 0.5)]),
    categoria("online", [("onli-amazon", "Amazon", None)])],
    "lista": [{"produto": CAFE, "precos": {"merc-solaris": 18.9, "merc-lume": 25.5}}, {"produto": LEITE, "precos": {"merc-solaris": 4.5, "merc-lume": 5.9}}, {"produto": QUEIJO, "precos": {"merc-lume": 21.9}},
              {"produto": VITA, "precos": {"farm-lar": {"preco": 39.9, "clube": 35.9}}}, {"produto": CAPS, "precos": {"onli-amazon": {"preco": 14.9, "frete": 0, "prazo_dias": 2}}}]}
LISTA = [{"produto": CAFE, "compras": ["2026-01-05"]}, {"produto": LEITE, "qtd": 6}, {"produto": QUEIJO}, {"produto": VITA}, {"produto": CAPS}, {"produto": PAO, "qtd": 2}]
TUDO = f"""Lista de compras

Farmácia Lar: R$ 35,90
- {VITA}: R$ 35,90 (clube)

Mercado Solaris: R$ 45,90
- {CAFE}: R$ 18,90
- 6 × {LEITE}: R$ 27,00

Mercado Lume: R$ 21,90
- {QUEIJO}: R$ 21,90

Amazon (online): R$ 14,90
- {CAPS}: R$ 14,90

Sem preço
- 2 × {PAO}

Total: R$ 118,60"""

# SHARE: 'foi', 'fechou' (a pessoa fechou sem escolher), 'erro' ou null (o aparelho não tem); MANDADO: [[como, texto, título]]
FALSOS = """window.MANDADO = []; window.SHARE = 'foi'; window.COPIA = true;
Object.defineProperty(navigator, 'share', {configurable: true, get: () => window.SHARE && ((d) => { if (SHARE === 'foi'){ MANDADO.push(['share', d.text, d.title]); return Promise.resolve(); } return Promise.reject(new DOMException('x', SHARE === 'fechou' ? 'AbortError' : 'NotAllowedError')); })});
Object.defineProperty(navigator, 'clipboard', {configurable: true, get: () => window.HTTP ? undefined : {writeText: (t) => { if (!COPIA) return Promise.reject(new Error('x')); MANDADO.push(['copia', t]); return Promise.resolve(); }}});
document.execCommand = (c) => { const a = document.activeElement; if (!window.NAMAO) return false; MANDADO.push([c, a.value.slice(a.selectionStart, a.selectionEnd)]); return true; };"""


def config(**kw):
    return dict({"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias", "online"], "clubes": ["farm-lar"], "roteiro": {"paradas": 3, "escopo": "acabando"}, "lista": LISTA}, **kw)


async def main():
    async with async_playwright() as p:
        for largura, escuro in ((390, False), (1280, True), (320, False)):
            tag, pc = f"{largura} px", largura >= 1000
            with App(config(), buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
                b, pg = await pagina(p, largura=largura, altura=844 if not pc else 900, escuro=escuro, toque=not pc)
                await pg.add_init_script(FALSOS)
                await pg.goto(app.url)
                await espera(pg, "() => document.getElementById('mandarLista').getClientRects().length > 0")
                g = await pg.evaluate("""() => { semCorte.conferir(document); const bs = [...document.querySelectorAll('#limparLinha button')].filter((x) => x.getClientRects().length), r = bs.map((x) => x.getBoundingClientRect()), l = document.getElementById('limparLinha').getBoundingClientRect();
                  return {rot: bs.map((x) => x.textContent.trim()), ic: bs.every((x) => x.querySelector('svg')), altos: r.map((x) => Math.round(x.height)), dentro: r.every((x) => x.left >= l.left - 1 && x.right <= l.right + 1), corta: bs.some((x) => x.scrollWidth > x.clientWidth + 1), passa: document.documentElement.scrollWidth > innerWidth}; }""")
                check(set(g["rot"]) == {"Mandar a lista", "Limpar lista"} and g["ic"] and set(g["altos"]) == {50} and g["dentro"] and not g["corta"] and not g["passa"], f"{tag}: o Mandar a lista ao lado do Limpar lista ({g})")
                await ouve_avisos(pg)
                await pg.click("#mandarLista")
                await espera(pg, "() => MANDADO.length === 1")
                m = (await pg.evaluate("() => MANDADO"))[0]
                check(m[0] == ("copia" if pc else "share") and m[1] == TUDO, f"{tag}: por loja, com o preço e o total, a lista toda (o Roteiro está no Acabando) ({m})")
                if pc:
                    check(await avisou(pg, "Lista copiada") == "Lista copiada", f"{tag}: no computador, copia e diz")
                    await shot(pg, f"manda-{largura}")
                else:
                    await pg.wait_for_timeout(200)
                    check(m[2] == "Lista de compras" and "Lista copiada" not in await pg.evaluate("() => window._avisos"), f"{tag}: o compartilhar do aparelho, sem outro aviso ({m[2]})")
                if largura == 390:
                    # fechou sem escolher: nada; o aparelho recusou ou não tem: copia; em http, pelo campo; sem jeito, diz
                    await pg.evaluate("() => { MANDADO = []; SHARE = 'fechou'; }")
                    await pg.click("#mandarLista")
                    await pg.wait_for_timeout(300)
                    check(await pg.evaluate("() => MANDADO.length") == 0 and "Lista copiada" not in await pg.evaluate("() => window._avisos"), f"{tag}: fechou sem escolher: nada")
                    for nome, js, como, frase in (("o aparelho recusou", "SHARE = 'erro'", "copia", "Lista copiada"), ("o aparelho não tem", "SHARE = null", "copia", "Lista copiada"),
                                                  ("em http", "HTTP = true; NAMAO = true", "copy", "Lista copiada"), ("o navegador não deixa", "HTTP = false; COPIA = false", "copy", "Lista copiada"),
                                                  ("sem jeito nenhum", "NAMAO = false", None, "Não consegui copiar. Tente de novo.")):
                        await pg.evaluate("() => { MANDADO = []; window." + js.replace("; ", "; window.") + "; }")
                        await ouve_avisos(pg)
                        await pg.click("#mandarLista")
                        dito = await avisou(pg, frase)
                        m = await pg.evaluate("() => MANDADO.map((x) => x.slice(0, 2))")
                        check(dito == frase and m == ([[como, TUDO]] if como else []) and await pg.locator(".copia-fora").count() == 0, f"{tag}: {nome}: {frase} ({[x[0] for x in m]})")
                    # comprado hoje, sai do texto; uma loja só, sem repetir a soma
                    await pg.evaluate("() => { MANDADO = []; COPIA = true; }")
                    cfg = app.config_salva()
                    for i in cfg["lista"]:
                        if i["produto"] in (QUEIJO, VITA, CAPS, PAO):
                            i["compras"] = [HOJE]
                    app.api("PUT", "/api/config", cfg)
                    await pg.reload()
                    await espera(pg, "() => document.getElementById('mandarLista').getClientRects().length > 0")
                    await pg.click("#mandarLista")
                    await espera(pg, "() => MANDADO.length === 1")
                    m = (await pg.evaluate("() => MANDADO"))[0][1]
                    check(m == f"Lista de compras\n\nMercado Solaris\n- {CAFE}: R$ 18,90\n- 6 × {LEITE}: R$ 27,00\n\nTotal: R$ 45,90", f"{tag}: uma loja só ({m!r})")
                    # nada para comprar: sem o botão
                    cfg = app.config_salva()
                    for i in cfg["lista"]:
                        i["compras"] = [HOJE]
                    app.api("PUT", "/api/config", cfg)
                    await pg.reload()
                    await espera(pg, "() => document.getElementById('limpar').getClientRects().length > 0")
                    check(await pg.locator("#mandarLista").is_hidden(), f"{tag}: tudo comprado hoje: sem o Mandar a lista")
                check(not pg.erros, f"{tag}: sem erros na página {pg.erros}")
                await b.close()

        # sem preço nenhum (antes da primeira busca): a lista corrida
        with App(config(), buscar=False) as app:
            b, pg = await pagina(p, largura=390, escuro=False)
            await pg.add_init_script(FALSOS)
            await pg.goto(app.url)
            await espera(pg, "() => document.getElementById('mandarLista').getClientRects().length > 0")
            await pg.click("#mandarLista")
            await espera(pg, "() => MANDADO.length === 1")
            m = (await pg.evaluate("() => MANDADO"))[0][1]
            check(m == "\n".join(["Lista de compras", "", f"- {CAFE}", f"- 6 × {LEITE}", f"- {QUEIJO}", f"- {VITA}", f"- {CAPS}", f"- 2 × {PAO}"]), f"sem preço: a lista corrida ({m!r})")
            await b.close()

        # 1.153.0: o preço de outro dia diz o dia, e o frete que só se vê no carrinho aparece no item, na loja e no total
        novas = [dict(x) for x in OFERTAS["lista"]]
        novas[0]["vistos"] = {"merc-solaris": {"em": "2026-10-30T12:00:00-03:00", "via": "site"}, "merc-lume": {"em": OFERTAS["gerado_em"], "via": "site"}}
        novas[4]["precos"] = {"onli-amazon": {"preco": 14.9, "frete": None}}
        with App(config(lista=[LISTA[0], LISTA[4]]), buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, dict(OFERTAS, lista=novas))) as app:
            b, pg = await pagina(p, largura=390, escuro=False)
            await pg.add_init_script(FALSOS)
            await pg.goto(app.url)
            await espera(pg, "() => document.getElementById('mandarLista').getClientRects().length > 0")
            await pg.click("#mandarLista")
            await espera(pg, "() => MANDADO.length === 1")
            m = (await pg.evaluate("() => MANDADO"))[0][1]
            check(m == f"Lista de compras\n\nMercado Solaris: R$ 18,90\n- {CAFE}: R$ 18,90 (visto em 30/10)\n\nAmazon (online): R$ 14,90 + frete\n- {CAPS}: R$ 14,90 + frete\n\nTotal: R$ 33,80 + frete",
                  f"o dia do preço e o frete do carrinho ({m!r})")
            await b.close()

        # com as listas ligadas: nas ações do cartão Listas, com o nome da lista aberta; e, ao trocar de lista no computador, o
        # Para comprar da barra lateral acompanha (1.152.0)
        cfg = config(opcoes={"listas": True}, listas=[{"id": "semanal", "nome": "Semanal", "padrao": True}, {"id": "mensal", "nome": "Mensal"}, {"id": "festa", "nome": "Festa"}],
                     lista=[dict(x, listas=["mensal"] if x["produto"] in (CAFE, PAO) else ["semanal"]) for x in LISTA])
        with App(cfg, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
            for largura in (320, 1280):
                b, pg = await pagina(p, largura=largura, altura=900, escuro=False, toque=largura < 1000)
                await pg.add_init_script(FALSOS)
                await pg.goto(app.url)
                await espera(pg, "() => !!document.querySelector('#listasExtra [data-lmandar]')")
                check(await pg.locator("#mandarLista").is_hidden() and (await pg.inner_text("#listasExtra .listas-acoes button >> nth=0")).strip() == "Mandar a lista", f"listas, {largura} px: nas ações do cartão Listas, a primeira")
                lado = "() => [document.querySelector('#lado .side-h small').textContent, [...document.querySelectorAll('#ladoItens .sl-nome')].map((x) => x.textContent)]"
                if largura >= 1000:
                    check((await pg.evaluate(lado))[0] == "4", f"listas: a barra lateral com os da Semanal ({await pg.evaluate(lado)})")
                await pg.click('#listasBar [data-la="mensal"]')
                await pg.evaluate("() => semCorte.conferir(document)")
                g = await pg.evaluate("() => [...document.querySelectorAll('#listasExtra button')].map((x) => [x.textContent.trim(), Math.round(x.getBoundingClientRect().height), x.scrollWidth <= x.clientWidth + 1])")
                check(g[0] == ["Mandar a lista", 50, True] and all(x[1] >= 50 and x[2] for x in g), f"listas, {largura} px: as ações inteiras ({g})")
                await pg.click("#listasExtra [data-lmandar]")
                await espera(pg, "() => MANDADO.length === 1")
                m = (await pg.evaluate("() => MANDADO"))[0][1]
                check(m == f"Lista de compras: Mensal\n\nMercado Solaris\n- {CAFE}: R$ 18,90\n\nSem preço\n- 2 × {PAO}\n\nTotal: R$ 18,90", f"listas, {largura} px: só a lista aberta ({m!r})")
                if largura >= 1000:
                    v = await pg.evaluate(lado)
                    check(v[0] == "2" and sorted(v[1]) == sorted([CAFE, PAO]), f"listas: trocada a lista, o Para comprar da barra lateral acompanha ({v})")
                await pg.click('#listasBar [data-la="festa"]')
                check(await pg.locator("#listasExtra [data-lmandar]").count() == 0, f"listas, {largura} px: a lista vazia, sem o botão")
                check(not pg.erros, f"listas, {largura} px: sem erros na página {pg.erros}")
                await b.close()


asyncio.run(main())
resumo()
