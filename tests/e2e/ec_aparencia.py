# EconomIA 0.19.0: Mais › Aparência (1.9.0: o tema no aparelho, de começo Sistema, e a cor do app da casa toda, na paleta da família; 1.4.0: a Cor do dia, ligada de começo, e a
# troca da cor na virada do dia com o app aberto), Mais › Opções (busca direta com as lojas do
# CEP, folhetos, itens sem preço, encartes), Usar IA (desligada some tudo o que gasta IA, para todos os aparelhos),
# Sensores no Home Assistant (o sensor aparece e some no HA falso) e a Lista do Home Assistant (escolher a lista, o item
# do HA entra na Minha lista).
import asyncio
import datetime

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, HAFalso, abrir_mais, check, espera, fecha_janela, novo_item, pagina, resumo


async def mais(pg, aba):
    await abrir_mais(pg, aba)
    await pg.wait_for_timeout(300)


# a Cor do dia, a mesma em todos os apps da família: as 11 cores da paleta sem o Grafite, uma por dia pela data local
DIA_JS = """() => { const L = ['vermelho','coral','laranja','ouro','verde','menta','turquesa','azul','indigo','lilas','rosa'], d = new Date(),
  n = Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5); return L[((n % 11) + 11) % 11]; }"""
PALETA = ["Vermelho", "Coral", "Laranja", "Ouro", "Verde", "Menta", "Turquesa", "Azul", "Índigo", "Lilás", "Rosa", "Grafite"]
MARCADA = "() => [...document.querySelectorAll('#cores [aria-checked=\"true\"]')].map(b => b.dataset.v)"


async def fundo(pg):
    return await pg.evaluate("getComputedStyle(document.body).backgroundColor")


# 1.144.0 (a revisão final, nos 8 apps): em cada uma das 12 cores, o tema marcado (o fundo cheio e a letra nele), o ícone de um
# título e o texto na cor do app: a cor calculada e o contraste com o fundo de verdade
DOZE_JS = """() => { const R = document.documentElement, antes = R.getAttribute('data-cor'), fora = [];
  const cv = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
  const rgb = (c) => { cv.fillStyle = '#000'; cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); return [...cv.getImageData(0, 0, 1, 1).data].slice(0, 3); };
  const luz = (c) => { const p = c.map((x) => (x / 255 <= .03928 ? x / 255 / 12.92 : Math.pow((x / 255 + .055) / 1.055, 2.4))); return .2126 * p[0] + .7152 * p[1] + .0722 * p[2]; };
  const ct = (a, b) => { const [x, y] = [luz(a), luz(b)].sort((m, n) => n - m); return (x + .05) / (y + .05); };
  const claro = getComputedStyle(R).colorScheme !== 'dark', cartao = rgb(getComputedStyle(document.querySelector('#mp-aparencia .panel')).backgroundColor);
  const letra = document.createElement('i'); letra.className = 'link'; document.querySelector('#mp-aparencia .panel').append(letra);
  const marcado = document.querySelector('#tema [aria-checked="true"]'); marcado.style.transition = letra.style.transition = 'none';
  for (const b of document.querySelectorAll('#cores [data-v]')) { R.setAttribute('data-cor', b.dataset.v);
    const v = (n) => rgb(getComputedStyle(R).getPropertyValue(n).trim()), t = getComputedStyle(marcado);
    const cheia = v('--accent'), tom = claro ? v('--accent-ink') : v('--accent-text');
    const ig = (x, y) => x.join() === y.join();
    if (!ig(rgb(t.backgroundColor), cheia) || !ig(rgb(getComputedStyle(letra).color), tom)) fora.push(b.dataset.v + ': o fundo ou a letra em outra cor');
    if (ct(rgb(t.color), cheia) < 4.5 || ct(tom, cartao) < 4.5) fora.push(b.dataset.v + ': não se lê ' + [ct(rgb(t.color), cheia).toFixed(2), ct(tom, cartao).toFixed(2)]); }
  letra.remove(); marcado.style.transition = ''; R.setAttribute('data-cor', antes); return fora; }"""

