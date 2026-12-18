# EconomIA 1.133.0 (o dono: "a reposição são compras fixas, então a cada X tempo tem que aparecer para adicionar no agora do
# economia os da reposição, e tem os consumiveis que acabaram e estão acabando no inventaria, eles também devem ter opção para
# adicionar no agora"): no Agora, o cartão Acabando no InventarIA, com os consumíveis que acabaram ou acabam em até 7 dias, o
# Pôr na lista de cada um (que vira Tirar da lista quando ele já está na lista aberta, com o Desfazer) e o Pôr todos na lista.
# O Hora de repor olha a lista aberta (com as listas prontas, a selecionada) e ganha o Pôr todos na lista. Casa inventada.
import asyncio
import datetime
import json
import os
import zoneinfo

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, check, espera, pagina, resumo
from test_reposicao import InventarioFalso

HOJE = datetime.datetime.now(zoneinfo.ZoneInfo("America/Sao_Paulo")).date()
dia = lambda n: (HOJE + datetime.timedelta(days=n)).isoformat()  # noqa: E731
dm = lambda n: (HOJE + datetime.timedelta(days=n)).strftime("%d/%m")  # noqa: E731

CONSUMIVEIS = [
    {"id": "c1", "nome": "Pilhas AA", "categoria": "Casa", "duracao_dias": 90, "dura_ate": dia(-3)},
    {"id": "c2", "nome": "Sabão em pó", "categoria": "Limpeza", "duracao_dias": 30, "dura_ate": dia(0)},
    {"id": "c3", "nome": "Esponja", "categoria": "Limpeza", "duracao_dias": 15, "dura_ate": dia(1)},
    {"id": "c4", "nome": "Álcool 70", "categoria": "Limpeza", "duracao_dias": 60, "dura_ate": dia(5)},
    {"id": "c5", "nome": "Papel toalha", "categoria": "Cozinha", "duracao_dias": 30, "dura_ate": dia(20)},
    {"id": "c6", "nome": "Filtro de água", "categoria": "Cozinha", "duracao_dias": 180, "dura_ate": dia(-1)},
    {"id": "c7", "nome": "Vela", "categoria": "Casa"}]

CARTAO = "() => [...document.querySelectorAll('#invAgoraLista .rep-vez')].map((l) => [l.querySelector('b').textContent, l.querySelector('small').textContent, l.querySelector('button').textContent.trim(), l.querySelector('button').getAttribute('aria-pressed')])"
VEZ = "() => [...document.querySelectorAll('#repAgoraLista .rep-vez')].map((l) => [l.querySelector('b').textContent, l.querySelector('button').textContent.trim()])"
FORA = "() => document.documentElement.scrollWidth - innerWidth"


def config(**extra):
    return dict({"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "repor": {"cronologia": False, "inventario": True},
                 "lista": [{"produto": "Pilhas AA"}],
                 "reposicao": [{"id": "aaaa1", "nome": "Filtro de água", "cada": 6, "unidade": "mes", "desde": dia(-200)}]}, **extra)


def casa(app, inv):
    raiz = os.path.dirname(os.path.join(app.pasta, "share"))
    os.makedirs(os.path.join(raiz, "inventario"), exist_ok=True)
    with open(os.path.join(raiz, "inventario", "integracao.json"), "w", encoding="utf-8") as f:
        json.dump({"url": inv.url, "chave": inv.chave}, f)


async def aviso(pg):
    await pg.wait_for_timeout(300)
    return " ".join((await pg.locator("#toast").inner_text()).split())


def lista(app):
    return [i["produto"] for i in app.config_salva()["lista"]]


