"""Folhetos dos sites de encartes (Kimbino, Seus Folhetos, Portafolhetos, Catálogos Ofertas) com páginas salvas feitas
aqui e o OFERTAS_FOLHETOS_TESTE apontando para as lojas falsas: links e validade na página da loja, páginas do folheto,
tamanho das imagens, robots.txt e Content-Signal (ai-input=no), verificação de robô (não contorna), redirecionamento,
a IA escolhendo pelas capas, a leitura guardada até vencer, os preços casados sem IA e as lojas procuradas."""
import struct
from datetime import datetime, timedelta

from apoio import Cenario, categoria

JPG = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00" + b"\0" * 9 + b"\xff\xc0\x00\x11\x08\x09\x60\x03\x20" + b"\0" * 40  # 800 × 2400


def webp_vp8x(w, h):
    return b"RIFF" + struct.pack("<I", 30) + b"WEBPVP8X" + struct.pack("<I", 10) + b"\0" * 4 + (w - 1).to_bytes(3, "little") + (h - 1).to_bytes(3, "little")


def webp_vp8(w, h):
    return b"RIFF" + struct.pack("<I", 30) + b"WEBPVP8 " + struct.pack("<I", 10) + b"\0\0\0\x9d\x01\x2a" + struct.pack("<HH", w, h)


def webp_vp8l(w, h):
    return b"RIFF" + struct.pack("<I", 30) + b"WEBPVP8L" + struct.pack("<I", 10) + b"\x2f" + struct.pack("<I", (w - 1) | ((h - 1) << 14))


def png(w, h):
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", w, h) + b"\x08\x02\0\0\0"


class Base(Cenario):
    def setUp(self):
        super().setUp()
        h = datetime.strptime(self.S.hoje_br(), "%Y-%m-%d")
        self.br = lambda n: (h + timedelta(days=n)).strftime("%d/%m/%Y")  # noqa: E731
        self.iso = lambda n: (h + timedelta(days=n)).strftime("%Y-%m-%d")  # noqa: E731
        self.S.gravar_json(self.S.FOLHETOS, {"_cep": {"cep": "01001000", "cidade": "Exemplópolis", "uf": "SC"}})

    def kimbino(self, loja, folhetos):
        """Página da loja no Kimbino com [(id, desde, até)] e a página de cada folheto com 2 páginas."""
        b, lj = self.lojas.base, self.lojas
        partes = []
        for fid, de, ate in folhetos:
            partes.append(f'<div class="flyer"><a href="/kimbino/{loja}/ofertas-{fid}/"><img src="/x.jpg"></a><p>Válido {self.br(de)} - {self.br(ate)}</p></div>')
            lj.paginas[f"/kimbino/{loja}/ofertas-{fid}/"] = (200, f"""<html><body>
                <img src="{b}/kimbicdn.com/300x0/data/{fid}/9/1.jpg"><img src="{b}/kimbicdn.com/0x0/data/{fid}/9/1.jpg">
                <img src="{b}/kimbicdn.com/0x0/data/{fid}/9/2.jpg"><img src="{b}/kimbicdn.com/0x0/data/555/1/1.jpg"></body></html>""", "text/html")
            for n in (1, 2):
                lj.paginas[f"/kimbicdn.com/0x0/data/{fid}/9/{n}.jpg"] = (200, JPG, "image/jpeg")
        lj.paginas[f"/kimbino/{loja}/"] = (200, "<html><body><h1>Folhetos</h1>" + "".join(partes) + "</body></html>", "text/html")


