# O que a pessoa muda não se perde (1.144.0, a revisão final), com o servidor de verdade:
# - sem rede, o item fica na tela com a linha «Sem conexão: 1 mudança por salvar.» no alto e vai sozinho quando a rede volta,
#   também depois de fechar e abrir o app;
# - duas pessoas na mesma lista: o toque da segunda não é recusado, os dois ficam;
# - o disco cheio (o servidor recusa com o motivo) diz o que foi, e a mudança espera; com o app reiniciando ou a sessão do Home
#   Assistant acabada, a linha e o aviso dizem isso, e não «Sem conexão»;
# - a resposta que se perde (o servidor gravou e a página não soube): ela manda de novo, e nada entra duas vezes;
# - o juntaTres da página: o que cada um mudou, a ordem, o que saiu e a escolha inteira.
# Itens e pessoas inventados (Ana e Beto).
import asyncio
import datetime
import urllib.error
import zoneinfo

from playwright.async_api import async_playwright

from base_e2e import CEP, App, adicionar, check, espera, pagina, resumo, shot
from por_dentro import por_dentro

HOJE = datetime.datetime.now(zoneinfo.ZoneInfo("America/Sao_Paulo")).date().isoformat()
NOMES = ["Arroz", "Feijão", "Café", "Leite", "Sabão", "Papel toalha", "Macarrão", "Azeite"]
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": f"{n} de Exemplo"} for n in NOMES]}
LINHA = "() => { const e = document.getElementById('porSalvar'); return e.hidden ? '' : e.textContent.trim(); }"
AVISO = "() => { const t = document.getElementById('toast'); return t.hidden ? '' : t.textContent; }"


def nomes(app):
    return [i["produto"] for i in app.config_salva()["lista"]]


def grava_ana(app, muda):
    """A Ana muda a lista no computador dela. O celular, ao fechar, às vezes ainda consegue mandar o que faltava: aí o servidor recusa
    a revisão velha dela (409), e ela lê de novo e manda outra vez, como a página faz."""
    for vez in range(6):
        c = app.config_salva()
        try:
            return app.api("PUT", "api/config", dict(c, lista=muda(c["lista"])))
        except urllib.error.HTTPError as e:
            if e.code != 409 or vez == 5:
                raise


async def sem_rede(p):
    with App(CFG, buscar=False) as app:
        b, pg = await pagina(p)
        await pg.goto(app.url)
        await espera(pg, "() => document.querySelectorAll('#wish li[data-k]').length === 8")
        await pg.wait_for_timeout(800)
        await pg.context.set_offline(True)
        await adicionar(pg, "Teste sem rede")
        await espera(pg, "() => !document.getElementById('porSalvar').hidden")
        check(await pg.evaluate(LINHA) == "Sem conexão: 1 mudança por salvar.", f"sem rede: a linha no alto ({await pg.evaluate(LINHA)})")
        t = await pg.evaluate(AVISO)
        check(t == "Sem conexão. A mudança vai quando a conexão voltar.", f"e o aviso ({t})")
        check("Teste sem rede" not in nomes(app), "nada no servidor ainda")
        await adicionar(pg, "Outro sem rede")
        await espera(pg, "() => /2 mudanças/.test(document.getElementById('porSalvar').textContent)")
        check(await pg.evaluate(LINHA) == "Sem conexão: 2 mudanças por salvar.", "a segunda conta junto")
        await shot(pg, "por-salvar")
        await pg.evaluate("() => window.scrollTo(0, 900)")
        await pg.wait_for_timeout(200)
        r = await pg.evaluate("() => { const q = document.getElementById('porSalvar').getBoundingClientRect(); return [Math.round(q.top), Math.round(q.bottom)]; }")
        check(r[0] >= 0 and r[1] < 120, f"com a lista rolada, a linha continua à vista ({r})")
        await pg.context.set_offline(False)
        await espera(pg, "() => document.getElementById('porSalvar').hidden", 9000)
        check({"Teste sem rede", "Outro sem rede"} <= set(nomes(app)) and len(nomes(app)) == 10, f"a rede volta, e as duas vão sozinhas ({nomes(app)[-3:]})")
        check(await pg.evaluate("() => localStorage.getItem('ofertas-bairro:por-salvar')") is None, "nada fica guardado depois")

        # fechou o app sem rede; a Ana mudou outra coisa no computador; ao abrir de novo, o item vai junto
        await pg.context.set_offline(True)
        await adicionar(pg, "Fechei sem rede")
        await espera(pg, "() => !document.getElementById('porSalvar').hidden")
        ctx = pg.context
        await pg.close()
        grava_ana(app, lambda lista: [i for i in lista if i["produto"] != "Azeite de Exemplo"] + [{"produto": "Item da Ana"}])
        await ctx.set_offline(False)
        pg2 = await ctx.new_page()
        await pg2.goto(app.url)
        await espera(pg2, "() => document.querySelectorAll('#wish li[data-k]').length > 0")
        await espera(pg2, "() => document.getElementById('porSalvar').hidden && localStorage.getItem('ofertas-bairro:por-salvar') === null", 9000)
        n = nomes(app)
        check("Fechei sem rede" in n and "Item da Ana" in n and "Azeite de Exemplo" not in n and len(n) == 11, f"fechar e abrir: o que faltava vai, junto com o da Ana ({n[-3:]})")
        check(not pg.erros, f"sem erros na página {pg.erros}")
        await b.close()


