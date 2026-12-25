# EconomIA 0.19.0: Mais › Dados: baixar a planilha, o JSON da lista e o das ofertas (nome do arquivo com a data e o
# conteúdo), Versões anteriores (cópia automática e antes de limpar; Restaurar pede confirmação e guarda a de antes),
# Importar lista (itens novos, datas juntadas, arquivo inválido, nada novo; 1.9.0: a planilha do Exportar), Backup na pasta
# share (1.151.0: o Criar backup sozinho), Começar do zero e a ordem das seções.
import asyncio
import io
import json
import re
import zipfile

from playwright.async_api import async_playwright

from base_e2e import CEP, SHOTS, App, abrir_mais, adicionar, categoria, check, espera, pagina, resumo, salvo

OFERTAS = {"versao": 2, "gerado_em": "2026-11-01T10:00:00-03:00", "categorias": [categoria("mercados", [("merc-giassi", "Giassi", 1.0), ("merc-fort", "Fort", 2.0)])],
           "lista": [{"produto": "Arroz 5 kg", "precos": {"merc-giassi": 24.9, "merc-fort": 22.9}}]}


async def baixa(pg, sel):
    async with pg.expect_download(timeout=30000) as d:  # um download: o arquivo é feito no servidor e pode passar dos 8 s
        await pg.click(sel)
    dl = await d.value
    with open(await dl.path(), "rb") as f:
        return dl.suggested_filename, f.read()


async def abre_dados(pg):
    await abrir_mais(pg, "dados")
    await pg.wait_for_timeout(300)


