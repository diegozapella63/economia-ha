# Abrir tudo e Fechar tudo (o pagina/dobrartudo.js, igual em todos os apps; PADROES.md, «Abrir tudo e Fechar tudo»), na
# página sozinha (o modo exemplo do ec_exemplo, sem servidor nem porta): nos cartões do Agora (já com um) e nas
# Configurações, onde vale para os cartões das quatro abas; o nome muda com o que está aberto, o aparelho lembra e o Tab
# não para nele.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import abrir_mais, check, espera, resumo
from ec_exemplo import abrir

AGORA = "#v-lista .panel.dobra > .sec-head"
ABERTOS = "(sel) => [...document.querySelectorAll(sel)].filter((h) => h.getClientRects().length).map((h) => h.getAttribute('aria-expanded'))"


async def main():
    async with async_playwright() as p:
        b, pg = await abrir(p)
        bt = pg.locator(".agora-dobrar .dobrar-tudo")

        # ----- os cartões do Agora -----
        check(await bt.is_visible() and (await bt.text_content()).strip() == "Fechar tudo", "no Agora, o Fechar tudo dos cartões")
        check(await bt.get_attribute("tabindex") == "-1", "o Tab não para nele")
        n = len(await pg.evaluate(ABERTOS, AGORA))
        await bt.click()
        await espera(pg, f"() => [...document.querySelectorAll({AGORA!r})].filter((h) => h.getClientRects().length).every((h) => h.getAttribute('aria-expanded') === 'false')")
        check((await bt.text_content()).strip() == "Abrir tudo" and await bt.get_attribute("title") == "Abrir tudo",
              f"fecha os cartões ({n}), e o botão vira Abrir tudo")
        await pg.reload()
        await espera(pg, "() => !document.getElementById('banner').hidden")
        check(set(await pg.evaluate(ABERTOS, AGORA)) == {"false"} and (await bt.text_content()).strip() == "Abrir tudo", "o aparelho lembra os cartões fechados")
        await bt.click()
        await espera(pg, f"() => [...document.querySelectorAll({AGORA!r})].filter((h) => h.getClientRects().length).every((h) => h.getAttribute('aria-expanded') === 'true')")
        check((await bt.text_content()).strip() == "Fechar tudo", "o Abrir tudo abre todos e volta a ser Fechar tudo")
        await pg.locator(AGORA + ":visible").first.click()
        await espera(pg, "() => document.querySelector('.agora-dobrar .dobrar-tudo').textContent.trim() === 'Abrir tudo'")
        check(True, "fechar o cartão pelo título também muda o botão para Abrir tudo")
        await bt.click()

        # ----- as Configurações: os cartões das quatro abas -----
        await abrir_mais(pg, "integracoes")
        cfg = pg.locator("#cfgDobrar")
        await espera(pg, "() => document.getElementById('cfgDobrar').textContent.trim() === 'Fechar tudo'")
        check(await cfg.get_attribute("data-todas") is not None, "nas Configurações, o Fechar tudo vale para todas as abas")
        await cfg.click()
        await espera(pg, "() => document.getElementById('cfgDobrar').textContent.trim() === 'Abrir tudo'")
        todas = await pg.evaluate("() => ['integracoes', 'dados', 'aparencia', 'opcoes'].map((x) => { const mp = document.getElementById('mp-' + x); return [...mp.querySelectorAll('.panel > .set-head h2, .panel > .sec-head')].filter((h) => { for (let n = h; n && n !== mp; n = n.parentElement) if (n.hidden) return false; return true; }).map((h) => h.getAttribute('aria-expanded')); })")
        check(all(t and set(t) == {"false"} for t in todas), f"fecha os cartões das quatro abas ({[len(t) for t in todas]})")
        check(await pg.evaluate("() => ['integracoes', 'dados', 'aparencia', 'opcoes'].map((x) => document.getElementById('mp-' + x).hidden)") == [False, True, True, True],
              "e continua na aba de antes (Integrações)")
        await pg.click("#aba-dados")
        check(set(await pg.evaluate(ABERTOS, "#mp-dados .panel > .set-head h2")) == {"false"} and (await cfg.text_content()).strip() == "Abrir tudo",
              "em Dados, os cartões já estão fechados")
        await cfg.click()
        await espera(pg, "() => document.getElementById('cfgDobrar').textContent.trim() === 'Fechar tudo'")
        todas = await pg.evaluate("() => ['integracoes', 'dados', 'aparencia', 'opcoes'].map((x) => { const mp = document.getElementById('mp-' + x); return [...mp.querySelectorAll('.panel > .set-head h2, .panel > .sec-head')].filter((h) => { for (let n = h; n && n !== mp; n = n.parentElement) if (n.hidden) return false; return true; }).map((h) => h.getAttribute('aria-expanded')); })")
        check(all(set(t) == {"true"} for t in todas), "o Abrir tudo abre os cartões das quatro abas")
        check(pg.erros == [], f"sem erros na página ({pg.erros})")
        await b.close()
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
