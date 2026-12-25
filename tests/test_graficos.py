"""1.112.0 (o dono: «Gostei de todas as sugestões, faça todas»): os Gráficos e o Relatório do EconomIA (graficos.py): o pago
acima do menor preço, a economia de verdade, o gasto por mês e por loja (o registro novo, /data/gastos.json), a Reposição
real × planejada e o combustível do mês (/data/combustivel_mes.json, só com os Postos), com a frase de cada um; a tela
(/api/graficos), o PDF (/api/relatorio.pdf) e a ferramenta indicadores do CorrerIA. Lojas, itens e preços inventados."""
import json
import os
import re
import sys
import threading
import urllib.error
import urllib.request
import zlib

from apoio import APP, Cenario, categoria

if APP not in sys.path:
    sys.path.insert(0, APP)
import graficos as G  # noqa: E402

HOJE = "2026-12-14"


def ler_pdf(dados):
    """Os textos de um PDF feito pelo pdf.py, página por página."""
    paginas = []
    for m in re.finditer(rb"/Length (\d+) /Filter /FlateDecode >>\nstream\n", dados):
        ops = zlib.decompress(dados[m.end():m.end() + int(m.group(1))])
        paginas.append([re.sub(rb"\\(.)", rb"\1", t).decode("cp1252") for t in re.findall(rb"\(((?:\\.|[^\\)])*)\) Tj", ops)])
    return paginas


def pagos():
    return {"cafe": [["2026-10-03", 18.9, "Mercado Sol"], ["2026-11-05", 21.5, "Mercado Lua"], ["2026-12-10", 19.0, "Mercado Sol"]],
            "arroz": [["2026-12-01", 30.0, "Mercado Lua"], ["2026-11-02", 6.0, "Mercado Lua"], ["ontem", 5, ""], "x"]}


def precos():
    return {"cafe": {"nome": "Café Serra Azul", "dias": {"2026-10-01": [18.9, "Mercado Sol", 20.5], "2026-11-04": [19.5, "Mercado Sol", 21.0],
                                                     "2026-12-09": [18.5, "Mercado Estrela", 19.9]}},
            "arroz": {"nome": "Arroz Doce Lar", "dias": {"2026-11-30": [27.0, "Mercado Sol"], "2026-10-20": [6.0, "Mercado Sol"]}},
            "feijao": "quebrado"}


def gastos():
    return {"dias": {"2026-10-03": [{"loja": "Mercado Sol", "total": 210.5, "fonte": "nota"}, {"loja": "Mercado Sol", "total": 18.9, "fonte": "item"}],
                     "2026-11-05": [{"loja": "Mercado Lua", "total": 180, "fonte": "item"}],
                     "2026-12-10": [{"loja": "Mercado Sol", "total": 95.2, "fonte": "nota"}],
                     "2026-09-10": [{"loja": "Solaris", "total": 50, "fonte": "item"}], "2026-08-10": [{"loja": "Mercado Estrela", "total": 150, "fonte": "item"}],
                     "2026-07-01": [{"loja": "", "total": 20, "fonte": "item"}, "x", {"loja": "A", "total": "nada"}],
                     "2025-01-01": [{"loja": "Velho", "total": 9}], "nao-e-data": []}}


def comb():
    return {"cidade": "Exemplópolis", "meses": {"2026-09": {"gasolina": [6.05, 10], "etanol": [4.10, 8]},
                                                "2026-12": {"gasolina": [6.29, 12], "etanol": [4.30, 9]}}}


REP = [{"nome": "Café", "cada": 30, "unidade": "dia"}, {"nome": "Sabão", "cada": 1, "unidade": "mes"},
       {"nome": "Detergente", "cada": 2, "unidade": "semana"}, {"nome": "Vela", "cada": 30, "unidade": "dia"}]
COMPRAS = {"cafe": ["2026-10-01", "2026-10-20", "2026-11-08"], "sabao em po": ["2026-08-01", "2026-09-30", "2026-11-29"],
           "detergente": ["2026-11-01", "2026-11-15", "2026-11-28"], "vela": ["2026-11-01"]}


def tudo(**kw):
    a = dict(pagos=pagos(), precos_dia=precos(), gastos=gastos(), rep_itens=REP, compras=COMPRAS, hoje=HOJE, comb=comb(),
             lista=[{"produto": "Café Serra Azul", "loja": "Mercado Sol", "preco": 18.5}, {"produto": "Vela Flor"}], hora_de_repor=2, para_repor=3)
    a.update(kw)
    return G.dados(**a)


