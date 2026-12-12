# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os caminhos do Roteiro que o ec_roteiro e o
# ec_desconto_carro não passam: a distância da rota com e sem as coordenadas das lojas, o link da rota sem o CEP, os toques
# fora dos botões, os km por litro e o preço do litro fora da faixa, os avisos do preço do combustível (buscando, sem preço,
# sem a cidade), a busca do combustível que cai ou continua, o pedido online que chega em um dia, com frete e com o frete no
# carrinho, a loja sem distância e o Acabando sem nada acabando; e as lojas com busca direta (sem CEP, nenhuma, uma, todas,
# parte, cada situação de uma loja e a verificação que cai). Pelo window.ECO_T (por_dentro.py); tudo inventado.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8, {"endereco": "Rua A, 10", "lat": -26.30, "lon": -48.84}),
                           ("merc-verde", "Mercado Verde", 2.5, {"lat": -26.32, "lon": -48.86}), ("merc-sem", "Mercado Sem Distância", None)]),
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
            r = await pg.evaluate("""() => { const T = ECO_T, r = [T.kmRota([])];
              r.push(Math.round(T.kmRota(['merc-azul', 'merc-verde']) * 10) / 10, Math.round(T.kmRota(['merc-azul', 'merc-sem']) * 10) / 10);
              const c0 = T.estado.cep; T.estado.cep = '';
              r.push(T.linkRota(['merc-azul']), T.linkRota(['merc-azul', 'merc-verde'])); T.estado.cep = c0; return r; }""")
            check(r[0] == 0 and r[1] > 0 and r[2] == round((0.8 + 5 + (0.8 + 5) / 2) * 1.3, 1), f"a distância com e sem as coordenadas ({r[:3]})")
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

            # -- o carro: os avisos do preço do litro e os números fora da faixa
            r = await pg.evaluate("""async () => { const T = ECO_T, t = document.getElementById('toast'), r = [], hint = () => document.getElementById('rotLitroHint').textContent;
              const ch = async (id, v) => { const el = document.getElementById(id); el.value = v; t.hidden = true; t.textContent = ''; el.dispatchEvent(new Event('change')); await dorme(30); return t.hidden ? '' : t.textContent; };
              T.COMB_ROT = true; const ca = T.estado.roteiro.carro; ca.ligado = true; ca.litro = null; ca.combustivel = 'gasolina';
              T.COMB = {buscando: true, produtos: []}; T.pintaRotCtrl(); r.push(hint());
              T.COMB = {buscando: false, produtos: []}; T.pintaRotCtrl(); r.push(hint());
              T.COMB = {buscando: false, produtos: [{produto: 'gasolina', media: 6.5}]}; T.pintaRotCtrl(); r.push(hint());
              document.getElementById('rotComb').dispatchEvent(new MouseEvent('click', {bubbles: true}));
              r.push(await ch('rotKml', '2'), ca.km_l, await ch('rotKml', '12,5'), ca.km_l);
              r.push(await ch('rotLitro', '50'), ca.litro, await ch('rotLitro', 'R$ 5,49'), ca.litro, await ch('rotLitro', ''), ca.litro);
              ca.ligado = false; T.COMB_ROT = false; T.pintaRoteiro(); return r; }""")
            check(r[0] == "Buscando o preço do combustível…" and r[1] == "Sem o preço da ANP para gasolina: escreva o preço do litro.", f"buscando; sem preço ({r[:2]})")
            check(r[2].startswith("Gasolina: R$") and r[2].endswith("o litro, a média da ANP."), f"o preço sem a cidade ({r[2]})")
            check(r[3] == "Km por litro: de 3 a 40." and r[6] == 12.5, f"os km por litro ({r[3:7]})")
            check(r[7].startswith("Preço do litro: de R$ 1 a R$ 20.") and r[8] is None and r[10] == 5.49 and r[12] is None, f"o preço do litro ({r[7:]})")

            # -- a busca do combustível do Roteiro: cai, continua buscando e responde
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], ca = T.estado.roteiro.carro; ca.ligado = true;
              T.COMB = null; T.COMB_ROT = false; T.COMB_ROT_FIM = false; R['api/combustivel'] = 'cai'; T.carregaCombRot(); await dorme(100); r.push(T.COMB_ROT, T.COMB);
              R['api/combustivel'] = {buscando: true, produtos: []}; T.carregaCombRot(); await dorme(100); r.push(T.COMB_ROT_FIM);
              R['api/combustivel'] = {buscando: false, produtos: [], cidade: 'Exemplópolis'}; await dorme(3200); r.push(T.COMB_ROT_FIM, T.COMB.cidade);
              ca.ligado = false; T.irPara('lista'); T.COMB = {buscando: true, produtos: []}; T.COMB_ROT = false; R['api/combustivel'] = {buscando: true, produtos: []};
              ca.ligado = true; T.carregaCombRot(); await dorme(100); ca.ligado = false; await dorme(3200); r.push(T.COMB_ROT);
              delete R['api/combustivel']; return r; }""")
            check(r[:2] == [False, None] and r[2] is False and r[3] is True and r[4] == "Exemplópolis" and r[5] is False, f"a busca do combustível ({r})")

            # -- as lojas com busca direta
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], st = () => document.getElementById('opDiretasSt').textContent, ul = () => document.querySelector('#opDiretasLojas ul').textContent;
              const vai = async (lojas) => { R['api/lojas-diretas'] = lojas === 'cai' ? 'cai' : {lojas}; T.carregaDiretas(); await dorme(120); return st(); };
              const c0 = T.estado.cep; T.estado.cep = ''; T.carregaDiretas(); r.push(st()); T.estado.cep = c0;
              r.push(await vai([]), document.getElementById('opDiretasLojas').hidden);
              r.push(await vai([{nome: 'Mercado Azul', atende: true}]));
              r.push(await vai([{nome: 'Mercado Azul', atende: true, loja: 'Centro'}, {nome: 'Mercado Verde', paginas: true}]), ul());
              r.push(await vai([{nome: 'Mercado Azul', atende: true}, {nome: 'Mercado Verde', atende: false}, {nome: 'Mercado Exemplo'}]), ul());
              r.push(await vai('cai')); delete R['api/lojas-diretas']; return r; }""")
            check(r[0] == "Salve o CEP em Configurações › Casa para ver as lojas." and r[1] == "Nenhuma loja com busca direta ainda." and r[2] is True, f"sem CEP; nenhuma ({r[:3]})")
            check(r[3] == "1 loja com preço direto." and r[4] == "Todas as 2 lojas com preço direto.", f"uma; todas ({r[3:5]})")
            check("Mercado Azul: loja Centro" in r[5] and "Mercado Verde: pelas páginas de produto" in r[5], f"a loja e as páginas ({r[5]})")
            check(r[6] == "1 de 3 lojas com preço direto." and "não atende o seu CEP" in r[7] and "sem resposta agora" in r[7] and "atende o seu CEP" in r[7], f"parte ({r[6:8]})")
            check(r[8] == "Não consegui verificar as lojas agora.", f"a verificação cai ({r[8]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