async def duas_pessoas(p):
    with App(CFG, buscar=False) as app:
        b1, ana = await pagina(p, abertos=True)
        b2, beto = await pagina(p, abertos=True)
        for pg in (ana, beto):
            await pg.goto(app.url)
            await espera(pg, "() => document.querySelectorAll('#wish li[data-k]').length === 8")
        await ana.wait_for_timeout(800)
        await adicionar(ana, "Farinha de trigo")
        await ana.wait_for_timeout(400)
        await adicionar(beto, "Pão de queijo")
        await beto.wait_for_timeout(500)
        check({"Farinha de trigo", "Pão de queijo"} <= set(nomes(app)), f"os dois adicionam: os dois ficam ({nomes(app)[-2:]})")
        t = await beto.evaluate(AVISO)
        check("mudou em outro aparelho" not in t and "Pão de queijo" in t or "Adicionado" in t, f"sem recusar o toque do Beto ({t})")
        check(await beto.evaluate("() => /Farinha de trigo/.test(document.getElementById('wish').textContent)"), "e o Beto já vê o da Ana")
        tocados = []
        for i in range(3):
            for pg, quem, k in ((ana, "ana", NOMES[i]), (beto, "beto", NOMES[i + 3])):
                nome = f"{k} de Exemplo"
                await pg.locator("#wish li[data-k]", has_text=nome).first.locator("[data-comprei]").click()
                await pg.wait_for_timeout(350)
                tocados.append(nome)
        com_hoje = [i["produto"] for i in app.config_salva()["lista"] if HOJE in (i.get("compras") or [])]
        check(sorted(com_hoje) == sorted(tocados), f"seis toques em Comprei, seis gravados ({com_hoje})")
        check(not ana.erros and not beto.erros, f"sem erros nas páginas {ana.erros} {beto.erros}")
        await b1.close()
        await b2.close()


async def recusado(p):
    with App(CFG, buscar=False) as app:
        b, pg = await pagina(p)
        cheio = {"on": True}

        async def talvez(route):
            if route.request.method == "PUT" and cheio["on"]:
                await route.fulfill(status=500, body='{"erro": "Não consegui salvar. Veja se há espaço livre no Home Assistant e tente de novo."}', content_type="application/json")
            else:
                await route.continue_()
        await pg.route("**/api/config", talvez)
        await pg.goto(app.url)
        await espera(pg, "() => document.querySelectorAll('#wish li[data-k]').length === 8")
        await adicionar(pg, "Com o disco cheio")
        await espera(pg, "() => !document.getElementById('porSalvar').hidden")
        check(await pg.evaluate(LINHA) == "O Home Assistant não gravou: 1 mudança por salvar.", f"o disco cheio: a linha ({await pg.evaluate(LINHA)})")
        check((await pg.evaluate(AVISO)).startswith("Não consegui salvar. Veja se há espaço livre"), "e o motivo no aviso")
        cheio["on"] = False
        await adicionar(pg, "Depois de liberar")
        await espera(pg, "() => document.getElementById('porSalvar').hidden")
        check({"Com o disco cheio", "Depois de liberar"} <= set(nomes(app)), "a mudança seguinte leva a que faltava")
        await b.close()


