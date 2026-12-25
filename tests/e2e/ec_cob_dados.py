# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os caminhos da aba Dados e do Uso da IA que o
# ec_dados, o ec_backup e o ec_uso não passam: as Versões anteriores (sem nenhuma, sem conexão, o Restaurar esta versão
# e o Cancelar, o servidor que recusa, com e sem o porquê, e a que sumiu), os Backups (a pasta share fora, sem conexão, o
# tamanho em MB e em KB, restaurar recusado e certo, o Criar backup recusado e sem conexão), o Começar do zero com um item
# e sem histórico (o Cancelar, recusado) e o Uso da IA (sem cota, com erro, sem as últimas, o dia escolhido, as IAs de cada
# provedor). Pelo window.ECO_T (por_dentro.py), com o fetch das rotas trocado pelo que cada caso pede; dados inventados.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [categoria("mercados", [("merc-azul", "Mercado Azul", 0.8)])], "lista": []}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "usar_ia": True, "ia": {"entidade": "ai_task.exemplo"}, "lista": [{"produto": "Arroz de Exemplo"}]}

# o fetch das rotas da aba Dados responde o que está em window.R[«rota»]: {ok, j}, 'cai' ou nada (a rota de verdade)
MOCK = """() => { const f0 = window.fetch; window.R = {};
  window.fetch = (u, o) => { const k = String(u).replace(/\\?.*/, ''), r = window.R[k]; if (!r) return f0(u, o);
    if (r === 'cai') return Promise.reject(new TypeError('Failed to fetch'));
    const j = typeof r.j === 'function' ? r.j() : r.j; return Promise.resolve({ok: r.ok, json: () => Promise.resolve(j)}); };
  window.corpo = () => document.getElementById('jnCorpo').textContent.replace(/\\u00a0/g, ' ').replace(/^(Abrir|Fechar) tudo/, '');
  window.toca = async (sel, ms = 120) => { const t = document.getElementById('toast'); await quieto(); t.hidden = true; t.textContent = '';
    const b = document.querySelector(sel); if (!b) return 'sem ' + sel; b.click(); await dorme(ms); await quieto(); return t.hidden ? '' : t.textContent.trim(); };
  window.cfg = () => JSON.parse(JSON.stringify(ECO_T.estado));
  return true; }"""

V = [{"nome": "v1.json", "quando": "2026-11-01T10:00:00-03:00", "motivo": "automática", "itens": 1, "cep": "01000-000"},
     {"nome": "v2.json", "quando": "2026-10-31T09:00:00-03:00", "motivo": "antes de importar", "itens": 3}]
