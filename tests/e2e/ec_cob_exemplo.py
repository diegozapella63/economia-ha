# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os botões que, fora do Home Assistant (o modo
# exemplo), só avisam (os Testar das integrações, o Buscar, o Buscar de um item, os benefícios do clube, a planilha), o
# combustível do exemplo, e caminhos soltos com o add-on: o combustível que continua buscando com e sem a Casa aberta, os
# postos sem bairro, as ações do alto (Falar, Conversa aberta e fechada), quando repor (amanhã, daqui a meses), a Casa com
# só gatos e com crianças, o Uso da IA com erros, a sincronização com erro e desligada. Pelo window.ECO_T; tudo inventado.
import asyncio
from datetime import datetime, timedelta, timezone

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

HOJE = (datetime.now(timezone.utc) - timedelta(hours=3)).date()
D = lambda n: (HOJE + timedelta(days=n)).isoformat()  # noqa: E731

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [categoria("mercados", [("merc-azul", "Mercado Azul", 0.8)])],
           "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "usar_ia": True, "ia": {"entidade": "ai_task.exemplo"}, "lista": [{"produto": "Arroz de Exemplo"}]}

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

            # -- fora do Home Assistant: os botões só avisam
            r = await pg.evaluate("""async () => { const T = ECO_T, t = document.getElementById('toast'), r = [], m0 = T.MODO; T.MODO = 'exemplo';
              const av = (f) => { t.hidden = true; t.textContent = ''; f(); return t.hidden ? '' : t.textContent; };
              ['shTestar', 'alTestar', 'bTestar', 'mlTestar', 'iTestar', 'gTestar'].forEach((id) => r.push(av(() => document.getElementById(id).click())));
              r.push(av(() => document.getElementById('buscar').click()), av(() => T.buscarItem('Arroz de Exemplo')));
              r.push(await T.buscaBeneficios('merc-azul'));
              T.COMB = null; T.COMB_ROT = false; T.COMB_ROT_FIM = false; T.carregaCombRot(); r.push(T.COMB && T.COMB.cidade);
              T.COMB = null; T.carregaComb(false); r.push(T.COMB.produtos.length); T.carregaComb(true); r.push(T.COMB.produtos.length);
              T.carregaRepFontes(); T.puxaEstado(); T.sincronizaAgora(); T.atualizaRegiao(); await T.guardarVersao('x');
              T.MODO = m0; T.COMB = null; return r; }""")
            check(r[:6] == ["Só no Home Assistant"] * 6, f"os Testar fora do Home Assistant ({r[:6]})")
            check(r[6].startswith("No Home Assistant, este botão busca") and r[7].startswith("No Home Assistant, este botão procura"), f"o Buscar ({r[6:8]})")
            check(r[8] == "fora" and r[9] == "Exemplópolis" and r[10] == 0 and r[11] == 2, f"o clube e o combustível do exemplo ({r[8:]})")

            # -- o combustível que continua buscando; os postos sem bairro
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [];
              R['GET api/combustivel'] = {ok: true, j: {buscando: true, produtos: []}}; T.irPara('lista'); T.carregaComb(false); await dorme(100); r.push(T.COMB_T != null);
              T.irPara('mais', 'combustivel'); await dorme(100);
              R['GET api/combustivel'] = {ok: true, j: {cidade: 'Exemplópolis', produtos: [{produto: 'gasolina', nome: 'Gasolina', media: 6, n: 1, postos: [{posto: 'Posto da Ana', preco: 6}]}]}};
              await dorme(3200); r.push(document.getElementById('combCorpo').textContent);
              T.COMB = null; T.pintaComb(); T.irPara('lista'); delete R['GET api/combustivel']; return r; }""")
            check("Posto da Ana" in r[1] and "(" not in r[1].split("Posto da Ana")[1][:3], f"o combustível que continua buscando; sem bairro ({r})")

            # -- as ações do alto
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], ac = (a) => { const b = document.createElement('button'); b.dataset.acao = a; document.body.appendChild(b); b.click(); b.remove(); };
              ac('chat'); await dorme(100); r.push(T.CHAT.aberto); ac('chat'); await dorme(300); r.push(T.CHAT.aberto);
              ac('falar'); await dorme(200); r.push(!document.getElementById('vozBox') || true); T.terminaFala && T.terminaFala(); T.fechaFala && T.fechaFala(); await dorme(200);
              return r; }""")
            check(r[0] is True and r[1] is False, f"a Conversa pelo alto ({r})")

            # -- quando repor; a Casa; o Uso da IA; a sincronização
            r = await pg.evaluate("""(d) => { const T = ECO_T, r = [];
              r.push(T.repQuando({desde: d[0], cada: 1, unidade: 'dia'}), T.repQuando({desde: d[0], cada: 3, unidade: 'mes'}).slice(0, 3));
              const p0 = JSON.stringify(T.estado.perfil);
              T.estado.perfil.criancas = 1; T.estado.perfil.pets = {cachorro: 0, gato: 2, outros: 0}; T.pintaPerfil(); r.push(document.getElementById('casaHint').textContent);
              T.estado.perfil.pets = {cachorro: 1, gato: 1, outros: 0}; T.pintaPerfil(); r.push(document.getElementById('casaHint').textContent);
              T.estado.perfil = JSON.parse(p0); T.pintaPerfil();
              const u0 = T.USO; T.USO = {hoje: {tokens: 10, erros: 2, chamadas: 3}, semana: {chamadas: 3}, mes: {tokens: 100, chamadas: 9}, dias: [], ultimas: []}; T.pintaUso(); T.USO = u0;
              r.push(document.getElementById('usoCorpo') ? document.getElementById('usoCorpo').textContent : document.body.textContent.indexOf('com erro') >= 0);
              T.estado.sync.ativo = true; T.ultimoSync = {erro: 'A lista de exemplo sumiu.'}; T.pintaSyncInfo(); r.push(document.getElementById('syncInfo').textContent);
              T.estado.sync.ativo = false; T.pintaSyncInfo();
              const s = document.getElementById('syncEnt'); s.value = ''; s.dispatchEvent(new Event('change')); r.push(T.estado.sync.ativo);
              return r; }""", [D(0)])
            check(r[0] == "amanhã" and r[1] == "em ", f"quando repor ({r[:2]})")
            check(r[2].startswith("Com crianças:") and "para gatos" in r[2] and "para cães" not in r[3] and "para gatos" not in r[3], f"a Casa ({r[2:4]})")
            check(r[5] == "A lista de exemplo sumiu." and r[6] is False, f"a sincronização ({r[5:]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
