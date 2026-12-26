# EconomIA 1.153.6: o Comprei hoje com o InventarIA fechado. O cartão da compra diz que ela vai depois, o consumível sai do Acabando no
# InventarIA e o Desfazer o devolve; quando ele abre, a compra chega. E o que se compra anotando por lá recomeça a Reposição daqui, e
# aparece ao voltar para o app. Casa inventada; o InventarIA é de mentira.
import asyncio
import datetime
import json
import os
import zoneinfo

from playwright.async_api import async_playwright

from base_e2e import CEP, App, check, pagina, resumo, salvo
from test_compras import InventarioFalso


def dia(n):
    return (datetime.datetime.now(zoneinfo.ZoneInfo("America/Sao_Paulo")).date() + datetime.timedelta(days=n)).isoformat()


def cons(filtro=-1, cafe=20):
    return [{"id": "c1", "nome": "Filtro de água", "categoria": "Casa", "duracao_dias": 180, "dura_ate": dia(filtro)},
            {"id": "c2", "nome": "Café Solar", "categoria": "Cozinha", "duracao_dias": 30, "dura_ate": dia(cafe), "tambem": ["Café Lua"]},
            {"id": "c3", "nome": "Shampoo Aurora", "categoria": "Banheiro", "duracao_dias": 60, "dura_ate": dia(40)},
            {"id": "c4", "nome": "Shampoo Aurora Kids", "categoria": "Banheiro", "duracao_dias": 60, "dura_ate": dia(40)},
            {"id": "c5", "nome": "Sabonete", "categoria": "Banheiro", "duracao_dias": 60, "dura_ate": dia(40)}]


CASA = {"cep": CEP, "raio_km": 2, "categorias": ["mercados"], "lista": [{"produto": "Filtro de água"}, {"produto": "Café Solar 500 g"}, {"produto": "Shampoo Aurora Kids"}, {"produto": "Shampoo"},
                                                                       {"produto": "Sabonete Dove"}],
        "historico": [], "repor": {"inventario": True}, "reposicao": [{"id": "fff1", "nome": "Café Lua", "cada": 30, "unidade": "dia", "desde": dia(-60), "origem": "inventario"},
                                                                     {"id": "fff2", "nome": "Shampoo Aurora", "cada": 60, "unidade": "dia", "desde": dia(-20), "origem": "inventario"},
                                                                     {"id": "fff3", "nome": "Sabonete líquido", "cada": 60, "unidade": "dia", "desde": dia(-20)}]}
DEPOIS = "O InventarIA não respondeu: a compra fica guardada e vai para lá depois."
CARTOES = """() => ['repAgora', 'invAgora'].map((k) => document.getElementById(k).hidden ? [] : [...document.querySelectorAll('#' + k + 'Lista .rep-vez')].map((l) => l.querySelector('b').textContent))"""


async def ate(cond, s=8):
    for _ in range(int(s * 10)):
        if await cond():
            return True
        await asyncio.sleep(0.1)
    return False


