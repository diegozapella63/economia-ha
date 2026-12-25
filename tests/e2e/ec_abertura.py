# A abertura do app (1.144.0, a revisão final): a lista do Exemplo nunca aparece no lugar da casa.
# - com o sinal ruim (os dados demoram 3 s), «Carregando…» e depois a lista da casa, sem o Exemplo; o + tocado antes de os
#   dados chegarem abre a janela assim que eles chegam;
# - sem conexão, «Sem conexão com o Home Assistant.» com o Tentar de novo, sem nada que grave, e a página carrega sozinha
#   quando a rede volta; dentro do Home Assistant, com um 404 ou um 502 (o app reiniciando), «O EconomIA não respondeu.», e
#   com um 401 (a sessão acabou), «Recarregue a página.»;
# - uma casa nova começa vazia: salvar o CEP não grava a lista do Exemplo, nem a manda para a lista do Home Assistant;
# - o InventarIA travado (aceita a conexão e não responde) não segura a abertura.
# Casa, itens e lojas inventados.
import asyncio
import json
import os
import socket
import time

from playwright.async_api import async_playwright

from api_falsa import ApiFalsa
from base_e2e import CEP, App, HAFalso, abrir_mais, check, espera, pagina, resumo, shot

CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Arroz de Exemplo"}, {"produto": "Feijão de Exemplo"}]}
SEM = "Sem conexão com o Home Assistant."
VISTA = """() => { const v = (s) => { const e = document.querySelector(s); return !!(e && e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden'); };
  return {carga: v('#v-carga') ? document.getElementById('cargaTxt').textContent : '', tentar: v('#cargaTentar'), banner: v('#banner'), barra: v('.tabbar'), acoes: v('.top-acts'), lado: v('#lado button'),
    telas: ['v-lista', 'v-roteiro', 'v-ofertas', 'v-mais'].filter((i) => v('#' + i)), itens: document.querySelectorAll('#wish li[data-k]').length}; }"""


async def sinal_ruim(p):
    with App(CFG, buscar=False) as app:
        for largura, altura in ((390, 844), (1280, 900)):
            b, pg = await pagina(p, largura, altura)

            async def demora(route):
                await asyncio.sleep(3)
                await route.continue_()
            await pg.route("**/api/estado", demora)
            await pg.goto(app.url)
            await pg.wait_for_timeout(900)
            v = await pg.evaluate(VISTA)
            check(v["carga"] == "Carregando…" and not v["banner"] and not v["telas"], f"[{largura}] enquanto os dados não chegam: Carregando ({v})")
            await pg.locator('#tabAdd:visible, [data-acao="adicionar"]:visible').first.click()  # o toque de quem tem pressa
            await espera(pg, "() => document.querySelectorAll('#wish li[data-k]').length === 2", 12000)
            v = await pg.evaluate(VISTA)
            check(not v["carga"] and v["itens"] == 2, f"[{largura}] 3 s depois, a lista da casa ({v})")
            await espera(pg, "() => { const i = document.querySelector('#jnCorpo #novoItem'); return !!(i && i.getClientRects().length); }")
            check(True, f"[{largura}] o + tocado antes de os dados chegarem abre o Novo item")
            await pg.fill("#novoItem", "Leite de teste")
            await pg.click("#addOk")
            await pg.wait_for_timeout(500)
            check("Leite de teste" in [i["produto"] for i in app.config_salva()["lista"]], f"[{largura}] e o item vai para a casa")
            app.S.gravar_config(dict(app.config_salva(), lista=CFG["lista"]))
            check(not pg.erros, f"[{largura}] sem erros na página {pg.erros}")
            await b.close()


