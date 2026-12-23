# EconomIA 1.119.0: o Claude e o Gemini do CorrerIA nas caixas das IAs (Mais › Configurações › Integrações › IA). Com
# «Usar com o CorrerIA» ligado e o share/correria/central.json, Para conversar e Para ler fotos e PDFs mostram os dois (a de
# pesquisar não, e vazia ela vira a padrão do Home Assistant); a escolhida cabe na caixa fechada a 390 px; a Conversa vai
# pelo CorrerIA e o Uso da IA mostra «Claude pelo CorrerIA», o custo e onde ver o consumo. O arquivo some, Verificar de
# novo: a caixa fica só com o nome (cabe a 390 px) e o porquê vai no alto do cartão. Desligar a opção tira os dois.
import asyncio
import json
import os

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, HAFalso, abrir_mais, check, espera, pagina, resumo

USO = {"entrada": 1200, "saida": 300, "custo_usd": 0.0042}
SAIU = "O Claude pelo CorrerIA não está mais disponível. Ligue em Mais › Configurações › Integrações › CorrerIA e confira as Chaves para os apps no CorrerIA."
PEDIDOS = []
EXTRA = {}  # 1.122.0: o que mais vem no uso (o precos_de do CorrerIA 1.141.0)


def prepara(lojas):
    def gerar(p):
        corpo = p.json()
        PEDIDOS.append((p.cabecalhos.get("X-App"), corpo))
        return {"data": json.dumps({"resposta": "Oi, Ana. A lista está em dia.", "acoes": []}), "ia": corpo["ia"], "modelo": "modelo-x", "uso": dict(USO, **EXTRA)}
    lojas.rotas["/api/central/gerar"] = gerar


def central(app):
    arq = os.path.join(app.pasta, "correria", "central.json")
    os.makedirs(os.path.dirname(arq), exist_ok=True)
    with open(arq, "w", encoding="utf-8") as f:
        json.dump({"versao": 1, "url": app.lojas.base, "gerar": {"rota": "/api/central/gerar"},
                   "ia": [{"id": "correria.claude", "nome": "Claude (pelo CorrerIA)", "modelo": "modelo-claude"},
                          {"id": "correria.gemini", "nome": "Gemini (pelo CorrerIA)", "modelo": "modelo-gemini"}]}, f)
    return arq


def chat(app, texto):
    import urllib.error
    try:
        return app.api("POST", "api/chat", {"mensagens": [{"de": "eu", "texto": texto}], "tela": "lista"})
    except urllib.error.HTTPError as e:
        return json.loads(e.read() or b"null")


async def opcoes(pg, sel):
    return [t.strip() for t in await pg.locator(f"#{sel} option").all_inner_texts()]


CABE = """(id) => {  // o texto da escolhida cabe na caixa fechada (a largura dela menos os recuos, onde fica a seta)
  const s = document.getElementById(id), cs = getComputedStyle(s), cx = document.createElement('canvas').getContext('2d');
  cx.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
  const txt = s.options[s.selectedIndex].text, livre = s.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
  return {txt, texto: Math.ceil(cx.measureText(txt).width), livre: Math.floor(livre), largura: innerWidth};
}"""


async def cabe(pg, sel, txt):
    m = await pg.evaluate(CABE, sel)
    check(m["txt"] == txt and m["largura"] == 390 and m["texto"] <= m["livre"],
          f"«{txt}» cabe na caixa fechada a 390 px ({m['texto']} px de texto em {m['livre']} px; {m['txt']!r})")


