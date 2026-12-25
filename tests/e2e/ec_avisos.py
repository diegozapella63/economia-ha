# EconomIA 1.101.0 (o dono: "no economia criar opção para buscar novamente os beneficios a cada X tempo e também configurar
# aviso da busca e para quem vai a notificação, igual já fizemos nos outros apps"; "e também a opção enconntrar lojas deve
# ter opção de a cada quanto tempo vai rodar e quem vai avisar que tem lojas novas"): Configurações › Opções › Lojas, o
# Encontrar lojas a cada e o Procurar os benefícios a cada, cada um com o Avisar no celular, o Quem recebe e o Testar no
# meu celular num quadro recuado. As pessoas da casa vêm de uma resposta de mentira (Ana, Beto).
# 1.152.0 (a ideia aprovada EC-R41): no mesmo cartão, a chave Item da lista baixou de preço, desligada de início, com o Quem recebe e
# o Testar no meu celular dela.
import asyncio
import json

from playwright.async_api import async_playwright

from base_e2e import CEP, App, abrir_mais, avisou, check, espera, ouve_avisos, pagina, resumo, shot

PESSOAS = {"pessoas": [{"id": "person.ana", "nome": "Ana", "celular": True, "eu": True}, {"id": "person.beto", "nome": "Beto", "celular": False, "eu": False}]}
PICKS = "(id) => [...document.querySelectorAll('#' + id + ' .pick')].map((x) => [x.textContent.trim(), x.getAttribute('aria-pressed')])"
# os vãos do cartão Lojas, de cima para baixo: o texto do alto e o Encontrar lojas a cada, o título e as escolhas, as escolhas
# e o quadro, a chave e o Quem recebe, o Quem recebe e as pessoas, o que vem antes do Testar e ele; o quadro e o Procurar os
# benefícios a cada; e o mesmo no quadro dos benefícios
VAOS = """(() => {
  const q = (s) => document.querySelector(s), r = (e) => e.getBoundingClientRect(), v = (a, b) => Math.round(r(q(b)).top - r(q(a)).bottom);
  const antesDoTestar = (k) => q(k + ' .row-form').previousElementSibling;
  const t = (k) => Math.round(r(q(k + ' .row-form')).top - r(antesDoTestar(k)).bottom);
  return [v('#opLojasSec .set-head .sec-meta', '#lbl-lojasCada'), v('#lbl-lojasCada', '#opLojasCada'), v('#opLojasCada', '#opLojasAvisoOp .sub-box'),
    v('#opLojasAvisoOp .set-row', '#opLojasQuem .sub-lbl'), v('#opLojasQuem .sub-lbl', '#opLojasQuem .picks'), t('#opLojasQuem'),
    v('#opLojasAvisoOp .sub-box', '#lbl-benCada'), v('#lbl-benCada', '#opBenCada'), v('#opBenCada', '#opBenAvisoOp .sub-box'),
    v('#opBenAvisoOp .set-row', '#opBenQuem .sub-lbl'), v('#opBenQuem .sub-lbl', '#opBenQuem .picks'), t('#opBenQuem')];
})()"""