class Contas(Cenario):
    def test_meses_e_numeros(self):
        self.assertEqual(G.meses_ate("2026-01-15", 3), ["2025-11", "2025-12", "2026-01"])
        self.assertEqual((G.rot_mes("2026-03"), G.nome_mes("2026-03")), ("mar", "março"))
        self.assertEqual((G.brl(1234.5), G.brl(-3, 0), G.compacto(2500), G.compacto(3000), G.compacto(-12)), ("R$\u00a01.234,50", "−R$\u00a03", "2,5 mil", "3 mil", "−12"))
        self.assertEqual((G.curto(3.5), G.curto(180), G.curto(1500), G.curto(-0.5)), ("3,50", "180", "1,5 mil", "−0,50"))
        self.assertEqual((G.num("x"), G.num(float("nan")), G.num("2")), (None, None, 2.0))
        self.assertEqual(G.passo(0), 1)
        self.assertEqual(G._juntar(["A"]), "A")
        self.assertEqual(G.calc_rgb("#zzzzzz"), (0, 0, 0))

    def test_gasto_por_mes_e_por_loja(self):
        g = G.gasto(gastos(), HOJE)
        ms = {x["mes"]: x for x in g["meses"]}
        self.assertEqual(ms["2026-10"]["total"], 210.5, "a nota do dia vale pelo todo: o item da mesma loja não soma de novo")
        self.assertEqual(g["lojas"], ["Mercado Sol", "Mercado Lua", "Mercado Estrela"], "as 3 que mais gastaram")
        self.assertEqual((ms["2026-09"]["outras"], ms["2026-07"]["outras"]), (50, 20), "o resto e a compra sem loja, em Outras")
        self.assertNotIn("2025-01", ms, "só os 12 meses")
        self.assertEqual((g["dias"], g["atual"], g["media"], g["pct"], g["sinal"]), (6, 95.2, 136.83, 32, "ruim"))
        self.assertEqual(G.texto_gasto(g), "Em novembro, R$\u00a0180: 32% acima da média dos meses antes. Neste mês, R$\u00a095 até agora")
        menos = gastos()
        menos["dias"]["2026-11-05"][0]["total"] = 100
        g = G.gasto(menos, HOJE)
        self.assertEqual((g["pct"], g["sinal"]), (-27, "bom"))
        igual = {"dias": {"2026-10-05": [{"loja": "A", "total": 100}], "2026-11-05": [{"loja": "A", "total": 100}]}}
        g = G.gasto(igual, HOJE)
        self.assertEqual((g["pct"], g["sinal"], G.texto_gasto(g)), (0, "neutro", "Em novembro, R$\u00a0100: na média dos meses antes"))
        g = G.gasto({"dias": {"2026-12-01": [{"loja": "A", "total": 40}]}}, HOJE)
        self.assertEqual((g["sinal"], G.texto_gasto(g)), ("neutro", "Neste mês, R$\u00a040 até agora"))
        self.assertEqual(G.texto_gasto(G.gasto({}, HOJE)), "Nenhum gasto anotado neste mês")

    def test_o_pago_contra_o_preco_das_lojas(self):
        cs = G.comparacoes(pagos(), precos())
        self.assertEqual([(c["data"], c["menor"], c["media"]) for c in cs],
                         [("2026-10-03", 18.9, 20.5), ("2026-11-05", 19.5, 21.0), ("2026-12-01", 27.0, None), ("2026-12-10", 18.5, 19.9)],
                         "o arroz de 02/11: o preço das lojas é de 13 dias antes")
        sem = G.comparacoes({"cafe": [["2026-12-20", 18.0, ""]]}, {"cafe": {"dias": {"2026-12-01": [18.5, "A"]}}})
        self.assertEqual(sem, [], "o preço das lojas de mais de 7 dias antes não vale")
        outro = G.comparacoes({"cafe": [["2026-12-02", 37.0, ""]]}, {"cafe": {"dias": {"2026-12-01": [18.5, "A"]}}})
        self.assertEqual(outro, [], "o dobro: outro tamanho, ou duas unidades")
        self.assertEqual(G.comparacoes({"cafe": "x"}, {"cafe": {"dias": {"2026-12-01": [18.5]}}}), [])
        self.assertEqual(G.comparacoes({"cafe": [["2026-12-02", 18.0]]}, {"cafe": {"dias": {"2026-12-01": [18.5, "A", 18.0]}}})[0]["media"], None,
                         "a média abaixo do menor não vale")

    def test_pago_acima_do_menor(self):
        p = G.pago_acima(G.comparacoes(pagos(), precos()), HOJE)
        self.assertEqual((p["n"], p["no_menor"], p["acima"], p["pct"], p["sinal"]), (4, 1, 5.5, 25, "ruim"))
        self.assertEqual(G.texto_pago(p), "Nos últimos 3 meses, 1 de 4 compras saíram no menor preço achado; nas outras, você pagou R$\u00a05,50 a mais (mais em Arroz Doce Lar e Café Serra Azul)")
        bom = [{"data": "2026-12-0%d" % k, "mes": "2026-12", "item": "Café", "pago": 10.0, "menor": 10.0, "media": None} for k in range(1, 4)]
        p = G.pago_acima(bom + [dict(bom[0], pago=10.5)], HOJE)
        self.assertEqual((p["sinal"], G.texto_pago(p)), ("bom", "Nos últimos 3 meses, 3 de 4 compras saíram no menor preço achado; nas outras, você pagou R$\u00a00,50 a mais"))
        p = G.pago_acima(bom[:1], HOJE)
        self.assertEqual((p["sinal"], G.texto_pago(p)), ("neutro", "Nos últimos 3 meses, 1 de 1 compra saiu no menor preço achado"))
        p = G.pago_acima(bom[:2] + [dict(bom[0], pago=12.0), dict(bom[0], pago=12.0, item="Arroz")], HOJE)
        self.assertEqual(p["sinal"], "neutro", "metade no menor")
        self.assertEqual(G.texto_pago(G.pago_acima([], HOJE)), "Nenhuma compra com o preço pago nos últimos 3 meses")

    def test_economia_de_verdade(self):
        e = G.economia(G.comparacoes(pagos(), precos()), HOJE)
        self.assertEqual((e["n"], e["n90"], e["v90"], e["total"], e["sinal"]), (3, 3, 2.0, 2.0, "bom"))
        self.assertEqual(G.texto_economia(e), "Nos últimos 3 meses, você economizou R$\u00a02,00 comprando abaixo da média das lojas")
        velho = [{"data": "2026-01-10", "mes": "2026-01", "item": "Café", "pago": 9.0, "menor": 9.0, "media": 12.0}]
        e = G.economia(G.comparacoes(pagos(), precos()) + velho, HOJE)
        self.assertEqual(G.texto_economia(e), "Nos últimos 3 meses, você economizou R$\u00a02,00 comprando abaixo da média das lojas; em 12 meses, R$\u00a05,00")
        caro = [{"data": "2026-12-0%d" % k, "mes": "2026-12", "item": "Café", "pago": 12.0, "menor": 10.0, "media": 11.0} for k in (1, 2)]
        e = G.economia(caro, HOJE)
        self.assertEqual((e["sinal"], G.texto_economia(e)), ("ruim", "Nos últimos 3 meses, você pagou R$\u00a02,00 acima da média das lojas: compare antes de comprar"))
        self.assertEqual(G.texto_economia(G.economia([], HOJE)), "Nenhuma compra com o preço pago e a média das lojas nos últimos 3 meses")
        self.assertEqual(G.economia([dict(caro[0], pago=11.0), dict(caro[1], pago=11.0)], HOJE)["sinal"], "neutro")

    def test_reposicao_real_e_planejada(self):
        r = G.reposicao(REP, COMPRAS)
        self.assertEqual([(x["nome"], x["real"], x["plano"], x["estado"]) for x in r["itens"]],
                         [("Café", 19, 30, "antes"), ("Sabão", 60, 30, "depois"), ("Detergente", 14, 14, "ok")],
                         "«Sabão» é o único que contém o nome; a Vela tem uma compra só")
        self.assertEqual((r["sinal"], G.texto_reposicao(r)), ("ruim", "Café acaba antes do previsto: diminua o intervalo na Reposição"))
        r = G.reposicao(REP[1:], COMPRAS)
        self.assertEqual((r["sinal"], G.texto_reposicao(r)), ("neutro", "Sabão dura mais que o previsto: aumente o intervalo na Reposição"))
        r = G.reposicao(REP[2:], COMPRAS)
        self.assertEqual((r["sinal"], G.texto_reposicao(r)), ("bom", "As compras batem com a Reposição"))
        r = G.reposicao(REP, {})
        self.assertEqual((r["sinal"], G.texto_reposicao(r)), ("neutro", ""))
        self.assertEqual(G.reposicao([{"nome": "Sab"}], {"sabao": ["2026-01-01", "2026-02-01"], "sabonete": ["2026-01-01", "2026-02-01"]})["n"], 0,
                         "dois parecidos: nenhum")
        cinco = [{"nome": f"Item {k}", "cada": 30, "unidade": "dia"} for k in range(5)]
        r = G.reposicao(cinco, {f"item {k}": ["2026-11-01", "2026-11-05"] for k in range(5)})
        self.assertEqual(G.texto_reposicao(r), "Item 0, Item 1 e Item 2 e mais 2 acabam antes do previsto: diminua o intervalo na Reposição")

    def test_combustivel_do_mes(self):
        c = G.combustivel(comb(), HOJE)
        self.assertEqual((c["n"], c["pct"], c["ref"], c["sinal"], c["razao"]), (2, 4.0, "2026-09", "ruim", 0.68))
        self.assertEqual(G.texto_combustivel(c), "A gasolina está R$\u00a06,29, 4% mais cara que em setembro. O etanol custa 68% dela: abasteça com etanol")
        s = comb()
        s["meses"]["2026-12"] = {"gasolina": [6.0, 3], "etanol": [4.6, 2]}
        c = G.combustivel(s, HOJE)
        self.assertEqual((c["sinal"], G.texto_combustivel(c)), ("neutro", "A gasolina está R$\u00a06,00, quase o mesmo de setembro. O etanol custa 77% dela: abasteça com gasolina"))
        s["meses"]["2026-12"] = {"gasolina": [5.5, 3]}
        c = G.combustivel(s, HOJE)
        self.assertEqual((c["sinal"], G.texto_combustivel(c)), ("bom", "A gasolina está R$\u00a05,50, 9,1% mais barata que em setembro"))
        c = G.combustivel({"meses": {"2026-12": {"gasolina": [6.1, 3]}}}, HOJE)
        self.assertEqual((c["pct"], G.texto_combustivel(c)), (None, "A gasolina está R$\u00a06,10"))
        self.assertEqual(G.texto_combustivel(G.combustivel({}, HOJE)), "")


