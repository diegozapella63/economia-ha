# EconomIA 0.19.0: o Roteiro: total, paradas da mais perto para a mais longe, pedido online do que sai mais barato com
# frete, o número de paradas (1 a 4) e a recomendação, Compare, "Sem limite de paradas", o que acaba (Acabando),
# preço de clube de quem é sócio, "Sem preço em nenhuma loja" e o link da rota no Google Maps (com a casa no começo e no fim).
import asyncio
import urllib.parse
from datetime import datetime, timedelta, timezone

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_mais, categoria, check, pagina, resumo

HOJE = (datetime.now(timezone.utc) - timedelta(hours=3)).date()
D = lambda n: (HOJE + timedelta(days=n)).isoformat()  # noqa: E731

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-giassi", "Giassi", 0.8, {"endereco": "Rua A, 10"}), ("merc-bistek", "Bistek", 2.5),
                           ("merc-fort", "Fort Atacadista", 4.0, {"endereco": "Rua F, 400"})]),
    categoria("farmacias", [("farm-panvel", "Panvel", 1.2, {"endereco": "Rua P, 12"})]),
    categoria("online", [("onli-amazon", "Amazon", None)])],
    "lista": [{"produto": "Leite integral", "precos": {"merc-giassi": 4.89, "merc-bistek": 4.59, "merc-fort": 4.29}},
              {"produto": "Café Pilão 500 g", "precos": {"merc-giassi": 19.9, "merc-fort": 21.9, "onli-amazon": {"preco": 16.9, "frete": 0, "prazo_dias": 2}}},
              {"produto": "Arroz 5 kg", "precos": {"merc-giassi": 24.9, "merc-fort": 22.9}},
              {"produto": "Dipirona", "precos": {"farm-panvel": {"preco": 8.9, "clube": 7.9}}}]}


def antes(S):
    S.gravar_json(S.OFERTAS, OFERTAS)


async def total(pg):
    return (await pg.text_content("#rotRes .rot-total .por")).replace("\xa0", " ")


