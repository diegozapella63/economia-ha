# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): as sugestões ao digitar (um campo sem fonte,
# um fora de rótulo, o Esc, outra tecla, o foco que sai de outro campo), o abrir e fechar das seções (um cartão sem
# cabeçalho, um sem chave, o Enter e o Espaço no título, outra tecla) e o cupom do resumo das ofertas (o maior valor, em
# reais e em texto). Pelo window.ECO_T; tudo inventado.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8), ("merc-verde", "Mercado Verde", 1.5)], cupons=[
        {"rede": "merc-azul", "codigo": "AZUL5", "beneficio": "R$ 5 de desconto", "status": "confirmado", "valor": 5},
        {"rede": "merc-verde", "codigo": "VERDE10", "beneficio": "Dez por cento em frutas", "status": "confirmado", "valor": 10},
        {"rede": "merc-verde", "codigo": "SEMVALOR", "beneficio": "Brinde", "status": "confirmado"}])],
    "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Arroz de Exemplo"}]}


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)

            # -- as sugestões
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [];
              const solto = document.createElement('input'); solto.dataset.sug = 'nao-existe'; document.body.appendChild(solto);
              T.sugMostrar(solto); r.push(T.SUG);
              const meu = document.createElement('input'); meu.dataset.sug = 'teste'; document.body.appendChild(meu); T.SUG_FONTES.teste = () => ['Arroz', 'arroz', 'Feijão', ''];
              meu.value = ''; T.sugMostrar(meu); r.push(T.SUG && T.SUG.box.querySelectorAll('.sug-op').length);
              meu.dispatchEvent(new KeyboardEvent('keydown', {key: 'a', bubbles: true})); r.push(!!T.SUG);
              solto.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); r.push(!!T.SUG);
              solto.dispatchEvent(new FocusEvent('focusout', {bubbles: true})); await dorme(200); r.push(!!T.SUG);
              meu.focus(); meu.dispatchEvent(new FocusEvent('focusout', {bubbles: true})); await dorme(200); r.push(!!T.SUG);
              meu.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); r.push(T.SUG);
              solto.remove(); meu.remove(); delete T.SUG_FONTES.teste; return r; }""")
            check(r[:5] == [None, 2, True, True, True] and r[6] is None, f"as sugestões ({r})")

            # -- o abrir e fechar das seções
            r = await pg.evaluate("""() => { const T = ECO_T, r = [], v = document.getElementById('v-lista');
              const a = document.createElement('section'); a.className = 'panel'; a.innerHTML = '<p>sem cabeçalho</p>'; v.appendChild(a);
              const b = document.createElement('section'); b.className = 'panel'; b.innerHTML = '<div class="sec-head"><h2>Sem chave</h2></div>'; v.appendChild(b);
              const c = document.createElement('section'); c.className = 'panel'; c.setAttribute('aria-labelledby', 'secExemplo'); c.innerHTML = '<div class="sec-head"><h3>Com chave</h3></div><p>corpo</p>'; v.appendChild(c);
              T.aplicaDobras(); r.push(a.classList.contains('dobra'), b.classList.contains('dobra'), c.classList.contains('dobra'));
              const h = c.querySelector('.sec-head'); h.dispatchEvent(new KeyboardEvent('keydown', {key: 'x', bubbles: true})); r.push(c.classList.contains('fechada'));
              h.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true, cancelable: true})); r.push(c.classList.contains('fechada'));
              h.dispatchEvent(new KeyboardEvent('keydown', {key: ' ', bubbles: true, cancelable: true})); r.push(c.classList.contains('fechada'));
              document.body.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true}));
              a.remove(); b.remove(); c.remove(); return r; }""")
            check(r == [False, False, True, False, True, False], f"o abrir e fechar das seções ({r})")

            # -- o cupom do resumo das ofertas
            r = await pg.evaluate("""() => { const T = ECO_T, c = T.CAT; T.CAT = T.D.categorias[0]; T.pintaResumo(); const a = [document.getElementById('sumCupom').textContent, document.getElementById('sumCupomS').textContent];
              T.CAT.cupons = T.CAT.cupons.filter((x) => x.codigo !== 'VERDE10'); T.pintaResumo(); a.push(document.getElementById('sumCupom').textContent, document.getElementById('sumCupomS').textContent);
              T.CAT = c; return a; }""")
            check(r[0] == "VERDE10" and "dez por cento em frutas" in r[1], f"o cupom de maior valor, em texto ({r[:2]})")
            check(r[2] == "AZUL5" and "R$ 5 de desconto" in r[3], f"o cupom em reais ({r[2:]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