# cada tema: a largura do ícone à vista, a altura, a letra e se o nome (com o ícone) passa da borda
TEMA_JS = """() => [...document.querySelectorAll('#tema button')].map((b) => { const r = document.createRange(), s = b.querySelector('svg'), c = b.getBoundingClientRect(); r.selectNodeContents(b); const d = r.getBoundingClientRect();
  return [s ? Math.round(s.getBoundingClientRect().width) : 0, Math.round(c.height), getComputedStyle(b).fontSize, b.scrollWidth > b.clientWidth + 1 || d.left < c.left + 1 || d.right > c.right - 1]; })"""


async def main():
    ha = HAFalso()
    ha.lista("todo.compras", "Compras")
    ha.lista("todo.casa", "Afazeres")
    ha.item("todo.compras", "Pão francês")
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Leite integral"}]}
    with App(cfg, buscar=False, ha=ha) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            # este aparelho já tinha uma cor (de antes da 1.9.0, só nele): Magenta, sem a Cor do dia
            await pg.add_init_script("if (!sessionStorage.getItem('ec-t')) { localStorage.setItem('ofertas-bairro:ui', JSON.stringify({cor: 'magenta', corDia: false})); sessionStorage.setItem('ec-t', '1'); }")
            await pg.goto(app.url)
            await pg.wait_for_timeout(1500)
            # ----- Aparência (1.9.0: o tema no aparelho, começando em Sistema; a cor do app da casa toda; a paleta da família) -----
            check(app.config_salva().get("cor") == "rosa" and app.config_salva().get("cor_dia") is False,
                  f"na primeira vez, a casa adota a cor deste aparelho (Magenta de antes vira Rosa) ({app.config_salva().get('cor')}, {app.config_salva().get('cor_dia')})")
            check(await pg.get_attribute("html", "data-cor") == "rosa", "e pinta com ela")
            await mais(pg, "aparencia")
            temas = [t.strip() for t in await pg.locator("#tema button").all_inner_texts()]
            check(temas == ["Sistema", "Claro", "Escuro"] and await pg.get_attribute('#tema [data-v="auto"]', "aria-checked") == "true", "temas, Sistema de começo")
            check(await pg.get_attribute("html", "data-theme") is None, "Sistema segue o aparelho")
            nomes = [t.strip() for t in await pg.locator("#cores button").all_inner_texts()]
            check(nomes == PALETA, f"as 12 cores da família, na ordem ({nomes})")
            await pg.click("#corDia")
            await pg.wait_for_timeout(500)
            hoje = await pg.evaluate(DIA_JS)
            check(await pg.is_checked("#corDia") and app.config_salva().get("cor_dia") is True, "Cor do dia ligada, para a casa toda")
            check(await pg.evaluate(MARCADA) == [hoje] and await pg.get_attribute("html", "data-cor") == hoje, f"a cor do dia marcada e valendo ({hoje})")
            await pg.click('#tema [data-v="escuro"]')
            escuro = await fundo(pg)
            await pg.click('#tema [data-v="claro"]')
            check(await pg.get_attribute("html", "data-theme") == "light" and await fundo(pg) != escuro, f"Claro muda as cores ({escuro} → {await fundo(pg)})")
            for tema in ("escuro", "claro"):
                await pg.click(f'#tema [data-v="{tema}"]')
                r = await pg.evaluate(DOZE_JS)
                check(r == [], f"no {tema}, as 12 cores: o fundo na cheia, o texto na da letra e tudo se lê ({r})")
                # 1.144.0 (o PADROES.md, «O texto de um botão nunca é cortado»): o ícone de cada tema também no celular estreito, sem
                # cortar; em 320 px, com o nome a menos de 6 px da borda, o semcorte.js diminui a letra dos três juntos, nunca abaixo de 12
                for w in (320, 360, 390):
                    await pg.set_viewport_size({"width": w, "height": 844})
                    await pg.wait_for_timeout(350)
                    m = await pg.evaluate(TEMA_JS)
                    letra = float(m[0][2][:-2])
                    check(m == [[17, 50, m[0][2], False]] * 3 and (letra == 14 or w == 320 and 12 <= letra < 14), f"no {tema}, em {w} px: os três temas com o ícone e o nome inteiro ({m})")
            outra = "lilas" if hoje != "lilas" else "azul"
            acento = await pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--accent')")
            await pg.click(f'#cores [data-v="{outra}"]')
            await pg.wait_for_timeout(500)
            check(await pg.get_attribute("html", "data-cor") == outra and await pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--accent')") != acento,
                  f"{outra} troca a cor de destaque")
            check(not await pg.is_checked("#corDia"), "escolher uma cor desliga a Cor do dia")
            check(app.config_salva().get("cor") == outra and app.config_salva().get("cor_dia") is False and "tema" not in app.config_salva(), "a cor vale para a casa toda; o tema, não")
            await pg.locator("#mp-aparencia").screenshot(path=SHOTS + "/ecap-claro-lilas.png")
            await pg.reload()
            await pg.wait_for_timeout(1000)
            check(await pg.get_attribute("html", "data-theme") == "light" and await pg.get_attribute("html", "data-cor") == outra, "o tema e a cor ficam depois de recarregar")
            check(not await pg.is_checked("#corDia") and await pg.evaluate(MARCADA) == [outra], "a Cor do dia continua desligada")
            # outro aparelho: a cor da casa, o tema dele (Sistema)
            b2, p3 = await pagina(p)
            await p3.goto(app.url)
            await p3.wait_for_timeout(1200)
            check(await p3.get_attribute("html", "data-cor") == outra and await p3.get_attribute("html", "data-theme") is None, "em outro aparelho, a cor da casa e o tema Sistema")
            await b2.close()
            # uma cor de antes no config.json vira a da paleta
            st = app.api("GET", "/api/estado")
            app.api("PUT", "/api/config", dict(st["config"], cor="roxo", cor_dia=False))
            await pg.reload()
            await pg.wait_for_timeout(1000)
            check(await pg.get_attribute("html", "data-cor") == "lilas", "Roxo, de antes, é Lilás")
            await pg.click(f'#cores [data-v="{outra}"]')
            await pg.wait_for_timeout(400)
            await pg.click("#corDia")
            check(await pg.get_attribute("html", "data-cor") == hoje and await pg.evaluate(MARCADA) == [hoje], "ligar a Cor do dia volta para a cor de hoje")
            await pg.wait_for_timeout(500)
            await pg.reload()
            await pg.wait_for_timeout(1000)
            check(await pg.is_checked("#corDia") and await pg.get_attribute("html", "data-cor") == hoje, "ligada fica depois de recarregar")
            await pg.click("#corDia")
            check(await pg.get_attribute("html", "data-cor") == outra and await pg.evaluate(MARCADA) == [outra], "desligar volta para a última cor escolhida")
            await pg.click('#tema [data-v="auto"]')
            check(await pg.get_attribute("html", "data-theme") is None, "Sistema segue o aparelho")
            await pg.click('#tema [data-v="escuro"]')
            await pg.click('#cores [data-v="verde"]')
            check(await pg.get_attribute("html", "data-cor") == "verde", "Verde")
            await pg.click("#corDia")  # de volta à Cor do dia, para a virada do dia, embaixo
            await pg.wait_for_timeout(500)
            # ----- Opções -----
            await mais(pg, "opcoes")
            await espera(pg, "() => /preço direto/.test(document.getElementById('opDiretasSt').textContent)")
            check(await pg.text_content("#opDiretasSt") == "Todas as 2 lojas com preço direto.", f"as lojas diretas do CEP ({await pg.text_content('#opDiretasSt')})")
            # 1.35.0: cada loja numa linha, recolhidas em Lojas (2)
            det = pg.locator("#opDiretasLojas")
            check(await det.is_visible() and not await det.evaluate("d => d.open") and (await det.locator("summary").inner_text()).strip() == "Lojas (2)",
                  "as lojas ficam recolhidas em Lojas (2)")
            await det.locator("summary").click()
            linhas = [x.strip() for x in await det.locator("li").all_inner_texts()]
            check(linhas == ["Giassi: atende o seu CEP", "Angeloni: atende o seu CEP"], f"abertas, uma por linha ({linhas})")
            for sw in ("#opDiretas", "#opFolhetos", "#opItens", "#opEncartes"):
                check(await pg.is_checked(sw), f"{sw} ligado de começo")
                await pg.click(sw)
                await pg.wait_for_timeout(500)
            op = app.config_salva()["opcoes"]
            check(op == {"itens_sem_preco": False, "encartes_auto": False, "lojas_diretas": False, "folhetos": False, "listas": False},
                  f"as opções desligadas ficam salvas; as Listas (1.15.0) já vêm desligadas ({op})")
            await pg.locator("#mp-opcoes").screenshot(path=SHOTS + "/ecap-opcoes.png")
            # ----- Usar IA -----
            await mais(pg, "integracoes")
            IA_TXT = "Buscar preços na internet, ler fotos e encartes, Conversar e Falar."
            check(await pg.is_checked("#usarIA") and await pg.text_content("#usarIATxt") == IA_TXT, "IA ligada: o que ela faz, sem «Ligado»")
            await pg.click("#usarIA")
            await pg.wait_for_timeout(600)
            check(app.config_salva()["usar_ia"] is False, "desligar fica salvo")
            check(await pg.evaluate("document.documentElement.classList.contains('sem-ia')") and await pg.locator("#iaDet").is_hidden(), "sem IA: some a escolha da IA")
            check(await pg.text_content("#usarIATxt") == IA_TXT, "desligada: a mesma frase, sem «Desligado»")
            check(await pg.locator('#v-mais section[aria-labelledby="h-uso"]').is_hidden(), "Uso da IA some")
            await mais(pg, "opcoes")
            check(await pg.locator("#opFolhetos").is_hidden() and await pg.locator("#opDiretas").is_visible(), "Opções: só a busca direta, que não gasta IA")
            await pg.click('.tabbar [data-view="lista"]')
            await novo_item(pg)  # 1.108.0: os quadrinhos na janela Novo item
            check(await pg.locator("#fotoBtn").is_hidden() and await pg.locator("#textoBtn").is_hidden() and await pg.locator("#codBtn").is_visible(), "Novo item: sem Ler com IA")
            await fecha_janela(pg)
            await pg.locator("#v-lista").screenshot(path=SHOTS + "/ecap-sem-ia.png")
            await mais(pg, "integracoes")
            check(await pg.locator('section[aria-labelledby="h-sens"]').is_visible(), "1.124.0: sem a IA, o cartão Sensores fica (os da lista não dependem dela)")
            await pg.click("#usarIA")
            await pg.wait_for_timeout(600)
            check(app.config_salva()["usar_ia"] is True and not await pg.evaluate("document.documentElement.classList.contains('sem-ia')"), "ligar de novo")
            # ----- Sensores no Home Assistant -----
            await pg.click("#sensores")
            await espera(pg, "() => !document.getElementById('sensLista').hidden")
            check(await pg.text_content("#sensoresTxt") == "O que o EconomIA acompanha aparece no Home Assistant, para usar em painéis e automações." and await pg.locator('section[aria-labelledby="h-sens"] .set-head .sec-meta').count() == 0 and (await pg.locator("#sensLista .sensor-row span").first.text_content()) == "pedidos à IA hoje, com erros, limite e tokens estimados" and await pg.locator("#sensLista .sensor-row code").all_inner_texts() == ["sensor.economia_ia_hoje", "sensor.economia_melhor_loja", "binary_sensor.economia_oferta", "sensor.economia_hora_de_repor", "sensor.economia_gasolina"], "sensores ligados, a lista embaixo")
            for _ in range(100):
                if "sensor.economia_ia_hoje" in ha.estados:
                    break
                await asyncio.sleep(0.05)
            check(ha.estados.get("sensor.economia_ia_hoje", {}).get("attributes", {}).get("friendly_name") == "EconomIA: chamadas de IA hoje", "o sensor aparece no Home Assistant")
            for _ in range(100):  # saem um depois do outro: espera todos
                if all(e in ha.estados for e in ("sensor.economia_melhor_loja", "binary_sensor.economia_oferta", "sensor.economia_hora_de_repor", "sensor.economia_gasolina")):
                    break
                await asyncio.sleep(0.05)
            check("sensor.economia_melhor_loja" in ha.estados and "binary_sensor.economia_oferta" in ha.estados, "1.21.0: a melhor loja e a oferta da lista também")
            check("sensor.economia_hora_de_repor" in ha.estados and "sensor.economia_gasolina" in ha.estados, "1.124.0: a hora de repor e a gasolina")
            await pg.click("#sensores")
            todos = ("sensor.economia_ia_hoje", "sensor.economia_melhor_loja", "binary_sensor.economia_oferta", "sensor.economia_hora_de_repor", "sensor.economia_gasolina")
            for _ in range(100):
                if not any(e in ha.estados for e in todos):
                    break
                await asyncio.sleep(0.05)
            check(not any(e in ha.estados for e in todos)
                  and app.config_salva()["sensores"] is False, "desligado: os sensores somem do Home Assistant")
            # ----- Lista do Home Assistant -----
            opts = [t.strip() for t in await pg.locator("#syncEnt option").all_inner_texts()]
            check(opts == ["Não sincronizar", "Afazeres", "Compras"], f"as listas do Home Assistant ({opts})")
            check(await pg.is_disabled("#syncNovos"), "sem lista: as opções ficam desligadas")
            await pg.select_option("#syncEnt", "todo.compras")
            await espera(pg, "() => document.getElementById('toast').textContent === 'Sua lista foi atualizada pelo Home Assistant'", 15000)
            sync = app.config_salva()["sync"]
            check(sync["ativo"] and sync["entidade"] == "todo.compras", "sincronizando com Compras")
            check("Conferida" in await pg.text_content("#syncInfo"), "mostra quando conferiu")
            await pg.locator('#v-mais section[aria-labelledby="h-ha"]').screenshot(path=SHOTS + "/ecap-lista-ha.png")
            # 1.158.0: os passos da lista da Alexa, fechados de início
            check(not await pg.evaluate("document.getElementById('alexaComo').open"), "Como usar a lista da Alexa: fechado de início")
            await pg.click("#alexaComo > summary")
            passos = await pg.locator("#alexaComo ol.passos li").all_inner_texts()
            check(len(passos) == 4 and "aplicativo autenticador" in passos[0] and "Alexa Devices" in passos[1] and "Sincronizar com" in passos[2], f"os quatro passos ({passos})")
            for w in (320, 390, 1280):
                await pg.set_viewport_size({"width": w, "height": 844})
                await pg.wait_for_timeout(250)
                sobra = await pg.evaluate("""() => { const s = document.getElementById('h-ha').closest('section'), R = s.getBoundingClientRect().right;
                  return [...s.querySelectorAll('#alexaComo, #alexaComo *')].filter((e) => e.getClientRects().length && e.getBoundingClientRect().right > R + 1).map((e) => e.tagName); }""")
                check(sobra == [], f"{w} px: os passos cabem no cartão ({sobra})")
                await pg.locator('#v-mais section[aria-labelledby="h-ha"]').screenshot(path=SHOTS + f"/ecap-alexa-{w}.png")
            await pg.set_viewport_size({"width": 390, "height": 844})
            await pg.click("#alexaComo > summary")
            await pg.click("#syncNovos")
            await pg.wait_for_timeout(500)
            check(app.config_salva()["sync"]["enviar_novos"] is False, "Itens novos daqui vão para lá: desligado")
            await pg.click('.tabbar [data-view="lista"]')
            pao = pg.locator("#wish li.item", has_text="Pão francês")
            # 1.103.0: a linha sem o «Veio do Home Assistant» (o ec_buscar confere)
            check(await pao.count() == 1, "o item da lista do HA entrou na Minha lista")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            # ----- Cor do dia na virada do dia, com o app aberto (relógio de mentira: 8/11 é índigo, 9/11 é lilás) -----
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme="dark", has_touch=True,
                                      timezone_id="America/Sao_Paulo")
            ctx.set_default_timeout(8000)
            p2 = await ctx.new_page()
            p2.erros = []
            p2.on("pageerror", lambda e: p2.erros.append(str(e)))
            await p2.clock.install(time=datetime.datetime(2026, 11, 8, 23, 58, 30, tzinfo=datetime.timezone(datetime.timedelta(hours=-3))))
            await p2.goto(app.url)
            await p2.wait_for_timeout(1200)
            check(await p2.get_attribute("html", "data-cor") == "indigo", "8/11: índigo")
            await mais(p2, "aparencia")
            check(await p2.evaluate(MARCADA) == ["indigo"], "a índigo marcada")
            await p2.locator('#mp-aparencia section[aria-labelledby="h-cor"]').screenshot(path=SHOTS + "/ecap-cor-do-dia.png")
            await p2.clock.fast_forward("03:00")
            await espera(p2, "() => document.documentElement.getAttribute('data-cor') === 'lilas'", 5000)
            check(await p2.evaluate(MARCADA) == ["lilas"], "passou da meia-noite: lilás, sem recarregar")
            check(not p2.erros, f"sem erros na página {p2.erros}")
            await b.close()


asyncio.run(main())
resumo()
