# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os caminhos do toque nos botões da Minha lista
# (o #wish) que os outros testes não passam: o Selecionar, escolher e desfazer a escolha de uma loja e de um similar, o
# botão de um item que já saiu da lista, o similar que já está na lista ou sem lista aberta e o Tirar da lista numa lista
# pronta. Os botões são postos no #wish com os data-* que a tela usa; pelo window.ECO_T (por_dentro.py); nomes, lojas e
# valores inventados.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8), ("merc-verde", "Mercado Verde", 1.5)])],
    "lista": [{"produto": "Arroz de Exemplo", "precos": {"merc-azul": 20, "merc-verde": 22}, "base": {"quantidade": 1, "unidade": "kg"}}]}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"],
       "lista": [{"produto": "Arroz de Exemplo"}, {"produto": "Café de Exemplo"}]}

# um botão no #wish com os data-* que a tela usa; devolve o aviso que apareceu (ou "")
BT = """() => { window.bt = async (attrs, ms = 150) => {
  const t = document.getElementById('toast'); await quieto(); t.hidden = true; t.textContent = '';
  const b = document.createElement('button'); b.type = 'button';
  Object.entries(attrs).forEach(([k, v]) => b.setAttribute(k, String(v)));
  document.getElementById('wish').appendChild(b); b.click(); await dorme(ms); await quieto();
  return t.hidden ? '' : t.textContent.trim(); }; return true; }"""


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)
            await pg.evaluate(BT)

            # -- o Selecionar: o toque marca e desmarca
            sel = await pg.evaluate("""async () => { ECO_T.entraSel(); const k = ECO_T.norm('Arroz de Exemplo'), s0 = !!ECO_T.SELL; await bt({'data-selit': k});
              const a = !!(ECO_T.SELL && ECO_T.SELL.sel[k]), s1 = !!ECO_T.SELL; await bt({'data-selit': k}); const b = !!(ECO_T.SELL && ECO_T.SELL.sel[k]);
              ECO_T.saiSel(); await dorme(150); return [s0, s1, a, b]; }""")
            check(sel == [True, True, True, False], f"o Selecionar marca e desmarca ({sel})")

            # -- o botão de um item que já saiu da lista: nada acontece
            for k in ("data-esc-i", "data-qtd", "data-simtroca", "data-sim", "data-esc-sim"):
                msg = await pg.evaluate("(k) => bt({[k]: 99})", k)
                check(msg == "", f"{k} de um item que não existe: nada ({msg!r})")

            # -- escolher a loja no tamanho de sempre (vale a loja) e desfazer
            e1 = await pg.evaluate("""async () => { const m = await bt({'data-esc-i': 0, 'data-esc-rede': 'merc-azul', 'data-esc-q': 1});
              return [m, JSON.stringify(ECO_T.estado.lista[0].escolha)]; }""")
            check(e1[0] == "Escolhido: Mercado Azul para Arroz de Exemplo" and '"q":null' in e1[1], f"escolhido, no tamanho de sempre ({e1})")
            e2 = await pg.evaluate("""async () => [await bt({'data-esc-i': 0, 'data-esc-rede': 'merc-azul', 'data-esc-q': 1}),
              ECO_T.estado.lista[0].escolha === undefined]""")
            check(e2 == ["Escolha desfeita", True], f"o mesmo toque desfaz ({e2})")
            # sem o tamanho de sempre (o item sem preço): o tamanho fica
            e3 = await pg.evaluate("""async () => { await bt({'data-esc-i': 1, 'data-esc-rede': 'merc-verde', 'data-esc-q': 2, 'data-esc-obs': 'Pacote 2 kg'});
              const e = ECO_T.estado.lista[1].escolha; delete ECO_T.estado.lista[1].escolha; return e; }""")
            check(e3 == {"rede": "merc-verde", "q": 2, "obs": "Pacote 2 kg"}, f"o outro tamanho fica ({e3})")

            # -- escolher um similar e desfazer
            s1 = await pg.evaluate("""async () => [await bt({'data-esc-sim': 0, 'data-esc-rede': 'merc-verde', 'data-esc-q': 0, 'data-esc-obs': 'Arroz Parecido'}),
              JSON.stringify(ECO_T.estado.lista[0].escolha)]""")
            check(s1[0] == "Escolhido o similar Arroz Parecido" and '"sim":true' in s1[1] and '"q":null' in s1[1], f"o similar escolhido ({s1})")
            s2 = await pg.evaluate("""async () => [await bt({'data-esc-sim': 0, 'data-esc-rede': 'merc-verde', 'data-esc-q': 0, 'data-esc-obs': 'arroz parecido'}),
              ECO_T.estado.lista[0].escolha === undefined]""")
            check(s2 == ["Escolha desfeita", True], f"o mesmo similar desfaz ({s2})")

            # -- o similar para a lista: já está nela como outro item, o mesmo botão tira (1.95.0, o PADROES.md: «O botão que
            # põe também tira»), com o Desfazer; o que é o próprio item, o aviso; sem lista aberta, o aviso
            j1 = await pg.evaluate("""async () => { const n = ECO_T.estado.lista.length;
              const m = await bt({'data-simpor': 0, 'data-sim-nome': 'Café de Exemplo'}, 500), depois = ECO_T.estado.lista.length;
              const d = document.querySelector('#toast #selDesfazer'); if (d) d.click(); await dorme(300);
              return [m.replace(/\\s*Desfazer$/, '').toLowerCase(), n - depois, ECO_T.estado.lista.length === n]; }""")
            check(j1 == ['"café de exemplo" saiu da lista', 1, True], f"1.95.0: o similar que já está na lista sai pelo mesmo botão, e o Desfazer põe de volta ({j1})")
            j1b = await pg.evaluate("() => bt({'data-simpor': 0, 'data-sim-nome': ECO_T.estado.lista[0].produto}, 500)")
            check(j1b.endswith("já está na lista"), f"o similar que é o próprio item: o aviso ({j1b})")
            j2 = await pg.evaluate("""async () => { const T = ECO_T, o = T.estado.opcoes.listas, ls = T.estado.listas;
              T.estado.opcoes.listas = true; T.estado.listas = [];
              const m = await bt({'data-simpor': 0, 'data-sim-nome': 'Feijão de Exemplo'}, 500);
              T.estado.opcoes.listas = o; T.estado.listas = ls; return [m, T.estado.lista.length]; }""")
            check(j2 == ["Crie uma lista para pôr itens.", 2], f"sem lista, o similar não entra ({j2})")

            # -- 1.153.8: o Trocar por este leva as compras que o histórico tem com o nome novo (antes, elas se perdiam)
            tr = await pg.evaluate("""async () => { const T = ECO_T, foto = JSON.stringify([T.estado.lista, T.estado.historico]);
              T.estado.lista[0].compras = ['2026-10-02'];
              T.estado.historico = [{produto: 'Arroz parecido', compras: ['2026-09-01', '2026-10-02']}, {produto: 'Sal', compras: []}];
              await bt({'data-simtroca': 0, 'data-sim-nome': 'Arroz Parecido'}, 500);
              const r = [T.estado.lista[0].produto, T.estado.lista[0].compras.join(' '), T.estado.historico.map((h) => h.produto + ' ' + h.compras.length).join()];
              [T.estado.lista, T.estado.historico] = JSON.parse(foto); return r; }""")
            check(tr == ["Arroz parecido", "2026-09-01 2026-10-02", "Sal 0,Arroz de Exemplo 1"], f"1.153.8: o trocado leva as compras do histórico ({tr})")

            # -- Tirar da lista numa lista pronta: sai só dela quando está em outra; senão, sai da lista
            r1 = await pg.evaluate("""async () => { const T = ECO_T;
              T.estado.opcoes.listas = true;
              T.estado.listas = [{id: 'semanal', nome: 'Compra semanal'}, {id: 'mensal', nome: 'Compra mensal'}];
              T.ui.listaAtual = 'semanal';
              T.estado.lista[0].listas = ['semanal', 'mensal']; T.estado.lista[1].listas = ['semanal'];
              const a = await bt({'data-rm': 0}), l0 = T.estado.lista[0].listas.slice();
              const b = await bt({'data-rm': 1});
              return [a, l0, b, T.estado.lista.map((x) => x.produto)]; }""")
            check(r1[0].startswith('"Arroz de Exemplo" saiu de Compra semanal') and r1[0].endswith('Desfazer') and r1[1] == ["mensal"], f"sai só da lista aberta ({r1})")
            check(r1[2].startswith('"Café de Exemplo" saiu da lista e ficou no histórico') and r1[2].endswith('Desfazer') and r1[3] == ["Arroz de Exemplo"], f"numa lista só, sai da lista ({r1})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