BK = {"disponivel": True, "backups": [{"nome": "economia_1.zip", "quando": "2026-11-01T10:00:00-03:00", "tamanho": 2 * 1048576},
                                      {"nome": "economia_2.zip", "quando": "2026-10-30T10:00:00-03:00", "tamanho": 300}]}


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)
            await pg.evaluate(MOCK)

            # -- as Versões anteriores
            r = await pg.evaluate("""async (V) => { const T = ECO_T, r = [];
              R['api/versoes'] = {ok: true, j: {versoes: []}}; await toca('#verBtn'); r.push(corpo()); T.fechaJanela(true);
              R['api/versoes'] = 'cai'; await toca('#verBtn'); r.push(corpo()); T.fechaJanela(true);
              R['api/versoes'] = {ok: true, j: {versoes: V}}; await toca('#verBtn'); r.push(corpo());
              await toca('#jnCorpo [data-ver="0"]'); r.push(corpo()); await toca('#jnCorpo [data-ver-nao]'); r.push(corpo().indexOf('Restaurar esta versão?') < 0);
              await toca('#jnCorpo [data-ver="1"]'); R['api/versoes/restaurar'] = {ok: false, j: {erro: 'Versão estragada de exemplo.'}};
              await toca('#jnCorpo [data-ver-sim]'); r.push(corpo());
              T.VERSOES = V; T.corpoJanela(T.htmlVersoes()); await toca('#jnCorpo [data-ver="0"]'); R['api/versoes/restaurar'] = {ok: false, j: {}};
              await toca('#jnCorpo [data-ver-sim]'); r.push(corpo());
              T.corpoJanela(T.htmlVersoes()); await toca('#jnCorpo [data-ver="0"]'); const b = document.querySelector('#jnCorpo [data-ver-sim]'); b.dataset.verSim = '9';
              r.push(await toca('#jnCorpo [data-ver-sim]'));
              const c = cfg(); R['api/versoes/restaurar'] = {ok: true, j: {config: c}}; T.corpoJanela(T.htmlVersoes()); await toca('#jnCorpo [data-ver="0"]');
              r.push(await toca('#jnCorpo [data-ver-sim]'), T.JN); R['api/versoes'] = null; R['api/versoes/restaurar'] = null;
              return r; }""", V)
            check(r[0] == "Nenhuma versão anterior. A primeira aparece depois que você mudar alguma coisa." and r[1] == "Sem conexão com o Home Assistant.Tentar de novo", f"sem nenhuma; sem conexão ({r[:2]})")
            check("automática · 1 item · CEP 01000-000" in r[2] and "antes de importar · 3 itens" in r[2], f"as versões ({r[2]})")
            check("Restaurar esta versão?" in r[3] and r[4] is True, f"o Restaurar esta versão e o Cancelar ({r[3:5]})")
            # 1.152.0: com o Restaurar recusado, o aviso em cima e a lista embaixo, para tocar outra vez
            check(r[5].startswith("Versão estragada de exemplo.") and r[6].startswith("Não consegui restaurar. Tente de novo.") and all("CEP 01000-000" in x and "Restaurar esta versão?" not in x for x in r[5:7]) and r[7] == "",
                  f"recusada; a que sumiu ({r[5:8]})")
            check(r[8] == "Versão restaurada" and r[9] is None, f"restaurada ({r[8:]})")

            # -- os Backups
            r = await pg.evaluate("""async (BK) => { const T = ECO_T, r = [];
              R['api/backups'] = {ok: true, j: {disponivel: false, backups: []}}; T.BACKUPS = null; await toca('#bkVer'); r.push(corpo(), document.getElementById('bkMsg').textContent, document.getElementById('bkCriar').disabled);
              T.fechaJanela(true); R['api/backups'] = 'cai'; T.carregaBackups(); await dorme(80); r.push(document.getElementById('bkMsg').textContent + document.querySelectorAll('#bkMsg + .row-form [data-tenta="backups"]').length);
              R['api/backups'] = {ok: true, j: BK}; await toca('#bkVer'); r.push(corpo());
              await toca('#jnCorpo [data-bk="1"]'); r.push(corpo().indexOf('Restaurar este backup?') >= 0); await toca('#jnCorpo [data-bk-nao]');
              await toca('#jnCorpo [data-bk="0"]'); R['api/backup/restaurar'] = {ok: false, j: {}}; await toca('#jnCorpo [data-bk-sim]'); r.push(corpo());
              T.corpoJanela(T.htmlBackups()); await toca('#jnCorpo [data-bk="0"]'); document.querySelector('#jnCorpo [data-bk-sim]').dataset.bkSim = '9'; r.push(await toca('#jnCorpo [data-bk-sim]'));
              T.corpoJanela(T.htmlBackups()); await toca('#jnCorpo [data-bk="0"]'); R['api/backup/restaurar'] = {ok: true, j: {config: cfg()}};
              r.push(await toca('#jnCorpo [data-bk-sim]', 200));
              R['api/backup'] = {ok: false, j: {erro: 'Sem espaço de exemplo.'}}; await toca('#bkCriar'); r.push(document.getElementById('bkMsg').textContent);
              R['api/backup'] = {ok: false, j: {}}; await toca('#bkCriar'); r.push(document.getElementById('bkMsg').textContent);
              R['api/backup'] = 'cai'; await toca('#bkCriar'); r.push(document.getElementById('bkMsg').textContent, document.getElementById('bkCriar').disabled);
              R['api/backup'] = {ok: true, j: BK}; r.push(await toca('#bkCriar'));
              ['api/backups', 'api/backup', 'api/backup/restaurar'].forEach((k) => { R[k] = null; }); return r; }""", BK)
            check(r[0] == "Nenhum backup. Toque em Criar backup." and r[1].startswith("O app não consegue gravar na pasta do Home Assistant onde ficam os backups.") and r[2] is True, f"a pasta share fora ({r[:3]})")
            check(r[3] == "Sem conexão com o Home Assistant.1", f"sem conexão, com o Tentar de novo ({r[3]})")
            check("2,0 MB · economia_1.zip" in r[4] and "1 KB · economia_2.zip" in r[4] and r[5] is True, f"os backups ({r[4:6]})")
            check(r[6].startswith("Não consegui restaurar. Tente de novo.") and "economia_1.zip" in r[6] and r[7] == "" and r[8].startswith("Backup restaurado."), f"restaurar ({r[6:9]})")
            check(r[9] == "Sem espaço de exemplo." and r[10] == "Não consegui criar o backup. Tente de novo." and r[11].startswith("Sem conexão") and r[12] is False, f"o Criar backup ({r[9:13]})")
            check(r[13] == "Backup criado", f"criado ({r[13]})")

            # -- o Começar do zero
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], h0 = T.estado.historico, l0 = T.estado.lista;
              T.estado.historico = []; T.estado.lista = [{produto: 'Arroz de Exemplo', compras: []}]; await toca('#zeroBtn'); r.push(document.getElementById('zeroTxt').textContent);
              await toca('#zeroNao'); r.push(document.getElementById('zeroConf').hidden);
              T.estado.historico = [{produto: 'X', compras: [], saiu: '2026-10-01'}]; T.estado.lista = l0.concat([{produto: 'Y', compras: []}]); await toca('#zeroBtn');
              r.push(document.getElementById('zeroTxt').textContent);
              R['api/zerar'] = {ok: false, j: {}}; await toca('#zeroSim'); r.push(document.getElementById('zeroMsg').textContent, document.getElementById('zeroConf').hidden);
              T.estado.historico = h0; T.estado.lista = l0; R['api/zerar'] = null; return r; }""")
            check(r[0].startswith("Saem 1 item da lista, o perfil") and r[1] is True and r[2].startswith("Saem 2 itens da lista, 1 do histórico"), f"o texto ({r[:3]})")
            check(r[3] == "Não consegui apagar. Tente de novo." and r[4] is True, f"recusado ({r[3:]})")

            # -- o Uso da IA
            r = await pg.evaluate("""() => { const T = ECO_T, u0 = T.USO, ias0 = T.IAS, hoje = T.hojeSP(), ontem = new Date(Date.parse(hoje + 'T12:00:00Z') - 86400000).toISOString().slice(0, 10);  // no fuso daqui: depois das 21h, o do UTC já é hoje
              T.IAS = {tarefas: [{id: 'ai_task.google_ai', nome: 'Google AI Task'}], agentes: [{id: 'conversation.claude', nome: 'Claude'}]};
              T.USO = {hoje: {chamadas: 2, cota: 2}, semana: {chamadas: 3, erros: 1, tipos: {ler: 2, conversa: 5}, ias: {'ai_task.google_ai': 1}},
                mes: {chamadas: 2500, tokens: 2500000, ias: {'ai_task.openai_gpt': 1, 'conversation.claude': 1}},
                dias: [{dia: ontem, chamadas: 1, erros: 1, cota: 1}, {dia: hoje, chamadas: 0}],
                ultimas: [{tipo: 'ler', ia: 'ai_task.google_ai', resultado: 'cota', segundos: 1.5, tokens: 1200, imagens: 2, quando: new Date().toISOString()},
                          {tipo: 'outro', ia: 'ai_task.outra_ia', segundos: 2, tokens: 10, imagens: 1, quando: '2026-10-01T10:00:00-03:00'}]};
              T.usoDia = ontem; T.pintaUso(); const tx = (id) => document.getElementById(id).textContent.replace(/\\u00a0/g, ' ');
              const r = [tx('usoTiles'), tx('usoCap'), document.getElementById('usoCorpo').textContent, tx('usoUlt'), document.getElementById('usoProv').textContent];
              T.USO = {hoje: {chamadas: 0}, semana: {chamadas: 0}, mes: {chamadas: 0}, dias: [], ultimas: []}; T.usoDia = 'x'; T.pintaUso();
              r.push(tx('usoUlt'), tx('usoCap'), !document.getElementById('usoTipos') && document.getElementById('usoProv').hidden);
              T.USO = {}; T.pintaUso(); T.USO = u0; T.IAS = ias0; r.push(T.milTokens(null), T.nomeIA(null)); return r; }""")
            # 1.121.0 (o dono: "quando coloquei as opções DIRETO na ia ele deixou somente aquele informativo lá embaixo, que é o
            # certo … ajustar em todos os apps"): as IAs em uso todas pelo CorrerIA: só a nota do CorrerIA, mesmo com pedidos de
            # antes a uma IA do Home Assistant; a de pesquisar pelo Home Assistant: a nota do provedor dela também; sem nota
            # nenhuma (T5), o parágrafo some
            notas = await pg.evaluate("""() => { const T = ECO_T, u0 = T.USO, ia0 = T.estado.ia, hoje = T.hojeSP(), out = [];
              const ler = () => { const p = document.getElementById('usoProv'); return p.hidden ? null : [...p.querySelectorAll('p.uso-nota')].map((l) => l.textContent); };
              T.USO = {hoje: {chamadas: 1}, semana: {chamadas: 1, ias: {'ai_task.google_ai': 1}}, mes: {chamadas: 1, ias: {'ai_task.google_ai': 1}}, dias: [{dia: hoje, chamadas: 1}], ultimas: []};
              T.estado.ia = {conversa: 'correria.claude', fotos: '', busca: ''}; T.pintaUso(); out.push(ler());
              T.estado.ia = {conversa: 'correria.claude', fotos: '', busca: 'conversation.google_x'}; T.pintaUso(); out.push(ler());
              T.estado.ia = {conversa: 'ai_task.ia_sem_nome', fotos: '', busca: ''}; T.USO.semana.ias = {}; T.USO.mes.ias = {}; T.pintaUso(); out.push(ler());
              T.estado.ia = ia0; T.USO = u0; T.pintaUso(); return out; }""")
            central = "Claude e Gemini pelo CorrerIA: o consumo e o custo ficam no Uso da IA do CorrerIA; o limite de cada app, em Chaves para os apps."
            gemini = "Gemini: veja o consumo e o limite no Google AI Studio, em Dashboard › Usage. O saldo fica em Billing."
            check(notas == [[central], [central, gemini], None], f"as notas do Uso da IA: só a do CorrerIA; a do Gemini também; nenhuma ({notas})")
            check("2 recusados pelo limite" in r[0] and "1 com erro" in r[0] and "2,5 mi tokens" in r[0], f"os quadros ({r[0]})")
            check("1 pedido" in r[1] and "1 com erro" in r[1] and "1 recusado pelo limite" in r[1], f"o dia escolhido ({r[1]})")
            # 1.134.1 (o dono: "tirar fora esse em 7 dias de todos os apps"): sem o Em 7 dias, mesmo com os tipos da semana
            check("Em 7 dias" not in r[2], f"sem o Em 7 dias ({r[2][:160]})")
            check("2 imagens" in r[3] and "1 imagem" in r[3] and "outra ia" in r[3], f"as últimas ({r[3]})")
            check("Gemini" in r[4] and "OpenAI" in r[4] and "Claude" in r[4], f"os provedores ({r[4][:120]})")
            check(r[5] == "Nenhum pedido." and r[6] == "" and r[7] is True, f"sem pedidos ({r[5:8]})")
            check(r[8] == "0" and r[9] == "", f"os vazios ({r[8:]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
