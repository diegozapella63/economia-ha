# EconomIA 0.16.6–0.17.7: Mais › Lojas: abas por tipo de loja, procurar loja pelo nome (em todas as abas), Só sem fonte
# de preço, desmarcar (Inativas) e marcar de novo, clube na linha da loja, loja sem localização em Online. 1.153.0: todas
# as lojas online desmarcadas, nas Lojas, nas Ofertas e na busca, e a volta de uma; 390 px escuro, 320 e 1280 px claro.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import ABAS, CEP, DOBRAS, SHOTS, App, abre_acoes, abrir_mais, check, espera, pagina, resumo, salvo, shot

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    {"id": "farmacias", "nome": "Farmácias", "singular": "Farmácia",
     "redes": [{"id": "farm-raia", "nome": "Droga Raia"}, {"id": "farm-nissei", "nome": "Farmácias Nissei"}],
     "lojas": [{"rede": "farm-raia", "distancia_km": 0.8, "endereco": "Rua A, 1", "horario": "Online", "fontes": ["Mapa"]},
               {"rede": "farm-nissei", "distancia_km": 1.4, "endereco": "Rua B, 2", "fontes": ["Mapa"],
                "preco_fonte": {"como": "site", "exemplo": "Dipirona 1g por R$ 9,90"}}], "cupons": [], "ofertas": []},
    {"id": "mercados", "nome": "Mercados", "singular": "Mercado",
     "redes": [{"id": "merc-giassi", "nome": "Giassi"}, {"id": "merc-angeloni", "nome": "Angeloni"}, {"id": "merc-fort", "nome": "Fort Atacadista"},
               {"id": "merc-lua", "nome": "Mercado Lua"}],
     "lojas": [{"rede": "merc-giassi", "distancia_km": 1.1, "endereco": "Rua C, 3", "fontes": ["Mapa", "Site"]},
               {"rede": "merc-angeloni", "distancia_km": 2.0, "endereco": "Rua D, 4", "fontes": ["Mapa", "Site"]},
               {"rede": "merc-fort", "distancia_km": 4.2, "endereco": "Rua E, 5", "fontes": ["Mapa"]},
               {"rede": "merc-lua", "distancia_km": None, "fontes": ["Site"]}], "cupons": [], "ofertas": []},
    {"id": "petshops", "nome": "Pet shops", "singular": "Pet shop",
     "redes": [{"id": "pets-cobasi", "nome": "Cobasi"}],
     "lojas": [{"rede": "pets-cobasi", "distancia_km": None, "fontes": ["Site"]}], "cupons": [], "ofertas": []},
    {"id": "online", "nome": "Online", "singular": "Online", "redes": [], "lojas": [], "cupons": [], "ofertas": []}],
    "lista": []}


def antes(S):
    S.gravar_json(S.OFERTAS, OFERTAS)
    # 1.24.0: os benefícios do clube que a IA já achou para a Nissei
    S.gravar_json(S.CLUBES_FILE, {S.chave_loja("Farmácias Nissei"): {"loja": "Farmácias Nissei", "clube": "Club Nissei", "custo": "Grátis",
                                  "como_entrar": "CPF no caixa", "beneficios": [{"titulo": "Desconto de clube", "detalhe": "Até 40% em remédios marcados."}],
                                  "fonte": "https://www.farmaciasnissei.com.br/club", "em": "2026-11-09T10:00:00+00:00"},
                                  # 1.36.3: a IA já procurou e não achou clube na Droga Raia
                                  S.chave_loja("Droga Raia"): {"loja": "Droga Raia", "clube": "", "beneficios": [], "em": "2026-11-09T10:00:00+00:00"},
                                  # 1.36.4: o clube de pontos do Angeloni (sem o botão na lista do app), achado pela IA
                                  S.chave_loja("Angeloni"): {"loja": "Angeloni", "clube": "Clube Angeloni", "beneficios": [{"titulo": "Pontos", "detalhe": "Troca por produtos."}],
                                                             "em": "2026-11-09T10:00:00+00:00"}})


async def abre_lojas(pg):
    await abrir_mais(pg, "lojas")
    await pg.wait_for_timeout(500)


