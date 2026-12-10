# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): mais caminhos pequenos que os outros testes não
# passam: o link de um marketplace (o anúncio e a busca de cada um), o frete, o preço com frete e de clube, quem consome um
# item de pet shop, a escolha guardada (o similar, a loja, o tamanho), os similares guardados de uma busca de antes, o
# Comparar preço (a linha), o histórico cheio e o nome de uma lista. Pelo window.ECO_T (por_dentro.py); lojas, itens e
# valores inventados.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8), ("merc-verde", "Mercado Verde", 1.5)]),
    categoria("petshops", [("pet-exemplo", "Pet Exemplo", 1.0)]),
    categoria("online", [("onl-ml", "Mercado Livre", None), ("onl-sp", "Shopee", None), ("onl-ali", "AliExpress", None), ("onl-mg", "Magalu", None)])],
    "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20, "merc-verde": 22}, "base": {"quantidade": 1, "unidade": "kg"},
               "tamanhos": [{"rede": "merc-verde", "quantidade": 5, "preco": 90, "embalagem": "Fardo 5 kg"}, {"rede": "merc-verde", "quantidade": 5, "preco": 95, "embalagem": "Pacote 5 kg"}],
               "similares": [{"rede": "merc-azul", "nome": "Arroz Parecido 1 kg", "preco": 18, "quantidade": 1, "unidade": "kg"}]}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "petshops", "online"], "perfil": {"adultos": 1, "pets": {"cachorro": 2, "gato": 1, "outros": 0}},
       "online": {"marketplaces": ["mercadolivre", "shopee", "aliexpress", "magalu"]},
       "lista": [{"produto": "Arroz de Exemplo"}, {"produto": "Ração de Exemplo", "setor": "petshops"}]}


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)

            # -- o link de um marketplace: só o de um anúncio; senão, a busca dele
            mk = await pg.evaluate("""() => { const T = ECO_T;
              return [T.linkDoMkt('onl-ml', 'https://produto.mercadolivre.com.br/MLB-1234567-cafe'), T.linkDoMkt('onl-ml', 'https://www.mercadolivre.com.br/ofertas'),
                T.linkDoMkt('onl-sp', 'https://shopee.com.br/cafe-i.123.456'), T.linkDoMkt('onl-ali', 'https://pt.aliexpress.com/item/1005001234567.html'),
                T.linkDoMkt('nao-existe', 'https://x.exemplo'),
                T.linkCompra('onl-ali', 'Café de Exemplo', '').url, T.linkCompra('onl-mg', 'Café de Exemplo · 500 g', '').url, T.linkCompra('nao-existe', '', '').url]; }""")
            check(mk[:5] == [True, False, True, True, True], f"o anúncio de cada marketplace ({mk[:5]})")
            check(mk[5].startswith("https://pt.aliexpress.com/wholesale?SearchText=Caf") and mk[6] == "https://www.magazineluiza.com.br/busca/Caf%C3%A9%20de%20Exemplo/"
                  and mk[7].startswith("https://www.google.com/search?q="), f"a busca de cada um ({mk[5:]})")

            # -- o frete e o preço
            fr = await pg.evaluate("""() => { const T = ECO_T; return [T.freteTxt({carrinho: true}, true), T.freteTxt({carrinho: true}), T.freteTxt({frete: 5}, true),
              T.freteTxt({frete: 0}, true), T.catDe('nao-existe')]; }""")
            check(fr == [" + frete", " (frete no carrinho)", " com frete", " frete grátis", ""], f"o frete ({fr})")
            pr = await pg.evaluate("""() => { const T = ECO_T, c0 = T.estado.clubes, d0 = T.estado.descontos;
              T.estado.descontos = {'merc-azul': {pct: 2, como: 'Cartão Exemplo'}};
              const r = [T.precoDe('onl-ml', {preco: 'x', frete: 'y'}), T.precoDe('merc-verde', {clube: 8}), T.descDe('merc-verde')];
              T.estado.clubes = ['merc-verde']; r.push(T.precoDe('merc-verde', {preco: 10, clube: 8}).v, T.precoDe('merc-azul', 10).v);
              T.estado.clubes = c0; T.estado.descontos = d0; return r; }""")
            check(pr[0]["v"] == 0 and pr[0]["carrinho"] is False and pr[1]["precoClube"] == 8 and pr[2] is None and pr[3] == 8 and pr[4] == 9.8,
                  f"o preço com frete, de clube e com desconto ({pr})")

            # -- quem consome: um item de pet shop
            qc = await pg.evaluate("[ECO_T.quemConsome({produto: 'Ração de Exemplo'}), ECO_T.quemConsome({produto: 'Arroz de Exemplo'})]")
            check(qc[0] == {"n": 3, "txt": "3 pets"} and qc[1] == {"n": 1, "txt": "1 pessoa"}, f"quem consome ({qc})")

            # -- a escolha guardada
            es = await pg.evaluate("""() => { const T = ECO_T, p = T.precosDe('Arroz de Exemplo'), it = (e) => ({produto: 'Arroz de Exemplo', escolha: e});
              const o = (x) => x ? [x.y.id, x.total, x.emb || '', !!x.sim] : null;
              return [o(T.escolhaDe(it({rede: 'merc-azul', obs: 'Arroz Parecido 1 kg', sim: true}), p)), o(T.escolhaDe(it({rede: 'merc-azul', obs: 'Outro', sim: true}), p)),
                o(T.escolhaDe(it({rede: 'merc-verde', q: null}), p)), o(T.escolhaDe(it({rede: 'merc-verde', q: null}), [])),
                o(T.escolhaDe(it({rede: 'merc-verde', q: 5, obs: 'Pacote 5 kg'}), p)), o(T.escolhaDe(it({rede: 'merc-verde', q: 5, obs: 'Outro'}), p)),
                o(T.escolhaDe(it({rede: 'merc-verde', q: 3}), p)), o(T.escolhaDe({produto: 'Café de Exemplo', escolha: {rede: 'merc-azul', q: 2}}, p)),
                o(T.escolhaDe(it({rede: 'nao-existe'}), p))]; }""")
            check(es[0] == ["merc-azul", 18, "Arroz Parecido 1 kg", True] and es[1] is None, f"o similar escolhido ({es[:2]})")
            check(es[2] == ["merc-verde", 22, "", False] and es[3] is None, f"a loja escolhida ({es[2:4]})")
            check(es[4] == ["merc-verde", 95, "Pacote 5 kg", False] and es[5] == ["merc-verde", 90, "Fardo 5 kg", False], f"o tamanho escolhido ({es[4:6]})")
            check(es[6:] == [None, None, None], f"o que não há ({es[6:]})")

            # -- os similares guardados de uma busca de antes
            ss = await pg.evaluate("""() => { const T = ECO_T, s0 = T.SIM_SALVOS, it = T.estado.lista[1], d0 = it.desde;
              T.SIM_SALVOS = {'Ração de Exemplo': {em: '2026-10-01', itens: [{rede: 'pet-exemplo', nome: 'Ração Parecida 10 kg', preco: 99, quantidade: 10, unidade: 'kg'}]}};
              const a = T.simSalvoEm(it), n = T.similaresDe(it).length;
              it.desde = '2026-11-01T10:00:00-03:00'; const b = T.simSalvoEm(it);
              it.desde = 'nao e data'; const c = T.desdeDe('Ração de Exemplo');
              it.desde = d0; T.SIM_SALVOS = s0; return [a, n, b, c]; }""")
            check(ss == ["2026-10-01", 1, "", 0], f"os similares guardados ({ss})")

            # -- o Comparar preço: a linha
            lc = await pg.evaluate("""() => { const T = ECO_T, b = {quantidade: 1, unidade: 'kg'};
              return [T.cmpAttr('Arroz', 'Arroz', 'Mercado Azul', 0), T.linhaCmp({item: 'Arroz', produto: 'Arroz de Exemplo', preco: 10, q: 2, b: b, loja: 'Mercado Azul'}),
                T.linhaCmp({item: 'Feijão', produto: 'Arroz 5 kg', preco: 10, q: 5, b: b, loja: 'Mercado Azul'}),
                T.linhaCmp({item: 'Arroz', produto: 'Arroz', preco: 10, q: null, b: null, loja: 'Mercado Azul'})].map((x) => x.replace(/\\u00a0/g, ' ')); }""")
            check(lc[0] == "" and lc[1] == "Arroz de Exemplo, 2 kg: R$ 10,00 (R$ 5,00/kg), em Mercado Azul"
                  and lc[2] == 'Arroz 5 kg: R$ 10,00 (R$ 2,00/kg), em Mercado Azul (para "Feijão")' and lc[3] == "Arroz: R$ 10,00, em Mercado Azul", f"a linha do Comparar ({lc})")

            # -- o histórico cheio: ficam 300, o mais comprado; o nome da lista
            hi = await pg.evaluate("""() => { const T = ECO_T, h0 = T.estado.historico;
              T.estado.historico = Array.from({length: 300}, (_, i) => ({produto: 'Item ' + i, compras: i === 0 ? [] : ['2026-01-01'], saiu: '2026-02-01'}));
              T.vaiProHistorico([{produto: 'Item 5', compras: ['2026-03-01'], ean: '123', similares: true, setor: 'mercados'}, {produto: 'Novo de Exemplo', compras: []}]);
              const r = [T.estado.historico.length, T.estado.historico.some((x) => x.produto === 'Item 0'), JSON.stringify(T.estado.historico.find((x) => x.produto === 'Item 5'))];
              T.estado.historico = h0; return r.concat([T.nomeLista(''), T.nomeLista('nao-existe'), T.temTamanho(null)]); }""")
            check(hi[0] == 300 and hi[1] is False and '"ean":"123"' in hi[2] and '"similares":true' in hi[2], f"o histórico cheio ({hi[:3]})")
            check(hi[3:] == ["Nenhuma", "", False], f"o nome da lista ({hi[3:]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
