# EconomIA 1.152.0 (a ideia aprovada EC-R01): o Comprar agora de cada parada do Roteiro: a lista daquela loja numa tela só, com a linha
# inteira de toque, a marcada que desce para o fim, o total no carrinho preso no pé e o Terminar (o Comprei hoje dos marcados,
# com o Desfazer e o Quanto pagou?). O que está marcado fica se a tela fechar ou a conexão cair; a tela não apaga (o Wake Lock,
# ou o vídeo mudo onde ele não existe). Casa inventada; 390 px claro, 1280 px escuro e 320 px claro.
import asyncio
import datetime
import zoneinfo

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, avisou, categoria, check, espera, fecha_janela, ouve_avisos, pagina, resumo, shot

HOJE = datetime.datetime.now(zoneinfo.ZoneInfo("America/Sao_Paulo")).date().isoformat()
CAFE, LEITE, ARROZ, AZEITE, DETER, BANANA, QUEIJO, IOGURTE, VITA, PAO, SAL = (
    "Café Serra Azul 500 g", "Leite integral Vale Verde 1 L", "Arroz Doce Lar 5 kg", "Azeite extra virgem Doce Lar 500 ml", "Detergente neutro 500 ml", "Banana prata",
    "Queijo minas frescal", "Iogurte natural 170 g", "Vitamina D 60 cápsulas", "Pão francês", "Sal grosso")


def ofertas(solaris=True):
    """solaris=False: outra busca, com o Mercado Lume mais barato em tudo (o Solaris sai das paradas)."""
    m = lambda s, u: {"merc-solaris": s if solaris else round(u + 9, 2), "merc-lume": u}  # noqa: E731
    return {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
        categoria("mercados", [("merc-solaris", "Mercado Solaris", 0.8), ("merc-lume", "Mercado Lume", 1.4)]),
        categoria("farmacias", [("farm-lar", "Farmácia Lar", 0.5)]), categoria("online", [("onli-amazon", "Amazon", None)])],
        "lista": [{"produto": CAFE, "precos": m(18.9, 21.5)}, {"produto": LEITE, "precos": m(4.5, 4.9)}, {"produto": ARROZ, "precos": m(24.9, 27.9)}, {"produto": AZEITE, "precos": m(32.4, 39)},
                  {"produto": DETER, "precos": m(2.2, 2.4)}, {"produto": BANANA, "precos": m(6.9, 7.5)}, {"produto": QUEIJO, "precos": {"merc-lume": 21.9}}, {"produto": IOGURTE, "precos": {"merc-lume": 2.9}},
                  {"produto": VITA, "precos": {"farm-lar": 39.9}}]}


def config(**kw):
    itens = [(CAFE, 1), (LEITE, 6), (ARROZ, 1), (AZEITE, 1), (DETER, 2), (BANANA, 1), (IOGURTE, 4), (QUEIJO, 1), (VITA, 1), (PAO, 1), (SAL, 1)]
    return dict({"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias", "online"], "roteiro": {"paradas": 3},
                 "lista": [dict({"produto": n}, **({"qtd": q} if q > 1 else {})) for n, q in itens]}, **kw)


# o Wake Lock de mentira: conta os pedidos e o que foi solto. SEM_TRAVA: o navegador que não tem (o app aberto em http)
TRAVA = """window.TRAVAS = []; Object.defineProperty(navigator, 'wakeLock', {configurable: true, value: {request: (t) => { const x = {tipo: t, released: false, release(){ x.released = true; return Promise.resolve(); }}; TRAVAS.push(x); return Promise.resolve(x); }}});"""
SEM_TRAVA = "Object.defineProperty(navigator, 'wakeLock', {configurable: true, value: undefined});"

