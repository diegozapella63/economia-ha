# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os caminhos da Conversa, do Código de barras e
# da Memória da IA que o ec_chat, o ec_codigo e o ec_memoria não passam: os anexos (o arquivo que não é foto, o PDF grande,
# o limite de fotos, a foto que não abre, a foto sem nome, o PDF que vai sozinho, tirar um), a resposta do exemplo (o
# Compare, o Vale a pena, os arquivos), as ações sugeridas (já na lista, sem lista aberta, de volta do histórico, o item
# que saiu, o Comprei duas vezes, a ação feita), o Editar perguntas, a procura pelo código (o que o servidor responde, sem
# conexão, a resposta de um código antigo) e as frases da Memória sem a data. Pelo window.ECO_T (por_dentro.py); itens,
# códigos e frases inventados.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [categoria("mercados", [("merc-azul", "Mercado Azul", 0.8)])],
           "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "usar_ia": True, "ia": {"entidade": "ai_task.exemplo"},
       "lista": [{"produto": "Arroz de Exemplo"}, {"produto": "Café de Exemplo"}],
       "historico": [{"produto": "Feijão de Exemplo", "compras": ["2026-10-01"], "saiu": "2026-10-02"}]}

# o aviso (toast) depois de uma função assíncrona
AVISO = """() => { window.aviso = async (f, ms = 200) => { const t = document.getElementById('toast'); await quieto(); t.hidden = true; t.textContent = '';
  const r = await f(); await dorme(ms); await quieto(); return [t.hidden ? '' : t.textContent.trim(), r]; };
  window.png = () => new Promise((ok) => { const c = document.createElement('canvas'); c.width = 4; c.height = 4; c.toBlob(ok, 'image/png'); });
  return true; }"""

