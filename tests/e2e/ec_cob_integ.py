# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os caminhos das integrações próprias (Shopee,
# AliExpress, Brave, Mercado Livre, Instagram e Google) em Configurações › Integrações que o ec_integracoes não passa: o
# campo vazio, a chave já guardada (só testa), o servidor que recusa (com e sem o porquê), a senha que falta, o teste sem
# resposta, sem conexão, o Apagar, o Autorizar e o Conectar do Mercado Livre e o que cada uma diz ligada ou desligada.
# Pelo window.ECO_T (por_dentro.py), com o fetch das rotas api/integracoes trocado pelo que cada caso pede; chaves inventadas.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [categoria("mercados", [("merc-azul", "Mercado Azul", 0.8)])], "lista": []}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "online"], "usar_ia": True, "ia": {"entidade": "ai_task.exemplo"},
       "opcoes": {"folhetos": True}, "online": {"marketplaces": ["shopee"]}, "lista": [{"produto": "Arroz de Exemplo"}]}

# o fetch das rotas api/integracoes responde o que está em window.RESP[«MÉTODO rota»]: {ok, j}, 'cai' ou nada ({ok: true, j: {}})
MOCK = """() => { const f0 = window.fetch; window.RESP = {};
  window.fetch = (u, o) => { u = String(u); if (u.indexOf('api/integracoes') < 0) return f0(u, o);
    const k = ((o && o.method) || 'GET') + ' ' + u.replace(/\\?.*/, ''), r = window.RESP[k] || {ok: true, j: {}};
    window.PEDIDOS = (window.PEDIDOS || []).concat([[k, o && o.body]]);
    if (r === 'cai') return Promise.reject(new TypeError('Failed to fetch'));
    return Promise.resolve({ok: r.ok, json: () => Promise.resolve(r.j)}); };
  window.toque = async (id, resp, campos) => { window.RESP = resp || {}; Object.entries(campos || {}).forEach(([k, v]) => { document.getElementById(k).value = v; });
    const t = document.getElementById('toast'); await quieto(); t.hidden = true; t.textContent = '';
    document.getElementById(id).click(); await dorme(120); await quieto(); return t.hidden ? '' : t.textContent.trim(); };
  window.st = (id) => document.getElementById(id).textContent;
  return true; }"""

