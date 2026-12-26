# EconomIA 1.79.0: o Adicionar do CorrerIA (o dono: "não queria escrever as telas do zero no correria para inserir, ele
# deveria abrir a tela do próprio app"). Dentro de um Home Assistant de mentira (a mesma origem, como no Ingress, com o
# X-Ingress-Path em cada pedido), uma página em volta faz o papel do CorrerIA: abre <tela>/?novo=<tipo>&janela=1 num quadro,
# guarda os avisos que chegam (pronto, salvo, fechou) e manda a ordem fechar. Confere: só a janela de cadastro na página,
# salvar de verdade (o item na lista, a reposição), fechar com e sem mudança, o X, o Esc, o Descartar, o Salvar da
# pergunta, os quadrinhos do Adicionar item (o Histórico também salva), um tipo que o app não tem, o endereço da tela no
# correria.json, nenhuma entrada no histórico e o caminho /novo/<tipo> com o app de sempre. Casa e itens inventados.
import asyncio
import json
import os

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, check, espera, pagina, resumo

TOKEN = "/api/hassio_ingress/TokenDeTeste123"
HA = "http://ha.test"
# a página em volta (o CorrerIA): os avisos que chegam do quadro, a ordem fechar e um quadro novo para cada vez
MOLDURA = """<!doctype html><html><body style="margin:0">
<script>
window.avisos = [];
addEventListener('message', (e) => {
  const f = document.querySelector('iframe');
  if (e.data && e.data.novo) avisos.push(Object.assign({origem: e.origin, doQuadro: !!f && e.source === f.contentWindow}, e.data));
});
window.abre = (q) => {
  document.querySelectorAll('iframe').forEach((f) => f.remove());
  avisos.length = 0;
  const f = document.createElement('iframe');
  f.src = '%s/' + q;
  f.style.cssText = 'position:fixed;inset:0;width:100%%;height:100%%;border:0';
  document.body.append(f);
};
window.manda = (o) => document.querySelector('iframe').contentWindow.postMessage(o, location.origin);
</script></body></html>""" % TOKEN

CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "correria": True,
       "lista": [{"produto": "Leite integral", "compras": []}],
       "historico": [{"produto": "Sabonete de erva-doce", "compras": ["2026-10-01", "2026-11-01"], "saiu": "2026-11-02"}],
       "reposicao": [{"id": "aaaa1", "nome": "Ração 15 kg", "cada": 30, "unidade": "dia", "desde": "2026-11-20"}]}

JANELA_SO = """() => {
  const vis = (s) => { const e = document.querySelector(s); return !!e && getComputedStyle(e).display !== 'none' && !e.hidden; };
  const j = document.querySelector('#janela .janela').getBoundingClientRect();
  return {janela: vis('#janela'), alto: vis('header.cab'), barra: vis('#views'), lado: vis('#lado'), telaAtras: vis('#v-lista'),
    fundo: getComputedStyle(document.getElementById('janela')).backgroundColor,
    pagina: getComputedStyle(document.body).backgroundColor === getComputedStyle(document.querySelector('#janela .janela')).backgroundColor,
    sombra: getComputedStyle(document.querySelector('#janela .janela')).boxShadow,
    inteira: Math.round(j.width) === innerWidth && Math.round(j.height) === innerHeight,
    titulo: document.getElementById('jnTitTxt').textContent};
}"""


def config_salva(app):
    with open(os.path.join(app.pasta, "config.json"), encoding="utf-8") as f:
        return json.load(f)


async def avisos(pg):
    return await pg.evaluate("() => avisos.map((a) => { const o = Object.assign({}, a); delete o.origem; delete o.doQuadro; return o; })")


async def quadro(pg, q):
    """Abre o quadro (o que o CorrerIA faz) e espera o primeiro aviso; devolve o quadro."""
    await pg.evaluate("(q) => abre(q)", q)
    await espera(pg, "() => avisos.length > 0", 15000)
    return next(f for f in pg.frames if f.parent_frame and not f.is_detached() and "novo=" in f.url)


