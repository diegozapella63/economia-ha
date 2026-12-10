# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): o Benefícios de todas (fora do Home Assistant,
# com outra procura rodando, nada para procurar, duas lojas com e sem clube, nenhuma com clube, a procura que falha e o
# Parar no meio) e os cupons guardados (de uma loja que saiu, sem código, o Apagar; os prints sem arquivo; o nome vazio).
# Pelo window.ECO_T; tudo inventado.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8), ("merc-verde", "Mercado Verde", 1.5)])],
    "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "usar_ia": True, "ia": {"entidade": "ai_task.exemplo"}, "lista": [{"produto": "Arroz de Exemplo"}]}

MOCK = """() => { const f0 = window.fetch; window.R = {};
  window.fetch = (u, o) => { const k = ((o && o.method) || 'GET') + ' ' + String(u).replace(/\\?.*/, ''); let r = window.R[k]; if (!r) return f0(u, o);
    if (Array.isArray(r)) r = r.length > 1 ? r.shift() : r[0];
    return new Promise((ok) => setTimeout(() => ok({ok: r.ok, json: () => Promise.resolve(r.j)}), 40)); };
  return true; }"""


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)
            await pg.evaluate(MOCK)

            r = await pg.evaluate("""async () => { const T = ECO_T, t = document.getElementById('toast'), r = [], msg = () => document.getElementById('benTodasMsg').textContent;
              const av = (f) => { t.hidden = true; t.textContent = ''; f(); return t.hidden ? '' : t.textContent; };
              const limpa = () => { Object.keys(T.CLUBES_BEN).forEach((k) => delete T.CLUBES_BEN[k]); };
              const espera = async () => { for (let i = 0; i < 40 && T.BEN_LOTE; i++) await dorme(50); };
              T.irPara('mais', 'lojas');
              const m0 = T.MODO; T.MODO = 'exemplo'; r.push(av(() => T.beneficiosTodas())); T.MODO = m0;
              T.CLUBE_BUSCA = 'merc-azul'; T.beneficiosTodas(); r.push(T.BEN_LOTE); T.CLUBE_BUSCA = null;
              limpa(); R['POST api/clube/beneficios'] = [{ok: true, j: {clube: 'Clube Azul', em: new Date().toISOString()}}, {ok: true, j: {beneficios: [], em: new Date().toISOString()}}];
              T.beneficiosTodas(); await espera(); r.push(msg());
              r.push(av(() => T.beneficiosTodas()));
              limpa(); R['POST api/clube/beneficios'] = [{ok: true, j: {beneficios: []}}]; T.beneficiosTodas(); await espera(); r.push(msg());
              limpa(); R['POST api/clube/beneficios'] = [{ok: false, j: {erro: 'A IA de exemplo caiu.'}}]; T.beneficiosTodas(); await espera(); r.push(msg());
              limpa(); R['POST api/clube/beneficios'] = [{ok: true, j: {beneficios: []}}]; T.beneficiosTodas(); await dorme(5); T.beneficiosTodas(); r.push(msg()); await espera(); r.push(msg());
              limpa(); delete R['POST api/clube/beneficios']; T.irPara('lista'); return r; }""")
            check(r[0].startswith("No Home Assistant, a IA procura os benefícios") and r[1] is None, f"fora do Home Assistant; outra procura ({r[:2]})")
            check(r[2].startswith("Benefícios procurados em ") and r[2].endswith(" lojas: 1 com clube.") and r[3].startswith("Os benefícios de todas as lojas já foram procurados"), f"duas lojas; nada para procurar ({r[2:4]})")
            check(r[4].endswith(" lojas. Nenhuma com clube.") and r[5] == "A IA de exemplo caiu.", f"nenhuma com clube; falha ({r[4:6]})")
            check(r[6] == "Parando depois desta loja…" and r[7] == "Benefícios procurados em 1 loja. Nenhuma com clube.", f"o Parar ({r[6:]})")

            r = await pg.evaluate("""() => { const T = ECO_T, r = [];
              T.estado.cupons_meus.push({id: 'meu-x', rede: 'rede-que-saiu', beneficio: 'Brinde de exemplo', codigo: null, valido_ate: null});
              T.pintaCupLista(); r.push(document.getElementById('cupLista').textContent.indexOf('rede-que-saiu · já está no app') >= 0);
              const b = [...document.querySelectorAll('#cupLista [data-cup]')].pop(); b.click(); r.push(T.estado.cupons_meus.some((k) => k.id === 'meu-x'));
              const inp = document.getElementById('cupArq'); inp.dispatchEvent(new Event('change')); r.push(T.redeDoNome(''), T.redeDoNome(null));
              return r; }""")
            check(r == [True, False, "", ""], f"os cupons guardados ({r})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