class PaginasDosSites(Base):
    def test_kimbino(self):
        S, b = self.S, self.lojas.base
        a = S.AGREGADORES[0]
        self.assertEqual(S.agreg_base(a), b + "/kimbino")
        self.kimbino("solaris", [(1234567, -3, 4), (7654321, -10, -1)])
        url = b + "/kimbino/solaris/"
        fs = S.folhetos_da_pagina(a, url, self.lojas.paginas["/kimbino/solaris/"][1])
        self.assertEqual(fs, [{"url": b + "/kimbino/solaris/ofertas-1234567/", "id": "kimbino:1234567", "de": self.iso(-3), "ate": self.iso(4)},
                              {"url": b + "/kimbino/solaris/ofertas-7654321/", "id": "kimbino:7654321", "de": self.iso(-10), "ate": self.iso(-1)}])
        pg = S.paginas_folheto(a, dict(fs[0]))
        self.assertEqual(pg, [b + "/kimbicdn.com/0x0/data/1234567/9/1.jpg", b + "/kimbicdn.com/0x0/data/1234567/9/2.jpg"],
                         "a pasta que mais aparece, na versão /0x0/; a capa sugerida de outro folheto fica de fora")

    def test_seus_folhetos_e_data_no_endereco(self):
        S, b = self.S, self.lojas.base
        a = S.AGREGADORES[1]
        html = ('<a href="/seusfolhetos/solaris-ofertas/folheto-especial">Especial</a>'
                f'<a href="/seusfolhetos/solaris-ofertas/folheto-555-0">Folheto</a> <span>{self.br(-1)[:5]} a {self.br(5)}</span>')
        fs = S.folhetos_da_pagina(a, b + "/seusfolhetos/solaris-ofertas", html)
        self.assertEqual([(f["id"], f["de"], f["ate"]) for f in fs], [("seusfolhetos:seusfolhetos-solaris-ofertas-folheto-especial", None, None),
                                                                     ("seusfolhetos:555", self.iso(-1), self.iso(5))],
                         "\"dd/mm a dd/mm/aaaa\": o ano vem da data final")
        self.lojas.paginas["/seusfolhetos/solaris-ofertas/folheto-555-0"] = (200, (
            '<meta property="og:description" content="Ofertas válidas de 01/11/2026 até 09/11/2026">'
            '<img src="/public/gimg/7/8/1-800-2400.jpg"><img src="/public/gimg/7/8/2-800-2400.webp"><img src="/public/gimg/7/8/1-300-400.jpg">'
            '<img src="/public/gimg/9/1-1200-630.jpg">'), "text/html")
        f = {"url": b + "/seusfolhetos/solaris-ofertas/folheto-555-0", "id": "seusfolhetos:555", "de": None, "ate": None}
        self.assertEqual(S.paginas_folheto(a, f), [b + "/public/gimg/7/8/1-800-2400.jpg", b + "/public/gimg/7/8/2-800-2400.webp"],
                         "as páginas compridas; capa e imagem de compartilhar ficam de fora")
        self.assertEqual((f["de"], f["ate"]), ("2026-11-01", "2026-11-09"), "a validade da descrição da página")
        self.assertIs(S.paginas_folheto(a, f), f["paginas"], "lido uma vez só")
        kim = {"url": b + "/kimbino/loja/x-30-10-2026-1234567/", "id": "k:1"}
        fs = S.folhetos_da_pagina(S.AGREGADORES[0], b + "/kimbino/loja/", f'<a href="{kim["url"]}">x</a>')
        self.assertEqual(fs[0]["de"], "2026-10-30", "a data do começo pelo endereço do folheto")
        html = (f'<p>Válido de {self.br(-2)} a {self.br(3)}</p><a href="/seusfolhetos/solaris-ofertas/folheto-111-0">Semana</a>'
                f'<a href="/seusfolhetos/solaris-ofertas/folheto-222-0">Hortifrúti</a> <span>{self.br(0)} a {self.br(6)}</span>'
                '<a href="/seusfolhetos/solaris-ofertas/folheto-aniversario">Aniversário</a> <span>Confira!</span>')
        fs = S.folhetos_da_pagina(S.AGREGADORES[1], b + "/seusfolhetos/solaris-ofertas", html)
        self.assertEqual([(f["id"], f["de"], f["ate"]) for f in fs],
                         [("seusfolhetos:111", self.iso(-2), self.iso(3)), ("seusfolhetos:222", self.iso(0), self.iso(6)),
                          ("seusfolhetos:seusfolhetos-solaris-ofertas-folheto-aniversario", None, None)],
                         "a data antes do primeiro link vale para ele; o folheto sem data não pega a do vizinho")

    def test_catalogos_ofertas_e_tamanho_das_paginas(self):
        S, b, lj = self.S, self.lojas.base, self.lojas
        a = S.AGREGADORES[3]
        meses = "jan fev mar abr mai jun jul ago set out nov dez".split()
        h0, h1 = datetime.strptime(self.iso(-2), "%Y-%m-%d"), datetime.strptime(self.iso(6), "%Y-%m-%d")
        periodo = f"{h0.day} {meses[h0.month - 1]}. até {h1.day} {meses[h1.month - 1]}."
        html = (f'<a href="/catalogosofertas/vista/ofertas/solaris-semana-123456"><p>{periodo}</p></a>'
                '<h2>Encartes parecidos</h2><a href="/catalogosofertas/vista/ofertas/outra-loja-999999">x</a>')
        fs = S.folhetos_da_pagina(a, b + "/catalogosofertas/lojas/solaris/ofertas-catalogos", html)
        self.assertEqual([(f["id"], f["de"], f["ate"]) for f in fs], [("catalogosofertas:123456", self.iso(-2), self.iso(6))],
                         "só os folhetos da loja, com a validade \"30 out. até 10 nov.\"")
        self.assertEqual(S.periodo_mes("30 dez. até 5 jan."), (f"{S.hoje_br()[:4]}-12-30", f"{int(S.hoje_br()[:4]) + 1}-01-05"), "vira o ano")
        self.assertEqual(S.periodo_mes("sem data"), (None, None))
        mini = "/assets/uploads/flyers/123456/260x270WebP/solaris-semana-{}-1-abc123.webp"
        lj.paginas["/catalogosofertas/vista/ofertas/solaris-semana-123456"] = (200, (
            f'<meta name="description" content="Válido de 30-10-2026 até 10-11-2026"><img src="{mini.format(1)}"><img src="{mini.format(2)}">'
            '<img src="/assets/uploads/flyers/123456/260x270WebP/solaris-semana-1-1-abc123.jpg">'), "text/html")
        lj.paginas["/assets/uploads/flyers/123456/780x810WebP/solaris-semana-1-1-abc123.webp"] = (200, webp_vp8(780, 810), "image/webp")
        lj.paginas["/assets/uploads/flyers/123456/1300x1350WebP/solaris-semana-1-1-abc123.webp"] = (200, webp_vp8x(1300, 1350), "image/webp")
        f = dict(fs[0])
        f["ate"] = None
        pg = S.paginas_folheto(a, f)
        self.assertEqual(pg, [b + "/assets/uploads/flyers/123456/1300x1350WebP/solaris-semana-1-1-abc123.webp",
                              b + "/assets/uploads/flyers/123456/1300x1350WebP/solaris-semana-2-1-abc123.webp"],
                         "a maior pasta que o servidor de imagens tiver (a página só mostra miniaturas)")
        self.assertEqual((f["de"], f["ate"]), ("2026-10-30", "2026-11-10"))
        self.assertEqual(S.ler_json(S.CO_TAMANHO_ARQ)["pasta"], "1300x1350WebP")
        n = len(lj.pedidos)
        self.assertEqual(S.paginas_grandes([b + mini.format(3)]), [b + "/assets/uploads/flyers/123456/1300x1350WebP/solaris-semana-3-1-abc123.webp"])
        self.assertEqual(len(lj.pedidos), n, "o tamanho fica guardado")
        S.gravar_json(S.CO_TAMANHO_ARQ, {})
        lj.paginas = {k: v for k, v in lj.paginas.items() if "WebP/" not in k or "260x270" in k}
        f2 = dict(fs[0], paginas=None)
        self.assertEqual(S.paginas_folheto(a, f2), [])
        self.assertTrue(f2["pequeno"], "só miniaturas: pequeno demais para a IA")
        self.assertTrue(S.ler_json(S.CO_TAMANHO_ARQ)["nenhum"])

    def test_tamanho_das_imagens(self):
        S = self.S
        for dado, wh in ((webp_vp8x(1040, 1080), (1040, 1080)), (webp_vp8(780, 810), (780, 810)), (webp_vp8l(520, 540), (520, 540)),
                         (png(1200, 3000), (1200, 3000)), (JPG, (800, 2400))):
            self.assertEqual(S.tamanho_imagem(dado), wh)
        self.assertIsNone(S.tamanho_imagem(b"GIF89a"))
        self.assertIsNone(S.tamanho_imagem(b"\xff\xd8\xff"))