async def espera_aviso(pg, n):
    await espera(pg, f"() => avisos.length >= {n}")


async def main():
    with App(CFG, buscar=False) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            base = app.url.rstrip("/")
            cabecalhos = []
            rede = {"como": "", "gravou": 0}  # 1.153.9: caiu (o salvar não chega) ou lenta (chega e não responde)

            async def servir(route):
                url = route.request.url
                if url.rstrip("/") == HA:
                    await route.fulfill(body=MOLDURA, content_type="text/html")
                elif url.startswith(HA + TOKEN + "/"):
                    # pelo servidor do app, como o Ingress faz: com o endereço da tela no cabeçalho
                    cab = dict(route.request.headers, **{"x-ingress-path": TOKEN})
                    cabecalhos.append(url)
                    if route.request.method == "PUT" and url.endswith("/api/config"):
                        rede["gravou"] += 1
                        if rede["como"] == "caiu":
                            return await route.abort()
                        if rede["como"] == "lenta":
                            return
                    await route.fulfill(response=await route.fetch(url=base + "/" + url[len(HA + TOKEN + "/"):], headers=cab))
                else:
                    await route.fulfill(status=404, body="")

            await pg.context.route(HA + "/**", servir)
            await pg.goto(HA + "/")
            hist0 = await pg.evaluate("history.length")

            # ----- o item da lista de compras: só a janela, o pronto e o salvo com o nome -----
            fr = await quadro(pg, "?novo=item&janela=1")
            check(await avisos(pg) == [{"novo": "pronto", "tipo": "item"}], f"o pronto, com o tipo ({await avisos(pg)})")
            check(await pg.evaluate("() => avisos[0].origem === location.origin && avisos[0].doQuadro"), "o aviso vem do quadro, com a origem da página")
            so = await fr.evaluate(JANELA_SO)
            check(so["janela"] and so["titulo"] == "Novo item", f"a janela Novo item aberta ({so['titulo']})")
            check(not so["alto"] and not so["barra"] and not so["lado"] and not so["telaAtras"],
                  f"sem o alto, a barra de baixo, a barra lateral e a tela atrás ({so})")
            check(so["fundo"] == "rgba(0, 0, 0, 0)" and so["sombra"] == "none" and so["pagina"],
                  f"sem a sombra escura: o fundo da página é o do cartão ({so['fundo']}, {so['sombra']})")
            check(so["inteira"], "a janela ocupa a página toda")
            check(await fr.evaluate("() => document.getElementById('jnCorpo').contains(document.getElementById('addForm'))"),
                  "dentro, o Adicionar item de sempre (o campo, Onde comprar e o Adicionar)")
            check(await fr.evaluate("() => getComputedStyle(document.querySelector('#addForm button[type=submit]')).backgroundColor") == "rgb(26, 127, 55)",
                  "o Adicionar da janela é o verde (o botão que grava)")
            await pg.screenshot(path=os.path.join(SHOTS, "ec-novo-item.png"))
            with open(os.path.join(app.pasta, "share", "correria.json"), encoding="utf-8") as f:
                cj = json.load(f)
            check(cj.get("tela") == TOKEN, f"o endereço da tela (o X-Ingress-Path) no correria.json ({cj.get('tela')})")
            check([n["tipo"] for n in cj.get("novos", [])] == ["item", "reposicao"], f"os novos no correria.json ({cj.get('novos')})")
            await fr.fill("#novoItem", "Café torrado 500 g")
            await fr.click("#addForm button[type=submit]")
            await espera_aviso(pg, 2)
            check(await avisos(pg) == [{"novo": "pronto", "tipo": "item"}, {"novo": "salvo", "tipo": "item", "nome": "Café torrado 500 g"}],
                  f"o salvo, com o nome do item ({await avisos(pg)})")
            check("Café torrado 500 g" in [i["produto"] for i in config_salva(app)["lista"]], "o item está na lista do servidor")
            check(await fr.evaluate("() => document.getElementById('janela').hidden"), "depois do salvo, a janela fecha")

            # ----- 1.105.0 (o dono: "Cadê os adicionar e abrir outra? Tem um monte de lugar faltando"): o Adicionar e abrir
            # outro avisa o adicionado e deixa a janela aberta, limpa; o Adicionar depois fecha com o salvo do que faltava -----
            fr = await quadro(pg, "?novo=item&janela=1")
            bt = await fr.evaluate("""() => { const o = document.getElementById('addOutro'), a = document.querySelector('#addForm button[type=submit]'),
              ro = o.getBoundingClientRect(), ra = a.getBoundingClientRect();
              return [o.hidden, o.textContent.trim(), Math.round(ro.width) === Math.round(ra.width), Math.round(ro.top) === Math.round(ra.top), ro.left < ra.left]; }""")
            check(bt == [False, "Adicionar e abrir outro", True, True, True], f"o Adicionar e abrir outro à esquerda do Adicionar, do mesmo tamanho ({bt})")
            await fr.fill("#novoItem", "Feijão preto 1 kg")
            await fr.click("#addOutro")
            await espera_aviso(pg, 2)
            check((await avisos(pg))[1:] == [{"novo": "adicionado", "tipo": "item", "nome": "Feijão preto 1 kg"}], f"o adicionado, com o nome ({await avisos(pg)})")
            check(await fr.evaluate("() => !document.getElementById('janela').hidden && document.getElementById('novoItem').value === ''"),
                  "a janela fica aberta, com o campo limpo")
            check("Adicionado. Pode adicionar o próximo." in await fr.evaluate("() => document.getElementById('toast').textContent"), "o aviso do próximo")
            check("Feijão preto 1 kg" in [i["produto"] for i in config_salva(app)["lista"]], "o item no servidor")
            await fr.fill("#novoItem", "Lentilha 500 g")
            await fr.click("#addForm button[type=submit]")
            await espera_aviso(pg, 3)
            check((await avisos(pg))[2:] == [{"novo": "salvo", "tipo": "item", "nome": "Lentilha 500 g"}], f"o Adicionar depois: o salvo só do novo ({await avisos(pg)})")
            fr = await quadro(pg, "?novo=item&janela=1")
            await fr.fill("#novoItem", "Grão-de-bico 500 g")
            await fr.click("#addOutro")
            await espera_aviso(pg, 2)
            await fr.click("#jnX")
            await espera_aviso(pg, 3)
            check([a["novo"] for a in await avisos(pg)] == ["pronto", "adicionado", "fechou"], f"o outro e o X: o adicionado e o fechou ({await avisos(pg)})")

            # ----- a ordem fechar sem mudança: fecha e avisa -----
            fr = await quadro(pg, "?novo=item&janela=1")
            await pg.evaluate("() => manda({novo: 'outra coisa'})")
            await fr.evaluate("() => window.postMessage({novo: 'fechar'}, location.origin)")  # do próprio quadro: não vale
            await pg.wait_for_timeout(300)
            check(await fr.evaluate("() => !document.getElementById('janela').hidden"), "só a ordem fechar da página em volta fecha")
            await pg.evaluate("() => manda({novo: 'fechar'})")
            await espera_aviso(pg, 2)
            check((await avisos(pg))[1:] == [{"novo": "fechou", "tipo": "item"}], f"fechar sem mudança: o fechou ({await avisos(pg)})")

            # ----- a ordem fechar com mudança: a pergunta; de novo, fecha sem salvar -----
            fr = await quadro(pg, "?novo=item&janela=1")
            await fr.fill("#novoItem", "Pão de forma")
            await pg.evaluate("() => manda({novo: 'fechar'})")
            await espera(fr, "() => !document.getElementById('sairJn').hidden")
            check(len(await avisos(pg)) == 1, "com mudança: a pergunta Salvar as mudanças?, sem aviso ainda")
            await pg.screenshot(path=os.path.join(SHOTS, "ec-novo-pergunta.png"))
            await pg.evaluate("() => manda({novo: 'fechar'})")
            await espera_aviso(pg, 2)
            check((await avisos(pg))[1:] == [{"novo": "fechou", "tipo": "item"}], "com a pergunta aberta, fechar fecha sem salvar")
            check("Pão de forma" not in [i["produto"] for i in config_salva(app)["lista"]], "e nada foi salvo")

            # ----- o X, o Esc e o Descartar avisam o fechou; o Salvar da pergunta, o salvo -----
            fr = await quadro(pg, "?novo=item&janela=1")
            await fr.click("#jnX")
            await espera_aviso(pg, 2)
            check((await avisos(pg))[1:] == [{"novo": "fechou", "tipo": "item"}], "o X: fechou")
            fr = await quadro(pg, "?novo=item&janela=1")
            await fr.press("#novoItem", "Escape")
            await espera_aviso(pg, 2)
            check((await avisos(pg))[1:] == [{"novo": "fechou", "tipo": "item"}], "o Esc: fechou")
            fr = await quadro(pg, "?novo=item&janela=1")
            await fr.fill("#novoItem", "Detergente")
            await fr.click("#jnX")
            await fr.click("#sairDescartar")
            await espera_aviso(pg, 2)
            check((await avisos(pg))[1:] == [{"novo": "fechou", "tipo": "item"}], "o Descartar da pergunta: fechou")
            fr = await quadro(pg, "?novo=item&janela=1")
            await fr.fill("#novoItem", "Arroz 5 kg")
            await pg.evaluate("() => manda({novo: 'fechar'})")
            await fr.click("#sairSalvar")
            await espera_aviso(pg, 2)
            check((await avisos(pg))[1:] == [{"novo": "salvo", "tipo": "item", "nome": "Arroz 5 kg"}], f"o Salvar da pergunta: salvo ({await avisos(pg)})")

            # ----- os quadrinhos abrem e fecham pelos botões deles; o Histórico põe na lista e salva -----
            fr = await quadro(pg, "?novo=item&janela=1")
            await fr.click("#codBtn")
            check(await fr.evaluate("() => !document.getElementById('codBox').hidden"), "o Código de barras abre dentro da janela")
            await fr.click("#codBtn")
            check(await fr.evaluate("() => document.getElementById('codBox').hidden"), "e fecha pelo botão dele")
            await fr.click("#histBtn")
            await fr.click(".hist-add[data-hist]")
            await espera_aviso(pg, 2)
            check((await avisos(pg))[1:] == [{"novo": "salvo", "tipo": "item", "nome": "Sabonete de erva-doce"}], f"o Histórico: salvo ({await avisos(pg)})")
            check("Sabonete de erva-doce" in [i["produto"] for i in config_salva(app)["lista"]], "o item do histórico voltou para a lista")

            # ----- a Nova reposição -----
            fr = await quadro(pg, "?novo=reposicao&janela=1")
            check(await avisos(pg) == [{"novo": "pronto", "tipo": "reposicao"}], "a reposição: o pronto")
            so = await fr.evaluate(JANELA_SO)
            check(so["janela"] and so["titulo"] == "Nova reposição" and not so["alto"] and not so["barra"], f"só a janela Nova reposição ({so['titulo']})")
            await fr.click("#jnX")  # 1.87.2: sem o Cancelar
            await espera_aviso(pg, 2)
            check((await avisos(pg))[1:] == [{"novo": "fechou", "tipo": "reposicao"}], "o X sem mudança: fechou")
            fr = await quadro(pg, "?novo=reposicao&janela=1")
            await fr.fill("#repNome", "Filtro de água")
            await fr.fill("#repCada", "6")
            await fr.click("#repSalvar")
            await espera_aviso(pg, 2)
            check((await avisos(pg))[1:] == [{"novo": "salvo", "tipo": "reposicao", "nome": "Filtro de água"}], f"a reposição: salvo ({await avisos(pg)})")
            rep = [(r["nome"], r["cada"], r["unidade"]) for r in config_salva(app).get("reposicao", [])]
            check(("Filtro de água", 6, "dia") in rep, f"a reposição no servidor ({rep})")
            # 1.105.0: o Adicionar e abrir outro da Nova reposição, com o A cada de antes
            fr = await quadro(pg, "?novo=reposicao&janela=1")
            await fr.fill("#repNome", "Vela do filtro")
            await fr.fill("#repCada", "9")
            await fr.click("#repOutro")
            await espera_aviso(pg, 2)
            check((await avisos(pg))[1:] == [{"novo": "adicionado", "tipo": "reposicao", "nome": "Vela do filtro"}], f"a reposição: o adicionado ({await avisos(pg)})")
            check(await fr.evaluate("() => [!document.getElementById('janela').hidden, document.getElementById('repNome').value, document.getElementById('repCada').value]") == [True, "", "9"],
                  "a janela fica aberta, sem o nome e com o A cada de antes")
            await fr.click("#jnX")
            await espera_aviso(pg, 3)
            check((await avisos(pg))[2:] == [{"novo": "fechou", "tipo": "reposicao"}], f"o X depois, sem mudança: fecha sem perguntar ({await avisos(pg)})")

            # ----- 1.153.9: sem conexão na hora de salvar, a janela fica com o que a pessoa escreveu e diz o que houve; antes, ela
            # fechava calada e o item se perdia, e o Adicionar e abrir outro deixava a janela em branco depois do X -----
            VE = "(c) => [!document.getElementById('janela').hidden, document.querySelector(c).value, document.getElementById('toast').textContent]"
            SEM = "Sem conexão com o Home Assistant. Tente de novo."
            nomes = lambda onde: [i.get("produto") or i.get("nome") for i in config_salva(app)[onde]]  # noqa: E731
            for tipo, onde, campo, bt, outro in (("item", "lista", "#novoItem", "#addForm button[type=submit]", "#addOutro"), ("reposicao", "reposicao", "#repNome", "#repSalvar", "#repOutro")):
                fr = await quadro(pg, f"?novo={tipo}&janela=1")
                await fr.fill(campo, "Aveia 1 kg")
                rede["como"] = "caiu"
                for cada in (bt, outro):
                    await fr.evaluate("() => { document.getElementById('toast').textContent = ''; }")
                    await fr.click(cada)
                    await espera(fr, "() => document.getElementById('toast').textContent !== ''")
                    await pg.wait_for_timeout(300)
                    viu = await fr.evaluate(VE, campo)
                    check(viu == [True, "Aveia 1 kg", SEM] and len(await avisos(pg)) == 1, f"{tipo}, {cada} sem conexão: a janela fica, com o texto e o aviso ({viu}, {await avisos(pg)})")
                rede["como"] = ""
                await fr.click(bt)
                await espera_aviso(pg, 2)
                check((await avisos(pg))[1:] == [{"novo": "salvo", "tipo": tipo, "nome": "Aveia 1 kg"}], f"{tipo}: a conexão volta, e o mesmo toque salva ({await avisos(pg)})")
                check(nomes(onde).count("Aveia 1 kg") == 1, f"{tipo}: uma vez só no servidor ({nomes(onde)})")

                fr = await quadro(pg, f"?novo={tipo}&janela=1")
                await fr.fill(campo, "Granola 1 kg")
                rede["como"] = "caiu"
                await fr.click(outro)
                await espera(fr, f"() => document.getElementById('toast').textContent === '{SEM}'")
                rede["como"] = ""
                await fr.click("#jnX")
                await fr.click("#sairDescartar")
                await espera_aviso(pg, 2)
                check((await avisos(pg))[1:] == [{"novo": "fechou", "tipo": tipo}], f"{tipo}: o X e o Descartar fecham ({await avisos(pg)})")
                check("Granola 1 kg" not in nomes(onde), f"{tipo}: o descartado não entra ({nomes(onde)})")

            # fechada com a gravação sem resposta: em 3 s, o fechou com o erro (o CorrerIA avisa); e o segundo toque não grava outra vez
            fr = await quadro(pg, "?novo=item&janela=1")
            await fr.fill("#novoItem", "Granola 1 kg")
            rede.update(como="lenta", gravou=0)
            for _ in range(2):
                await fr.evaluate("() => document.querySelector('#addForm button[type=submit]').click()")
                await pg.wait_for_timeout(200)
            check(rede["gravou"] == 1, f"gravando, o segundo toque não vale ({rede})")
            await fr.click("#jnX")
            await fr.click("#sairDescartar")
            await espera_aviso(pg, 2)
            check((await avisos(pg))[1:] == [{"novo": "fechou", "tipo": "item", "erro": "salvar"}], f"sem resposta: o fechou com o erro salvar ({await avisos(pg)})")
            rede["como"] = ""

            # ----- um tipo que o app não tem -----
            await quadro(pg, "?novo=carro&janela=1")
            await pg.wait_for_timeout(200)
            check(await avisos(pg) == [{"novo": "fechou", "tipo": "carro", "erro": "tipo"}], f"um tipo que não há: fechou com o erro ({await avisos(pg)})")

            # ----- nenhuma entrada no histórico em todo o caminho -----
            check(await pg.evaluate("history.length") == hist0, f"nenhuma entrada no histórico ({hist0} → {await pg.evaluate('history.length')})")
            check(len(cabecalhos) > 0, "os pedidos do quadro passam pelo ingress de mentira")

            # ----- /novo/<tipo> (sem o endereço da tela): o app de sempre, com o cadastro aberto -----
            await pg.evaluate("() => abre('')")
            await pg.wait_for_timeout(300)
            fr = next(f for f in pg.frames if f.parent_frame and not f.is_detached())
            await espera(fr, "() => document.getElementById('hello').textContent.indexOf('Econom') >= 0")
            await pg.evaluate("() => manda({type: 'home-assistant/properties', route: {path: '/novo/reposicao'}})")
            await espera(fr, "() => !document.getElementById('janela').hidden")
            n = await fr.evaluate("""() => ({titulo: document.getElementById('jnTitTxt').textContent, tela: !document.getElementById('mp-reposicao').hidden,
              alto: getComputedStyle(document.querySelector('header.cab')).display !== 'none', hist: !!(history.state && history.state.janela)})""")
            check(n == {"titulo": "Nova reposição", "tela": True, "alto": True, "hist": True},
                  f"/novo/reposicao: Mais › Reposição com a Nova reposição aberta, com a entrada no histórico ({n})")
            await fr.click("#jnX")
            await pg.evaluate("() => manda({type: 'home-assistant/properties', route: {path: '/novo/item'}})")
            await espera(fr, "() => !document.getElementById('v-lista').hidden && !document.getElementById('janela').hidden")
            await fr.wait_for_timeout(300)
            n = await fr.evaluate("""() => ({janela: !document.getElementById('janela').hidden, titulo: document.getElementById('jnTitTxt').textContent,
              campo: !!document.getElementById('novoItem').offsetParent, hist: !!(history.state && history.state.janela)})""")
            check(n == {"janela": True, "titulo": "Novo item", "campo": True, "hist": True}, f"/novo/item (1.108.0): o Agora, com a janela Novo item aberta ({n})")
            await fr.click("#jnX")
            # 1.101.0: o toque no aviso das lojas novas e dos benefícios abre Mais › Lojas
            await pg.evaluate("() => manda({type: 'home-assistant/properties', route: {path: '/mais/lojas'}})")
            await espera(fr, "() => !document.getElementById('mp-lojas').hidden")
            check(await fr.text_content("#screenTitle") == "Lojas", "/mais/lojas: Mais › Lojas")
            check(await avisos(pg) == [], "fora do modo janela, nenhum aviso do Adicionar")

            # ----- aberto sozinho (sem a página em volta): a janela, sem erro -----
            await pg.goto(app.url + "?novo=item&janela=1")
            await espera(pg, "() => !document.getElementById('janela').hidden")
            check(await pg.evaluate("() => document.getElementById('jnTitTxt').textContent") == "Novo item", "aberto sozinho: a janela Novo item")
            erros = [e for e in pg.erros if "ERR_FAILED" not in e]  # a conexão que caiu, de propósito
            check(erros == [], f"sem erros na página ({erros})")
            await b.close()
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
