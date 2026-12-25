# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os caminhos das listas prontas, do histórico,
# dos similares e do Selecionar que o ec_listas, o ec_selecionar e o ec_lista não passam: o Começar de novo, o Mover
# itens (marcar e desmarcar todos, um item, o destino), o Editar com e sem ícone, o nome repetido, a lista sem letras no
# nome, a 20ª lista, apagar a última com o Roteiro em Nenhuma; o histórico com mais de 99, a procura nele e o item que
# não entra; os similares (sem a busca direta, buscando, em litro e metro, da busca de antes); o Comparar sem a IA e o
# Selecionar (Alterar sem mudar nada, mudar o setor, pôr em outra lista e tirar de uma lista). Pelo window.ECO_T
# (por_dentro.py); listas, itens e valores inventados.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8), ("merc-verde", "Mercado Verde", 1.5)])],
    "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20, "merc-verde": 22}, "base": {"quantidade": 5, "unidade": "kg"}},
              {"produto": "Café de Exemplo", "precos": {"merc-azul": 15}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "opcoes": {"listas": True},
       "listas": [{"id": "semanal", "nome": "Compra semanal", "comprados": ["arroz de exemplo"]}, {"id": "mensal", "nome": "Compra mensal"}],
       "lista": [{"produto": "Arroz de Exemplo", "listas": ["semanal"]}, {"produto": "Café de Exemplo", "listas": ["semanal", "mensal"]},
                 {"produto": "Feijão de Exemplo", "listas": ["mensal"]}]}