class RobotsERobos(Base):
    def test_robots_e_sinal_de_conteudo(self):
        S, b, lj = self.S, self.lojas.base, self.lojas
        lj.paginas["/kimbino/robots.txt"] = (200, "User-agent: *\nDisallow: /busca\n", "text/plain")
        self.assertTrue(S.agreg_permite(b + "/kimbino/solaris/"))
        self.assertFalse(S.agreg_permite(b + "/kimbino/busca?q=x"))
        lj.paginas["/seusfolhetos/robots.txt"] = (200, "User-agent: *\nContent-Signal: search=yes, ai-input=no\nAllow: /\n", "text/plain")
        self.assertFalse(S.agreg_permite(b + "/seusfolhetos/solaris-ofertas"))
        self.assertEqual(S._robots_agreg["_ultimo"], "o site não deixa mandar o conteúdo para IA (ai-input=no)")
        lj.paginas["/portafolhetos/robots.txt"] = (200, "User-agent: *\nContent-Signal: ai-train=no, search=yes\nAllow: /\n", "text/plain")
        self.assertTrue(S.agreg_permite(b + "/portafolhetos/solaris/"), "ai-train=no não muda nada: o app não treina IA")
        lj.paginas["/catalogosofertas/robots.txt"] = (403, "Forbidden", "text/plain")
        self.assertFalse(S.agreg_permite(b + "/catalogosofertas/lojas/x/ofertas-catalogos"))
        self.assertEqual(S._robots_agreg["_ultimo"], "o site recusou o acesso de programas (erro 403)")
        n = len(lj.pedidos_de("/kimbino/robots.txt"))
        S.agreg_permite(b + "/kimbino/outra/")
        self.assertEqual(len(lj.pedidos_de("/kimbino/robots.txt")), n, "o robots.txt é lido uma vez por dia")

    def test_verificacao_de_robo(self):
        S = self.S
        self.assertTrue(S.pede_robo("<html>ok</html>", {"cf-mitigated": "challenge"}))
        self.assertTrue(S.pede_robo("<html>ok</html>", {"x-amzn-waf-action": "captcha"}))
        self.assertTrue(S.pede_robo("<title>Just a moment...</title>" + "x" * 50000))
        self.assertTrue(S.pede_robo("<script>window._cf_chl_opt={}</script>"))
        self.assertTrue(S.pede_robo('<script src="/cdn-cgi/challenge-platform/h/b"></script>'))
        self.assertFalse(S.pede_robo('<script src="/cdn-cgi/challenge-platform/h/b"></script>' + "<p>produto</p>" * 3000),
                         "página normal atrás do Cloudflare também carrega o challenge-platform")
        self.assertFalse(S.pede_robo("<html><h1>Folhetos</h1></html>"))
        self.assertEqual(S.redireciona_para('<meta http-equiv="refresh" content="0; url=/kimbino/solaris-sc/">', "https://k.com/kimbino/solaris/"),
                         "https://k.com/kimbino/solaris-sc/")
        self.assertEqual(S.redireciona_para("<script>window.location.href = '/a/b';</script>", "https://k.com/x"), "https://k.com/a/b")
        self.assertEqual(S.redireciona_para("<script>location.replace(\"https://k.com/c\")</script>", "https://k.com/x"), "https://k.com/c")
        self.assertIsNone(S.redireciona_para("<p>nada</p>", "https://k.com/x"))
        self.assertEqual(S.resumo_vazia("", 202, {"Server": "CloudFront"}), "código 202, 0 bytes, servidor CloudFront")

    def test_achar_folhetos(self):
        S, b, lj = self.S, self.lojas.base, self.lojas
        self.kimbino("solaris", [(1234567, -3, 4), (7654321, -10, -1)])
        cache = S.ler_json(S.FOLHETOS)
        self.assertEqual(S.bases_loja("Supermercado Solaris Exemplópolis", cache), ["solaris"], "sem palavras genéricas nem a cidade")
        self.assertEqual(S.bases_loja("Komprão Koch Atacadista", cache), ["komprao", "komprao-koch"])
        a, url, fs = S.achar_folhetos({"nome": "Supermercado Solaris"}, cache)
        self.assertEqual((a["id"], url, [f["id"] for f in fs]), ("kimbino", b + "/kimbino/solaris/", ["kimbino:1234567"]), "só o válido hoje")
        self.assertEqual(cache["_lojas"]["kimbino:supermercado-solaris"]["url"], b + "/kimbino/solaris/")
        # verificação de robô no Kimbino, ai-input=no no Seus Folhetos, redirecionamento para o início no Portafolhetos
        lj.paginas["/kimbino/bloqueado/"] = (200, "<html><title>Just a moment...</title></html>", "text/html")
        lj.paginas["/seusfolhetos/robots.txt"] = (200, "User-agent: *\nContent-Signal: ai-input=no\n", "text/plain")
        lj.paginas["/portafolhetos/bloqueado/"] = (302, "", "text/html", {"Location": "/portafolhetos/"})
        lj.paginas["/portafolhetos/"] = (200, "<html>" + "início " * 500 + "</html>", "text/html")
        loja = {"nome": "Mercado Bloqueado"}
        self.assertEqual(S.achar_folhetos(loja, cache), (None, None, []))
        self.assertEqual(loja["_diag"], {"Kimbino": "o site pediu verificação de robô",
                                         "Seus Folhetos": "o site não deixa mandar o conteúdo para IA (ai-input=no)"})
        self.assertFalse([p for p in lj.pedidos_de("/seusfolhetos/") if "robots" not in p[1]], "nenhuma página do site que proibiu")
        self.assertEqual(len(lj.pedidos_de("/kimbino/bloqueado")), 1, "não tenta passar pela verificação")
        n = len(lj.pedidos)
        S.achar_folhetos({"nome": "Mercado Bloqueado"}, cache)
        self.assertEqual(len(lj.pedidos), n, "\"não tem\" fica guardado por uma semana")

    def test_pagina_quase_vazia_que_redireciona(self):
        S, b, lj = self.S, self.lojas.base, self.lojas
        self.kimbino("solaris-sc", [(1111111, 0, 3)])
        lj.paginas["/kimbino/solaris/"] = (200, '<meta http-equiv="refresh" content="0;url=/kimbino/solaris-sc/">', "text/html")
        a, url, fs = S.achar_folhetos({"nome": "Solaris"}, {})
        self.assertEqual((url, [f["id"] for f in fs]), (b + "/kimbino/solaris-sc/", ["kimbino:1111111"]))


