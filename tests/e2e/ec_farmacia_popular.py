# EconomIA 1.157.0 (EC-N03, De graça na Farmácia Popular): o item da lista oficial do programa ganha a etiqueta De graça, pelo código de
# barras ou pelo nome com a dose, no Agora (o cartão, a lista resumida e o Hora de repor), na Reposição e nas Ofertas; a janela diz o que
# levar, o mês da lista e abre a busca oficial das farmácias. O remédio sem a dose no nome e o que não é remédio ficam sem etiqueta, e
# o item que entra agora já vem com ela. 390 px escuro, 320 px claro e 1280 px claro. A casa e as lojas são inventadas.
import asyncio
from datetime import datetime

from playwright.async_api import async_playwright

from base_e2e import CEP, App, abrir_mais, adicionar, categoria, check, espera, fecha_janela, pagina, resumo, shot

HOJE = datetime.now().strftime("%Y-%m-%d")
OFERTAS = {"versao": 2, "gerado_em": HOJE + "T08:00:00-03:00", "lista": [
    {"produto": "Losartana potássica 50 mg", "precos": {"farm-lume": {"preco": 12.9, "obs": ""}}, "melhor": "farm-lume"},
    {"produto": "Sinvastatina", "precos": {"farm-lume": {"preco": 9.9, "obs": ""}}, "melhor": "farm-lume"}],
    "categorias": [categoria("farmacias", [("farm-lume", "Farmácia Lume", 0.8)], ofertas=[
        {"id": "o-ate", "rede": "farm-lume", "produto": "Atenolol 25 mg 30 comprimidos", "preco_oferta": 8.5, "preco_normal": 14, "tipo": "promo", "tags": []},
        {"id": "o-sab", "rede": "farm-lume", "produto": "Sabonete Neblina 90 g", "preco_oferta": 2.5, "preco_normal": 4, "tipo": "promo", "tags": []}])]}
FORA = """() => { const W = innerWidth, ruins = [];
  for (const e of document.querySelectorAll('#deals *, #wish *, #repAgora *, #repLista *, #janela .janela, #jnCorpo *')) { const r = e.getBoundingClientRect();
    if (r.width && (r.right > W + 1 || r.left < -1)) ruins.push(e.className || e.tagName); }
  if (document.documentElement.scrollWidth > W) ruins.push('página ' + document.documentElement.scrollWidth);
  return ruins.slice(0, 4); }"""
OFICIAL = "https://infoms.saude.gov.br/extensions/SEIDIGI_DEMAS_PFPB_ENDERECOS/index.html"
LINHA = "De graça na Farmácia Popular. O que levar"
LEVAR = "O que levar Documento com foto e CPF. Receita médica na validade, do SUS ou particular. Ver farmácias do programa"
TITULO = "De graça na Farmácia Popular "
PARA = " Para hipertensão · lista de outubro de 2026 O programa tem este remédio nesta dose. Pergunte na farmácia quais marcas saem de graça. "


async def txt(loc):
    return " ".join((await loc.inner_text()).replace("\xa0", " ").split())