async def fora_do_ar(p):
    with App(CFG, buscar=False) as app:
        b, pg = await pagina(p)
        resposta = {"st": 502, "txt": "502: Bad Gateway"}

        async def talvez(route):
            if route.request.method == "PUT" and resposta["st"]:
                await route.fulfill(status=resposta["st"], body=resposta["txt"], content_type="text/plain")
            else:
                await route.continue_()
        await pg.route("**/api/config", talvez)
        await pg.goto(app.url)
        await espera(pg, "() => document.querySelectorAll('#wish li[data-k]').length === 8")
        await adicionar(pg, "Com o app reiniciando")
        await espera(pg, "() => !document.getElementById('porSalvar').hidden")
        v = [await pg.evaluate(LINHA), await pg.evaluate(AVISO)]
        check(v == ["O EconomIA não respondeu: 1 mudança por salvar.", "O EconomIA não respondeu. A mudança vai sozinha daqui a pouco."], f"o app reiniciando: a linha e o aviso ({v})")
        resposta.update(st=401, txt="401: Unauthorized")
        await adicionar(pg, "Com a sessão acabada")
        await espera(pg, "() => /2 mudanças/.test(document.getElementById('porSalvar').textContent)")
        v = [await pg.evaluate(LINHA), await pg.evaluate(AVISO)]
        check(v == ["A sessão do Home Assistant expirou: 2 mudanças por salvar.", "A sessão do Home Assistant expirou. Recarregue a página."], f"a sessão acabada: a linha e o aviso ({v})")
        resposta["st"] = 0
        await pg.reload()  # o que faltava espera no aparelho, e vai depois de recarregar
        await espera(pg, "() => document.querySelectorAll('#wish li[data-k]').length === 10 && document.getElementById('porSalvar').hidden", 9000)
        check({"Com o app reiniciando", "Com a sessão acabada"} <= set(nomes(app)) and len(nomes(app)) == 10, f"e as duas vão, uma vez cada ({nomes(app)[-2:]})")
        await b.close()


async def resposta_perdida(p):
    rep = [{"id": "r1", "nome": "Ração de Exemplo", "cada": 1, "unidade": "mes", "desde": "2026-01-01"}]
    with App(dict(CFG, reposicao=rep), buscar=False) as app:
        b, pg = await pagina(p, abertos=True)
        perde = {"on": False}

        async def rota(route):
            if route.request.method == "PUT" and perde["on"]:
                perde["on"] = False
                await route.fetch()  # o servidor recebe e grava
                await route.abort()  # e a página não fica sabendo
            else:
                await route.continue_()
        await pg.route("**/api/config", rota)
        await pg.goto(app.url)
        await espera(pg, "() => document.querySelectorAll('#wish li[data-k]').length === 8")
        await pg.wait_for_timeout(800)

        async def comprei():
            await pg.locator("#wish li[data-k]", has_text="Arroz de Exemplo").first.locator("[data-comprei]").click()

        async def ja_tenho():
            await pg.locator("#v-lista button", has_text="Já tenho").first.click()
        for nome, faz in (("Adicionar", lambda: adicionar(pg, "Farinha de trigo")), ("Comprei hoje", comprei), ("Já tenho", ja_tenho)):
            rev = app.config_salva()["rev"]
            perde["on"] = True
            await faz()
            await espera(pg, "() => !document.getElementById('porSalvar').hidden")
            check(not perde["on"] and app.config_salva()["rev"] == rev + 1, f"{nome}: o servidor gravou, e a página não soube")
            await espera(pg, "() => document.getElementById('porSalvar').hidden", 12000)
        c = app.config_salva()
        n = [i["produto"] for i in c["lista"]]
        check(n.count("Farinha de trigo") == 1 and len(n) == 9, f"o item entra uma vez ({n[-2:]})")
        arroz = next(i for i in c["lista"] if i["produto"] == "Arroz de Exemplo")
        check((arroz.get("compras") or []).count(HOJE) == 1, f"a compra de hoje conta uma vez ({arroz.get('compras')})")
        check(len(c["reposicao"]) == 1 and c["reposicao"][0]["desde"] == HOJE, f"a Reposição começa hoje, uma só ({c['reposicao']})")
        check(not pg.erros, f"sem erros na página {pg.erros}")
        await b.close()


