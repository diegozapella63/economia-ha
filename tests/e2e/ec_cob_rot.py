# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os caminhos do Roteiro que o ec_roteiro e o
# ec_desconto_carro não passam: o link da rota sem o CEP, os toques fora dos botões (o carro e o combustível saíram do
# Roteiro no 1.109.0), o pedido online que chega em um dia, com frete e com o frete no carrinho, a loja sem distância e o Acabando sem nada acabando; e as lojas com busca direta (sem CEP, nenhuma, uma, todas,
# parte, cada situação de uma loja e a verificação que cai). Pelo window.ECO_T (por_dentro.py); tudo inventado.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8, {"endereco": "Rua A, 10", "lat": -23.50, "lon": -46.64}),
                           ("merc-verde", "Mercado Verde", 2.5, {"lat": -23.52, "lon": -46.66}), ("merc-sem", "Mercado Sem Distância", None)]),
    categoria("online", [("onl-exemplo", "Loja Online Exemplo", None)])],
    "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20, "merc-verde": 22}},
              {"produto": "Feijão de Exemplo", "precos": {"merc-sem": 5}},
              {"produto": "Sabão de Exemplo", "precos": {"onl-exemplo": {"preco": 3, "frete": 1, "prazo_dias": 1}, "merc-azul": 12}},
              {"produto": "Pilha de Exemplo", "precos": {"onl-exemplo": {"preco": 2}, "merc-verde": 15}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "online"],
       "lista": [{"produto": "Arroz de Exemplo"}, {"produto": "Feijão de Exemplo"}, {"produto": "Sabão de Exemplo"}, {"produto": "Pilha de Exemplo"}]}

MOCK = """() => { const f0 = window.fetch; window.R = {};
  window.fetch = (u, o) => { const k = String(u).replace(/\\?.*/, ''); const r = window.R[k]; if (!r) return f0(u, o);
    if (r === 'cai') return new Promise((ok, no) => setTimeout(() => no(new TypeError('Failed to fetch')), 20));
    return new Promise((ok) => setTimeout(() => ok({ok: true, json: () => Promise.resolve(r)}), 20)); };
  return true; }"""


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            pg.on("popup", lambda pp: asyncio.ensure_future(pp.close()))
            await por_dentro(pg, app.url)
            await pg.evaluate(MOCK)

            # -- a distância e o link da rota
            # 1.109.0: o kmRota (os km do combustível) saiu com o carro do Roteiro
            r = await pg.evaluate("""() => { const T = ECO_T, r = [0, 0, 0];
              const c0 = T.estado.cep; T.estado.cep = '';
              r.push(T.linkRota(['merc-azul']), T.linkRota(['merc-azul', 'merc-verde'])); T.estado.cep = c0; return r; }""")
            check("destination=Mercado%20Azul%2C%20Rua%20A%2C%2010" in r[3] and "waypoints" not in r[3], f"a rota de uma loja sem o CEP ({r[3]})")
            check("destination=Mercado%20Verde&waypoints=Mercado%20Azul%2C%20Rua%20A%2C%2010" in r[4], f"a rota de duas lojas sem o CEP ({r[4]})")

            # -- o Roteiro com o online: chega em 1 dia, com frete e com o frete no carrinho; a loja sem distância
            await pg.click('.tabbar [data-view="roteiro"]')
            await pg.wait_for_timeout(300)
            r = await pg.evaluate("""async () => { const T = ECO_T; T.estado.roteiro.paradas = 4; T.estado.roteiro.online = true; T.rotVer = null; T.pintaRoteiro();
              const on = [...document.querySelectorAll('#rotRes .parada')].map((li) => li.textContent);
              ['rotParadas', 'rotEscopo', 'rotRes', 'rotListas'].forEach((id) => document.getElementById(id).dispatchEvent(new MouseEvent('click', {bubbles: true})));
              return on; }""")
            txt = " | ".join(r).replace("\xa0", " ")
            check("chega em 1 dia" in txt and "c/ frete" in txt, f"o pedido online ({txt})")
            check(any("Mercado Sem Distância" in x and " km · " not in x for x in r), f"a loja sem distância ({txt})")
            r = await pg.evaluate("""() => { const T = ECO_T; T.estado.roteiro.escopo = 'acabando'; T.pintaRoteiro(); const a = document.getElementById('rotRes').textContent;
              T.estado.roteiro.escopo = 'tudo'; T.pintaRoteiro(); return a; }""")
            check(r.startswith("Nada acaba nos próximos 7 dias."), f"o Acabando sem nada acabando ({r})")

            # -- as lojas com busca direta
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], st = () => document.getElementById('opDiretasSt').textContent, ul = () => document.querySelector('#opDiretasLojas ul').textContent;
              const vai = async (lojas) => { R['api/lojas-diretas'] = lojas === 'cai' ? 'cai' : {lojas}; T.carregaDiretas(); await dorme(120); return st(); };
              const c0 = T.estado.cep; T.estado.cep = ''; T.carregaDiretas(); r.push(st()); T.estado.cep = c0;
              r.push(await vai([]), document.getElementById('opDiretasLojas').hidden);
              r.push(await vai([{nome: 'Mercado Azul', atende: true}]));
              r.push(await vai([{nome: 'Mercado Azul', atende: true, loja: 'Centro'}, {nome: 'Mercado Verde', paginas: true}]), ul());
              r.push(await vai([{nome: 'Mercado Azul', atende: true}, {nome: 'Mercado Verde', atende: false}, {nome: 'Mercado Exemplo'}]), ul());
              r.push(await vai('cai')); const bt = () => [...document.querySelectorAll('.set-row:has(#opDiretasSt) + .row-form [data-tenta="diretas"]')];
              r.push(bt().length); R['api/lojas-diretas'] = {lojas: []}; bt()[0].click(); await dorme(120); r.push(st(), bt().length); delete R['api/lojas-diretas']; return r; }""")
            check(r[0] == "Salve o CEP em Configurações › Casa para ver as lojas." and r[1] == "Nenhuma loja com busca direta." and r[2] is True, f"sem CEP; nenhuma ({r[:3]})")
            check(r[3] == "1 loja com preço direto." and r[4] == "Todas as 2 lojas com preço direto.", f"uma; todas ({r[3:5]})")
            check("Mercado Azul: loja Centro" in r[5] and "Mercado Verde: pelas páginas de produto" in r[5], f"a loja e as páginas ({r[5]})")
            check(r[6] == "1 de 3 lojas com preço direto." and "não atende o seu CEP" in r[7] and "sem resposta agora" in r[7] and "atende o seu CEP" in r[7], f"parte ({r[6:8]})")
            check(r[8:] == ["Sem conexão com o Home Assistant.", 1, "Nenhuma loja com busca direta.", 0], f"a verificação cai, o Tentar de novo lê outra vez e sai ({r[8:]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
