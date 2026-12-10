# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): o arrastar para o lado no celular (dois dedos,
# a borda da tela, uma fileira que rola, o toque num texto, para a esquerda e para a direita) e o Encontrar lojas
# acompanhando o teste das lojas (os benefícios, a loja de tantas, sem a contagem, a consulta que cai e o fim, dentro e
# fora de Lojas). Pelo window.ECO_T; tudo inventado.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [categoria("mercados", [("merc-azul", "Mercado Azul", 0.8)])],
           "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Arroz de Exemplo"}]}

MOCK = """() => { const f0 = window.fetch; window.R = {};
  window.fetch = (u, o) => { const k = ((o && o.method) || 'GET') + ' ' + String(u).replace(/\\?.*/, ''); let r = window.R[k]; if (!r) return f0(u, o);
    if (Array.isArray(r)) r = r.length > 1 ? r.shift() : r[0];
    if (r === 'cai') return new Promise((ok, no) => setTimeout(() => no(new TypeError('Failed to fetch')), 10));
    return new Promise((ok) => setTimeout(() => ok({ok: true, json: () => Promise.resolve(r)}), 10)); };
  window.toque = (alvo, tipo, pts) => { const ts = pts.map((p, i) => new Touch({identifier: i + 1, target: alvo, clientX: p[0], clientY: p[1]}));
    alvo.dispatchEvent(new TouchEvent(tipo, {bubbles: true, touches: tipo === 'touchend' ? [] : ts, changedTouches: ts})); };
  return true; }"""


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)
            await pg.evaluate(MOCK)

            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], v = document.getElementById('v-lista'), arrasta = (alvo, x0, x1) => { toque(alvo, 'touchstart', [[x0, 300]]); toque(alvo, 'touchend', [[x1, 300]]); };
              T.irPara('lista');
              toque(v, 'touchstart', [[100, 300], [200, 300]]); toque(v, 'touchend', [[10, 300]]); r.push(T.ui.view);
              arrasta(v, 10, 300); r.push(T.ui.view);
              const f = document.createElement('div'); f.style.cssText = 'overflow-x:auto;width:100px'; f.innerHTML = '<div style="width:400px">x</div>'; v.appendChild(f);
              arrasta(f.firstChild, 300, 100); r.push(T.ui.view); f.remove();
              const tx = document.createTextNode('texto'); const p = document.createElement('p'); p.appendChild(tx); v.appendChild(p);
              const ts = [new Touch({identifier: 1, target: p, clientX: 300, clientY: 300})];
              tx.dispatchEvent(new TouchEvent('touchstart', {bubbles: true, touches: ts, changedTouches: ts}));
              p.dispatchEvent(new TouchEvent('touchend', {bubbles: true, touches: [], changedTouches: [new Touch({identifier: 1, target: p, clientX: 100, clientY: 300})]}));
              r.push(T.ui.view); p.remove(); await dorme(300);
              arrasta(document.getElementById('v-roteiro'), 100, 300); r.push(T.ui.view);
              T.irPara('lista'); return r; }""")
            check(r[:3] == ["lista", "lista", "lista"], f"dois dedos, a borda e a fileira que rola não arrastam ({r[:3]})")
            check(r[3] == "roteiro" and r[4] == "lista", f"o toque num texto vai para a próxima; para a direita volta ({r[3:]})")

            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], msg = document.createElement('p'), bt = document.createElement('button'); document.body.append(msg, bt);
              R['POST api/lojas-mapa/atualizar'] = {ok: true, msg: 'Achei 2 lojas.'};
              R['GET api/lojas-mapa/teste'] = [{rodando: true, etapa: 'clubes'}, {rodando: true, total: 3, atual: 1}, 'cai', {rodando: true}, {rodando: false}];
              T.encontrarLojas(bt, msg, false); await dorme(100); r.push(msg.textContent);
              await dorme(2050); r.push(msg.textContent); await dorme(2050); await dorme(4100); r.push(msg.textContent);
              await dorme(2100); r.push(msg.textContent, bt.disabled, !!msg.querySelector('[data-ir="lojasSec"]'));
              R['GET api/lojas-mapa/teste'] = [{rodando: false, resumo: 'Tudo certo.'}]; T.encontrarLojas(bt, msg, true); await dorme(200); r.push(msg.textContent, !!msg.querySelector('[data-ir="lojasSec"]'));
              delete R['POST api/lojas-mapa/atualizar']; delete R['GET api/lojas-mapa/teste']; msg.remove(); bt.remove(); return r; }""")
            check(r[0] == "Achei 2 lojas. Procurando os benefícios do clube: …", f"os benefícios ({r[0]})")
            check(r[1] == "Achei 2 lojas. Testando o preço de cada loja:  (1 de 3)…" and r[2] == "Achei 2 lojas. Testando o preço de cada loja…", f"a loja de tantas; sem a contagem ({r[1:3]})")
            check(r[3].startswith("Achei 2 lojas.") and r[4] is False and r[5] is True, f"o fim fora de Lojas ({r[3:6]})")
            check(r[6].startswith("Achei 2 lojas. Tudo certo.") and r[7] is False, f"o fim dentro de Lojas ({r[6:]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
