# As caixas de seleção no visual do app (o pagina/selectsheet.js, igual em todos os apps), além do ec_selecao: o toque de
# verdade, o Voltar do celular que fecha só a caixa, o fundo e o X, o teclado no computador
# (Alt+seta, F4, as setas e o Enter), a caixa dentro de uma janela modal (<dialog>), os grupos e as opções desligadas, o
# título pelo aria-labelledby e as cores e o ícone que um app pode dar. Na página sozinha (o modo exemplo do ec_exemplo):
# nenhum servidor nem porta.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import check, espera, resumo
from ec_exemplo import abrir

ABERTA = "() => !!document.querySelector('.ss-wrap.in')"
FECHADA = "() => !document.querySelector('.ss-wrap')"
OPCOES = "() => [...document.querySelectorAll('.ss-list > *')].map((o) => (o.classList.contains('ss-group') ? '#' : '') + o.textContent.trim() + (o.disabled ? '!' : ''))"


async def poe_caixa(pg):
    """1.150.1: a Loja das Ofertas virou botões; aqui, uma caixa de teste no lugar dela."""
    await pg.evaluate("""() => document.getElementById('ofFiltros').insertAdjacentHTML('afterend', '<select id="tLoja" class="field" aria-label="Loja">'
        + '<option value="todas">Todas as lojas</option><option value="sol">Mercado do Sol</option><option value="lua">Mercado da Lua</option></select>')""")


async def tocar_caixa(pg):
    """O dedo no meio da caixa (à vista, no meio da tela)."""
    await pg.locator("#tLoja").evaluate("(s) => s.scrollIntoView({block: 'center'})")
    bx = await pg.locator("#tLoja").bounding_box()
    await pg.touchscreen.tap(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)