# o fetch do api/produto-por-codigo troca pela resposta pedida (ou cai)
CODIGO = """async ([ean, resp]) => { const f0 = window.fetch;
  window.fetch = (u, o) => { if (String(u).indexOf('produto-por-codigo') < 0) return f0(u, o);
    if (resp === 'cai') return Promise.reject(new TypeError('Failed to fetch'));
    if (resp === 'outro') { ECO_T.COD.ean = '0000000000000'; return Promise.resolve({json: () => Promise.resolve({ok: true, nome: 'X'})}); }
    return Promise.resolve({json: () => Promise.resolve(resp)}); };
  document.getElementById('codRes').hidden = true; document.getElementById('codNome').value = '';
  try { ECO_T.procuraCodigo(ean); await dorme(150); } finally { window.fetch = f0; }
  return [document.getElementById('codMsg').textContent, document.getElementById('codRes').hidden, document.getElementById('codNome').value]; }"""


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)
            await pg.evaluate(AVISO)

            # -- os anexos da Conversa
            a = await pg.evaluate("""async () => { const T = ECO_T, C = T.CHAT, r = []; C.arqs = [];
              r.push(await aviso(() => T.poeArqs([new File(['oi'], 'nota.txt', {type: 'text/plain'})])));
              r.push(await aviso(() => T.poeArqs([new File([new ArrayBuffer(16 * 1024 * 1024)], 'grande.pdf', {type: 'application/pdf'})])));
              r.push(await aviso(() => T.poeArqs([new File(['%PDF-1.4'], 'Nota.PDF', {type: ''})]), 300)); r.push(C.arqs.map((x) => x.nome + ':' + x.pdf));
              const img = await png(); r.push(await aviso(() => T.poeArqs([img]), 400)); r.push(C.arqs.map((x) => x.nome + ':' + x.pdf));
              r.push(await aviso(() => T.poeArqs([new File(['nao e foto'], 'ruim.jpg', {type: 'image/jpeg'})]), 400));
              C.arqs = Array.from({length: T.CHAT_MAX_ARQ}, (_, i) => ({nome: 'F' + i + '.jpg', pdf: false, b64: 'x'}));
              r.push(await aviso(() => T.poeArqs([img])));
              T.pintaArqs(); const rm = document.querySelector('#chatArqs [data-chat-arq-rm="0"]'); if (rm) rm.click(); r.push(C.arqs.length, T.CHAT_MAX_ARQ);
              C.arqs = []; T.pintaArqs(); return r; }""")
            check(a[0][0] == "Escolha uma foto ou um PDF." and a[1][0] == "O arquivo passa de 15 MB. Escolha um menor.", f"o que não é foto; o PDF grande ({a[:2]})")
            check(a[3] == ["Nota.PDF:true"] and a[5] == ["Nota.PDF:true", "Foto 2.jpg:false"], f"o PDF; 1.89.0: a foto sem nome fica junto do PDF ({a[3]}, {a[5]})")
            check(a[6][0] == "Não consegui abrir essa foto. Use JPG ou PNG.", f"a foto que não abre ({a[6]})")
            check(a[7][0] == f"Até {a[9]} arquivos por mensagem." and a[8] == a[9] - 1, f"o limite de fotos; tirar uma ({a[7:]})")

            # -- a resposta do exemplo
            ex = await pg.evaluate("""() => { const T = ECO_T, C = T.CHAT, m0 = C.msgs, e0 = C.envArqs, l0 = T.estado.lista, r = [];
              C.msgs = [{de: 'eu', texto: 'Compare os dois', web: true}]; r.push(T.exemploChat().resposta);
              C.msgs = [{de: 'eu', texto: 'Vale a pena? Café', web: true}]; r.push(T.exemploChat().resposta);
              C.msgs = [{de: 'eu', texto: 'Olha'}]; C.envArqs = [{}, {}]; r.push(T.exemploChat().resposta); C.envArqs = [{}]; r.push(T.exemploChat().resposta);
              C.envArqs = []; T.estado.lista = ['Detergente 500 ml', 'Papel toalha', 'Sabonete'].map((p) => ({produto: p, compras: []}));
              r.push(T.exemploChat().acoes.map((x) => x.tipo));
              C.msgs = m0; C.envArqs = e0; T.estado.lista = l0; return r; }""")
            check(ex[0].startswith("No Home Assistant, a sua IA compara") and ex[1].startswith("Depende."), f"o Compare e o Vale a pena ({ex[:2]})")
            check("os 2 arquivos" in ex[2] and "o arquivo (" in ex[3] and ex[4] == ["abrir"], f"os arquivos; tudo já na lista ({ex[2:]})")
            # o Vale a pena sem a IA não abre nada; o enviar sem texto nada faz
            r = await pg.evaluate("""() => { const T = ECO_T, ia = T.estado.usar_ia; T.estado.usar_ia = false;
              T.avaliaOferta({produto: 'Café', preco_oferta: 10, rede: 'merc-azul'}); const a = T.CHAT.aberto; T.estado.usar_ia = ia;
              const n = T.CHAT.msgs.length; T.enviaChat('   '); return [!!a, T.CHAT.msgs.length === n]; }""")
            check(r == [False, True], f"o Vale a pena sem a IA; enviar vazio ({r})")

            # -- as ações sugeridas
            ac = await pg.evaluate("""async () => { const T = ECO_T, r = [];
              r.push(await aviso(async () => T.fazAcaoChat({tipo: 'por_na_lista', produto: 'arroz de exemplo'})));
              r.push(await aviso(async () => T.fazAcaoChat({tipo: 'por_na_lista', produto: 'Feijão de Exemplo'})));
              r.push(await aviso(async () => T.fazAcaoChat({tipo: 'tirar_da_lista', produto: 'Nada de Exemplo'})));
              r.push(await aviso(async () => T.fazAcaoChat({tipo: 'comprei', produto: 'Café de Exemplo'})));
              r.push(await aviso(async () => T.fazAcaoChat({tipo: 'comprei', produto: 'Café de Exemplo'})));
              const cafe = T.estado.lista.find((x) => x.produto === 'Café de Exemplo'); r.push(cafe.compras.length);
              r.push(await aviso(async () => T.fazAcaoChat({tipo: 'outra', produto: 'Café de Exemplo'})));
              T.estado.opcoes.listas = true; T.estado.listas = [{id: 'a', nome: 'A'}]; T.ui.listaAtual = '';
              r.push(await aviso(async () => T.fazAcaoChat({tipo: 'por_na_lista', produto: 'Leite de Exemplo'})));
              // 1.152.0: o Comprei da Conversa marca o item nas listas prontas dele e recomeça a Reposição, como o da lista
              T.estado.lista.find((x) => x.produto === 'Café de Exemplo').listas = ['a']; const rep = T.estado.reposicao;
              T.estado.reposicao = [{id: 'r1', nome: 'Café de Exemplo', cada: 20, unidade: 'dia', desde: '2026-10-01'}];
              await aviso(async () => T.fazAcaoChat({tipo: 'comprei', produto: 'Café de Exemplo'}));
              r.push([T.estado.listas[0].comprados, T.estado.reposicao[0].desde === T.hojeSP()]); T.estado.reposicao = rep; T.REP_COMP = null; T.pintaRepComprou();
              T.estado.opcoes.listas = false; T.estado.listas = [];
              return r; }""")
            check(ac[0] == ['"Arroz de Exemplo" já está na lista', True], f"já na lista ({ac[0]})")
            check(ac[1] == ['"Feijão de Exemplo" voltou para a lista', True], f"de volta do histórico ({ac[1]})")
            check(ac[2] == ['"Nada de Exemplo" não está mais na lista', False], f"o item que saiu ({ac[2]})")
            check(ac[3][0] == "Compra registrada: Café de Exemplo" and ac[5] == 1, f"o Comprei duas vezes, uma compra ({ac[3:6]})")
            check(ac[6] == ["", False] and ac[7] == ["Abra uma lista para pôr itens.", False], f"a ação que não existe; sem lista aberta ({ac[6:]})")
            check(ac[8] == [["cafe de exemplo"], True], f"o Comprei marca na lista pronta e recomeça a Reposição ({ac[8]})")
            # o toque numa ação já feita ou que não existe
            r = await pg.evaluate("""async () => { const T = ECO_T, C = T.CHAT, m0 = C.msgs;
              C.msgs = [{de: 'ia', texto: 'Pronto', acoes: [{tipo: 'comprei', produto: 'Café de Exemplo', feito: true}]}]; T.pintaChat();
              const ul = document.getElementById('chatMsgs'), b = document.createElement('button'); b.dataset.chatA = '5'; b.dataset.chatM = '0'; ul.appendChild(b);
              const r = [await aviso(async () => { b.click(); }), await aviso(async () => { const x = ul.querySelector('[data-chat-a="0"]'); if (x) x.click(); return !!x; })];
              C.msgs = m0; T.pintaChat(); return r; }""")
            check(r == [["", None], ["", True]], f"a ação feita e a que não existe ({r})")

            # -- Editar perguntas
            pe = await pg.evaluate("""async () => { const T = ECO_T, C = T.CHAT, box = document.getElementById('chatSug'), r = [];
              const toca = (o, x = {}) => { const b = document.createElement('button'); b.dataset.chatEd = o; Object.entries(x).forEach(([k, v]) => { b.dataset[k] = v; }); box.appendChild(b); b.click(); };
              C.rapidas = true; toca('abrir'); const n0 = C.ed.lista.length;
              toca('tirar', {i: '0'}); r.push(C.ed.lista.length === n0 - 1);
              toca('por', {t: C.ed.lista[0]}); r.push(C.ed.lista.length === n0 - 1);
              toca('por', {t: 'Pergunta nova de exemplo?'}); r.push(C.ed.lista.length === n0);
              toca('add'); r.push(C.ed.lista.length === n0);
              const tx = document.getElementById('chatEdTxt');
              if (tx) { tx.value = 'Outra pergunta de exemplo?'; tx.dispatchEvent(new Event('input', {bubbles: true}));
                tx.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); }
              r.push(C.ed.lista.indexOf('Outra pergunta de exemplo?') >= 0);
              const q = box.querySelector('[data-ed-q]');
              if (q) { q.value = 'Mudada de exemplo?'; q.dispatchEvent(new Event('input', {bubbles: true})); q.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); }
              r.push(C.ed.lista.indexOf('Mudada de exemplo?') >= 0);
              toca('padrao'); r.push(C.ed.lista.join('|') === T.perguntasPadrao().join('|'));
              toca('pronto'); r.push(C.ed, JSON.stringify(T.perguntas()) === JSON.stringify(T.perguntasPadrao()));
              toca('abrir'); C.ed.rascunho = 'Uma a mais de exemplo?'; toca('pronto'); r.push(T.perguntas().indexOf('Uma a mais de exemplo?') >= 0);
              toca('abrir'); C.ed.lista = T.perguntasPadrao().slice(); toca('pronto');
              C.rapidas = false; T.pintaSug(); return r; }""")
            check(pe == [True, True, True, True, True, True, True, None, True, True], f"o Editar perguntas ({pe})")

            # -- o Código de barras: o número de 12, o que já está na lista e as respostas do servidor
            await pg.evaluate("() => { ECO_T.estado.lista[0].ean = '4006381333931'; }")
            c = await pg.evaluate(CODIGO, ["4006381333931", {}])
            check(c[0] == 'Já está na lista: "Arroz de Exemplo".', f"o código já na lista ({c})")
            c = await pg.evaluate(CODIGO, ["036000291452", {"ok": True, "fonte": "Open Food Facts", "nome": "Leite de Exemplo", "na_lista": ["Leite Antigo"]}])
            check(c[0].startswith("Achei no Open Food Facts.") and 'já foi achado para "Leite Antigo"' in c[0] and c[1] is False and c[2] == "Leite de Exemplo",
                  f"o número de 12 dígitos; achado no Open Food Facts ({c})")
            c = await pg.evaluate(CODIGO, ["036000291452", {"ok": True, "fonte": "Mercado Azul", "preco": 9.9}])
            check(c[0].startswith("Achei no Mercado Azul, por R$") and c[2] == "", f"achado numa loja, com o preço ({c})")
            c = await pg.evaluate(CODIGO, ["036000291452", {"ok": True, "fonte": "Mercado Azul", "nome": "Leite"}])
            check(c[0] == "Achei no Mercado Azul. Confira o nome e ponha na lista.", f"achado numa loja, sem o preço ({c})")
            c = await pg.evaluate(CODIGO, ["036000291452", {"ok": False}])
            check(c[0] == "Não achei esse código." and c[1] is True, f"não achado ({c})")
            c = await pg.evaluate(CODIGO, ["036000291452", {"ok": False, "ean": "0036000291452", "msg": "Sem o nome."}])
            check(c[0] == "Sem o nome." and c[1] is False, f"não achado, com o código ({c})")
            c = await pg.evaluate(CODIGO, ["036000291452", "cai"])
            check(c[0] == "Sem conexão com o Home Assistant.", f"sem conexão ({c})")
            c = await pg.evaluate(CODIGO, ["036000291452", "outro"])
            check(c[0].startswith("Procurando o produto"), f"a resposta de um código antigo não conta ({c})")
            # pôr na lista sem lista aberta
            r = await pg.evaluate("""() => { const T = ECO_T; T.COD.ean = '0036000291452'; document.getElementById('codNome').value = 'Leite de Exemplo';
              T.estado.opcoes.listas = true; T.estado.listas = [{id: 'a', nome: 'A'}]; T.ui.listaAtual = '';
              document.getElementById('codPor').click(); const m = document.getElementById('codMsg').textContent;
              T.estado.opcoes.listas = false; T.estado.listas = []; return m; }""")
            check(r == "Abra uma lista para pôr itens.", f"o código sem lista aberta ({r})")

            # -- a Memória da IA: frases sem a data, com e sem quem
            me = await pg.evaluate("""() => { const T = ECO_T, m0 = T.MEM;
              T.MEM = {lista: [{id: 'a', texto: 'Frase de exemplo um', app: 'EconomIA'}, {id: 'b', texto: 'Frase de exemplo dois', em: 'x', app: 'ResolvIA', quem: 'Ana'}], max: 60};
              T.pintaMemoria(); const r = [...document.querySelectorAll('#memLista small')].map((s) => s.textContent);
              const i = document.getElementById('memBuscaIn'); i.value = 'nada disso'; i.dispatchEvent(new Event('input', {bubbles: true}));
              r.push(document.getElementById('memBuscaNada').hidden); i.value = ''; i.dispatchEvent(new Event('input', {bubbles: true}));
              T.MEM = null; T.pintaMemoria(); r.push(document.getElementById('memBusca').hidden); T.MEM = m0; T.pintaMemoria(); return r; }""")
            check(me == ["EconomIA", "ResolvIA · Ana", False, True], f"a Memória sem a data ({me})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
