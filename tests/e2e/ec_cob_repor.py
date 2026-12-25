# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os caminhos da Reposição que o ec_reposicao, o
# ec_repor e o ec_comprei não passam: o Comprei hoje de um item da Reposição a cada semanas, de um consumível do InventarIA
# (com e sem a duração) e de nada; o Dura quanto tempo? (sem o cartão, uma duração que não existe, a Reposição cheia, um
# item novo do InventarIA, o Agora não); o item escolhido de outro app (a duração do consumível em meses, semanas, dias, um
# ano e mais de um ano); o nome mudado à mão; o Salvar (vazio, o A cada fora, repetido, editar com e sem a origem, cheia); o
# Tirar de um que sumiu; o Hora de repor (já na lista, sem lista aberta, de volta do histórico, o Já tenho); as sugestões e
# o A cada que fecha pelo teclado. Pelo window.ECO_T (por_dentro.py); itens inventados.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [categoria("mercados", [("merc-azul", "Mercado Azul", 0.8)])], "lista": []}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "repor": {"cronologia": True, "inventario": True},
       "lista": [{"produto": "Arroz de Exemplo"}],
       "historico": [{"produto": "Sabão de Exemplo", "compras": ["2026-10-01"], "saiu": "2026-10-02"}],
       "reposicao": [{"id": "r1", "nome": "Café de Exemplo", "cada": 2, "unidade": "semana", "desde": "2026-01-01"},
                     {"id": "r2", "nome": "Arroz de Exemplo", "cada": 1, "unidade": "mes", "desde": "2026-01-01"},
                     {"id": "r3", "nome": "Sabão de Exemplo", "cada": 10, "unidade": "dia", "desde": "2026-01-01"}]}

FONTES = {"cronologia": {"tem": True, "itens": [{"nome": "Remédio de Exemplo"}]},
          "inventario": {"tem": True, "itens": [{"nome": "Filtro de Exemplo", "dias": 60}, {"nome": "Lâmpada de Exemplo"}, {"nome": "Pilha de Exemplo", "dias": 14},
                                                  {"nome": "Vela de Exemplo", "dias": 365}, {"nome": "Bucha de Exemplo", "dias": 10}, {"nome": "Tinta de Exemplo", "dias": 500}]}}

