# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os caminhos da câmera do app (o Código de barras
# e o Tirar foto da Conversa) e do leitor de código que o ec_codigo e o ec_chat não passam: a câmera de mentira (um canvas
# que vira vídeo), o leitor do navegador que falha, que não acha e que acha, a câmera recusada ou quebrada (nos dois
# modos), o Esc e o Voltar com a câmera aberta, a foto da Conversa, a câmera sem https, a foto do código lida pelo leitor
# do navegador ou pelo leitor próprio (um EAN-13 desenhado no canvas) e a imagem que não abre. Pelo window.ECO_T
# (por_dentro.py); o código de barras é o de um exemplo de livro (4006381333931).
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [categoria("mercados", [("merc-azul", "Mercado Azul", 0.8)])], "lista": []}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "usar_ia": True, "ia": {"entidade": "ai_task.exemplo"}, "lista": [{"produto": "Arroz de Exemplo"}]}

# a câmera de mentira (um canvas colorido que vira vídeo; window.CAM_ERRO a recusa), o leitor do navegador de mentira
# (window.DET: 'quebra' no new, ou a fila do que cada detect devolve: 'falha' ou a lista) e o EAN-13 desenhado num canvas
FALSO = """() => {
  window.CAM_ERRO = null;
  const md = navigator.mediaDevices || {};
  Object.defineProperty(navigator, 'mediaDevices', {configurable: true, value: {getUserMedia: (c) => {
    if (window.CAM_ERRO) return Promise.reject(Object.assign(new Error('falsa'), {name: window.CAM_ERRO}));
    const cv = document.createElement('canvas'); cv.width = 64; cv.height = 48; const x = cv.getContext('2d');
    setInterval(() => { x.fillStyle = '#' + Math.floor(Math.random() * 0xffffff).toString(16).padStart(6, '0'); x.fillRect(0, 0, 64, 48); }, 50);
    return Promise.resolve(cv.captureStream(20)); }}});
  window.DET = [];
  window.BarcodeDetector = function (o) { FORM = o.formats; if (window.DET === 'quebra' || (window.DET && window.DET.soBarras && FORM.length > 3)) throw new Error('sem formato'); };
  BarcodeDetector.prototype.detect = () => { const r = Array.isArray(window.DET) ? window.DET.shift() : null;
    return r === 'falha' ? Promise.reject(new Error('falhou')) : Promise.resolve(r || []); };
  const L = ['3211', '2221', '2122', '1411', '1132', '1231', '1114', '1312', '1213', '3112'].map((x) => x.split('').map(Number));
  const PAR = ['LLLLLL', 'LLGLGG', 'LLGGLG', 'LLGGGL', 'LGLLGG', 'LGGLLG', 'LGGGLL', 'LGLGLG', 'LGLGGL', 'LGGLGL'];
  const mod = (w, bar) => w.map((n, i) => String((i % 2 === 0) === bar ? 1 : 0).repeat(n)).join('');
  window.ean13 = (cod) => { const d = cod.split('').map(Number), p = PAR[d[0]];
    let m = '101'; for (let i = 1; i <= 6; i++) m += mod(p[i - 1] === 'L' ? L[d[i]] : L[d[i]].slice().reverse(), false);
    m += '01010'; for (let i = 7; i <= 12; i++) m += mod(L[d[i]], true); m += '101';
    const u = 4, cv = document.createElement('canvas'); cv.width = m.length * u + 80; cv.height = 160; const x = cv.getContext('2d');
    x.fillStyle = '#fff'; x.fillRect(0, 0, cv.width, cv.height); x.fillStyle = '#000';
    for (let i = 0; i < m.length; i++) if (m[i] === '1') x.fillRect(40 + i * u, 10, u, 140);
    return cv; };
  window.blob = (cv, tipo = 'image/png') => new Promise((ok) => cv.toBlob(ok, tipo));
  window.msgCod = () => document.getElementById('codMsg').textContent;
  return true; }"""


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            pg.on("filechooser", lambda fc: None)
            await por_dentro(pg, app.url)
            await pg.evaluate(FALSO)

            # -- o leitor do navegador: falha, não acha e acha (o UPC-A de 12 vira 13)
            r = await pg.evaluate("""async () => { const T = ECO_T, f0 = window.fetch;
              window.fetch = (u, o) => String(u).indexOf('produto-por-codigo') >= 0 ? Promise.resolve({json: () => Promise.resolve({ok: false})}) : f0(u, o);
              DET = ['falha', [], [{rawValue: '123'}], [{rawValue: '036000291452'}]]; T.abreCodLeitura && T.abreCodLeitura();
              T.abreCam('codigo'); await dorme(400); const a = !document.getElementById('codCamUI').hidden;
              for (let i = 0; i < 30 && T.CAM; i++) await dorme(150);
              window.fetch = f0; return [a, T.CAM, document.getElementById('codNum').value, document.getElementById('codCamUI').hidden]; }""")
            check(r == [True, None, "0036000291452", True], f"o leitor do navegador falha, não acha e acha ({r})")
            # o leitor que não abre: a câmera fica, sem ler; o X fecha
            r = await pg.evaluate("""async () => { const T = ECO_T; DET = 'quebra'; T.abreCam('codigo'); await dorme(300); const a = !!T.CAM && !T.CAM.timer;
              document.getElementById('codCamX').click(); T.fechaCam(); return [a, T.CAM]; }""")
            check(r == [True, None], f"sem o leitor do navegador, a câmera abre; o X fecha ({r})")
            # o Esc e o Voltar com a câmera aberta
            r = await pg.evaluate("""async () => { const T = ECO_T; DET = []; T.abreCam('codigo'); await dorme(300);
              document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape'})); await dorme(100); const a = T.CAM;
              T.abreCam('codigo'); await dorme(300); history.back(); await dorme(200); return [a, T.CAM]; }""")
            check(r == [None, None], f"o Esc e o Voltar fecham ({r})")
            # a câmera recusada e quebrada, nos dois modos
            r = await pg.evaluate("""async () => { const T = ECO_T, t = document.getElementById('toast'), r = [];
              for (const e of ['NotAllowedError', 'NotReadableError']) { CAM_ERRO = e; T.abreCam('codigo'); await dorme(80); r.push(msgCod(), document.getElementById('codGal').hidden);
                t.hidden = true; T.abreCam('chat'); await dorme(80); r.push(t.textContent); }
              CAM_ERRO = null; return r; }""")
            check(r[0] == "Sem permissão para usar a câmera. Libere a câmera para o app do Home Assistant nas configurações do celular, ou escolha uma foto." and r[1] is False and r[2] == "Sem permissão para usar a câmera. Libere a câmera para o app do Home Assistant nas configurações do celular, ou escolha uma foto.",
                  f"a câmera recusada ({r[:3]})")
            check(r[3] == "Não consegui abrir a câmera. Você pode escolher uma foto." and r[5] == "Não consegui abrir a câmera. Você pode escolher uma foto.", f"a câmera quebrada ({r[3:]})")

            # -- a foto da Conversa: o botão antes do vídeo nada faz; depois, a foto vai para os anexos
            r = await pg.evaluate("""async () => { const T = ECO_T; T.CHAT.arqs = []; T.abreCam('chat'); await dorme(30);
              const v = document.getElementById('codVideo'); const w0 = v.videoWidth; if (!w0) document.getElementById('codCamFoto').click();
              for (let i = 0; i < 20 && !v.videoWidth; i++) await dorme(100);
              const r = [document.getElementById('codCamUI').classList.contains('livre'), document.getElementById('codCamGal').hidden];
              document.getElementById('codCamFoto').click(); await dorme(600);
              // 1.89.0: a câmera fica aberta para a próxima foto, com quantas; o Pronto fecha
              r.push(!!T.CAM, document.getElementById('codCamDica').textContent, !document.getElementById('codCamPronto').hidden);
              document.getElementById('codCamPronto').click(); await dorme(100);
              r.push(T.CAM, T.CHAT.arqs.map((a) => a.nome)); T.CHAT.arqs = []; T.pintaArqs(); return r; }""")
            check(r == [True, True, True, "1 foto. Tire outra ou toque em Pronto.", True, None, ["Foto 1.jpg"]], f"a foto da Conversa ({r})")
            # 1.89.0: a sexta foto fecha a câmera sozinha (a conta não espera a foto ser lida)
            r = await pg.evaluate("""async () => { const T = ECO_T; T.CHAT.arqs = [1, 2, 3, 4].map((i) => ({nome: 'F' + i, pdf: false, b64: 'x'}));
              T.abreCam('chat'); const v = document.getElementById('codVideo'); for (let i = 0; i < 20 && !v.videoWidth; i++) await dorme(100);
              const b = document.getElementById('codCamFoto'); b.click(); const a = !!T.CAM; b.click(); await dorme(600);
              const r = [a, T.CAM, T.CHAT.arqs.map((x) => x.nome).slice(4)]; T.CHAT.arqs = []; T.pintaArqs(); return r; }""")
            check(r == [True, None, ["Foto 5.jpg", "Foto 6.jpg"]], f"a sexta foto fecha a câmera ({r})")
            # a foto do código pela câmera: vai para o leitor
            r = await pg.evaluate("""async () => { const T = ECO_T, l0 = T.leFotoCodigo; let lido = null; T.leFotoCodigo = (bl) => { lido = bl && bl.type; };
              DET = []; T.abreCam('codigo'); const v = document.getElementById('codVideo'); for (let i = 0; i < 20 && !v.videoWidth; i++) await dorme(100);
              document.getElementById('codCamFoto').click(); await dorme(500); T.leFotoCodigo = l0; return [lido, T.CAM]; }""")
            check(r == ["image/jpeg", None], f"a foto do código vai para o leitor ({r})")

            # -- sem https: a câmera não abre, a galeria sim
            r = await pg.evaluate("""() => { const T = ECO_T, d = Object.getOwnPropertyDescriptor(navigator, 'mediaDevices');
              Object.defineProperty(navigator, 'mediaDevices', {configurable: true, value: undefined});
              document.getElementById('codFoto').click(); const r = [msgCod(), document.getElementById('codGal').hidden];
              Object.defineProperty(navigator, 'mediaDevices', d); DET = []; document.getElementById('codFoto').click();
              r.push(document.getElementById('codGal').hidden); T.fechaCam(); return r; }""")
            check(r[0] == "" and r[1] is False and r[2] is True, f"sem https ({r})")

            # -- a foto do código: o leitor do navegador, o leitor próprio e a imagem que não abre
            r = await pg.evaluate("""async () => { const T = ECO_T, cv = ean13('4006381333931'), bl = await blob(cv), r = [];
              DET = [[{rawValue: '036000291452'}]]; r.push(await T.lerCodigoFoto(bl));
              DET = [[{rawValue: '1'}]]; r.push(await T.lerCodigoFoto(bl));
              DET = ['falha']; r.push(await T.lerCodigoFoto(bl));
              DET = 'quebra'; r.push(await T.lerCodigoFoto(bl));
              const v = document.createElement('canvas'); v.width = 300; v.height = 200; const x = v.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, 300, 200);
              for (let i = 0; i < 300; i += 7) { x.fillStyle = '#000'; x.fillRect(i, 0, 3, 200); }
              r.push(await T.lerCodigoFoto(await blob(v)));
              r.push(await T.lerCodigoFoto(new Blob(['nao e imagem'], {type: 'image/png'})));
              r.push(T.decodificaEAN(ean13('5901234123457')));
              DET = []; return r; }""")
            check(r[0] == "0036000291452", f"o leitor do navegador ({r[0]})")
            # 1.153.0: o navegador que recusa algum dos códigos novos fica só com os de barras
            f = await pg.evaluate("""async () => { DET = Object.assign([[{rawValue: '036000291452'}]], {soBarras: true});
              const r = [await ECO_T.lerCodigoFoto(await blob(ean13('4006381333931'))), FORM]; DET = []; return r; }""")
            check(f == ["0036000291452", ["ean_13", "ean_8", "upc_a"]], f"sem os formatos novos ({f})")
            check(r[1] == r[2] == r[3] == "4006381333931", f"o leitor próprio, quando o do navegador não lê ({r[1:4]})")
            check(r[4] is None and r[5] is None and r[6] == "5901234123457", f"as listras sem código, a imagem que não abre e outro código ({r[4:]})")
            ea = await pg.evaluate("[ECO_T.eanDe([{rawValue: '036000291452'}]), ECO_T.eanDe([{rawValue: '12'}, {}]), ECO_T.eanDe(null), ECO_T.eanValido('123')]")
            check(ea == ["0036000291452", None, None, False], f"o código lido ({ea})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