async def vai(pg, tela, largura):
    await pg.click(f'.tabbar [data-view="{tela}"]' if largura < 1000 else f'#lado [data-lado="{tela}"]')


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"], "usar_ia": False, "lista": [
        {"produto": "Losartana potássica 50 mg"}, {"produto": "Caixinha azul da Ana", "ean": "7891721013201", "setor": "farmacia"},
        {"produto": "Sinvastatina"}, {"produto": "Café Solar 500 g"}],
        "reposicao": [{"id": "aaaa1", "nome": "Captopril 25 mg", "cada": 30, "unidade": "dia", "desde": "2026-01-01"},
                      {"id": "aaaa2", "nome": "Filtro de água", "cada": 6, "unidade": "mes", "desde": HOJE}]}
    async with async_playwright() as p:
        for largura, escuro in ((390, True), (320, False), (1280, False)):
            with App(cfg, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS), servicos=True) as app:
                tag = f"{largura} px {'escuro' if escuro else 'claro'}"
                b, pg = await pagina(p, largura=largura, altura=900, escuro=escuro, toque=largura < 1000)
                await pg.goto(app.url)
                item = lambda k: pg.locator(f'#wish .item[data-k="{k}"]')  # noqa: E731
                await item("losartana potassica 50 mg").wait_for()
                li = item("losartana potassica 50 mg").locator(".i-esc-nota")
                check(await txt(li) == LINHA, f"{tag}: o item com a etiqueta ({await txt(li)})")
                check(not await item("sinvastatina").get_by_text("De graça").count(), f"{tag}: sem a dose no nome, sem etiqueta")
                check(not await item("cafe solar 500 g").get_by_text("De graça").count(), f"{tag}: o café, sem etiqueta")
                check(await item("caixinha azul da ana").get_by_text("De graça").count() == 1, f"{tag}: pelo código de barras")
                vez = pg.locator("#repAgoraLista .rep-vez")
                check(await vez.count() == 1 and LINHA in await txt(vez), f"{tag}: o Hora de repor ({await txt(vez)})")
                check(await pg.evaluate(FORA) == [], f"{tag}: o Agora cabe na largura ({await pg.evaluate(FORA)})")
                await li.scroll_into_view_if_needed()
                await shot(pg, f"fp-agora-{largura}")
                await li.locator("button").click()
                corpo = await txt(pg.locator("#jnCorpo"))
                check(corpo == TITULO + "Losartana potássica 50 mg" + PARA + LEVAR, f"{tag}: a janela ({corpo})")
                check(await txt(pg.locator("#jnTitTxt")) == "Losartana potássica 50 mg" and await pg.locator("#jnIc svg").count() == 1, f"{tag}: o título é o item, com o ícone")
                check(await pg.locator("#jnCorpo a.btn").get_attribute("href") == OFICIAL, f"{tag}: o botão abre a busca oficial")
                check(await pg.locator("#jnCorpo .jn-tit svg").count() == 2 and await pg.evaluate(FORA) == [], f"{tag}: a janela cabe, com os ícones")
                await shot(pg, f"fp-janela-{largura}")
                await fecha_janela(pg)
                await item("caixinha azul da ana").locator("[data-gratis]").click()
                corpo = await txt(pg.locator("#jnCorpo"))
                check(corpo == TITULO + "Cloridrato de metformina 500 mg, ação prolongada Para diabetes · lista de outubro de 2026 Este produto está na lista do programa. " + LEVAR,
                      f"{tag}: pelo código, o nome da lista ({corpo})")
                await fecha_janela(pg)
                # a lista resumida e o Selecionar: só a etiqueta, junto do nome
                await pg.click('#visLista [data-vis="resumida"]')
                mini = pg.locator("#wish .item.mini", has_text="Losartana")
                check("Losartana potássica 50 mg De graça" in await txt(mini), f"{tag}: a linha da lista resumida ({await txt(mini)})")
                check(await pg.evaluate(FORA) == [], f"{tag}: a resumida cabe na largura")
                await shot(pg, f"fp-resumida-{largura}")
                # o item que entra agora: a resposta do gravar já traz a etiqueta
                await adicionar(pg, "Metformina 850 mg")
                await espera(pg, "() => /Metformina 850 mg\\s*De graça/.test(document.getElementById('wish').textContent)")
                check(True, f"{tag}: o item novo, sem abrir o app de novo")
                # a Reposição
                await abrir_mais(pg, "reposicao", largura >= 1000)
                linha = pg.locator('#repLista [data-rep="aaaa1"]')
                await linha.wait_for()
                check((await txt(linha)).startswith("Captopril 25 mg De graça"), f"{tag}: a linha da Reposição ({await txt(linha)})")
                check("De graça" not in await txt(pg.locator('#repLista [data-rep="aaaa2"]')), f"{tag}: o filtro, sem etiqueta")
                await shot(pg, f"fp-reposicao-{largura}")
                await linha.click()
                bloco = await txt(pg.locator("#jnCorpo #repGratis"))
                check(bloco == TITULO + "Captopril 25 mg" + PARA + LEVAR, f"{tag}: a janela da Reposição ({bloco})")
                check(await pg.locator("#repGratis a").get_attribute("href") == OFICIAL and await pg.evaluate(FORA) == [], f"{tag}: a janela da Reposição cabe")
                await pg.locator("#repGratis").scroll_into_view_if_needed()
                await shot(pg, f"fp-repor-{largura}")
                await fecha_janela(pg)
                await pg.locator('#repLista [data-rep="aaaa2"]').click()
                check(await pg.locator("#repGratis").is_hidden(), f"{tag}: a janela do filtro, sem o bloco")
                await fecha_janela(pg)
                # as Ofertas
                await vai(pg, "ofertas", largura)
                of = pg.locator('#deals [data-oferta="o-ate"]')
                await of.wait_for()
                check(LINHA in await txt(of), f"{tag}: a oferta com a etiqueta ({await txt(of)})")
                check(await pg.locator("#deals [data-gratis]").count() == 1, f"{tag}: o sabonete, sem etiqueta")
                check(await pg.evaluate(FORA) == [], f"{tag}: as Ofertas cabem na largura")
                await of.scroll_into_view_if_needed()
                await shot(pg, f"fp-ofertas-{largura}")
                await of.locator("[data-gratis]").click()
                corpo = await txt(pg.locator("#jnCorpo"))
                check(corpo.startswith(TITULO + "Atenolol 25 mg" + PARA), f"{tag}: a janela da oferta ({corpo})")
                await fecha_janela(pg)
                await b.close()


asyncio.run(main())
resumo()
