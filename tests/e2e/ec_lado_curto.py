# EconomIA 1.146.0: no computador, o botão ao lado do nome recolhe a barra do lado para só os ícones das telas (o dono: "os menus dos 8 apps com opção de
# retrair o menu da direita quando aberto em tela grande"), a tela ganha a largura e o aparelho lembra. No celular, nada muda.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, HAFalso, check, pagina, resumo

TELA = ".wrap"
MEDE = """(lado) => { const c = lado.getBoundingClientRect(), b = lado.querySelector('.side-dobra'), t = b.getBoundingClientRect();
  const ve = (e) => !!e && e.getClientRects().length > 0 && e.getBoundingClientRect().width > 2;
  const links = [...lado.querySelectorAll('.side-link')].map((a) => { const m = a.getBoundingClientRect(), i = a.querySelector('svg').getBoundingClientRect(), s = a.querySelector('.side-badge'), q = s && s.getBoundingClientRect(), n = a.querySelector('span:not(.side-badge)');
    return { nome: n.textContent.trim(), ve: ve(n), dica: a.getAttribute('title') || '', reto: Math.abs(i.left + i.width / 2 - m.left - m.width / 2) <= 1, selo: !q || !q.width || (q.width >= 18 && q.right <= c.right) }; });
  return { larg: Math.round(c.width), nome: b.getAttribute('aria-label'), dica: b.title, tab: b.tabIndex, dentro: t.left >= c.left && t.right <= c.right, links,
    resto: [...lado.children].filter((e) => !e.matches('.side-alto, .side-nav') && ve(e)).length, rola: lado.scrollWidth > lado.clientWidth }; }"""


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "opcoes": {"itens_sem_preco": False}, "lista": [{"produto": "Leite integral"}, {"produto": "Café"}]}
    with App(cfg, buscar=False, ha=HAFalso()) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, largura=1280, altura=900, toque=False)
            await pg.goto(app.url)
            lado, tag = pg.locator("#lado"), "1280"
            await lado.locator(".side-link").first.wait_for(); await pg.wait_for_timeout(600)
            a = await lado.evaluate(MEDE)
            antes = await pg.locator(TELA).first.evaluate("e => e.getBoundingClientRect().width")
            check((a["larg"], a["nome"], a["dica"], a["tab"], a["dentro"]) == (272, "Recolher o menu", "Recolher o menu", -1, True), f"{tag}: aberta, com o botão ao lado do nome, fora do Tab ({a['larg']}, {a['nome']}, {a['tab']})")
            check(all(x["ve"] and not x["dica"] for x in a["links"]) and a["resto"] > 0, f"{tag}: os nomes à vista e, embaixo, a lista ({a['resto']})")
            await lado.locator(".side-dobra").click(); await pg.wait_for_timeout(300)
            f = await lado.evaluate(MEDE)
            check((f["larg"], f["nome"], f["tab"], f["dentro"], f["resto"], f["rola"]) == (72, "Abrir o menu", -1, True, 0, False), f"{tag}: recolhida, só os ícones ({f['larg']}, {f['nome']}, resto {f['resto']}, rola {f['rola']})")
            check([x["nome"] for x in f["links"]] == [x["nome"] for x in a["links"]] and len(f["links"]) >= 5, f"{tag}: as mesmas telas ({[x['nome'] for x in f['links']]})")
            check(all((x["ve"], x["dica"], x["reto"], x["selo"]) == (False, x["nome"], True, True) for x in f["links"]), f"{tag}: cada ícone no meio, com o nome na dica ({[x for x in f['links'] if not x['reto'] or not x['selo'] or x['ve'] or x['dica'] != x['nome']]})")
            depois = await pg.locator(TELA).first.evaluate("e => e.getBoundingClientRect().width")
            check(depois - antes == 200, f"{tag}: a tela ganha a largura ({antes} → {depois})")
            await pg.screenshot(path=f"{SHOTS}/ec-lado-curto.png")
            await pg.reload(); await lado.locator(".side-link").first.wait_for(); await pg.wait_for_timeout(500)
            f = await lado.evaluate(MEDE)
            check(f["larg"] == 72, f"o aparelho lembra ({f['larg']})")
            await lado.locator('.side-link[title="Mais"]').click(); await pg.wait_for_timeout(300)
            check(await lado.locator('[aria-current="page"]').get_attribute("title") == "Mais", "o ícone leva à tela")
            await lado.locator(".side-dobra").click(); await pg.wait_for_timeout(200)
            a = await lado.evaluate(MEDE)
            check(a["larg"] == 272 and a["resto"] > 0, f"aberta de novo, com o Para comprar ({a['larg']})")
            # 1.147.0 (o dono, com a lista de ideias: "Os 8 juntos / Pode fazer essa sessão inteira"): a tecla «/» leva ao Procurar
            # da tela; sem ele, ao das Ofertas
            foco = "() => [document.activeElement.id, document.activeElement.value]"
            await pg.keyboard.press("/"); await pg.wait_for_timeout(200)
            f = await pg.evaluate(foco)
            check(f == ["ofBusca", ""], f"a tecla / leva ao Procurar das Ofertas ({f})")
            await pg.keyboard.type("a/b")
            check(await pg.evaluate(foco) == ["ofBusca", "a/b"], "escrevendo, a barra é uma letra")
            await pg.fill("#ofBusca", ""); await pg.evaluate("document.activeElement.blur()")
            check(await pg.is_visible("#ofBusca ~ kbd"), "a dica no campo vazio")
            await lado.locator(".side-link", has_text="Mais").click(); await pg.locator(".wrap >> text=Configurações").first.click(); await pg.wait_for_timeout(400)
            await pg.evaluate("document.activeElement.blur()")  # a tela abre com o cursor no Procurar
            await pg.keyboard.press("/")
            f = await pg.evaluate(foco)
            check(f == ["cfgBuscaIn", ""] and not await pg.is_visible("#cfgBuscaIn ~ kbd"), f"nas Configurações, ao Procurar delas ({f})")
            await pg.evaluate("document.activeElement.blur()")
            await pg.set_viewport_size({"width": 390, "height": 844})
            check(not await pg.is_visible("#cfgBuscaIn ~ kbd"), "no celular, sem a dica")
            check(not await lado.is_visible(), "no celular, sem a barra do lado")
            await b.close()
    resumo()


asyncio.run(main())
