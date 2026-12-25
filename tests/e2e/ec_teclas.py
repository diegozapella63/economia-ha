# O teclado no computador (o pagina/teclas.js, igual em todos os apps; PADROES.md, «Teclado no computador» e «O contorno
# do foco só com o teclado»), na página sozinha (o modo exemplo do ec_exemplo, sem servidor nem porta) a 1280 px, sem
# toque: o data-foco, o F2 e o F4, as setas nas escolhas em botões, o Tab preso na janela, o Esc, a dica «Salvar (F4)» e
# a busca com a lista de resultados (data-resultados).
import asyncio

from playwright.async_api import async_playwright

from base_e2e import abre_acoes, abrir_mais, check, espera, fecha_janela, novo_item, resumo
from ec_exemplo import abrir

FOCO = "() => { const a = document.activeElement; return a ? (a.id || (a.textContent || '').trim()) : null; }"
TOAST = "() => { const t = document.getElementById('toast'); return t.hidden ? '' : t.textContent; }"
# a janela aberta, depois da animação: a largura, o meio (a diferença do meio da tela), se cabe e se é a do Falar
MEDE = """() => { const j = document.querySelector('#janela .janela'), r = j.getBoundingClientRect(), W = document.documentElement.clientWidth;
  return { w: Math.round(r.width), meio: Math.round((r.left + r.right) / 2 - W / 2), falar: j.classList.contains('falar'),
           dentro: r.left >= -0.5 && r.right <= W + 0.5 && r.top >= -0.5 && r.bottom <= innerHeight + 0.5 }; }"""
# a janela parada: só contam as animações do tempo (1.151.0: a linha do pé anda com a rolagem, e essa nunca acaba)
PARADA = """() => { const j = document.querySelector('#janela .janela'); return !document.getElementById('janela').hidden
  && !j.getAnimations({subtree: true}).some((a) => a.playState === 'running' && a.timeline === document.timeline && a.effect.getTiming().iterations !== Infinity); }"""


