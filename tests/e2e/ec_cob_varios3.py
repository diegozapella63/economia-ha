# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): caminhos soltos que os outros testes não passam:
# o recusar sem campo, a cor fora da paleta, a configuração com listas, descontos e reposição estragados, o raio de uma
# loja online, o abrirMais com a aba e o quadro, as abas das Configurações pelo teclado e o toque fora delas, o ritmo de
# compra (já acabou, hoje, amanhã), quem consome (os pets, uma pessoa), o Comparar que sai sem a entrada no histórico, o
# setor do Adicionar que não está ligado, a quantidade 99 e o toque fora do histórico. Pelo window.ECO_T; tudo inventado.
import asyncio
from datetime import datetime, timedelta, timezone

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

HOJE = (datetime.now(timezone.utc) - timedelta(hours=3)).date()
D = lambda n: (HOJE + timedelta(days=n)).isoformat()  # noqa: E731

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8)]), categoria("online", [("onl-exemplo", "Loja Online Exemplo", None)])],
    "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "online"], "usar_ia": True, "ia": {"entidade": "ai_task.exemplo"},
       "lista": [{"produto": "Arroz de Exemplo"}]}


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)

            r = await pg.evaluate("""() => { const T = ECO_T, r = [T.recusar(null)];
              const c0 = document.documentElement.getAttribute('data-cor'); T.aplicaCor('nada'); r.push(document.documentElement.getAttribute('data-cor'));
              document.documentElement.setAttribute('data-cor', c0);
              const n = T.normaliza({listas: [null, {id: 'X X', nome: 'a'}, {id: 'ok', nome: '  '}, {id: 'boa', nome: 'Boa'}], descontos: 'x', reposicao: [null, {nome: ' '}, {nome: 'Sabão de Exemplo'}]});
              r.push(n.listas.map((l) => l.id), JSON.stringify(n.descontos), n.reposicao.map((x) => x.nome));
              r.push(T.raioDe('onl-exemplo') > 0, T.raioDe('merc-azul'));
              return r; }""")
            check(r[0] == "" and r[1] == "verde", f"o recusar sem campo; a cor fora da paleta ({r[:2]})")
            check(r[2] == ["boa"] and r[3] == "{}" and r[4] == ["Sabão de Exemplo"], f"a configuração estragada ({r[2:5]})")
            check(r[5] is True and r[6] == 5, f"o raio da loja online ({r[5:]})")

            # -- o abrirMais e as abas das Configurações
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [];
              T.abrirMais('config', 'dados', 'mp-dados'); r.push(T.ui.maisAba); T.abrirMais('combustivel', null, 'nao-existe'); r.push(T.ui.maisTela);
              T.abrirMais('config', 'integracoes'); const ab = document.getElementById('maisAbas');
              ab.dispatchEvent(new MouseEvent('click', {bubbles: true})); r.push(T.ui.maisAba);
              ab.dispatchEvent(new KeyboardEvent('keydown', {key: 'a', bubbles: true})); r.push(T.ui.maisAba);
              ab.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowLeft', bubbles: true})); r.push(T.ui.maisAba);
              ab.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', bubbles: true})); r.push(T.ui.maisAba);
              T.irPara('lista'); return r; }""")
            check(r == ["dados", "combustivel", "integracoes", "integracoes", "opcoes", "integracoes"], f"o abrirMais e as abas pelo teclado ({r})")

            # -- o ritmo de compra e quem consome
            r = await pg.evaluate("""(d) => { const T = ECO_T; return [T.ritmo([d[0], d[1]]).txt, T.ritmo([d[2], d[3]]).txt, T.ritmo([d[4], d[5]]).txt]; }""",
                                  [D(-19), D(-10), D(-18), D(-9), D(-9), D(-4)])
            check(r[0].endswith("já deve ter acabado") and r[1].endswith("deve acabar hoje") and r[2].endswith("deve acabar amanhã"), f"o ritmo ({r})")
            r = await pg.evaluate("""() => { const T = ECO_T, p0 = JSON.stringify(T.estado.perfil), s0 = T.setorDe; T.setorDe = () => 'petshops';
              T.estado.perfil.pets = {cachorro: 2, gato: 1, outros: 0}; const a = T.quemConsome({produto: 'Ração de Exemplo'}).txt;
              T.estado.perfil.pets = {cachorro: 1, gato: 0, outros: 0}; const b = T.quemConsome({produto: 'Ração de Exemplo'}).txt;
              T.setorDe = s0; T.estado.perfil = Object.assign(JSON.parse(p0), {adultos: 1, criancas: 0, bebes: 0}); const c = T.quemConsome({produto: 'Arroz'}).txt;
              T.estado.perfil = JSON.parse(p0); return [a, b, c]; }""")
            check(r == ["3 pets", "1 pet", "1 pessoa"], f"quem consome ({r})")

            # -- o Comparar que sai sem a entrada no histórico; o setor do Adicionar; a quantidade 99; o histórico
            r = await pg.evaluate("""async () => { const T = ECO_T, r = []; let n = 0; const fim = () => { n++; };
              T.CMP = null; T.saiComparar(fim); r.push(n);
              T.CMP = {sel: {}}; history.replaceState({tela: history.state && history.state.tela}, ''); T.saiComparar(fim); r.push(n, T.CMP);
              history.pushState({cmp: true}, ''); T.entraComparar(); r.push(!!T.CMP); T.saiComparar(); await dorme(200);
              const sel = document.getElementById('novoSetor'); sel.value = 'petshops';  // 1.109.0: os botões do Onde comprar
              T.pintaSetorAdd(); r.push([...document.querySelectorAll('#novoSetorEsc [data-v]')].map((o) => o.dataset.v).indexOf('petshops') >= 0, sel.value);
              T.poeSetorAdd('');
              r.push(T.seletorQtd({i: 0, it: {produto: 'Arroz', qtd: 99}}).indexOf('aria-label="Mais" disabled') >= 0);
              T.HIST_ABERTO = true; T.pintaHist(); document.getElementById('histLista').dispatchEvent(new MouseEvent('click', {bubbles: true})); T.HIST_ABERTO = false; T.pintaHist();
              return r; }""")
            check(r[0] == 1 and r[1] == 2 and r[2] is None, f"o Comparar sai sem a entrada no histórico ({r[:3]})")
            check(r[3] is True and r[4] is True and r[5] == "petshops" and r[6] is True, f"a entrada já posta; o setor desligado; 99 ({r[3:]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