# as linhas na ordem da tela: o nome, a quantidade, o preço à vista e se está marcada; o título dos sem preço entra como «—»
LINHAS = """() => [...document.querySelectorAll('#cpLista > *')].filter((x) => x.getClientRects().length).map((x) => x.id === 'cpSub' ? '— ' + x.textContent : [x.querySelector('b').textContent, (x.querySelector('small:not(.r-dica)') || {textContent: ''}).textContent,
  (x.querySelector('.cp-v').getClientRects().length ? x.querySelector('.cp-v').textContent : ''), x.getAttribute('aria-checked') === 'true' ? 'sim' : 'não'].join('|').replace(/\\u00a0/g, ' '))"""
PE = "() => document.getElementById('cpTot').textContent.replace(/\\u00a0/g, ' ')"


async def roteiro(pg, largura):
    await pg.click('#lado [data-lado="roteiro"]' if largura >= 1000 else '.tabbar [data-view="roteiro"]')
    await espera(pg, "() => !!document.querySelector('#rotRes .parada, #rotRes .empty')")


async def abre(pg, loja="merc-solaris"):
    await pg.click(f'[data-comprar="{loja}"]')
    await espera(pg, "() => !!document.getElementById('cpLista') && document.getElementById('jnCorpo').getAnimations({subtree: false}).length === 0")


async def marca(pg, *nomes):
    for n in nomes:
        await pg.locator("#cpLista .cp-l", has_text=n).click()


async def parado(pg):
    """A linha marcada desce 450 ms depois do último toque e anda 220 ms."""
    await pg.wait_for_timeout(520)
    await espera(pg, "() => ![...document.querySelectorAll('#cpLista .cp-l')].some((x) => x.getAnimations().length)")


async def grava(cond, s=8):
    for _ in range(int(s * 10)):
        if cond():
            return True
        await asyncio.sleep(0.1)
    return False


