# Quando o Home Assistant falha: a página do add-on com uma API de mentira (o api_falsa.py, servida pelo próprio
# Chromium: nenhum servidor nem porta), primeiro sem conexão (cada pedido cai) e depois com a resposta de erro (500 com o
# motivo). Cada botão diz o que aconteceu, em português, e a página não quebra. 1.79.1: sem conexão, nada de
# «Failed to fetch» (o erro do navegador, em inglês) na tela. 1.144.0: nem de «Unexpected token», que aparecia quando o Home
# Assistant respondia uma página de erro no lugar da resposta. Com o app reiniciando (502) e com a sessão acabada (401), a
# frase é outra, a dos 8 apps: esperar um pouco, ou recarregar a página.
import asyncio

from playwright.async_api import async_playwright

from api_falsa import abrir_addon
from base_e2e import abre_acoes, abrir_fontes, abrir_mais, check, fecha_janela, novo_item, png_codigo, resumo

FRASES = {"cai": ("Sem conexão com o Home Assistant.", "Tente de novo."), "pagina": ("O EconomIA não respondeu.", "Espere um pouco e tente de novo."),
          "sessao": ("A sessão do Home Assistant expirou. Recarregue a página.", "")}
RECUSA = "O Home Assistant de teste recusou."
FOTO = {"name": "foto.png", "mimeType": "image/png", "buffer": png_codigo("7891000100103", modulo=2, fundo=(300, 220))}
CHAVES = {"shopee": {"app_id": "123", "tem_senha": True}, "aliexpress": {"app_key": "9", "tem_senha": True}, "google": {"tem_chave": True},
          "brave": {"tem_chave": True}, "instagram": {"tem_chave": True}, "ml": {"app_id": "5", "tem_senha": True}}
INGLES = ("Failed to fetch", "NetworkError", "Load failed", "undefined", "[object", "Unexpected", "JSON", "Bad Gateway")