class Desenhos(Cenario):
    def test_os_blocos_na_ordem_com_a_frase(self):
        d = tudo()
        self.assertEqual([b["id"] for b in d["blocos"]], ["pago_acima", "economia", "gasto", "reposicao", "combustivel"])
        self.assertTrue(all(b["texto"] and not b["vazio"] and b["desenho"] for b in d["blocos"]))
        # 1.144.0 (a revisão final): o Para repor com o nome e a conta do Agora, e cada número com o ícone do gráfico dele
        self.assertEqual([(n, ic, sub) for n, _, _, ic, sub in d["resumo"]], [("Gasto no mês", "seta", ""), ("Pago a mais", "cesta", "em 3 meses"), ("Economia", "porco", "em 3 meses"),
                                                                            ("Para repor", "repor", ""), ("Gasolina", "bomba", "")])
        self.assertEqual(d["resumo"][3][1], "3 itens")
        self.assertEqual(G.dados({}, {}, {}, [], {}, HOJE, hora_de_repor=4, para_repor=1)["resumo"][3][1], "1 item")
        sem = tudo(comb=None)
        self.assertNotIn("combustivel", [b["id"] for b in sem["blocos"]], "Postos desligados: o gráfico some")
        self.assertNotIn("Gasolina", [x[0] for x in sem["resumo"]])

    def test_sem_historico(self):
        d = G.dados({}, {}, {}, [], {}, HOJE, comb={})
        self.assertEqual([b["vazio"] for b in d["blocos"]], [
            "O gráfico aparece com 2 compras com o preço pago.",
            "O gráfico aparece com 2 compras com o preço pago e o preço de mais de uma loja no dia.",
            "O gráfico aparece com 2 dias de compras com o preço pago.",
            "O gráfico aparece com 2 compras de um item da Reposição.",
            "O gráfico aparece com 2 meses de preços da ANP."], "1.152.0: só o que falta, sem o «Ainda juntando dados»")
        self.assertTrue(all(not b["texto"] for b in d["blocos"]))
        t = G.para_tela(d)
        self.assertEqual({b["svg"] for b in t["blocos"]}, {""}, "nada de gráfico vazio ou falso")
        self.assertEqual([x["valor"] for x in t["resumo"]], ["R$\u00a00", "—", "—", "0 itens"])

    def test_o_svg(self):
        d = tudo(gastos={"dias": {"2026-11-01": [{"loja": "<b>Loja & Cia", "total": 10}], "2026-12-01": [{"loja": "<b>Loja & Cia", "total": 12}]}})
        t = G.para_tela(d)
        sv = {b["id"]: b["svg"] for b in t["blocos"]}
        self.assertTrue(all(s.startswith('<svg class="graf" viewBox="0 0 360 ') for s in sv.values()))
        self.assertRegex(sv["combustivel"], r'<polyline [^>]*stroke="var\(--accent-text\)"', "a linha fina na cor da letra (a cheia some no branco)")
        self.assertIn('fill="var(--accent)"', sv["reposicao"], "a barra na cheia")
        self.assertIn('fill="var(--deal)"', sv["reposicao"], "o que acaba antes, em vermelho")
        g = [b for b in t["blocos"] if b["id"] == "gasto"][0]
        self.assertEqual(g["legenda"], [["l0", "<b>Loja & Cia"]] if isinstance(g["legenda"][0], list) else [("l0", "<b>Loja & Cia")])
        self.assertNotIn("<b>Loja", sv["gasto"])
        self.assertEqual(t["itens"][0], {"produto": "Café Serra Azul", "loja": "Mercado Sol", "preco": 18.5})
        self.assertLess(len(json.dumps(t)), 20000)
        f = G.barras(["a", "b"], [[(2, "bom")], [(-1, "ruim")]], topo=["2", "−1"])["formas"]
        pos, neg = [x for x in f if x[0] == "ret"]
        self.assertAlmostEqual(neg[2], pos[2] + pos[4], 3, "o negativo desce do zero, onde o positivo começa")
        self.assertGreater([x for x in f if x[0] == "txt" and x[3] == "−1"][0][2], neg[2] + neg[4], "o número embaixo da barra que desce")

    def test_na_largura_do_cartao_com_a_letra_de_12(self):
        """1.144.0 (a revisão final: a letra saía com 9 e 10 px no celular e com 17 no computador): a página pede na largura do
        cartão, e a letra é sempre de 12 px; o que não cabe lado a lado é pulado, menos o mês de agora."""
        d = tudo()
        letras = lambda t: {x for b in t["blocos"] for x in re.findall(r'font-size="([\d.]+)"', b["svg"])}  # noqa: E731
        for larg, w in (("320", 320), ("889.6", 890), (None, 360), ("", 360), ("abc", 360), ("nan", 360), ("5", 200), ("99999", 2400)):
            t = G.para_tela(d, larg)
            self.assertTrue(all(b["svg"].startswith(f'<svg class="graf" viewBox="0 0 {w} ') for b in t["blocos"]), larg)
            self.assertEqual(letras(t), {"12"}, larg)
            self.assertFalse(any("svg_cheia" in b for b in t["blocos"]), "sem o cheia, só um desenho")
        t = G.para_tela(d, "409", "874")
        self.assertTrue(all(' 0 409 ' in b["svg"] and ' 0 874 ' in b["svg_cheia"] for b in t["blocos"]), "o do que sobra sozinho, na largura toda")
        meses, vs = list(G.MESES_CURTOS), (1350, 1820, 990, 2140, 1760, 1240, 1980, 2310, 1450, 1120, 2650, 1430)

        def caixas(g, tam):
            return [(x - m, x + m, y - tam * 0.7, y, t) for x, y, t, m in ((f[1], f[2], f[3], G.pdf.largura(f[3], tam, True) / 2) for f in g["formas"] if f[0] == "txt" and f[6] == "centro")]
        for w, todos in ((250, False), (320, False), (890, True)):
            g = G.barras(meses, [[(v, "l0")] for v in vs], topo=[G.curto(v) for v in vs], destaque=11, larg=w, letra=12)
            cs = caixas(g, 12)
            for i, a in enumerate(cs):
                for b in cs[i + 1:]:
                    self.assertFalse(a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3], f"{w}: {a} e {b}")
            ts = [c[4] for c in cs]
            self.assertTrue("dez" in ts and "1,4 mil" in ts and "2,6 mil" in ts, f"{w}: o mês de agora e o maior ({ts})")
            self.assertEqual(all(m in ts for m in meses), todos, f"{w}: {ts}")
            eixo = [f for f in g["formas"] if f[0] == "txt" and f[6] == "direita"]
            self.assertTrue(all(f[1] - G.pdf.largura(f[3], 12) >= 0 for f in eixo), f"{w}: a margem é a do número mais largo ({[f[3] for f in eixo]})")
        # a barra que desce até o fim da escala: o número em cima do zero, e não em cima do mês
        g = G.barras(["nov", "dez"], [[(-10, "ruim")], [(3, "bom")]], topo=["−10", "3,00"], larg=320, letra=12)
        zero = [f[2] for f in g["formas"] if f[0] == "ret"][0]
        self.assertAlmostEqual([f[2] for f in g["formas"] if f[0] == "txt" and f[3] == "−10" and f[6] == "centro"][0], zero - 4, 3)
        g = G.pares([{"nome": "Filtro da geladeira da cozinha nova", "real": 180, "plano": 182, "estado": "ok"}, {"nome": "Café", "real": 19, "plano": 30, "estado": "antes"}], 250, 12)
        nome, barra = [f for f in g["formas"] if f[0] == "txt"][0], [f for f in g["formas"] if f[0] == "ret"][0]
        self.assertTrue(nome[3].endswith("…") and G.pdf.largura(nome[3], 12) < barra[1], f"o nome comprido para antes da barra ({nome[3]})")
        self.assertGreater(barra[3], 40, "a barra ainda aparece no celular estreito")
        self.assertTrue(all(b["svg"] == "" and b["svg_cheia"] == "" for b in G.para_tela(G.dados({}, {}, {}, [], {}, HOJE, comb={}), 320, 700)["blocos"]))

    def test_o_numero_ao_lado_e_o_da_linha(self):
        """1.144.0 (a revisão final): com o maior valor em 7, as linhas eram 0, 2,5, 5 e 7,5 e os números ao lado, 0, 2, 5 e 8."""
        self.assertEqual([G.no_eixo(v) for v in (0, 2.5, 7.5, 250, 1000, 2500, -0.5, 1250)], ["0", "2,5", "7,5", "250", "1 mil", "2,5 mil", "−0,5", "1,25 mil"])

        def eixo(g):
            fs = g["formas"]
            ys = [f[2] for f in fs if f[0] == "lin"]
            ts = [f[3] for f in fs if f[0] == "txt" and f[6] == "direita"]
            self.assertEqual(len(ys), len(ts))
            valor = lambda t: float(t.replace(" mil", "").replace(".", "").replace(",", ".").replace("−", "-")) * (1000 if "mil" in t else 1)  # noqa: E731
            vs = [valor(t) for t in ts]
            for y, v in zip(ys, vs):  # o lugar da linha, de volta ao valor
                self.assertAlmostEqual(vs[0] + (vs[-1] - vs[0]) * (ys[0] - y) / (ys[0] - ys[-1]), v, 6, f"{ts}")
            self.assertEqual(len(set(ts)), len(ts), f"nenhum número repetido ({ts})")
            return ts
        self.assertEqual(eixo(G.barras(["a"], [[(7, "bom")]])), ["0", "2,5", "5", "7,5"])
        self.assertEqual(eixo(G.barras(["a"], [[(1, "bom")]])), ["0", "0,5", "1"])
        for v in (0.4, 1.3, 2, 3.7, 6, 12, 74, 230, 700, 999, 1500, 7100, 23000, 130000):
            eixo(G.barras(["a", "b"], [[(v, "bom")], [(-v / 3, "ruim")]]))
            eixo(G.linhas(["a", "b"], [([6.0, 6.0 + v / 100], "a")]))

    def test_o_pdf(self):
        d = tudo()
        b = G.gerar_pdf(d, cor="#B99BFF", tinta="#6D3FD6", itens=True, quando="14/12/2026")
        self.assertTrue(b.startswith(b"%PDF-1.4") and b.rstrip().endswith(b"%%EOF"))
        pgs = ler_pdf(b)
        texto = [t for p in pgs for t in p]
        for t in ("Relatório", "2 itens na lista · 14/12/2026", "Pago acima do menor preço", "Economia de verdade", "Gasto por mês e por loja",
                  "Reposição: real × planejada", "Combustível", "Atenção", "Bom", "Itens", "Café Serra Azul", "sem preço", "Correr", " Code"):
            self.assertIn(t, texto)
        self.assertGreater(len(pgs), 1)
        self.assertIn(f"página 1 de {len(pgs)}", pgs[0])
        # 1.144.0 (a revisão final, nos 8 apps): da segunda folha em diante, de que relatório é
        self.assertEqual([p.count("Relatório · EconomIA") for p in pgs], [0] + [1] * (len(pgs) - 1))
        self.assertIn("R$ 6,29", texto, "numa linha só, o espaço comum")
        self.assertTrue({"Pago a mais", "Economia", "em 3 meses", "Para repor"} <= set(pgs[0]), "o nome de cada número inteiro, sem as reticências")
        quadros, era, linhas, era_l = [], G.pdf.Documento.icone_quadro, [], G.pdf.Documento.linha
        G.pdf.Documento.icone_quadro = lambda doc, x, y, lado, svg, cor, fundo: (quadros.append((svg, cor)), era(doc, x, y, lado, svg, cor, fundo))
        G.pdf.Documento.linha = lambda doc, x1, y1, x2, y2, *a: (linhas.append((x1, x2)), era_l(doc, x1, y1, x2, y2, *a))
        try:
            G.gerar_pdf(d, cor="#B99BFF", tinta="#6D3FD6")
        finally:
            G.pdf.Documento.icone_quadro, G.pdf.Documento.linha = era, era_l
        self.assertEqual([q[0] for q in quadros[:5]], [G.ICONES[k] for k in ("seta", "cesta", "porco", "repor", "bomba")], "1.144.0: cada número com o ícone")
        self.assertEqual(quadros[1][1], G.pdf.cor_rgb(G.PDF_COR["ruim"]), "o ruim em vermelho")
        self.assertEqual({q[1] for q in quadros[5:]} | {quadros[0][1]}, {G.pdf.cor_rgb("#6D3FD6")}, "o ícone na cor da letra")
        # a folha A4 tem 595 de largura e 36 de margem: o eixo dos gráficos chega perto da margem da direita (parava em 396)
        eixos = [x2 for x1, x2 in linhas if 36 < x1 < 90 and x2 - x1 > 200]
        self.assertTrue(len(eixos) >= 12 and min(eixos) > 540, f"os gráficos na largura da folha ({sorted(set(eixos))})")
        sem = [t for p in ler_pdf(G.gerar_pdf(d)) for t in p]
        self.assertNotIn("Itens", sem, "sem o Mostrar itens: o cabeçalho, os números e os gráficos")
        vazio = [t for p in ler_pdf(G.gerar_pdf(G.dados({}, {}, {}, [], {}, HOJE), itens=True)) for t in p]
        self.assertIn("0 itens na lista", vazio)
        self.assertIn("O gráfico aparece com 2 compras com o preço pago.", vazio)
        self.assertFalse([t for t in vazio if "juntando" in t])
        self.assertEqual(G.nome_arquivo(d), "economia-relatorio-2026-12-14.pdf")
        muitos = tudo(lista=[{"produto": f"Item {k}", "loja": "Mercado Sol", "preco": k + 1} for k in range(90)])
        self.assertGreater(len(ler_pdf(G.gerar_pdf(muitos, itens=True))), len(pgs), "a lista longa continua na página seguinte")


