# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): a página dentro do painel do Home Assistant (um
# iframe, como o painel abre o app): os caminhos que chegam pela mensagem home-assistant/properties (/agora, /roteiro,
# /ofertas/<aba>, com o nome mal codificado, /novo/item, /novo/reposicao, um caminho que não existe, o mesmo caminho de
# novo, a mensagem de outra janela, sem dados e de outro tipo); e a janela da família aberta por cima de outra (o
# aoFechar da de baixo), sem o ícone e com a entrada do histórico já posta. Tudo inventado.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8)]), categoria("farmacias", [("farm-ana", "Farmácia da Ana", 1.2)])],
    "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"], "lista": [{"produto": "Arroz de Exemplo"}]}


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)

            # -- a janela da família por cima de outra, sem ícone, com a entrada já posta
            r = await pg.evaluate("""() => { const T = ECO_T; let fechou = 0;
              T.abreJanela('Primeira', 'mp-dados', '<p>um</p>'); T.JN.aoFechar = () => { fechou++; };
              T.abreJanela('Segunda', 'nao-existe', '<p>dois</p>');
              const r = [fechou, document.getElementById('jnIc').innerHTML, document.getElementById('jnTitTxt').textContent, history.state && history.state.janela];
              T.fechaJanela(); return r; }""")
            check(r == [1, "", "Segunda", True], f"a janela por cima de outra ({r})")

            # -- a página no iframe do painel
            await pg.evaluate("""(u) => new Promise((ok) => { const f = document.createElement('iframe'); f.id = 'painelHA'; f.style.cssText = 'width:390px;height:700px';
              f.onload = ok; f.src = u; document.body.appendChild(f); })""", app.url)
            fr = next(f for f in pg.frames if f != pg.main_frame)
            await fr.wait_for_function("() => !!document.querySelector('.tabbar') && !!document.querySelector('#screenTitle').textContent", timeout=15000)
            await pg.wait_for_timeout(800)

            async def manda(msg, ms=300):
                await pg.evaluate("(m) => document.getElementById('painelHA').contentWindow.postMessage(m, '*')", msg)
                await pg.wait_for_timeout(ms)
                return await fr.evaluate("() => document.getElementById('screenTitle').textContent.trim()")

            def rota(pth):
                return {"type": "home-assistant/properties", "route": {"path": pth}}
            r = [await manda(rota("/roteiro/")), await manda(rota("/agora")), await manda(rota("/ofertas")), await manda(rota("/mais"))]
            check(r == ["Roteiro", "Agora", "Ofertas", "Mais"], f"as telas pelo caminho ({r})")
            await manda(rota("/agora"))
            r = [await manda(rota("/ofertas/farmacias"))]
            r.append(await fr.evaluate("() => (document.querySelector('#tabs [aria-selected=\"true\"]') || {}).textContent || ''"))
            r.append(await manda(rota("/ofertas/%E0%A4%A")))
            check(r[0] == "Ofertas" and r[2] == "Ofertas", f"a aba das ofertas pelo caminho, também mal codificado ({r})")
            await manda(rota("/agora"))
            r = [await manda(rota("/agora")), await manda(rota("/nao-existe")), await manda({"type": "outra"}), await manda(None), await manda({"type": "home-assistant/properties"})]
            check(r == ["Agora"] * 5, f"o mesmo caminho, um que não existe, outra mensagem ({r})")
            # de outra janela (a própria página do iframe): nada muda
            await fr.evaluate("() => window.postMessage({type: 'home-assistant/properties', route: {path: '/roteiro'}}, '*')")
            await pg.wait_for_timeout(300)
            r = await fr.evaluate("() => document.getElementById('screenTitle').textContent.trim()")
            check(r == "Agora", f"a mensagem de outra janela ({r})")
            await manda(rota("/novo/item"), 500)
            r = await fr.evaluate("() => [document.getElementById('screenTitle').textContent.trim(), !!document.activeElement]")
            check(r[0] == "Agora", f"o /novo/item abre o Agora ({r})")
            await manda(rota("/novo/reposicao"), 500)
            r = await fr.evaluate("() => [document.getElementById('screenTitle').textContent.trim(), !document.getElementById('janela').hidden]")
            check(r == ["Reposição", True], f"o /novo/reposicao abre a Nova reposição ({r})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