async def sem_rede(p):
    with App(CFG, buscar=False) as app:
        b, pg = await pagina(p)
        caiu = {"on": True}

        async def talvez(route):
            await (route.abort() if caiu["on"] else route.continue_())
        await pg.route("**/api/**", talvez)
        await pg.goto(app.url)
        await espera(pg, "() => !document.getElementById('cargaAcao').hidden")
        v = await pg.evaluate(VISTA)
        check(v["carga"] == SEM and v["tentar"], f"sem conexão ao abrir: o aviso e o Tentar de novo ({v})")
        check(not v["barra"] and not v["acoes"] and not v["telas"] and not v["banner"], f"e nada que grave, nem o Exemplo ({v})")
        await shot(pg, "abertura-sem-conexao")
        await pg.click("#cargaTentar")
        await espera(pg, "() => !document.getElementById('cargaAcao').hidden")
        check((await pg.evaluate(VISTA))["carga"] == SEM, "o Tentar de novo sem rede: o aviso volta")
        caiu["on"] = False
        t = time.time()
        await espera(pg, "() => document.querySelectorAll('#wish li[data-k]').length === 2", 9000)
        v = await pg.evaluate(VISTA)
        check(v["barra"] and v["telas"] == ["v-lista"] and not v["carga"], f"a rede volta, e a lista carrega sozinha ({time.time() - t:.1f} s, {v})")
        check(not pg.erros, f"sem erros na página {pg.erros}")
        await b.close()


async def no_home_assistant(p):
    """O endereço do Ingress: qualquer resposta que não seja a do app diz o que houve, nunca o Exemplo."""
    for codigo, frase in ((404, "O EconomIA não respondeu."), (502, "O EconomIA não respondeu."), (401, "A sessão do Home Assistant expirou. Recarregue a página.")):
        api = ApiFalsa("vazio")
        base = "http://addon.test/api/hassio_ingress/abc/"
        vezes = {"n": 0}

        async def servir(route):
            cam = route.request.url[len(base):].split("?")[0]
            if cam == "api/estado":
                vezes["n"] += 1
                if vezes["n"] == 1:
                    await route.fulfill(status=codigo, body="404: Not Found", content_type="text/plain")
                    return
            if not cam:
                with open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "economia", "app", "www", "index.html"), "rb") as f:
                    await route.fulfill(body=f.read(), content_type="text/html")
                return
            await route.fulfill(body=json.dumps(api.estado if cam == "api/estado" else {}), content_type="application/json")
        b, pg = await pagina(p)
        await pg.context.route(base + "**", servir)
        await pg.goto(base)
        await espera(pg, "() => !document.getElementById('cargaAcao').hidden")
        v = await pg.evaluate(VISTA)
        check(v["carga"] == frase and v["tentar"] and not v["banner"] and not v["barra"], f"no Home Assistant, um {codigo}: «{frase}» ({v})")
        await espera(pg, "() => document.querySelectorAll('#wish li[data-k]').length > 0", 9000)
        check(await pg.locator("#v-carga").is_hidden(), f"{codigo}: e carrega sozinha")
        await b.close()


