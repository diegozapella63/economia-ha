# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): caminhos da Conversa que o ec_chat e o
# ec_cob_chat não passam: a Nova conversa esperando a resposta, o Vale a pena? sem o preço de antes e com o frete (grátis
# e pago), a mensagem vazia, pedir sem mensagem minha, a IA que recusa com o motivo e a resposta vazia, o texto vazio na
# tela, o Tirar foto e o Escolher fotos pelo seletor, a câmera com o Voltar do clipe pendente, a ação já feita e o Buscar
# sem o CEP. Pelo window.ECO_T; tudo inventado.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [categoria("mercados", [("merc-azul", "Mercado Azul", 0.8)])],
           "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "usar_ia": True, "ia": {"entidade": "ai_task.exemplo"}, "lista": [{"produto": "Arroz de Exemplo"}]}

MOCK = """() => { const f0 = window.fetch; window.R = {}; window.CORPOS = [];
  window.fetch = (u, o) => { const k = ((o && o.method) || 'GET') + ' ' + String(u).replace(/\\?.*/, ''); const r = window.R[k]; if (!r) return f0(u, o);
    if (o && o.body) CORPOS.push(o.body);
    return new Promise((ok) => setTimeout(() => ok({ok: r.ok, json: () => Promise.resolve(r.j)}), 10)); };
  return true; }"""


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            pg.on("filechooser", lambda fc: None)
            await por_dentro(pg, app.url)
            await pg.evaluate(MOCK)

            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], ult = () => T.CHAT.msgs[T.CHAT.msgs.length - 1] || {};
              T.abreChat(); await dorme(100); T.CHAT.msgs = [{de: 'eu', texto: 'Oi'}]; T.CHAT.esperando = true; document.getElementById('chatNova').click(); r.push(T.CHAT.msgs.length); T.CHAT.esperando = false;
              R['POST api/chat'] = {ok: true, j: {resposta: 'Vale.'}};
              T.CHAT.msgs = []; T.avaliaOferta({produto: 'Arroz de Exemplo', preco_oferta: 18, rede: 'merc-azul', frete: 0}); await dorme(100); r.push(T.CHAT.msgs[0].texto);
              T.avaliaOferta({produto: 'Arroz de Exemplo', preco_oferta: 18, rede: 'merc-azul', frete: 5}); await dorme(100); r.push(T.CHAT.msgs[T.CHAT.msgs.length - 2].texto);
              const n = T.CHAT.msgs.length; T.enviaChat(null); r.push(T.CHAT.msgs.length === n);
              T.CHAT.msgs = []; T.pedeChat(); r.push(T.CHAT.esperando);
              T.CHAT.msgs = [{de: 'ia', texto: 'Olá'}]; R['POST api/chat'] = {ok: true, j: {}}; T.pedeChat(); await dorme(100); r.push(JSON.parse(CORPOS[CORPOS.length - 1]).web, ult().texto);
              R['POST api/chat'] = {ok: false, j: {erro: 'A IA de exemplo recusou.'}}; T.enviaChat('Oi de novo'); await dorme(100); r.push(ult().de, ult().texto);
              r.push(T.fmtChat(null)); delete R['POST api/chat']; T.CHAT.msgs = []; T.pintaChat(); return r; }""")
            check(r[0] == 1, "a Nova conversa esperando a resposta não apaga")
            check(r[1] == "Vale a pena? Arroz de Exemplo, R$ 18,00 no Mercado Azul, frete grátis.", f"o Vale a pena? com o frete grátis ({r[1]})")
            check(r[2] == "Vale a pena? Arroz de Exemplo, R$ 18,00 no Mercado Azul, frete R$ 5,00.", f"com o frete pago ({r[2]})")
            check(r[3] is True and r[4] is False and r[5] is False and r[6] == "", f"vazia; sem mensagens; sem mensagem minha ({r[3:7]})")
            check(r[7] == "erro" and r[8] == "A IA de exemplo recusou." and r[9] == "", f"a IA recusa; o texto vazio ({r[7:]})")

            # -- os seletores de arquivo, a câmera com o Voltar pendente, a ação feita, o Buscar sem CEP
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [];
              T.escolheArqChat('camera'); const c = [...document.querySelectorAll('body > input[type=file]')].pop(); r.push(c.getAttribute('capture'), c.accept); c.remove();
              T.escolheArqChat('fotos'); const f = [...document.querySelectorAll('body > input[type=file]')].pop(); r.push(f.multiple); f.remove();
              T.OV_VOLTA = true; T.OV_DEPOIS = null; const b = document.createElement('button'); b.dataset.chatOp = 'camera'; document.getElementById('chatMenu').appendChild(b); b.click();
              r.push(typeof T.OV_DEPOIS); T.OV_VOLTA = false; T.OV_DEPOIS = null; b.remove();
              T.CHAT.msgs = [{de: 'ia', texto: 'Sugiro:', acoes: [{tipo: 'buscar', produto: 'Arroz de Exemplo'}, {tipo: 'comprei', produto: 'Arroz de Exemplo', feito: true}]}]; T.pintaChat();
              const bs = document.querySelectorAll('#chatMsgs [data-chat-a]'); r.push(bs.length);
              const c0 = T.estado.cep; T.estado.cep = ''; bs[0].click(); await dorme(100); r.push(T.CHAT.aberto, T.ui.maisTela); T.estado.cep = c0;
              const fe = document.createElement('button'); fe.dataset.chatA = '1'; fe.dataset.chatM = '0'; document.getElementById('chatMsgs').appendChild(fe); fe.click();
              T.irPara('lista'); T.CHAT.msgs = []; return r; }""")
            check(r[0] == "environment" and r[1] == "image/*" and r[2] is True, f"o Tirar foto e o Escolher fotos pelo seletor ({r[:3]})")
            check(r[3] == "function", f"a câmera espera o Voltar do clipe ({r[3]})")
            check(r[4] >= 1 and r[5] is False, f"o Buscar sem o CEP fecha a Conversa ({r[4:]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
