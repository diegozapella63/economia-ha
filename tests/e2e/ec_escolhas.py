# 1.109.0, escolhas em botões (o PADROES.md, «Escolhas em botões»). O dono: "deixar em formato de botões, igual os outros
# apps" (o Onde comprar e a Lista do Novo item, que eram caixas); "padronizar tamanho dos botões ali do mover para e o TODOS"
# (o Mover itens); e, na Preparação do Roteiro no computador, "a lista deixa em uma linha exclusiva só para ela abaixo".
# Os botões: 50 px, do mesmo tamanho, numa grade até a borda do campo, o escolhido cheio na cor do app, sem o ✓. 1.144.0 (o dono:
# "botões devem ocupar a largura inteira da tela."): o que sobra sozinho na última fileira ocupa a linha. Inventado.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, check, espera, fecha_janela, novo_item, pagina, resumo

LISTAS = [{"id": "semana", "nome": "Compra semanal"}, {"id": "mes", "nome": "Compra mensal"}, {"id": "festa", "nome": "Festa"}]
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"], "opcoes": {"listas": True}, "listas": LISTAS,
       "lista": [{"produto": "Café Sol 500 g", "listas": ["semana"]}, {"produto": "Sabão Coral", "listas": ["semana"]},
                 {"produto": "Ração Rex", "listas": ["mes"]}]}
# a grade de escolhas em `sel`: as alturas e as larguras dos botões (sem o que está sozinho na última fileira), a folga de cada
# fileira até a borda do campo, as fileiras, se o escolhido está cheio na cor do app e se tem o ✓ antes do nome
MEDE = """(sel) => { const g = document.querySelector(sel), bs = [...g.querySelectorAll(':scope > button')], R = (e) => e.getBoundingClientRect();
  const d = document.createElement('div'); d.style.background = 'var(--accent)'; document.body.appendChild(d); const ac = getComputedStyle(d).backgroundColor; d.remove();
  const p = bs.find((b) => b.getAttribute('aria-pressed') === 'true'), antes = p ? getComputedStyle(p.querySelector('span') || p, '::before').content : 'none';
  const campo = R(g.parentElement), fil = [...new Set(bs.map((b) => Math.round(R(b).top)))], na = (t) => bs.filter((b) => Math.round(R(b).top) === t), so = fil.length > 1 && na(fil[fil.length - 1]).length === 1 ? bs[bs.length - 1] : null;
  return {alturas: [...new Set(bs.map((b) => Math.round(R(b).height)))], larguras: [...new Set(bs.filter((b) => b !== so).map((b) => Math.round(R(b).width)))],
    borda: Math.max(...fil.map((t) => Math.round(campo.right - Math.max(...na(t).map((b) => R(b).right))))), fileiras: fil.length, n: bs.length,
    cheio: !!p && getComputedStyle(p).backgroundColor === ac, sem_check: antes === 'none' || antes === 'normal', escolhido: p ? p.textContent.trim() : null,
    letra: (() => { const q = bs.find((b) => b !== p), c = q && getComputedStyle(q), m = document.createElement('div'); m.style.color = 'var(--muted)'; document.body.appendChild(m);
      const mu = getComputedStyle(m).color; m.remove(); return q ? [c.fontSize, c.fontWeight, p ? getComputedStyle(p).fontWeight : '600', ['1px', '1.5px'].includes(c.borderTopWidth), c.color === mu] : null; })()}; }"""


def boa(m, n, tag, nome, fileiras=None):
    check(m["alturas"] == [50] and len(m["larguras"]) == 1 and abs(m["borda"]) <= 1 and m["n"] == n and (fileiras is None or m["fileiras"] == fileiras),
          f"{tag} {nome}: {n} botões de 50 px, do mesmo tamanho, até a borda do campo ({m})")
    check(m["cheio"] and m["sem_check"], f"{tag} {nome}: o escolhido cheio na cor do app, sem o ✓ ({m})")
    # 1.136.0 (a skill padroes-tela, Botão de escolha): 500 14px na cor secundária, 600 o escolhido, borda de 1.5 px (1 px numa
    # tela de densidade 1, que o Chromium arredonda)
    check(m["letra"] in (None, ["14px", "500", "600", True, True]), f"{tag} {nome}: a letra e a borda do botão de escolha ({m['letra']})")