async def nomes(pg):
    return [n.strip() for n in await pg.locator("#mp-lojas .group > ul.rows .r-name").all_inner_texts()]


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["farmacias", "mercados", "petshops", "online"], "lista": []}
    with App(cfg, buscar=False, antes=antes) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1500)
            await abre_lojas(pg)
            abas = [t.strip() for t in await pg.locator("#lojasAbas button").all_inner_texts()]
            check(abas == ["Farmácias", "Mercados", "Pet shops", "Online"], f"abas por tipo de loja ({abas})")
            # 1.136.0 (a skill padroes-tela, «Proibido» 3): a marca de cada loja é a de selecionar dos apps, não a caixinha do navegador:
            # um círculo de 26 px, marcado cheio
            mk = await pg.evaluate("""() => { const e = [...document.querySelectorAll('#mp-lojas input[data-rede]')].find((x) => x.getClientRects().length && x.checked), c = getComputedStyle(e);
              return [c.appearance, Math.round(e.getBoundingClientRect().width), Math.round(e.getBoundingClientRect().height), c.borderTopLeftRadius, c.backgroundColor !== 'rgba(0, 0, 0, 0)']; }""")
            check(mk == ["none", 26, 26, "50%", True], f"a marca da loja: círculo de 26 px, marcado cheio ({mk})")
            check(await nomes(pg) == ["Droga Raia", "Farmácias Nissei"], f"aba Farmácias ({await nomes(pg)})")
            # 1.144.0 (a revisão final): no celular, a aba Online saía da tela; e cada loja repetia de três a cinco botões iguais e
            # dizia o que não tem («Sem localização» ao lado da distância, «Sem clube de vantagens»)
            for larg in (390, 320, 1280):
                await pg.set_viewport_size({"width": larg, "height": 844})
                await pg.wait_for_timeout(200)
                ab = await pg.evaluate(ABAS, "#lojasAbas")
                # a 320 px, dentro do cartão, elas rolam: a ponta esmaecida com a seta diz que há mais (o PADROES.md, «Abas»)
                mais = await pg.evaluate("() => { const w = document.querySelector('#lojasAbas').closest('.abas-wrap'); return !!w && w.className; }")
                check((ab["cabe"] or larg == 320 and "dir" in str(mais)) and ab["alto"] == 50 and ab["marcadas"] == 1 and ab["icones"] == (0 if larg < 600 else 4),
                      f"{larg} px: as abas das lojas inteiras ({ab}, {mais})")
            await pg.set_viewport_size({"width": 390, "height": 844})
            await pg.wait_for_timeout(200)
            vis = await pg.evaluate("() => [...document.querySelectorAll('#lojasCats li.row')].map((l) => [...l.querySelectorAll('.loja-botoes button')].map((b) => b.textContent.trim()))")
            check(vis == [["Adicionar site", "Ações"], ["Sou do clube", "Ações"]], f"à vista, só o que a loja guarda ou pede (a sem preços pede o site) e as Ações ({vis})")
            txt = await pg.inner_text("#lojasCats")
            check("Sem localização" not in txt and "Sem clube" not in txt, f"nada do que a loja não tem ({txt[:300]})")
            await abre_acoes(pg.locator("#lojasCats"))
            vis = await pg.evaluate("() => [...document.querySelectorAll('#lojasCats li.row')].map((l) => [...l.querySelectorAll('.loja-botoes button')].map((b) => b.textContent.trim()))")
            check(vis == [["Adicionar site", "Ações", "Desconto", "Benefícios", "Testar agora"], ["Sou do clube", "Ações"]], f"nas Ações, o resto, só da loja tocada ({vis})")
            await pg.locator("#lojasCats .abre-acoes").first.click()
            check(await pg.locator("#lojasCats [data-testar]").count() == 0, "outro toque fecha")
            await pg.click('#lojasAbas [data-loja-aba="mercados"]')
            await pg.wait_for_timeout(300)
            check(await nomes(pg) == ["Giassi", "Angeloni", "Fort Atacadista"], f"aba Mercados, da mais perto para a mais longe ({await nomes(pg)})")
            check(await pg.get_attribute('#lojasAbas [data-loja-aba="mercados"]', "aria-selected") == "true", "aba marcada")
            await pg.locator("#mp-lojas").screenshot(path=SHOTS + "/ecj-mercados.png")
            # loja sem localização: em Online
            await pg.click('#lojasAbas [data-loja-aba="petshops"]')
            await pg.wait_for_timeout(300)
            check("Cobasi" not in await nomes(pg), "Cobasi (sem localização) sai de Pet shops")
            await pg.click('#lojasAbas [data-loja-aba="online"]')
            await pg.wait_for_timeout(300)
            txt = await pg.locator("#mp-lojas").inner_text()
            check("PET SHOPS SEM LOCALIZAÇÃO" in txt.upper() and "Cobasi" in txt, "e aparece em Online, no grupo sem localização")
            # 1.36.1: o Benefícios também nas lojas online (o Meli+ do Mercado Livre)
            ml = pg.locator("#mp-lojas li.row", has=pg.locator(".r-name", has_text="Mercado Livre")).first
            await abre_acoes(ml)
            check(await ml.locator('[data-clube-ben="mkt:mercadolivre"]').count() == 1, "Mercado Livre com o botão Benefícios")
            # 1.36.4: a assinatura com frete grátis é o Sou do clube da linha (saiu de Compras online)
            sa = ml.locator('[data-assin="melimais"]')
            check(await sa.count() == 1 and (await sa.inner_text()).strip() == "Sou do clube" and await sa.get_attribute("aria-pressed") == "false"
                  and "Meli+" in await sa.get_attribute("aria-label"), "Mercado Livre: Sou do clube (o Meli+)")
            amz = pg.locator("#mp-lojas li.row", has=pg.locator(".r-name", has_text="Amazon")).first
            check(await amz.locator('[data-assin="prime"]').count() == 1, "Amazon: Sou do clube (o Prime)")
            check(await pg.locator("#pAss").count() == 0, "sem as Assinaturas com frete grátis em Compras online")
            await sa.click()
            await pg.wait_for_timeout(900)
            check("melimais" in (app.config_salva().get("online") or {}).get("assinaturas", []), "marcar grava o Meli+")
            sa = pg.locator('#mp-lojas [data-assin="melimais"]').first
            check(await sa.get_attribute("aria-pressed") == "true", "a caixinha marcada")
            await sa.click()
            await pg.wait_for_timeout(900)
            check("melimais" not in (app.config_salva().get("online") or {}).get("assinaturas", []), "e desmarcar tira")
            # 1.36.1: as inativas da aba (de todos os grupos: online, mercados e pet shops sem localização) numa só, no fim
            inat = pg.locator("#mp-lojas details.inativas")
            n0 = await inat.locator("li.row").count()  # os marketplaces não escolhidos
            for rede in ("merc-lua", "pets-cobasi"):
                await pg.locator(f'#mp-lojas input[data-rede="{rede}"]').uncheck()
                await pg.wait_for_timeout(800)
            check(await inat.count() == 1 and f"Inativas ({n0 + 2})" in await inat.locator(":scope > summary").inner_text()
                  and await inat.locator('input[data-rede="merc-lua"]').count() == 1 and await inat.locator('input[data-rede="pets-cobasi"]').count() == 1,
                  f"uma só Inativas na aba, com as dos outros grupos ({await inat.count()}, {n0})")
            check(not await inat.evaluate("d => d.open"), "recolhida")
            check(await inat.evaluate("d => !d.nextElementSibling || !d.nextElementSibling.querySelector('li.row')") and
                  await pg.evaluate("() => { const d = document.querySelector('#mp-lojas details.inativas'); return [...document.querySelectorAll('#mp-lojas li.row')].every(r => d.contains(r) || (r.compareDocumentPosition(d) & Node.DOCUMENT_POSITION_FOLLOWING)); }"),
                  "no fim, depois de todas as lojas ativas")
            txt = (await pg.locator("#mp-lojas").inner_text()).upper()
            check("MERCADOS SEM LOCALIZAÇÃO" not in txt and "PET SHOPS SEM LOCALIZAÇÃO" not in txt, "os grupos sem nenhuma loja ativa somem")
            await inat.locator(":scope > summary").click()
            for rede in ("merc-lua", "pets-cobasi"):
                await pg.locator(f'#mp-lojas input[data-rede="{rede}"]').check()
                await pg.wait_for_timeout(800)
            check(await inat.locator("li.row").count() == n0 and await pg.locator("#mp-lojas .group h3", has_text="Mercados sem localização").count() == 1,
                  "marcadas de novo, voltam ao grupo delas")
            # 1.144.0: as Inativas que o Procurar mostra abertas não ficam guardadas como abertas pela pessoa
            await inat.locator(":scope > summary").click()
            await pg.fill("#lojaBusca", "a")
            await pg.wait_for_timeout(300)
            check(await inat.count() == 1 and await inat.evaluate("d => d.open"), "procurando, as Inativas aparecem abertas")
            await pg.fill("#lojaBusca", "")
            await pg.wait_for_timeout(300)
            check(not await inat.evaluate("d => d.open") and await pg.evaluate("document.querySelectorAll('#mp-lojas details.inativas').length") == 1, "e, sem a busca, voltam fechadas")
            await pg.click('#lojasAbas [data-loja-aba="farmacias"]')
            await pg.click('#lojasAbas [data-loja-aba="online"]')
            check(not await inat.evaluate("d => d.open"), "também depois de ir a outra aba")
            await inat.locator(":scope > summary").click()
            await pg.click('#lojasAbas [data-loja-aba="farmacias"]')
            await pg.click('#lojasAbas [data-loja-aba="online"]')
            check(await inat.evaluate("d => d.open"), "as que a pessoa abre continuam abertas")
            # procurar pelo nome: vale em todas as abas
            await pg.fill("#lojaBusca", "nis")
            await pg.wait_for_timeout(400)
            check(await nomes(pg) == ["Farmácias Nissei"], f"procurar 'nis' acha a Nissei em outra aba ({await nomes(pg)})")
            check(all(await pg.locator("#lojasAbas button").evaluate_all("bs => bs.map(b => b.getAttribute('aria-selected') === 'false')")), "procurando, nenhuma aba fica marcada")
            await pg.fill("#lojaBusca", "")
            await pg.wait_for_timeout(300)
            # 1.100.0 (o dono: "deixar isso numa sessão de filtros, nos padrões de filtros dos apps"): o Só sem fonte de preço
            # no cartão do Filtros, embaixo do Procurar; fecha pelo título, com o escolhido ao lado
            check(await pg.is_visible("#lojasAlto") and (await pg.inner_text("#lojasFiltrosL")).strip() == "Filtros", "o cartão do Filtros")
            await pg.click("#lojasFiltrosL")
            check(await pg.is_hidden("#lojasFiltrosCorpo") and (await pg.inner_text("#lojasFiltrosVal")).strip() == "· Todas"
                  and await pg.get_attribute("#lojasFiltrosL", "aria-expanded") == "false", "fechado, com o «· Todas»")
            await pg.click("#lojasFiltrosL")
            check(await pg.is_visible("#soSemFonte"), "aberto de novo")
            # Só sem fonte de preço
            await pg.click('#lojasAbas [data-loja-aba="farmacias"]')
            await pg.check("#soSemFonte")
            await pg.wait_for_timeout(300)
            check(await nomes(pg) == ["Droga Raia"], f"só sem fonte: a Nissei (com site) sai ({await nomes(pg)})")
            # 1.21.1: a Nissei foi testada e tem fonte, mas a última busca não trouxe preço dela: os preços vêm na próxima
            await pg.uncheck("#soSemFonte")
            await pg.wait_for_timeout(300)
            # 1.36.0: de onde vem o preço fica dentro do Como foi testado
            ni = await pg.locator("#mp-lojas li", has=pg.locator('input[data-rede="farm-nissei"]')).first.locator("details[data-fonte]").text_content()
            check("A última busca foi antes deste teste: os preços desta loja vêm na próxima." in ni, f"Nissei testada: os preços vêm na próxima busca ({ni[:120]})")
            await pg.check("#soSemFonte")
            await pg.wait_for_timeout(300)
            await pg.uncheck("#soSemFonte")
            await pg.wait_for_timeout(300)
            # desmarcar: vai para Inativas e para a config
            await pg.locator('#mp-lojas input[data-rede="farm-raia"]').uncheck()
            await pg.wait_for_timeout(1000)
            inat = pg.locator("#mp-lojas details.inativas")
            check(await inat.count() == 1 and "Inativas (1)" in await inat.locator(":scope > summary").inner_text(), "Droga Raia em Inativas")
            check("farm-raia" in (app.config_salva().get("lojas") or {}).get("ignorar", []), "gravado em lojas.ignorar")
            await inat.locator(":scope > summary").click()
            await pg.locator('#mp-lojas input[data-rede="farm-raia"]').check()
            await pg.wait_for_timeout(1000)
            check("farm-raia" not in (app.config_salva().get("lojas") or {}).get("ignorar", []), "marcar de novo volta a acompanhar")
            # 1.24.0: os benefícios do clube, guardados, num toque; numa loja com clube ainda sem os benefícios, o botão para a IA procurar
            ben = pg.locator('#mp-lojas details[data-clube-det="farm-nissei"]')
            check(await ben.count() == 1 and "Benefícios do Club Nissei" in await ben.locator("summary").inner_text(), "os benefícios do Club Nissei")
            # 1.36.6: o Benefícios fica sempre nos botões (os benefícios mudam: procura de novo daqui a meses); dentro, só o achado
            nissei = pg.locator("#mp-lojas li.row", has=pg.locator('input[data-rede="farm-nissei"]')).first
            await abre_acoes(nissei)
            check(await nissei.locator('.loja-botoes [data-clube-ben="farm-nissei"]').count() == 1 and await ben.locator("[data-clube-ben]").count() == 0,
                  "Nissei: o Benefícios nos botões também com os benefícios guardados")
            # 1.36.3: na loja sem clube, o Benefícios para procurar de novo (1.144.0: sem o selo que dizia o que ela não tem)
            raia = pg.locator("#mp-lojas li.row", has=pg.locator('input[data-rede="farm-raia"]')).first
            await abre_acoes(raia)
            check(await raia.locator(".chip", has_text="Sem clube").count() == 0 and await raia.locator('.loja-botoes [data-clube-ben="farm-raia"]').count() == 1,
                  "Droga Raia, sem clube: nada escrito, com o Benefícios nas Ações")
            db = await pg.evaluate(DOBRAS, "#mp-lojas details")
            check(len(db) >= 1 and all(x[1] for x in db), f"os recolhidos com a seta no fim da linha ({db})")
            check(await raia.locator(".r-l", has_text="Online").count() == 0, "o horário Online (não é horário) não aparece")
            await ben.locator("summary").click()
            bt = (await ben.inner_text()).replace("\xa0", " ")
            check("Desconto de clube Até 40% em remédios marcados." in bt and "Custo: Grátis" in bt and "Como entrar: CPF no caixa" in bt and "farmaciasnissei.com.br" in bt, f"o que o clube dá, com a fonte ({bt[:160]})")
            await pg.click('#lojasAbas [data-loja-aba="mercados"]')
            await pg.wait_for_timeout(300)
            await abre_acoes(pg.locator("#lojasCats"))
            check(await pg.locator('#mp-lojas [data-clube-ben]').count() >= 1, "loja com clube sem os benefícios: Benefícios do clube")
            # 1.36.4: o Angeloni (clube de pontos, sem o botão de início) ganha o Sou do clube depois que a IA achou os benefícios
            ang = pg.locator('#mp-lojas [data-clube="merc-angeloni"]')
            check(await ang.count() == 1 and "Sou do Clube Angeloni" in await ang.get_attribute("aria-label"), "Angeloni: Sou do clube, pelos benefícios achados")
            await pg.click('#lojasAbas [data-loja-aba="farmacias"]')
            await pg.wait_for_timeout(300)
            # clube na linha da loja (Nissei: Club Nissei)
            clube = pg.locator('#mp-lojas [data-clube="farm-nissei"]')
            check(await clube.count() == 1 and (await clube.inner_text()).strip() == "Sou do clube" and "Club Nissei" in await clube.get_attribute("aria-label"),
                  "clube da Nissei na linha da loja: Sou do clube, com a caixinha")
            await clube.click()
            await pg.wait_for_timeout(1000)
            check(await pg.get_attribute('#mp-lojas [data-clube="farm-nissei"]', "aria-pressed") == "true", "toque marca que é do clube")
            check("farm-nissei" in (app.config_salva().get("clubes") or []), "gravado em clubes")
            await pg.locator("#mp-lojas").screenshot(path=SHOTS + "/ecj-farmacias.png")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()
            await todas_desmarcadas(p)


