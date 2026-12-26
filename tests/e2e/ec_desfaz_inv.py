# EconomIA 1.153.0: o Desfazer do Comprei hoje chega ao InventarIA. Lá, o consumível volta ao Dura até de antes, sempre depois do aviso
# da compra, que pode demorar; e o Desfazer de outra mudança não mexe lá. Casa inventada; o InventarIA é de mentira.
import asyncio
import datetime
import json
import zoneinfo

from playwright.async_api import async_playwright

from base_e2e import CEP, App, check, pagina, resumo, salvo


def dia(n):
    return (datetime.datetime.now(zoneinfo.ZoneInfo("America/Sao_Paulo")).date() + datetime.timedelta(days=n)).isoformat()


CASA = {"cep": CEP, "raio_km": 2, "categorias": ["mercados"], "lista": [{"produto": "Filtro de água"}, {"produto": "Café Solar 500 g"}], "historico": [], "repor": {"inventario": True},
        "reposicao": [{"id": "fff1", "nome": "Filtro de água", "cada": 40, "unidade": "dia", "desde": dia(-60)}]}
FONTES = {"cronologia": {}, "inventario": {"tem": True, "itens": [{"nome": "Filtro de água", "dias": 180, "dura_ate": dia(-1)}, {"nome": "Café Solar", "dias": 30}]}}


async def ate(cond, s=8):
    for _ in range(int(s * 10)):
        if cond():
            return
        await asyncio.sleep(0.1)


async def main():
    with App(CASA, buscar=False) as app:
        async with async_playwright() as p:
            for w in (390, 1280):
                app.api("PUT", "/api/config", {**app.api("GET", "/api/estado")["config"], **CASA})
                b, pg = await pagina(p, w, 900 if w > 1000 else 844, toque=w < 1000, abertos=True)
                mandados, ks = [], []

                def anota(rota, r):  # 1.153.9: com o dia da compra (em) e o nome do aviso (k), um para cada
                    corpo = json.loads(r.request.post_data)
                    ks.append(corpo.pop("k"))
                    mandados.append((rota, corpo))

                async def comprado(r):
                    await asyncio.sleep(0.8)  # o InventarIA demora: o Desfazer espera a vez dele
                    anota("comprado", r)
                    await r.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": True, "dura_ate": dia(180)}))

                async def desfeito(r):
                    anota("desfeito", r)
                    await r.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": True, "dura_ate": dia(-1)}))
                await pg.route("**/api/reposicao/comprado", comprado)
                await pg.route("**/api/reposicao/desfeito", desfeito)
                await pg.route("**/api/reposicao/fontes", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(FONTES)))
                await pg.goto(app.url)
                await pg.wait_for_selector("[data-comprei]")
                await pg.wait_for_timeout(500)

                async def compra(nome):
                    await pg.evaluate("n => [...document.querySelectorAll('[data-comprei]')].find(b => b.closest('li, .i-card, .item').textContent.includes(n)).click()", nome)
                    await pg.wait_for_selector("#selDesfazer", state="visible")

                await compra("Filtro de água")
                await pg.click("#selDesfazer")
                await ate(lambda: len(mandados) == 2)
                check(mandados == [("comprado", {"nome": "Filtro de água", "em": dia(0)}), ("desfeito", {"nome": "Filtro de água", "dura_ate": dia(-1), "em": dia(0)})],
                      f"{w}: a compra e, depois dela, o Dura até de antes ({mandados})")
                await salvo(app, lambda c: c["reposicao"][0]["desde"] == dia(-60))
                check(app.config_salva()["reposicao"][0]["desde"] == dia(-60), f"{w}: a Reposição daqui também volta")

                # sem um Dura até de antes, vai vazio (1.153.4: lá, a validade volta); e o Desfazer dela não repete o da outra
                mandados.clear()
                await compra("Café Solar 500 g")
                await pg.click("#selDesfazer")
                await ate(lambda: len(mandados) == 2)
                await pg.wait_for_timeout(700)
                check(mandados == [("comprado", {"nome": "Café Solar", "em": dia(0)}), ("desfeito", {"nome": "Café Solar", "dura_ate": "", "em": dia(0)})], f"{w}: sem o Dura até, vai vazio ({mandados})")
                check(len(set(ks)) == 4 and all(8 <= len(k) <= 40 for k in ks), f"{w}: um nome para cada aviso ({ks})")
                check(not pg.erros, f"{w}: sem erros na página ({pg.erros})")
                await b.close()


asyncio.run(main())
resumo()
