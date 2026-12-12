# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os toques que caem fora dos botões (cada lista
# e cada caixa só reage ao botão dela), os atalhos [data-ir] (os itens, as lojas, o importar, a casa e uma aba das ofertas),
# a aba de lojas com a busca escrita, os botões sem ação das janelas de Versões e Backups, a pergunta de salvar (o toque
# fora dela, o fundo da janela com mudança e o Esc com ela aberta) e o Tirar do desconto fixo. Pelo window.ECO_T; tudo
# inventado.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8)]), categoria("farmacias", [("farm-ana", "Farmácia da Ana", 1.2)])],
    "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"], "usar_ia": True, "ia": {"entidade": "ai_task.exemplo"},
       "lista": [{"produto": "Arroz de Exemplo"}], "descontos": {"merc-azul": {"pct": 5, "como": "cartão"}}}

CONTAINERS = ["fotoPrev", "chatMenu", "chatSug", "chatMsgs", "repAgoraLista", "lojasCats", "lojasAbas", "cupPrev", "cupLista", "cores", "tema",
              "memLista", "pNuncaProd", "v-mais", "lado", "histLista", "wish", "rotParadas"]


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)

            # -- os toques fora dos botões: nada muda
            r = await pg.evaluate("""(ids) => { const T = ECO_T, v0 = T.ui.view, falta = [];
              ids.forEach((id) => { const el = document.getElementById(id); if (!el){ falta.push(id); return; }
                el.dispatchEvent(new MouseEvent('click', {bubbles: true})); });
              const ci = document.getElementById('cupItens'); const x = document.createElement('input'); ci.appendChild(x); x.dispatchEvent(new Event('change', {bubbles: true})); x.remove();
              const lc = document.getElementById('lojasCats'); const f = document.createElement('form'); lc.appendChild(f); f.dispatchEvent(new Event('submit', {bubbles: true, cancelable: true})); f.remove();
              return [falta, T.ui.view === v0]; }""", CONTAINERS)
            check(r == [[], True], f"os toques fora dos botões ({r})")

            # -- os atalhos [data-ir]
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], vai = (ir, cat) => { const b = document.createElement('button'); b.dataset.ir = ir; if (cat) b.dataset.cat = cat;
                document.body.appendChild(b); b.click(); b.remove(); return T.ui.view + '|' + (T.ui.maisTela || ''); };
              T.irPara('lista'); r.push(vai('itens'), vai('lojasSec'), vai('importar'), vai('mais'), vai('ofertas', 'farmacias'), T.ui.aba);
              T.irPara('lista'); return r; }""")
            # 1.98.0: a Casa é uma aba das Configurações (o Preencher o perfil abre Configurações › Casa)
            check(r == ["lista|", "mais|lojas", "mais|config", "mais|config", "ofertas|", "farmacias"], f"os atalhos ({r})")

            # -- a aba de lojas com a busca escrita
            r = await pg.evaluate("""() => { const T = ECO_T; T.irPara('mais', 'lojas'); T.TERMO_LOJA = 'azul'; document.getElementById('lojaBusca').value = 'azul';
              const b = document.querySelector('#lojasAbas [data-loja-aba]'); b.click(); const r = [T.TERMO_LOJA, document.getElementById('lojaBusca').value]; T.irPara('lista'); return r; }""")
            check(r == ["", ""], f"a aba das lojas limpa a busca ({r})")

            # -- as janelas de Versões e Backups: o toque fora de botão e o botão sem ação
            r = await pg.evaluate("""() => { const T = ECO_T, d = document.createElement('div'), b = document.createElement('button'); d.appendChild(b);
              T.cliqueVersoes({target: d}); T.cliqueVersoes({target: b}); T.cliqueBackups({target: d}); T.cliqueBackups({target: b}); return true; }""")
            check(r is True, "as janelas sem ação")

            # -- a pergunta de salvar: o toque fora dela, o fundo da janela com mudança e o Esc com ela aberta; o Tirar do desconto
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [];
              T.abreJanela('Exemplo', 'mp-dados', '<input id="xCampo" value="a">'); T.JN.foto = T.fotoJn(); document.getElementById('xCampo').value = 'b';
              const jn = document.getElementById('janela'); jn.dispatchEvent(new MouseEvent('click', {bubbles: true})); const s = document.getElementById('sairJn'); r.push(s.hidden);
              s.dispatchEvent(new MouseEvent('click', {bubbles: true})); r.push(s.hidden);
              jn.dispatchEvent(new MouseEvent('click', {bubbles: true})); document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape'})); r.push(s.hidden, !!T.JN);
              T.JN.foto = null; T.fechaJanela(); await dorme(200);
              T.irPara('mais', 'lojas'); T.abreDesconto('merc-azul'); await dorme(50); document.getElementById('descTirar').click(); await dorme(200);
              r.push(!!(T.estado.descontos || {})['merc-azul'], T.JN); T.irPara('lista'); return r; }""")
            check(r[:4] == [False, True, True, True], f"a pergunta de salvar ({r[:4]})")
            check(r[4] is False and r[5] is None, f"o Tirar do desconto fixo ({r[4:]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