async def casa_nova(p):
    ha = HAFalso()
    ha.lista("todo.shopping_list", "Lista de compras")
    ha.item("todo.shopping_list", "Pilha")
    with App({}, buscar=False, antes=lambda S: os.remove(S.CONFIG), ha=ha) as app:
        b, pg = await pagina(p)
        await pg.goto(app.url)
        await espera(pg, "() => document.documentElement.classList.contains('sem-dados') === false")
        await pg.wait_for_timeout(600)
        v = await pg.evaluate(VISTA)
        check(v["telas"] == ["v-lista"] and v["itens"] == 0 and v["banner"], f"casa nova: a lista vazia, e o Exemplo só para ver ({v})")
        t = " ".join((await pg.inner_text("#banner")).split())
        check("inventados" in t and "Buscar ofertas" in t and "são reais" not in t and "18/10" not in t, f"o aviso ({t})")
        t = " ".join((await pg.inner_text("#comecar")).split())
        check(t == "Vamos começar Salve o CEP: é com ele que o app acha as lojas perto de casa. Salvar o CEP Adicionar item Importar lista", f"o passo certo, o CEP, e as opções ({t})")
        check(not await pg.locator("#bannerAcao").is_visible(), "com o Vamos começar à vista, o aviso do Exemplo não repete o Salvar o CEP")
        await shot(pg, "abertura-casa-nova")
        await pg.click('.tabbar [data-view="ofertas"]')
        t = await pg.inner_text("#v-ofertas")
        check("Vencido" not in t, "as ofertas do Exemplo contam de hoje: nada vencido")
        await pg.click('#banner [data-ir="mais"]')
        await espera(pg, "() => !document.getElementById('mp-casa').hidden")
        check(True, "o Salvar o CEP do aviso abre Configurações › Casa")
        await pg.fill("#cep", "01001-000")  # os 8 números: salva sozinho
        await pg.wait_for_timeout(900)
        c = app.config_salva()
        check(c.get("cep") and c.get("lista") == [] and c.get("clubes") == [] and c.get("cupons_meus") == [], f"o CEP salvo, e mais nada ({c.get('cep')}, {c.get('lista')})")
        check(c["perfil"]["pets"] == {"cachorro": 0, "gato": 0, "outros": 0} and not c["sync"]["ativo"] and c["reposicao"] == [], f"sem o gato e a sincronização do Exemplo ({c['perfil']['pets']}, {c['sync']})")
        app.api("POST", "api/sincronizar-lista")
        check([i["summary"] for i in ha.todos["todo.shopping_list"]] == ["Pilha"], f"a lista do Home Assistant fica como estava ({ha.todos['todo.shopping_list']})")
        await pg.click('.tabbar [data-view="lista"]')
        t = " ".join((await pg.inner_text("#comecar")).split())
        check(t == "Vamos começar Adicione o que vocês compram sempre, como café ou sabão. Adicionar item Preencher o perfil Importar lista", f"com o CEP, o passo é o primeiro item ({t})")
        check(await pg.locator("#bannerAcao").is_hidden(), "e o aviso não pede o CEP de novo")
        await pg.click('#comecar [data-ir="item"]')
        await espera(pg, "() => { const i = document.querySelector('#jnCorpo #novoItem'); return !!(i && i.getClientRects().length); }")
        await pg.fill("#novoItem", "Café Sol 500 g")
        await pg.click("#addOk")
        await pg.wait_for_timeout(500)
        check([i["produto"] for i in app.config_salva()["lista"]] == ["Café Sol 500 g"], "o primeiro item da casa é o que ela pôs")
        check(await pg.locator("#comecar").is_hidden(), "e o Vamos começar sai")
        check(not pg.erros, f"sem erros na página {pg.erros}")
        await b.close()


async def inventario_travado(p):
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen(50)  # aceita a conexão e nunca responde
    url = f"http://127.0.0.1:{s.getsockname()[1]}"

    def antes(S):
        pasta = os.path.join(S.SHARE_CASA, "inventario")
        os.makedirs(pasta, exist_ok=True)
        with open(os.path.join(pasta, "integracao.json"), "w", encoding="utf-8") as f:
            json.dump({"url": url, "chave": "chave-de-teste"}, f)
    with App(dict(CFG, repor={"cronologia": False, "inventario": True}), buscar=False, antes=antes) as app:
        b, pg = await pagina(p)
        t = time.time()
        await pg.goto(app.url)
        await espera(pg, "() => document.querySelectorAll('#wish li[data-k]').length === 2", 12000)
        t = time.time() - t
        check(t < 4 and await pg.locator("#banner").is_visible(), f"com o InventarIA travado, a lista da casa abre logo ({t:.1f} s)")
        await b.close()
    s.close()


async def main():
    async with async_playwright() as p:
        await sinal_ruim(p)
        await sem_rede(p)
        await no_home_assistant(p)
        await casa_nova(p)
        await inventario_travado(p)
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
