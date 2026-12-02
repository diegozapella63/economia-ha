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


async def tocar_caixa(pg):
    """O dedo no meio da caixa da Loja (à vista, no meio da tela)."""
    await pg.locator("#filters").evaluate("(s) => s.scrollIntoView({block: 'center'})")
    bx = await pg.locator("#filters").bounding_box()
    await pg.touchscreen.tap(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)


async def main():
    async with async_playwright() as p:
        # ----- no celular: o toque de verdade, o Voltar, o fundo e o X -----
        b, pg = await abrir(p)
        await pg.click('.tabbar [data-view="ofertas"]')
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
        antes = await pg.input_value("#filters")
        await pg.focus("#filters")
        await pg.keyboard.press("Alt+ArrowDown")
        await espera(pg, ABERTA)
        check(await pg.evaluate("() => document.activeElement.classList.contains('on')"), "Alt+seta para baixo abre a caixa, com o foco na escolhida")
        await pg.keyboard.press("ArrowDown")
        await pg.keyboard.press("ArrowUp")
        await pg.keyboard.press("ArrowDown")
        nome = (await pg.evaluate("() => document.activeElement.textContent")).strip()
        await pg.keyboard.press("Enter")
        await espera(pg, FECHADA)
        depois = await pg.input_value("#filters")
        check(depois != antes and nome in (await pg.locator("#filters option:checked").text_content()),
              f"as setas andam e o Enter escolhe ({antes} → {depois}, {nome})")
        check(await pg.evaluate("() => document.activeElement.id") == "filters", "o foco volta para a caixa")
        await pg.keyboard.press("F4")
        await espera(pg, ABERTA)
        await pg.keyboard.press("Escape")
        await espera(pg, FECHADA)
        check(await pg.input_value("#filters") == depois, "o F4 abre a caixa e o Esc fecha sem mudar")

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
        await pg.keyboard.press("ArrowDown")
        check((await pg.evaluate("() => document.activeElement.textContent")).strip() == "Uva", "a seta pula a opção desligada")
        await pg.keyboard.press("Escape")
        await espera(pg, FECHADA)
        check(await pg.evaluate("() => document.getElementById('tDlg').open"), "o Esc fecha só a caixa: a janela de baixo continua aberta")
        await pg.evaluate("() => document.getElementById('tDlg').close()")

        # ----- as cores e o ícone que um app pode dar (window.__selectSheet.theme e .icon) -----
        await pg.evaluate("""() => { window.__selectSheet.theme = () => ({ dark: true, accent: '#d9480f', bg: 'rgb(1, 2, 3)', fg: 'rgb(250, 250, 250)', muted: '#888888' });
            window.__selectSheet.icon = () => '<svg id="tIcone" viewBox="0 0 24 24"></svg>'; }""")
        await pg.focus("#filters")
        await pg.keyboard.press("Enter")
        await espera(pg, ABERTA)
        fundo = await pg.evaluate("() => getComputedStyle(document.querySelector('.ss-sheet')).backgroundColor")
        check(fundo == "rgb(1, 2, 3)" and await pg.locator(".ss-ic #tIcone").count() == 1, f"as cores e o ícone do app ({fundo})")
        await pg.keyboard.press("Escape")
        await espera(pg, FECHADA)
        await pg.evaluate("() => { window.__selectSheet.theme = null; window.__selectSheet.icon = () => { throw new Error('x'); }; }")
        await pg.focus("#filters")
        await pg.keyboard.press("Enter")
        await espera(pg, ABERTA)
        check(await pg.locator(".ss-ic svg").count() == 1, "o ícone do app que falha: fica o de uma lista")
        await pg.keyboard.press("Escape")
        await espera(pg, FECHADA)
        check(pg.erros == [], f"sem erros na página ({pg.erros})")
        await b.close()
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
