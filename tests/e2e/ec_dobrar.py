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
        # 1.103.0: no Agora, as listas e as oportunidades também são cartões; fechado um pelo título, o botão fica
        # Fechar tudo enquanto outro está aberto, e vira Abrir tudo quando o último fecha
        cabs = pg.locator(AGORA + ":visible")
        await cabs.first.click()
        if await cabs.count() > 1:
            check((await bt.text_content()).strip() == "Fechar tudo", "com um cartão ainda aberto, o botão continua Fechar tudo")
        for i in range(await cabs.count()):
            if await cabs.nth(i).get_attribute("aria-expanded") == "true":
                await cabs.nth(i).click()
        await espera(pg, "() => document.querySelector('.agora-dobrar .dobrar-tudo').textContent.trim() === 'Abrir tudo'")
        check(True, "fechar os cartões pelo título também muda o botão para Abrir tudo")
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
        # um app que desenha as outras abas depois (Lit) diz quando terminou (detail.espera): o botão espera
        await pg.evaluate("""() => document.addEventListener('dobrartudo-todas', (e) => { window.__esperou = (window.__esperou || 0) + 1;
            e.detail.espera = new Promise((ok) => setTimeout(ok, 60)); })""")
        await cfg.click()
        await espera(pg, "() => document.getElementById('cfgDobrar').textContent.trim() === 'Abrir tudo'")
        check(await pg.evaluate("() => window.__esperou") == 2, "o botão espera o app desenhar as abas (e voltar)")
        await cfg.click()
        await espera(pg, "() => document.getElementById('cfgDobrar').textContent.trim() === 'Fechar tudo'")

        # ----- numa janela com dois campos que fecham: o botão no cabeçalho, logo antes do X (1.97.1) -----
        await abrir_mais(pg, "reposicao")
        await pg.click("#repNova" if await pg.locator("#repNova").is_visible() else "#tabAdd")
        await espera(pg, "() => !document.getElementById('janela').hidden")
        # 1.98.0 (o dono: "se tem expandir, o abrir tudo e fechar DEVE APARECER SEMPRE"): com um campo só que fecha, já aparece
        await espera(pg, "() => { const b = document.querySelector('#janela .jn-cab > .dobrar-tudo.dt-cab'); return b && !b.hidden; }")
        check(await pg.locator("#janela .jn-cab > .dobrar-tudo.dt-cab").is_visible(), "com um campo só que fecha, a janela já tem o botão")
        await pg.evaluate("""() => { const c = document.createElement('div'); c.className = 'jn-campo dobravel';
            c.innerHTML = '<div class="jn-tit" role="button" aria-expanded="true">Observação</div>';
            c.firstChild.addEventListener('click', (e) => { const t = e.currentTarget; t.setAttribute('aria-expanded', t.getAttribute('aria-expanded') === 'true' ? 'false' : 'true'); });
            document.querySelector('#janela .jn-corpo').appendChild(c); }""")
        bj = pg.locator("#janela .jn-cab > .dobrar-tudo.dt-cab")
        await espera(pg, "() => { const b = document.querySelector('#janela .jn-cab > .dobrar-tudo.dt-cab'); return b && !b.hidden && b.textContent.trim() === 'Fechar tudo'; }")
        check(await bj.is_visible(), "com dois, o Fechar tudo aparece no cabeçalho da janela")
        lugar = await pg.evaluate("() => { const b = document.querySelector('#janela .jn-cab > .dobrar-tudo.dt-cab'); return [b.nextElementSibling && b.nextElementSibling.id, b.getAttribute('aria-label'), document.querySelectorAll('#janela .dt-janela').length]; }")
        check(lugar == ["jnX", "Fechar tudo", 0], f"logo antes do X, com o nome, e sem a linha fina embaixo do cabeçalho ({lugar})")
        caixas = await pg.evaluate("() => { const r = (s) => document.querySelector(s).getBoundingClientRect(); const b = r('#janela .jn-cab > .dobrar-tudo.dt-cab'), t = r('#jnTit'), x = r('#jnX'); return [b.left >= t.right - 1, b.right <= x.left + 1, Math.abs((b.top + b.bottom) / 2 - (x.top + x.bottom) / 2) < 3]; }")
        check(caixas == [True, True, True], f"à direita do título, antes do X, na mesma linha ({caixas})")
        await bj.click()
        await espera(pg, "() => [...document.querySelectorAll('#janela .jn-campo.dobravel > [aria-expanded]')].every((h) => h.getAttribute('aria-expanded') === 'false')")
        check((await bj.text_content()).strip() == "Abrir tudo", "fecha os dois campos da janela, e vira Abrir tudo")
        await bj.click()
        await espera(pg, "() => [...document.querySelectorAll('#janela .jn-campo.dobravel > [aria-expanded]')].every((h) => h.getAttribute('aria-expanded') === 'true')")
        check(True, "o Abrir tudo abre os dois")
        await pg.keyboard.press("Escape")
        await espera(pg, "() => document.getElementById('janela').hidden")
        # um botão sem nenhum título para abrir fica escondido (o lugar que não existe vale a tela toda; com um título, já aparece)
        await pg.evaluate("""() => document.getElementById('v-lista').insertAdjacentHTML('afterbegin',
            '<div class="dobrar-linha"><button type="button" class="dobrar-tudo" id="tNada" data-cabecas=".nada-disso" data-escopo="#naoExiste"></button></div>')""")
        await pg.click('.tabbar [data-view="lista"]')
        await pg.wait_for_timeout(200)
        check(await pg.locator("#tNada").is_hidden(), "um Abrir tudo sem nada para abrir fica escondido")
        check(pg.erros == [], f"sem erros na página ({pg.erros})")
        await b.close()
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
