# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): caminhos das lojas, do Importar, do Onde e da
# busca que os outros testes não passam: o site da loja (o escrito por você, o do marketplace, o da fonte), o Instagram
# escrito por você, o mapa pelo lugar do Google, a entrega (não entrega, confirmada por você, como foi testada), o site
# salvo de novo e pelo @, o preço de clube ligado e desligado, a lista importada (só datas juntadas, vários), a planilha
# (que o add-on lê ou recusa), o CEP incompleto e sem tipo de loja, o Buscar de um item (sem CEP, recusado, com outra
# busca rodando, sem conexão) e a busca em andamento. Pelo window.ECO_T; tudo inventado.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8), ("merc-verde", "Mercado Verde", 1.5, {"place_id": "ChIJexemplo"})]),
    categoria("online", [("onl-amazon", "Amazon", None), ("onl-exemplo", "Loja Online Exemplo", None, {"preco_fonte": {"como": "site", "site": "www.online.exemplo"}})])],
    "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "online"], "lista": [{"produto": "Arroz de Exemplo", "compras": ["2026-10-01"]}]}

MOCK = """() => { const f0 = window.fetch; window.R = {};
  window.fetch = (u, o) => { const k = ((o && o.method) || 'GET') + ' ' + String(u).replace(/\\?.*/, ''); const r = window.R[k]; if (!r) return f0(u, o);
    if (r === 'cai') return new Promise((ok, no) => setTimeout(() => no(new TypeError('Failed to fetch')), 10));
    return new Promise((ok) => setTimeout(() => ok({ok: r.ok, json: () => Promise.resolve(r.j)}), 10)); };
  return true; }"""


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)
            await pg.evaluate(MOCK)

            # -- o site, o Instagram, o mapa e a entrega
            r = await pg.evaluate("""() => { const T = ECO_T, r = [], loja = (id) => Object.assign({}, T.LOJA[id] || {rede: id}, {rede: id});
              r.push(T.mktDe('Magazine Luiza Exemplo'), T.siteDe(loja('onl-amazon')), T.siteDe(loja('onl-exemplo')));
              T.estado.lojas.adicionar.push({categoria: 'mercados', nome: 'Mercado Azul', site: 'https://azul.exemplo'}); r.push(T.siteDe(loja('merc-azul')));
              T.estado.lojas.adicionar[T.estado.lojas.adicionar.length - 1].site = 'https://www.instagram.com/mercadoazul/'; r.push(T.instaDe(loja('merc-azul')));
              T.estado.lojas.adicionar.pop();
              r.push(T.mapaUrl({place_id: 'ChIJexemplo'}, 'Mercado Verde'));
              r.push(T.entregaHtml({rede: 'merc-azul'}), T.entregaHtml({rede: 'merc-azul', entrega: {atende: false}}));
              T.FONTE_ABERTA['e:merc-azul'] = true; r.push(T.entregaHtml({rede: 'merc-azul', entrega: {passos: ['Abri o site', 'Pus o CEP'], em: '2026-11-01T10:00:00-03:00'}}));
              T.estado.online.entrega_sim.push('Mercado Azul'); r.push(T.entregaHtml({rede: 'merc-azul', entrega: {}}), T.entregaSim('nao-existe'));
              T.estado.online.entrega_sim.pop(); delete T.FONTE_ABERTA['e:merc-azul']; return r; }""")
            check(r[0] == "magalu" and r[1] == "https://www.amazon.com.br" and r[2] == "https://www.online.exemplo", f"o site do marketplace e da fonte ({r[:3]})")
            check(r[3] == "https://azul.exemplo" and r[4] == "mercadoazul", f"o site e o Instagram escritos por você ({r[3:5]})")
            check(r[5].endswith("query=Mercado%20Verde&query_place_id=ChIJexemplo"), f"o mapa pelo lugar do Google ({r[5]})")
            check(r[6] == "" and "Não entrega no seu CEP" in r[7] and " open" in r[8] and "<li>Pus o CEP</li>" in r[8], f"a entrega ({r[6:9]})")
            check("Não sei se entrega" not in r[9] and "chip" not in r[9] and r[10] is False, f"a entrega confirmada por você ({r[9:]})")

            # -- o site salvo de novo e pelo @; o preço de clube
            r = await pg.evaluate("""() => { const T = ECO_T, t = document.getElementById('toast'), r = [];
              T.estado.lojas.adicionar.push({nome: 'Mercado Azul', site: 'https://velho.exemplo'});
              r.push(T.salvaSite('merc-azul', 'mercados', '@mercado.azul'), T.estado.lojas.adicionar.filter((a) => a.nome === 'Mercado Azul').map((a) => a.site + '|' + a.categoria));
              T.estado.lojas.adicionar = T.estado.lojas.adicionar.filter((a) => a.nome !== 'Mercado Azul');
              T.irPara('mais', 'lojas'); const b = document.createElement('button'); b.dataset.clube = 'merc-azul'; document.getElementById('lojasCats').appendChild(b);
              b.click(); r.push(T.estado.clubes.indexOf('merc-azul') >= 0);
              const b2 = document.createElement('button'); b2.dataset.clube = 'merc-azul'; document.getElementById('lojasCats').appendChild(b2); b2.click(); r.push(T.estado.clubes.indexOf('merc-azul') >= 0);
              T.irPara('lista'); return r; }""")
            check(r[0] is True and r[1] == ["https://www.instagram.com/mercado.azul/|mercados"], f"o site salvo de novo pelo @ ({r[:2]})")
            check(r[2] is True and r[3] is False, f"o preço de clube ligado e desligado ({r[2:]})")

            # -- o Importar: só datas juntadas, vários; o arquivo vazio; a planilha
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], msg = () => document.getElementById('impMsg').textContent;
              R['PUT api/config'] = {ok: true, j: {config: {rev: 1}}};
              T.importa([{produto: 'Arroz de Exemplo', compras: ['2026-10-15']}]); r.push(msg());
              T.importa({lista: ['Café de Exemplo', 'Pão de Exemplo', {produto: 'Arroz de Exemplo', compras: ['2026-10-20', '2026-10-25']}]}); r.push(msg());
              const inp = document.getElementById('impArq'); inp.dispatchEvent(new Event('change'));
              const xl = (n) => { const dt = new DataTransfer(); dt.items.add(new File(['PK'], n, {type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'})); inp.files = dt.files; inp.dispatchEvent(new Event('change')); };
              R['POST api/importar/planilha'] = {ok: false, j: {}}; xl('lista.xlsx'); await dorme(150); r.push(msg());
              R['POST api/importar/planilha'] = {ok: true, j: {lista: [{produto: 'Feijão de Exemplo'}]}}; xl('lista.xlsx'); await dorme(400); r.push(msg());
              delete R['POST api/importar/planilha']; delete R['PUT api/config'];
              const m0 = T.MODO; T.MODO = 'exemplo'; xl('lista.xlsx'); r.push(msg()); T.MODO = m0; return r; }""")
            check(r[0] == "0 itens novos entraram na lista, e 1 data de compra foi juntada.", f"só uma data juntada ({r[0]})")
            check(r[1] == "2 itens novos entraram na lista, e 2 datas de compra foram juntadas.", f"vários ({r[1]})")
            check(r[2] == "Não consegui ler a planilha. Tente de novo." and r[3] == "1 item novo entrou na lista.", f"a planilha ({r[2:4]})")
            check(r[4] == "No Home Assistant, a planilha do Exportar volta para a lista.", f"a planilha fora do add-on ({r[4]})")

            # -- o Onde: o CEP incompleto e sem tipo de loja
            r = await pg.evaluate("""() => { const T = ECO_T, r = [], f = document.getElementById('ondeForm'), cep = document.getElementById('cep'), c0 = cep.value;
              T.abrirMais('config', 'casa'); cep.value = '8920'; f.requestSubmit(); r.push(document.getElementById('ondeMsg').textContent);
              cep.value = c0; cep.dispatchEvent(new Event('change')); r.push(document.getElementById('ondeMsg').textContent);
              const c0s = T.estado.categorias.slice(), marc = () => [...document.querySelectorAll('#catsCfg .pick[aria-pressed="true"]:not([data-v="postos"])')];
              for (let i = 0; i < 10 && marc().length > 1; i++) marc()[0].click();
              marc()[0].click(); r.push(document.getElementById('ondeMsg').textContent, marc().length, T.estado.categorias.length);
              T.estado.categorias = c0s; T.salvar(false); T.tudo(); T.irPara('lista'); return r; }""")
            # 1.98.0 (o dono: "o salvar daqui não faz sentido nenhum"): sem o Salvar, o CEP pela metade avisa e o último tipo não sai
            check(r == ["Digite os 8 números do CEP.", "", "Marque pelo menos um tipo de loja.", 1, 1], f"o Onde ({r})")

            # -- o Buscar de um item e a busca em andamento
            r = await pg.evaluate("""async () => { const T = ECO_T, t = document.getElementById('toast'), r = [], m = () => document.getElementById('buscaMsg').textContent;
              const c0 = T.estado.cep; T.estado.cep = ''; T.buscaPreco('Arroz de Exemplo'); r.push(T.ui.maisTela); T.estado.cep = c0; T.irPara('lista');
              R['GET api/busca'] = {ok: true, j: {rodando: false}};
              const e = () => (T.BUSCA_IT[T.norm('Arroz de Exemplo')] || {});
              R['POST api/buscar-itens'] = {ok: false, j: {}}; T.buscaPreco('Arroz de Exemplo'); await dorme(100); r.push(e().msg, e().estado);
              // 1.109.0: com outra rodando, o servidor põe na fila (nunca recusa); o card diz «Na fila» e o toque de novo só diz o andamento
              R['POST api/buscar-itens'] = {ok: true, j: {itens: {'Arroz de Exemplo': {estado: 'fila', msg: ''}}}}; T.BUSCA_IT = {}; t.hidden = true;
              R['GET api/busca'] = {ok: true, j: {rodando: true, tipo: 'tudo', fila: 0, itens: {'Arroz de Exemplo': {estado: 'fila', msg: ''}}}};  // como o servidor
              T.buscaPreco('Arroz de Exemplo'); await dorme(100); r.push(t.textContent, e().estado);
              t.hidden = true; T.buscaPreco('Arroz de Exemplo'); r.push(t.textContent); T.BUSCA_IT = {};
              R['GET api/busca'] = {ok: true, j: {rodando: false}}; clearTimeout(T.buscaT);
              R['POST api/buscar-itens'] = 'cai'; T.buscaPreco('Arroz de Exemplo'); await dorme(100); r.push(e().msg); T.BUSCA_IT = {};
              T.mostraBusca({rodando: true, total: 1}); r.push(m()); T.mostraBusca({rodando: true, etapa: 'mercados', total: 3, atual: 2}); r.push(m());
              T.mostraBusca({}, true); await dorme(300); delete R['POST api/buscar-itens']; delete R['GET api/busca']; return r; }""")
            check(r[0] == "config" and r[1] == "Não deu para começar a busca." and r[2] == "erro", f"sem CEP; recusado, o erro no item ({r[:3]})")
            check(r[3] == "Arroz de Exemplo entrou na fila: começa quando a busca de agora terminar." and r[4] == "fila"
                  and r[5] == "Arroz de Exemplo está na fila: começa quando a busca de agora terminar.", f"outra rodando: na fila ({r[3:6]})")
            check(r[6].startswith("Sem conexão"), f"sem conexão, no item ({r[6]})")
            # a faixa da busca: a etapa e, com mais de uma, o «2 de 3» ao lado
            check(r[7] == "Buscando ofertas" and r[8].startswith("Buscando mercados") and r[8].endswith("2 de 3"), f"a busca em andamento ({r[7:]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