class Indicadores(Cenario):
    def test_o_formato_do_correria(self):
        d = tudo()
        r = G.indicadores(d)
        self.assertEqual((r["app"], r["em"]), ("economia", HOJE))
        self.assertEqual([i["id"] for i in r["itens"]], ["gasto_mes", "pago_acima", "economia", "repor_antes", "hora_de_repor", "gasolina"])
        self.assertTrue(all(i["sinal"] in ("bom", "ruim", "neutro") and i["detalhe"] for i in r["itens"]))
        self.assertEqual(r["mensal"][-1], {"mes": "2026-12", "gasto_mes": 95.2, "pago_acima": 3.5, "economia": 0.9, "gasolina": 6.29})
        self.assertNotIn("graficos", r)
        g = G.indicadores(d, True)["graficos"]
        self.assertEqual([x["id"] for x in g], ["pago_acima", "economia", "gasto", "reposicao", "combustivel"])
        self.assertTrue(all(len(x["serie"]) <= 24 for x in g))
        self.assertLess(len(json.dumps(G.indicadores(d, True), ensure_ascii=False)), 6000)
        sem = G.indicadores(tudo(comb=None), True)
        self.assertNotIn("gasolina", [i["id"] for i in sem["itens"]])
        self.assertNotIn("combustivel", [x["id"] for x in sem["graficos"]])
        vazio = G.indicadores(G.dados({}, {}, {}, [], {}, HOJE))
        self.assertEqual((vazio["mensal"], vazio["itens"][3]["sinal"]), ([], "neutro"))


