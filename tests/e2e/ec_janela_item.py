# 1.108.0 (o dono: "colocar em uma nova tela de adicionar igual nossos padrões, o + lá de baixo deve abrir a tela para inserção
# do item, a tela do agora não deve mais deixar inserir direto da tela"): o cartão Itens da lista só com a lista; o + de baixo
# abre a janela Novo item, como a do ResolvIA: o título com o ícone e o Fechar tudo no alto, os botões de trazer (numa grade, com o
# mesmo vão; 1.144.0: o ícone ao lado, 50 px, dois por linha), o Item, o Onde comprar que fecha, e embaixo o Adicionar e abrir outro e o Adicionar, do mesmo tamanho. 18 px
# entre os blocos e 7 px do título de cada campo ao campo (o dono: "Espaçamentos fora do padrão"); o Histórico só com itens.
# O X, o toque fora e o Voltar fecham. O pé da Nova lista também (o dono: "Botão ali embaixo bugado"). Casa inventada.
import asyncio
import datetime
import zoneinfo

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_mais, adicionar, check, espera, fecha_janela, novo_item, pagina, resumo

HOJE = datetime.datetime.now(zoneinfo.ZoneInfo("America/Sao_Paulo")).date()
DIA = lambda n: (HOJE + datetime.timedelta(days=n)).isoformat()  # noqa: E731
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"], "lista": [{"produto": "Café Sol 500 g"}, {"produto": "Sabão Coral"}],
       "historico": [{"produto": "Ração Rex", "compras": [DIA(-30)], "saiu": DIA(-3)}]}
MEDE = """() => { const c = document.getElementById('jnCorpo'), vis = (e) => e.getClientRects().length > 0, R = (e) => e.getBoundingClientRect();
  const blocos = [...document.querySelectorAll('#addArea > *, #addForm > *')].filter((e) => vis(e) && e.id !== 'addForm');
  const vaos = blocos.slice(1).map((e, i) => Math.round(R(e).top - (blocos[i].id === 'addForm' ? 0 : R(blocos[i]).bottom)));
  const tits = [...document.querySelectorAll('#addArea .jn-tit')].filter(vis).map((t) => Math.round(R(t.nextElementSibling).top - R(t).bottom));
  const ts = [...document.querySelectorAll('.ler-tiles > .ler-tile')].filter(vis).map(R);
  const lin = [...new Set(ts.map((r) => Math.round(r.top)))].sort((a, b) => a - b);
  const hv = ts.filter((r, i) => i && Math.round(r.top) === Math.round(ts[i - 1].top)).map((r, i) => Math.round(r.left - ts[ts.indexOf(r) - 1].right));
  const vv = lin.slice(1).map((t, i) => Math.round(t - Math.max(...ts.filter((r) => Math.round(r.top) === lin[i]).map((r) => r.bottom))));
  const pe = [...document.querySelectorAll('#addForm .jn-acoes > *')].map((b) => [b.id, Math.round(R(b).width), Math.round(R(b).height), Math.round(R(b).top), b.scrollWidth <= b.clientWidth + 1]);
  return {tit: document.getElementById('jnTitTxt').textContent, ic: document.querySelectorAll('#jnIc svg').length, cab: [...document.querySelectorAll('.jn-cab .dobrar-tudo')].filter(vis).length,
    blocos: blocos.map((e) => e.id || e.className.split(' ').slice(0, 2).join('.')), vaos, tits, tiles: ts.length, deitado: [...document.querySelectorAll('.ler-tiles > .ler-tile')].filter(vis).every((e) => { const i = R(e.querySelector('svg')), r = R(e); return getComputedStyle(e).flexDirection === 'row' && Math.abs((i.top + i.bottom) / 2 - (r.top + r.bottom) / 2) < 2; }), alturas: [...new Set(ts.map((r) => Math.round(r.height)))], hv: [...new Set(hv)], vv: [...new Set(vv)], pe,
    dobra: [...document.querySelectorAll('#addArea .jn-campo.dobravel')].filter(vis).map((c) => c.dataset.acampo), item: !document.querySelector('[data-acampo] #novoItem')}; }"""