async def main():
    cfg = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Arroz 5 kg", "compras": ["2026-10-01", "2026-10-15"]}, {"produto": "Bolacha"}]}
    with App(cfg, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            # ----- exportar -----
            await abre_dados(pg)
            nome, x = await baixa(pg, "#expXlsx")
            check(re.fullmatch(r"economia-minha-lista-\d{4}-\d\d-\d\d\.xlsx", nome), f"planilha com a data no nome ({nome})")
            folha = zipfile.ZipFile(io.BytesIO(x)).read("xl/worksheets/sheet1.xml").decode()
            check("Arroz 5 kg" in folha and "Fort" in folha and "Giassi R$ 24,90" in folha and "15/10/2026" in folha, "a planilha com o mais barato, as outras lojas e as compras")
            nome, j = await baixa(pg, "#expJson")
            d = json.loads(j)
            arroz = next(i for i in d["lista"] if i["produto"] == "Arroz 5 kg")
            check(nome.endswith(".json") and d["app"] == "EconomIA" and arroz["mais_barato"]["loja"] == "Fort" and arroz["compra_a_cada_dias"] == 14, "o JSON da lista")
            nome, o = await baixa(pg, "#expOf")
            check(nome.startswith("economia-ofertas-") and json.loads(o)["lista"][0]["precos"]["merc-fort"] == 22.9, "o JSON das ofertas")
            await pg.locator("#mp-dados").screenshot(path=SHOTS + "/ecd-dados.png")
            # ----- versões: a cópia automática ao salvar e a de antes de limpar -----
            await pg.click('.tabbar [data-view="lista"]')
            await adicionar(pg, "Café Pilão 500 g")
            await pg.wait_for_timeout(800)
            await pg.click("#limpar")
            await pg.click("#limparSim")
            await pg.wait_for_timeout(900)
            check(app.config_salva()["lista"] == [], "lista limpa")
            await abre_dados(pg)
            # 1.66.0: o Ver versões abre a janela Versões anteriores (o padrão da família), com a data «às» a hora
            await pg.click("#verBtn")
            await espera(pg, "() => !document.getElementById('janela').hidden && document.querySelectorAll('#verLista li').length >= 2")
            check(await pg.text_content("#jnTitTxt") == "Versões anteriores", "a janela Versões anteriores")
            vers = [t.replace("\xa0", " ") for t in await pg.locator("#verLista li").all_inner_texts()]
            check(all(re.match(r"\d\d/\d\d/\d{4} às \d\d:\d\d", v) for v in vers), f"a data «às» a hora ({vers[:1]})")
            check(len(vers) == 2 and "antes de limpar a lista · 3 itens · CEP " + CEP in vers[0] and "automática · 2 itens" in vers[1], f"as duas cópias, da mais nova para a mais velha ({vers})")
            await pg.locator("#verLista li").first.locator("[data-ver]").click()
            check("Restaurar esta versão?" in await pg.locator("#verLista li").first.inner_text(), "Restaurar pede confirmação")
            await pg.click("#verLista [data-ver-nao]")
            check(await pg.locator("#verLista [data-ver-sim]").count() == 0, "Cancelar desiste")
            await pg.locator("#verLista li").first.locator("[data-ver]").click()
            await pg.locator("#verLista li").first.locator("[data-ver-sim]").click()
            await espera(pg, "() => document.getElementById('toast').textContent === 'Versão restaurada'")
            check([i["produto"] for i in app.config_salva()["lista"]] == ["Arroz 5 kg", "Bolacha", "Café Pilão 500 g"], "a lista voltou")
            check(await pg.locator("#janela").is_hidden(), "restaurar fecha a janela")
            await pg.click("#verBtn")
            await espera(pg, "() => /antes de restaurar/.test((document.getElementById('verLista') || {}).textContent || '')")
            check(await pg.locator("#verLista li").count() == 3, "guarda a versão de antes de restaurar (as automáticas e as de antes contam à parte)")
            await pg.locator("#janela .janela").screenshot(path=SHOTS + "/ecd-versoes.png")
            # o Voltar do celular fecha a janela e fica em Dados
            await pg.go_back()
            await espera(pg, "() => document.getElementById('janela').hidden")
            check(await pg.locator("#mp-dados").is_visible(), "o Voltar fecha a janela e fica em Dados")
            await pg.click('.tabbar [data-view="lista"]')
            check(await pg.locator("#wish li.item").count() == 3, "a Minha lista mostra os itens de volta")
            # ----- importar -----
            await abre_dados(pg)
            await pg.set_input_files("#impArq", [{"name": "x.json", "mimeType": "application/json", "buffer": b"{quebrado"}])
            await espera(pg, "() => document.getElementById('impMsg').textContent !== ''")
            check(await pg.text_content("#impMsg") == "Este arquivo não é do EconomIA. Escolha o .json ou a planilha de um Exportar.", "arquivo inválido")
            imp = {"lista": [{"produto": "Detergente Ypê", "compras": ["2026-10-20"]}, {"produto": "arroz 5 KG", "compras": ["2026-10-29", "2026-10-15"]}, "ab", {"x": 1}]}
            await pg.set_input_files("#impArq", [{"name": "lista.json", "mimeType": "application/json", "buffer": json.dumps(imp).encode()}])
            await espera(pg, "() => /novo/.test(document.getElementById('impMsg').textContent)")
            check(await pg.text_content("#impMsg") == "1 item novo entrou na lista, e 1 data de compra foi juntada.", f"importado ({await pg.text_content('#impMsg')})")
            nomes = lambda c: {i["produto"]: i for i in c["lista"]}  # noqa: E731
            check(await salvo(app, lambda c: "Detergente Ypê" in nomes(c) and sorted(nomes(c)["Arroz 5 kg"]["compras"]) == ["2026-10-01", "2026-10-15", "2026-10-29"]),
                  "o novo entra e a data nova é juntada, sem repetir")
            await pg.set_input_files("#impArq", [{"name": "lista.json", "mimeType": "application/json", "buffer": json.dumps(imp).encode()}])
            await espera(pg, "() => /Não achei/.test(document.getElementById('impMsg').textContent)")
            check(await pg.text_content("#impMsg") == "Não achei itens novos nesse arquivo.", "importar de novo não duplica")
            vs = app.api("GET", "api/versoes")["versoes"]
            check(any(v["motivo"] == "antes de importar" for v in vs), "guarda uma cópia antes de importar")
            # ----- 1.9.0: as seções na ordem da família -----
            secoes = [t.strip() for t in await pg.locator("#mp-dados > section:not([hidden]) .set-head h2").all_inner_texts()]
            check(secoes == ["Exportar", "Backup na pasta share", "Importar", "Versões anteriores", "Onde ficam os dados", "Começar do zero"], f"Dados na ordem da família ({secoes})")
            # ----- 1.9.0: a planilha do Exportar volta no Importar -----
            app.api("PUT", "api/config", dict(app.api("GET", "api/estado")["config"], lista=[{"produto": "Bolacha"}]))
            await pg.reload()
            await pg.wait_for_timeout(1200)
            await abre_dados(pg)
            await pg.set_input_files("#impArq", [{"name": "minha-lista.xlsx", "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "buffer": x}])
            await espera(pg, "() => /novo/.test(document.getElementById('impMsg').textContent)")
            await espera(pg, "() => document.getElementById('toast').textContent === 'Lista importada'")  # gravado no servidor
            lista = {i["produto"]: i for i in app.config_salva()["lista"]}
            check("Arroz 5 kg" in lista and lista["Arroz 5 kg"]["compras"] == ["2026-10-01", "2026-10-15"] and len(lista) == 2, f"a planilha traz os itens e as datas de compra ({list(lista)})")
            await pg.set_input_files("#impArq", [{"name": "outra.xlsx", "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "buffer": b"nao e planilha"}])
            await espera(pg, "() => /danificado/.test(document.getElementById('impMsg').textContent)")
            check(await pg.text_content("#impMsg") == "O arquivo está danificado. Exporte de novo e tente outra vez.", "outro arquivo: explica")
            # ----- 1.9.0: Backup na pasta share -----
            await pg.click("#bkVer")
            await espera(pg, "() => /Nenhum backup. Toque em Criar backup./.test(document.getElementById('jnCorpo').textContent)")
            await pg.click("#jnX")
            await espera(pg, "() => document.getElementById('janela').hidden")
            # 1.66.0: Criar backup (cheio) e Ver backups (com contorno) lado a lado, do mesmo tamanho
            dois = await pg.eval_on_selector_all("#mp-dados .row-form.dois > *", "bs => bs.map(b => { const r = b.getBoundingClientRect(); return [b.textContent.trim(), Math.round(r.top), Math.round(r.width), Math.round(r.height)] })")
            check([x[0] for x in dois] == ["Criar backup", "Ver backups"] and dois[0][1:] == dois[1][1:], f"Criar backup e Ver backups lado a lado, do mesmo tamanho ({dois})")
            # 1.10.0: os botões de Dados no padrão da família (o do GerencIA): na largura do cartão no celular, da mesma
            # altura, com o ícone de 18 px ao lado do texto (antes, o ícone dos cheios ocupava o botão inteiro)
            medidas = {}
            for sel in ("#expXlsx", 'label[for="impArq"]', "#verBtn", "#zeroBtn"):
                medidas[sel] = await pg.eval_on_selector(sel, "b => { const r = b.getBoundingClientRect(), i = b.querySelector('svg').getBoundingClientRect(), c = b.closest('section').getBoundingClientRect(); return [Math.round(r.height), Math.round(r.width), Math.round(c.width), i.width, i.height, Math.abs((i.top + i.height / 2) - (r.top + r.height / 2)) < 2] }")
            for sel, (h, w, cw, iw, ih, meio) in medidas.items():
                check(48 <= h <= 56 and w >= cw - 60 and iw == 18 and ih == 18 and meio, f"{sel}: na largura do cartão, de uma linha, ícone de 18 px ao lado do texto ({h}x{w} de {cw})")
            check(len({m[0] for m in medidas.values()}) == 1, f"todos da mesma altura ({[m[0] for m in medidas.values()]})")
            await pg.locator("#bkCriar").screenshot(path=SHOTS + "/ecd-criar-backup.png")
            await pg.click("#bkCriar")
            await espera(pg, "() => document.getElementById('toast').textContent === 'Backup criado'")
            await pg.click("#bkVer")
            await espera(pg, "() => document.querySelectorAll('#bkLista li').length === 1")
            bks = app.api("GET", "api/backups")
            check(bks["disponivel"] and len(bks["backups"]) == 1 and bks["backups"][0]["nome"].startswith("economia-"), f"Criar backup grava em share/economia ({bks})")
            app.api("PUT", "api/config", dict(app.api("GET", "api/estado")["config"], lista=[]))
            # 1.151.0: aberta de novo, a janela mostra a lista na hora; a resposta que chega depois do toque não tira a pergunta
            await pg.click("#jnX")
            await espera(pg, "() => document.getElementById('janela').hidden")

            async def devagar(r):
                await asyncio.sleep(0.5)
                await r.continue_()
            await pg.route("**/api/backups", devagar)
            async with pg.expect_response("**/api/backups"):
                await pg.click("#bkVer")
                await pg.locator("#bkLista [data-bk]").click()
            await pg.wait_for_timeout(100)
            await pg.unroute("**/api/backups")
            check("Restaurar este backup?" in await pg.locator("#bkLista li").inner_text(), "Restaurar pede confirmação, que fica na tela")
            await pg.locator("#bkLista [data-bk-sim]").click()
            await espera(pg, "() => /Backup restaurado/.test(document.getElementById('toast').textContent)")
            check(len(app.config_salva()["lista"]) == 2, "o backup traz a lista de volta")
            check(await pg.locator("#janela").is_hidden(), "restaurar fecha a janela")
            await pg.locator("#mp-dados section[aria-labelledby='h-bk']").screenshot(path=SHOTS + "/ecd-backup.png")
            # ----- 1.151.0: Criar backup sozinho, embaixo dos botões, ligado de início; só o desligado fica guardado -----
            linha = await pg.evaluate("""() => { const c = document.getElementById('bkAuto'), l = c.closest('.set-row'), b = document.querySelector('#mp-dados .row-form.dois').getBoundingClientRect(), r = c.getBoundingClientRect();
              return [l.querySelector('.set-t').textContent.trim(), l.querySelector('.sec-meta').textContent, !!l.querySelector('.set-t svg'), c.checked, l.getBoundingClientRect().top >= b.bottom, Math.round(r.width), Math.round(r.height)]; }""")
            check(linha == ["Criar backup sozinho", "Um por semana. Ficam os 10 últimos.", True, True, True, 50, 30], f"o Criar backup sozinho embaixo dos botões, ligado ({linha})")
            check("backup_auto" not in (app.config_salva().get("opcoes") or {}), "ligado de início, sem nada guardado")
            for liga, aviso in ((False, "Backup sozinho desligado"), (True, "Backup sozinho ligado")):
                await pg.click("#bkAuto")
                await espera(pg, f"() => document.getElementById('toast').textContent === '{aviso}'")  # gravado no servidor
                check(app.S.opcao("backup_auto") is liga, f"a chave grava ({aviso})")
                await pg.reload()
                await espera(pg, "() => !!document.getElementById('bkAuto') && !document.getElementById('mp-dados').hidden")
                await pg.wait_for_timeout(600)
                check(await pg.is_checked("#bkAuto") is liga, f"e fica assim depois de recarregar ({aviso})")
            # ----- 1.9.0: Começar do zero, com a confirmação em vermelho e uma versão antes -----
            app.api("PUT", "api/config", dict(app.api("GET", "api/estado")["config"], usar_ia=False, cor="azul", cor_dia=False))
            await pg.reload()
            await pg.wait_for_timeout(1200)
            await abre_dados(pg)
            await pg.click("#zeroBtn")
            txt = await pg.text_content("#zeroTxt")
            check(await pg.locator("#zeroConf").is_visible() and "Saem 2 itens da lista" in txt and "Versões anteriores" in txt, f"pede confirmação, com o que sai ({txt})")
            # PADROES.md: na confirmação, o Apagar tudo é o único vermelho (o contorno e o texto, com a lixeira); o Cancelar com contorno
            cores = await pg.eval_on_selector_all("#zeroConf button", "bs => bs.map(b => [b.textContent.trim(), getComputedStyle(b).color, getComputedStyle(b).borderTopColor, !!b.querySelector('svg')])")
            verm = await pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--deal').trim()")
            check([c[0] for c in cores] == ["Cancelar", "Apagar tudo"] and all(c[3] for c in cores) and cores[1][1] != cores[0][1], f"Cancelar e Apagar tudo, com ícone; só o Apagar em vermelho ({cores}, {verm})")
            await pg.locator("#mp-dados section[aria-labelledby='h-zero']").screenshot(path=SHOTS + "/ecd-zerar.png")
            await pg.click("#zeroNao")
            check(await pg.locator("#zeroConf").is_hidden() and len(app.config_salva()["lista"]) == 2, "Cancelar não apaga")
            await pg.click("#zeroBtn")
            await pg.click("#zeroSim")
            await espera(pg, "() => /Tudo apagado/.test(document.getElementById('toast').textContent)")
            c = app.config_salva()
            check(not c.get("lista") and not c.get("cep") and c.get("usar_ia") is False and c.get("cor") == "azul", "apaga a lista e o CEP; os ajustes ficam")
            vs = app.api("GET", "api/versoes")["versoes"]
            check(vs[0]["motivo"] == "antes de começar do zero" and vs[0]["itens"] == 2, "uma versão antes, com tudo")
            await pg.click('.tabbar [data-view="lista"]')
            check(await pg.locator("#wish li.item").count() == 0, "a Minha lista fica vazia")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


async def pouco_espaco():
    """1.151.0: com menos de 2 GB livres, o backup sozinho espera, e o cartão diz, também depois de um Criar backup. Desligado, nada a dizer."""
    casa = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Café de Exemplo"}]}
    diz = "() => document.getElementById('bkMsg').textContent"
    async with async_playwright() as p:
        with App(casa, buscar=False, env={"OFERTAS_BACKUP_LIVRE": str(10 ** 18)}) as app:  # nenhum disco tem tanto
            for largura, altura in ((390, 844), (1280, 900)):
                b, pg = await pagina(p, largura, altura, escuro=False, toque=largura < 1000)
                await pg.goto(app.url)
                await abrir_mais(pg, "dados", largura > 999)
                await espera(pg, "() => !!document.getElementById('bkMsg').textContent")
                txt = (await pg.evaluate(diz)).replace("\u00a0", " ")
                check(txt == "O backup sozinho está parado: há menos de 2 GB livres no Home Assistant. Libere espaço.", f"[{largura}] com pouco espaço, o cartão diz ({txt})")
                m = await pg.evaluate("""() => { const r = (e) => e.getBoundingClientRect(), b = r(document.querySelector('#mp-dados .row-form.dois')), t = r(document.getElementById('bkMsg')), a = r(document.getElementById('bkAuto').closest('.set-row'));
                  return [Math.round(t.top - b.bottom), t.bottom <= a.top, !document.getElementById('bkCriar').disabled, !document.getElementById('bkAuto').disabled]; }""")
                check(m[0] == 18 and m[1:] == [True, True, True], f"[{largura}] entre os botões e a chave, a 18 px, com tudo valendo ({m})")
                await pg.locator("#mp-dados section[aria-labelledby='h-bk']").screenshot(path=SHOTS + f"/ecd-pouco-espaco-{largura}.png")
                await pg.click("#bkCriar")
                await espera(pg, "() => document.getElementById('toast').textContent === 'Backup criado'")
                check("parado" in await pg.evaluate(diz), f"[{largura}] o Criar backup continua valendo, e o recado fica")
                await pg.click("#bkAuto")
                await espera(pg, "() => document.getElementById('toast').textContent === 'Backup sozinho desligado'")
                check(await pg.evaluate(diz) == "", f"[{largura}] desligado, nada a dizer")
                await pg.click("#bkAuto")
                await espera(pg, "() => document.getElementById('toast').textContent === 'Backup sozinho ligado'")
                check("parado" in await pg.evaluate(diz) and not pg.erros, f"[{largura}] ligado de novo, o recado volta {pg.erros}")
                await b.close()


# 1.144.0 (a revisão final: quem trocava de Home Assistant levando o arquivo do Exportar perdia quase tudo): do JSON de uma casa
# para outra, vazia, voltam a quantidade, o setor, as listas, o Histórico, a Reposição, os cupons e o perfil. Tudo inventado.
CHEIA = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"], "opcoes": {"listas": True},
         "listas": [{"id": "semana", "nome": "Compra semanal", "icone": "🛒", "comprados": []}, {"id": "mes", "nome": "Compra mensal", "padrao": True, "comprados": []}],
         "lista": [{"produto": "Suco de uva", "compras": ["2026-10-01", "2026-10-15"], "qtd": 6, "listas": ["semana"], "similares": True},
                   {"produto": "Fralda Tuim G", "compras": [], "setor": "farmacias", "listas": ["semana", "mes"], "ean": "7891234567895"},
                   {"produto": "Café Sol 500 g", "compras": [], "qtd": 2, "listas": ["mes"]}],
         "historico": [{"produto": "Chá Coral", "compras": ["2026-09-01"], "saiu": "2026-09-02"}],
         "reposicao": [{"id": "abcd1", "nome": "Filtro de água", "cada": 3, "unidade": "mes", "desde": "2026-10-01"}, {"id": "abcd2", "nome": "Ração Rex", "cada": 20, "unidade": "dia", "desde": "2026-11-01"}],
         "cupons_meus": [{"rede": "merc-giassi", "loja": "Giassi", "beneficio": "10% em sucos", "valido_ate": "2027-01-31"}, {"rede": "merc-giassi", "loja": "Giassi", "beneficio": "R$ 5 em café", "codigo": "CAFE5"}],
         "perfil": {"adultos": 2, "criancas": 1, "bebes": 0, "restricoes": ["lactose"], "interesses": ["cafe"], "nunca": []}, "cotidiano": {"mercado": ["sab"], "farmacia": [], "estoque": "pouco"}}


async def importa(pg, dado):
    await abre_dados(pg)
    await pg.evaluate("document.getElementById('impMsg').textContent = ''")
    await pg.set_input_files("#impArq", {"name": "lista.json", "mimeType": "application/json", "buffer": json.dumps(dado).encode()})
    await espera(pg, "() => document.getElementById('impMsg').textContent !== ''")
    await pg.wait_for_timeout(700)
    return await pg.text_content("#impMsg")


async def outra_casa():
    with App(CHEIA, buscar=False) as app:
        arq = app.api("GET", "/api/exportar/lista.json")
    casa = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"], "lista": []}
    async with async_playwright() as p:
        with App(casa, buscar=False) as app:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            msg = await importa(pg, arq)
            check(msg == "3 itens novos entraram na lista. Vieram também 1 item do Histórico, 2 itens da Reposição, 2 cupons e o perfil.", f"numa casa vazia: o que voltou ({msg})")
            c = app.config_salva()
            i = {x["produto"]: x for x in c["lista"]}
            nomes = {x["id"]: x["nome"] for x in c["listas"]}
            check([i[n].get("qtd", 1) for n in ("Suco de uva", "Fralda Tuim G", "Café Sol 500 g")] == [6, 1, 2], f"as quantidades ({i})")
            check(i["Fralda Tuim G"].get("setor") == "farmacias" and i["Fralda Tuim G"].get("ean") == "7891234567895" and i["Suco de uva"].get("similares") is True and i["Suco de uva"]["compras"] == ["2026-10-01", "2026-10-15"],
                  f"o onde comprar, o código, os similares e as compras ({i})")
            check({n: sorted(nomes[k] for k in x["listas"]) for n, x in i.items()} == {"Suco de uva": ["Compra semanal"], "Fralda Tuim G": ["Compra mensal", "Compra semanal"], "Café Sol 500 g": ["Compra mensal"]}
                  and c["opcoes"]["listas"] is True and [x["nome"] for x in c["listas"] if x.get("padrao")] == ["Compra mensal"] and [x.get("icone") for x in c["listas"]] == ["🛒", None], f"as listas, ligadas, com a padrão e o ícone ({c['listas']}, {i})")
            check([x["nome"] for x in c["reposicao"]] == ["Filtro de água", "Ração Rex"] and c["reposicao"][0]["desde"] == "2026-10-01" and [x["produto"] for x in c["historico"]] == ["Chá Coral"]
                  and sorted(x["beneficio"] for x in c["cupons_meus"]) == ["10% em sucos", "R$ 5 em café"], f"a Reposição, o Histórico e os cupons ({c['reposicao']})")
            check(c["perfil"]["adultos"] == 2 and c["perfil"]["restricoes"] == ["lactose"] and c["cotidiano"]["mercado"] == ["sab"] and c["cotidiano"]["estoque"] == "pouco", f"o perfil ({c['perfil']}, {c['cotidiano']})")
            check(await pg.locator("#opListas").is_checked(), "a chave Listas acompanha")
            msg = await importa(pg, arq)
            c2 = app.config_salva()
            check(msg == "Não achei itens novos nesse arquivo." and all(len(c2[k]) == len(c[k]) for k in ("lista", "listas", "historico", "reposicao", "cupons_meus")), f"de novo, nada repete ({msg})")
            await pg.locator("#mp-dados").screenshot(path=SHOTS + "/ecd-importou.png")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()
        # numa casa que já tem as coisas dela: o que é igual fica como está, a lista de mesmo nome é a dela, e o perfil não muda
        casa = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "opcoes": {"listas": True}, "listas": [{"id": "semana", "nome": "Farmácia", "padrao": True}, {"id": "outra", "nome": "compra SEMANAL"}],
                "lista": [{"produto": "suco de UVA", "compras": ["2026-10-15"], "qtd": 3, "listas": ["outra"]}, {"produto": "Chá Coral", "compras": [], "listas": ["semana"]}],
                "reposicao": [{"id": "abcd1", "nome": "Vela", "cada": 1, "unidade": "mes", "desde": "2026-10-01"}, {"id": "zzzz1", "nome": "ração rex", "cada": 5, "unidade": "dia", "desde": "2026-11-02"}],
                "perfil": {"adultos": 4, "restricoes": []}}
        with App(casa, buscar=False) as app:
            b, pg = await pagina(p)
            await pg.goto(app.url)
            await pg.wait_for_timeout(1200)
            msg = await importa(pg, arq)
            check(msg == "2 itens novos entraram na lista, e 1 data de compra foi juntada. Vieram também 1 item da Reposição e 2 cupons.", f"numa casa cheia: só o que falta ({msg})")
            c = app.config_salva()
            i = {x["produto"]: x for x in c["lista"]}
            nomes = {x["id"]: x["nome"] for x in c["listas"]}
            check(sorted(nomes.values()) == ["Compra mensal", "Farmácia", "compra SEMANAL"] and len(nomes) == 3 and [x["nome"] for x in c["listas"] if x.get("padrao")] == ["Farmácia"], f"a lista de mesmo nome é a da casa ({c['listas']})")
            check(i["suco de UVA"].get("qtd") == 3 and i["suco de UVA"]["listas"] == ["outra"] and sorted(nomes[k] for k in i["Fralda Tuim G"]["listas"]) == ["Compra mensal", "compra SEMANAL"], f"o item que já estava fica como está ({i})")
            check(sorted(x["nome"] for x in c["reposicao"]) == ["Filtro de água", "Vela", "ração rex"] and len({x["id"] for x in c["reposicao"]}) == 3 and c["perfil"]["adultos"] == 4 and not c.get("historico"), f"a Reposição sem repetir, o perfil da casa ({c['reposicao']})")
            # o arquivo de uma versão de antes: a quantidade que já ia nele volta
            msg = await importa(pg, {"app": "EconomIA", "lista": [{"produto": "Esponja Coral", "quantidade": 4, "mais_barato": None, "precos": [], "economia": None, "compras": [], "compra_a_cada_dias": None}, {"produto": "Pão Sol", "quantidade": 1, "compras": []}]})
            i = {x["produto"]: x for x in app.config_salva()["lista"]}
            check(msg == "2 itens novos entraram na lista." and i["Esponja Coral"].get("qtd") == 4 and "qtd" not in i["Pão Sol"], f"o arquivo de antes também traz a quantidade ({msg}, {i.get('Esponja Coral')})")
            check(not pg.erros, f"sem erros na página {pg.erros}")
            await b.close()


asyncio.run(main())
asyncio.run(pouco_espaco())
asyncio.run(outra_casa())
resumo()
