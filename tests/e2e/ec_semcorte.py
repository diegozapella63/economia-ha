# 1.93.0 (o dono, com os prints do Lançamentos e do Recebimento cortados no celular: "os textos nunca devem cortar nos
# botões, em todos os apps, coloca no padrão"): o pagina/semcorte.js (igual em todos os apps) confere os botões quando a
# tela muda. Uma fileira que não cabe (a letra maior do celular) leva o nome para a linha de baixo, diminui a letra e só
# então perde o ícone (1.105.0, o dono: "Botões devem ter ícone"): nenhum botão corta o texto. E a janela sem a linha dobrada no alto (o dono: "E essas linhas
# duplicadas no topo da tela?"). Na página sozinha (o modo exemplo do ec_exemplo), 320 px.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import abrir_mais, check, espera, resumo, shot
from ec_exemplo import abrir

SEL = ".seg > button, .btn, .ghost.big, .pick, .chip"
CORTADOS = """(sel) => [...document.querySelectorAll(sel)].filter(b => b.offsetParent && b.textContent.trim()
  && window.semCorte.corta(b)).map(b => b.textContent.replace(/\\s+/g, ' ').trim())"""
FILEIRA = """() => { const d = document.createElement('div'); d.className = 'seg'; d.id = 'sc-teste';
  d.style.cssText = 'display:flex;gap:6px;width:280px;margin:10px';
  d.innerHTML = ['Lançamentos', 'Recebimento', 'Categorias'].map(t => `<button type="button" style="flex:1 1 0;min-width:0;white-space:nowrap;overflow:hidden;font-size:20px;padding:0 6px;display:flex;align-items:center;gap:5px"><svg width="18" height="18"></svg>${t}</button>`).join('');
  document.querySelector('#v-lista').prepend(d); }"""


async def main():
    async with async_playwright() as p:
        b, pg = await abrir(p, largura=320, altura=740, escuro=False)
        check(await pg.evaluate("() => typeof window.semCorte === 'object'"), "o semcorte.js está na página")
        check(await pg.evaluate(CORTADOS, SEL) == [], "no Agora, nenhum botão corta o texto")
        for onde in ("casa", "lojas", "reposicao", "aparencia"):
            await abrir_mais(pg, onde)
            await pg.wait_for_timeout(200)
            check(await pg.evaluate(CORTADOS, SEL) == [], f"em {onde}, nenhum botão corta o texto")
        await pg.click('.tabbar [data-view="lista"]')
        await pg.evaluate(FILEIRA)
        await espera(pg, "() => [...document.querySelectorAll('#sc-teste > button')].every(b => b.classList.contains('sc-quebra'))")
        check(await pg.evaluate(CORTADOS, "#sc-teste > button") == [], "a fileira grande: nenhum botão corta")
        check(await pg.evaluate("() => [...document.querySelectorAll('#sc-teste > button')].every(b => { const l = parseFloat(b.style.fontSize || getComputedStyle(b).fontSize); return l >= 16 - 0.01 && l <= 20; })"),
              "a letra diminui primeiro, até 80%; sem os ícones, volta ao maior tamanho que cabe")
        await shot(pg, "semcorte-fileira")
        # a janela da família: o Abrir tudo no cabeçalho, logo antes do X, e nenhuma linha fina embaixo dele (1.97.1)
        await abrir_mais(pg, "reposicao")
        await pg.click("#tabAdd")  # 1.109.0: a lista vazia sem a Nova reposição no fim; o + da barra é ela
        await espera(pg, "() => !document.getElementById('janela').hidden")
        # o dobrartudo.js põe o botão depois que a janela aparece (o MutationObserver); no GitHub, mais lento
        await espera(pg, "() => !!document.querySelector('#janela .jn-cab > .dobrar-tudo.dt-cab')")
        alto = await pg.evaluate("() => { const b = document.querySelector('#janela .jn-cab > .dobrar-tudo.dt-cab'); return [b.nextElementSibling && b.nextElementSibling.id, document.querySelectorAll('#janela .dobrar-linha.dt-janela').length]; }")
        check(alto == ["jnX", 0], f"o Abrir tudo no cabeçalho, antes do X, sem a linha fina ({alto})")
        check(pg.erros == [], f"sem erros na página ({pg.erros})")
        await b.close()
    resumo()


if __name__ == "__main__":
    asyncio.run(main())