CAFE = "Café Solar 500 g"
NENHUMA = "Nenhuma loja online está marcada. Marque as que quiser em Mais › Lojas › Online."


def com_online(*redes):
    """A última busca com o Mercado Solaris e as lojas online dadas; o café custa menos na Amazon."""
    nomes_on = {"onli-mercado-livre": "Mercado Livre", "onli-amazon": "Amazon"}
    precos = dict({"merc-solaris": 19.9}, **{r: {"preco": {"onli-amazon": 17.9}.get(r, 18.9), "frete": 0} for r in redes})
    return {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "lista": [{"produto": CAFE, "precos": precos}], "categorias": [
        {"id": "mercados", "nome": "Mercados", "singular": "Mercado", "redes": [{"id": "merc-solaris", "nome": "Mercado Solaris"}],
         "lojas": [{"rede": "merc-solaris", "distancia_km": 0.6, "endereco": "Rua A, 1", "fontes": ["Mapa"]}], "cupons": [], "ofertas": []},
        {"id": "online", "nome": "Online", "singular": "Online", "redes": [{"id": r, "nome": nomes_on[r]} for r in redes],
         "lojas": [{"rede": r, "distancia_km": None, "fontes": ["Site"]} for r in redes], "cupons": [], "ofertas": []}]}


