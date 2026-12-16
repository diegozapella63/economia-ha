# 1.109.0, a busca de cada item. O dono: "não deixa eu buscar mais de um ao mesmo tempo, e daí enquanto buscava um cliquei
# no outro e daí os dois pararam de buscar"; "já tem busca em andamento". Cada card com o seu estado (Na fila, Buscando…), o
# erro só no card dele, o toque no que já busca só diz o andamento, o resultado de cada um no card dele quando termina (o
# /api/busca), o Comparar de cada oferta do mesmo jeito; e o «parecido» (a loja escreve de outro jeito). Pelo window.ECO_T,
# com o fetch de mentira; tudo inventado.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8), ("merc-verde", "Mercado Verde", 1.5)])],
    "lista": [{"produto": "Café Sol 500 g", "precos": {"merc-azul": 20, "merc-verde": 22}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Café Sol 500 g"}, {"produto": "Sabão Coral"}, {"produto": "Ração Rex"}]}


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], f0 = window.fetch, t = document.getElementById('toast');
              T.MODO = 'addon'; T.irPara('lista'); T.ui.lista = 'completa';
              const card = (n) => document.querySelector('#wish li.item[data-k="' + T.norm(n) + '"]');
              const tx = (n) => (card(n) ? card(n).textContent.replace(/\\s+/g, ' ') : '');
              let pedidos = [], resp = {};
              window.fetch = (u, o) => { const s = String(u);
                if (s.indexOf('api/buscar-itens') >= 0){ const n = JSON.parse(o.body).itens[0]; pedidos.push(n); return Promise.resolve({ok: true, json: () => Promise.resolve({ok: true, itens: {[n]: resp[n]}})}); }
                if (s.indexOf('api/busca') >= 0) return new Promise(() => {});  // o acompanhamento fica parado: o teste diz o estado
                return f0(u, o); };
              try {
                // dois itens: o primeiro começa, o segundo entra na fila; nenhum para o outro
                resp = {'Sabão Coral': {estado: 'buscando', msg: ''}, 'Ração Rex': {estado: 'fila', msg: ''}};
                T.buscaPreco('Sabão Coral'); await dorme(50); T.buscaPreco('Ração Rex'); await dorme(50);
                r.push(pedidos.slice(), T.itBusca('Sabão Coral'), T.itBusca('Ração Rex'), /Buscando…/.test(tx('Sabão Coral')), /Na fila/.test(tx('Ração Rex')));
                t.hidden = true; T.buscaPreco('Ração Rex'); r.push(pedidos.length, t.textContent);
                // o /api/busca: o sabão terminou com preço, a ração começou; depois a ração terminou sem preço; o café, com erro
                r.push(T.itensDaBusca({rodando: true, itens: {'Sabão Coral': {estado: 'pronto', msg: ''}, 'Ração Rex': {estado: 'buscando', msg: ''}}}));
                r.push(T.itBusca('Sabão Coral'), /Buscando…/.test(tx('Ração Rex')));
                r.push(T.itensDaBusca({rodando: false, itens: {'Ração Rex': {estado: 'pronto', msg: 'Não achei preço. Tente com marca e tamanho.'},
                  'Café Sol 500 g': {estado: 'erro', msg: 'As lojas não responderam. Tente de novo.'}}}));
                r.push(/Não achei preço/.test(tx('Ração Rex')), /As lojas não responderam/.test(tx('Café Sol 500 g')),
                  /As lojas não responderam/.test(tx('Ração Rex')) || /As lojas não responderam/.test(tx('Sabão Coral')));
                // o Comparar de cada oferta: duas, cada uma com o seu estado; a que sumiu do /api/busca terminou
                T.COMPARANDO = {a: 'buscando', b: 'fila'};
                r.push(T.comparacoesDaBusca({rodando: true, tipo: 'comparar', comparando: ['b']}), JSON.stringify(T.COMPARANDO));
                T.COMPARANDO = {c: 'pede'}; r.push(T.comparacoesDaBusca({rodando: false, comparando: []}), JSON.stringify(T.COMPARANDO)); T.COMPARANDO = {};
                // o parecido: a loja que escreve de outro jeito
                // 1.126.0 («Tirar essa info parecido a loja xxxxx»): a frase do item saiu, com uma loja ou com todas
                T.PARECIDOS = {[T.norm('Café Sol 500 g')]: ['Mercado Azul']}; T.pintaLista(); r.push(!/Parecido em|não tem com esse nome/.test(tx('Café Sol 500 g')));
                T.PARECIDOS = {[T.norm('Café Sol 500 g')]: ['Mercado Azul', 'Mercado Verde']}; T.pintaLista(); r.push(!/Parecido:|não tem com esse nome/.test(tx('Café Sol 500 g')));
                T.PARECIDOS = {}; T.pintaLista(); r.push(/Parecido/.test(tx('Café Sol 500 g')));
                // a resumida diz o estado de cada um
                T.BUSCA_IT = {[T.norm('Ração Rex')]: {nome: 'Ração Rex', estado: 'fila', msg: ''}}; T.ui.lista = 'resumida'; T.pintaLista();
                r.push(/Na fila/.test(tx('Ração Rex')));
                // o Buscar ofertas gira só com a busca de tudo
                T.mostraBusca({rodando: true, tipo: 'itens', tudo: '', etapa: 'ração rex', total: 1}); r.push(document.getElementById('buscar').disabled);
                T.mostraBusca({rodando: true, tipo: 'itens', tudo: 'fila', total: 1}); r.push(document.getElementById('buscarTxt').textContent);
                T.mostraBusca({rodando: false}, true);
              } finally { window.fetch = f0; T.BUSCA_IT = {}; T.ui.lista = 'completa'; T.pintaLista(); }
              return r; }""")
            check(r[0] == ["Sabão Coral", "Ração Rex"] and r[1:5] == ["buscando", "fila", True, True], f"dois itens: um busca, o outro na fila, cada card com o seu ({r[:5]})")
            check(r[5] == 2 and r[6] == "Ração Rex está na fila: começa quando a busca de agora terminar.", f"o toque no que espera só diz o andamento ({r[5:7]})")
            check(r[7] is True and r[8] == "" and r[9] is True, f"o sabão terminou (o preço é o aviso); a ração começou ({r[7:10]})")
            check(r[10] is True and r[11] is True and r[12] is True and r[13] is False, f"o «não achei» e o erro, cada um no seu card ({r[10:14]})")
            check(r[14] == "a" and r[15] == '{"b":"buscando"}' and r[16] is None and r[17] == '{"c":"pede"}', f"o Comparar de cada oferta: a que sumiu terminou, a seguinte começou ({r[14:18]})")
            check(r[18:21] == [True, True, False], f"o «parecido» ({r[18:21]})")
            check(r[21] is True, "a resumida diz Na fila")
            check(r[22] is False and r[23] == "Na fila…", f"o Buscar ofertas só com a busca de tudo ({r[22:24]})")
            check(not erros, f"sem erro na página ({erros[:2]})")
            await b.close()
    resumo()


asyncio.run(main())