async def main():
    async with async_playwright() as p:
        b, pg = await abrir(p, largura=1280, altura=900, toque=False)
        foco = lambda: pg.evaluate(FOCO)  # noqa: E731

        # ----- o contorno do foco: o teclado marca «teclado», o mouse «ponteiro» -----
        await pg.keyboard.press("Tab")
        check(await pg.evaluate("document.documentElement.dataset.foco") == "teclado", "o Tab marca o data-foco «teclado»")
        await pg.click('#lado [data-lado="lista"]')
        check(await pg.evaluate("document.documentElement.dataset.foco") == "ponteiro", "o clique marca «ponteiro»")
        # (no Agora: nas Ofertas, com a IA, o Adicionar é o Encarte ou print de preços, desde a 1.128.0)

        # ----- o F2: a janela Novo item (1.108.0), com o foco no campo do produto novo -----
        await pg.keyboard.press("F2")
        await espera(pg, "() => document.activeElement && document.activeElement.id === 'novoItem'")
        check(await pg.text_content("#jnTitTxt") == "Novo item", "o F2 abre o Novo item com o foco no produto novo")
        await fecha_janela(pg)

        # ----- as setas numa escolha em botões (as Paradas do Roteiro) -----
        await pg.click('#lado [data-lado="roteiro"]')
        await pg.focus("#rotParadas button >> nth=0")
        await pg.keyboard.press("ArrowRight")
        check(await foco() == "2", "a seta para o lado vai à opção do lado")
        await pg.keyboard.press("End")
        check(await foco() == "4", "o End vai à última")
        await pg.keyboard.press("Home")
        check(await foco() == "1", "o Home vai à primeira")
        await pg.keyboard.press("ArrowLeft")
        check(await foco() == "1", "na primeira, a seta para trás fica nela")
        await pg.keyboard.press("ArrowDown")
        check(await foco() == "1", "sem linha embaixo e fora de uma janela, a seta para baixo não sai da escolha")
        await pg.keyboard.press("ArrowRight")
        await pg.keyboard.press("ArrowRight")
        await pg.keyboard.press("Space")
        check(await pg.get_attribute("#rotParadas button >> nth=2", "aria-pressed") == "true", "o Espaço escolhe a opção com o foco (3 paradas)")

        # ----- o F4 sem janela: o botão verde do cartão onde está o foco -----
        # (1.101.0: o Onde não tem mais o Salvar desde a 1.98.0; o cartão do Nunca mostrar tem o Adicionar verde)
        await abrir_mais(pg, "casa", computador=True)
        await pg.fill("#nuncaProdIn", "Produto Exemplo")
        await pg.keyboard.press("F4")
        await espera(pg, "() => document.getElementById('pNuncaProd').textContent.indexOf('Produto Exemplo') >= 0")
        check(await pg.input_value("#nuncaProdIn") == "", "o F4 no campo toca no Adicionar do cartão")

        # ----- numa janela: o foco nela, o Tab preso, a dica do F4, o F4 e o Esc -----
        await abrir_mais(pg, "reposicao", computador=True)
        # 1.109.0 (o dono: "deletar o nova reposição debaixo, já tem o de cima"): mesmo com a lista vazia, só o do alto
        check(await pg.locator("#repLista button").count() == 0, "a lista vazia sem a Nova reposição no fim")
        await pg.click('.top-acts [data-acao="adicionar"]')
        await espera(pg, "() => !document.getElementById('janela').hidden")
        check(await foco() == "repNome", "a janela abre com o foco no nome (no computador)")
        paradas = []
        for _ in range(4):
            await pg.keyboard.press("Tab")
            paradas.append(await foco())
        check(paradas == ["repCada", "Dias", "repOutro", "repSalvar"], f"o Tab anda só dentro da janela, com uma parada nos botões da unidade (1.144.0) ({paradas})")
        await pg.keyboard.press("Tab")
        check(await foco() == "repNome", "do último, o Tab volta ao começo")
        await pg.keyboard.press("Shift+Tab")
        check(await foco() == "repSalvar", "o Shift+Tab do primeiro vai ao último")
        await pg.hover("#repSalvar")
        check(await pg.get_attribute("#repSalvar", "title") == "Adicionar (F4)", "passando o mouse, o Adicionar diz a tecla (1.87.3)")
        await pg.focus("#repNome")
        await pg.keyboard.press("F4")
        await espera(pg, "() => document.getElementById('repNome').getAttribute('aria-invalid') === 'true'")
        check(await pg.locator("#janela").is_visible(), "o F4 com o nome vazio: a borda vermelha e a janela continua")
        await pg.fill("#repNome", "Filtro de água")
        await pg.fill("#repCada", "3")
        await pg.keyboard.press("F4")
        await espera(pg, "() => document.getElementById('janela').hidden")
        check("Filtro de água" in await pg.text_content("#repLista"), "o F4 salva e a reposição entra na lista")
        # com uma reposição na lista, também o Adicionar do alto
        await pg.click('.top-acts [data-acao="adicionar"]')
        await espera(pg, "() => !document.getElementById('janela').hidden")
        await pg.keyboard.press("Escape")
        await espera(pg, "() => document.getElementById('janela').hidden")
        check(True, "o Esc fecha a janela")

        # ----- a busca com a lista de resultados (data-resultados), como nos outros apps, numa janela -----
        await pg.click('.top-acts [data-acao="adicionar"]')
        await espera(pg, "() => !document.getElementById('janela').hidden")
        await pg.evaluate("""() => document.getElementById('jnCorpo').insertAdjacentHTML('afterbegin',
            '<input type="search" id="tQ" aria-label="Procurar"><ul data-resultados><li><button type="button">Ana</button></li>'
            + '<li><button type="button">Beto</button></li><li><button type="button">Caio</button></li></ul>')""")
        await pg.focus("#tQ")
        await pg.keyboard.press("ArrowDown")
        check(await foco() == "Ana", "na busca, a seta para baixo vai ao primeiro resultado")
        await pg.keyboard.press("ArrowDown")
        check(await foco() == "Beto", "as setas descem nos resultados")
        await pg.keyboard.press("End")
        check(await foco() == "Caio", "o End vai ao último resultado")
        await pg.keyboard.press("ArrowDown")
        check(await foco() == "Caio", "no último, a seta para baixo fica nele")
        await pg.keyboard.press("Home")
        await pg.keyboard.press("ArrowUp")
        check(await foco() == "tQ", "no primeiro, a seta para cima volta ao campo")
        await pg.keyboard.press("ArrowDown")
        await pg.keyboard.press("Tab")
        check(await foco() == "repNome", "de um resultado, o Tab pula a lista")
        await pg.focus("#tQ")
        await pg.keyboard.press("Tab")
        check(await foco() == "repNome", "do campo, o Tab também pula a lista")
        await pg.focus("#tQ")
        await pg.keyboard.press("ArrowDown")
        await pg.keyboard.press("Shift+Tab")
        check(await foco() == "tQ", "de um resultado, o Shift+Tab volta ao campo")
        await pg.keyboard.press("Escape")
        if await pg.locator("#sairJn").is_visible():
            await pg.click("#sairDescartar")
        await espera(pg, "() => document.getElementById('janela').hidden")

        # ----- as cores da Aparência, 4 por linha: para baixo e para cima, a da mesma coluna -----
        await abrir_mais(pg, "aparencia", computador=True)
        await pg.focus('#cores [data-v="vermelho"]')
        # a posição dentro do quadro das cores: o foco pode rolar a página entre uma medida e outra (o GitHub pegou)
        POS = ("() => { const a = document.activeElement, r = a.getBoundingClientRect(), c = document.getElementById('cores').getBoundingClientRect();"
               " return [a.dataset.v, Math.round(r.left - c.left + r.width / 2), Math.round(r.top - c.top)]; }")
        v0, x0, y0 = await pg.evaluate(POS)
        await pg.keyboard.press("ArrowDown")
        v1, x1, y1 = await pg.evaluate(POS)
        check(v1 == "verde" and y1 > y0 and abs(x1 - x0) < 30, f"nas cores (4 por linha, o PADROES.md), a seta para baixo vai à da linha de baixo, na mesma coluna ({v0} → {v1})")
        await pg.keyboard.press("ArrowUp")
        v2, x2, y2 = await pg.evaluate(POS)
        check(y2 < y1 and abs(x2 - x1) < 30, f"e a seta para cima, à da linha de cima, na mesma coluna ({v1} → {v2})")

        # ----- uma escolha em botões numa janela (o Desconto de uma loja) -----
        await abrir_mais(pg, "lojas", computador=True)
        await abre_acoes(pg.locator("#mp-lojas li.row", has=pg.locator('input[data-rede="panvel"]')))
        await pg.click('[data-desc="panvel"]')
        await espera(pg, "() => !document.getElementById('janela').hidden && !!document.getElementById('descPcts')")
        await pg.focus("#descPcts button >> nth=0")
        await pg.keyboard.press("ArrowDown")
        check(await foco() == "descComo", "numa janela, sem linha embaixo, a seta para baixo vai ao campo seguinte")
        await pg.keyboard.press("Shift+Tab")
        check(await pg.evaluate("() => !!document.activeElement.closest('#descPcts')"), "o Shift+Tab volta à escolha do desconto (uma parada só)")
        await pg.keyboard.press("Escape")
        await espera(pg, "() => document.getElementById('janela').hidden")

        # ----- o que as teclas não fazem -----
        await abrir_mais(pg, "reposicao", computador=True)
        await pg.click('.top-acts [data-acao="adicionar"]')
        await espera(pg, "() => !document.getElementById('janela').hidden")
        await pg.evaluate("() => document.querySelector('#lado button').focus()")
        await pg.keyboard.press("Tab")
        check(await pg.evaluate("() => !!document.activeElement.closest('#janela')"), "com a janela aberta, o Tab da tela de trás entra na janela")
        await pg.keyboard.press("F2")
        check(await pg.locator("#janela").is_visible() and await pg.text_content("#screenTitle") == "Reposição", "com a janela aberta, o F2 não faz nada")
        await pg.keyboard.press("Escape")
        await espera(pg, "() => document.getElementById('janela').hidden")
        await pg.keyboard.press("Shift+F2")
        check(await pg.text_content("#screenTitle") == "Reposição", "o Shift+F2 não abre o Adicionar")
        await pg.evaluate("() => document.activeElement && document.activeElement.blur()")
        await pg.keyboard.press("F4")
        check(await pg.locator("#janela").is_hidden() and pg.erros == [], "o F4 sem cartão nem janela não faz nada")
        # uma busca com a lista de resultados fora de uma janela; o Tab sai da lista
        await pg.evaluate("""() => document.getElementById('v-mais').insertAdjacentHTML('afterbegin',
            '<input type="search" id="tQ2" aria-label="Procurar"><ul data-resultados id="tRes"><li><button type="button">Ana</button></li>'
            + '<li><button type="button">Beto</button></li></ul><button type="button" id="tDepois">Depois</button>')""")
        await pg.focus("#tQ2")
        await pg.keyboard.press("ArrowDown")
        await pg.keyboard.press("ArrowDown")
        await pg.keyboard.press("ArrowUp")
        check(await foco() == "Ana", "fora de uma janela, as setas andam nos resultados")
        await pg.keyboard.press("Tab")
        check(not await pg.evaluate("() => !!document.activeElement.closest('#tRes')"), "e o Tab sai da lista")
        await pg.evaluate("() => { const i = document.createElement('input'); i.type = 'search'; i.id = 'tSemLista'; document.body.appendChild(i); i.focus(); }")
        await pg.keyboard.press("ArrowDown")
        check(await foco() == "tSemLista", "numa busca sem a lista embaixo, a seta para baixo fica no campo")
        await pg.evaluate("() => { for (const id of ['tQ2', 'tRes', 'tDepois', 'tSemLista']) document.getElementById(id)?.remove(); }")

        # ----- 1.144.0 (a revisão final, nos 8 apps; o dono: "quando eu escrevo tipo balança e aperto para seta para baixo,
        # deveria navegar entre os itens"): em toda tela com o Procurar, a seta anda na lista de verdade -----
        QUAL = "(sel) => { const a = document.activeElement, l = [...document.querySelectorAll(sel)].filter((x) => x.getClientRects().length); return [l.indexOf(a.closest(sel)), l.length]; }"
        for nome, menu, campo, linha, texto in (
                ("Ofertas", '[data-lado="ofertas"]', "#ofBusca", "#deals > li", "a"), ("Reposição", '[data-lado="reposicao"]', "#repBusca", "#repLista li", "filtro"),
                ("Lojas", "lojas", "#lojaBusca", "#lojasCats li.row", "pet"),  # (os Combustíveis no ec_combustivel e as marcas no ec_marcas, com servidor)
                ("barra lateral", '[data-lado="lista"]', "#ladoBuscaIn", "#ladoItens .side-item", "a")):
            if menu.startswith("["):
                await pg.click("#lado " + menu)
            else:
                await abrir_mais(pg, menu, computador=True)
            await pg.fill(campo, texto)
            await pg.keyboard.press("ArrowDown")
            i, n = await pg.evaluate(QUAL, linha)
            check(i == 0 and n > 0, f"{nome}: escrever e apertar a seta para baixo vai ao primeiro resultado ({i} de {n})")
            await pg.keyboard.press("ArrowDown")
            check((await pg.evaluate(QUAL, linha))[0] == min(1, n - 1), f"{nome}: a seta desce para o próximo item ({n})")
            await pg.keyboard.press("Home")
            await pg.keyboard.press("ArrowUp")
            check(await foco() == campo[1:], f"{nome}: para cima no primeiro, volta ao campo")
            await pg.fill(campo, "")
        # nas Ofertas, os cupons vêm depois das ofertas, na mesma caminhada, no Copiar (e não no link da fonte)
        await pg.click('#lado [data-lado="ofertas"]')
        await pg.focus("#ofBusca")
        await pg.keyboard.press("ArrowDown")
        await pg.keyboard.press("End")
        check(await pg.evaluate("() => { const a = document.activeElement; return !!a.closest('#tickets .stub') && a.tagName === 'BUTTON'; }"), f"Ofertas: o End vai ao botão do último cupom ({await foco()})")

        # ----- 1.121.0 (o dono: "se eu aperto f3 ele abre o conversa, mas quando aperto f3 de novo ele não fecha a conversa,
        # ajustar, para todos os apps"): o F3 abre a Conversa e, com ela aberta, fecha pelo mesmo caminho do X -----
        await pg.evaluate("() => document.activeElement && document.activeElement.blur()")
        n = await pg.evaluate("history.length")
        await pg.keyboard.press("F3")
        await espera(pg, "() => !document.getElementById('chat').hidden")
        await pg.keyboard.press("F3")  # com o foco na caixa de escrever da Conversa
        await espera(pg, "() => document.getElementById('chat').hidden")
        check(await pg.evaluate("document.getElementById('chatFundo').hidden && !document.documentElement.classList.contains('chat-aberto')"), "o F3 de novo fecha a Conversa, como o X")
        await pg.keyboard.press("F3")
        await espera(pg, "() => !document.getElementById('chat').hidden")
        check(await pg.evaluate("history.length") == n, "abre de novo sem entrada nova no histórico")
        await pg.click("#chatFechar")
        await espera(pg, "() => document.getElementById('chat').hidden")

        # ----- 1.121.0 (o dono: "a tela do falar pode ficar bem menor, para todos os apps"): no computador, o Falar tem até
        # 440 px, no meio; o Novo item, que volta depois dele, a largura de sempre. Na Reposição, o Adicionar do alto é a
        # Nova reposição: volta à lista antes -----
        await pg.click('#lado .side-link[data-lado="lista"]')
        await novo_item(pg)
        await pg.click("#falarBtn")
        await espera(pg, "() => document.getElementById('vozMic').getAttribute('aria-label') === 'Pronto: enviar o que falei'")
        await espera(pg, PARADA)
        m = await pg.evaluate(MEDE)
        check([m["w"], abs(m["meio"]) <= 2, m["dentro"], m["falar"]] == [440, True, True, True], f"o Falar com 440 px, no meio, tudo dentro ({m})")
        # o X do Falar volta ao Novo item, de onde ele abriu
        await pg.click("#jnX")
        await espera(pg, "() => document.getElementById('jnTitTxt').textContent === 'Novo item' && !!document.querySelector('#jnCorpo #novoItem')")
        await espera(pg, PARADA)
        m = await pg.evaluate(MEDE)
        check(m["w"] == 960 and not m["falar"], f"o Novo item depois dele: a largura de sempre, a da janela larga ({m})")
        await fecha_janela(pg)
        check(pg.erros == [], f"sem erros na página ({pg.erros})")
        await b.close()
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