class LerFolhetos(Base):
    def resposta(self, corpo):
        return {"validade": self.iso(4), "ofertas": [{"produto": "Café Pilão Tradicional 500 g", "preco": 15.98, "tamanho": {"quantidade": 500, "unidade": "g"}},
                                                     {"produto": "Leite Integral Tirol 1 L", "preco": 4.79}],
                "lista": [{"item": 1, "produto": "Café Pilão 500 g", "base": {"quantidade": 500, "unidade": "g"}, "precos": [{"preco": 15.98}]}]}

    def test_le_uma_vez_e_guarda_ate_vencer(self):
        S, ha = self.S, self.ha
        self.kimbino("solaris", [(1234567, -3, 4)])
        cfg = self.config(lista=[{"produto": "Café Pilão 500 g"}, {"produto": "Leite integral"}])
        ha.responde_ia(("Ler os encartes", "Supermercado Solaris", "Extraia as ofertas"), self.resposta)
        loja = {"nome": "Supermercado Solaris", "categoria": "mercados"}
        res, st = S.busca_folhetos(cfg, [loja])
        self.assertEqual(len(ha.chamadas_ia), 1)
        anexos = ha.chamadas_ia[0]["attachments"]
        self.assertEqual(len(anexos), 2)
        self.assertTrue(all(x["media_content_id"].startswith("media-source://media_source/local/economia/folheto-") for x in anexos))
        self.assertIn('do site da loja "Supermercado Solaris"', ha.chamadas_ia[0]["instructions"])
        cat, parcial = res[0]
        self.assertEqual(parcial["Café Pilão 500 g"]["precos"], {"merc-supermercado-solaris": 15.98})
        self.assertEqual(parcial["Leite integral"]["precos"], {"merc-supermercado-solaris": {"preco": 4.79, "obs": "Leite Integral Tirol 1 L"}},
                         "casado pelo nome com a oferta, sem IA")
        lj = cat["lojas"][0]
        self.assertEqual((lj["fontes"], lj["folheto"], lj["folheto_ate"]), (["Encarte"], self.lojas.base + "/kimbino/solaris/ofertas-1234567/", self.iso(4)))
        s = st["supermercado solaris"]
        self.assertEqual((s["fonte"], s["folhetos"], s["lidos"], s["guardados"], s["ofertas"], s["ate"], s["erro"]), ("Kimbino", 1, 1, 0, 2, self.iso(4), None))
        g = S.ler_json(S.FOLHETOS)["itens"]["kimbino:1234567"]
        self.assertEqual((g["loja"], g["paginas"], g["ate"]), ("Supermercado Solaris", 2, self.iso(4)))
        # na busca seguinte: o guardado, sem IA; folhetos_painel mostra como foi
        res, st = S.busca_folhetos(cfg, [loja])
        self.assertEqual(len(ha.chamadas_ia), 1)
        self.assertEqual(st["supermercado solaris"]["guardados"], 1)
        res, st = S.busca_folhetos(cfg, [loja], so_guardados=True)
        self.assertEqual((len(res), st), (1, {}))
        self.config(lista=cfg["lista"], lojas={"adicionar": [{"nome": "Supermercado Solaris", "categoria": "mercados"}]})
        painel = S.folhetos_painel(S.ler_config())
        self.assertEqual(painel[0]["nome"], "Supermercado Solaris")
        self.assertEqual(painel[0]["status"]["fonte"], "Kimbino")
        # vencido: sai do guardado
        c = S.ler_json(S.FOLHETOS)
        c["itens"]["kimbino:1234567"]["ate"] = self.iso(-1)
        S.gravar_json(S.FOLHETOS, c)
        S.busca_folhetos(cfg, [loja], so_guardados=True)
        self.assertNotIn("kimbino:1234567", S.ler_json(S.FOLHETOS)["itens"])

    def test_sem_ia_e_desligado(self):
        S, ha = self.S, self.ha
        self.kimbino("solaris", [(1234567, -3, 4)])
        cfg = self.config(usar_ia=False, lista=[{"produto": "Café"}])
        res, st = S.busca_folhetos(cfg, [{"nome": "Supermercado Solaris", "categoria": "mercados"}])
        self.assertEqual((res, ha.chamadas_ia), ([], []), "sem IA: acha o folheto, mas não lê")
        self.assertEqual(st["supermercado solaris"]["fonte"], "Kimbino")
        cfg = self.config(opcoes={"folhetos": False})
        self.assertEqual(S.busca_folhetos(cfg, [{"nome": "X", "categoria": "mercados"}]), ([], {}))
        res, st = S.busca_folhetos(self.config(), [{"nome": "Loja Sem Folheto", "categoria": "mercados"}])
        self.assertEqual((st["loja sem folheto"]["erro"], st["loja sem folheto"]["sem_folheto"]), (None, True), "não estar nos sites é o normal")

    def test_mais_de_dois_folhetos_a_ia_olha_as_capas(self):
        S, ha = self.S, self.ha
        self.kimbino("rede", [(3000001, -1, 5), (3000002, -2, 5), (3000003, -3, 5)])
        cfg = self.config(lista=[{"produto": "Café"}])
        ha.responde_ia(("Ler os encartes", "primeira página de", "Rede Grande"), {"encartes": [{"n": 1, "vale": "nao", "onde": "Curitiba"}, {"n": 2, "vale": "sim"}, {"n": 3, "vale": "talvez"}]})
        ha.responde_ia(("Ler os encartes", "Rede Grande", "Extraia as ofertas"), {"ofertas": [{"produto": "Café Pilão 500 g", "preco": 15.98}]})
        res, st = S.busca_folhetos(cfg, [{"nome": "Rede Grande", "categoria": "mercados"}])
        capas = ha.chamadas_ia[0]
        self.assertEqual(capas["task_name"], "EconomIA: Ler os encartes das lojas")
        self.assertEqual(len(capas["attachments"]), 3)
        self.assertIn("O morador mora em Exemplópolis (SC)", capas["instructions"])
        self.assertEqual([c["task_name"] for c in ha.chamadas_ia[1:]], ["EconomIA: Ler os encartes das lojas"], "só o que vale para a cidade")
        self.assertEqual(st["rede grande"]["folhetos"], 3)
        vale = S.ler_json(S.FOLHETOS)["_vale"]
        self.assertEqual({k: v["v"] for k, v in vale.items()}, {"kimbino:3000001": "nao", "kimbino:3000002": "sim", "kimbino:3000003": "nao_sei"})
        self.assertIn("kimbino:3000002", S.ler_json(S.FOLHETOS)["itens"])

    def test_precos_por_oferta_e_resultado(self):
        S = self.S
        cfg = self.config(lista=[{"produto": "Picanha"}, {"produto": "Café Pilão 500 g"}, {"produto": "Feijão"}])
        ofs = [{"produto": "Picanha Bovina Resfriada", "preco": 59.9, "unidade": "kg"}, {"produto": "Café Pilão 500 g", "preco": "15,98"},
               {"produto": "Feijão Carioca 1 kg"}]
        lista = S.precos_por_oferta(ofs, ["Picanha", "Café Pilão 500 g", "Feijão"], {"Café Pilão 500 g"})
        self.assertEqual(lista, [{"produto": "Picanha", "base": {"quantidade": 1.0, "unidade": "kg"}, "precos": [{"preco": 59.9, "obs": "Picanha Bovina Resfriada", "fonte": None}],
                                  "tamanhos": []}], "preço por quilo; sem preço não casa; o que a IA já leu fica")
        cat, parcial = S.resultado_folheto({"nome": "Açougue Boi", "categoria": "mercados"}, {"url": "https://f/1", "ate": "2099-01-01"},
                                           {"ofertas": ofs, "lista": []}, cfg)
        self.assertEqual(cat["lojas"][0]["folheto_ate"], "2099-01-01")
        self.assertEqual(sorted(parcial), ["Café Pilão 500 g", "Picanha"])

    def test_lojas_procuradas(self):
        S = self.S
        cfg = {"raio_km": 2, "lojas": {"ignorar": ["merc-ignorada"], "manter": ["merc-mantida"], "folhetos": [{"nome": "Velha", "categoria": "farmacias"}],
                                       "adicionar": [{"nome": "Mercado Cadastrado, Centro", "categoria": "mercados"},
                                                     {"nome": "Mercado Com Site", "categoria": "mercados", "site": "https://x.com.br"}]}}
        cats = [categoria("mercados", [("merc-perto", "Mercado Perto", 1.0), ("merc-longe", "Mercado Longe", 9.0), ("merc-mantida", "Mercado Mantido", 9.0),
                                       ("merc-ignorada", "Mercado Ignorado", 0.5), ("merc-giassi", "Giassi", 1.0)]),
                categoria("online", [("onli-amazon", "Amazon", None)])]
        nomes = [(l["nome"], l["categoria"]) for l in S.lojas_folheto(cfg, categorias=cats, ja={"mercados": ["Giassi"]})]
        self.assertEqual(nomes, [("Velha", "farmacias"), ("Mercado Cadastrado", "mercados"), ("Mercado Perto", "mercados"), ("Mercado Mantido", "mercados")],
                         "sem a longe, a ignorada, a que tem site e a que já tem preço pelo site")
        self.assertEqual([l["nome"] for l in S.lojas_folheto(cfg, ["farmacias"], categorias=cats)], ["Velha"])
        # 1.36.4: desmarcada em Mais › Lojas, a cadastrada e a da lista antiga também ficam de fora (pelo nome)
        cfg["lojas"]["ignorar"] += [S.slug(S.nome_direta("Mercado Cadastrado"), 30).join(["merc-", ""]), "farm-" + S.slug("Velha", 30)]
        nomes = [l["nome"] for l in S.lojas_folheto(cfg, categorias=cats, ja={"mercados": ["Giassi"]})]
        self.assertEqual(nomes, ["Mercado Perto", "Mercado Mantido"])
        self.assertFalse(S.loja_ignorada("", "mercados", {"merc-"}))
        self.assertFalse(S.loja_ignorada("Mercado Perto", None, {"merc-mercado-perto"}))
        rel = {"folhetos": [{"loja": "A", "ofertas": 1}]}
        S.juntar_folheto_status(rel, {"b": {"loja": "B"}, "a": {"loja": "A", "ofertas": 3}})
        self.assertEqual(rel["folhetos"], [{"loja": "A", "ofertas": 3}, {"loja": "B"}])