class GastoPorTipo(Cenario):
    """1.115.0: o gasto de cada mês por tipo de loja, para o Orçamento × realizado do CorrerIA (o `mensal` do indicadores)."""

    def test_o_gasto_de_cada_tipo(self):
        tipo = {"Mercado Sol": "mercado", "Mercado Lua": "mercado", "Solaris": "farmacia", "Mercado Estrela": "outro"}.get
        ms = {x["mes"]: x for x in G.gasto(gastos(), HOJE, tipo)["meses"]}
        self.assertEqual(ms["2026-10"]["tipos"], {"mercado": 210.5}, "a nota vale pelo todo, como no total")
        self.assertEqual((ms["2026-09"]["tipos"], ms["2026-11"]["tipos"]), ({"farmacia": 50}, {"mercado": 180}))
        self.assertEqual((ms["2026-08"]["tipos"], ms["2026-07"]["tipos"]), ({}, {}), "a loja de outro tipo e a sem loja: só no total")
        self.assertEqual(G.gasto(gastos(), HOJE)["meses"][-3]["tipos"], {}, "sem a função, nenhum tipo")
        r = G.indicadores(tudo(tipo_da_loja=tipo))
        m = {x["mes"]: x for x in r["mensal"]}
        self.assertEqual(m["2026-12"], {"mes": "2026-12", "gasto_mes": 95.2, "mercado": 95.2, "pago_acima": 3.5, "economia": 0.9, "gasolina": 6.29})
        self.assertEqual(m["2026-09"]["farmacia"], 50)
        self.assertNotIn("mercado", m["2026-09"], "o tipo sem gasto no mês fica de fora, como os outros ids")
        self.assertNotIn("mercado", G.indicadores(tudo())["mensal"][-1])
        self.assertEqual([i["id"] for i in r["itens"]], ["gasto_mes", "pago_acima", "economia", "repor_antes", "hora_de_repor", "gasolina"],
                         "os itens não mudam: o mercado e a farmácia só no mensal")