AVISO = """() => { window.aviso = async (f, ms = 80) => { const t = document.getElementById('toast'); await quieto(); t.hidden = true; t.textContent = '';
  const r = await f(); await dorme(ms); await quieto();
  // 1.138.0: com a máquina ocupada, o aviso pode chegar depois: espera até 2 s por ele
  for (let i = 0; i < 20 && (t.hidden || !t.textContent.trim()); i++) await dorme(100);
  return t.hidden ? '' : t.textContent.trim(); };
  window.envia = (campos) => aviso(async () => { Object.entries(campos).forEach(([k, v]) => { document.getElementById(k).value = v; }); document.getElementById('repForm').requestSubmit(); });
  // 1.143.0: o escolhido vira uma linha; o fonte() limpa as linhas antes, como uma Nova reposição limpa, e devolve o nome dela
  window.limpaVarios = () => { let b; while ((b = document.querySelector('#repVarios [data-rep-tira]'))) b.click(); };
  window.varios = () => [...document.querySelectorAll('#repVarios .rep-vario-n')].map((x) => x.textContent);
  window.fonte = (v) => { if (ECO_T.REP_EDIT === null || ECO_T.REP_EDIT === undefined) { limpaVarios(); document.getElementById('repNome').value = ''; }
    const s = document.getElementById('repFonte'); if (![...s.options].some((o) => o.value === v)) { const o = document.createElement('option'); o.value = v; s.appendChild(o); }
    s.value = v; s.dispatchEvent(new Event('change')); return [varios()[0] || document.getElementById('repNome').value, document.getElementById('repCada').value, document.getElementById('repUn').value]; };
  return true; }"""


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)
            await pg.evaluate(AVISO)
            await pg.evaluate("(f) => { ECO_T.REP_F = f; window.fetch0 = window.fetch; window.fetch = (u, o) => String(u).indexOf('api/reposicao') >= 0 ? Promise.resolve({json: () => Promise.resolve(f)}) : window.fetch0(u, o); }", FONTES)

            # -- o Comprei hoje: da Reposição (a cada semanas), de um consumível (com e sem a duração) e de nada
            r = await pg.evaluate("""() => { const T = ECO_T, c = (p) => { T.repComprou(p); return T.REP_COMP && [T.REP_COMP.rep, T.REP_COMP.con, T.REP_COMP.n, T.REP_COMP.un]; };
              return [c('Café de Exemplo'), c('Filtro de Exemplo'), c('Lâmpada de Exemplo'), c('Nada de Exemplo'), document.getElementById('repComprou').hidden]; }""")
            check(r[0][0] and r[0][1:] == [None, 2, "semana"] and r[1:] == [[None, "Filtro de Exemplo", 2, "mes"], [None, "Lâmpada de Exemplo", 0, "dia"], None, True], f"o Comprei hoje ({r})")
            # o Dura quanto tempo?
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], n0 = T.estado.reposicao.length;
              T.REP_COMP = null; T.repEscolheDur(1, 'mes'); r.push(T.estado.reposicao.length === n0);
              T.repComprou('Filtro de Exemplo'); document.querySelector('#repComprouOp [data-v="outro"]').click(); document.getElementById('repComprouOk').click(); r.push(!!T.REP_COMP);
              const rp = T.estado.reposicao; T.estado.reposicao = Array.from({length: 200}, (_, i) => ({id: 'x' + i, nome: 'Item ' + i, cada: 1, unidade: 'mes', desde: '2026-01-01'}));
              r.push(await aviso(async () => T.repEscolheDur(1, 'mes'))); T.estado.reposicao = rp;
              r.push(await aviso(async () => { document.querySelector('#repComprouOp [data-v="2mes"]').click(); }));
              const f = T.estado.reposicao.find((x) => x.nome === 'Filtro de Exemplo'); r.push(f && [f.origem, f.cada, f.unidade]);
              T.repComprou('Café de Exemplo'); document.getElementById('repComprouNao').click(); r.push(T.REP_COMP, document.getElementById('repComprou').hidden);
              return r; }""")
            check(r[0] is True and r[1] is True and r[2] == "A Reposição chegou a 200 itens.", f"sem o cartão, o Outro sem o número, cheia ({r[:3]})")
            check(r[3].startswith('"Filtro de Exemplo" volta') and r[4] == ["inventario", 2, "mes"], f"um item novo do InventarIA ({r[3:5]})")
            check(r[5] is None and r[6] is True, "o Agora não")

            # -- o item de outro app: a duração vira o A cada
            r = await pg.evaluate("""() => { const T = ECO_T; T.estado.reposicao = T.estado.reposicao.filter((x) => x.nome !== 'Filtro de Exemplo'); T.abreRep(null); const r = [fonte('sem-barra')];
              ['cronologia|Remédio de Exemplo', 'inventario|Filtro de Exemplo', 'inventario|Pilha de Exemplo', 'inventario|Vela de Exemplo', 'inventario|Bucha de Exemplo',
               'inventario|Tinta de Exemplo'].forEach((v) => r.push(fonte(v)));
              const n = document.getElementById('repNome'); n.value = 'Tinta mudada'; n.dispatchEvent(new Event('input', {bubbles: true})); r.push(T.REP_ORIGEM);
              return r; }""")
            check(r[1] == ["Remédio de Exemplo", "30", "dia"] and r[2] == ["Filtro de Exemplo", "2", "mes"] and r[3] == ["Pilha de Exemplo", "2", "semana"],
                  f"o remédio, os meses e as semanas ({r[1:4]})")
            check(r[4] == ["Vela de Exemplo", "12", "mes"] and r[5] == ["Bucha de Exemplo", "10", "dia"] and r[6] == ["Tinta de Exemplo", "17", "mes"],
                  f"um ano, dias e mais de um ano: os meses mais próximos, como no servidor ({r[4:7]})")
            check(r[7] == "", f"o nome mudado à mão deixa de ser do outro app ({r[7]})")

            # -- o Salvar
            r = await pg.evaluate("""async () => { const T = ECO_T, r = []; limpaVarios();
              r.push(await envia({repNome: '  ', repCada: '30'}), await envia({repNome: 'Leite de Exemplo', repCada: '0'}), await envia({repNome: 'café de exemplo', repCada: '3'}));
              const rp = T.estado.reposicao; T.estado.reposicao = Array.from({length: 200}, (_, i) => ({id: 'x' + i, nome: 'Item ' + i, cada: 1, unidade: 'mes', desde: '2026-01-01'}));
              r.push(await envia({repNome: 'Leite de Exemplo', repCada: '3'})); T.estado.reposicao = rp;
              fonte('cronologia|Remédio de Exemplo'); r.push(await envia({repCada: '30', repUn: 'xx'}));
              const m = T.estado.reposicao.find((x) => x.nome === 'Remédio de Exemplo'); r.push(m && [m.origem, m.unidade]);
              T.abreRep(m); fonte('inventario|Filtro de Exemplo'); r.push(await envia({repNome: 'Remédio de Exemplo', repCada: '2'}), m.origem);
              T.abreRep(m); const nm = document.getElementById('repNome'); nm.value = 'Remédio Mudado'; nm.dispatchEvent(new Event('input', {bubbles: true}));
              r.push(await envia({repNome: 'Remédio Mudado', repCada: '2', repUn: 'semana'}), m.origem === undefined, m.unidade);
              return r; }""")
            check(r[:3] == ["Escreva o item.", "A cada quanto? De 1 a 365.", '"Café de Exemplo" já está na reposição'], f"vazio, o A cada fora e repetido ({r[:3]})")
            check(r[3] == "A reposição chegou a 200 itens." and r[4].startswith('"Remédio de Exemplo" volta') and r[5] == ["cronologia", "dia"], f"cheia; novo de outro app ({r[3:6]})")
            check(r[6] == "Salvo" and r[7] == "inventario", f"editar com a origem de outro app ({r[6:8]})")
            check(r[8] == "Salvo" and r[9] is True and r[10] == "semana", f"editar sem a origem ({r[8:]})")

            # -- 1.143.0 (o dono: "cada vez que eu inserir ali do escolher de outro app deve criar uma linha nova de item"): vários
            # de uma vez, com o mesmo A cada; o repetido fica de fora; o X; o Adicionar e abrir outro; todos já na reposição
            r = await pg.evaluate("""async () => { const T = ECO_T, r = [], s = document.getElementById('repFonte');
              const escolhe = (v) => aviso(async () => { if (![...s.options].some((o) => o.value === v)) { const o = document.createElement('option'); o.value = v; s.appendChild(o); } s.value = v; s.dispatchEvent(new Event('change')); });
              T.estado.reposicao = T.estado.reposicao.filter((x) => !/^(Pilha|Vela|Bucha|Tinta) de Exemplo$/.test(x.nome));
              T.abreRep(null); document.getElementById('repNome').value = '';
              await escolhe('inventario|Pilha de Exemplo'); await escolhe('inventario|Vela de Exemplo');
              r.push(varios(), document.getElementById('repCada').value, document.getElementById('repUn').value, document.getElementById('repNome').placeholder);
              r.push(await escolhe('inventario|Vela de Exemplo'), await escolhe('cronologia|Café de Exemplo'), varios().length);
              await escolhe('inventario|Bucha de Exemplo'); document.querySelector('#repVarios [data-rep-tira="2"]').click(); r.push(varios());
              r.push(await envia({repNome: 'Café de Exemplo'}));
              const p = T.estado.reposicao.find((x) => x.nome === 'Pilha de Exemplo'), v = T.estado.reposicao.find((x) => x.nome === 'Vela de Exemplo');
              r.push(p && [p.cada, p.unidade, p.origem], v && [v.cada, v.unidade, v.origem]);
              T.abreRep(null); await escolhe('inventario|Bucha de Exemplo'); document.getElementById('repNome').value = 'Sabonete de Exemplo';
              r.push(await aviso(async () => document.getElementById('repOutro').click()), varios().length, document.getElementById('janela').hidden);
              await escolhe('inventario|Tinta de Exemplo'); T.estado.reposicao.push({id: 'zz', nome: 'Tinta de Exemplo', cada: 1, unidade: 'mes', desde: '2026-01-01'});
              r.push(await envia({repNome: ''}), await envia({repNome: '', repCada: '0'}));
              T.fechaJanela();
              return r; }""")
            check(r[0] == ["Pilha de Exemplo", "Vela de Exemplo"] and r[1:3] == ["2", "semana"] and r[3] == "Mais um item (opcional)", f"duas linhas; o A cada do primeiro ({r[:4]})")
            check(r[4] == '"Vela de Exemplo" já está aqui' and r[5] == '"Café de Exemplo" já está na reposição' and r[6] == 2, f"a repetida não entra ({r[4:7]})")
            check(r[7] == ["Pilha de Exemplo", "Vela de Exemplo"], f"o X tira a linha ({r[7]})")
            check(r[8] == "2 itens adicionados (1 já estava na reposição)" and r[9] == [2, "semana", "inventario"] and r[10] == [2, "semana", "inventario"], f"os dois com o mesmo A cada ({r[8:11]})")
            check(r[11] == "2 itens adicionados. Pode adicionar o próximo." and r[12] == 0 and r[13] is False, f"o Adicionar e abrir outro ({r[11:14]})")
            check(r[14] == "Esses itens já estão na reposição." and r[15] == "A cada quanto? De 1 a 365.", f"todos já na reposição; o A cada fora ({r[14:]})")

            # -- a lista da Reposição: tirar um que sumiu, editar
            r = await pg.evaluate("""async () => { const T = ECO_T, ul = document.getElementById('repLista');
              const b = document.createElement('button'); b.dataset.rep = 'nao-existe'; ul.appendChild(b); const m = await aviso(async () => b.click());
              const e = document.createElement('button'); e.dataset.rep = T.estado.reposicao[0].id; ul.appendChild(e); e.click(); const t = document.getElementById('jnTit').textContent;
              const s = document.getElementById('repSalvar'), sv = [s.textContent.trim(), s.querySelectorAll('svg').length];
              T.fechaJanela(true); return [m, t, sv]; }""")
            check(r[0] == "" and "Editar reposição" in r[1] and r[2] == ["Salvar", 1], f"tirar um que sumiu; editar, com o Salvar (1.87.3) ({r})")

            # -- o Hora de repor
            r = await pg.evaluate("""async () => { const T = ECO_T, ul = document.getElementById('repAgoraLista'), r = [], id = (n) => T.estado.reposicao.find((x) => x.nome === n).id;
              const toca = (k, v) => aviso(async () => { const b = document.createElement('button'); b.setAttribute(k, v); ul.appendChild(b); b.click(); });
              r.push(await toca('data-rep-por', id('Arroz de Exemplo')), await toca('data-rep-por', 'nao-existe'));
              T.estado.opcoes.listas = true; T.estado.listas = []; T.ui.listaAtual = ''; r.push(await toca('data-rep-por', id('Sabão de Exemplo')));
              T.estado.opcoes.listas = false; T.estado.listas = []; r.push(await toca('data-rep-por', id('Sabão de Exemplo')), await toca('data-rep-tenho', id('Café de Exemplo')));
              T.estado.opcoes.listas = true; T.estado.listas = []; T.ui.listaAtual = '';
              r.push(await aviso(async () => T.porTodos(['Item novo de Exemplo'])), await aviso(async () => T.porTodos([])));
              T.estado.opcoes.listas = false; T.estado.listas = []; T.pintaLista();
              return r; }""")
            # 1.133.0: o que já está na lista tem o Tirar da lista (com o Desfazer), no lugar do aviso «já está na lista»;
            # 1.132.0: com uma lista, sempre há a padrão aberta, então o «nada entra» é com as listas ligadas e nenhuma criada
            check(r[0] == '"Arroz de Exemplo" saiu da lista Desfazer' and r[1] == "" and r[2] == "Crie uma lista para pôr itens.", f"tirar da lista, sumiu, sem lista ({r[:3]})")
            check(r[3] == '"Sabão de Exemplo" voltou para a lista Desfazer' and r[4].startswith('"Café de Exemplo" volta'), f"de volta do histórico; o Já tenho ({r[3:5]})")
            check(r[5] == "Crie uma lista para pôr itens." and r[6] == "", f"o Pôr todos sem lista e sem nada faltando ({r[5:]})")

            # -- as sugestões do nome e o A cada pelo teclado
            r = await pg.evaluate("""() => { const T = ECO_T, f = T.SUG_FONTES.repor, i = document.createElement('input');
              i.value = 'a'; const a = f(i).length; i.value = 'exemplo'; const b = f(i);
              T.abreRep(null); const t = document.getElementById('repCadaTit'), a0 = t.getAttribute('aria-expanded');
              t.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true})); const a1 = t.getAttribute('aria-expanded');
              t.dispatchEvent(new KeyboardEvent('keydown', {key: ' ', bubbles: true})); t.dispatchEvent(new KeyboardEvent('keydown', {key: 'x', bubbles: true}));
              const a2 = t.getAttribute('aria-expanded'); T.fechaJanela(true); return [a, b.indexOf('Remédio de Exemplo') >= 0, b.indexOf('Café de Exemplo') >= 0, a0, a1, a2]; }""")
            check(r == [0, True, False, "true", "false", "true"], f"as sugestões e o A cada pelo teclado ({r})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
