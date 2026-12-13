# O que a IA leu, os backups e as versões, com a API de mentira (o api_falsa.py: a página do add-on servida pelo próprio
# Chromium, sem servidor nem porta): a mensagem colada, o encarte e os cupons do app voltam lidos (ou com o erro da
# leitura), o Encontrar lojas acompanha o teste e oferece o Buscar, e as janelas Backups e Versões anteriores restauram
# (ou dizem por que não). O ec_ler_ia confere a leitura com o servidor de verdade (no Windows, ele cai no microfone).
import asyncio

from playwright.async_api import async_playwright

from api_falsa import abrir_addon, em_ordem
from base_e2e import abrir_mais, check, espera, fecha_janela, novo_item, png_codigo, resumo

FOTO = {"name": "foto.png", "mimeType": "image/png", "buffer": png_codigo("7891000100103", modulo=2, fundo=(300, 220))}
LENDO = (200, {"status": "lendo"})


async def texto(pg, sel):
    return (await pg.text_content(sel) or "").strip()


async def main():
    async with async_playwright() as p:
        b, pg, api = await abrir_addon(p, "vazio")

        # ----- a mensagem colada: lendo, depois os itens; outra vez, o erro da IA -----
        api.respostas["POST api/ler-lista"] = (200, {"id": "L1"})
        api.respostas["GET api/ler-lista"] = em_ordem(LENDO, (200, {"status": "pronto", "itens": [{"produto": "Leite integral", "quantidade": "2"}, {"produto": "Pão de forma"}]}),
                                                      (200, {"status": "erro", "erro": "A IA não entendeu a mensagem."}))
        await novo_item(pg)
        await pg.click("#textoBtn")
        await pg.fill("#fotoTxt", "2 leites integrais e pão de forma")
        await pg.click("#fotoLer")
        check(await texto(pg, "#fotoMsg") == "A IA está lendo…", "a mensagem vai para a IA")
        await espera(pg, "() => document.querySelectorAll('#fotoItens li').length === 2", 12000)
        nomes = await pg.locator("#fotoItens textarea").evaluate_all("(ts) => ts.map((t) => t.value)")
        check(nomes == ["Leite integral", "Pão de forma"] and (await texto(pg, "#fotoMsg")).startswith("Achei 2 itens."), f"a IA leu os itens ({nomes})")
        await pg.click("#fotoLer")
        await espera(pg, "() => document.getElementById('fotoMsg').textContent === 'A IA não entendeu a mensagem.'", 12000)
        check(await pg.locator("#fotoLer").is_enabled(), "o erro da leitura aparece, e dá para tentar de novo")
        await pg.click("#textoBtn")  # 1.109.0: o quadrinho fecha a caixa (sem o Fechar)
        check(await pg.locator("#fotoBox").is_hidden(), "o Colar mensagem fecha no mesmo quadrinho")
        await fecha_janela(pg)

        # ----- o encarte: as ofertas lidas e os itens que ganharam preço; depois, nenhuma oferta legível -----
        api.respostas["POST api/ler-encarte"] = (200, {"id": "E1"})
        api.respostas["GET api/ler-lista"] = em_ordem(LENDO, (200, {"status": "pronto", "ofertas": 3, "loja": "Koch", "precos": ["Leite integral"]}),
                                                      (200, {"status": "pronto", "ofertas": 0, "loja": "Koch", "precos": []}))
        await pg.click('.tabbar [data-view="ofertas"]')
        await pg.set_input_files("#encArq", FOTO)
        await espera(pg, "() => document.querySelectorAll('#encPrev img').length === 1")
        await pg.fill("#encLoja", "Koch")
        await pg.click("#encLer")
        check((await texto(pg, "#encMsg")).startswith("A IA está lendo a foto do encarte"), "o encarte vai para a IA")
        await espera(pg, "() => document.getElementById('encMsg').textContent.startsWith('Li ')", 12000)
        check(await texto(pg, "#encMsg") == "Li 3 ofertas do Koch. 1 item da sua lista ganhou preço: Leite integral.", f"as ofertas lidas ({await texto(pg, '#encMsg')})")
        check(await pg.locator("#encPrev img").count() == 0, "a foto sai depois de lida")
        await pg.set_input_files("#encArq", FOTO)
        await espera(pg, "() => document.querySelectorAll('#encPrev img').length === 1")
        await pg.click("#encLer")
        await espera(pg, "() => document.getElementById('encMsg').textContent === 'Não achei ofertas legíveis do Koch.'", 12000)
        check(True, "sem ofertas legíveis, ele diz")

        # ----- os cupons do app: lidos; depois, o erro -----
        api.respostas["GET api/ler-lista"] = em_ordem(LENDO, (200, {"status": "pronto", "cupons": [{"loja": "Panvel", "beneficio": "10% em vitaminas", "codigo": "VITA10", "valido_ate": "2026-12-20"}]}),
                                                      (200, {"status": "erro", "erro": "Não achei cupons nesse print."}))
        await abrir_mais(pg, "lojas")
        await pg.set_input_files("#cupArq", FOTO)
        await espera(pg, "() => document.querySelectorAll('#cupPrev img').length === 1")
        await pg.click("#cupLer")
        await espera(pg, "() => document.querySelectorAll('#cupItens li').length === 1", 12000)
        li = await texto(pg, "#cupItens li")
        check("VITA10" in li and "Até 20/12" in li, f"o cupom lido, com o código e a validade ({li})")
        await pg.click("#cupLer")
        await espera(pg, "() => document.getElementById('cupMsg').textContent === 'Não achei cupons nesse print.'", 12000)
        check(True, "o erro da leitura dos cupons aparece")

        # ----- o Encontrar lojas: acompanha o teste e oferece o Buscar -----
        api.respostas["POST api/lojas-mapa/atualizar"] = (200, {"ok": True, "msg": "Achei 12 lojas."})
        api.respostas["GET api/lojas-mapa/teste"] = em_ordem((200, {"rodando": True, "etapa": "testes", "loja": "Koch", "atual": 1, "total": 3}),
                                                            (200, {"rodando": True, "etapa": "clubes", "loja": "Panvel"}),
                                                            (200, {"rodando": False, "resumo": "9 com preço."}))
        await abrir_mais(pg, "casa")
        await pg.click("#acharLojas")
        await espera(pg, "() => document.getElementById('ondeMsg').textContent.includes('Testando o preço de cada loja: Koch (1 de 3)')", 12000)
        check(True, "o andamento do teste, loja por loja")
        await espera(pg, "() => document.getElementById('ondeMsg').textContent.includes('Procurando os benefícios do clube: Panvel')", 12000)
        await espera(pg, "() => !!document.querySelector('#ondeMsg [data-buscar-ja]')", 12000)
        check((await texto(pg, "#ondeMsg")).startswith("Achei 12 lojas. 9 com preço."), f"o resumo no fim ({await texto(pg, '#ondeMsg')})")
        antes = len([c for m, c in api.pedidos if m == "POST" and c == "api/buscar"])
        await pg.click("#ondeMsg [data-buscar-ja]")
        await pg.wait_for_timeout(500)
        check(len([c for m, c in api.pedidos if m == "POST" and c == "api/buscar"]) == antes + 1, "o Buscar já da mensagem começa a busca")

        # ----- os Backups e as Versões anteriores -----
        api.respostas["GET api/backups"] = (200, {"disponivel": True, "backups": [{"nome": "economia-2026-11-30.zip", "quando": "2026-11-30T10:00:00-03:00", "tamanho": 20480}]})
        api.respostas["POST api/backup/restaurar"] = (500, {"erro": "O backup está corrompido."})
        await abrir_mais(pg, "dados")
        await pg.click("#bkVer")
        await espera(pg, "() => !!document.querySelector('#bkLista li')")
        li = await texto(pg, "#bkLista li")
        check("30/11/2026 às 10:00" in li and "20 KB · economia-2026-11-30.zip" in li, f"o backup na janela ({li})")
        await pg.click("#bkLista [data-bk]")
        check("Voltar para este backup?" in await texto(pg, "#bkLista li"), "Restaurar pergunta antes")
        await pg.click("#bkLista [data-bk-nao]")
        check(await pg.locator("#bkLista [data-bk-sim]").count() == 0, "o Cancelar volta à linha")
        await pg.click("#bkLista [data-bk]")
        await pg.click("#bkLista [data-bk-sim]")
        await espera(pg, "() => document.getElementById('jnCorpo').textContent.includes('O backup está corrompido.')")
        check(True, "o backup que não restaura diz por quê")
        await pg.click("#jnX")
        cfg = dict(api.estado["config"], lista=[{"produto": "Arroz agulhinha"}])
        api.respostas["GET api/versoes"] = (200, {"versoes": [{"nome": "v1", "quando": "2026-12-01T09:30:00-03:00", "motivo": "automática", "itens": 1, "cep": "01001000"}]})
        api.respostas["POST api/versoes/restaurar"] = (200, {"config": cfg})
        await pg.click("#verBtn")
        await espera(pg, "() => !!document.querySelector('#verLista li')")
        check("automática · 1 item · CEP 01001000" in await texto(pg, "#verLista li"), "a versão na janela, com o porquê, os itens e o CEP")
        await pg.click("#verLista [data-ver]")
        await pg.click("#verLista [data-ver-nao]")
        await pg.click("#verLista [data-ver]")
        await pg.click("#verLista [data-ver-sim]")
        await espera(pg, "() => document.getElementById('janela').hidden")
        check(await pg.evaluate("() => !document.getElementById('toast').hidden && document.getElementById('toast').textContent") == "Versão restaurada", "Versão restaurada")
        await pg.click('.tabbar [data-view="lista"]')
        check("Arroz agulhinha" in await texto(pg, "#wish"), "a lista volta como era na versão")
        check(pg.erros == [], f"sem erros na página ({pg.erros})")
        await b.close()
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
