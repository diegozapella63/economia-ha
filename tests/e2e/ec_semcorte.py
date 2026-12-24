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
# 1.145.2 (o dono: "botões devem ocupar a largura inteira da tela."): numa grade de escolhas, a última sozinha numa linha vai até a borda;
# a dos botões de ação, não. E a fileira de três nomes, de 120 a 420 px: com o ícone à vista, a letra nunca fica com menos de 12 px
GRADE = """(cls) => { const d = document.createElement('div'); d.className = 'seg';
  d.style.cssText = 'display:grid;grid-template-columns:repeat(2,1fr);gap:8px;width:280px;margin:10px;padding:0;border:0';
  d.innerHTML = ['Uma', 'Duas', 'Três', 'Quatro', 'Cinco'].map(n => `<button type="button" class="${cls}">${n}</button>`).join('');
  document.body.prepend(d); window.semCorte.conferir(document);
  const l = [...d.children].map(b => Math.round(b.getBoundingClientRect().width)); d.remove(); return l; }"""
LETRAS = """() => { const ruins = [], d = document.createElement('div'); d.className = 'seg'; document.body.prepend(d);
  for (let w = 120; w <= 420; w += 10) {
    d.style.cssText = `display:flex;flex-wrap:nowrap;gap:6px;width:${w}px;margin:10px`;
    d.innerHTML = ['Lançamentos', 'Recebimento', 'Categorias'].map(t => `<button type="button" style="flex:1 1 0;min-width:0;white-space:nowrap;overflow:hidden;` +
      `font-size:14px;padding:0 6px;display:flex;align-items:center;gap:5px"><svg width="17" height="17" style="flex:none"></svg>${t}</button>`).join('');
    window.semCorte.conferir(document);
    for (const b of d.children) { const l = parseFloat(getComputedStyle(b).fontSize), ic = b.firstElementChild.getClientRects().length > 0;
      if (l < 11.15 || (ic && l < 11.99) || b.scrollWidth > b.clientWidth + 1) ruins.push([w, b.textContent, l, ic]); } }
  d.remove(); return ruins; }"""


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
        larguras = await pg.evaluate(GRADE, "escolha")
        check(larguras[4] == 280 and len(set(larguras[:4])) == 1, f"a última escolha sozinha vai até a borda ({larguras})")
        larguras = await pg.evaluate(GRADE, "btn")
        check(larguras[4] == larguras[0], f"os botões de ação ficam do mesmo tamanho ({larguras})")
        letras = await pg.evaluate(LETRAS)
        check(letras == [], f"com o ícone à vista, a letra nunca fica com menos de 12 px ({letras})")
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