async def paradas(pg):
    return [(await li.locator(".parada-h b").inner_text()) for li in await pg.locator("#rotRes .parada").all()]


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias", "online"], "clubes": ["farm-panvel"],
           "lista": [{"produto": "Leite integral", "compras": [D(-14), D(-7)]}, {"produto": "Café Pilão 500 g"}, {"produto": "Arroz 5 kg"},
                     {"produto": "Dipirona"}, {"produto": "Abacaxi"}]}
    with App(cfg, buscar=False, antes=antes) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            await pg.click('.tabbar [data-view="roteiro"]')
            await pg.wait_for_timeout(400)
            check(await pg.text_content("#screenTitle") == "Roteiro", "tela do Roteiro")
            # 1.103.0 (o dono: "separar o card de roteiro com o card de preparação (paradas, o que comprar, lista, etc...) essa
            # sim deve ficar por primeiro"; "arrumar espaçamentos e padrões de tela aqui"): a Preparação, depois o Roteiro de
            # compras, 18 px entre os dois; dentro, 18 px entre os campos e 7 px do título de cada um às escolhas
            g = await pg.evaluate("""() => { const r = (s) => document.querySelector(s).getBoundingClientRect();
              const p = r('#rotPrep'), o = r('#roteiro'), m = r('#rotPrep .sec-meta'), g1 = document.querySelector('#rotParadas').parentElement.getBoundingClientRect();
              const h = document.querySelector('#rotParadas').previousElementSibling.getBoundingClientRect(), s = r('#rotParadas');
              return [Math.round(o.top - p.bottom), Math.round(g1.top - m.bottom), Math.round(s.top - h.bottom),
                !!document.querySelector('#rotPrep #rotEscopo'), !!document.querySelector('#roteiro #rotRes'), !!document.querySelector('#roteiro #rotParadas')]; }""")
            check(g == [18, 18, 7, True, True, False], f"a Preparação e o Roteiro de compras, com os vãos da família ({g})")
            check(await pg.locator("#v-roteiro .dobrar-linha .dobrar-tudo").is_visible(), "o Abrir tudo dos dois cartões, numa linha fina")
            botoes = [t.strip() for t in await pg.locator("#rotParadas button").all_inner_texts()]
            check(botoes == ["1", "2", "3", "4"] and await pg.get_attribute('#rotParadas [data-v="2"]', "aria-pressed") == "true", "paradas de 1 a 4, 2 marcado")
            # 1.133.0 (o dono: "pode tirar fora essa opção do roteiro"): sem o Pedir online; o online entra com o Online no Onde
            check(await pg.locator("#rotOnline").count() == 0, "sem a chave Pedir online")
            # 2 paradas + o café online (mais barato com frete grátis)
            check(await total(pg) == "R$ 51,99", f"total do roteiro ({await total(pg)})")
            sub = (await pg.text_content("#rotRes .rot-sub")).replace("\xa0", " ")
            check("em 2 paradas + pedido online" in sub and "economia de R$ 3,97 sobre o preço médio" in sub, f"resumo do total ({sub})")
            check(await paradas(pg) == ["Panvel", "Fort Atacadista", "Amazon"], f"da loja mais perto para a mais longe, e o online no fim ({await paradas(pg)})")
            fort = (await pg.locator("#rotRes .parada", has_text="Fort").inner_text()).replace("\xa0", " ")
            check("Leite integral" in fort and "Arroz 5 kg" in fort and "Café" not in fort and "4,0 km" in fort, "o Fort leva leite e arroz")
            panvel = (await pg.locator("#rotRes .parada", has_text="Panvel").inner_text()).replace("\xa0", " ")
            check("R$ 7,90" in panvel and "CLUBE" in panvel.upper(), "Dipirona pelo preço de clube (é sócio)")
            amz = (await pg.locator("#rotRes .parada", has_text="Amazon").inner_text()).replace("\xa0", " ")
            check("Café Pilão 500 g" in amz and "chega em 2 dias" in amz, "o café pedido online, com o prazo")
            txt_rot = await pg.text_content("#rotRes")
            check("Sem preço em nenhuma loja" in txt_rot and "Abacaxi" in txt_rot, "o que não tem preço")
            href = await pg.get_attribute('#rotRes a:has-text("Abrir rota no Maps")', "href")
            # 1.22.0: o Abrir rota no Maps na largura do cartão, como os botões de todos os apps; 1.126.1: com o recuo da
            # parada (13 px de cada lado), da largura do Simular carrinho
            w = await pg.evaluate("() => { const a = [...document.querySelectorAll('#rotRes a')].find(x => /Abrir rota/.test(x.textContent)), p = a.parentElement, cs = getComputedStyle(p); return [Math.round(a.getBoundingClientRect().width), Math.round(p.getBoundingClientRect().width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight))]; }")
            check(abs(w[0] - w[1]) <= 1, f"Abrir rota no Maps na largura do cartão ({w})")
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(href).query)
            check(q["origin"] == [CEP + ", Brasil"] and q["destination"] == [CEP + ", Brasil"], "a rota sai de casa e volta para casa")
            check(q["waypoints"] == [f"Panvel, Rua P, 12, {CEP}|Fort Atacadista, Rua F, 400, {CEP}"], f"as paradas na ordem, com o endereço ({q.get('waypoints')})")
            ops = [t.replace("\xa0", " ") for t in await pg.locator("#rotRes .rot-op").all_inner_texts()]
            check(len(ops) == 2 and "1 parada" in ops[0] and "sem 1 item" in ops[0] and "2 paradas · recomendado" in ops[1], f"Compare ({ops})")
            await pg.locator("#roteiro").screenshot(path=SHOTS + "/ecr-roteiro.png")
            # ver a opção de 1 parada no Compare
            await pg.click('#rotRes [data-rotk="1"]')
            check(await total(pg) == "R$ 44,09" and await paradas(pg) == ["Fort Atacadista", "Amazon"], "Compare: 1 parada no Fort")
            txt_rot1 = await pg.text_content("#rotRes")
            check("Sem preço nas lojas deste roteiro" in txt_rot1 and "Dipirona" in txt_rot1, "avisa o que fica de fora")
            await pg.click('#rotRes [data-rotk="2"]')  # de volta à recomendação
            # sem o Online no Onde (Configurações › Casa): tudo nas lojas
            await abrir_mais(pg, "casa")
            await pg.click('#catsCfg .pick[data-v="online"]')
            await pg.wait_for_timeout(700)
            check("online" not in app.config_salva()["categorias"], f"o Online desmarcado no Onde ({app.config_salva()['categorias']})")
            await pg.click('.tabbar [data-view="roteiro"]')
            await pg.wait_for_timeout(500)
            check(await total(pg) == "R$ 56,99" and "Amazon" not in await paradas(pg), f"sem online: o café no Fort ({await total(pg)})")
            check("Sem limite de paradas: 3 lojas, R$ 54,99." in (await pg.text_content("#rotRes")).replace("\xa0", " "), "quanto daria sem limite de paradas")
            await pg.click('#rotParadas [data-v="3"]')
            await pg.wait_for_timeout(700)
            check(app.config_salva()["roteiro"]["paradas"] == 3, "3 paradas fica salvo")
            check(await total(pg) == "R$ 56,99", "com 3 paradas a economia é pouca: continua a recomendação de 2")
            nota = (await pg.text_content("#rotRes .i-nota")).replace("\xa0", " ")
            check("Com 3 paradas a economia sobe só R$ 2,00, por isso recomendo 2 paradas." in nota, f"explica a recomendação ({nota})")
            # só o que está acabando
            await pg.click('#rotEscopo [data-v="acabando"]')
            await pg.wait_for_timeout(700)
            check(app.config_salva()["roteiro"]["escopo"] == "acabando", "escopo salvo")
            check(await paradas(pg) == ["Fort Atacadista"] and await total(pg) == "R$ 4,29", "Acabando: só o leite, no Fort")
            await pg.locator("#roteiro").screenshot(path=SHOTS + "/ecr-acabando.png")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
resumo()