async def aba_online(pg, computador=False):
    await abrir_mais(pg, "lojas", computador)
    await pg.click('#lojasAbas [data-loja-aba="online"]')
    await espera(pg, "() => document.querySelector('#lojasAbas [data-loja-aba=\"online\"]').getAttribute('aria-selected') === 'true'")
    return (await pg.locator("#mp-lojas .group > :not(h3)").first.inner_text()).strip()


async def todas_desmarcadas(p):
    """1.153.0: com todas as lojas online desmarcadas, a busca seguia no Mercado Livre e na Amazon, e a tela não dizia por que não havia preço online."""
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "online"], "lista": [{"produto": CAFE}], "online": {"marketplaces": ["mercadolivre", "amazon"], "mercados_entrega": False},
           "usar_ia": False}
    marcadas = lambda c: c["online"]["marketplaces"]  # noqa: E731

    def antes(S):
        S.gravar_json(S.OFERTAS, com_online("onli-mercado-livre", "onli-amazon"))
        S.grava_segredos({"serpapi": {"key": "chave-serp", "shopping": False}})  # o Google Shopping também traz as lojas do bairro

    with App(cfg, buscar=False, antes=antes, preparar=lambda l: l.rotas.update({"/serpapi": lambda p_: {}}), servicos=True) as app:
        b, pg = await pagina(p, abertos=True)
        await pg.goto(app.url)
        await espera(pg, "() => /17,90/.test(document.querySelector('#wish').textContent)")
        await aba_online(pg)
        for rede in ("onli-amazon", "onli-mercado-livre"):
            await pg.locator(f'#mp-lojas input[data-rede="{rede}"]').uncheck()
        check(await salvo(app, lambda c: marcadas(c) == []), f"desmarcadas as duas: nenhuma na busca ({marcadas(app.config_salva())})")
        await pg.reload()
        t = await aba_online(pg)
        check(t == "Nenhuma loja online está marcada. Abra Inativas e marque as que quiser.", f"recarregada a página, continuam desmarcadas, e as Lojas dizem o caminho ({t})")
        check(await pg.locator("#mp-lojas .inativas input:checked").count() == 0 and await pg.locator('#mp-lojas .inativas input[data-rede="onli-amazon"]').count() == 1, "as duas nas Inativas")
        await shot(pg, "lojas-online-nenhuma-390")
        await pg.click('.tabbar [data-view="ofertas"]')
        await pg.click('#cats [data-cat="online"]')
        check(await pg.inner_text("#deals .empty") == NENHUMA, f"nas Ofertas, o motivo e o caminho ({await pg.inner_text('#deals')})")
        await shot(pg, "ofertas-online-nenhuma-390")

        # a busca de tudo e a de um item: só nas lojas do bairro, e o Procurado em diz por que não há online
        await pg.click('.tabbar [data-view="lista"]')
        check("17,90" not in await pg.inner_text("#wish") and "19,90" in await pg.inner_text("#wish"), "sem os preços das lojas desmarcadas")
        await pg.click("#buscar")
        await espera(pg, "() => document.getElementById('toast').textContent === 'Ofertas atualizadas'", 60000)
        await pg.locator("#wish [data-buscapreco]").first.click()
        await espera(pg, "() => /nenhuma loja online marcada/.test(document.querySelector('#wish').textContent)", 60000)
        t = await pg.locator("#wish .i-procurado").first.text_content()
        check(t.endswith(" · nenhuma loja online marcada (Mais › Lojas)"), f"o Procurado em ({t})")
        check(app.lojas.pedidos_de("/giassi") and not app.lojas.pedidos_de("/serpapi"), f"as do bairro, e nenhuma pergunta às lojas online ({app.lojas.pedidos_de('/serpapi')})")

        # só o Online ligado e nada marcado: a busca diz o que falta, no item e no alto
        app.S.gravar_config(dict(app.S.ler_config(), categorias=["online"]))
        await pg.reload()
        await espera(pg, "() => !document.getElementById('buscar').disabled")
        await pg.locator("#wish [data-buscapreco]").first.click()
        await espera(pg, "() => !!document.querySelector('#wish .i-erro')", 20000)
        check(await pg.inner_text("#wish .i-erro") == NENHUMA, f"no item, o motivo e o caminho ({await pg.inner_text('#wish .i-erro')})")
        await pg.click("#buscar")
        await espera(pg, "() => document.getElementById('buscaMsg').classList.contains('err')", 20000)
        check(await pg.inner_text("#buscaMsg .ra-t") == NENHUMA and app.lojas.pedidos_de("/serpapi") == [], f"só com o Online, a busca diz o que falta ({await pg.inner_text('#buscaMsg')})")
        await shot(pg, "buscar-online-nenhuma-390")
        check(await pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "o aviso não passa da tela")

        # marcada de novo depois de uma busca sem ela, a Amazon volta com os preços (ficava escondida)
        app.S.gravar_config(dict(app.S.ler_config(), categorias=["mercados", "online"]))
        app.S.gravar_json(app.S.OFERTAS, com_online())
        await pg.reload()
        await aba_online(pg)
        await pg.locator("#mp-lojas .inativas > summary").click()
        check(await pg.locator("#buscaMsg").is_visible(), "o erro da última busca no alto")
        await pg.check('#mp-lojas input[data-mkt="amazon"]')
        check(await pg.locator("#buscaMsg").is_hidden(), "marcada uma loja, o «Nenhuma loja online está marcada» sai")
        check(await salvo(app, lambda c: marcadas(c) == ["amazon"] and c["lojas"]["ignorar"] == ["onli-mercado-livre"]), f"a Amazon volta à busca e sai das escondidas ({app.config_salva()['lojas']})")
        app.S.gravar_json(app.S.OFERTAS, com_online("onli-amazon"))
        await pg.reload()
        await espera(pg, "() => /17,90/.test(document.querySelector('#wish').textContent)")
        check("Amazon" in await pg.inner_text("#wish") and await pg.locator("#buscaMsg").is_hidden() and await pg.locator("#wish .i-erro").count() == 0, "a Amazon de volta ao item, com o preço, e sem o erro velho")
        check(not pg.erros, f"sem erros na página {pg.erros}")
        await b.close()

        app.S.gravar_config(dict(app.S.ler_config(), online={"marketplaces": [], "mercados_entrega": False}, lojas={}))
        for largura in (320, 1280):
            b, pg = await pagina(p, largura, 844, escuro=False, toque=largura < 1000)
            await pg.goto(app.url)
            await espera(pg, "() => document.querySelectorAll('#wish li.item').length === 1")
            t = await aba_online(pg, largura >= 1000)
            check(t.endswith("Abra Inativas e marque as que quiser.") and await pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"[{largura}] as Lojas ({t})")
            await shot(pg, f"lojas-online-nenhuma-{largura}")
            await b.close()


asyncio.run(main())
resumo()