# base, o meu, o do outro → o que fica
CASOS = [
    ("os dois acrescentam", {"lista": [{"produto": "A"}]}, {"lista": [{"produto": "A"}, {"produto": "B"}]}, {"lista": [{"produto": "A"}, {"produto": "C"}]},
     {"lista": [{"produto": "A"}, {"produto": "B"}, {"produto": "C"}]}),
    ("eu tiro, o outro acrescenta", {"lista": [{"produto": "A"}, {"produto": "B"}]}, {"lista": [{"produto": "B"}]}, {"lista": [{"produto": "A"}, {"produto": "B"}, {"produto": "C"}]},
     {"lista": [{"produto": "B"}, {"produto": "C"}]}),
    ("eu compro, o outro muda a quantidade", {"lista": [{"produto": "A", "compras": []}]}, {"lista": [{"produto": "A", "compras": ["2026-12-01"]}]},
     {"lista": [{"produto": "A", "compras": [], "qtd": 3}]}, {"lista": [{"produto": "A", "compras": ["2026-12-01"], "qtd": 3}]}),
    ("eu tiro o que o outro mudou: fica", {"lista": [{"produto": "A"}]}, {"lista": []}, {"lista": [{"produto": "A", "qtd": 2}]}, {"lista": [{"produto": "A", "qtd": 2}]}),
    ("a escolha não se mistura", {"lista": [{"produto": "A", "escolha": {"rede": "x", "q": 1}}]}, {"lista": [{"produto": "A", "escolha": {"rede": "y", "q": 1}}]},
     {"lista": [{"produto": "A", "escolha": {"rede": "x", "q": 5}}]}, {"lista": [{"produto": "A", "escolha": {"rede": "y", "q": 1}}]}),
    ("a ordem que eu mudei", {"graficos_ordem": ["a", "b", "c"]}, {"graficos_ordem": ["c", "a", "b"]}, {"graficos_ordem": ["a", "b", "c", "d"]}, {"graficos_ordem": ["c", "d", "a", "b"]}),
    ("no começo da lista", {"l": ["a"]}, {"l": ["novo", "a"]}, {"l": ["a", "z"]}, {"l": ["novo", "a", "z"]}),
    ("o outro começou do zero", {"cep": "1", "lista": [{"produto": "A"}], "historico": [{"produto": "H"}]}, {"cep": "1", "lista": [{"produto": "A"}, {"produto": "B"}], "historico": [{"produto": "H"}]},
     {"cep": None, "lista": [], "historico": []}, {"cep": None, "lista": [{"produto": "B"}], "historico": []}),
    ("a compra em cada lista", {"listas": [{"id": "s", "nome": "Semanal", "comprados": ["a"]}]}, {"listas": [{"id": "s", "nome": "Semanal", "comprados": ["a", "b"]}]},
     {"listas": [{"id": "s", "nome": "Semana", "comprados": ["a", "c"]}]}, {"listas": [{"id": "s", "nome": "Semana", "comprados": ["a", "b", "c"]}]}),
    ("o mesmo valor pelos dois: o meu", {"raio_km": 2}, {"raio_km": 5}, {"raio_km": 8}, {"raio_km": 5}),
    ("nomes repetidos não se perdem", {"adicionar": [{"nome": "Sol", "categoria": "mercados"}]}, {"adicionar": [{"nome": "Sol", "categoria": "mercados"}, {"nome": "Sol", "categoria": "farmacias"}]},
     {"adicionar": [{"nome": "Sol", "categoria": "mercados"}, {"nome": "Lua", "categoria": "mercados"}]},
     {"adicionar": [{"nome": "Sol", "categoria": "mercados"}, {"nome": "Sol", "categoria": "farmacias"}, {"nome": "Lua", "categoria": "mercados"}]}),
    ("a letra que o nome normalizado some", {"lista": []}, {"lista": [{"produto": "茶"}]}, {"lista": [{"produto": "米"}]}, {"lista": [{"produto": "茶"}, {"produto": "米"}]}),
]


async def as_contas(p):
    with App(CFG, buscar=False) as app:
        b, pg = await pagina(p, sem_csp=True)
        await por_dentro(pg, app.url)
        for nome, base, meu, deles, fica in CASOS:
            r = await pg.evaluate("([b, m, d]) => ECO_T.juntaTres(b, m, d)", [base, meu, deles])
            certo = r == fica
            if nome in ("os dois acrescentam", "nomes repetidos não se perdem", "a letra que o nome normalizado some"):  # a ordem entre os dois novos tanto faz
                k = next(iter(fica))
                certo = sorted(map(str, r[k])) == sorted(map(str, fica[k]))
            check(certo, f"juntar: {nome} ({r})")
        await b.close()


async def main():
    async with async_playwright() as p:
        await sem_rede(p)
        await duas_pessoas(p)
        await recusado(p)
        await fora_do_ar(p)
        await resposta_perdida(p)
        await as_contas(p)
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
