# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os caminhos do Ler com IA (as fotos e a mensagem
# da lista, o encarte e os prints de cupons) que o ec_ler_ia, o ec_encarte e o ec_cupons não passam: mais fotos que o
# limite, a imagem que não abre, tirar uma, a mensagem vazia, o envio recusado, a leitura que falha, sem itens, que cai e
# volta, o exemplo que separa a mensagem; o encarte sem fotos, sem a loja, com e sem ofertas e preços; os cupons (a loja
# pelo nome, o que guardar, o repetido); o Comparar (o limite, menos de duas) e o setor de um item; o Limpar a lista e o
# Desfazer. Pelo window.ECO_T (por_dentro.py), com o fetch das leituras trocado pelo que cada caso pede; tudo inventado.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8), ("merc-verde", "Mercado Verde", 1.5)]), categoria("online", [("onl-exemplo", "Loja Online Exemplo", None)])],
    "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20, "merc-verde": 22}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "online"], "usar_ia": True, "ia": {"entidade": "ai_task.exemplo"},
       "lista": [{"produto": "Arroz de Exemplo"}]}

# o fetch das leituras: window.L[«MÉTODO rota»] é {ok, j}, 'cai' ou uma fila (cada pedido tira um)
MOCK = """() => { const f0 = window.fetch; window.L = {};
  window.fetch = (u, o) => { const k = ((o && o.method) || 'GET') + ' ' + String(u).replace(/\\?.*/, ''); let r = window.L[k]; if (!r) return f0(u, o);
    if (Array.isArray(r)) r = r.length > 1 ? r.shift() : r[0];
    if (r === 'cai') return Promise.reject(new TypeError('Failed to fetch'));
    return Promise.resolve({ok: r.ok, json: () => r.ruim ? Promise.reject(new Error('json')) : Promise.resolve(r.j)}); };
  window.png = () => new Promise((ok) => { const c = document.createElement('canvas'); c.width = 4; c.height = 4; c.toBlob((b) => ok(new File([b], 'f.png', {type: 'image/png'})), 'image/png'); });
  window.poe = async (id, n, ruim) => { const dt = new DataTransfer(), f = await png();
    for (let i = 0; i < n; i++) dt.items.add(ruim ? new File(['x'], 'r.png', {type: 'image/png'}) : f);
    const t = document.getElementById('toast'); await quieto(); t.hidden = true; t.textContent = '';
    const inp = document.getElementById(id); inp.files = dt.files; inp.dispatchEvent(new Event('change')); await dorme(300); await quieto(); return t.hidden ? '' : t.textContent; };
  window.tx = (id) => document.getElementById(id).textContent;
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

            # -- as fotos da lista
            r = await pg.evaluate("""async () => { const T = ECO_T, r = []; T.abreFoto('fotos');
              r.push(await poe('fotoArq', 9), tx('fotoMsg'), await poe('fotoArq', 1), T.fotosSel.length);
              document.querySelector('#fotoPrev .foto-rm').click(); r.push(T.fotosSel.length, tx('fotoMsg'));
              T.fotosSel = []; T.abreFoto('fotos'); await poe('fotoArq', 1, true); r.push(tx('fotoMsg'));
              T.abreFoto('texto'); document.getElementById('fotoTxt').value = ''; T.lerAgora(); r.push(tx('fotoMsg')); return r; }""")
            check(r[0] == "Até 8 fotos por leitura" and r[1] == "Limite de 8 fotos atingido.", f"mais fotos que o limite ({r[:2]})")
            check(r[3] == 8 and r[4] == 7 and r[5] == "", f"cheia; tirar uma ({r[2:6]})")
            check(r[6] == "Não consegui abrir essa foto. Use JPG ou PNG." and r[7] == "Cole o texto da mensagem.", f"a imagem que não abre; a mensagem vazia ({r[6:]})")
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], ler = async (ms) => { T.lerAgora(); await dorme(ms); return tx('fotoMsg'); };
              T.abreFoto('fotos'); T.fotosSel = []; await poe('fotoArq', 1);
              L['POST api/ler-lista'] = {ok: false, ruim: true}; r.push(await ler(100));
              L['POST api/ler-lista'] = 'cai'; r.push(await ler(100));
              L['POST api/ler-lista'] = {ok: true, j: {id: 'l1'}};
              L['GET api/ler-lista'] = {ok: true, j: {status: 'erro', erro: 'A IA não leu de exemplo.'}}; r.push(await ler(1800));
              L['GET api/ler-lista'] = {ok: true, j: {status: 'erro'}}; r.push(await ler(1800));
              L['GET api/ler-lista'] = {ok: true, j: {status: 'pronto', itens: [{produto: '  '}]}}; r.push(await ler(1800));
              L['GET api/ler-lista'] = ['cai', {ok: true, j: {status: 'lendo'}}, {ok: true, j: {status: 'pronto', itens: [{produto: 'Arroz de Exemplo'}, {produto: 'Feijão de Exemplo', quantidade: '2'}]}}];
              r.push(await ler(5200), document.getElementById('fotoItens').textContent, document.getElementById('fotoAddRow').hidden);
              L['GET api/ler-lista'] = {ok: true, j: {status: 'pronto', itens: [{produto: 'Arroz de Exemplo'}]}}; r.push(await ler(1800), document.getElementById('fotoAddRow').hidden);
              L = {}; T.abreFoto(false); return r; }""")
            check(r[0] == "Não consegui enviar. As fotos podem estar grandes demais." and r[1].startswith("Sem conexão"), f"o envio recusado ({r[:2]})")
            check(r[2] == "A IA não leu de exemplo." and r[3] == "A leitura demorou demais. Tente de novo." and r[4].startswith("Não achei itens de compra"), f"a leitura falha ({r[2:5]})")
            # 1.144.0: a quantidade lida vem no − e + da linha (o que já está na lista não tem)
            check(r[5].startswith("Achei 2 itens.") and "Já na lista" in r[6] and r[6].endswith("−2+") and r[6].count("−") == 1 and r[7] is False, f"cai e volta; já na lista ({r[5:8]})")
            check(r[8].startswith("Achei 1 item.") and r[9] is True, f"só um, já na lista ({r[8:]})")
            ex = await pg.evaluate("""() => [ECO_T.exemploLeitura('').length, ECO_T.exemploLeitura('Oi\\nLista:\\n- 2 pacotes de café, e leite; traz pão e 3x sabão\\nobrigado\\nx').map((i) => i.produto + '|' + i.quantidade)]""")
            check(ex[0] == 4 and ex[1] == ["Café|2 pacotes", "Leite|", "Pão|", "Sabão|3x"], f"o exemplo separa a mensagem ({ex})")
            # 1.144.0: o que é quantidade e o que é medida (a medida vai para o nome)
            q = await pg.evaluate("""() => ['3', '2 pacotes', '3x', '1 dúzia', '250', '0', '', null, 4, '2 kg', '1,5 L', '500g', 'meio quilo', '1/2 kg', 'alguns', '10 unidades', '2 latas', '3 garrafas de 2 L']
              .map((t) => { const r = ECO_T.qtdLida(t); return r.n + (r.medida ? '|' + r.medida : ''); })""")
            check(q == ["3", "2", "3", "1", "99", "1", "1", "1", "4", "1|2 kg", "1|1,5 L", "1|500g", "1|meio quilo", "1|1/2 kg", "1", "10", "2", "3"], f"a quantidade lida ({q})")

            # -- o encarte
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], ler = async (ms) => { document.getElementById('encLer').click(); await dorme(ms); return tx('encMsg'); };
              document.getElementById('encFechar').click(); r.push(await ler(50));
              await poe('encArq', 2); r.push(tx('encMsg')); document.querySelector('#encPrev .foto-rm').click(); r.push(T.encSel.length);
              await poe('encArq', 1, true); r.push(tx('encMsg'));
              document.getElementById('encLoja').value = 'A'; r.push(await ler(50));
              document.getElementById('encLoja').value = 'Mercado Azul';
              L['POST api/ler-encarte'] = {ok: false, j: {}}; r.push(await ler(100));
              L['POST api/ler-encarte'] = {ok: true, j: {id: 'e1'}}; L['GET api/ler-lista'] = {ok: true, j: {status: 'erro'}}; r.push(await ler(1800));
              L['GET api/ler-lista'] = {ok: true, j: {status: 'pronto', ofertas: 1, loja: 'Mercado Azul', precos: ['Arroz de Exemplo']}}; r.push(await ler(1800));
              await poe('encArq', 1); L['GET api/ler-lista'] = ['cai', {ok: true, j: {status: 'lendo'}}, {ok: true, j: {status: 'pronto', ofertas: 0, loja: 'Mercado Azul', precos: ['A', 'B']}}];
              r.push(await ler(5200));
              await poe('encArq', 1); L['GET api/ler-lista'] = {ok: true, j: {status: 'pronto', ofertas: 3, loja: 'Mercado Azul'}}; r.push(await ler(1800));
              const b = document.createElement('button'); b.dataset.enc = 'Mercado Verde'; document.body.appendChild(b); b.click(); r.push(document.getElementById('encLoja').value);
              const c0 = T.CAT; T.CAT = T.D.categorias.find((c) => c.id === 'online'); r.push(T.SUG_FONTES.encLojas()); T.CAT = c0;
              L = {}; document.getElementById('encFechar').click(); return r; }""")
            check(r[0] == "Escolha as fotos do encarte." and r[1].startswith("2 fotos. Diga de qual loja") and r[2] == 1, f"sem fotos; duas; tirar uma ({r[:3]})")
            check(r[3] == "Não consegui abrir essa foto. Use JPG ou PNG." and r[4] == "Diga de qual loja é o encarte.", f"a imagem que não abre; sem a loja ({r[3:5]})")
            check(r[5].startswith("Não consegui enviar.") and r[6] == "A leitura demorou demais. Tente de novo.", f"recusado; a leitura falha ({r[5:7]})")
            check(r[7] == "Li 1 oferta do Mercado Azul. 1 item da sua lista ganhou preço: Arroz de Exemplo.", f"uma oferta e um preço ({r[7]})")
            check(r[8] == "Não achei ofertas legíveis do Mercado Azul. 2 itens da sua lista ganharam preço: A, B." and r[9] == "Li 3 ofertas do Mercado Azul.", f"sem ofertas; sem preços ({r[8:10]})")
            check(r[10] == "Mercado Verde" and r[11] == ["Mercado Azul", "Mercado Verde"], f"o Mandar encarte de uma loja; as lojas na aba Online ({r[10:]})")

            # -- os prints de cupons
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], ler = async (ms) => { document.getElementById('cupLer').click(); await dorme(ms); return tx('cupMsg'); };
              const n0 = T.estado.cupons_meus.length; document.getElementById('cupLer').click();
              r.push(await poe('cupArq', 9), tx('cupMsg')); document.querySelector('#cupPrev .foto-rm').click(); r.push(tx('cupMsg'));
              document.getElementById('cupFechar').click(); await poe('cupArq', 1, true); r.push(tx('cupMsg'));
              await poe('cupArq', 2);
              L['POST api/ler-lista'] = {ok: false, j: {}}; r.push(await ler(100));
              L['POST api/ler-lista'] = {ok: true, j: {id: 'c1'}}; L['GET api/ler-lista'] = {ok: true, j: {status: 'erro'}}; r.push(await ler(1800));
              L['GET api/ler-lista'] = {ok: true, j: {status: 'pronto', cupons: [{loja: 'x'}]}}; r.push(await ler(1800));
              L['GET api/ler-lista'] = ['cai', {ok: true, j: {status: 'pronto', cupons: [{loja: 'Mercado Azul', beneficio: 'R$ 5 de desconto', codigo: 'AZUL5', valido_ate: '2026-12-31'},
                {loja: 'Verde', beneficio: '10% em frutas'}, {rede: 'merc-azul', beneficio: 'Frete grátis'}, {loja: 'Outra Loja', beneficio: 'Brinde'}]}}];
              r.push(await ler(3500));
              const lis = [...document.querySelectorAll('#cupItens li')]; r.push(lis.map((li) => li.querySelector('select').value));
              const s = lis[3].querySelector('select'); s.value = 'merc-verde'; s.dispatchEvent(new Event('change', {bubbles: true})); r.push(lis[3].querySelector('input').checked);
              s.value = ''; s.dispatchEvent(new Event('change', {bubbles: true}));
              lis.forEach((li) => { li.querySelector('input').checked = false; }); document.getElementById('cupAdd').click(); r.push(tx('cupMsg'));
              lis[0].querySelector('input').checked = true; lis[1].querySelector('input').checked = true; lis[2].querySelector('input').checked = true;
              lis[2].querySelector('textarea').value = 'x';
              // o aviso vem depois de gravar: espera por ele, e não um tempo certo
              const t = document.getElementById('toast'), guarda = async () => { await quieto(); t.hidden = true; document.getElementById('cupAdd').click(); for (let q = 0; q < 100 && t.hidden; q++) await dorme(20); };
              await guarda(); r.push(t.textContent, T.estado.cupons_meus.length - n0);
              T.mostraCupLidos([{rede: 'merc-azul', beneficio: 'R$ 5 de desconto', codigo: 'AZUL5'}, {rede: 'merc-azul', beneficio: 'Outro de exemplo'}]);
              await guarda(); r.push(t.textContent, T.estado.cupons_meus.length - n0);
              L = {}; return r; }""")
            check(r[0] == "Até 8 prints por leitura" and r[1].startswith("8 prints.") and r[2].startswith("7 prints."), f"os prints ({r[:3]})")
            check(r[3] == "Não consegui abrir essa foto. Use JPG ou PNG." and r[4].startswith("Não consegui enviar. Os prints") and r[5] == "A leitura demorou demais. Tente de novo.", f"falhas ({r[3:6]})")
            check(r[6].startswith("Não achei cupons nesses prints") and r[7].startswith("Achei 4 cupons."), f"sem cupons; quatro ({r[6:8]})")
            check(r[8] == ["merc-azul", "merc-verde", "merc-azul", ""] and r[9] is True, f"a loja pelo nome; escolher a loja marca ({r[8:10]})")
            check(r[10] == "Marque pelo menos um cupom e escolha a loja." and r[11] == "2 cupons guardados" and r[12] == 2, f"guardar ({r[10:13]})")
            check(r[13] == "Cupom guardado" and r[14] == 3, f"o repetido fica de fora ({r[13:]})")

            # -- o Comparar: o limite e menos de duas; o setor de um item
            r = await pg.evaluate("""async () => { const T = ECO_T, t = document.getElementById('toast'), r = []; T.irPara('lista'); T.estado.usar_ia = true; T.entraComparar();
              const m = T.MAX_CMP; T.CMP.sel = {}; for (let i = 0; i < m; i++) T.CMP.sel['k' + i] = {item: 'A', produto: 'A', preco: 1, loja: 'L'};
              const el = document.createElement('span'); el.dataset.cmp = 'outro'; document.getElementById('wish').appendChild(el);
              await quieto(); t.hidden = true; el.click(); await dorme(30); r.push(t.textContent);
              T.CMP.sel = {k0: T.CMP.sel.k0}; const n = T.CHAT.msgs.length; document.getElementById('cmpGo').click(); r.push(T.CHAT.msgs.length === n, !!T.CMP);
              document.getElementById('cmpCancel').click(); await dorme(100); r.push(T.CMP);
              // 1.144.0: o Onde comprar do item são botões (era uma caixa que abre)
              const poeSetor = (i) => { const d = document.createElement('div'); d.dataset.setor = i; d.innerHTML = '<button type="button" data-v="">Automático</button>'; document.getElementById('wish').appendChild(d); return d.firstChild; };
              poeSetor('99').click();
              T.estado.lista[0].setor = 'farmacias'; T.estado.lista[0].escolha = {rede: 'merc-azul'}; T.pintaLista();
              const b2 = poeSetor('0');
              await quieto(); t.hidden = true; b2.click(); for (let q = 0; q < 100 && !/autom/.test(t.textContent); q++) await dorme(20);  // o aviso vem depois de gravar
              r.push(t.textContent, T.estado.lista[0].setor, !!T.estado.lista[0].escolha);
              return r; }""")
            check(r[0].startswith("No máximo ") and r[1] is True and r[2] is True and r[3] is None, f"o Comparar ({r[:4]})")
            check(r[4] == "Arroz de Exemplo: automático" and r[5] is None and r[6] is True, f"o setor automático ({r[4:]})")

            # -- Limpar a lista e Desfazer
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], l0 = T.estado.lista;
              T.estado.lista = []; document.getElementById('limpar').click(); r.push(document.getElementById('limparConf').hidden);
              T.estado.lista = l0; document.getElementById('limpar').click(); r.push(tx('limparTxt'));
              document.getElementById('limparNao').click(); r.push(document.getElementById('limparConf').hidden);
              document.getElementById('limpar').click(); r.push(document.getElementById('limparLinha').hidden); document.getElementById('limparSim').click(); await dorme(50); r.push(T.estado.lista.length, tx('toast'));
              document.getElementById('selDesfazer').click(); await dorme(50); r.push(T.estado.lista.length, document.getElementById('limparLinha').hidden); return r; }""")
            check(r[0] is True and r[1].startswith("Tirar o item da lista? Ele fica no Histórico") and r[2] is True, f"o Limpar ({r[:3]})")
            check(r[3] is True and r[4] == 0 and r[5].startswith("Lista limpa") and r[6] == 1 and r[7] is False, f"com a pergunta aberta, sem o botão; o Desfazer no aviso traz a lista ({r[3:]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