# toca no botão (pelo seletor, dentro do #listasWrap) e devolve o aviso que apareceu (ou "")
TOCA = """() => { window.toca = async (sel, raiz = '#listasWrap', avisa = false) => {
  const t = document.getElementById('toast'); await quieto(); t.hidden = true; t.textContent = '';
  const b = document.querySelector(raiz + ' ' + sel) || document.querySelector('#jnCorpo ' + sel); if (!b) return 'sem ' + sel;  // 1.107.0: ou na janela
  b.click(); await dorme(120); await quieto();
  for (let i = 0; avisa && i < 19 && (t.hidden || !t.textContent.trim()); i++) await dorme(100);  // 1.144.0: como no envia()
  return t.hidden ? '' : t.textContent.trim(); };
  window.envia = async (nome) => { const t = document.getElementById('toast'); await quieto(); t.hidden = true; t.textContent = '';
    document.getElementById('listaNome').value = nome; document.getElementById('listaForm').requestSubmit(); await dorme(120); await quieto();
    // 1.138.0: com a máquina ocupada, o aviso pode chegar depois dos 120 ms: espera até 2 s por ele
    for (let i = 0; i < 19 && (t.hidden || !t.textContent.trim()); i++) await dorme(100);
    return t.hidden ? '' : t.textContent.trim(); };
  return true; }"""


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)
            await pg.evaluate(TOCA)

            # -- a semanal aberta: o Começar de novo
            r = await pg.evaluate("""async () => { await toca('[data-la="semanal"]'); const tem = !!document.querySelector('[data-lrecomecar]');
              return [tem, await toca('[data-lrecomecar]'), ECO_T.estado.listas[0].comprados.length]; }""")
            check(r == [True, "Compra semanal: pronta para a próxima compra", 0], f"o Começar de novo ({r})")
            r = await pg.evaluate("""async () => { const T = ECO_T; T.LISTA_ED = null; T.pintaListas();
              const b = document.createElement('button'); b.dataset.lrecomecar = 'nao-existe'; document.getElementById('listasExtra').appendChild(b);
              return toca('[data-lrecomecar="nao-existe"]'); }""")
            check(r == "", f"o Começar de novo de uma lista que não existe ({r})")

            # -- Mover itens: um destino só (já escolhido), marcar todos, desmarcar, um item, mover
            r = await pg.evaluate("""async () => { const T = ECO_T, txt = (s) => (document.querySelector('#listasWrap ' + s) || document.querySelector('#jnCorpo ' + s) || {}).textContent;
              await toca('[data-lmover]'); const r = [T.LISTA_ED.alvo, txt('[data-lmok]'), document.querySelector('[data-lmok]').disabled];
              await toca('[data-lmtodos]'); r.push(txt('[data-lmok]'), txt('[data-lmtodos]'));
              await toca('[data-lmtodos]'); r.push(txt('[data-lmok]'));
              const c = document.querySelector('[data-lmit="arroz de exemplo"]'); c.checked = true; c.dispatchEvent(new Event('change', {bubbles: true})); await dorme(50);
              r.push(txt('[data-lmok]'));
              await toca('[data-lmalvo="mensal"]'); r.push(T.LISTA_ED.alvo);
              r.push(await toca('[data-lmok]'), JSON.stringify(T.estado.lista[0].listas));
              return r; }""")
            check(r == ["mensal", "Mover", True, "Mover 2 itens", "Todos", "Mover", "Mover 1 item", "mensal",
                        '"Arroz de Exemplo" foi para Compra mensal', '["mensal"]'], f"o Mover itens ({r})")
            # mover sem destino: o item fica sem lista
            r = await pg.evaluate("""async () => { const T = ECO_T; T.ui.listaAtual = 'mensal'; T.LISTA_ED = {mover: 'mensal', alvo: '', sel: {'feijao de exemplo': true}};
              T.pintaListas(); document.querySelector('[data-lmok]').disabled = false;
              const m = await toca('[data-lmok]'); return [m, T.estado.lista[2].listas === undefined]; }""")
            check(r[1] is True, f"sem destino, o item fica sem lista ({r})")

            # -- Editar: o ícone (tocar de novo tira), o nome vazio, o nome repetido, salvar sem ícone
            r = await pg.evaluate("""async () => { const T = ECO_T; T.ui.listaAtual = 'semanal'; T.LISTA_ED = null; T.pintaLista();
              await toca('[data-lren="semanal"]'); const ic = document.querySelector('[data-lic]').dataset.lic;
              await toca('[data-lic="' + ic + '"]'); const a = T.LISTA_ED.icone; await toca('[data-lic="' + ic + '"]'); const b = T.LISTA_ED.icone;
              const vazio = await envia('   '), inval = document.getElementById('listaNome').getAttribute('aria-invalid');
              const rep = await envia('compra mensal'), ok = await envia('Compra da semana');
              return [a === ic, b, vazio, inval, rep, ok, T.estado.listas[0].nome, 'icone' in T.estado.listas[0]]; }""")
            check(r == [True, "", "", "true", "Já tem uma lista compra mensal.", "Lista salva", "Compra da semana", False], f"o Editar ({r})")
            # o Editar de uma lista com ícone começa com ele; salvar com ele
            r = await pg.evaluate("""async () => { const T = ECO_T; T.estado.listas[0].icone = '🛒'; T.LISTA_ED = {renomear: 'semanal'}; T.pintaListas();
              const ic = T.LISTA_ED.icone, m = await envia('Compra da semana'); return [ic, m, T.estado.listas[0].icone]; }""")
            check(r == ["🛒", "Lista salva", "🛒"], f"o Editar com o ícone ({r})")
            # outro formulário dentro das listas não conta; o X da janela fecha (1.107.0: sem o Cancelar)
            r = await pg.evaluate("""async () => { const T = ECO_T, f = document.createElement('form'); f.id = 'outro'; document.getElementById('listasExtra').appendChild(f);
              f.addEventListener('submit', (e) => e.preventDefault()); f.requestSubmit(); await dorme(50);
              T.LISTA_ED = {novo: true}; T.pintaListas(); const lx = document.querySelectorAll('#jnCorpo [data-lx]').length;
              document.getElementById('jnX').click(); await dorme(120); return [lx, T.LISTA_ED, document.getElementById('janela').hidden]; }""")
            check(r == [0, None, True], f"o X fecha a Nova lista ({r})")
            # 1.107.0: os campos da janela fecham pelo título (o aparelho lembra) e o Adicionar e abrir outro deixa a janela aberta, limpa
            r = await pg.evaluate("""async () => { const T = ECO_T; await toca('[data-lnova]'); const t = document.querySelector('#jnCorpo [data-ldobra="icone"]');
              t.click(); const a = [t.parentNode.classList.contains('fechado'), t.getAttribute('aria-expanded'), T.ui.listaFech.indexOf('icone') >= 0];
              t.click(); a.push(T.ui.listaFech.indexOf('icone') >= 0);
              document.getElementById('listaNome').value = 'Feira'; document.querySelector('#listaForm [data-loutro]').click(); await dorme(150); await quieto();
              a.push(document.getElementById('toast').textContent.trim(), !document.getElementById('janela').hidden, document.getElementById('listaNome').value, !!(T.LISTA_ED && T.LISTA_ED.novo),
                     T.estado.listas.some((l) => l.nome === 'Feira'));
              document.getElementById('jnX').click(); await dorme(120); return a; }""")
            check(r == [True, "false", True, False, "Adicionado. Pode adicionar o próximo.", True, "", True, True], f"os campos que fecham e o Adicionar e abrir outro ({r})")
            # a lista nova com um nome sem letras: o id «lista-…»
            r = await pg.evaluate("""async () => { const T = ECO_T; await toca('[data-lnova]'); return document.querySelector('#listaForm .btn[type=submit]').textContent.trim(); }""")
            check(r == "Adicionar", f"a lista nova com o Adicionar (1.87.3) ({r})")
            r = await pg.evaluate("""async () => { const T = ECO_T; const m = await envia('!!!');
              const l = T.estado.listas[T.estado.listas.length - 1]; return [m, l.id.indexOf('lista-') === 0, T.ui.listaAtual === l.id]; }""")
            check(r == ["Lista !!! criada", True, True], f"a lista sem letras no nome ({r})")
            # o submit sem o LISTA_ED (a janela foi desenhada de novo)
            r = await pg.evaluate("""async () => { const T = ECO_T; T.LISTA_ED = {novo: true}; T.pintaListas(); T.LISTA_ED = null;
              return envia('Compra do mês'); }""")
            check(r == "Lista Compra do mês criada", f"o Criar sem o estado do formulário ({r})")

            # -- 20 listas: sem o + Nova
            r = await pg.evaluate("""() => { const T = ECO_T, ls = T.estado.listas; T.estado.listas = Array.from({length: 20}, (_, i) => ({id: 'l' + i, nome: 'Lista ' + i}));
              T.LISTA_ED = null; T.pintaListas(); const r = !!document.querySelector('[data-lnova]'); T.estado.listas = ls; T.pintaListas(); return r; }""")
            check(r is False, "com 20 listas, sem o + Nova")

            # -- 1.132.0: a última lista não se apaga (sempre há uma padrão): sem o Apagar lista, e o da janela de antes avisa
            r = await pg.evaluate("""async () => { const T = ECO_T; T.estado.listas = [{id: 'unica', nome: 'Única'}]; T.estado.lista.forEach((it) => { it.listas = ['unica']; });
              T.ui.listaAtual = 'unica'; T.estado.roteiro.listas = [T.NENHUMA, 'unica']; T.LISTA_ED = null; T.pintaLista();
              const sem = await toca('[data-ldel="unica"]'); T.LISTA_ED = {apagar: 'unica'}; T.pintaListas(); const m = await toca('[data-lapagar="unica"]');
              return [sem, m, T.estado.listas.length, T.ui.listaAtual, T.estado.lista.every((it) => it.listas && it.listas[0] === 'unica')]; }""")
            check(r == ['sem [data-ldel="unica"]', "Sempre precisa haver uma lista padrão.", 1, "unica", True], f"a última lista fica ({r})")

            # -- o histórico: mais de 99, a procura e o item que não entra
            r = await pg.evaluate("""async () => { const T = ECO_T, h0 = T.estado.historico;
              T.estado.historico = Array.from({length: 120}, (_, i) => ({produto: 'Item ' + i, compras: i % 2 ? ['2026-10-0' + (i % 9 + 1)] : [], saiu: '2026-10-01'}));
              T.estado.historico[1].compras = ['2026-10-01', '2026-10-02'];
              T.HIST_ABERTO = true; T.pintaHist(); const r = [document.getElementById('histN').textContent];
              const ni = document.getElementById('novoItem');
              ni.value = 'Item 11'; ni.dispatchEvent(new Event('input', {bubbles: true})); await dorme(50); r.push(document.getElementById('histMeta').textContent);
              ni.value = 'zzz'; ni.dispatchEvent(new Event('input', {bubbles: true})); await dorme(50); r.push(document.getElementById('histMeta').textContent);
              ni.value = ''; ni.dispatchEvent(new Event('input', {bubbles: true})); await dorme(50);
              r.push([...document.querySelectorAll('#histLista small')].slice(0, 2).map((s) => s.textContent));
              r.push(await toca('.hist-tirar', '#histLista', true));
              const b = document.createElement('button'); b.dataset.hist = '999'; document.getElementById('histLista').appendChild(b);
              r.push(await toca('[data-hist="999"]', '#histLista'));
              T.estado.listas = [{id: 'a', nome: 'A'}]; T.ui.listaAtual = ''; T.pintaHist();
              r.push(await toca('.hist-add', '#histLista', true));
              T.estado.historico = []; T.pintaHist(); r.push(document.getElementById('histMeta').textContent, document.getElementById('histN').hidden, document.getElementById('histBtn').hidden);
              T.estado.historico = h0; T.HIST_ABERTO = false; T.pintaHist(); return r; }""")
            check(r[0] == "99+", f"mais de 99 no histórico ({r[0]})")
            check(r[1] == 'Com "Item 11":' and r[2] == 'Nada com "zzz" no histórico.', f"a procura no histórico ({r[1:3]})")
            check(r[3][0].startswith("Comprou 2 vezes") and r[3][1].startswith("Comprou 1 vez,"), f"as compras ({r[3]})")
            # 1.132.0: sem lista aberta, o item volta para a lista padrão
            check(r[4].endswith("saiu do histórico") and r[5] == "" and r[6].startswith('"Item 17" voltou'), f"tirar, o que não existe e sem lista aberta ({r[4:7]})")
            # 1.108.0 (o dono: "Espaçamentos fora do padrão"): sem itens, o quadrinho do Histórico some, e sem a frase de explicação
            check("ficam aqui" not in r[7] and r[8] is True and r[9] is True, f"o histórico vazio: o quadrinho some ({r[7:]})")

            # -- os similares
            si = await pg.evaluate("""() => { const T = ECO_T, it = {produto: 'Arroz de Exemplo', similares: true}, x = {it: it, i: 0}, p = T.precosDe('Arroz de Exemplo');
              const info = T.itemCru('Arroz de Exemplo'), s0 = info.similares, d0 = T.estado.opcoes.lojas_diretas, b0 = T.BUSCA_IT, sv0 = T.SIM_SALVOS;
              const txt = (h) => { const d = document.createElement('div'); d.innerHTML = h; return d.textContent; };
              const r = [T.blocoSimilares({it: {produto: 'Arroz de Exemplo'}, i: 0}, p)];
              info.similares = []; T.estado.opcoes.lojas_diretas = false; r.push(txt(T.blocoSimilares(x, p)));
              T.estado.opcoes.lojas_diretas = true; T.BUSCA_IT = {[T.norm('Arroz de Exemplo')]: {nome: 'Arroz de Exemplo', estado: 'buscando', msg: ''}}; r.push(txt(T.blocoSimilares(x, p))); T.BUSCA_IT = {};
              r.push(txt(T.blocoSimilares(x, p)));
              info.similares = [{rede: 'merc-azul', nome: 'Óleo Parecido 1 L', preco: 9, quantidade: 1, unidade: 'L'}]; r.push(txt(T.blocoSimilares(x, p)));
              info.similares = [{rede: 'merc-azul', nome: 'Fita Parecida 10 m', preco: 9, quantidade: 10, unidade: 'm'}]; r.push(txt(T.blocoSimilares(x, [])));
              info.similares = [{rede: 'merc-azul', nome: 'Arroz Parecido 5 kg', preco: 15, quantidade: 5, unidade: 'kg'}, {rede: 'merc-verde', nome: 'Arroz Outro 5 kg', preco: 16, quantidade: 5, unidade: 'kg'},
                {rede: 'merc-verde', nome: 'Arroz Caro 5 kg', preco: 30, quantidade: 5, unidade: 'kg'}];
              r.push(txt(T.blocoSimilares(x, p)));
              info.similares = [{rede: 'merc-azul', nome: 'Arroz Caro 5 kg', preco: 30, quantidade: 5, unidade: 'kg'}]; r.push(txt(T.blocoSimilares(x, p)));
              info.similares = []; T.SIM_SALVOS = {'Arroz de Exemplo': {em: '2026-10-01', itens: [{rede: 'merc-azul', nome: 'Arroz Guardado 5 kg', preco: 14, quantidade: 5, unidade: 'kg'}]}};
              r.push(txt(T.blocoSimilares(x, p)));
              info.similares = s0; T.estado.opcoes.lojas_diretas = d0; T.BUSCA_IT = b0; T.SIM_SALVOS = sv0; return r; }""")
            check(si[0] == "", "sem os similares pedidos, nada")
            check(si[1].startswith("Os similares vêm da busca direta") and si[2] == "Buscando similares…" and si[3].startswith("Nenhum similar na última busca"),
                  f"sem similares ({si[1:4]})")
            check("por litro" in si[4] and "por metro" in si[5] and "mais em conta" not in si[5], f"em litro e em metro ({si[4:6]})")
            check("2 saem mais em conta que o item." in si[6] and "Nenhum sai mais em conta" in si[7], f"quantos saem mais em conta ({si[6:8]})")
            check("Da busca de 01/10." in si[8] and "1 sai mais em conta" in si[8], f"os similares de uma busca de antes ({si[8]})")

            # -- o Comparar sem a IA e o sair sem o Comparar
            r = await pg.evaluate("""() => { const T = ECO_T, ia = T.estado.usar_ia; T.estado.usar_ia = false; T.entraComparar(); const a = T.CMP;
              T.estado.usar_ia = ia; let f = 0; T.saiComparar(() => { f++; }); return [a, f]; }""")
            check(r == [None, 1], f"o Comparar sem a IA; sair sem ele ({r})")

            # -- o Selecionar: Alterar sem mudar nada, o setor, outra lista e tirar de uma lista
            r = await pg.evaluate("""async () => { const T = ECO_T;
              T.estado.listas = [{id: 'semanal', nome: 'Compra semanal'}, {id: 'mensal', nome: 'Compra mensal'}];
              T.estado.lista = [{produto: 'Arroz de Exemplo', listas: ['semanal', 'mensal'], escolha: {rede: 'merc-azul'}}, {produto: 'Café de Exemplo', listas: ['semanal']}];
              T.ui.listaAtual = 'semanal'; T.pintaLista();
              T.entraSel('arroz de exemplo'); await dorme(50);
              const r = [document.getElementById('selN').textContent];
              // 1.126.0: o Alterar é uma janela; o Salvar dela sem mudança só fecha
              await toca('#selAlterar', '#selBar'); r.push(!document.getElementById('janela').hidden, document.getElementById('jnCorpo').textContent.indexOf('Mover para a lista') >= 0);
              T.JN.salvar(); await dorme(200); r.push(T.SELL.alt, document.getElementById('janela').hidden);
              await toca('#selAlterar', '#selBar'); await toca('[data-selcampo="setor"][data-v="farmacias"]', '#selBar');
              await toca('[data-selcampo="lista"][data-v="mensal"]', '#selBar');
              await toca('#selSalvar', '#selBar'); await dorme(200);
              r.push(document.getElementById('toast').textContent.trim(), T.estado.lista[0].setor, T.estado.lista[0].escolha === undefined, JSON.stringify(T.estado.lista[0].listas));
              return r; }""")
            check(r[0] == "1 selecionado" and r[1] is True and r[2] is True and r[3] is None and r[4] is True, f"o Alterar sem mudar nada ({r[:5]})")
            check(r[5].startswith("1 item alterado") and r[6] == "farmacias" and r[7] is True and r[8] == '["mensal"]', f"o setor e a outra lista ({r[5:]})")
            r = await pg.evaluate("""async () => { const T = ECO_T; T.saiSel(); await dorme(80);
              T.estado.lista = [{produto: 'Arroz de Exemplo', listas: ['semanal', 'mensal'], setor: 'farmacias'}, {produto: 'Café de Exemplo', listas: ['semanal']}];
              T.ui.listaAtual = 'semanal'; T.pintaLista(); T.entraSel(); await dorme(50);
              await toca('#selTodos', ''); const n = document.getElementById('selN').textContent;
              await toca('#selAlterar', '#selBar'); await toca('[data-selcampo="setor"][data-v="auto"]', '#selBar'); await toca('#selSalvar', '#selBar');
              await dorme(200); const s = T.estado.lista[0].setor;
              await dorme(80); T.entraSel(); await dorme(50); await toca('#selTodos', ''); await toca('#selAlterar', '#selBar');
              await toca('#selRemover', '#selBar'); await dorme(200); const m = document.getElementById('toast').textContent.trim();
              return [n, s, m, T.estado.lista.map((x) => x.produto + ':' + (x.listas || []).join(','))]; }""")
            check(r[0] == "2 selecionados" and r[1] is None, f"todos e o setor automático ({r[:2]})")
            check(r[2].startswith("2 itens saíram de Compra semanal") and r[3] == ["Arroz de Exemplo:mensal"], f"tirar desta lista ({r[2:]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