async def main():
    with App(CFG, buscar=False) as app:
        async with async_playwright() as p:
            for largura in (390, 320, 1280):
                tag = f"[{largura}]"
                b, pg = await pagina(p, largura, 900, toque=largura < 1000)
                await pg.goto(app.url)
                await pg.wait_for_timeout(1200)
                # ----- o Novo item: a Lista na que o Agora mostra; o Onde comprar e a Lista em botões -----
                await pg.click('#listasBar [data-la="mes"]')
                await novo_item(pg)
                check(await pg.locator("#addOnde select, #addLista select").count() == 0, f"{tag} sem as caixas de antes")
                m = await pg.evaluate(MEDE, "#novoSetorEsc")
                boa(m, 3, tag, "Onde comprar", 1 if largura >= 390 else None)
                check(m["escolhido"] == "Automático", f"{tag} o Onde comprar começa em Automático (1.144.0: o mesmo nome do Alterar)")
                m = await pg.evaluate(MEDE, "#novoListaEsc")
                boa(m, 3, tag, "Lista", 1 if largura >= 390 else None)
                check(m["escolhido"] == "Compra mensal" and await pg.input_value("#novoLista") == "mes", f"{tag} a Lista começa na que o Agora mostra ({m['escolhido']})")
                await pg.click('#novoSetorEsc [data-v="farmacias"]')
                await pg.click('#novoListaEsc [data-v="festa"]')
                check(await pg.input_value("#novoSetor") == "farmacias" and await pg.input_value("#novoLista") == "festa", f"{tag} o toque escolhe")
                # os campos ainda fecham, com o escolhido ao lado do título
                await pg.click("#addOnde .jn-tit")
                await pg.click("#addLista .jn-tit")
                tits = [" ".join((await pg.inner_text(s)).split()) for s in ("#addOnde .jn-tit", "#addLista .jn-tit")]
                check(tits == ["Onde comprar · Farmácia", "Lista · Festa"] and await pg.locator("#novoSetorEsc").is_hidden(), f"{tag} fechados, o escolhido ao lado ({tits})")
                await pg.click("#addOnde .jn-tit")
                await pg.click("#addLista .jn-tit")
                await pg.screenshot(path=SHOTS + f"/ecesc-novo-{largura}.png")
                await pg.fill("#novoItem", "Fita Tuim")
                await pg.click("#addOk")
                await pg.wait_for_timeout(700)
                it = next((i for i in app.config_salva()["lista"] if i["produto"] == "Fita Tuim"), {})
                check(it.get("setor") == "farmacias" and it.get("listas") == ["festa"], f"{tag} o item entra com o escolhido ({it})")
                await fecha_janela(pg)
                # ----- o Mover itens -----
                await pg.click('#listasBar [data-la="semana"]')
                await pg.click("#listasExtra [data-lmover]")
                await espera(pg, "() => !!document.querySelector('#jnCorpo .lista-mover')")
                await pg.locator("#jnCorpo .lm-alvos button", has_text="Festa").click()
                await pg.click("#jnCorpo [data-lmtodos]")
                await pg.wait_for_timeout(200)
                m = await pg.evaluate(MEDE, "#jnCorpo .lm-alvos")
                boa(m, 2, tag, "Mover para", 1)
                t = await pg.evaluate(MEDE, "#jnCorpo .lm-todos")
                boa(t, 1, tag, "Todos", 1)
                check(await pg.locator("#jnCorpo .pick").count() == 0, f"{tag} sem os botões de antes (.pick)")
                caixas = await pg.evaluate("""() => [...document.querySelectorAll('#jnCorpo .lm-itens input[type=checkbox]')].map((c) => [c.checked, getComputedStyle(c).accentColor !== 'auto'])""")
                check(caixas == [[True, True], [True, True]], f"{tag} as caixas dos itens, marcadas pelo Todos, na cor do app ({caixas})")
                await pg.screenshot(path=SHOTS + f"/ecesc-mover-{largura}.png")
                await fecha_janela(pg)
                # ----- a Preparação do Roteiro -----
                await pg.click('.tabbar [data-view="roteiro"]' if largura < 1000 else '#lado [data-lado="roteiro"]')
                await pg.wait_for_timeout(500)
                g = await pg.evaluate("""() => { const R = (s) => document.querySelector(s).getBoundingClientRect(), c = R('#rotPrep .rot-ctrl');
                  const a = R('#rotParadas').top, o = R('#rotEscopo').top, l = R('#rotListasG'), h = document.querySelector('#rotListasG h3').getBoundingClientRect();
                  return {mesma: Math.round(a) === Math.round(o), lista_embaixo: l.top > Math.max(R('#rotParadas').bottom, R('#rotEscopo').bottom),
                    largura_toda: Math.abs(l.width - c.width) <= 1, vao: Math.round(l.top - Math.max(R('#rotParadas').bottom, R('#rotEscopo').bottom)),
                    tit: Math.round(R('#rotListas').top - h.bottom), visivel: !document.getElementById('rotListasG').hidden}; }""")
                if largura == 1280:
                    check(g["visivel"] and g["mesma"] and g["lista_embaixo"] and g["largura_toda"] and g["vao"] == 18 and g["tit"] == 7,
                          f"{tag} Preparação: Paradas e O que comprar na mesma linha; a Lista embaixo, na largura toda; 18 e 7 px ({g})")
                else:
                    check(g["visivel"] and not g["mesma"] and g["lista_embaixo"] and g["largura_toda"] and g["vao"] == 18 and g["tit"] == 7,
                          f"{tag} Preparação no celular: um campo por linha; 18 e 7 px ({g})")
                    # 1.144.0: a Lista do Roteiro também em dois por linha (uma regra antiga deixava três, com a letra encolhida)
                    await pg.wait_for_timeout(200)
                    boa(await pg.evaluate(MEDE, "#rotListas"), 3, tag, "Lista do Roteiro", 2)
                await pg.locator("#rotPrep").screenshot(path=SHOTS + f"/ecesc-prep-{largura}.png")
                check(not pg.erros, f"{tag} sem erro na página ({pg.erros[:2]})")
                await b.close()
    resumo()


asyncio.run(main())
