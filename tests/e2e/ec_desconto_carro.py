# EconomIA 1.70.0 (as ideias combinadas com o dono: os descontos fixos por loja e o custo do deslocamento no roteiro):
# Mais › Lojas › Desconto (a janela com o %, o Como, o Salvar e a pergunta de salvar), o preço com o desconto no cartão do
# item (o mais barato e o «−10%»). O carro do Roteiro saiu no 1.109.0: o guardado fica, sem chave, quadro nem conta.
# Lojas, preços e distâncias inventados.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, abre_acoes, abrir_mais, categoria, check, espera, pagina, resumo, shot

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-giassi", "Giassi", 0.8, {"endereco": "Rua A, 10"}), ("merc-fort", "Fort Atacadista", 4.0, {"endereco": "Rua F, 400"})])],
    "lista": [{"produto": "Leite integral", "precos": {"merc-giassi": 4.89, "merc-fort": 4.29}},
              {"produto": "Arroz 5 kg", "precos": {"merc-giassi": 24.9, "merc-fort": 22.9}}]}


def antes(S):
    S.gravar_json(S.OFERTAS, OFERTAS)


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Leite integral"}, {"produto": "Arroz 5 kg"}],
           "lojas": {"adicionar": [{"nome": "Mercado Exemplo Novo", "categoria": "mercados"}]},
           "roteiro": {"carro": {"ligado": True, "km_l": 12, "combustivel": "etanol", "litro": 6}}}
    with App(cfg, buscar=False, antes=antes) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            arroz = pg.locator("#wish li.item", has_text="Arroz 5 kg")
            check("Fort" in await arroz.locator(".i-best").inner_text(), "sem desconto, o arroz mais barato é o do Fort")
            # ----- o desconto da loja -----
            await abrir_mais(pg, "lojas")
            await abre_acoes(pg.locator("#mp-lojas li.row", has=pg.locator('input[data-rede="merc-giassi"]')))  # 1.144.0
            bt = pg.locator('[data-desc="merc-giassi"]')
            check((await bt.inner_text()).strip() == "Desconto" and await bt.locator("svg").count() == 1, "o botão Desconto, com o ícone")
            await bt.click()
            await espera(pg, "() => !document.getElementById('janela').hidden")
            check((await pg.text_content("#jnTitTxt")) == "Desconto fixo", "a janela Desconto fixo")
            check(await pg.locator("#descTirar").count() == 0, "sem desconto ainda, sem o Tirar")
            # 1.123.2 / 1.127.0: cada desconto com o ícone no tamanho padrão (18 px, contorno) e botão na altura certa
            desc_med = await pg.evaluate("""() => [...document.querySelectorAll('#descPcts button')].map(b => {
              const s = b.querySelector('svg'), sr = s && s.getBoundingClientRect(), br = b.getBoundingClientRect();
              const cs = s && getComputedStyle(s);
              return {ok: !!s && b.scrollWidth <= b.clientWidth + 1, sw: sr ? Math.round(sr.width) : 0, sh: sr ? Math.round(sr.height) : 0, bh: Math.round(br.height), fill: cs ? cs.fill : ''};
            })""")
            check(all(m["ok"] and 14 <= m["sw"] <= 24 and 14 <= m["sh"] <= 24 and m["bh"] <= 64 and m["fill"] == "none" for m in desc_med),
                  f"cada desconto com o ícone de contorno no tamanho padrão e botão sem estourar ({desc_med})")
            await pg.click('#descPcts [data-pct="10"]')
            await pg.click("#jnX")
            check(not await pg.is_hidden("#sairJn"), "mudou e tocou no X: pergunta se salva")
            await pg.click("#sairSalvar")
            await espera(pg, "() => document.getElementById('janela').hidden")
            check((await bt.inner_text()).strip() == "Desconto 10%", f"o botão diz o desconto ({await bt.inner_text()})")
            # 1.144.0: com um desconto, o botão dele fica à vista, também com as Ações fechadas
            await pg.locator("#mp-lojas li.row", has=pg.locator('input[data-rede="merc-giassi"]')).locator(".abre-acoes").click()
            check(await bt.is_visible() and await pg.locator('#mp-lojas .abre-acoes[aria-expanded="true"]').count() == 0, "o desconto que a loja tem fica à vista, com as Ações fechadas")
            await shot(pg, "desconto-lojas")
            await bt.click()
            await espera(pg, "() => !document.getElementById('janela').hidden")
            check(await pg.get_attribute('#descPcts [data-pct="10"]', "aria-pressed") == "true", "abre com o 10% marcado")
            await pg.click('#descPcts [data-pct="outro"]')
            check(await pg.is_visible("#descOutro"), "Outro: o campo do %")
            await pg.fill("#descOutro", "80")
            await pg.click("#descSalvar")
            check("de 0,5% a 50%" in await pg.text_content("#descErro"), "fora de 0,5 a 50: diz o que vale")
            await pg.fill("#descOutro", "10")
            await pg.fill("#descComo", "Cartão da loja")
            await pg.click("#descSalvar")
            await espera(pg, "() => document.getElementById('janela').hidden")
            # 1.100.0 (o dono: "essa opção do % desconto deve valer para qualquer loja"): também na loja posta à mão, pelo nome
            # na aba Online: a loja posta à mão sem localização e o marketplace que a busca ainda não trouxe
            await pg.click('#lojasAbas [data-loja-aba="online"]')
            await pg.wait_for_timeout(300)
            await abre_acoes(pg.locator("#mp-lojas li.row", has=pg.locator('input[data-mkt="amazon"]')))
            check(await pg.locator('[data-desc="nome:amazon"]').count() == 1, "o marketplace que a busca não trouxe com o Desconto")
            nova = pg.locator('[data-desc="nome:mercado exemplo novo"]')
            check(await nova.count() == 1 and (await nova.inner_text()).strip() == "Desconto", f"a loja posta à mão com o Desconto ({(await pg.inner_text('#lojasCats'))[-300:]})")
            await nova.click()
            await espera(pg, "() => !document.getElementById('janela').hidden")
            check("Mercado Exemplo Novo" in await pg.text_content("#janela .hint"), "a janela com o nome da loja")
            await pg.click('#descPcts [data-pct="5"]')
            await pg.click("#descSalvar")
            await espera(pg, "() => document.getElementById('janela').hidden")
            await pg.wait_for_timeout(500)
            check((app.config_salva().get("descontos") or {}).get("nome:mercado exemplo novo", {}).get("pct") == 5, f"guardado pelo nome ({app.config_salva().get('descontos')})")
            check((await nova.inner_text()).strip() == "Desconto 5%", "o botão diz o desconto")
            # ----- o preço com o desconto -----
            await pg.click('.tabbar [data-view="lista"]')
            await pg.wait_for_timeout(400)
            best = (await arroz.locator(".i-best").inner_text()).replace("\xa0", " ")
            check("R$ 22,41" in best and "Giassi" in best and "−10%" in best, f"com 10% no Giassi, o arroz sai a R$ 22,41 lá ({best})")
            # ----- 1.109.0 (o dono: "Essa parte de combustível no roteiro pode tirar por hora"): o Roteiro sem o carro -----
            await pg.click('.tabbar [data-view="roteiro"]')
            await pg.wait_for_timeout(400)
            pedidos = []
            pg.on("request", lambda r: pedidos.append(r.url) if "api/combustivel" in r.url else None)
            check(await pg.locator("#rotCarro, #rotCarroRow, #rotCarroOp, #rotKml, #rotLitro, #rotComb").count() == 0, "sem a chave do combustível nem o quadro dele")
            t = await pg.text_content("#v-roteiro")
            check("combustível" not in t.lower() and "Km por litro" not in t, "nada de combustível no Roteiro")
            await pg.wait_for_timeout(800)
            check(not pedidos and app.config_salva()["roteiro"]["carro"] == {"ligado": True, "km_l": 12, "combustivel": "etanol", "litro": 6},
                  f"o carro guardado fica, sem entrar na conta nem buscar o preço ({pedidos})")
            check(await pg.locator("#rotRes .rot-total .rot-sub").count() == 1, "o total só dos produtos")
            check(not await pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "nada passa da largura")
            await shot(pg, "desconto-roteiro-carro")
            await b.close()
    resumo()


asyncio.run(main())