async def sem_listas(p, inv):
    with App(config(), buscar=False) as app:
        casa(app, inv)
        b, pg = await pagina(p)
        await pg.goto(app.url)
        await espera(pg, "() => !document.getElementById('invAgora').hidden")
        cartao = pg.locator("#invAgora")
        check((await pg.locator("#h-invagora").inner_text()).strip() == "Acabando no InventarIA" and await pg.locator("#h-invagora .h-ic svg").count() == 1,
              "o cartão Acabando no InventarIA, com o ícone")
        check((await pg.locator("#invAgoraN").inner_text()).strip().lower() == "4 itens", "a contagem: 4 itens")
        c = await pg.evaluate(CARTAO)
        check(c == [["Pilhas AA", f"Acabou em {dm(-3)}", "Tirar da lista", "true"], ["Sabão em pó", "Acaba hoje", "Pôr na lista", "false"],
                    ["Esponja", "Acaba amanhã", "Pôr na lista", "false"], ["Álcool 70", f"Acaba em {dm(5)}", "Pôr na lista", "false"]],
              f"o que acabou e o que acaba em até 7 dias, o mais perto primeiro; o que já está no Hora de repor fica só lá ({c})")
        ordem = await pg.evaluate("() => [...document.querySelectorAll('#v-lista > section')].filter((s) => s.getClientRects().length).map((s) => s.id || s.getAttribute('aria-labelledby') || s.className)")
        check(ordem.index("repAgora") < ordem.index("invAgora") < ordem.index("h-lista"), f"depois do Hora de repor, antes dos Itens da lista ({ordem})")
        check(await pg.evaluate(VEZ) == [["Filtro de água", "Pôr na lista"]] and await pg.locator("#repAgoraTodos").is_hidden(), "o Hora de repor com um só: sem o Pôr todos")
        bt = await pg.evaluate("() => { const r = document.getElementById('invAgoraTodos').getBoundingClientRect(), l = document.getElementById('invAgoraLista').getBoundingClientRect(); return [document.getElementById('invAgoraTodos').textContent.trim(), Math.round(r.height), Math.round(r.width) === Math.round(l.width)]; }")
        check(bt == ["Pôr todos na lista", 50, True], f"o Pôr todos na lista, na largura do cartão, com 50 px ({bt})")
        check(await pg.evaluate(FORA) <= 0, "nada passa da largura")
        await cartao.screenshot(path=f"{SHOTS}/ec-agora-acabando-390.png")
        # o Pôr na lista vira o Tirar da lista; o Desfazer volta
        await pg.click('[data-inv-por="Esponja"]')
        check(await aviso(pg) == '"Esponja" entrou na lista Desfazer', f"Pôr na lista: o aviso com o Desfazer ({await aviso(pg)})")
        check(await pg.get_attribute('[data-inv-por="Esponja"]', "aria-pressed") == "true" and (await pg.inner_text('[data-inv-por="Esponja"]')).strip() == "Tirar da lista",
              "e o botão vira Tirar da lista")
        await pg.wait_for_timeout(300)
        check("Esponja" in lista(app), f"guardado na lista ({lista(app)})")
        await pg.click("#selDesfazer")
        await espera(pg, "() => document.querySelector('[data-inv-por=\"Esponja\"]').getAttribute('aria-pressed') === 'false'")
        await pg.wait_for_timeout(300)
        check("Esponja" not in lista(app), f"o Desfazer tira de novo ({lista(app)})")
        # o Tirar da lista do que já estava: vai para o histórico
        await pg.click('[data-inv-por="Pilhas AA"]')
        check(await aviso(pg) == '"Pilhas AA" saiu da lista Desfazer', f"Tirar da lista: o aviso ({await aviso(pg)})")
        await pg.wait_for_timeout(300)
        cs = app.config_salva()
        check("Pilhas AA" not in lista(app) and any(h.get("produto") == "Pilhas AA" for h in cs.get("historico") or []), "saiu da lista, para o histórico")
        check(await pg.locator("#invAgoraLista .rep-vez").count() == 4, "e continua no cartão")
        # o Pôr todos: os 4 que faltam
        await pg.click("#invAgoraTodos")
        check(await aviso(pg) == "4 itens entraram na lista Desfazer", f"Pôr todos: quantos entraram ({await aviso(pg)})")
        await pg.wait_for_timeout(300)
        check(sorted(lista(app)) == sorted(["Pilhas AA", "Sabão em pó", "Esponja", "Álcool 70"]), f"os 4 na lista ({lista(app)})")
        check([x[2] for x in await pg.evaluate(CARTAO)] == ["Tirar da lista"] * 4 and await pg.locator("#invAgoraTodos").is_hidden(), "todos com o Tirar da lista, sem o Pôr todos")
        # o Pôr na lista do Hora de repor: entra na lista e a contagem recomeça
        await pg.click('[data-rep-por="aaaa1"]')
        check(await aviso(pg) == '"Filtro de água" entrou na lista Desfazer' and await pg.locator("#repAgora").is_hidden(), f"o Hora de repor: entrou, e o cartão some ({await aviso(pg)})")
        await pg.wait_for_timeout(300)
        check({r["id"]: r["desde"] for r in app.config_salva()["reposicao"]}["aaaa1"] == dia(0), "e a contagem recomeça")
        check(not pg.erros, f"sem erros na página {pg.erros}")
        await b.close()