async def main():
    inv = InventarioFalso(cons())
    with App(CASA, buscar=False) as app:
        raiz = os.path.dirname(os.path.join(app.pasta, "share"))
        os.makedirs(os.path.join(raiz, "inventario"), exist_ok=True)
        with open(os.path.join(raiz, "inventario", "integracao.json"), "w", encoding="utf-8") as f:
            json.dump({"url": f"http://127.0.0.1:{inv.http.server_address[1]}", "chave": "chave-do-inventario"}, f)
        async with async_playwright() as p:
            for w in (390, 1280):
                inv.mudo, inv.consumiveis = False, cons()
                inv.pedidos.clear()
                app.api("PUT", "/api/config", {**app.api("GET", "/api/estado")["config"], **CASA})
                b, pg = await pagina(p, w, 900 if w > 1000 else 844, toque=w < 1000, abertos=True)
                await pg.clock.install()
                await pg.goto(app.url)
                await pg.wait_for_selector("#invAgora", state="visible")

                async def cartoes(*quais):
                    async def iguais():
                        return await pg.evaluate(CARTOES) == [list(x) for x in quais]
                    ok = await ate(iguais)
                    return ok, await pg.evaluate(CARTOES)

                ok, viu = await cartoes([], ["Filtro de água"])
                check(ok, f"{w}: o Café Lua, comprado há 10 dias no InventarIA com o nome novo, não está para repor ({viu})")

                async def compra(nome="Filtro de água"):
                    await pg.evaluate("n => [...document.querySelectorAll('[data-comprei]')].filter(b => b.closest('li, .i-card, .item').textContent.includes(n)).at(-1).click()", nome)
                    await pg.wait_for_selector("#selDesfazer", state="visible")

                inv.mudo = True
                await compra()
                await pg.wait_for_function("t => document.getElementById('repComprouTxt').textContent.includes(t)", arg=DEPOIS)
                texto = await pg.inner_text("#repComprouTxt")
                check(texto == "Você comprou Filtro de água. Volta no Agora até 7 dias antes desse tempo. " + DEPOIS, f"{w}: o cartão da compra diz que ela vai depois ({texto})")
                ok, viu = await cartoes([], [])
                check(ok, f"{w}: o comprado sai do Acabando no InventarIA ({viu})")
                check(await pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), f"{w}: nada passa da largura")
                await pg.click("#selDesfazer")
                ok, viu = await cartoes([], ["Filtro de água"])
                check(ok, f"{w}: o Desfazer devolve ({viu})")
                await compra()
                ok, viu = await cartoes([], [])
                check(ok and not inv.pedidos, f"{w}: comprado de novo, com ele fechado ({viu}, {inv.pedidos})")
                await salvo(app, lambda c: c["lista"][0]["compras"] == [dia(0)])

                inv.mudo, inv.consumiveis = False, cons(filtro=180, cafe=2)
                app.api("GET", "/api/reposicao/fontes")
                check([(x["caminho"].rsplit("/", 1)[1], x["corpo"]) for x in inv.pedidos] == [("comprado", {"nome": "Filtro de água"})],
                      f"{w}: ele abre, e a compra chega uma vez só ({inv.pedidos})")
                await pg.clock.fast_forward(61000)
                await pg.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
                ok, viu = await cartoes(["Café Lua"], [])
                check(ok, f"{w}: ao voltar para o app, o que mudou lá, uma vez só ({viu})")

                # 1.153.7: comprado o Shampoo Aurora Kids, a Reposição do Shampoo Aurora segue de onde estava; o Shampoo, sem dizer qual, é ele.
                # 1.153.8: e o Sabonete Dove, que lá é o Sabonete, não recomeça o Sabonete líquido
                for nome, conta in (("Shampoo Aurora Kids", dia(-20)), ("Shampoo", dia(0)), ("Sabonete Dove", dia(0))):
                    await compra(nome)
                    await pg.wait_for_function("n => document.getElementById('repComprouTxt').textContent.startsWith('Você comprou ' + n + '.')", arg=nome)
                    c = await salvo(app, lambda c, n=nome: next(i for i in c["lista"] if i["produto"] == n)["compras"] == [dia(0)])
                    desde = {r["nome"]: r["desde"] for r in app.config_salva()["reposicao"]}
                    check(desde == {"Café Lua": dia(-60), "Shampoo Aurora": conta, "Sabonete líquido": dia(-20)}, f"{w}: a compra do {nome} ({desde}, {c})")

                async def chegaram():
                    return [x["corpo"] for x in inv.pedidos][1:] == [{"nome": "Shampoo Aurora Kids"}, {"nome": "Shampoo Aurora"}, {"nome": "Sabonete"}]
                check(await ate(chegaram), f"{w}: e cada uma chega ao consumível certo de lá ({inv.pedidos})")
                check(not pg.erros, f"{w}: sem erros na página ({pg.erros})")
                await b.close()
    inv.fecha()


asyncio.run(main())
resumo()