async def main():
    with App(CFG, buscar=False) as app:
        async with async_playwright() as p:
            for largura in (390, 320):
                tag = f"[{largura}]"
                b, pg = await pagina(p, largura)
                await pg.goto(app.url)
                await pg.wait_for_timeout(1200)
                # o cartão Itens da lista só com a lista
                card = pg.locator("#v-lista section.panel", has=pg.locator("#h-lista"))
                check(await card.locator("#novoItem, #novoSetor, #addOk, .ler-tile, .hint").count() == 0 and await pg.locator("#addArea").is_hidden(),
                      f"{tag} o cartão Itens da lista sem o campo, a loja, o Adicionar, os quadrinhos e a frase")
                await pg.click("#tabAdd")
                await espera(pg, "() => !document.getElementById('janela').hidden")
                m = await pg.evaluate(MEDE)
                check(m["tit"] == "Novo item" and m["ic"] == 1 and m["cab"] == 1, f"{tag} o título com o ícone e o Fechar tudo no alto ({m['tit']}, {m['ic']}, {m['cab']})")
                check(m["blocos"][0].startswith("jn-campo") and m["dobra"] == ["trazer", "onde"] and m["item"], f"{tag} o Item (não fecha), os quadrinhos e o Onde comprar (fecham) ({m['blocos']}, {m['dobra']})")
                # 1.144.0 (o dono: "deixar o nome por primeiro"): o Item é o primeiro da tela e do Tab, e o Enter nele ainda adiciona
                pri = await pg.evaluate("() => { const f = [...document.querySelectorAll('#jnCorpo :is(input, button, select, textarea)')].filter((e) => e.getClientRects().length); return [f[0].id, f[1].className.includes('ler-tile') || f[1].id, document.querySelector('#addArea > .jn-campo #novoItem') !== null, f[0].form.id]; }")
                check(pri == ["novoItem", True, True, "addForm"], f"{tag} o Item é o primeiro campo, antes do Trazer ({pri})")
                check(set(m["vaos"]) == {18}, f"{tag} 18 px entre os blocos ({m['vaos']})")
                check(set(m["tits"]) == {7}, f"{tag} 7 px do título ao campo ({m['tits']})")
                check(m["tiles"] == 4 and m["alturas"] == [50] and m["hv"] == [8] and m["vv"] == [8] and m["deitado"], f"{tag} os botões de trazer numa grade, 50 px, o ícone ao lado, com 8 px entre eles ({m})")
                pe = m["pe"]
                check([x[0] for x in pe] == ["addOutro", "addOk"] and pe[0][1] == pe[1][1] and pe[0][3] == pe[1][3] and pe[0][2] == 50 and pe[0][4] and pe[1][4],
                      f"{tag} o Adicionar e abrir outro e o Adicionar lado a lado, do mesmo tamanho, sem cortar ({pe})")
                # no celular, o teclado não abre sozinho (o teclado.js, igual em todos os apps): o foco no Item só vem do toque
                check(await pg.evaluate("document.activeElement.id") != "novoItem", f"{tag} o teclado não abre sozinho")
                await pg.screenshot(path=SHOTS + f"/ecj-novo-item-{largura}.png")
                # o Histórico: só com itens, sem a frase de explicação
                await pg.click("#histBtn")
                check(await pg.locator("#jnCorpo #histBox").is_visible() and "ficam aqui" not in await pg.inner_text("#histBox"), f"{tag} o Histórico, sem a explicação")
                await pg.click("#histBtn")
                # o X, o toque fora e o Voltar fecham, sem sobrar entrada no histórico
                await pg.click("#jnX")
                await espera(pg, "() => document.getElementById('janela').hidden && !(history.state && history.state.janela)")
                await novo_item(pg)
                await pg.mouse.click(largura // 2, 20)
                await espera(pg, "() => document.getElementById('janela').hidden && !(history.state && history.state.janela)")
                await novo_item(pg)
                await pg.go_back()
                await espera(pg, "() => document.getElementById('janela').hidden")
                check(await pg.locator("#addCasa #addArea").count() == 1 and await pg.text_content("#screenTitle") == "Agora", f"{tag} o X, o toque fora e o Voltar fecham")
                # 1.126.0 (o dono: "O voltar do celular não deve sair do aplicativo aqui no novo item"): aberta sem um toque (o
                # atalho, o aviso), a janela não põe a entrada no histórico, que o Chrome pularia no Voltar (e o Voltar seguinte
                # sairia do app); ela entra no toque seguinte, se a janela ainda está aberta
                await pg.evaluate("() => { window.__toque = false; Object.defineProperty(navigator, 'userActivation', {configurable: true, get: () => ({isActive: window.__toque})}); }")
                await pg.evaluate("() => document.getElementById('tabAdd').click()")
                await espera(pg, "() => !document.getElementById('janela').hidden")
                r = await pg.evaluate("() => !!(history.state && history.state.janela)")
                check(r is False, f"{tag} aberta sem um toque, a janela não põe a entrada no histórico")
                await pg.evaluate("() => { window.__toque = true; }")
                await pg.click("#jnTitTxt")
                r = await pg.evaluate("() => !!(history.state && history.state.janela)")
                check(r is True, f"{tag} a entrada entra no toque seguinte")
                await pg.go_back()
                await espera(pg, "() => document.getElementById('janela').hidden")
                await pg.evaluate("() => { window.__toque = false; document.getElementById('tabAdd').click(); }")
                await espera(pg, "() => !document.getElementById('janela').hidden")
                await pg.evaluate("() => document.getElementById('jnX').click()")
                await espera(pg, "() => document.getElementById('janela').hidden")
                await pg.evaluate("() => { window.__toque = true; }")
                await pg.click("#screenTitle")
                r = await pg.evaluate("() => [history.state && history.state.janela || null, document.getElementById('screenTitle').textContent]")
                check(r == [None, "Agora"], f"{tag} fechada antes do toque, a entrada não entra ({r})")
                await pg.evaluate("() => { delete navigator.userActivation; }")
                await b.close()

            # adicionar: a janela fecha; o Adicionar e abrir outro deixa aberta, limpa; o Histórico some sem itens
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            # 1.144.0 (a revisão final): o Descartar descarta; o texto voltava na próxima vez, e a janela nem perguntava mais
            for sair in ("x", "voltar"):
                await novo_item(pg)
                await pg.fill("#novoItem", "leite")
                await pg.click('#novoSetorEsc [data-v="farmacias"]')
                await (pg.click("#jnX") if sair == "x" else pg.go_back())
                await espera(pg, "() => !document.getElementById('sairJn').hidden")
                await (pg.click("#sairDescartar") if sair == "x" else pg.go_back())
                await espera(pg, "() => document.getElementById('janela').hidden && !(history.state && history.state.janela)")
                await novo_item(pg)
                v = await pg.evaluate("() => [document.getElementById('novoItem').value, document.getElementById('novoSetor').value, (document.querySelector('#novoSetorEsc [aria-pressed=\"true\"]') || {dataset: {}}).dataset.v]")
                check(v[:2] == ["", ""] and v[2] != "farmacias", f"descartado ({sair}): o Novo item volta limpo ({v})")
                await pg.click("#jnX")
                await espera(pg, "() => document.getElementById('janela').hidden")
                check(await pg.is_hidden("#sairJn"), f"sem mudança, fecha sem perguntar ({sair})")
            for tela, campo in (("reposicao", "#repNome"), ("lojas", "#novaLoja")):
                await abrir_mais(pg, tela)
                await pg.click("#tabAdd")
                await espera(pg, "() => !document.getElementById('janela').hidden")
                await pg.fill(campo, "leite")
                await pg.click("#jnX")
                await pg.click("#sairDescartar")
                await espera(pg, "() => document.getElementById('janela').hidden")
                await pg.click("#tabAdd")
                await espera(pg, "() => !document.getElementById('janela').hidden")
                check(await pg.input_value(campo) == "", f"e a janela de {tela} também")
                await pg.click("#jnX")
                await espera(pg, "() => document.getElementById('janela').hidden")
            await pg.click('.tabbar [data-view="lista"]')
            await adicionar(pg, "Vela Brisa", outro=True)
            await pg.wait_for_timeout(600)
            check(await pg.locator("#janela").is_visible() and await pg.input_value("#novoItem") == "" and "Adicionado. Pode adicionar o próximo." in await pg.text_content("#toast"),
                  "o Adicionar e abrir outro: a janela fica, limpa, e o aviso aparece por cima")
            await adicionar(pg, "Fósforo Lume")
            await espera(pg, "() => document.getElementById('janela').hidden")
            await pg.wait_for_timeout(600)
            nomes = [i["produto"] for i in app.config_salva()["lista"]]
            check("Vela Brisa" in nomes and "Fósforo Lume" in nomes and await pg.locator("#wish li.item", has_text="Fósforo Lume").count() == 1, f"o Adicionar põe e fecha ({nomes})")
            await novo_item(pg)
            await pg.click("#histBtn")
            await pg.locator("#histLista .hist-row", has_text="Ração Rex").locator(".hist-add").click()
            await pg.wait_for_timeout(700)
            await fecha_janela(pg)
            await novo_item(pg)
            check(await pg.locator("#histBtn").is_hidden() and await pg.locator("#codBtn").is_visible(), "o Histórico vazio: o quadrinho some")
            g = await pg.evaluate("() => [...document.querySelectorAll('.ler-tiles > .ler-tile')].filter((e) => e.getClientRects().length).map((e) => Math.round(e.getBoundingClientRect().width))")
            check(len(g) == 3 and g[0] == g[1] and g[2] == g[0] * 2 + 8, f"com 3, dois na linha e o último na largura toda ({g})")
            await fecha_janela(pg)
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()

    # o pé da Nova lista: os dois do mesmo tamanho, lado a lado, sem passar um por cima do outro
    with App(dict(CFG, opcoes={"listas": True}, listas=[{"id": "semana", "nome": "Compra semanal"}, {"id": "mes", "nome": "Compra mensal"}]), buscar=False) as app:
        async with async_playwright() as p:
            for largura in (320, 390):
                b, pg = await pagina(p, largura)
                await pg.goto(app.url)
                await pg.wait_for_timeout(1200)
                await pg.click("#listasBar [data-lnova]")
                await espera(pg, "() => !document.getElementById('janela').hidden")
                pe = await pg.evaluate("""() => [...document.querySelectorAll('#jnCorpo .jn-acoes > *')].map((b) => { const r = b.getBoundingClientRect();
                  return [b.textContent.trim(), Math.round(r.left), Math.round(r.right), Math.round(r.width), Math.round(r.top), b.scrollWidth <= b.clientWidth + 1]; })""")
                check(len(pe) == 2 and pe[0][3] == pe[1][3] and pe[0][4] == pe[1][4] and pe[1][1] - pe[0][2] == 10 and pe[0][5] and pe[1][5],
                      f"[{largura}] Nova lista: o Adicionar e abrir outro e o Adicionar do mesmo tamanho, com 10 px entre eles, sem cortar ({pe})")
                await pg.screenshot(path=SHOTS + f"/ecj-nova-lista-{largura}.png")
                await fecha_janela(pg)
                # o Novo item com mais de uma lista: o campo Lista, na lista que o Agora mostra
                await pg.click('#listasBar [data-la="mes"]')
                await novo_item(pg)
                check(await pg.locator("#addLista").is_visible() and await pg.input_value("#novoLista") == "mes", f"[{largura}] o Novo item abre na lista do Agora, com o campo Lista")
                await fecha_janela(pg)
                await b.close()
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await pg.click('#listasBar [data-la="semana"]')
            await novo_item(pg)
            await pg.click('#novoListaEsc [data-v="mes"]')  # 1.109.0: a Lista em botões
            await adicionar(pg, "Fita Crepe Tuim")
            await pg.wait_for_timeout(700)
            it = next(i for i in app.config_salva()["lista"] if i["produto"] == "Fita Crepe Tuim")
            check(it.get("listas") == ["mes"] and "Adicionado a Compra mensal" in await pg.text_content("#toast"), f"escolhida outra lista, o item entra nela ({it})")
            await pg.click('#listasBar [data-la="semana"]')
            t = " ".join((await pg.inner_text("#wish")).split())
            check(t.startswith("Nada em Compra semanal. Adicione o que falta comprar.") and "aqui" not in t, f"a lista vazia sem o «aqui» ({t[:80]})")
            await b.close()
    resumo()


asyncio.run(main())
