# 1.108.0, o Agora: o Vamos começar só na instalação nova de verdade (o dono: "Eu já uso faz tempo já e do nada apareceu esse preenche perfil"), o
# Buscar ofertas logo depois do cupom e antes das Oportunidades, com 18 px em volta (o dono: "Buscar ofertas acima do
# oportunidades"), e o Ofertas para você fechando junto com o cartão das Oportunidades (o dono: "Ofertas para você deve
# retrair junto com oportunidades"). As casas são inventadas.
import asyncio
import datetime
import zoneinfo

from playwright.async_api import async_playwright

from base_e2e import CEP, App, check, pagina, resumo

HOJE = datetime.datetime.now(zoneinfo.ZoneInfo("America/Sao_Paulo")).date()
DIA = lambda n: (HOJE + datetime.timedelta(days=n)).isoformat()  # noqa: E731
BASE = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"]}
CASAS = {
    "nova": ({}, True),
    "com reposição": ({"reposicao": [{"id": "r1", "nome": "Ração Rex", "cada": 1, "unidade": "mes", "desde": DIA(-10)}]}, False),
    "com o perfil": ({"perfil": {"adultos": 2, "pets": {"cachorro": 1}}}, False),
    "com o histórico": ({"historico": [{"produto": "Sabão Coral", "compras": [DIA(-40)], "saiu": DIA(-5)}]}, False),
    "com a lista": ({"lista": [{"produto": "Café Sol 500 g"}]}, False),
}
ALTOS = """() => { const r = (s) => { const e = document.querySelector(s); if (!e || !e.getClientRects().length) return null; const q = e.getBoundingClientRect(); return [Math.round(q.top), Math.round(q.bottom)]; };
  const hero = [...document.querySelector('#v-lista .hero').children].filter((e) => e.getClientRects().length).map((e) => e.id || (e.classList.contains('agora-buscar') ? 'agora-buscar' : e.className.split(' ')[0]));
  return {hero, cupom: r('.recibo-wrap'), buscar: r('.agora-buscar'), opps: r('#heroChips')}; }"""
# 1.144.0: o valor do cupom numa linha só, em qualquer largura, também com a letra um pouco mais larga (o Linux e o Android)
VALOR = """(texto) => { if (!document.getElementById('larga')) { const s = document.createElement('style'); s.id = 'larga'; s.textContent = '#heroValor { letter-spacing: .3px }'; document.head.append(s); }
  const e = document.getElementById('heroValor'), diz = [e.textContent, e.style.getPropertyValue('--letras')]; if (texto) { e.textContent = texto; e.style.setProperty('--letras', texto.length); }
  const g = document.createRange(); g.selectNodeContents(e); const l = new Set([...g.getClientRects()].map((r) => Math.round(r.top))).size, px = Math.round(parseFloat(getComputedStyle(e).fontSize));
  e.textContent = diz[0]; e.style.setProperty('--letras', diz[1]); return [...diz, l, px]; }"""
OFERTAS = "() => [...document.querySelectorAll('#heroChips *')].filter((e) => !e.children.length && /Ofertas para você/.test(e.textContent)).map((e) => e.getClientRects().length > 0)"


async def main():
    async with async_playwright() as p:
        for nome, (extra, mostra) in CASAS.items():
            with App(dict(BASE, **extra), buscar=False) as app:
                b, pg = await pagina(p)
                await pg.goto(app.url)
                await pg.wait_for_timeout(1200)
                vis = await pg.locator("#comecar").is_visible()
                check(vis == mostra, f"casa {nome}: o Vamos começar {'aparece' if mostra else 'não aparece'}")
                if mostra:
                    t = " ".join((await pg.inner_text("#comecar")).split())
                    # 1.147.0 (o começo igual nos 8 apps): uma frase, o passo certo (o primeiro item, com o CEP desta casa já salvo) e as opções
                    check("Adicione o que vocês compram sempre, como café ou sabão." in t, f"a frase ({t})")
                    bt = await pg.evaluate("""() => [...document.querySelectorAll('#comecar .comeco-acts button')].map((b) => { const r = b.getBoundingClientRect(); return [b.textContent.trim(), Math.round(r.left), Math.round(r.width), Math.round(r.height)]; })""")
                    check([x[0] for x in bt] == ["Adicionar item", "Preencher o perfil", "Importar lista"] and len({x[3] for x in bt}) == 1, f"os botões, da mesma altura ({bt})")
                    check(not await pg.locator("#comecar.dobra").count() and await pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "o cartão não dobra nem passa da tela")
                await b.close()

        with App(BASE, buscar=False) as app:
            for largura in (320, 390, 768, 1000, 1100, 1280):
                b, pg = await pagina(p, largura, 900)
                await pg.goto(app.url)
                await pg.wait_for_timeout(900)
                for texto in ("", "R$\xa025,43", "R$\xa01.250,43", "R$\xa012.250,43"):
                    v = await pg.evaluate(VALOR, texto)
                    check(v[:3] == ["EconomIA", "8", 1] and v[3] >= 38, f"[{largura}] o cupom diz «{texto or 'EconomIA'}» numa linha só ({v})")
                await b.close()

        # o Buscar ofertas e o Ofertas para você, numa casa com a lista e as ofertas do exemplo
        cfg = dict(BASE, lista=[{"produto": "Café Sol 500 g"}, {"produto": "Sabão Coral"}, {"produto": "Ração Rex"}])
        with App(cfg, buscar=False) as app:
            for largura in (390, 320):
                b, pg = await pagina(p, largura)
                await pg.goto(app.url)
                await pg.wait_for_timeout(1200)
                m = await pg.evaluate(ALTOS)
                i = m["hero"].index("agora-buscar") if "agora-buscar" in m["hero"] else -1
                check(i > 0 and m["hero"][i - 1] == "recibo-wrap" and m["hero"][i + 1] == "heroChips", f"[{largura}] o Buscar ofertas entre o cupom e as Oportunidades ({m['hero']})")
                check(m["buscar"][0] - m["cupom"][1] == 18 and m["opps"][0] - m["buscar"][1] == 18, f"[{largura}] 18 px em cima e embaixo ({m})")
                antes = await pg.evaluate(OFERTAS)
                check(antes and all(antes), f"[{largura}] o Ofertas para você no cartão das Oportunidades ({antes})")
                await pg.click("#heroChips .sec-head")
                await pg.wait_for_timeout(200)
                depois = await pg.evaluate(OFERTAS)
                check("fechada" in await pg.get_attribute("#heroChips", "class") and depois and not any(depois), f"[{largura}] fechado o cartão, o Ofertas para você some junto ({depois})")
                await pg.click("#heroChips .sec-head")
                await b.close()
            b, pg = await pagina(p, 1280, 900)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            check(await pg.locator(".agora-buscar").is_hidden() and await pg.locator("#buscarTop").is_visible(), "no computador, o Buscar ofertas do alto")
            await pg.click("#heroChips .sec-head")
            await pg.wait_for_timeout(200)
            check(not any(await pg.evaluate(OFERTAS)), "no computador também, o Ofertas para você fecha com o cartão")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()
    resumo()


asyncio.run(main())
