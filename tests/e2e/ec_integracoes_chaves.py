# EconomIA 0.19.0: Mais › Integrações: Shopee (senha errada e certa, a assinatura conferida), Google Places, Brave e
# Instagram (salvar e testar, chave só como ••••, Apagar), a IA do Home Assistant (as tarefas e os assistentes do HA falso,
# escolher e testar sozinho) e o Uso da IA (quadros, gráfico dos 7 dias, tipos, últimas chamadas, painel do provedor).
import asyncio
import hashlib
import json
import os
from datetime import datetime, timedelta, timezone

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, HAFalso, abrir_fontes, abrir_mais, check, espera, pagina, resumo, salvo

HOJE = (datetime.now(timezone.utc) - timedelta(hours=3)).date()
# 1.121.0: os Últimos pedidos: o de antes (a nota), o de depois (nenhum), o resumo (como o .uso-ult do CorrerIA), a seta e
# o relógio, e o título
ULT = """(() => { const d = document.querySelector('section[aria-labelledby="h-uso"] details.uso-ult:not(.uso-onde)'), s = d.querySelector('summary'), c = getComputedStyle(s), i = s.querySelectorAll('svg');
  return [d.parentElement.previousElementSibling.lastElementChild.id, d.nextElementSibling, c.display, c.listStyleType, c.fontWeight, i.length, i[0].innerHTML.includes('m9 18 6-6-6-6') && i[1].innerHTML.includes('M12 7v5l3 2'),
          s.textContent.trim()]; })()"""
# 1.121.0 (o dono: "organizar isso aqui, olha a zona"; "gostei, pode seguir assim no uso da ia para todos os apps"): as
# partes do Uso da IA na ordem do CorrerIA e as distâncias entre elas (16 acima do título, 10 antes da dobra das notas, 4
# entre duas notas, os Últimos pedidos logo embaixo da dobra); o custo em quadros e a lista do mês em linhas. 1.134.1: sem o
# Em 7 dias; as notas na dobra Onde ver o consumo e o saldo
PARTES = """(() => { const c = document.getElementById('usoCorpo'), r = (e) => e.getBoundingClientRect(), $ = (s) => c.querySelector(s);
  const ordem = [...c.querySelectorAll(':scope > .uso-hist > *, :scope > .uso-cons > *')].filter((e) => !e.hidden && e.getClientRects().length).map((e) => e.id || e.className);
  const notas = [...c.querySelectorAll('#usoProv .uso-nota')], sec = $('#usoCusto .uso-sec'), ult = $('details.uso-ult:not(.uso-onde)');
  const gap = (a, b) => Math.round(r(b).top - r(a).bottom);
  const tiles = [...c.querySelectorAll('#usoCusto .uso-tile')].map((t) => [...t.children].map((x) => x.textContent));
  const v = $('#usoCusto .uso-tile .v'), cv = getComputedStyle(v);
  const linhas = [...c.querySelectorAll('#usoCusto .uso-custo li')].map((li) => { const cs = getComputedStyle(li), b = li.querySelector('b'), val = li.querySelector('.v'), t = li.querySelector('.t');
    return [b.textContent, val.textContent, t.textContent, cs.display, cs.borderTopWidth, cs.fontSize, getComputedStyle(val).whiteSpace,
            Math.abs(r(val).right - r(li).right) <= 1 && r(b).left - r(li).left <= 1, Math.abs(r(t).width - li.clientWidth) <= 1, r(t).top >= r(val).bottom - 1]; });
  return {ordem, em7: c.textContent.includes('Em 7 dias') || !!$('#usoTipos'),
          custo: [sec && sec.textContent, sec ? gap($('#usoCap'), sec) : null, sec && !!sec.querySelector('svg'), tiles, cv.fontSize, cv.whiteSpace, linhas],
          notas: [notas.map((n) => n.textContent), gap($('#usoCusto'), $('#usoProv')), notas.length > 1 ? gap(notas[0], notas[1]) : null, gap($('#usoProv'), ult)]}; })()"""