async def com_listas(p, inv):
    """As listas prontas: o «na lista» é na lista aberta; pôr numa entra também nela, tirar tira só dela."""
    cfg = config(opcoes={"listas": True}, listas=[{"id": "semanal", "nome": "Compra semanal", "padrao": True}, {"id": "mensal", "nome": "Compra mensal"}],
                 lista=[{"produto": "Pilhas AA", "listas": ["mensal"]}, {"produto": "Leite integral", "listas": ["mensal"]}],
                 reposicao=[{"id": "aaaa1", "nome": "Filtro de água", "cada": 6, "unidade": "mes", "desde": dia(-200)},
                            {"id": "bbbb2", "nome": "Leite integral", "cada": 1, "unidade": "semana", "desde": dia(-9)}])
    with App(cfg, buscar=False) as app:
        casa(app, inv)
        b, pg = await pagina(p, largura=1280, altura=900, toque=False)
        await pg.goto(app.url)
        await espera(pg, "() => !document.getElementById('invAgora').hidden")
        vez = await pg.evaluate(VEZ)
        check(vez == [["Filtro de água", "Pôr na lista"], ["Leite integral", "Pôr na lista"]], f"o leite está só na Compra mensal: Pôr na lista na semanal ({vez})")
        check(await pg.locator("#repAgoraTodos").is_visible(), "dois faltando: o Pôr todos na lista")
        c = await pg.evaluate(CARTAO)
        check(c[0][:3] == ["Pilhas AA", f"Acabou em {dm(-3)}", "Pôr na lista"], f"as pilhas da mensal: Pôr na lista na semanal ({c[0]})")
        await pg.click('[data-inv-por="Pilhas AA"]')
        check(await aviso(pg) == '"Pilhas AA" entrou em Compra semanal Desfazer', f"o aviso diz a lista ({await aviso(pg)})")
        await pg.wait_for_timeout(300)
        it = {i["produto"]: i for i in app.config_salva()["lista"]}
        check(it["Pilhas AA"]["listas"] == ["mensal", "semanal"], f"entra também na semanal ({it['Pilhas AA']})")
        await pg.click('[data-inv-por="Pilhas AA"]')
        check(await aviso(pg) == '"Pilhas AA" saiu de Compra semanal Desfazer', f"o Tirar da lista diz a lista ({await aviso(pg)})")
        await pg.wait_for_timeout(300)
        it = {i["produto"]: i for i in app.config_salva()["lista"]}
        check(it["Pilhas AA"]["listas"] == ["mensal"], f"sai só da semanal; na mensal fica ({it.get('Pilhas AA')})")
        await pg.click("#repAgoraTodos")
        check(await aviso(pg) == "2 itens entraram em Compra semanal Desfazer", f"o Pôr todos do Hora de repor ({await aviso(pg)})")
        await pg.wait_for_timeout(300)
        cs = app.config_salva()
        it = {i["produto"]: i for i in cs["lista"]}
        check(it["Filtro de água"]["listas"] == ["semanal"] and it["Leite integral"]["listas"] == ["mensal", "semanal"]
              and {r["id"]: r["desde"] for r in cs["reposicao"]} == {"aaaa1": dia(0), "bbbb2": dia(0)} and await pg.locator("#repAgora").is_hidden(),
              f"os dois na semanal, a contagem recomeça e o cartão some ({[(k, v.get('listas')) for k, v in it.items()]})")
        await pg.click("#selDesfazer")
        await espera(pg, "() => !document.getElementById('repAgora').hidden")
        await pg.wait_for_timeout(300)
        cs = app.config_salva()
        check({r["id"]: r["desde"] for r in cs["reposicao"]} == {"aaaa1": dia(-200), "bbbb2": dia(-9)} and "Filtro de água" not in [i["produto"] for i in cs["lista"]],
              "o Desfazer volta a lista e a contagem")
        await pg.locator("#invAgora").screenshot(path=f"{SHOTS}/ec-agora-acabando-pc.png")
        check(not pg.erros, f"sem erros na página {pg.erros}")
        await b.close()


async def main():
    inv = InventarioFalso()
    inv.resposta = (200, {"versao": "1.180.0", "ligado": True, "consumiveis": CONSUMIVEIS})
    try:
        async with async_playwright() as p:
            await sem_listas(p, inv)
            await com_listas(p, inv)
    finally:
        inv.fecha()


asyncio.run(main())
resumo()