class Servidor(Cenario):
    def test_o_tipo_da_loja(self):
        S = self.S
        self.config(categorias=["mercados", "farmacias", "petshops", "online"], raio_km=5)
        self.ofertas({"categorias": [categoria("mercados", [("m-lume", "Lume", 1.0)]), categoria("farmacias", [("f-aurora", "Aurora", 1.2)]),
                                     categoria("petshops", [("p-bicho", "Bicho Feliz", 2.0)]),
                                     categoria("online", [("o-regiao", "Empório da Carla", None, {"regional": True}),
                                                          ("o-ml", "Mercado Livre", None)])]})
        tipo = S.tipo_da_loja(S.ler_config())
        casos = {"Lume": "mercado", "Supermercado Lume Ltda": "mercado", "AURORA": "farmacia", "Bicho Feliz": "petshop",
                 "Empório da Carla": "mercado", "Mercado Livre": None, "Drogaria Beto": "farmacia", "Pet do Davi": "petshop",
                 "Atacadão Coral": "mercado", "Mercado": "mercado", "Posto Sol": None, "": None, None: None}
        self.assertEqual({k: tipo(k) for k in casos}, casos)
        self.assertEqual(S.tipo_da_loja({}, {})("Farmácia Ana"), "farmacia", "sem lojas conhecidas, pelas palavras do nome")

    def test_o_gasto_por_tipo_no_indicadores(self):
        S = self.S
        hoje = S.hoje_br()
        self.config(lista=[{"produto": "Café Serra Azul"}], correria=True)
        self.ofertas({"categorias": [categoria("mercados", [("m-lume", "Lume", 1.0)]), categoria("farmacias", [("f-aurora", "Aurora", 1.2)])]})
        for loja, v in (("Lume", 120.4), ("Aurora", 35.5), ("Pet do Davi", 80), ("Posto Sol", 200)):
            S.gasto_registrar(hoje, loja, v, "nota")
        r = json.loads(S.usar_ferramenta("indicadores", {}, "CorrerIA"))
        self.assertEqual({k: v for k, v in r["mensal"][-1].items() if k in ("gasto_mes", "mercado", "farmacia", "petshop")},
                         {"gasto_mes": 435.9, "mercado": 120.4, "farmacia": 35.5, "petshop": 80})

    def test_o_registro_de_gastos(self):
        S = self.S
        hoje = S.hoje_br()
        S.gasto_registrar(hoje, " Mercado  Sol ", 120.456, "nota")
        S.gasto_registrar(hoje, "Mercado Sol", 120.46, "nota")  # a mesma nota lida de novo
        S.gasto_registrar(hoje, "Mercado Sol", 9.9, "item", "Café Serra Azul")
        S.gasto_registrar(hoje, "Mercado Sol", 8.9, "item", "Café Serra Azul")  # o mesmo item no mesmo dia: o último preço
        S.gasto_registrar("2020-01-01", "Velho", 10, "item", "Arroz")  # de mais de 400 dias: sai
        S.gasto_registrar("ontem", "A", 10, "item")
        S.gasto_registrar(hoje, "A", 0, "item")
        g = S.ler_json(S.GASTOS)
        self.assertEqual(g, {"versao": 1, "dias": {hoje: [{"loja": "Mercado Sol", "total": 120.46, "fonte": "nota"},
                                                          {"loja": "Mercado Sol", "total": 8.9, "fonte": "item", "produto": "Café Serra Azul"}]}})
        if os.name != "nt":
            self.assertEqual(os.stat(S.GASTOS).st_mode & 0o777, 0o600, "só para quem mora")
        os.remove(S.GASTOS)
        os.mkdir(S.GASTOS)  # não dá para gravar: o erro vai para o registro, e o pedido segue
        S.gasto_registrar(hoje, "A", 5, "item")
        self.assertTrue(any(m.startswith("gastos: ") for m in self.log))

    def test_sem_o_registro_comeca_dos_precos_pagos(self):
        S = self.S
        hoje = S.hoje_br()
        S.gravar_json(S.PAGOS, {"cafe": [[hoje, 9.9, "Mercado Sol"], ["2020-01-01", 5, "Velho"], "x"], "arroz": "x"})
        self.assertEqual(S.gastos_ler(), {"versao": 1, "dias": {hoje: [{"loja": "Mercado Sol", "total": 9.9, "fonte": "item", "produto": "cafe"}]}})
        S.gravar_json(S.PAGOS, [])
        self.assertEqual(S.gastos_ler(), {"versao": 1, "dias": {}})

    def test_a_nota_e_o_comprei_entram_no_gasto(self):
        S = self.S
        hoje = S.hoje_br()
        self.config(lista=[{"produto": "Café Serra Azul"}], correria=True)
        S.usar_ferramenta("comprei", {"produto": "Café Serra Azul", "preco_pago": 12.5, "loja": "Mercado Lua"}, "CorrerIA")
        self.assertEqual(S.ler_json(S.GASTOS)["dias"][hoje], [{"loja": "Mercado Lua", "total": 12.5, "fonte": "item", "produto": "Café Serra Azul"}])
        self.ha.responde_ia("nota ou o cupom fiscal", {"loja": "Mercado Lua", "data": hoje, "total": 48.3, "itens": [{"produto": "Café Serra Azul", "preco": 12.5}]})
        t = S.ler_nota_correria([(b"\xff\xd8\xff", "image/jpeg")])
        self.assertIn("O total entrou no gasto do EconomIA (Mais › Gráficos); os itens, não.", t)
        self.assertIn({"loja": "Mercado Lua", "total": 48.3, "fonte": "nota"}, S.ler_json(S.GASTOS)["dias"][hoje])
        d = G.gasto(S.gastos_ler(), hoje)
        self.assertEqual(d["meses"][-1]["total"], 48.3, "a nota vale pelo todo do dia na loja")

    def test_o_combustivel_do_mes(self):
        S = self.S
        linhas = [{"produto": "gasolina", "data": "2026-11-28", "preco": 6.0}, {"produto": "gasolina", "data": "2026-12-02", "preco": 6.2},
                  {"produto": "gasolina", "data": "2026-12-03", "preco": 6.4}, {"produto": "etanol", "data": "2026-12-03", "preco": 4.3},
                  {"produto": "diesel", "data": "2026-12-03", "preco": 5.9}, {"produto": "gasolina", "data": "x", "preco": 1}]
        S.comb_mes_registrar("Exemplópolis", "SC", linhas)
        s = S.ler_json(S.COMB_MES)
        self.assertEqual(s, {"versao": 1, "cidade": "Exemplópolis", "uf": "SC",
                             "meses": {"2026-11": {"gasolina": [6.0, 1]}, "2026-12": {"gasolina": [6.3, 2], "etanol": [4.3, 1]}}})
        S.comb_mes_registrar("Exemplópolis", "SC", [{"produto": "gasolina", "data": "2026-12-20", "preco": 7.0}])
        self.assertEqual(S.ler_json(S.COMB_MES)["meses"]["2026-12"]["gasolina"], [6.3, 2], "fica a leitura com mais postos")
        S.comb_mes_registrar("Exemplópolis", "SC", [{"produto": "gasolina", "data": "2026-11-20", "preco": 6.1}])
        self.assertEqual(S.ler_json(S.COMB_MES)["meses"]["2026-11"]["gasolina"], [6.1, 1], "a mesma quantidade: a mais nova")
        S.comb_mes_registrar("Outra", "SC", [{"produto": "etanol", "data": "2026-12-01", "preco": 4.0}])
        self.assertEqual(S.ler_json(S.COMB_MES)["meses"], {"2026-12": {"etanol": [4.0, 1]}}, "outra cidade começa de novo")
        S.comb_mes_registrar("Outra", "SC", [])
        S.comb_mes_registrar("Outra", "SC", None)
        muitos = [{"produto": "gasolina", "data": f"{2020 + k // 12}-{k % 12 + 1:02d}-01", "preco": 5} for k in range(40)]
        S.comb_mes_registrar("Outra", "SC", muitos)
        self.assertEqual(len(S.ler_json(S.COMB_MES)["meses"]), 36)
        S.comb_mes_registrar("Outra", "SC", [{"produto": "gasolina", "data": "2026-12-01", "preco": 5, "x": object()}, 3])
        self.assertTrue(any(m.startswith("combustível do mês: ") for m in self.log))

    def test_o_historico_guarda_a_media_das_lojas(self):
        S = self.S
        itens = [{"produto": "Café Serra Azul", "mais_barato": {"preco": 10, "loja": "Mercado Sol"},
                  "precos": [{"preco": 10}, {"preco": 12}, {"preco": 30, "a_parte": "kit"}, "x"]},
                 {"produto": "Arroz Doce Lar", "mais_barato": {"preco": 7, "loja": "Mercado Sol"}, "precos": [{"preco": 7}]}]
        S._anotar_precos(itens, "2026-12-14")
        h = S.ler_json(S.PRECOS_DIA)
        self.assertEqual(h["cafe serra azul"]["dias"]["2026-12-14"], [10.0, "Mercado Sol", 11.0], "sem o kit à parte")
        self.assertEqual(h["arroz doce lar"]["dias"]["2026-12-14"], [7.0, "Mercado Sol"], "uma loja só: sem média")
        self.assertEqual(S.precos_da_tela({"lista": [{"produto": "Café Serra Azul"}]}), {})

    def test_os_dados_dos_graficos(self):
        S = self.S
        hoje = S.hoje_br()
        self.config(lista=[{"produto": "Café Serra Azul", "compras": ["2026-10-01", "2026-10-20"]}, "Vela Flor"],
                    historico=[{"produto": "Café Serra Azul", "compras": ["2026-11-08", "x"]}, "x"],
                    reposicao=[{"id": "r1", "nome": "Café Serra Azul", "cada": 30, "unidade": "dia", "desde": "2026-01-01"},
                               {"id": "r2", "nome": "Sabão Brilhex", "cada": 30, "unidade": "dia", "desde": "2026-01-01"},
                               {"id": "r3", "nome": "Vela", "cada": 30, "unidade": "dia", "desde": G._menos(hoje, 25)},
                               {"id": "r4", "nome": "Pilha", "cada": 30, "unidade": "dia", "desde": hoje}])
        S.gravar_json(S.COMB_MES, comb())
        d = S.dados_graficos(hoje=hoje)
        self.assertEqual(d["reposicao"]["itens"][0]["compras"], 3, "as compras da lista e do histórico")
        self.assertEqual(d["hora_de_repor"], 1, "o Sabão: o Café está na lista")
        self.assertEqual((d["para_repor"], d["resumo"][3][:2]), (3, ("Para repor", "3 itens")), "1.144.0: a conta do Agora: o vencido, na lista ou não, e o que vence em 7 dias")
        self.assertEqual([i["produto"] for i in d["lista"]], ["Café Serra Azul", "Vela Flor"])
        self.assertIn("combustivel", [b["id"] for b in d["blocos"]])
        self.config(lista=[], postos=False)
        self.assertNotIn("combustivel", [b["id"] for b in S.dados_graficos()["blocos"]], "Postos desligados")
        S.gravar_json(S.COMB_MES, [1])
        S.gravar_json(S.PAGOS, [1])
        S.gravar_json(S.PRECOS_DIA, [1])
        self.config(lista=[])
        self.assertEqual(S.dados_graficos()["combustivel"]["n"], 0)

    def test_a_ferramenta_indicadores(self):
        S = self.S
        self.config(lista=[{"produto": "Café Serra Azul"}], correria=True)
        self.assertIn("indicadores", [f["nome"] for f in S.FERRAMENTAS_CORRERIA])
        self.assertIn("indicadores", [f["nome"] for f in S.ferramentas_ligadas(S.ler_config())])
        r = json.loads(S.usar_ferramenta("indicadores", {}, "CorrerIA"))
        self.assertEqual([i["id"] for i in r["itens"]], ["gasto_mes", "pago_acima", "economia", "repor_antes", "hora_de_repor"])
        self.assertNotIn("graficos", r)
        self.assertIn("graficos", json.loads(S.usar_ferramenta("indicadores", {"graficos": True}, "CorrerIA")))