class Bordas(Base):
    """O que dá errado no caminho: o site de encartes que recusa, quebra, fecha a conexão ou manda página vazia, o
    folheto que não abre ou cujas imagens o robots.txt proíbe, as capas que não baixam e a IA que falha nelas, as
    páginas que não baixam, lojas demais numa busca e o erro inesperado."""

    def test_site_de_encartes_que_recusa_ou_quebra(self):
        S, lj = self.S, self.lojas
        from apoio import FECHA
        lj.paginas["/kimbino/zeta/"] = (403, "Forbidden", "text/html")
        lj.paginas["/seusfolhetos/zeta-ofertas"] = (500, "erro", "text/html")
        lj.paginas["/portafolhetos/zeta/"] = FECHA
        loja = {"nome": "Zeta"}
        self.assertEqual(S.achar_folhetos(loja, {}), (None, None, []))
        self.assertEqual(loja["_diag"]["Kimbino"], "o site recusou o acesso de programas (erro 403)")
        self.assertEqual(len(lj.pedidos_de("/kimbino/zeta")), 1, "recusou: não tenta as outras variantes")
        self.assertEqual(loja["_diag"]["Seus Folhetos"], "o site respondeu com erro 500")
        self.assertEqual(loja["_diag"]["Portafolhetos"], "o site não respondeu", "1.144.0: o porquê, em inglês, só no Registro")
        self.assertTrue(any(str(m).startswith("o site não respondeu (http") for m in self.log), self.log)
        self.assertTrue(any("folheto de Zeta no Kimbino: o site recusou" in str(m) for m in self.log))

    def test_pagina_da_loja_vazia_ou_sem_folheto(self):
        S, lj = self.S, self.lojas
        lj.paginas["/kimbino/zeta/"] = (200, "<html></html>", "text/html")
        lj.paginas["/seusfolhetos/zeta-ofertas"] = (200, "<html>" + "<p>Bem-vindo à Zeta</p>" * 200 + "</html>", "text/html")
        loja = {"nome": "Zeta"}
        S.achar_folhetos(loja, {})
        self.assertTrue(loja["_diag"]["Kimbino"].startswith("a página da loja veio vazia (código 200, 13 bytes, servidor "), loja["_diag"])
        self.assertEqual(loja["_diag"]["Seus Folhetos"], "abri a página da loja (4 KB), mas não achei folheto nela")

    def test_so_folheto_vencido(self):
        S = self.S
        self.kimbino("zeta", [(7654321, -10, -1)])
        loja = {"nome": "Zeta"}
        self.assertEqual(S.achar_folhetos(loja, {}), (None, None, []))
        self.assertEqual(loja["_diag"]["Kimbino"], "só tem folheto vencido")

    def test_folheto_que_nao_abre_ou_proibido(self):
        S, b, lj = self.S, self.lojas.base, self.lojas
        a = S.AGREGADORES[0]
        lj.paginas["/kimbino/robots.txt"] = (200, "User-agent: *\nDisallow: /zeta/ofertas-2\n", "text/plain")
        f = {"url": b + "/kimbino/zeta/ofertas-1/", "id": "kimbino:1"}
        self.assertEqual(S.paginas_folheto(a, f), [])
        self.assertTrue(any(f"folheto {b}/kimbino/zeta/ofertas-1/:" in str(m) for m in self.log))
        self.assertEqual(S.paginas_folheto(a, f), [], "guardado: não abre de novo")
        self.assertEqual(len(lj.pedidos_de("/kimbino/zeta/ofertas-1/")), 1)
        self.assertEqual(S.paginas_folheto(a, {"url": b + "/kimbino/zeta/ofertas-2/", "id": "kimbino:2"}), [])
        self.assertFalse(lj.pedidos_de("/kimbino/zeta/ofertas-2/"), "o robots.txt não deixa: nem abre")

    def test_imagens_proibidas_no_servidor_de_imagens(self):
        S, b, lj = self.S, self.lojas.base, self.lojas
        self.kimbino("zeta", [(1234567, -3, 4)])
        lj.paginas["/kimbicdn.com/robots.txt"] = (200, "User-agent: *\nDisallow: /\n", "text/plain")
        f = {"url": b + "/kimbino/zeta/ofertas-1234567/", "id": "kimbino:1234567", "ate": self.iso(4)}
        self.assertEqual(S.paginas_folheto(S.AGREGADORES[0], f), [])

    def test_tamanhos_guardados(self):
        S, b = self.S, self.lojas.base
        self.assertEqual(S.paginas_grandes([]), [])
        S.gravar_json(S.CO_TAMANHO_ARQ, {"nenhum": True, "em": S.agora()})
        n = len(self.lojas.pedidos)
        self.assertEqual(S.paginas_grandes([b + "/assets/uploads/flyers/1/260x270WebP/a-1-1-abc.webp"]), [], "nenhum maior, guardado por uma semana")
        self.assertEqual(len(self.lojas.pedidos), n)

    def test_capas_que_nao_baixam_e_ia_que_falha(self):
        S, ha, lj = self.S, self.ha, self.lojas
        self.kimbino("rede", [(3000001, -1, 5), (3000002, -2, 5), (3000003, -3, 5)])
        lj.paginas.pop("/kimbicdn.com/0x0/data/3000001/9/1.jpg")
        lj.paginas["/kimbino/rede/ofertas-3000003/"] = (404, "", "text/html")
        ha.responde_ia(("Ler os encartes", "primeira página de", "Rede"), __import__("ha_falso").Erro(500, "falhou"))
        cfg = self.config(lista=[{"produto": "Café"}])
        cache = S.ler_json(S.FOLHETOS)
        cache["itens"] = {}
        a, _, cands = S.achar_folhetos({"nome": "Rede"}, cache)
        self.assertEqual(S.escolhe_folhetos({"nome": "Rede"}, a, cands, cache, cfg), [], "ninguém sabe se vale: nenhum")
        self.assertEqual(len(ha.chamadas_ia), 1)
        self.assertEqual(len(ha.chamadas_ia[0]["attachments"]), 1, "só a capa que baixou")
        self.assertTrue(any("capas de Rede: A IA não respondeu." in str(m) for m in self.log))

    def test_paginas_que_nao_baixam(self):
        S = self.S
        with self.assertRaisesRegex(S.ErroBusca, "não consegui baixar as páginas do folheto"):
            S.ler_folheto({"nome": "Zeta"}, {"ate": None}, [self.lojas.base + "/nada.jpg"], self.config())

    def test_folheto_sem_paginas_e_erro_inesperado(self):
        S, lj = self.S, self.lojas
        self.kimbino("zeta", [(1234567, -3, 4)])
        lj.paginas["/kimbino/zeta/ofertas-1234567/"] = (200, "<html>sem imagens</html>", "text/html")
        cfg = self.config(lista=[{"produto": "Café"}])
        res, st = S.busca_folhetos(cfg, [{"nome": "Zeta", "categoria": "mercados"}])
        self.assertEqual((res, st["zeta"]["erro"], st["zeta"]["fonte"]), ([], "Achei o folheto, mas não as páginas dele.", "Kimbino"))
        S.achar_folhetos = lambda loja, cache: (_ for _ in ()).throw(KeyError("url"))
        res, st = S.busca_folhetos(cfg, [{"nome": "Zeta", "categoria": "mercados"}])
        self.assertEqual(st["zeta"]["erro"], None, "sem fonte nem ofertas: fica como sem folheto")
        self.assertTrue(any("folheto de Zeta: 'url'" in str(m) for m in self.log))

    def test_capas_dizem_que_nenhum_vale(self):
        S, ha = self.S, self.ha
        self.kimbino("rede", [(3000001, -1, 5), (3000002, -2, 5), (3000003, -3, 5)])
        ha.responde_ia(("Ler os encartes", "primeira página de", "Rede"), {"encartes": [{"n": 1, "vale": "nao"}, {"n": 2, "vale": "nao"}, {"n": 3, "vale": "nao"}]})
        res, st = S.busca_folhetos(self.config(lista=[{"produto": "Café"}]), [{"nome": "Rede", "categoria": "mercados"}])
        self.assertEqual(st["rede"]["erro"], "Os folhetos desta semana não valem para a sua cidade.")

    def test_lojas_novas_demais_numa_busca(self):
        S = self.S
        lojas = [{"nome": f"Loja Nova {i}", "categoria": "mercados"} for i in range(10)]
        res, st = S.busca_folhetos(self.config(), lojas)
        self.assertEqual(len(st), 8, "até 8 lojas novas nos sites de encartes por busca")
        self.assertNotIn("loja nova 9", st)

    def test_lojas_com_raio_invalido_e_dados_estranhos(self):
        S = self.S
        cats = ["x", {"id": "mercados", "redes": [{"id": "m-a", "nome": "Perto"}, "y"], "lojas": ["z", {"rede": "m-a", "distancia_km": 1.5}]}]
        self.assertEqual(S.lojas_folheto({"raio_km": "dois"}, categorias=cats), [{"nome": "Perto", "categoria": "mercados"}])

    def test_site_de_encartes_fora_do_ar(self):
        S = self.S
        self.assertFalse(S.agreg_permite("http://127.0.0.1:9/zeta/"), "sem resposta do robots.txt: não abre nada")
        self.assertEqual(S._robots_agreg["_ultimo"], "o site não respondeu")

    def test_link_repetido_validade_por_mes_e_nome_generico(self):
        S, b, lj = self.S, self.lojas.base, self.lojas
        html = '<a href="/kimbino/zeta/ofertas-1234567/">capa</a><a href="/kimbino/zeta/ofertas-1234567/">ver</a>'
        self.assertEqual(len(S.folhetos_da_pagina(S.AGREGADORES[0], b + "/kimbino/zeta/", html)), 1, "o mesmo folheto uma vez")
        ano = int(S.hoje_br()[:4])
        lj.paginas["/catalogosofertas/vista/ofertas/zeta-semana-1"] = (200, "<p>Ofertas válidas de 30 out. até 10 nov.</p>", "text/html")
        f = {"url": b + "/catalogosofertas/vista/ofertas/zeta-semana-1", "id": "catalogosofertas:1", "de": None, "ate": None}
        S.paginas_folheto(S.AGREGADORES[3], f)
        self.assertEqual((f["de"], f["ate"]), (f"{ano}-10-30", f"{ano}-11-10"), "sem dd-mm-aaaa: o período escrito por mês")
        self.assertEqual(S.bases_loja("Supermercado Exemplópolis", S.ler_json(S.FOLHETOS)), ["supermercado"], "só palavras genéricas: a primeira")

    def test_capa_vencida_sai_e_limite_de_folhetos_novos(self):
        S, lj = self.S, self.lojas
        S.gravar_json(S.FOLHETOS, dict(S.ler_json(S.FOLHETOS), _vale={"kimbino:1": {"v": "sim", "ate": "2020-01-01"}, "kimbino:2": {"v": "sim", "ate": "2099-01-01"}}))
        res, st = S.busca_folhetos(self.config(), [{"nome": "Zeta", "categoria": "mercados"}], max_novas=0)
        self.assertEqual(st, {}, "sem folheto guardado e no limite de folhetos novos: fica para a próxima busca")
        self.assertFalse(lj.pedidos_de("/kimbino/zeta"))
        self.assertEqual(list(S.ler_json(S.FOLHETOS)["_vale"]), ["kimbino:2"], "a escolha da capa vencida sai")

    def test_paginas_que_nao_baixam_viram_erro_da_loja(self):
        S, lj = self.S, self.lojas
        self.kimbino("zeta", [(1234567, -3, 4)])
        for n in (1, 2):
            lj.paginas.pop(f"/kimbicdn.com/0x0/data/1234567/9/{n}.jpg")
        res, st = S.busca_folhetos(self.config(lista=[{"produto": "Café"}]), [{"nome": "Zeta", "categoria": "mercados"}])
        self.assertEqual((res, st["zeta"]["erro"], st["zeta"]["fonte"]), ([], "não consegui baixar as páginas do folheto", "Kimbino"))
        self.assertEqual(self.ha.chamadas_ia, [])

    def test_tamanho_que_o_robots_nao_deixa(self):
        S, b, lj = self.S, self.lojas.base, self.lojas
        lj.paginas["/assets/robots.txt"] = (200, "User-agent: *\nDisallow: /uploads/flyers/123456/1040x1080WebP\n", "text/plain")
        lj.paginas["/assets/uploads/flyers/123456/1040x1080WebP/z-1-1-abc.webp"] = (200, webp_vp8x(1040, 1080), "image/webp")
        lj.paginas["/assets/uploads/flyers/123456/780x810WebP/z-1-1-abc.webp"] = (200, webp_vp8(780, 810), "image/webp")
        mini = b + "/assets/uploads/flyers/123456/260x270WebP/z-1-1-abc.webp"
        self.assertEqual(S.paginas_grandes([mini]), [b + "/assets/uploads/flyers/123456/780x810WebP/z-1-1-abc.webp"],
                         "a maior que o robots.txt deixa abrir")
        self.assertFalse(lj.pedidos_de("/1040x1080WebP/"), "a proibida nem é pedida")
