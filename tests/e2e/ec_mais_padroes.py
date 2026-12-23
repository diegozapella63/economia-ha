# 1.123.0. O dono, com os prints de Mais: «Ter opção de selecionar vários e apagar, igual os padrões dos outros apps» (a
# Reposição); «Opção de abrir e fechar tudo» (os Gráficos); «Espaçamentos entre os cards tudo errado» e «Baixar PDF fora do
# padrão» (o Relatório); «Esse espaçamento. Está correto? Exagerado não?» (Configurações › Opções); «o economia está com
# botões feios demais, é nosso padrão?» (as escolhas em botões); «Os balões de notificação do economia são muito feios» (o
# aviso embaixo); e, no Relatório do CorrerIA, «relatório não deve ter essa opção» (a seta de fechar). Casa inventada.
import asyncio
import datetime
import zoneinfo

from playwright.async_api import async_playwright

from base_e2e import ABAS, CEP, App, abrir_mais, check, espera, pagina, resumo

HOJE = datetime.datetime.now(zoneinfo.ZoneInfo("America/Sao_Paulo")).date()
DIA = lambda n: (HOJE + datetime.timedelta(days=n)).isoformat()  # noqa: E731
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Café Sol 500 g"}],
       "reposicao": [{"id": "aaaa1", "nome": "Ração Rex", "cada": 30, "unidade": "dia", "desde": DIA(-10)},
                     {"id": "bbbb2", "nome": "Sabão Coral", "cada": 2, "unidade": "semana", "desde": DIA(-3)},
                     {"id": "cccc3", "nome": "Vitamina D", "cada": 2, "unidade": "dia", "desde": DIA(0), "origem": "cronologia"}]}
VAOS = """(onde) => { const es = [...document.querySelectorAll(onde)].filter((e) => e.getClientRects().length);
  return es.slice(1).map((e, i) => Math.round(e.getBoundingClientRect().top - es[i].getBoundingClientRect().bottom)); }"""


def nomes(app):
    return sorted(r["nome"] for r in app.config_salva().get("reposicao", []))