class Rotas(Cenario):
    def setUp(self):
        super().setUp()
        S = self.S
        self.srv = S.ThreadingHTTPServer(("127.0.0.1", 0), S.Painel)
        self.srv.daemon_threads = True
        self.porta = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        self.config(lista=[{"produto": "Café Serra Azul"}], correria=True)

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        super().tearDown()

    def pede(self, metodo, caminho, corpo=None, cab=None):
        dados = json.dumps(corpo).encode() if corpo is not None else None
        h = dict({"Content-Type": "application/json"} if dados is not None else {}, **(cab or {}))
        req = urllib.request.Request(f"http://127.0.0.1:{self.porta}{caminho}", data=dados, method=metodo, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()

    def test_a_tela_e_o_pdf(self):
        st, cab, b = self.pede("GET", "/api/graficos")
        d = json.loads(b)
        self.assertEqual((st, [x["id"] for x in d["blocos"]]), (200, ["pago_acima", "economia", "gasto", "reposicao", "combustivel"]))
        self.assertEqual(d["itens"], [{"produto": "Café Serra Azul"}])
        st, cab, b = self.pede("GET", "/api/relatorio.pdf?itens=1&cor=%23123456&tinta=%23654321")
        self.assertEqual((st, cab["Content-Type"], cab["Cache-Control"]), (200, "application/pdf", "no-store"))
        self.assertRegex(cab["Content-Disposition"], r'^attachment; filename="economia-relatorio-\d{4}-\d{2}-\d{2}\.pdf"$')
        cru = "".join(zlib.decompress(b[m.end():m.end() + int(m.group(1))]).decode("latin-1") for m in re.finditer(rb"/Length (\d+) /Filter /FlateDecode >>\nstream\n", b))
        self.assertIn("0.071 0.204 0.337 rg", cru, "a cor do app")
        self.assertIn("0.396 0.263 0.129 rg", cru, "e a da letra")
        self.assertIn("Itens", [t for p in ler_pdf(b) for t in p])
        st, cab, b = self.pede("GET", "/api/relatorio.pdf?cor=vermelho")
        self.assertEqual(st, 200)
        self.assertNotIn("Itens", [t for p in ler_pdf(b) for t in p])

    def test_o_uso_so_conta_com_os_graficos(self):
        S = self.S
        cab = {"Authorization": "Bearer " + S.correria_chave(), "X-App": "CorrerIA"}
        S.CORRERIA_USO["ultimo"] = None
        st, _, b = self.pede("POST", "/api/integracao/ferramentas", {"nome": "indicadores"}, cab=cab)
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(json.loads(b)["texto"])["app"], "economia")
        self.assertIsNone(S.CORRERIA_USO["ultimo"], "a leitura dos números não conta como uso")
        st, _, b = self.pede("POST", "/api/integracao/ferramentas", {"nome": "indicadores", "argumentos": {"graficos": True}}, cab=cab)
        self.assertEqual((st, S.CORRERIA_USO["ultimo"]["nome"]), (200, "indicadores"))
