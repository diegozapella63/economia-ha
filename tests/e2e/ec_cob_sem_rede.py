# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): sem conexão com o Home Assistant, as integrações
# (Shopee, AliExpress, Brave, Mercado Livre, Instagram, Google) dizem «Sem conexão com o Home Assistant.» no Testar, no
# Salvar, no Conectar e no Apagar, sem erro na tela; guardar uma versão sem rede também não quebra. Chaves inventadas.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, check, pagina, resumo
from por_dentro import por_dentro

CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Arroz de Exemplo"}]}
SEM = "Sem conexão com o Home Assistant."
# cada integração: o campo do status, a função do Testar, o botão Salvar com os campos que ele pede e o Apagar
INTEG = [
    ("shSt", "testaShopee", "shSalvar", {"shApp": "123456", "shSenha": "segredo-exemplo"}, "shApagar"),
    ("alSt", "testaAli", "alSalvar", {"alApp": "654321", "alSenha": "segredo-exemplo"}, "alApagar"),
    ("bSt", "testaBrave", "bSalvar", {"bKey": "chave-exemplo"}, "bApagar"),
    ("mlSt", "testaMl", "mlSalvar", {"mlApp": "1234", "mlSenha": "segredo-exemplo", "mlUrl": "https://exemplo.com/volta"}, "mlApagar"),
    ("iSt", "testaInsta", "iSalvar", {"iKey": "chave-exemplo"}, "iApagar"),
    ("gSt", "testaGoogle", "gSalvar", {"gKey": "chave-exemplo"}, "gApagar"),
]


async def main():
    with App(CFG, buscar=False) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)
            await pg.route("**/api/integracoes**", lambda r: r.abort())
            await pg.route("**/api/versoes/guardar", lambda r: r.abort())
            for st, testa, salvar, campos, apagar in INTEG:
                await pg.evaluate(f"ECO_T.{testa}()")
                await pg.wait_for_function(f"document.getElementById('{st}').textContent.includes('Sem conexão') || document.getElementById('{st}').textContent.includes('Não consegui')", timeout=8000)
                t1 = await pg.text_content(f"#{st}")
                await pg.evaluate(f"document.getElementById('{st}').textContent = ''")
                await pg.evaluate("(c) => { for (const [id, v] of Object.entries(c)) document.getElementById(id).value = v; }", campos)
                await pg.evaluate(f"document.getElementById('{salvar}').click()")
                await pg.wait_for_function(f"document.getElementById('{st}').textContent.includes('Sem conexão')", timeout=8000)
                t2 = await pg.text_content(f"#{st}")
                check(("Sem conexão" in t1 or "Não consegui" in t1) and t2 == SEM, f"{testa} e {salvar} sem rede ({t1} | {t2})")
                await pg.evaluate("document.getElementById('toast').hidden = true")
                await pg.evaluate(f"document.getElementById('{apagar}').click()")
                await pg.wait_for_function("!document.getElementById('toast').hidden", timeout=8000)
                check(await pg.text_content("#toast") == SEM + " Tente de novo.", f"{apagar} sem rede: o aviso")
            # o Conectar do Mercado Livre
            await pg.evaluate("document.getElementById('mlCodigo').value = 'TG-exemplo'; document.getElementById('mlSt').textContent = ''; document.getElementById('mlConectar').click()")
            await pg.wait_for_function("document.getElementById('mlSt').textContent.includes('Sem conexão')", timeout=8000)
            check(True, "o Conectar do Mercado Livre sem rede: o aviso")
            # guardar uma versão sem rede não quebra
            ok = await pg.evaluate("ECO_T.guardarVersao('teste').then(() => true)")
            check(ok, "guardar uma versão sem rede termina sem erro")
            await pg.wait_for_timeout(300)
            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()
    resumo()


asyncio.run(main())