def shopee(p):
    cred = dict(x.split("=", 1) for x in p.cabecalhos["Authorization"].replace("SHA256 ", "").split(", "))
    certo = hashlib.sha256((cred["Credential"] + cred["Timestamp"] + p.corpo + "segredo-shopee").encode()).hexdigest()
    if cred["Signature"] != certo:
        return {"errors": [{"message": "invalid signature", "extensions": {"code": 10020}}]}
    return {"data": {"productOfferV2": {"nodes": [{"productName": "Café Pilão Tradicional 500g", "priceMin": "17.90"}]}}}


def prepara(lojas):
    lojas.rotas["/shopee"] = shopee
    lojas.rotas["/google/nearby"] = lambda p: ({"places": [{"id": "1", "displayName": {"text": "Farmácia Bem Estar"}, "types": ["pharmacy"],
                                                            "location": {"latitude": -23.5045, "longitude": -46.65}}]}
                                               if p.cabecalhos.get("X-Goog-Api-Key") == "chave-google" else (403, {"error": {"message": "API key not valid"}}))
    lojas.rotas["/brave"] = lambda p: {"web": {"results": [{"url": "https://www.giassi.com.br", "title": "Giassi"}]}}
    lojas.rotas["/serpapi/account"] = lambda p: ({"searches_per_month": 250, "this_month_usage": 10, "total_searches_left": 240, "plan_renewal_date": "2027-01-16"}
                                                 if (p.query.get("api_key") or [""])[0] == "chave-serpapi" else (401, {"error": "Invalid API key"}))
    lojas.rotas["/graph/me/accounts"] = lambda p: {"data": [{"instagram_business_account": {"id": "99", "username": "casa"}}]}
    lojas.rotas["/graph/99"] = lambda p: {"business_discovery": {"username": "instagram"}}
    lojas.rotas["/graph/debug_token"] = lambda p: {"data": {"expires_at": 0}}


def antes(S):
    ontem = (HOJE - timedelta(days=1)).isoformat()
    # 1.121.0: o custo dos pedidos pelo CorrerIA (o de hoje, abaixo de 1 centavo) e por tipo, para os quadros e a lista do mês
    S.gravar_json(S.USO_FILE, {"dias": {ontem: {"chamadas": 2, "erros": 0, "cota": 1, "tokens": 3000, "imagens": 0, "segundos": 40, "tipos": {"busca": 2},
                                                "ias": {"ai_task.claude": 2}, "custo_usd": 0.0523, "custo_tipos": {"busca": {"usd": 0.0523, "tokens": 3000}}},
                                        HOJE.isoformat(): {"chamadas": 0, "custo_usd": 0.004, "custo_tipos": {"conversa": {"usd": 0.004, "tokens": 800}}}},
                               "ultimas": [{"quando": f"{ontem}T15:00:00+00:00", "tipo": "busca", "ia": "ai_task.claude", "resultado": "cota", "segundos": 2.0,
                                            "tokens": 1500, "imagens": 0}]})


async def st(pg, el, txt, ms=25000):
    try:
        await espera(pg, f"() => document.getElementById('{el}').textContent.indexOf({json.dumps(txt)}) >= 0", ms)
    except Exception as e:  # noqa: BLE001  (no GitHub, mais lento: diz o que esperava e o que ficou)
        raise AssertionError(f"#{el} não mostrou {txt!r} em {ms // 1000} s (está: {await pg.text_content('#' + el)!r})") from e
    return await pg.text_content("#" + el)