PUT, TESTA = "PUT api/integracoes", "POST api/integracoes/testar"


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)
            await pg.evaluate(MOCK)
            oc = await pg.evaluate("ECO_T.OCULTO")

            async def caso(bt, stid, resp=None, campos=None):
                await pg.evaluate("([b, r, c]) => toque(b, r, c)", [bt, resp or {}, campos or {}])
                return await pg.evaluate("(s) => st(s)", stid)

            # -- Shopee
            check(await caso("shSalvar", "shSt", campos={"shApp": " "}) == "Escreva o App ID.", "Shopee sem o App ID")
            check(await caso("shSalvar", "shSt", {PUT: {"ok": False, "j": {"erro": "Recusado de exemplo."}}}, {"shApp": "123", "shSenha": oc}) == "Recusado de exemplo.", "Shopee recusada")
            check(await caso("shSalvar", "shSt", {PUT: {"ok": False, "j": {}}}) == "Não consegui salvar. Tente de novo.", "Shopee recusada sem o porquê")
            check(await caso("shSalvar", "shSt", {PUT: {"ok": True, "j": {"shopee": {"tem_senha": False}}}}) == "Falta a senha.", "Shopee sem a senha")
            check(await caso("shSalvar", "shSt", {PUT: {"ok": True, "j": {"shopee": {"tem_senha": True}}}, TESTA: {"ok": True, "j": {}}}) == "Sem resposta.", "Shopee testada sem resposta")
            check(await caso("shSalvar", "shSt", {PUT: "cai"}) == "Sem conexão com o Home Assistant.", "Shopee sem conexão")
            check(await caso("shTestar", "shSt", {TESTA: "cai"}) == "Sem conexão com o Home Assistant.", "o teste da Shopee sem conexão")

            # -- AliExpress
            check(await caso("alSalvar", "alSt", campos={"alApp": ""}) == "Escreva o App Key.", "AliExpress sem o App Key")
            check(await caso("alSalvar", "alSt", {PUT: {"ok": False, "j": {}}}, {"alApp": "abc", "alSenha": "x y"}) == "Não consegui salvar. Tente de novo.", "AliExpress recusado")
            check(await caso("alSalvar", "alSt", {PUT: {"ok": False, "j": {"erro": "Chave errada de exemplo."}}}) == "Chave errada de exemplo.", "AliExpress recusado, com o porquê")
            check(await caso("alSalvar", "alSt", {PUT: {"ok": True, "j": {"aliexpress": {"tem_senha": False}}}}) == "Falta o App Secret.", "AliExpress sem o App Secret")
            r = await caso("alSalvar", "alSt", {PUT: {"ok": True, "j": {"aliexpress": {"app_key": "abc", "tem_senha": True}}}, TESTA: {"ok": True, "j": {"ok": True, "msg": "Funcionou."}}})
            mk = await pg.evaluate("ECO_T.estado.online.marketplaces")
            check(r == "Funcionou." and "aliexpress" in mk, f"AliExpress ligado: entra marcado ({r}, {mk})")
            check(await caso("alSalvar", "alSt", {PUT: "cai"}) == "Sem conexão com o Home Assistant.", "AliExpress sem conexão")
            check(await caso("alTestar", "alSt", {TESTA: "cai"}) == "Sem conexão com o Home Assistant.", "o teste do AliExpress sem conexão")
            check(await caso("alTestar", "alSt", {TESTA: {"ok": True, "j": {}}}) == "Sem resposta.", "o teste do AliExpress sem resposta")

            # -- Brave, Instagram e Google: vazio, só testar a guardada, salvar e testar, sem conexão
            for bt, stid, campo, vazio, nome in (("bSalvar", "bSt", "bKey", "Cole a chave do Brave.", "Brave"),
                                                 ("iSalvar", "iSt", "iKey", "Cole a chave de acesso da Meta.", "Instagram"),
                                                 ("gSalvar", "gSt", "gKey", "Cole a chave do Google.", "Google")):
                check(await caso(bt, stid, campos={campo: ""}) == vazio, f"{nome} sem a chave")
                check(await caso(bt, stid, {TESTA: {"ok": True, "j": {"ok": True, "msg": "Testado de exemplo."}}}, {campo: oc}) == "Testado de exemplo.",
                      f"{nome} com a chave guardada: só testa")
                check(await caso(bt, stid, {TESTA: {"ok": True, "j": {}}}, {campo: "chave de exemplo"}) == "Sem resposta.", f"{nome} salvo e testado")
                check(await caso(bt, stid, {PUT: "cai"}, {campo: "chave de exemplo"}) == "Sem conexão com o Home Assistant.", f"{nome} sem conexão")
                # 1.153.0: recusada pelo servidor, a chave aparecia como guardada
                await pg.evaluate("(c) => ECO_T.guardado(c, false)", campo)
                check(await caso(bt, stid, {PUT: {"ok": False, "j": {}}}, {campo: "chave de exemplo"}) == "Não consegui salvar. Tente de novo." and await pg.evaluate("(c) => document.getElementById(c + 'Ok').hidden", campo),
                      f"{nome} recusado: não diz Guardada")
                check(await caso(bt.replace("Salvar", "Testar"), stid, {TESTA: "cai"}) == "Sem conexão com o Home Assistant.", f"o teste do {nome} sem conexão")

            # -- Mercado Livre
            check(await caso("mlSalvar", "mlSt", campos={"mlApp": "abc"}) == "Escreva o App ID.", "Mercado Livre sem o App ID")
            check((await caso("mlSalvar", "mlSt", campos={"mlApp": "123", "mlUrl": "http://exemplo"})).startswith("A URL de retorno começa com https://"), "a URL sem https")
            check(await caso("mlSalvar", "mlSt", {PUT: {"ok": False, "j": {}}}, {"mlUrl": "https://exemplo.test/volta", "mlSenha": oc}) == "Não consegui salvar. Tente de novo.", "Mercado Livre recusado")
            check(await caso("mlSalvar", "mlSt", {PUT: {"ok": False, "j": {"erro": "Erro de exemplo."}}}) == "Erro de exemplo.", "Mercado Livre recusado, com o porquê")
            check(await caso("mlSalvar", "mlSt", {PUT: {"ok": True, "j": {}}}) == "Falta a chave secreta.", "Mercado Livre sem a chave secreta")
            check(await caso("mlSalvar", "mlSt", {PUT: {"ok": True, "j": {"ml": {"app_id": "123", "tem_senha": True, "conectado": True, "autorizar": "https://exemplo.test/aut"}}}}, {"mlApp": "123", "mlUrl": "https://exemplo.test/volta"})
                  == "Salvo. Continua conectado.", "Mercado Livre conectado")
            ml = await pg.evaluate("[document.getElementById('mlAutorizar').textContent, document.getElementById('mlPasso2').hidden]")
            check(ml == ["Autorizar de novo", True], f"o Autorizar de novo ({ml})")
            check(await caso("mlSalvar", "mlSt", {PUT: {"ok": True, "j": {"ml": {"app_id": "123", "tem_senha": True, "autorizar": "https://exemplo.test/aut"}}}}, {"mlApp": "123", "mlUrl": "https://exemplo.test/volta"})
                  == "Salvo. Agora toque em Autorizar no Mercado Livre.", "Mercado Livre falta autorizar")
            check(await caso("mlSalvar", "mlSt", {PUT: "cai"}, {"mlApp": "123", "mlUrl": "https://exemplo.test/volta"}) == "Sem conexão com o Home Assistant.", "Mercado Livre sem conexão")
            check((await caso("mlAutorizar", "mlSt")).startswith("Depois de aceitar"), "o Autorizar")
            check(await caso("mlConectar", "mlSt", campos={"mlCodigo": " "}) == "Cole o endereço que abriu depois de autorizar.", "o Conectar sem o endereço")
            check(await caso("mlConectar", "mlSt", {"POST api/integracoes/ml/conectar": {"ok": True, "j": {"ok": False}}}, {"mlCodigo": "https://exemplo.test/?code=1"})
                  == "Não consegui conectar. Tente de novo.", "o Conectar recusado")
            check(await caso("mlConectar", "mlSt", {"POST api/integracoes/ml/conectar": {"ok": True, "j": {"ok": True, "msg": "Conectado de exemplo."}}}, {"mlCodigo": "https://exemplo.test/?code=1"})
                  == "Conectado de exemplo.", "o Conectar")
            check(await caso("mlConectar", "mlSt", {"POST api/integracoes/ml/conectar": "cai"}, {"mlCodigo": "https://exemplo.test/?code=1"})
                  == "Sem conexão com o Home Assistant.", "o Conectar sem conexão")
            check(await caso("mlTestar", "mlSt", {TESTA: "cai"}) == "Sem conexão com o Home Assistant.", "o teste do Mercado Livre sem conexão")
            check(await caso("mlTestar", "mlSt", {TESTA: {"ok": True, "j": {}}}) == "Sem resposta.", "o teste do Mercado Livre sem resposta")
            pm = await pg.evaluate("""() => { const r = []; ECO_T.pintaMl({app_id: '1', tem_senha: true, conectado: true, erro: 'Expirou de exemplo.'}); r.push(st('mlSt'));
              ECO_T.pintaMl({app_id: '1', tem_senha: true}); r.push(st('mlSt')); ECO_T.pintaMl({app_id: '1'}); r.push(st('mlSt'), document.getElementById('mlSt').className);
              ECO_T.pintaMl(null); r.push(st('mlSt')); return r; }""")
            check(pm == ["Expirou de exemplo.", "Falta autorizar: toque em Autorizar no Mercado Livre.", "Desligado.", "ia-st erro", "Desligado."], f"o que o Mercado Livre diz ({pm})")

            # -- os Apagar: certo e sem conexão
            for bt, msg in (("alApagar", "Chaves do AliExpress apagadas"), ("bApagar", "Chave do Brave apagada"), ("mlApagar", "Mercado Livre desligado"),
                            ("iApagar", "Chave do Instagram apagada"), ("gApagar", "Chave do Google apagada")):
                t1 = await pg.evaluate("(b) => toque(b, {'GET api/integracoes': {ok: true, j: {}}})", bt)
                t2 = await pg.evaluate("(b) => toque(b, {'PUT api/integracoes': 'cai'})", bt)
                check(t1 == msg and t2 == "Sem conexão com o Home Assistant. Tente de novo.", f"o {bt} ({t1}, {t2})")

            # -- a leitura: sem conexão; de novo em menos de 3 s, sem ler
            r = await pg.evaluate("""async () => { window.RESP = {'GET api/integracoes': 'cai'}; ECO_T.carregaShopee(true); await dorme(100); const a = st('fontesSt');
              window.PEDIDOS = []; ECO_T.carregaShopee(); await dorme(50); const n = window.PEDIDOS.length, bt = () => document.querySelectorAll('#fontesSt + .row-form [data-tenta="integ"]');
              const b1 = bt().length; bt()[0].click(); await dorme(100); const b2 = bt().length; window.RESP = {'GET api/integracoes': {ok: true, j: {}}}; bt()[0].click(); await dorme(100);
              return [a, n, b1, b2, bt().length]; }""")
            check(r == ["Sem conexão com o Home Assistant.", 0, 1, 1, 0], f"a leitura sem conexão, a segunda leitura e o Tentar de novo, que sai com a resposta ({r})")

            # -- o que cada uma diz, ligada ou desligada
            it = await pg.evaluate("""() => { const T = ECO_T, e = T.estado, c0 = e.categorias.slice(), m0 = e.online.marketplaces.slice(), r = [];
              const pinta = (integ) => { T.INTEG = integ; T.pintaIntegSt(); return [st('iSt'), st('shSt'), st('alSt')]; };
              const lig = {shopee: {app_id: '1', tem_senha: true}, instagram: {tem_chave: true, usuario: 'loja.exemplo'}, aliexpress: {app_key: 'a', tem_senha: true}};
              e.online.marketplaces = ['shopee']; r.push(pinta(lig));
              e.online.marketplaces = ['shopee', 'aliexpress']; r.push(pinta(lig));
              e.categorias = ['mercados']; r.push(pinta(lig));
              e.categorias = c0; r.push(pinta({}));
              e.online.marketplaces = []; r.push(pinta({instagram: {tem_chave: true}}));
              r.push(pinta(lig));
              T.INTEG = null; T.pintaIntegSt(); e.online.marketplaces = m0; e.categorias = c0; return r; }""")
            check(it[0] == ["Ligado com a conta @loja.exemplo: os encartes postados pelas lojas entram na busca.", "Ligada. Os preços da Shopee vêm direto da Shopee.",
                            "Ligado, mas o AliExpress está desmarcado em Mais › Lojas › Online."], f"todas ligadas ({it[0]})")
            check(it[1][2] == "Ligado. Os preços do AliExpress vêm direto do AliExpress.", f"o AliExpress marcado ({it[1]})")
            check(it[2][1] == "Ligada. Para os preços, marque Online em Configurações › Casa." and it[2][2] == "Ligado. Para os preços, marque Online em Configurações › Casa.", f"sem a aba Online ({it[2]})")
            check(it[3] == ["Desligado.", "Desligada: a Shopee entra pela busca com IA.", "Desligado: o AliExpress entra pela busca com IA."], f"desligadas, com a IA ({it[3]})")
            check(it[4] == ["Ligado: os encartes postados pelas lojas entram na busca.", "Desligada.", "Desligado."], f"desmarcadas ({it[4]})")
            check(it[5][1] == "Ligada, mas a Shopee está desmarcada em Mais › Lojas › Online.", f"a Shopee desmarcada, com as chaves ({it[5]})")
            # 1.153.0 (EC-R45): o SerpApi diz de onde vêm os preços agora: a Amazon e o Mercado Livre precisam da aba Online e de estar
            # marcados em Mais › Lojas › Online; o Google Shopping, não
            sp = await pg.evaluate("""() => { const T = ECO_T, e = T.estado, c0 = e.categorias.slice(), m0 = e.online.marketplaces.slice(), r = [];
              const pinta = (sp, mk, cats) => { T.INTEG = {serpapi: sp}; e.online.marketplaces = mk; e.categorias = cats || c0; T.pintaIntegSt(); r.push([st('spSt'), document.getElementById('spSt').className]); };
              const tudo = {tem_chave: true, amazon: true, shopping: true, ml: true}, dois = ['amazon', 'mercadolivre'];
              pinta(tudo, dois); pinta(tudo, ['amazon']); pinta(tudo, dois, ['mercados']); pinta({tem_chave: true, amazon: true, shopping: false, ml: true}, []); pinta({tem_chave: true, amazon: false, shopping: false, ml: true}, []);
              pinta({tem_chave: true, amazon: true, shopping: false, ml: false}, dois, ['mercados']); pinta({tem_chave: true, amazon: false, shopping: false, ml: false}, dois);
              pinta({tem_chave: false}, dois); pinta({tem_chave: false}, ['amazon']); pinta({tem_chave: false}, []);
              T.INTEG = null; e.online.marketplaces = m0; e.categorias = c0; return r; }""")
            check([x[0] for x in sp] == ["Ligado: Amazon, Google Shopping e Mercado Livre.", "Ligado: Amazon e Google Shopping.", "Ligado: Google Shopping.",
                                         "Ligado. Para os preços, marque a Amazon e o Mercado Livre em Mais › Lojas › Online.", "Ligado. Para os preços, marque o Mercado Livre em Mais › Lojas › Online.",
                                         "Ligado. Para os preços, marque Online em Configurações › Casa.", "Ligado, mas nenhuma busca está marcada abaixo.",
                                         "Desligado: a Amazon e o Mercado Livre entram pela busca com IA.", "Desligado: a Amazon entra pela busca com IA.", "Desligado."], f"o que o SerpApi diz ({sp})")
            check([x[1] for x in sp] == ["ia-st ok"] * 3 + ["ia-st"] * 7, f"a bolinha acesa só com algum preço vindo ({[x[1] for x in sp]})")
            # ligar uma das lojas do SerpApi a marca nas Lojas; o servidor que recusa e a rede que cai
            mk = await pg.evaluate("""async () => { const e = ECO_T.estado, m0 = e.online.marketplaces.slice(), ml = document.getElementById('spMl'), am = document.getElementById('spAmazon'), r = [];
              const muda = async (el, on, resp) => { window.RESP = {'PUT api/integracoes': resp}; el.checked = on; el.dispatchEvent(new Event('change')); await dorme(120); r.push([e.online.marketplaces.slice(), st('spSt')]); };
              const ok = {ok: true, j: {serpapi: {tem_chave: true, amazon: true, shopping: true, ml: true}}};
              e.online.marketplaces = ['shopee']; await muda(ml, true, ok); await muda(am, true, ok); e.online.marketplaces = ['shopee']; await muda(ml, false, ok);
              await muda(ml, true, {ok: false, j: {}}); await muda(ml, true, 'cai'); e.online.marketplaces = m0; return r; }""")
            check([x[0] for x in mk] == [["shopee", "mercadolivre"], ["shopee", "mercadolivre", "amazon"], ["shopee"], ["shopee"], ["shopee"]], f"ligar marca nas Lojas; desligar não mexe lá ({mk})")
            check(mk[3][1] == "Não consegui salvar. Tente de novo." and mk[4][1] == "Sem conexão com o Home Assistant.", f"recusado e sem conexão ({mk[3:]})")
            # o campo da chave guardada: o foco limpa, sair sem escrever volta
            fo = await pg.evaluate("""() => { ECO_T.guardado('gKey', true); const k = document.getElementById('gKey'); k.dispatchEvent(new Event('focus')); const a = k.value;
              k.dispatchEvent(new Event('blur')); return [a, k.value === ECO_T.OCULTO]; }""")
            check(fo == ["", True], f"o campo da chave guardada ({fo})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