async def main():
    ha = HAFalso()
    ha.tarefa_ia("ai_task.da_casa", "IA da casa")
    cfg = {"cep": CEP, "categorias": ["mercados"], "lista": [{"produto": "Café Pilão 500 g"}]}
    with App(cfg, buscar=False, preparar=prepara, ha=ha) as app:
        arq = central(app)
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await abrir_mais(pg, "integracoes")
            await espera(pg, "() => document.querySelectorAll('#iaConversa option').length > 1")
            check(await opcoes(pg, "iaConversa") == ["Padrão do Home Assistant", "IA da casa"], "sem a opção CorrerIA, só as do Home Assistant")
            await pg.click("#correria")
            await espera(pg, "() => [...document.querySelectorAll('#iaConversa option')].some(o => o.value === 'correria.claude')")
            conv, fotos, busca = await opcoes(pg, "iaConversa"), await opcoes(pg, "iaFotos"), await opcoes(pg, "iaBusca")
            check(conv == ["Padrão do Home Assistant", "IA da casa", "Claude pelo CorrerIA", "Gemini pelo CorrerIA"], f"ligar a opção: os dois em Para conversar ({conv})")
            check(fotos == ["Igual à de conversar", "IA da casa", "Claude pelo CorrerIA", "Gemini pelo CorrerIA"], f"e em Para ler fotos e PDFs ({fotos})")
            check(not any("CorrerIA" in t for t in busca), f"a de pesquisar não (por lá a IA não busca na web) ({busca})")
            vals = await pg.evaluate("[...document.querySelectorAll('#iaConversa option')].map(o => o.value)")
            check(vals[2:] == ["correria.claude", "correria.gemini"], f"o valor é o id ({vals})")
            await pg.select_option("#iaConversa", "correria.claude")
            for _ in range(30):
                if (app.config_salva().get("ia") or {}).get("conversa") == "correria.claude":
                    break
                await pg.wait_for_timeout(100)
            check(app.config_salva()["ia"]["conversa"] == "correria.claude", "a escolha fica gravada")
            await cabe(pg, "iaConversa", "Claude pelo CorrerIA")
            check((await opcoes(pg, "iaBusca"))[0] == "Padrão do Home Assistant", "a de pesquisar vazia diz que é a padrão do Home Assistant")
            check(await pg.text_content("#iaFotosSt") == "Usando o Claude pelo CorrerIA.", "a de fotos vazia: a de conversar")
            check(await pg.locator("#iaMotivo").is_hidden(), "nada de aviso enquanto está disponível")
            await pg.locator('#v-mais section[aria-labelledby="h-ia"]').screenshot(path=SHOTS + "/ecce-caixas.png")
            # a Conversa pelo CorrerIA e o Uso da IA
            r = chat(app, "oi")
            check(r.get("resposta") == "Oi, Ana. A lista está em dia.", f"a Conversa responde pelo CorrerIA ({r})")
            check(PEDIDOS and PEDIDOS[-1][0] == "economia" and PEDIDOS[-1][1]["ia"] == "correria.claude", "o pedido vai à central com o id do app")
            check(not ha.chamadas_ia, "nada pela tarefa de IA do Home Assistant")
            await pg.reload()
            await pg.wait_for_timeout(1000)
            await abrir_mais(pg, "integracoes")
            await espera(pg, "() => /Claude pelo CorrerIA/.test(document.getElementById('usoUlt').textContent)")
            linha = await pg.text_content("#usoUlt li")
            check("Claude pelo CorrerIA" in linha and "US$\u00a00,0042" in linha and "≈ 2 mil tokens" in linha, f"a chamada: o nome, os tokens e o custo ({linha})")
            notas = await pg.evaluate("[...document.querySelectorAll('#usoProv .uso-nota')].map((p) => p.textContent.trim())")
            # 1.134.1 (o dono: «A lista é deste mês. Estimado com os preços de novembro de 2026. pode tirar fora esse
            # comentário»): sem a nota embaixo do custo, só a de onde ver o consumo
            check(notas == ["Claude e Gemini pelo CorrerIA: o consumo e o custo ficam no Uso da IA do CorrerIA; o limite de cada app, em Chaves para os apps."],
                  f"1.134.1: só a nota de onde ver o consumo, sem a do custo ({notas})")
            nota = " ".join(notas)
            # 1.121.0 (o dono: "organizar isso aqui, olha a zona"): o custo pelo CorrerIA em quadros e a lista do mês por tipo
            custo = await pg.evaluate("""() => [document.querySelector('#usoCusto .uso-sec').textContent,
              [...document.querySelectorAll('#usoCusto .uso-tile')].map((t) => [...t.children].map((x) => x.textContent)),
              [...document.querySelectorAll('#usoCusto .uso-custo li')].map((li) => [...li.children].map((x) => x.textContent))]""")
            check(custo[0] == "Custo pelo CorrerIA" and custo[1][0] == ["Hoje", "US$\u00a00", "menos de 1 centavo"] and custo[2] == [["EconomIA: Conversa por chat", "menos de US$\u00a00,01", "2 mil tokens"]],
                  f"o custo: os quadros e a lista do mês ({custo})")
            check("Claude Console" not in nota, "sem a nota do Claude Console: a chave é a do CorrerIA")
            await pg.locator('#v-mais section[aria-labelledby="h-uso"]').screenshot(path=SHOTS + "/ecce-uso.png")
            # 1.134.1: com o precos_de do CorrerIA (1.122.0), também nenhuma nota do custo nem o mês dos preços
            EXTRA["precos_de"] = "2026-11"
            chat(app, "oi de novo")
            await pg.reload()
            await pg.wait_for_timeout(1000)
            await abrir_mais(pg, "integracoes")
            await espera(pg, "() => document.querySelectorAll('#usoUlt li').length >= 2")
            prov = await pg.text_content("#usoProv")
            check("estima o custo" not in prov and "deste mês" not in prov and "novembro" not in prov, f"1.134.1: sem a nota do custo, com o mês ou sem ele ({prov[:160]})")
            EXTRA.clear()
            # o arquivo some: Verificar de novo, a caixa só com o nome e o porquê no alto do cartão
            os.remove(arq)
            await pg.click("#iaTestar")
            await espera(pg, "() => !document.getElementById('iaMotivo').hidden")
            check(await pg.text_content("#iaMotivo") == SAIU, "o porquê no alto do cartão")
            box = await pg.evaluate("(() => { const m = document.getElementById('iaMotivo'), s = document.querySelector('#iaDet .sub-box'); return m.getBoundingClientRect().top - s.getBoundingClientRect().top < 20; })()")
            check(box, "o aviso é o primeiro do quadro das IAs")
            check(await pg.evaluate("document.getElementById('iaConversa').value") == "correria.claude", "a escolhida continua (nunca outra no lugar)")
            await cabe(pg, "iaConversa", "Claude pelo CorrerIA")
            check(not any("não encontrada" in t for t in await opcoes(pg, "iaConversa")), "sem o «(não encontrada)»")
            await pg.locator('#v-mais section[aria-labelledby="h-ia"]').screenshot(path=SHOTS + "/ecce-saiu.png")
            n = len(PEDIDOS)
            r = chat(app, "e agora?")
            check(r.get("erro") == SAIU, f"a Conversa diz o mesmo ({r})")
            check(len(PEDIDOS) == n and not [c for c in ha.chamadas_ia if c.get("task_name") == "EconomIA: Conversa por chat"], "e não chama nenhuma IA")
            testes = [c for c in ha.chamadas_ia if c.get("task_name") == "EconomIA: Testar a IA"]
            check(testes and all("entity_id" not in c for c in testes), "o Verificar de novo testa a busca na web na padrão do Home Assistant")
            # de volta o arquivo; desligar a opção tira os dois
            central(app)
            await pg.click("#iaTestar")
            await espera(pg, "() => document.getElementById('iaMotivo').hidden")
            await pg.click("#correria")
            await espera(pg, "() => !document.getElementById('iaMotivo').hidden")
            conv = await opcoes(pg, "iaConversa")
            check(conv == ["Padrão do Home Assistant", "IA da casa", "Claude pelo CorrerIA"], f"desligada: só a escolhida, pelo nome ({conv})")
            check(await opcoes(pg, "iaFotos") == ["Igual à de conversar", "IA da casa"], "e a de fotos sem nenhuma")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