async def main():
    async with async_playwright() as p:
        for largura, escuro in ((390, False), (1280, True), (320, False)):
            tag = f"{largura} px"
            with App(config(), buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, ofertas())) as app:
                comprados = lambda: sorted(i["produto"] for i in app.config_salva()["lista"] if HOJE in (i.get("compras") or []))  # noqa: E731, B023
                b, pg = await pagina(p, largura=largura, altura=700 if largura < 1000 else 900, escuro=escuro, toque=largura < 1000)
                await pg.add_init_script(TRAVA)
                await pg.goto(app.url)
                await pg.wait_for_selector("[data-comprei]", state="attached")
                await roteiro(pg, largura)
                g = await pg.evaluate("""() => { semCorte.conferir(document); return [...document.querySelectorAll('#rotRes .parada')].map((x) => [x.querySelector('.parada-h b').textContent, [...x.querySelectorAll('.carrinho-row button')].map((y) => y.textContent.trim()),
                  [...x.querySelectorAll('.carrinho-row button')].map((y) => Math.round(y.getBoundingClientRect().height))]); }""")
                check([(x[0], x[1]) for x in g] == [("Farmácia Lar", ["Comprar agora"]), ("Mercado Solaris", ["Comprar agora"]), ("Mercado Lume", ["Comprar agora"])] and all(h == 50 for x in g for h in x[2]), f"{tag}: o Comprar agora em cada parada ({g})")

                await abre(pg)
                linhas = await pg.evaluate(LINHAS)
                check(linhas == [f"{CAFE}||R$ 18,90|não", f"{LEITE}|6 × R$ 4,50|R$ 27,00|não", f"{ARROZ}||R$ 24,90|não", f"{AZEITE}||R$ 32,40|não", f"{DETER}|2 × R$ 2,20|R$ 4,40|não", f"{BANANA}||R$ 6,90|não",
                                 "— Sem preço nesta loja", f"{PAO}|||não", f"{SAL}|||não"], f"{tag}: os itens da loja, e os sem preço embaixo ({linhas})")
                check(await pg.evaluate(PE) == "R$ 0,00no carrinho · faltam 8" and await pg.is_disabled("#cpFim"), f"{tag}: nada marcado, sem o Terminar ({await pg.evaluate(PE)})")
                g = await pg.evaluate("""() => { const j = document.querySelector('#janela .janela'), r = j.getBoundingClientRect(), ls = [...document.querySelectorAll('#cpLista .cp-l')], pe = document.querySelector('.cp-pe').getBoundingClientRect(), c = document.getElementById('jnCorpo'), m = ls[0].querySelector('.sel-marca').getBoundingClientRect(), l0 = ls[0].getBoundingClientRect();
                  return {tela: [Math.round(r.width), Math.round(r.height), innerWidth, innerHeight], linha: Math.min(...ls.map((x) => Math.round(x.getBoundingClientRect().height))), larga: Math.round(l0.width), corpo: Math.round(c.clientWidth - parseFloat(getComputedStyle(c).paddingLeft) - parseFloat(getComputedStyle(c).paddingRight)),
                    marca: [Math.round(m.width), Math.round(m.left - l0.left)], pe: Math.round(r.bottom - pe.bottom), fim: Math.round(document.getElementById('cpFim').getBoundingClientRect().height), passa: c.scrollWidth <= c.clientWidth, papel: ls[0].getAttribute('role'), foco: document.activeElement.tagName}; }""")
                check(g["linha"] >= 64 and g["larga"] == g["corpo"] and g["marca"] == [26, 0] and g["papel"] == "checkbox", f"{tag}: a linha alta e inteira de toque, com o círculo na ponta ({g})")
                check((g["tela"][:2] == g["tela"][2:]) if largura < 1000 else (g["tela"][0] < 760 and g["tela"][1] < 900), f"{tag}: no celular, a tela toda; no computador, uma janela ({g['tela']})")
                check(0 <= g["pe"] <= 26 and g["fim"] == 50 and g["passa"], f"{tag}: o pé preso embaixo, nada passa da largura ({g})")
                check(await pg.evaluate("() => TRAVAS.map((t) => [t.tipo, t.released])") == [["screen", False]] and await pg.locator("video.tela-acesa").count() == 0, f"{tag}: a tela não apaga")

                # a linha marcada só desce depois do último toque: a de baixo não recebe o toque de quem errou
                await marca(pg, ARROZ, CAFE)
                antes = [x.split("|")[0] for x in await pg.evaluate(LINHAS)]
                check(antes[:3] == [CAFE, LEITE, ARROZ] and await pg.evaluate(PE) == "R$ 43,80no carrinho · faltam 6", f"{tag}: a conta muda na hora, e a linha espera ({await pg.evaluate(PE)}, {antes})")
                await marca(pg, LEITE)
                await parado(pg)
                linhas = await pg.evaluate(LINHAS)
                check(linhas == [f"{AZEITE}||R$ 32,40|não", f"{DETER}|2 × R$ 2,20|R$ 4,40|não", f"{BANANA}||R$ 6,90|não", "— Sem preço nesta loja", f"{PAO}|||não", f"{SAL}|||não",
                                 f"{ARROZ}||R$ 24,90|sim", f"{CAFE}||R$ 18,90|sim", f"{LEITE}|6 × R$ 4,50|R$ 27,00|sim"], f"{tag}: os marcados no fim, na ordem dos toques ({linhas})")
                await marca(pg, PAO, CAFE)
                await parado(pg)
                linhas = await pg.evaluate(LINHAS)
                check(linhas[0] == f"{CAFE}||R$ 18,90|não" and linhas[-1] == f"{PAO}||sem preço|sim" and await pg.evaluate(PE) == "R$ 51,90no carrinho · faltam 5", f"{tag}: desmarcado, volta para o lugar; o sem preço diz ({linhas})")
                await shot(pg, f"compra-{largura}")

                # fechada, não pergunta nada: fica marcada, também depois de abrir o app de novo
                await pg.click("#jnX")
                await espera(pg, "() => document.getElementById('janela').hidden")
                check(await pg.evaluate("() => TRAVAS.every((t) => t.released)"), f"{tag}: fechada, a tela volta a apagar")
                check((await pg.locator('[data-comprar="merc-solaris"]').inner_text()).strip() == "Continuar a compra", f"{tag}: o botão diz Continuar a compra")
                await pg.reload()
                await pg.wait_for_selector("[data-comprei]", state="attached")
                await roteiro(pg, largura)
                await abre(pg)
                linhas = await pg.evaluate(LINHAS)
                check([x.split("|")[0] for x in linhas if x.endswith("|sim")] == [ARROZ, LEITE, PAO] and await pg.evaluate(PE) == "R$ 51,90no carrinho · faltam 5", f"{tag}: aberto de novo, como estava ({linhas})")

                # pelas setas e pelo espaço (as linhas são um grupo); a linha com o foco leva o foco com ela
                await pg.focus("#cpLista .cp-l")
                await pg.keyboard.press("ArrowDown")
                foco = "() => document.activeElement.querySelector && document.activeElement.querySelector('b') && document.activeElement.querySelector('b').textContent"
                check(await pg.evaluate(foco) == AZEITE, f"{tag}: a seta anda ({await pg.evaluate(foco)})")
                await pg.keyboard.press("Space")
                await parado(pg)
                check(await pg.evaluate(foco) == AZEITE and (await pg.evaluate(LINHAS))[-1].startswith(AZEITE), f"{tag}: o espaço marca, e o foco vai com a linha")
                await pg.keyboard.press("Space")
                await parado(pg)

                # o Terminar: o Comprei hoje dos marcados, com o total para o Quanto pagou?; o resto continua na lista
                await ouve_avisos(pg)
                await pg.click("#cpFim")
                await espera(pg, "() => document.getElementById('janela').hidden && !!document.getElementById('toastMais')")
                check(await avisou(pg, "3 itens comprados hoje") == "3 itens comprados hoje" and await grava(lambda: comprados() == sorted([ARROZ, LEITE, PAO])), f"{tag}: os três comprados hoje ({comprados()})")
                txt = await pg.inner_text('#rotRes .parada:has([data-comprar="merc-solaris"])')
                check(ARROZ not in txt and CAFE in txt and "Comprar agora" in txt, f"{tag}: o comprado sai da parada, o resto fica")
                await pg.click("#toastMais")
                await espera(pg, "() => !!document.getElementById('pagoForm')")
                g = await pg.evaluate("() => [document.querySelector('#pagoForm > .hint').textContent, [...document.querySelectorAll('#jnCorpo .jn-tit')].map((x) => x.textContent.trim()), document.getElementById('pagoPreco').value, document.querySelector('#pagoLojas [aria-pressed=\"true\"]').textContent.trim(), [...document.querySelectorAll('#pagoLojas button')].map((x) => x.textContent.trim())]")
                check(g == ["3 itens comprados hoje", ["Total", "Loja"], "51,90", "Mercado Solaris", ["Mercado Solaris", "Mercado Lume", "Outra"]], f"{tag}: o Quanto pagou? da compra, com a loja dela ({g})")
                await ouve_avisos(pg)
                await pg.click("#pagoSalvar")
                await espera(pg, "() => document.getElementById('janela').hidden")
                frase = "3 itens comprados hoje: R$ 51,90 em Mercado Solaris"
                check(await avisou(pg, frase) == frase, f"{tag}: diz o que guardou")
                pagos, gastos = app._salvo("pagos.json"), app._salvo("gastos.json")["dias"][HOJE]
                check([(x["total"], x["loja"], x["fonte"]) for x in gastos] == [(51.9, "Mercado Solaris", "compra")] and sorted(v[0][1] for v in pagos.values()) == [4.5, 24.9], f"{tag}: o total uma vez, e o preço de cada um que a lista diz ({gastos}, {pagos})")
                await pg.click("#selDesfazer")
                check(await grava(lambda: not comprados() and not app._salvo("pagos.json") and not app._salvo("gastos.json")["dias"].get(HOJE)), f"{tag}: o Desfazer desfaz os dois ({comprados()})")  # noqa: B023
                check((await pg.locator('[data-comprar="merc-solaris"]').inner_text()).strip() == "Continuar a compra", f"{tag}: e a compra volta como estava")
                await abre(pg)
                check([x.split("|")[0] for x in await pg.evaluate(LINHAS) if x.endswith("|sim")] == [ARROZ, LEITE, PAO], f"{tag}: com os três marcados")

                # um item só: o aviso e o Quanto pagou? são dele, com o preço desta loja
                await marca(pg, ARROZ, PAO)
                await pg.click("#cpFim")
                await espera(pg, "() => document.getElementById('janela').hidden && !!document.getElementById('toastMais')")
                await pg.click("#toastMais")
                await espera(pg, "() => !!document.getElementById('pagoForm')")
                g = await pg.evaluate("() => [document.querySelector('#pagoForm > .hint').textContent, document.querySelector('#jnCorpo .jn-tit').textContent.trim(), document.getElementById('pagoPreco').value, document.getElementById('pagoVezes').textContent.replace(/\\u00a0/g, ' ')]")
                check(g == [LEITE, "Preço de cada um", "4,50", "6 unidades: R$ 27,00"], f"{tag}: de um item só, o preço de cada um ({g})")
                await fecha_janela(pg)
                await pg.click("#selDesfazer")
                await grava(lambda: not comprados())
                check(not pg.erros, f"{tag}: sem erros na página {pg.erros}")

                if largura == 390:
                    # sem conexão: marcar e terminar vão quando ela volta
                    await pg.context.set_offline(True)
                    await abre(pg)
                    await marca(pg, BANANA)
                    await pg.click("#cpFim")
                    await espera(pg, "() => document.getElementById('janela').hidden")
                    await pg.wait_for_timeout(400)
                    await pg.context.set_offline(False)
                    check(await grava(lambda: comprados() == sorted([BANANA, LEITE]), 25), f"{tag}: sem conexão, a compra vai quando ela volta ({comprados()})")

                    # a loja que saiu das paradas (outra busca) continua à mão no alto do Roteiro; o que saiu da lista, não
                    await roteiro(pg, largura)
                    await abre(pg)
                    await marca(pg, CAFE, AZEITE)
                    await pg.click("#jnX")
                    app.S.gravar_json(app.S.OFERTAS, ofertas(False))
                    await pg.reload()
                    await pg.wait_for_selector("[data-comprei]", state="attached")
                    await roteiro(pg, largura)
                    g = await pg.evaluate("() => [...document.querySelectorAll('#rotRes .parada')].map((x) => [x.querySelector('b').textContent, x.querySelector('.sub').textContent, x.querySelector('[data-comprar]').textContent.trim()])")
                    check(g[0] == ["Mercado Solaris", "2 itens marcados", "Continuar a compra"] and "Mercado Solaris" not in [x[0] for x in g[1:]], f"{tag}: a compra começada numa loja que saiu das paradas ({g})")
                    await pg.locator("#roteiro").screenshot(path=f"{SHOTS}/compra-solta-{largura}.png")
                    await abre(pg)
                    linhas = await pg.evaluate(LINHAS)
                    check([x for x in linhas if x.endswith("|sim")] == [f"{CAFE}||R$ 18,90|sim", f"{AZEITE}||R$ 32,40|sim"] and BANANA not in str(linhas), f"{tag}: com os preços de quando começou, sem o já comprado ({linhas})")
                    await pg.click("#jnX")
                    await pg.evaluate("() => { const k = 'ofertas-bairro:ui', u = JSON.parse(localStorage.getItem(k)); Object.values(u.compras).forEach((c) => { c.em -= 13 * 3600000; }); localStorage.setItem(k, JSON.stringify(u)); }")
                    await pg.reload()
                    await pg.wait_for_selector("[data-comprei]", state="attached")
                    await roteiro(pg, largura)
                    check("Continuar a compra" not in await pg.inner_text("#rotRes"), f"{tag}: a de ontem não volta")
                    check(not pg.erros, f"{tag}: sem erros na página {pg.erros}")
                await b.close()

        # as listas ligadas: cada lista tem a sua compra, e o Terminar marca na lista. Sem o Wake Lock, o vídeo mudo
        cfg = config(opcoes={"listas": True}, listas=[{"id": "semanal", "nome": "Semanal", "padrao": True}, {"id": "mensal", "nome": "Mensal"}])
        for i in cfg["lista"]:
            i["listas"] = ["mensal"] if i["produto"] in (ARROZ, AZEITE) else ["semanal"]
        with App(cfg, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, ofertas())) as app:
            b, pg = await pagina(p, largura=390, altura=844, escuro=False)
            await pg.add_init_script(SEM_TRAVA)
            await pg.goto(app.url)
            await pg.wait_for_selector("[data-comprei]", state="attached")
            await roteiro(pg, 390)
            await abre(pg)
            check([x.split("|")[0] for x in await pg.evaluate(LINHAS)] == [CAFE, LEITE, DETER, BANANA, "— Sem preço nesta loja", PAO, SAL], "listas: só os da Semanal")
            v = await pg.evaluate("() => { const v = document.querySelector('video.tela-acesa'); return v && [v.muted, v.srcObject.getVideoTracks().length, v.getAttribute('aria-hidden')]; }")
            check(v == [True, 1, "true"], f"listas: sem o Wake Lock, o vídeo mudo ({v})")
            await marca(pg, CAFE)
            await pg.click("#jnX")
            check(await pg.locator("video.tela-acesa").count() == 0, "listas: fechada, o vídeo sai")
            await pg.click('#rotListas [data-rl="mensal"]')
            check("Continuar a compra" not in await pg.inner_text("#rotRes"), "listas: a compra da Semanal não aparece na Mensal")
            await abre(pg)
            await marca(pg, ARROZ)
            await pg.click("#cpFim")
            await espera(pg, "() => document.getElementById('janela').hidden")
            nl = app.S.norm
            check(await grava(lambda: {x["id"]: x.get("comprados") or [] for x in app.config_salva()["listas"]} == {"semanal": [], "mensal": [nl(ARROZ)]}), f"listas: o comprado fica na Mensal ({app.config_salva()['listas']})")
            await pg.click('#rotListas [data-rl="semanal"]')
            await abre(pg)
            check([x.split("|")[0] for x in await pg.evaluate(LINHAS) if x.endswith("|sim")] == [CAFE], "listas: e a da Semanal continua")
            # tudo o que faltava desta loja some da lista enquanto a compra está guardada: a compra acaba
            for n in (LEITE, DETER, BANANA, PAO, SAL):
                await marca(pg, n)
            check((await pg.evaluate(PE)).endswith("no carrinho · não falta nada"), f"listas: tudo marcado ({await pg.evaluate(PE)})")
            await pg.click("#jnX")
            atual = app.config_salva()
            for x in atual["listas"]:
                if x["id"] == "semanal":
                    x["comprados"] = [nl(i["produto"]) for i in atual["lista"] if "semanal" in i["listas"]]
            app.api("PUT", "/api/config", atual)
            await pg.reload()
            await pg.wait_for_selector("#wish", state="attached")
            await roteiro(pg, 390)
            check("Tudo comprado." in await pg.inner_text("#rotRes") and await pg.locator('[data-comprar="merc-solaris"]').count() == 1, "listas: tudo comprado noutro aparelho: a compra ainda aparece")
            await ouve_avisos(pg)
            await pg.click('[data-comprar="merc-solaris"]')
            frase = "Os itens desta compra não estão mais na lista."
            check(await avisou(pg, frase) == frase and await pg.locator('[data-comprar="merc-solaris"]').count() == 0 and await pg.locator("#janela").is_hidden(), "listas: aberta, diz que não há mais itens e sai")
            check(not pg.erros, f"listas: sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