async def main():
    with App(CFG, buscar=False) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            # ---- Reposição: a linha da contagem com o Selecionar
            await abrir_mais(pg, "reposicao")
            await espera(pg, "() => document.querySelectorAll('#repLista .hist-row').length === 3")
            check(await pg.text_content("#repN") == "3 itens" and await pg.is_visible("#repSel"), "a contagem e o Selecionar em cima da lista")
            lb = await pg.evaluate("""() => { const R = (i) => document.getElementById(i).getBoundingClientRect(), b = R('repBarra');
              return [Math.round(b.top - R('repAlto').bottom), Math.round(b.height), Math.round(R('repLista').top - b.bottom)]; }""")
            check(lb == [8, 40, 8], f"a linha da contagem: 40 px, a 8 px do Agrupar por e da lista ({lb})")
            await pg.click("#repSel")
            await espera(pg, "() => document.querySelectorAll('#repLista .rep-sel').length === 3 && !document.getElementById('selBar').hidden")
            m = await pg.evaluate("""() => { const li = document.querySelector('#repLista .rep-sel'), mk = li.querySelector('.sel-marca').getBoundingClientRect(), nm = li.querySelector('b').getBoundingClientRect();
              return {marca: mk.left < nm.left, largura: Math.round(mk.width), barra: document.getElementById('repBarra').hidden, acoes: [...document.querySelectorAll('#selAcoes button')].map((b) => [b.textContent.trim(), b.disabled])}; }""")
            check(m["marca"] and m["largura"] == 26 and m["barra"] and m["acoes"] == [["Apagar", True]], f"a marca na ponta esquerda; embaixo só o Apagar, apagado sem nada marcado ({m})")
            await pg.click('#repLista [data-selrep="aaaa1"]')
            await pg.click('#repLista [data-selrep="cccc3"]')
            check(await pg.text_content("#selN") == "2 selecionados", "dois marcados")
            await pg.click("#selApagarRep")
            await espera(pg, "() => document.getElementById('selBar').hidden && document.querySelectorAll('#repLista .hist-row').length === 1")
            # o aviso como o dos outros apps: o retângulo de cantos redondos, o Desfazer com o ícone, sem o sublinhado
            ts = await pg.evaluate("""() => { const t = document.getElementById('toast'), d = document.getElementById('selDesfazer'), c = getComputedStyle(t);
              return {raio: c.borderTopLeftRadius, flex: c.display, ic: !!d.querySelector('svg'), sub: getComputedStyle(d).textDecorationLine, peso: c.fontWeight}; }""")
            check(ts == {"raio": "16px", "flex": "flex", "ic": True, "sub": "none", "peso": "500"}, f"o aviso: cantos de 16 px, o Desfazer com o ícone e sem o sublinhado ({ts})")
            await pg.wait_for_timeout(900)
            check("2 itens saíram da reposição" in await pg.text_content("#toast") and nomes(app) == ["Sabão Coral"], f"o Apagar tira os dois e grava ({nomes(app)})")
            await pg.click("#selDesfazer")
            await espera(pg, "() => document.querySelectorAll('#repLista .hist-row').length === 3")
            await pg.wait_for_timeout(900)
            check(nomes(app) == ["Ração Rex", "Sabão Coral", "Vitamina D"], f"o Desfazer volta os dois ({nomes(app)})")
            # segurar o dedo num item começa com ele marcado; o Todos e o X
            await pg.dispatch_event('#repLista [data-rep="bbbb2"]', "contextmenu")
            await espera(pg, "() => !document.getElementById('selBar').hidden")
            check(await pg.text_content("#selN") == "1 selecionado" and await pg.get_attribute('#repLista [data-selrep="bbbb2"]', "aria-pressed") == "true", "segurar o dedo marca o item")
            await pg.click("#selTodos")
            check(await pg.text_content("#selN") == "3 selecionados", "o Todos marca os três")
            await pg.click("#selFim")
            await espera(pg, "() => document.getElementById('selBar').hidden && !!document.querySelector('#repLista [data-rep]')")
            # sair da tela acaba a seleção
            await pg.click("#repSel")
            await espera(pg, "() => !document.getElementById('selBar').hidden")
            await abrir_mais(pg, "graficos")
            check(await pg.evaluate("() => document.getElementById('selBar').hidden"), "sair da Reposição acaba o Selecionar")
            # ---- Configurações: as cinco abas inteiras no celular, só o nome, com 13 px (1.144.0; a revisão final: com o ícone, a
            # última ficava cortada em 390 px); no computador, com o ícone
            await abrir_mais(pg, "integracoes")
            for larg in (390, 600, 1280):
                await pg.set_viewport_size({"width": larg, "height": 844})
                await pg.wait_for_timeout(250)
                ab = await pg.evaluate(ABAS, "#maisAbas")
                check(ab["cabe"] and ab["alto"] == 50 and ab["marcadas"] == 1 and (ab["icones"] == 0 and ab["letra"] == "13px" if larg <= 600 else ab["icones"] == 5),
                      f"{larg} px: as abas das Configurações inteiras ({ab})")
            await pg.set_viewport_size({"width": 390, "height": 844})
            await pg.wait_for_timeout(250)
            await abrir_mais(pg, "graficos")
            # ---- Gráficos: a seta em cada cartão e o Abrir tudo / Fechar tudo
            await espera(pg, "() => document.querySelectorAll('#grCorpo .g-bloco').length >= 3")
            await espera(pg, "() => !document.querySelector('#mp-graficos .dobrar-tudo').hidden")
            g = await pg.evaluate("() => [document.querySelectorAll('#grCorpo .g-bloco.dobra').length, document.querySelectorAll('#grCorpo .g-bloco').length, document.querySelector('#mp-graficos .dobrar-tudo').textContent.trim()]")
            check(g[0] == g[1] and g[2] == "Fechar tudo", f"cada cartão abre e fecha; no alto, o Fechar tudo ({g})")
            await pg.click("#mp-graficos .dobrar-tudo")
            await espera(pg, "() => [...document.querySelectorAll('#grCorpo .g-bloco')].every((b) => b.classList.contains('fechada'))")
            check(await pg.text_content("#mp-graficos .dobrar-tudo") == "Abrir tudo", "o Fechar tudo fecha todos e vira o Abrir tudo")
            dl = await pg.evaluate("() => { const l = document.querySelector('#mp-graficos .dobrar-linha').getBoundingClientRect(); return [Math.round(l.height), Math.round(document.getElementById('grCorpo').getBoundingClientRect().top - l.bottom)]; }")
            check(dl == [40, 8], f"a linha do Abrir tudo: 40 px, a 8 px do primeiro cartão ({dl})")
            await pg.click("#mp-graficos .dobrar-tudo")
            await espera(pg, "() => ![...document.querySelectorAll('#grCorpo .g-bloco')].some((b) => b.classList.contains('fechada'))")
            v = await pg.evaluate("""() => { const c = document.querySelector('#grCorpo .g-bloco'), k = [...c.children].filter((e) => e.getClientRects().length);
              return k.slice(1).map((e, i) => Math.round(e.getBoundingClientRect().top - k[i].getBoundingClientRect().bottom)); }""")
            check(v and all(x == 18 for x in v), f"dentro do cartão, um vão só, 18 px ({v})")  # 1.138.0: os 18 px da skill padroes-tela
            # ---- Relatório: 18 px entre os blocos; o Mostrar itens e o Baixar PDF do mesmo tamanho
            for w, lado in ((430, True), (390, False)):
                await pg.set_viewport_size({"width": w, "height": 844})
                await abrir_mais(pg, "relatorio")
                await espera(pg, "() => document.querySelectorAll('#relCorpo .g-bloco').length >= 3")
                vs = await pg.evaluate(VAOS, "#relCorpo > *")
                check(vs and all(x == 18 for x in vs), f"{w} px › Relatório: 18 px entre os blocos ({vs})")
                t = await pg.evaluate("""() => { const t = document.querySelector('#mp-relatorio .rel-topo'), [a, b] = [...t.children].map((e) => e.getBoundingClientRect());
                  const pdf = document.getElementById('relPdf'), it = document.querySelector('.rel-itens');
                  return {cartao: t.classList.contains('panel'), mesma: Math.round(a.width) === Math.round(b.width) && Math.round(a.height) === Math.round(b.height), lado: Math.round(a.top) === Math.round(b.top),
                    pdf: pdf.classList.contains('btn') && pdf.textContent.trim(), ordem: t.firstElementChild === it, chave: it.querySelector('.switch').getBoundingClientRect().right > it.querySelector('.rel-itens-l').getBoundingClientRect().right,
                    vao: Math.round(document.getElementById('relCorpo').getBoundingClientRect().top - t.getBoundingClientRect().bottom)}; }""")
                # 1.136.0 (a skill padroes-tela, Sim ou não): a chave tem 50×30, como a .switch dos outros apps
                sw = await pg.evaluate("() => { const r = document.querySelector('.rel-itens .switch').getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; }")
                check(sw == [50, 30], f"{w} px · a chave com 50×30 ({sw})")
                rs = await pg.evaluate("""() => [document.querySelectorAll('#relCorpo .dobra, #relCorpo [aria-expanded]').length, getComputedStyle(document.getElementById('relPdf')).backgroundColor,
                  Math.round(document.getElementById('relPdf').getBoundingClientRect().height)]""")
                check(rs == [0, "rgb(26, 127, 55)", 50], f"{w} px › o Relatório sem a seta de fechar; o Baixar PDF no verde, com 50 px ({rs})")
                check(t["cartao"] and t["mesma"] and t["lado"] == lado and t["pdf"] == "Baixar PDF" and t["ordem"] and t["chave"] and t["vao"] == 18,
                      f"{w} px › o Mostrar itens e o Baixar PDF num cartão, do mesmo tamanho, {'lado a lado' if lado else 'um embaixo do outro'} ({t})")
            # ---- Configurações › Opções: 20 px entre uma opção e outra
            await abrir_mais(pg, "opcoes")
            o = await pg.evaluate("""() => { const p = document.querySelector('#mp-opcoes .panel.settings'), rs = [...p.querySelectorAll(':scope > .set-row')].filter((e) => e.getClientRects().length);
              return rs.slice(1).map((e, i) => Math.round(e.querySelector('.set-t').getBoundingClientRect().top - rs[i].getBoundingClientRect().bottom + parseFloat(getComputedStyle(rs[i]).paddingBottom))); }""")
            check(o and all(x == 20 for x in o), f"Opções: 20 px do fim de uma opção ao título da seguinte ({o})")
            # as escolhas em botões como as do CorrerIA: a borda, sem o fundo, o ícone, a marcada cheia e sem o ✓
            e = await pg.evaluate("""() => [...document.querySelectorAll('#opCombCada .pick, #opComb .pick')].map((b) => { const c = getComputedStyle(b);
              return [b.textContent.trim(), !!b.querySelector('svg.pick-ic'), c.borderTopLeftRadius, c.backgroundColor, getComputedStyle(b.querySelector('span'), '::before').content, Math.round(b.getBoundingClientRect().height)]; })""")
            check(len(e) == 10 and all(x[1] and x[2] == "12px" and x[4] in ("none", "normal") and x[5] == 50 for x in e)
                  and all(x[3] == "rgba(0, 0, 0, 0)" for x in e if x[0] in ("7 dias", "15 dias", "30 dias")), f"Combustíveis e Buscar o preço a cada: o ícone, a borda, sem fundo e sem o ✓ ({e[:3]})")
            await abrir_mais(pg, "casa")
            g7 = await pg.evaluate("""() => [...document.querySelectorAll('#mp-casa .group > h3')].filter((h) => h.getClientRects().length).map((h) => { let n = h.nextElementSibling;
              while (n && !n.getClientRects().length) n = n.nextElementSibling; return n ? Math.round(n.getBoundingClientRect().top - h.getBoundingClientRect().bottom) : 7; })""")
            check(g7 and all(x == 7 for x in g7), f"Casa: o título de cada campo a 7 px do que vem embaixo ({g7})")
            ic = await pg.evaluate("() => [...document.querySelectorAll('#catsCfg .pick, #pRestr .pick')].every((b) => !!b.querySelector('svg.pick-ic'))")
            check(ic, "Casa: os tipos de loja e as restrições com o ícone")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()
    resumo()


asyncio.run(main())