async def main():
    ha = HAFalso()
    ha.tarefa_ia("ai_task.claude", "Claude")
    ha.tarefa_ia("ai_task.openai", "OpenAI", anexos=False)
    ha.agente("conversation.gemini", "Gemini")
    ha.responde_ia("Testar a IA", {"busca": True, "exemplo": "Giassi, café por R$ 19,90", "fonte": "https://www.giassi.com.br/cafe"})
    with App({"cep": CEP, "categorias": ["mercados"], "lista": []}, buscar=False, preparar=prepara, antes=antes, ha=ha, servicos=True) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await abrir_mais(pg, "integracoes")
            await abrir_fontes(pg)
            await st(pg, "shSt", "Desligada")
            check(await pg.text_content("#gSt") == "Desligada: as lojas vêm só do OpenStreetMap." and await pg.text_content("#bSt") == "Desligado.", "começa tudo desligado")
            # ----- Shopee -----
            await pg.fill("#shApp", "18300000001")
            await pg.fill("#shSenha", "senha-errada")
            await pg.click("#shSalvar")
            await st(pg, "shSt", "recusou o App ID")
            check("erro" in await pg.get_attribute("#shSt", "class"), "senha errada: a Shopee recusa (a assinatura não confere)")
            await pg.fill("#shSenha", "segredo-shopee")
            await pg.click("#shSalvar")
            t = await st(pg, "shSt", "Pronta")
            check(t == "Pronta. Exemplo: Café Pilão Tradicional 500g por R$ 17,90.", f"Shopee pronta ({t})")
            check(await pg.input_value("#shSenha") == "••••••••••••••••" and await pg.locator("#shSenhaOk").is_visible(), "a senha aparece só como ••••")
            check((app.S.ler_json(app.pasta + "/segredos.json") or {}).get("shopee") == {"app_id": "18300000001", "secret": "segredo-shopee"}, "a senha fica no Home Assistant")
            # ----- Google -----
            await pg.click("#gSalvar")
            check(await pg.text_content("#gSt") == "Cole a chave do Google.", "sem chave: pede a chave")
            await pg.fill("#gKey", "chave-errada")
            await pg.click("#gSalvar")
            t = await st(pg, "gSt", "recusou")
            check(t == "O Google recusou a chave. Confira em Mais › Configurações › Integrações › Mais fontes de preço.", f"chave errada ({t})")
            await pg.fill("#gKey", "chave-google")
            await pg.click("#gSalvar")
            t = await st(pg, "gSt", "Pronta")
            check(t == "Pronta: 1 farmácias a até 1 km, a mais perto é Farmácia Bem Estar (0,5 km).", f"Google pronto ({t})")
            # ----- Brave, SerpApi e Instagram -----
            await pg.fill("#bKey", "chave-brave")
            await pg.click("#bSalvar")
            check(await st(pg, "bSt", "Pronta") == "Pronta: o app procura o site das lojas que o mapa não traz.", "Brave pronto")
            # 1.129.2: o uso do mês na faixa da cota, embaixo do estado
            bc, gc = " ".join((await pg.text_content("#bCota")).split()), " ".join((await pg.text_content("#gCota")).split())
            check("Usado neste mês" in bc and "1 de 2.000 buscas" in bc and "restam 1.999" in bc, f"Brave mostra cota usada ({bc})")
            check("Usado neste mês" in gc and "pedidos" in gc and "pelo app" in gc, f"Google mostra pedidos do mês ({gc})")
            await pg.click("#spSalvar")
            check(await pg.text_content("#spSt") == "Cole a chave do SerpApi.", "SerpApi sem chave: pede a chave")
            await pg.fill("#spKey", "chave-errada")
            await pg.click("#spSalvar")
            t = await st(pg, "spSt", "recusou")
            check("recusou a chave" in t and "erro" in await pg.get_attribute("#spSt", "class"), f"SerpApi chave errada ({t})")
            # a recusada continua com erro ao mexer numa opção e ao reabrir o app (dizia «Ligado» de novo)
            sp = """() => [document.getElementById('spSt').textContent, document.querySelector('[data-fonte="serp"] .agrupar-val').textContent]"""
            await pg.click("#spShopping")
            await espera(pg, "() => !document.getElementById('spShopping').checked && /recusou a chave/.test(document.getElementById('spSt').textContent)")
            await pg.click("#spShopping")
            await salvo(app, lambda c: (app.S.ler_json(app.pasta + "/segredos.json") or {}).get("serpapi", {}).get("shopping") is True)
            check(await pg.evaluate(sp) == ["O SerpApi recusou a chave. Confira em serpapi.com.", "· Com erro"], f"mexer na opção não apaga o erro ({await pg.evaluate(sp)})")
            await pg.reload()
            await pg.wait_for_timeout(600)
            await abrir_mais(pg, "integracoes")
            await abrir_fontes(pg)
            await st(pg, "spSt", "recusou")
            check(await pg.evaluate(sp) == ["O SerpApi recusou a chave. Confira em serpapi.com.", "· Com erro"], f"reabrir o app também não ({await pg.evaluate(sp)})")
            await pg.fill("#spKey", "chave-serpapi")
            await pg.click("#spSalvar")
            t = await st(pg, "spSt", "Pronta")
            check(t == "Pronta: 10 de 250 buscas usadas neste mês (restam 240).", f"SerpApi pronto com cota ({t})")
            check(await pg.input_value("#spKey") == "••••••••••••••••" and await pg.locator("#spKeyOk").is_visible() and await pg.locator("#spOpts").is_visible(),
                  "SerpApi: chave só como •••• e opções visíveis")
            await pg.click("#spShopping")
            await st(pg, "spSt", "Ligado: Amazon e Mercado Livre.")
            await pg.click("#spShopping")
            await st(pg, "spSt", "Ligado: Amazon, Google Shopping e Mercado Livre.")
            await pg.fill("#iKey", "EAAG-chave-instagram")
            await pg.click("#iSalvar")
            t = await st(pg, "iSt", "Pronta")
            check(t == "Pronta: conta @casa. Consigo ler os posts das contas comerciais das lojas. A chave não vence.", f"Instagram pronto ({t})")
            await pg.locator('#v-mais [data-fonte="shopee"]').screenshot(path=SHOTS + "/ecic-shopee.png")
            # recarregar: tudo ligado, nenhuma chave volta para a página
            await pg.reload()
            await pg.wait_for_timeout(1000)
            await abrir_mais(pg, "integracoes")
            await abrir_fontes(pg)
            await st(pg, "iSt", "Ligado")
            check(await pg.text_content("#shSt") == "Ligada. Os preços da Shopee vêm direto da Shopee.", "Shopee ligada")
            check(await pg.text_content("#gSt") == "Ligada: as lojas vêm do OpenStreetMap e do Google Maps.", "Google ligado")
            check(await pg.text_content("#iSt") == "Ligado com a conta @casa: os encartes postados pelas lojas entram na busca.", "Instagram ligado, com a conta")
            sc = " ".join((await pg.text_content("#spCota")).split())
            check("10 de 250 buscas" in sc and "restam 240" in sc and await pg.locator("#spCota").is_visible(), f"SerpApi ligado com cota após recarregar ({sc})")
            html = await pg.content()
            check(all(x not in html for x in ("segredo-shopee", "chave-google", "chave-brave", "chave-serpapi", "EAAG-chave")), "nenhuma chave está na página")
            await pg.click("#spApagar")
            await st(pg, "spSt", "Desligado")
            check("serpapi" not in (app.S.ler_json(app.pasta + "/segredos.json") or {}), "Apagar tira a chave do SerpApi")
            await pg.click("#gApagar")
            await st(pg, "gSt", "Desligada")
            check("google" not in (app.S.ler_json(app.pasta + "/segredos.json") or {}), "Apagar tira a chave do Google")
            await pg.click("#shApagar")
            await st(pg, "shSt", "Desligada")
            # ----- IA (1.41.0: a IA de cada uso, como nos outros apps) -----
            titulos = [t.strip() for t in await pg.locator('section[aria-labelledby="h-ia"] .set-t').all_inner_texts()]
            check(titulos[:4] == ["Usar IA", "Para conversar", "Para ler fotos e PDFs", "Para pesquisar na internet"], f"as IAs na ordem da família ({titulos})")
            check((await pg.locator("#h-ia").inner_text()).strip() == "IA", "o cartão se chama só IA")
            conv = [t.strip() for t in await pg.locator("#iaConversa option").all_inner_texts()]
            check(conv == ["Padrão do Home Assistant", "Claude", "OpenAI"], f"IAs para conversar: só tarefas de IA ({conv})")
            opts = [t.strip() for t in await pg.locator("#iaBusca option").all_inner_texts()]
            check(opts == ["Igual à de conversar", "Tarefa de IA: Claude", "Tarefa de IA: OpenAI", "Assistente: Gemini"], f"IAs para pesquisar ({opts})")
            fotos = [t.strip() for t in await pg.locator("#iaFotos option").all_inner_texts()]
            check(fotos == ["Igual à de conversar", "Claude", "(não lê imagens) OpenAI"], f"IAs para fotos ({fotos})")
            await pg.select_option("#iaConversa", "ai_task.openai")
            for _ in range(80):  # até 8 s: com a máquina carregada, a gravação demora
                if (app.config_salva().get("ia") or {}).get("conversa") == "ai_task.openai":
                    break
                await pg.wait_for_timeout(100)
            check(app.config_salva()["ia"]["conversa"] == "ai_task.openai", "a de conversar fica gravada")
            await pg.select_option("#iaBusca", "ai_task.claude")
            t = await st(pg, "iaBuscaSt", "Pronta")
            check(t == "Pronta para buscar ofertas. Exemplo: Giassi, café por R$ 19,90", f"testa sozinho ao escolher ({t})")
            check(app.config_salva()["ia"]["busca"] == "ai_task.claude" and ha.chamadas_ia[-1]["entity_id"] == "ai_task.claude", "escolhida e usada")
            await pg.select_option("#iaFotos", "ai_task.openai")
            t = await st(pg, "iaFotosSt", "não lê")
            check(t == "Essa IA não lê imagens." and "erro" in await pg.get_attribute("#iaFotosSt", "class"), "IA de fotos que não lê imagens")
            await pg.locator('#v-mais section[aria-labelledby="h-ia"]').screenshot(path=SHOTS + "/ecic-ia.png")
            # ----- Uso da IA -----
            await pg.click("#aba-dados")
            await pg.click("#aba-integracoes")
            await espera(pg, "() => document.querySelectorAll('#usoChart .uso-bar').length === 7")
            try:  # o gráfico já estava desenhado com o uso de antes: espera chegar a contagem nova (o Testar de agora há pouco)
                await espera(pg, "() => /^\\s*hoje\\s*1\\b/i.test(document.querySelector('#usoTiles .uso-tile').innerText)", 8000)
            except Exception:  # noqa: BLE001  (o check abaixo mostra o que ficou)
                pass
            tiles = [t.replace("\n", " ") for t in await pg.locator("#usoTiles .uso-tile").all_inner_texts()]
            check(tiles[0].upper().startswith("HOJE 1") and tiles[1].upper().startswith("7 DIAS 3") and "1 recusado pelo limite" in tiles[1], f"quadros de uso ({tiles})")
            check(await pg.locator("#usoCap").is_hidden(), "1.144.0: hoje, a linha do dia não aparece: o número já está no quadrinho")
            await pg.locator("#usoChart .uso-bar").nth(5).click()
            cap = await pg.text_content("#usoCap")
            check(await pg.locator("#usoCap").is_visible() and cap.endswith(f"{(HOJE - timedelta(days=1)):%d/%m}: 2 pedidos, 1 recusado pelo limite."), f"tocar na barra de ontem ({cap})")
            # 1.125.0 (o Uso da IA no visual do InventarIA): os quadros com a borda, no tom do cartão; as barras cinza e a do dia
            # escolhido na cor do app, sem transparência
            vis = await pg.evaluate("""() => { const t = getComputedStyle(document.querySelector('#usoTiles .uso-tile')), c = getComputedStyle(document.querySelector('#usoTiles').closest('section'));
                const b = [...document.querySelectorAll('#usoChart .uso-bar i')].map(i => [getComputedStyle(i).backgroundColor, getComputedStyle(i).opacity]);
                const ac = document.createElement('i'); ac.style.color = 'var(--accent)'; document.body.append(ac); const cor = getComputedStyle(ac).color; ac.remove();
                return [t.borderTopWidth, t.backgroundColor === c.backgroundColor, b, cor]; }""")
            outras = {x[0] for i, x in enumerate(vis[2]) if i != 5}
            check(vis[:2] == ["1px", True] and vis[2][5] == [vis[3], "1"] and len(outras) == 1 and vis[3] not in outras,
                  f"os quadros com a borda; as barras cinza e a escolhida na cor do app ({vis})")
            ult = await pg.text_content("#usoUlt")
            # 1.134.1 (o dono: "tudo que chama a IA precisa ter um nome claro do que é"): o teste é «Testar a IA»
            check("Testar a IA" in ult and "recusado pelo limite" in ult and "Claude" in ult, "últimos pedidos, com o resultado e o nome da IA")
            # 1.121.0 (o dono: "esse ultimas chamadas está fora do padrão do correria, alem disso deixa ele lá no final, abaixo do
            # ultimo texto informativo"): o último do cartão, depois da nota, com a seta e o relógio do CorrerIA
            ult_det = await pg.evaluate(ULT)
            check(ult_det[:7] == ["usoProv", None, "inline-flex", "none", "600", 2, True] and ult_det[7].startswith("Últimos pedidos ("), f"Últimos pedidos: o último do cartão, no padrão do CorrerIA ({ult_det})")
            check(await pg.evaluate("document.getElementById('usoChart').getAttribute('aria-label')") == "Pedidos à IA nos últimos 7 dias", "o gráfico: pedidos")
            check((await pg.text_content('section[aria-labelledby="h-uso"] .set-head .sec-meta')).strip() == "Quantas vezes o app usou a IA, dia a dia.", "o texto de cima do Uso da IA")
            # 1.134.1 (o dono: "coloca isso dentro de uma sessão de informação retrátil para não aparecer sempre sem necessidade"):
            # a dobra Onde ver o consumo e o saldo, fechada de início; aberta, as notas com os links
            onde = await pg.evaluate("(() => { const d = document.getElementById('usoProv'), s = d.querySelector('summary'); return [d.tagName, d.open, s.textContent.trim(), s.querySelectorAll('svg').length, !d.querySelector('.uso-nota').checkVisibility()]; })()")
            check(onde == ["DETAILS", False, "Onde ver o consumo e o saldo", 2, True], f"a dobra das notas, fechada de início, com a seta e o ícone ({onde})")
            await pg.click("#usoProv summary")
            await pg.wait_for_timeout(200)
            check(await pg.evaluate("document.getElementById('usoProv').open") and await pg.locator("#usoProv a[href='https://platform.claude.com/usage']").is_visible(),
                  "aberta, as notas com os links")
            prov = await pg.text_content("#usoProv")
            check("OpenAI: veja o consumo e o custo em platform.openai.com/usage." in prov and "Claude: veja o consumo e o custo no Claude Console. O saldo fica em Billing." in prov,
                  f"1.45.0: o painel do provedor de cada IA em uso (fotos: OpenAI; as chamadas: Claude) ({prov[:160]})")
            u = await pg.evaluate(PARTES)
            check(u["ordem"] == ["usoTiles", "usoChart", "uso-dias", "usoCap", "usoCusto", "usoProv", "uso-ult"] and not u["em7"],
                  f"a ordem do CorrerIA: números, barras, dias, linha do dia, custo, notas, Últimos pedidos; sem o Em 7 dias ({u['ordem']})")
            c = u["custo"]
            mes = [x[:3] for x in c[6]]
            check(c[0] == "Custo pelo CorrerIA" and c[1] == 16 and c[2] and c[4] == "20px" and c[5] == "nowrap",
                  f"o custo: o título com o ícone, 16 acima; os valores de 20 px numa linha ({c[:3]} {c[4:6]})")
            check(c[3][0] == ["Hoje", "US$\u00a00", "menos de 1 centavo"] and c[3][1] == ["7 dias", "US$\u00a00,06"] and c[3][2][0] == "Este mês",
                  f"os quadros: abaixo de 1 centavo, «US$ 0» e «menos de 1 centavo» ({c[3]})")
            # 1.134.1 (o dono: "tem que aparecer App: XXX"): cada linha do custo começa pelo nome do app
            check(["EconomIA: Conversa por chat", "menos de US$\u00a00,01", "800 tokens"] in mes and (mes[0] == ["EconomIA: Pesquisar preços da lista na internet", "US$\u00a00,05", "3 mil tokens"] or HOJE.day == 1)
                  and all(x[3:] == ["grid", "1px", "14px", "nowrap", True, True, True] for x in c[6]),
                  f"a lista do mês: o nome à esquerda, o valor à direita, os tokens embaixo, uma linha por tipo ({c[6]})")
            n = u["notas"]
            # 1.134.1 (o dono: «pode tirar fora esse comentário»): sem a nota embaixo do custo, só as dos provedores
            check(len(n[0]) == 2 and not any("estima o custo" in t or "deste mês" in t for t in n[0]) and n[1] == 10 and n[2] == 4 and n[3] == 0,
                  f"as notas: sem a do custo, a dobra 10 abaixo do custo, 4 entre duas; os Últimos pedidos logo embaixo da dobra ({n})")
            prints = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "_revisao", "prints")
            if os.path.isdir(prints):  # o print do cartão a 390 px (a largura da página aqui), para o dono conferir
                check(await pg.evaluate("innerWidth") == 390, "o print a 390 px")
                # o cartão inteiro, sem o aviso, a barra de baixo e as abas fixas por cima (só no print)
                await pg.set_viewport_size({"width": 390, "height": 2400})
                await pg.evaluate("""() => { document.getElementById('toast').hidden = true; const s = document.createElement('style'); s.id = 'soPrint';
                  s.textContent = '.tabbar,#toast,.cfg-abas,.mais-abas,[role=tablist]{visibility:hidden!important}'; document.head.appendChild(s); }""")
                await pg.wait_for_timeout(300)
                await pg.locator('#v-mais section[aria-labelledby="h-uso"]').screenshot(path=os.path.join(prints, "economia-uso-390.png"))
                await pg.evaluate("document.getElementById('soPrint').remove()")
                await pg.set_viewport_size({"width": 390, "height": 844})
            links = await pg.evaluate("[...document.querySelectorAll('#usoProv a')].map(a => a.getAttribute('href'))")
            check("https://platform.claude.com/usage" in links and "https://platform.claude.com/settings/billing" in links and "https://platform.openai.com/usage" in links
                  and not any("console.cloud.google.com" in h for h in links), f"com o link de cada um, sem o Cloud Console ({links})")
            # 1.141.0 (o dono: "Uso da IA nas configurações deixar em uma linha só ela inteira separando histórico e consultas em
            # 2 colunas"): no celular, um embaixo do outro; no computador, o cartão na largura toda e os dois lado a lado
            LAY = """() => { const c = document.querySelector('section[aria-labelledby="h-uso"]'), g = c.parentElement.getBoundingClientRect(), b = c.getBoundingClientRect();
              const h = c.querySelector('.uso-hist').getBoundingClientRect(), u = c.querySelector('.uso-cons').getBoundingClientRect();
              return [Math.round(b.width - g.width), Math.round(u.left - h.right), Math.round(h.top - u.top), Math.abs(h.width - u.width) <= 1]; }"""
            cel = await pg.evaluate(LAY)
            check(cel[2] < 0, f"no celular, os Últimos pedidos embaixo do histórico ({cel})")
            await pg.set_viewport_size({"width": 1280, "height": 900})
            await pg.wait_for_timeout(300)
            pc = await pg.evaluate(LAY)
            check(pc == [0, 18, 0, True], f"no computador, o Uso da IA na largura toda, o histórico e os Últimos pedidos lado a lado ({pc})")
            await pg.set_viewport_size({"width": 390, "height": 844})
            await pg.locator('#v-mais section[aria-labelledby="h-uso"]').screenshot(path=SHOTS + "/ecic-uso.png")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