async def main():
    cfg = {"cep": CEP, "raio_km": 2, "categorias": ["mercados"], "lista": []}
    async with async_playwright() as p:
        with App(cfg, buscar=False) as app:
            for w in (320, 1280, 390):  # a 390 muda as opções: por último
                pc = w >= 1000
                b, pg = await pagina(p, w, 900 if pc else 844, toque=not pc)
                testes = []
                await pg.route("**/api/avisos/pessoas", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(PESSOAS)))

                async def testar(r):
                    testes.append(json.loads(r.request.post_data or "{}"))
                    await r.fulfill(status=200, content_type="application/json", body=json.dumps({"enviados": 1}))
                await pg.route("**/api/avisos/testar", testar)
                await pg.goto(app.url)
                await pg.wait_for_timeout(1000)
                await abrir_mais(pg, "opcoes", computador=pc)
                sec = pg.locator("#opLojasSec")
                await sec.scroll_into_view_if_needed()
                check((await pg.text_content("#h-oplojas")).strip() == "Lojas", f"{w}: o cartão Lojas em Opções")
                check(await pg.evaluate(PICKS, "opLojasCada") == [["Nunca", "true"], ["7 dias", "false"], ["15 dias", "false"], ["30 dias", "false"], ["Outro", "false"]], f"{w}: o Encontrar lojas a cada, de início Nunca")
                check(await pg.evaluate(PICKS, "opBenCada") == [["Nunca", "true"], ["30 dias", "false"], ["60 dias", "false"], ["90 dias", "false"], ["Outro", "false"]], f"{w}: o Procurar os benefícios a cada")
                check(not await pg.locator("#opLojasAvisoOp").is_visible() and not await pg.locator("#opBenAvisoOp").is_visible(), f"{w}: com Nunca, sem o aviso")
                lbl = await pg.evaluate("(() => { const l = document.getElementById('lbl-lojasCada'), s = getComputedStyle(l); return [l.textContent.trim(), s.fontSize, s.fontWeight, l.querySelectorAll('svg').length]; })()")
                check(lbl == ["Encontrar lojas a cada", "14px", "500", 1], f"{w}: o título do campo, com o ícone ({lbl})")
                g = await pg.evaluate("""() => { const c = document.getElementById('opBaixouAvisoOp'), s = document.getElementById('opLojasSec').getBoundingClientRect(), r = c.getBoundingClientRect(), k = document.getElementById('opBaixouAviso'), e = getComputedStyle(document.getElementById('opLojasSec'));
                  return {txt: c.innerText.replace(/\\s+/g, ' ').trim(), ligada: k.checked, quem: document.getElementById('opBaixouQuem').hidden, antes: Math.round(r.top - c.previousElementSibling.getBoundingClientRect().bottom),
                    pe: Math.round(s.bottom - r.bottom - parseFloat(e.paddingBottom) - parseFloat(e.borderBottomWidth)), chave: Math.round(k.getBoundingClientRect().right - r.right)}; }""")
                check(g == {"txt": "Item da lista baixou de preço Avisa no celular depois da busca, com até 3 itens abaixo da média.", "ligada": False, "quem": True, "antes": 18, "pe": 0, "chave": 0},
                      f"{w}: a chave Item da lista baixou de preço, desligada de início, nos vãos do cartão ({g})")
                # 1.153.0: com a etiqueta do preço, como as outras opções com o ícone do assunto (era a chave, de quem não tem ícone)
                ic = await pg.evaluate("() => [...document.querySelectorAll('#opBaixouAvisoOp .set-t svg.t-ic')].map((s) => s.innerHTML)")
                check(len(ic) == 1 and 'd="M20.6 13.4' in ic[0] and "<rect" not in ic[0], f"{w}: o ícone do preço ({ic})")
                if w == 390:
                    await pg.click('#opLojasCada .pick[data-v="15"]')
                    await espera(pg, "() => !document.getElementById('opLojasAvisoOp').hidden")
                    await pg.wait_for_timeout(500)
                    check(app.config_salva().get("lojas_cada") == 15, f"o prazo guardado ({app.config_salva().get('lojas_cada')})")
                    rec = await pg.evaluate("(() => { const s = document.querySelector('#opLojasAvisoOp .sub-box'), c = document.getElementById('opLojasCada'); return [Math.round(s.getBoundingClientRect().left - c.getBoundingClientRect().left), getComputedStyle(s).borderStyle]; })()")
                    check(rec[0] >= 20 and rec[1] == "solid", f"o aviso num quadro recuado ({rec})")
                    check(not await pg.locator("#opLojasQuem").is_visible(), "com o Avisar no celular desligado, sem o Quem recebe")
                    await pg.click("#opLojasAviso")
                    await espera(pg, "() => document.querySelectorAll('#opLojasQuem .pick').length === 2")
                    quem = await pg.evaluate("[...document.querySelectorAll('#opLojasQuem .pick')].map((x) => x.innerText.replace(/\\s+/g, ' ').trim())")
                    check(quem == ["Ana", "Beto sem celular"], f"uma pessoa por botão; o Beto sem celular ({quem})")
                    apagado = await pg.evaluate("[...document.querySelectorAll('.picks.quem .pick small')].map((e) => getComputedStyle(e).opacity)")
                    check(apagado and set(apagado) == {"1"}, f"1.144.0: o «sem celular» na cor da letra de apoio, sem apagar mais ({apagado})")
                    check("Escolha quem recebe." not in await pg.inner_text("#opLojasQuem"), "nenhuma escolhida: sem a frase óbvia")
                    pos = await pg.evaluate("[...document.querySelectorAll('#opLojasQuem .pick')].map((x) => Math.round(x.getBoundingClientRect().top))")
                    check(pos[0] == pos[1], f"as pessoas duas por linha ({pos})")
                    await pg.click('#opLojasQuem .pick[data-v="person.ana"]')
                    await espera(pg, "() => document.querySelector('#opLojasQuem .pick[data-v=\"person.ana\"]').getAttribute('aria-pressed') === 'true'")
                    await pg.wait_for_timeout(500)
                    c = app.config_salva()
                    check((c.get("lojas_aviso"), c.get("lojas_para")) == (True, ["person.ana"]), f"o aviso e quem recebe guardados ({c.get('lojas_aviso')}, {c.get('lojas_para')})")
                    await pg.click('#opLojasQuem .pick[data-v="person.beto"]')
                    await espera(pg, "() => /Sem celular para Beto/.test(document.getElementById('opLojasQuem').innerText)")
                    check(True, "o Beto escolhido sem celular: o aviso diz")
                    bt = pg.locator('#opLojasQuem [data-testar="lojas"]')
                    check((await bt.inner_text()).strip() == "Testar no meu celular" and await bt.locator("svg").count() == 1, "o Testar no meu celular com ícone")
                    # 1.125.0 (o dono: "botão testar no meu celular deixar na largura completa"): também no computador
                    lg = await bt.evaluate("b => [b.getBoundingClientRect().width, b.parentElement.getBoundingClientRect().width]")
                    check(abs(lg[0] - lg[1]) < 2, f"{w}: o Testar na largura toda ({lg})")
                    await bt.click()
                    await espera(pg, "() => document.getElementById('toast').textContent === 'Aviso enviado para o seu celular.'")
                    check(testes == [{"tipo": "lojas"}], f"o teste das lojas ({testes})")
                    await shot(pg, f"avisos-{w}")
                    # os benefícios: o mesmo componente
                    await pg.click('#opBenCada .pick[data-v="60"]')
                    await espera(pg, "() => !document.getElementById('opBenAvisoOp').hidden")
                    await pg.click("#opBenAviso")
                    await espera(pg, "() => document.querySelectorAll('#opBenQuem .pick').length === 2")
                    await pg.click('#opBenQuem [data-testar="beneficios"]')
                    await pg.wait_for_timeout(600)
                    check(testes[-1] == {"tipo": "beneficios"}, f"o teste dos benefícios ({testes})")
                    # 1.102.0 (o dono: "arrumar espaçamentos fora do padrão, verificar isso nas coisas novas que fizemos hoje";
                    # o PADROES.md, «Espaçamentos»): 18 px entre os campos e do texto do alto, o título a 7 px das escolhas, o
                    # quadro a 14 px delas e, no quadro, 18 px da chave ao Quem recebe e dele ao Testar; os dois campos iguais
                    vaos = await pg.evaluate(VAOS)
                    check(vaos == [18, 7, 14, 18, 7, 18, 18, 7, 14, 18, 7, 18], f"os vãos do cartão Lojas ({vaos})")
                    await pg.wait_for_timeout(400)
                    c = app.config_salva()
                    check((c.get("ben_cada"), c.get("ben_aviso"), c.get("lojas_para")) == (60, True, ["person.ana", "person.beto"]), f"os benefícios guardados ({c.get('ben_cada')}, {c.get('ben_aviso')})")
                    await pg.click('#opLojasCada .pick[data-v="0"]')
                    await espera(pg, "() => document.getElementById('opLojasAvisoOp').hidden")
                    check(True, "o Nunca tira o aviso da tela")
                    # 1.152.0: o Item da lista baixou de preço: a chave, o Quem recebe e o Testar dele
                    await pg.click("#opBaixouAviso")
                    await espera(pg, "() => document.querySelectorAll('#opBaixouQuem .pick').length === 2")
                    await pg.click('#opBaixouQuem .pick[data-v="person.ana"]')
                    await espera(pg, "() => document.querySelector('#opBaixouQuem .pick[data-v=\"person.ana\"]').getAttribute('aria-pressed') === 'true'")
                    vaos = await pg.evaluate("""() => { const q = (s) => document.querySelector(s).getBoundingClientRect(), v = (a, b) => Math.round(q(b).top - q(a).bottom), k = '#opBaixouQuem ';
                      return [v('#opBaixouAvisoOp .set-row', k + '.sub-lbl'), v(k + '.sub-lbl', k + '.picks'), v(k + '.picks', k + '.row-form'), Math.round(q(k + '.picks').left - q('#opBenCada').left), Math.round(q(k + '.picks').right - q('#opBenCada').right)]; }""")
                    check(vaos == [18, 7, 18, 0, 0], f"os vãos do Quem recebe, na largura do cartão ({vaos})")
                    await ouve_avisos(pg)
                    await pg.click('#opBaixouQuem [data-testar="baixou"]')
                    frase = "Aviso enviado para o seu celular."
                    check(await avisou(pg, frase) == frase and testes[-1] == {"tipo": "baixou"}, f"o teste do que baixou ({testes})")
                    await pg.wait_for_timeout(400)
                    c = app.config_salva()
                    check((c.get("baixou_aviso"), c.get("baixou_para")) == (True, ["person.ana"]), f"guardado ({c.get('baixou_aviso')}, {c.get('baixou_para')})")
                    await shot(pg, f"avisos-baixou-{w}")
                    await pg.reload()
                    await espera(pg, "() => document.getElementById('opBaixouAviso').checked && !document.getElementById('opBaixouQuem').hidden")
                    check(True, "aberto de novo, continua ligado")
                check(not await pg.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{w}: nada passa da largura")
                check(not pg.erros, f"{w}: sem erros na página {pg.erros}")
                await b.close()
    resumo()


asyncio.run(main())
