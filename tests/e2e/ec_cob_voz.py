# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os caminhos do microfone (o Falar da Minha lista
# e o microfone da Conversa) que o ec_voz e o ec_chat não passam: o Gravador com um microfone de mentira (a taxa do
# navegador reamostrada, o áudio suspenso, a taxa recusada), o que cada erro do microfone diz, a fala curta demais, a
# transcrição recusada, a leitura que não começa, o texto vazio, o Cancelar, a Conversa fechada enquanto abre e o Voltar
# do celular gravando. Pelo window.ECO_T (por_dentro.py), com o getUserMedia, o AudioContext e o fetch das rotas de voz
# de mentira; nenhum som de verdade.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [categoria("mercados", [("merc-azul", "Mercado Azul", 0.8)])], "lista": []}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "usar_ia": True, "ia": {"entidade": "ai_task.exemplo"}, "lista": [{"produto": "Arroz de Exemplo"}]}

# o microfone de mentira: o getUserMedia (ou o erro pedido), o AudioContext a 48 kHz (o primeiro recusa a taxa e começa
# suspenso) e o fetch das rotas api/voz e api/ler-lista com o que está em window.VOZ_RESP
FALSO = """() => {
  window.MIC_ERRO = null; window.VOZ_RESP = {};
  Object.defineProperty(navigator, 'mediaDevices', {configurable: true, value: {getUserMedia: () => window.MIC_ERRO
    ? Promise.reject(Object.assign(new Error('falso'), {name: window.MIC_ERRO}))
    : Promise.resolve({getTracks: () => [{stop() {}}]})}});
  let n = 0;
  window.AudioContext = function (o) { if (o && n++ === 0) throw new Error('taxa'); this.sampleRate = 48000; this.state = 'suspended'; this.destination = {}; };
  AudioContext.prototype.resume = function () { this.state = 'running'; return Promise.reject(new Error('não')); };
  AudioContext.prototype.close = function () { this.state = 'closed'; return Promise.resolve(); };
  AudioContext.prototype.createMediaStreamSource = () => ({connect() {}, disconnect() {}});
  AudioContext.prototype.createScriptProcessor = () => ({connect() {}, disconnect() { throw new Error('já'); }});
  const f0 = window.fetch;
  window.fetch = (u, o) => { u = String(u); const k = ['api/voz', 'api/ler-lista'].filter((x) => u.indexOf(x) >= 0)[0]; if (!k) return f0(u, o);
    const r = window.VOZ_RESP[k] || {ok: true, j: {}}; if (r === 'cai') return Promise.reject(new TypeError('Failed to fetch'));
    return Promise.resolve({ok: r.ok, json: () => r.ruim ? Promise.reject(new Error('json')) : Promise.resolve(r.j)}); };
  // fala por s segundos no gravador g
  window.fala = (g, s) => { const d = new Float32Array(4096).fill(0.2); for (let i = 0; i < Math.ceil(48000 * s / 4096); i++) g.no.onaudioprocess({inputBuffer: {getChannelData: () => d}}); };
  window.msg = () => document.getElementById('fotoMsg').textContent;
  window.ouvindo = () => document.getElementById('chatOuvindo').textContent;
  return true; }"""


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)
            await pg.evaluate(FALSO)

            # -- o que cada erro do microfone diz
            em = await pg.evaluate("""() => ['NotAllowedError', 'SecurityError', 'NotFoundError', 'OverconstrainedError', 'NotReadableError', 'NoApi', 'Outro'].map((n) =>
              ECO_T.erroMicrofone({name: n, message: n === 'Outro' ? 'quebrou' : ''})).concat([ECO_T.erroMicrofone(null), ECO_T.erroMicrofone({name: 'X'})])""")
            check(em[0] == "O microfone está bloqueado para o Home Assistant. Libere no cadeado ao lado do endereço ou, no celular, nas permissões do app." and em[1] == em[0] and em[2] == em[3] == "Não achei um microfone neste aparelho.", f"os erros ({em[:4]})")
            check(em[4].startswith("O microfone está sendo usado") and em[5] == "O microfone só funciona com o Home Assistant num endereço seguro (https), como o do Home Assistant Cloud." and em[6] == "Não consegui abrir o microfone. Tente de novo.",
                  f"os erros ({em[4:7]})")
            check(em[7] == em[8] == "Não consegui abrir o microfone. Tente de novo.", f"sem o erro ({em[7:]})")
            sa = await pg.evaluate("""async () => { const d = Object.getOwnPropertyDescriptor(navigator, 'mediaDevices');
              Object.defineProperty(navigator, 'mediaDevices', {configurable: true, value: undefined});
              let r; try { await new ECO_T.Gravador().start(); r = 'abriu'; } catch (e) { r = e.name; }
              Object.defineProperty(navigator, 'mediaDevices', d); return r; }""")
            check(sa == "NoApi", f"sem o getUserMedia ({sa})")

            # -- o Falar: a fala curta, a reamostragem, a transcrição recusada e a leitura que não começa
            r = await pg.evaluate("""async () => { const T = ECO_T; T.abreFoto('voz'); T.comecaFala(); await dorme(60);
              const g = T.GRAV, r = [T.vozRec, g.taxa]; fala(g, 0.1); T.terminaFala(); r.push(msg(), T.vozRec); return r; }""")
            check(r == ["on", 48000, "Não ouvi nada. Toque no microfone e fale.", "off"], f"a fala curta demais ({r})")
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [];
              for (const resp of [{ok: false, j: {erro: 'Sem fala para texto de exemplo.'}}, {ok: false, ruim: true}, 'cai']) {
                VOZ_RESP = {'api/voz': resp}; T.abreFoto('voz'); T.comecaFala(); await dorme(60); const g = T.GRAV; fala(g, 1);
                const pcm = g.stop(); g.pedacos = [new Float32Array(48000)]; g.total = 48000; g.stop = () => pcm; T.terminaFala(); await dorme(80); r.push(msg(), pcm.length); }
              VOZ_RESP = {'api/voz': {ok: true, j: {texto: 'Leite de exemplo'}}, 'api/ler-lista': {ok: false, j: {}}};
              T.abreFoto('voz'); T.comecaFala(); await dorme(60); fala(T.GRAV, 1); T.terminaFala(); await dorme(80);
              r.push(msg(), document.getElementById('vozOuvido').textContent);
              VOZ_RESP['api/ler-lista'] = {ok: false, ruim: true}; T.abreFoto('voz'); T.comecaFala(); await dorme(60); fala(T.GRAV, 1); T.terminaFala(); await dorme(80);
              r.push(msg()); return r; }""")
            check(r[0] == "Sem fala para texto de exemplo." and r[1] == 16384 and r[2] == "Não consegui transcrever. Tente de novo.", f"a transcrição recusada ({r[:3]})")
            check(r[4] == "Sem conexão com o Home Assistant. Tente de novo.", f"a transcrição sem conexão ({r[4]})")
            check(r[6] == "Não consegui enviar. Tente de novo." and "Leite de exemplo" in r[7] and r[8] == "Não consegui enviar. Tente de novo.", f"a leitura que não começa ({r[6:]})")
            # o microfone que não abre; o Falar com outro já gravando; a caixa fechada enquanto abre; o Voltar gravando
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [];
              MIC_ERRO = 'NotFoundError'; T.abreFoto('voz'); T.comecaFala(); await dorme(60); r.push(msg(), T.GRAV); MIC_ERRO = null;
              T.comecaFala(); const g = T.GRAV; T.comecaFala(); r.push(T.GRAV === g); await dorme(60);
              T.pararFala(); r.push(T.GRAV, T.vozRec);
              T.comecaFala(); document.getElementById('vozBox').hidden = true; await dorme(60); r.push(T.GRAV);
              T.abreFoto('voz'); T.comecaFala(); await dorme(60); const a = !!T.GRAV; history.back(); await dorme(150); r.push(a, T.GRAV, T.vozRec);
              T.terminaFala(); return r; }""")
            check(r[0] == "Não achei um microfone neste aparelho." and r[1] is None, f"o microfone que não abre ({r[:2]})")
            check(r[2] is True and r[3] is None and r[4] == "off" and r[5] is None, f"gravando, outro Falar nada faz; parar; a caixa fechada ({r[2:6]})")
            check(r[6] is True and r[7] is None and r[8] == "off", f"o Voltar gravando só para ({r[6:]})")

            # -- o microfone da Conversa
            r = await pg.evaluate("""async () => { const T = ECO_T, C = T.CHAT, r = []; T.abreChat(); await dorme(50);
              T.comecaVozChat(); await dorme(60); r.push(C.voz, ouvindo()); fala(C.grav, 0.1); T.terminaVozChat(); r.push(ouvindo(), C.voz);
              for (const resp of [{ok: true, j: {texto: '  '}}, {ok: false, j: {}}, {ok: false, ruim: true, j: {}}, 'cai', {ok: true, j: {texto: 'Onde fica mais barato?'}}]) {
                VOZ_RESP = {'api/voz': resp}; T.comecaVozChat(); await dorme(60); fala(C.grav, 1); T.terminaVozChat(); await dorme(80); r.push(ouvindo()); }
              const t = document.getElementById('chatTxt'); r.push(t.value);
              VOZ_RESP = {'api/voz': {ok: true, j: {texto: 'e o café'}}}; T.comecaVozChat(); await dorme(60); fala(C.grav, 1); T.terminaVozChat(); await dorme(80); r.push(t.value);
              t.value = ''; return r; }""")
            check(r[:4] == ["on", "Ouvindo… toque no microfone quando terminar.", "Não ouvi nada. Toque no microfone e fale.", "off"], f"a fala curta na Conversa ({r[:4]})")
            check(r[4] == "Não entendi. Tente de novo." and r[5] == r[6] == "Não consegui transcrever. Tente de novo." and r[7].startswith("Sem conexão"), f"a transcrição na Conversa ({r[4:8]})")
            check(r[8] == "" and r[9] == "Onde fica mais barato?" and r[10] == "Onde fica mais barato? e o café", f"o texto na caixa ({r[8:]})")
            r = await pg.evaluate("""async () => { const T = ECO_T, C = T.CHAT, r = [];
              MIC_ERRO = 'NotReadableError'; T.comecaVozChat(); await dorme(60); r.push(ouvindo(), C.voz); MIC_ERRO = null;
              T.comecaVozChat(); await dorme(60); document.getElementById('chatMicX').click(); r.push(C.grav, C.voz, ouvindo());
              document.getElementById('chatMicX').click();
              T.comecaVozChat(); const g = C.grav; T.comecaVozChat(); r.push(C.grav === g); C.aberto = false; await dorme(60); r.push(C.grav, C.voz); C.aberto = true;
              T.comecaVozChat(); await dorme(60); history.back(); await dorme(150); r.push(C.grav, C.voz);
              if (!C.aberto) { T.abreChat(); await dorme(50); }
              document.getElementById('chatMic').click(); await dorme(60); r.push(C.voz); document.getElementById('chatMic').click(); await dorme(30); r.push(C.voz);
              T.fechaChat(); await dorme(100); return r; }""")
            check(r[0].startswith("O microfone está sendo usado") and r[1] == "off", f"o microfone que não abre na Conversa ({r[:2]})")
            check(r[2:5] == [None, "off", ""], f"o Cancelar ({r[2:5]})")
            check(r[5] is True and r[6] is None and r[7] == "off", f"gravando, outro nada faz; a Conversa fechada enquanto abre ({r[5:8]})")
            check(r[8] is None and r[9] == "off" and r[10] == "on" and r[11] == "off", f"o Voltar gravando; o botão do microfone ({r[8:]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