async def main():
    async with async_playwright() as p:
        # ----- no celular: o toque de verdade, o Voltar, o fundo e o X -----
        b, pg = await abrir(p)
        await pg.click('.tabbar [data-view="ofertas"]')
        await poe_caixa(pg)
        await tocar_caixa(pg)
        await espera(pg, ABERTA)
        check((await pg.text_content(".ss-head b")).strip() == "Loja", "o toque abre a caixa da Loja, com o título")
        await pg.evaluate("() => history.back()")
        await espera(pg, FECHADA)
        check(await pg.text_content("#screenTitle") == "Ofertas", "o Voltar do celular fecha só a caixa: o app continua nas Ofertas")
        await tocar_caixa(pg)
        await espera(pg, ABERTA)
        await pg.click(".ss-back", position={"x": 20, "y": 20})
        await espera(pg, FECHADA)
        await tocar_caixa(pg)
        await espera(pg, ABERTA)
        await pg.click(".ss-x")
        await espera(pg, FECHADA)
        check(await pg.text_content("#screenTitle") == "Ofertas", "o fundo e o X também fecham só a caixa")
        await b.close()

        # ----- no computador: o teclado -----
        b, pg = await abrir(p, largura=1280, altura=900, toque=False)
        await pg.click('#lado [data-lado="ofertas"]')
        await poe_caixa(pg)
        # 1.126.1 (o dono: "deixar o campo todas as lojas na largura do card"): a caixa na largura do cartão
        larg = await pg.evaluate("""() => { const s = document.getElementById('tLoja').getBoundingClientRect(), c = document.querySelector('.of-filtros').getBoundingClientRect();
          return [Math.round(s.width), Math.round(c.width)]; }""")
        check(larg[0] == larg[1] and larg[0] > 600, f"no computador, o Todas as lojas na largura do cartão ({larg})")
        antes = await pg.input_value("#tLoja")
        await pg.focus("#tLoja")
        await pg.keyboard.press("Alt+ArrowDown")
        await espera(pg, ABERTA)
        check(await pg.evaluate("() => document.activeElement.classList.contains('on')"), "Alt+seta para baixo abre a caixa, com o foco na escolhida")
        await pg.keyboard.press("ArrowDown")
        await pg.keyboard.press("ArrowUp")
        await pg.keyboard.press("ArrowDown")
        nome = (await pg.evaluate("() => document.activeElement.textContent")).strip()
        await pg.keyboard.press("Enter")
        await espera(pg, FECHADA)
        depois = await pg.input_value("#tLoja")
        check(depois != antes and nome in (await pg.locator("#tLoja option:checked").text_content()),
              f"as setas andam e o Enter escolhe ({antes} → {depois}, {nome})")
        check(await pg.evaluate("() => document.activeElement.id") == "tLoja", "o foco volta para a caixa")
        await pg.keyboard.press("F4")
        await espera(pg, ABERTA)
        await pg.keyboard.press("Escape")
        await espera(pg, FECHADA)
        check(await pg.input_value("#tLoja") == depois, "o F4 abre a caixa e o Esc fecha sem mudar")

        # ----- numa janela modal, com grupos, opções desligadas e o título pelo aria-labelledby -----
        await pg.evaluate("""() => document.body.insertAdjacentHTML('beforeend', '<dialog id="tDlg"><p id="tTit">Fruta da Ana</p>'
            + '<select id="tFruta" class="field" aria-labelledby="tTit"><optgroup label="Doces"><option>Manga</option>'
            + '<option disabled>Caqui</option><option>Uva</option></optgroup><option hidden>Escondida</option><option>Limão</option></select></dialog>')""")
        await pg.evaluate("() => document.getElementById('tDlg').showModal()")
        bx = await pg.locator("#tFruta").bounding_box()
        await pg.mouse.click(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)
        await espera(pg, ABERTA)
        check(await pg.evaluate("() => document.querySelector('.ss-wrap').tagName") == "DIALOG", "dentro de uma janela modal, a caixa abre como janela modal por cima")
        check((await pg.text_content(".ss-head b")).strip() == "Fruta da Ana", "o título pelo aria-labelledby")
        check(await pg.evaluate(OPCOES) == ["#Doces", "Manga", "Caqui!", "Uva", "Limão"], f"os grupos, a opção desligada e sem a escondida ({await pg.evaluate(OPCOES)})")
        # 1.138.1: o nome do grupo é um título de campo (500 14px, frase normal), não mais maiúsculas espaçadas de 12px
        g = await pg.evaluate("() => { const c = getComputedStyle(document.querySelector('.ss-group')); return [c.textTransform, c.fontSize, c.fontWeight, c.letterSpacing]; }")
        check(g == ["none", "14px", "500", "normal"], f"o nome do grupo sem maiúsculas, em 500 14px ({g})")
        await pg.keyboard.press("ArrowDown")
        check((await pg.evaluate("() => document.activeElement.textContent")).strip() == "Uva", "a seta pula a opção desligada")
        await pg.keyboard.press("Escape")
        await espera(pg, FECHADA)
        check(await pg.evaluate("() => document.getElementById('tDlg').open"), "o Esc fecha só a caixa: a janela de baixo continua aberta")
        # o gesto de voltar do Android numa janela modal chega como «cancel»: fecha só a caixa
        bx = await pg.locator("#tFruta").bounding_box()
        await pg.mouse.click(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)
        await espera(pg, ABERTA)
        await pg.evaluate("() => document.querySelector('.ss-wrap').dispatchEvent(new Event('cancel', {cancelable: true}))")
        await espera(pg, FECHADA)
        check(await pg.evaluate("() => document.getElementById('tDlg').open"), "o «cancel» da janela modal fecha só a caixa")
        await pg.evaluate("() => document.getElementById('tDlg').close()")

        # ----- as cores e o ícone que um app pode dar (window.__selectSheet.theme e .icon) -----
        await pg.evaluate("""() => { window.__selectSheet.theme = () => ({ dark: true, accent: '#d9480f', bg: 'rgb(1, 2, 3)', fg: 'rgb(250, 250, 250)', muted: '#888888' });
            window.__selectSheet.icon = () => '<svg id="tIcone" viewBox="0 0 24 24"></svg>'; }""")
        await pg.focus("#tLoja")
        await pg.keyboard.press("Enter")
        await espera(pg, ABERTA)
        fundo = await pg.evaluate("() => getComputedStyle(document.querySelector('.ss-sheet')).backgroundColor")
        check(fundo == "rgb(1, 2, 3)" and await pg.locator(".ss-ic #tIcone").count() == 1, f"as cores e o ícone do app ({fundo})")
        await pg.keyboard.press("Escape")
        await espera(pg, FECHADA)
        await pg.evaluate("() => { window.__selectSheet.theme = null; window.__selectSheet.icon = () => { throw new Error('x'); }; }")
        await pg.focus("#tLoja")
        await pg.keyboard.press("Enter")
        await espera(pg, ABERTA)
        check(await pg.locator(".ss-ic svg").count() == 1, "o ícone do app que falha: fica o de uma lista")
        # um app pode perguntar se a caixa está aberta e fechá-la (window.__selectSheet.isOpen e .close)
        check(await pg.evaluate("() => window.__selectSheet.isOpen()"), "o app sabe que a caixa está aberta")
        await pg.evaluate("() => window.__selectSheet.close()")
        await espera(pg, FECHADA)
        check(not await pg.evaluate("() => window.__selectSheet.isOpen()"), "e fecha a caixa")
        # uma caixa sem fundo próprio: o claro ou o escuro vem do que está atrás dela (o fundo claro de um cartão)
        await pg.evaluate("""() => { window.__selectSheet.icon = null; document.body.insertAdjacentHTML('beforeend', '<div id="tClaro" style="background:#ffffff;padding:8px">'
            + '<label><span>Tamanho</span><select id="tTam" style="background:transparent"><option>P</option><option>M</option></select></label></div>'); }""")
        await pg.locator("#tTam").evaluate("(s) => s.scrollIntoView({block: 'center'})")
        bx = await pg.locator("#tTam").bounding_box()
        await pg.mouse.click(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)
        await espera(pg, ABERTA)
        fundo = await pg.evaluate("() => document.querySelector('.ss-wrap').style.getPropertyValue('--ss-line2')")
        check(fundo == "rgba(0,0,0,.14)" and (await pg.text_content(".ss-head b")).strip() == "Tamanho",
              f"atrás dela um cartão claro: a caixa no claro, com o título do rótulo ({fundo})")
        await pg.keyboard.press("Escape")
        await espera(pg, FECHADA)
        # ----- uma caixa que recebe o clique (um app com Shadow DOM sem a folha de estilo): o arquivo abre a dele mesmo -----
        await pg.evaluate("""() => document.body.insertAdjacentHTML('afterbegin', '<div id="tSoltas" style="background:#fff;padding:8px">'
            + '<select id="tSolta" style="pointer-events:auto" aria-labelledby="naoExiste"><option label="Pequeno">P</option><option label="Grande">G</option></select>'
            + '<select id="tDesl" disabled><option>X</option></select></div>')""")
        await pg.evaluate("() => { const s = document.getElementById('tSolta'); s.selectedIndex = -1; }")
        await pg.click("#tSolta")
        await espera(pg, ABERTA)
        check(await pg.evaluate(OPCOES) == ["Pequeno", "Grande"], "as opções pelo rótulo delas (label)")
        check(await pg.evaluate("() => document.activeElement.classList.contains('ss-x')"), "sem nenhuma escolhida, o foco fica no X")
        await pg.click(".ss-opt >> nth=1")
        await espera(pg, FECHADA)
        check(await pg.input_value("#tSolta") == "G", "escolher Grande entra na caixa")
        check(await pg.evaluate("() => { window.__selectSheet.open(document.getElementById('tDesl')); return window.__selectSheet.isOpen(); }") is False,
              "uma caixa desligada não abre")
        bx = await pg.locator("#tDesl").bounding_box()
        await pg.mouse.click(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)
        await pg.wait_for_timeout(300)
        check(await pg.evaluate(FECHADA), "nem pelo clique")
        await pg.evaluate("() => document.getElementById('tSolta').dispatchEvent(new Event('click', {bubbles: true}))")
        await pg.wait_for_timeout(300)
        check(await pg.evaluate("() => window.__selectSheet.isOpen()"), "o clique do próprio app na caixa também abre")
        await pg.keyboard.press("Escape")
        await espera(pg, FECHADA)
        check(pg.erros == [], f"sem erros na página ({pg.erros})")
        await b.close()

        # ----- no celular, a caixa que recebe o toque abre pelo toque -----
        b, pg = await abrir(p)
        await pg.evaluate("""() => document.body.insertAdjacentHTML('afterbegin', '<div style="background:#fff;padding:8px"><label><span>Cor</span>'
            + '<select id="tToque" style="pointer-events:auto"><option>Azul</option><option>Verde</option></select></label></div>')""")
        await pg.evaluate("() => window.scrollTo(0, 0)")
        bx = await pg.locator("#tToque").bounding_box()
        await pg.touchscreen.tap(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)
        await espera(pg, ABERTA)
        check((await pg.text_content(".ss-head b")).strip() == "Cor", "o toque na caixa abre a janela do app, não a do celular")
        await pg.click(".ss-x")
        await espera(pg, FECHADA)
        check(pg.erros == [], f"sem erros na página ({pg.erros})")
        await b.close()
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