async def main():
    async with async_playwright() as p:
        for modo in ("cai", "pagina", "sessao", "erro"):
            CURTA = FRASES.get(modo, ("", ""))[0]
            SEM = " ".join(FRASES.get(modo, ("", ""))).strip()
            aviso = RECUSA if modo == "erro" else SEM
            b, pg, api = await abrir_addon(p, modo, abertos=True)
            api.respostas["api/integracoes"] = (200, CHAVES)
            vistos = []

            async def ve(nome, acao, onde, esperado, contem=True):
                """Faz a ação e espera o texto em onde (um seletor, ou #toast)."""
                await pg.evaluate("() => { const t = document.getElementById('toast'); t.hidden = true; t.textContent = ''; }")
                await acao()
                js = "([s, t, c]) => { const e = document.querySelector(s); if (!e || (s === '#toast' && e.hidden)) return false; const x = e.textContent.trim(); return c ? x.includes(t) : x === t; }"
                try:
                    await pg.wait_for_function(js, arg=[onde, esperado, contem], timeout=8000)
                    ok = True
                except Exception:  # noqa: BLE001 (o check diz o que apareceu)
                    ok = False
                txt = (await pg.evaluate("(s) => { const e = document.querySelector(s); return e ? e.textContent.trim() : ''; }", onde))[:110]
                vistos.append(txt)
                check(ok, f"{modo}: {nome} → «{esperado}» ({txt})")

            def clica(sel):
                return lambda: pg.click(sel)

            # ----- o Agora -----
            await ve("Buscar", clica("#buscar"), "#buscaMsg", aviso if modo == "erro" else SEM)
            await pg.click('.tabbar [data-view="lista"]')
            # 1.109.0: o erro da busca de um item fica no card dele
            await ve("Buscar de novo um item", clica("#wish [data-buscapreco] >> nth=0"), "#wish .i-erro", aviso if modo == "erro" else SEM)

            async def colar():
                await novo_item(pg)
                await pg.click("#textoBtn")
                await pg.fill("#fotoTxt", "leite e pão de forma")
                await pg.click("#fotoLer")
            await ve("Colar mensagem e Digitalizar", colar, "#fotoMsg", aviso)
            await pg.click("#textoBtn")  # 1.109.0: o quadrinho fecha a caixa (sem o Fechar)

            async def codigo():
                await novo_item(pg)
                await pg.click("#codBtn")
                await pg.fill("#codNum", "7891000100103")
                await pg.click("#codProcura")
            await ve("o código de barras", codigo, "#codMsg", CURTA if modo != "erro" else "Não achei esse código.")

            await fecha_janela(pg)

            async def conversa():
                await pg.click('.cab-topo [data-acao="chat"]')
                await pg.fill("#chatTxt", "O que está acabando?")
                await pg.click("#chatEnv")
            await ve("a Conversa", conversa, ".cm.erro", aviso)
            check(await pg.locator(".cm.erro button").count() == 1, f"{modo}: a Conversa oferece o Tentar de novo")
            await pg.click("#chatFechar")
            await pg.wait_for_timeout(300)

            # ----- as Ofertas -----
            await pg.click('.tabbar [data-view="ofertas"]')
            await abre_acoes(pg.locator("#deals"))
            await ve("Comparar preço", clica('#deals [data-act="comparar"] >> nth=0'), "#buscaMsg", aviso if modo == "erro" else SEM)

            async def encarte():
                await pg.set_input_files("#encArq", FOTO)
                await pg.wait_for_function("() => document.querySelectorAll('#encPrev img').length === 1")
                await pg.fill("#encLoja", "Koch")
                await pg.click("#encLer")
            await ve("o encarte", encarte, "#encMsg", aviso)
            await pg.click("#encFechar")

            # ----- Configurações › Casa e Lojas -----
            await abrir_mais(pg, "casa")
            await ve("Encontrar lojas", clica("#acharLojas"), "#ondeMsg", SEM if modo != "erro" else "Sem resposta.")
            # 1.98.0: os postos são a tela Mais › Combustíveis. 1.144.0: sem resposta, a tela diz o que houve, com o Tentar de novo
            await abrir_mais(pg, "combustivel")
            await ve("os postos de combustível", clica('#combCorpo [data-tenta="comb"]'), "#combCorpo .hint", CURTA if modo != "erro" else "Não consegui abrir agora.")
            await abrir_mais(pg, "lojas")
            await abre_acoes(pg.locator("#lojasCats"))
            await ve("Testar agora uma loja", clica("[data-testar] >> nth=0"), "#toast", CURTA if modo != "erro" else "Não consegui testar agora. Tente de novo.")
            await ve("os Benefícios de uma loja", clica("[data-clube-ben] >> nth=0"), "#toast", SEM if modo != "erro" else aviso)

            async def cupons():
                await pg.set_input_files("#cupArq", FOTO)
                await pg.wait_for_function("() => document.querySelectorAll('#cupPrev img').length === 1")
                await pg.click("#cupLer")
            await ve("os cupons do app", cupons, "#cupMsg", aviso)

            # ----- Configurações -----
            await abrir_mais(pg, "integracoes")
            await abrir_fontes(pg)
            for k, nome in (("sh", "Shopee"), ("al", "AliExpress"), ("sp", "SerpApi"), ("g", "Google"), ("b", "Brave"), ("ml", "Mercado Livre"), ("i", "Instagram")):
                await ve(f"Testar o {nome}", clica(f"#{k}Testar"), f"#{k}St", CURTA if modo != "erro" else "Sem resposta.")

            async def shopee():
                await pg.fill("#shApp", "123")
                await pg.fill("#shSenha", "senha-de-teste")
                await pg.click("#shSalvar")
            await ve("Salvar e testar a Shopee", shopee, "#shSt", CURTA if modo != "erro" else "Sem resposta.")

            async def memoria():
                await pg.fill("#memTexto", "Ana prefere café sem açúcar")
                await pg.click("#memSalvar")
            await ve("Adicionar na memória", memoria, "#toast", SEM if modo != "erro" else aviso)
            if modo != "erro":
                await ve("Verificar de novo a IA", clica("#iaTestar"), "#iaBuscaSt", SEM)
                await ve("Verificar de novo o Falar", clica("#vozTestar"), "#vozSt", SEM)
            await abrir_mais(pg, "dados")
            await ve("Criar backup", clica("#bkCriar"), "#bkMsg", aviso)
            # 1.152.0: o erro do app também é um erro (a janela dizia que não havia nenhum), com o Tentar de novo embaixo
            FORA = CURTA if modo != "erro" else "Não consegui abrir agora."
            for nome, botao, qual, chave, nada in (("Ver versões", "#verBtn", "versoes", "api/versoes", "Nenhuma versão anterior."),
                                                   ("Ver backups", "#bkVer", "backups", "api/backups", "Nenhum backup. Toque em Criar backup.")):
                await ve(nome, clica(botao), "#jnCorpo", FORA + "Tentar de novo", contem=False)
                de_novo = f'#jnCorpo [data-tenta="{qual}"]'
                await pg.click(de_novo)
                await pg.wait_for_timeout(150)
                await ve(f"{nome}, o Tentar de novo sem resposta", lambda: pg.wait_for_selector(de_novo), "#jnCorpo", FORA + "Tentar de novo", contem=False)
                vao = await pg.evaluate("(s) => { const b = document.querySelector(s).getBoundingClientRect(), t = document.querySelector('#jnCorpo .hint').getBoundingClientRect(); return Math.round(b.top - t.bottom); }", de_novo)
                check(vao == 18, f"{modo}: {nome}, 18 px entre o aviso e o botão ({vao})")
                api.respostas[chave] = (200, {"disponivel": True, "backups": [], "versoes": []})
                await ve(f"{nome}, o Tentar de novo com resposta", clica(de_novo), "#jnCorpo", nada)
                del api.respostas[chave]
                await pg.click("#jnX")
                await ve(f"{nome}, de novo sem resposta", clica(botao), "#jnCorpo", FORA + "Tentar de novo", contem=False)
                await pg.click("#jnX")

            async def zerar():
                await pg.click("#zeroBtn")
                await pg.click("#zeroSim")
            await ve("Apagar tudo", zerar, "#zeroMsg", aviso)
            check(await pg.locator("#zeroBtn").is_visible(), f"{modo}: o Apagar tudo volta, e nada foi apagado")
            await abrir_mais(pg, "aparencia")
            await ve("a cor do app", clica('#mp-aparencia [data-v="azul"]'), "#toast", SEM if modo != "erro" else "Cor do app: Azul")

            ingles = [v for v in vistos if any(x in v for x in INGLES)]
            check(ingles == [], f"{modo}: nenhum aviso em inglês ou quebrado na tela ({ingles})")
            check(pg.erros == [], f"{modo}: sem erros na página ({pg.erros})")
            await b.close()
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
