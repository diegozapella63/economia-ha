# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os caminhos da busca das Configurações (fora
# delas, ao sair e ao voltar com algo escrito, o X fora delas, uma aba que não existe), o irPara com o Comparar e o
# Selecionar abertos, os benefícios do clube de uma loja (a aba sem clube, o que a IA achou, com e sem os detalhes, a
# procura que falha, que cai e que não acha clube) e o Abrir na loja de uma oferta vista numa página geral (a busca do
# site da loja e a do Google com o site). Pelo window.ECO_T (por_dentro.py); tudo inventado.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8), ("merc-verde", "Mercado Verde", None)]),
    categoria("farmacias", [("farm-ana", "Farmácia da Ana", 1.2)])],
    "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20, "merc-verde": 22}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "usar_ia": True, "ia": {"entidade": "ai_task.exemplo"},
       "lista": [{"produto": "Arroz de Exemplo"}]}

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

            # -- a busca das Configurações
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], inp = document.getElementById('cfgBuscaIn');
              T.irPara('lista'); T.USO = {}; inp.value = 'backup'; inp.dispatchEvent(new Event('input')); await dorme(50);
              r.push(document.getElementById('cfgBuscaNada').hidden);
              T.irPara('mais', 'config'); r.push(T.CFG_Q, document.getElementById('cfgBuscaX').hidden, document.getElementById('maisAbas').hidden);
              T.irPara('mais', 'lojas'); r.push(T.CFG_Q, inp.value);
              T.CFG_Q = 'zzz'; T.irPara('lista'); document.getElementById('cfgBuscaX').click(); r.push(T.CFG_Q);
              T.abaConfig('nao-existe'); r.push(T.ui.maisAba); T.irPara('lista'); return r; }""")
            check(r[0] is True and r[1] == "backup" and r[2] is False, f"a busca fora e ao voltar às Configurações ({r[:4]})")
            check(r[4] == "" and r[5] == "" and r[6] == "" and r[7] == "integracoes", f"sair limpa; o X fora; a aba que não existe ({r[4:]})")

            # -- o irPara com o Comparar e o Selecionar abertos
            r = await pg.evaluate("""() => { const T = ECO_T; T.irPara('lista'); T.entraComparar(); const a = !!T.CMP; T.irPara('roteiro');
              const b = T.CMP; T.irPara('lista'); T.entraSel(); const c = !!T.SELL; T.irPara('ofertas'); const d = T.SELL; T.irPara('lista'); return [a, b, c, d]; }""")
            check(r == [True, None, True, None], f"o Comparar e o Selecionar acabam ao sair da lista ({r})")

            # -- os benefícios do clube
            r = await pg.evaluate("""() => { const T = ECO_T, cat = T.D.categorias.find((c) => c.id === 'mercados'), l = cat.lojas[0], k = T.chaveLoja('Mercado Azul'), r = [];
              r.push(T.beneficiosHtml({id: 'outra'}, l));
              T.CLUBES_BEN[k] = {clube: 'Clube Azul', beneficios: [{titulo: 'Desconto', detalhe: 'de 5%'}, {titulo: 'Brinde'}], custo: 'grátis', como_entrar: 'pelo app', em: '2026-11-01T10:00:00-03:00', fonte: 'https://azul.exemplo/clube'};
              r.push(T.beneficiosHtml(cat, l));
              T.CLUBES_BEN[k] = {clube: 'Clube Azul'}; r.push(T.beneficiosHtml(cat, l));
              T.CLUBES_BEN[k] = {beneficios: [{titulo: 'Desconto'}]}; r.push(T.beneficiosHtml(null, l));
              delete T.CLUBES_BEN[k]; return r; }""")
            check(r[0] == "", "a aba sem clube")
            check("Benefícios do Clube Azul · " in r[1] and "<b>Desconto</b> de 5%" in r[1] and "<b>Brinde</b></li>" in r[1] and "Custo: grátis" in r[1] and "Como entrar: pelo app" in r[1] and "Fonte: azul.exemplo" in r[1], f"tudo ({r[1][:200]})")
            check("<ul>" not in r[2] and "Benefícios do Clube Azul</summary>" in r[2], f"só o clube ({r[2][:200]})")
            check("Benefícios do clube</summary>" in r[3], f"sem o nome do clube ({r[3][:200]})")
            r = await pg.evaluate("""async () => { const T = ECO_T, t = document.getElementById('toast'), r = [];
              const vai = async (rid, resp, lote) => { R['POST api/clube/beneficios'] = resp; await quieto(); t.hidden = true; t.textContent = ''; const e = await T.buscaBeneficios(rid, lote); return [e, t.hidden ? '' : t.textContent]; };
              r.push(await vai('merc-azul', {ok: false, j: {}}), await vai('merc-azul', {ok: false, j: {erro: 'A IA não respondeu.'}}, true));
              r.push(await vai('merc-azul', {ok: true, j: {beneficios: []}}), await vai('merc-azul', {ok: true, j: {beneficios: [{titulo: 'Desconto'}]}}));
              r.push(await vai('nao-existe', {ok: true, j: {clube: 'Clube X'}}), await vai('merc-azul', 'cai', true));
              delete R['POST api/clube/beneficios']; delete T.CLUBES_BEN[T.chaveLoja('Mercado Azul')]; T.pintaLojas(); return r; }""")
            check(r[0] == ["Não consegui procurar agora. Tente de novo.", "Não consegui procurar agora. Tente de novo."] and r[1] == ["A IA não respondeu.", ""], f"a procura falha ({r[:2]})")
            check(r[2] == ["", "Não achei clube de vantagens em Mercado Azul"] and r[3] == ["", "Benefícios do clube guardados"], f"sem clube; sem o nome ({r[2:4]})")
            check(r[4] == ["", "Benefícios do Clube X guardados"] and r[5] == ["Sem conexão com o Home Assistant. Tente de novo.", ""], f"uma loja fora das abas; cai no lote ({r[4:]})")
            r = await pg.evaluate("""() => { const T = ECO_T; T.estado.categorias = ['mercados', 'farmacias']; const a = T.lojasBeneficios();
              T.estado.categorias = ['mercados']; return a; }""")
            check(r[:2] == ["merc-azul", "merc-verde"] and "farm-ana" in r, f"as lojas dos benefícios, a sem distância depois ({r})")

            # -- o Abrir na loja de uma oferta vista numa página geral
            r = await pg.evaluate("""() => { const T = ECO_T, k = T.chaveLoja('Mercado Azul');
              T.BUSCAS_SITE[k] = 'https://azul.exemplo/busca?q={}';
              const a = T.linkOferta({rede: 'merc-azul', produto: 'Arroz de Exemplo · 5 kg', fonte: 'https://azul.exemplo/'});
              delete T.BUSCAS_SITE[k];
              const b = T.linkOferta({rede: 'merc-verde', produto: 'Feijão de Exemplo', fonte: 'https://www.verde.exemplo/'});
              return [a.url, b.url]; }""")
            check(r[0] == "https://azul.exemplo/busca?q=Arroz%20de%20Exemplo", f"a busca do site da loja ({r[0]})")
            check(r[1] in ("https://www.google.com/search?q=site%3Averde.exemplo%20Feij%C3%A3o%20de%20Exemplo",) or "verde.exemplo" in r[1], f"a busca no Google com o site ({r[1]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
