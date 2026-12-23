# Os nomes que não são só letras de a a z (1.144.0, a revisão final), com o servidor de verdade:
# - um nome comprido com o emoji bem no corte (a letra 120) não trava mais o gravar: a página cortava o emoji ao meio, a
#   metade não tem UTF-8 e, dali em diante, tudo dava «Sem conexão com o Home Assistant»;
# - dois itens só com emoji, em japonês ou em russo são dois itens (o segundo era recusado como repetido);
# - uma lista pronta com o nome só de emoji continua depois de recarregar.
# Itens inventados.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, adicionar, check, espera, novo_item, pagina, resumo

COMPRIDO = "Molho de tomate " + "a" * 103 + "🍅 do sítio"  # o emoji é a letra 120
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Arroz de Exemplo"}],
       "historico": [{"produto": COMPRIDO, "compras": ["2026-01-10"], "saiu": "2026-01-12"}]}
ITENS = "() => [...document.querySelectorAll('#wish li[data-k]')].map((li) => li.dataset.k)"


def nomes(app):
    return [i["produto"] for i in app.config_salva()["lista"]]


async def ate(cond, msg, ms=6000):
    for _ in range(ms // 100):
        if cond():
            break
        await asyncio.sleep(0.1)
    check(cond(), msg)


async def main():
    async with async_playwright() as p:
        with App(CFG, buscar=False) as app:
            b, pg = await pagina(p)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await pg.goto(app.url)
            await espera(pg, "() => document.querySelectorAll('#wish li[data-k]').length === 1")
            await adicionar(pg, "Leite de Exemplo")
            await ate(lambda: "Leite de Exemplo" in nomes(app), f"com o nome comprido no histórico, o app grava ({nomes(app)})")
            h = app.config_salva()["historico"][0]["produto"]
            check(h == COMPRIDO[:120] and h.endswith("🍅"), f"e o emoji do corte fica inteiro ({h[-4:]})")
            check(await pg.locator("#porSalvar").is_hidden(), "sem «Sem conexão»")

            pares = [("🍌🍌", "🍎🍎"), ("バナナ", "りんご"), ("Молоко", "Хлеб")]
            for a, c in pares:
                await adicionar(pg, a)
                await adicionar(pg, c)
                await ate(lambda: a in nomes(app) and c in nomes(app), f"{a} e {c} são dois itens ({nomes(app)[-2:]})")
            ks = await pg.evaluate(ITENS)
            check(len(ks) == 8 and len(set(ks)) == 8 and all(ks), f"cada um com a sua linha ({ks})")
            await novo_item(pg)
            await pg.fill("#novoItem", "🍌🍌")
            await pg.click("#addForm button[type=submit]")
            await espera(pg, "() => /já está na lista/.test(document.getElementById('addMsg').textContent)")
            check(True, "o mesmo de novo continua recusado")
            check(not erros, f"sem erro na página ({erros[:2]})")
            await b.close()

        cfg = dict(CFG, opcoes={"listas": True}, listas=[{"id": "sem", "nome": "Semanal", "padrao": True}])
        with App(cfg, buscar=False) as app:
            b, pg = await pagina(p, sem_csp=True)
            await pg.goto(app.url)
            await espera(pg, "() => document.querySelectorAll('#wish li[data-k]').length >= 1")
            from por_dentro import por_dentro
            await por_dentro(pg, app.url)
            ids = await pg.evaluate("() => ['🎉🎉', '寿司', 'Churrasco 🔥 do mês', '--'].map((n) => ECO_T.idLista(n))")
            check(all(__import__("re").fullmatch(r"[a-z0-9-]{1,40}", i) for i in ids) and ids[2].startswith("churrasco-do-mes-") and ids[0].startswith("lista-"),
                  f"o código da lista só com letras e números: ela não some ao recarregar ({ids})")
            await b.close()
    resumo()


asyncio.run(main())