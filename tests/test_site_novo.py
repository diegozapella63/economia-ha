"""1.156.0 (EC-N05): desde quando o site de uma loja da internet existe, no registro do endereço. Com menos de 6 meses, a oferta ganha
o Site novo e não conta como o menor preço, na tela, na Conversa e nas ferramentas. O registro, as lojas e as datas são de mentira."""
import json
import os
import urllib.error
from unittest import mock

from apoio import Cenario, categoria, prod
from test_api_rotas import Rotas

HOJE = "2026-12-26"
NOVA, VELHA, SEM_DATA = "lojanovinha.com.br", "lojaantiga.com.br", "lojamuda.com.br"
CAFE = {"produto": "Café Pilão 500 g", "precos": {"merc-super-dia": 20.0, "onli-loja-novinha": 9.9, "onli-loja-antiga": 18.5}, "melhor": "onli-loja-novinha",
        "links": {"onli-loja-novinha": f"https://www.{NOVA}/cafe", "onli-loja-antiga": f"https://{VELHA}/cafe"}, "base": {"quantidade": 500, "unidade": "g"}}
REDES = [("onli-loja-novinha", "Loja Novinha", None), ("onli-loja-antiga", "Loja Antiga", None)]
PROMO = {"id": "o1", "rede": "onli-loja-novinha", "produto": "Fone Azul", "preco_normal": 100, "preco_oferta": 10, "fonte": f"https://www.{NOVA}/fone"}
PROMO2 = {"id": "o2", "rede": "onli-loja-antiga", "produto": "Fone Verde", "preco_normal": 100, "preco_oferta": 80, "fonte": f"https://{VELHA}/fone"}


def ofertas(**mais):
    return dict({"gerado_em": HOJE + "T08:00:00-03:00", "cep": "01001000", "lista": [json.loads(json.dumps(CAFE))],
                 "categorias": [categoria("mercados", [("merc-super-dia", "Super Dia", 0.5)]), categoria("online", REDES, [dict(PROMO), dict(PROMO2)])]}, **mais)


class Base(Cenario):
    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: HOJE
        self.lojas.sites.update({NOVA: "2026-12-01", VELHA: "2009-03-15", SEM_DATA: None})
        self.config(usar_ia=False, categorias=["mercados", "online"], lista=[{"produto": CAFE["produto"]}])

    def perguntas(self):
        return [c.rsplit("/", 1)[-1] for _, c, _ in self.lojas.pedidos if c.startswith("/registro/")]

    def guarda(self, **sites):
        self.S.gravar_json(self.S.SITES_DESDE, {k.replace("_", "."): {"desde": d, "em": em} for k, (d, em) in sites.items()})


class Registro(Base):
    def test_menos_de_6_meses(self):
        f = self.S.site_novo
        for desde, hoje, sai in (("2026-12-01", HOJE, True), ("2026-06-27", HOJE, True), ("2026-06-26", HOJE, False), ("2009-03-15", HOJE, False),
                                 ("2026-07-01", "2027-01-01", False), ("2026-07-02", "2027-01-01", True), ("2026-08-31", "2027-02-28", True),
                                 (None, HOJE, False), ("", None, False), ("2026-12-01", None, True)):
            self.assertEqual(f(desde, hoje), sai, (desde, hoje))

    def test_o_site_de_um_link(self):
        for link, sai in ((f"https://www.{NOVA}/x", NOVA), ("https://loja.exemplo.net.br", "exemplo.net.br"), ("https://m.exemplo.com/a", "exemplo.com"),
                          ("https://www.google.com/shopping/product/1", ""), ("https://produto.mercadolivre.com.br/MLB-1", ""),
                          ("https://ana.myshopify.com/x", ""), ("https://beto.lojaintegrada.com.br", ""), ("", ""), (None, "")):
            self.assertEqual(self.S.site_do_link(link), sai, link)

    def test_uma_pergunta_por_ano_e_o_novo_todo_mes(self):
        S = self.S
        self.assertEqual(S.loja_desde("Loja Antiga", f"https://www.{VELHA}/a"), {"site": VELHA, "desde": "2009-03-15", "novo": False})
        self.assertEqual(S.loja_desde("Loja Novinha", f"https://{NOVA}/a"), {"site": NOVA, "desde": "2026-12-01", "novo": True})
        self.assertEqual(S.loja_desde("Loja Muda", f"https://{SEM_DATA}/a"), {"site": SEM_DATA, "desde": None, "novo": False})
        self.assertEqual(S.loja_desde("Não existe", "https://naoexiste.com/a"), {"site": "naoexiste.com", "desde": None, "novo": False})
        self.assertEqual(self.perguntas(), [VELHA, NOVA, SEM_DATA, "naoexiste.com"])
        self.assertIn("/registro/com/v1/domain/naoexiste.com", [c for _, c, _ in self.lojas.pedidos], "o .com, no registro dele")
        for d, faz in (("2027-01-24", []), ("2027-01-26", [NOVA, SEM_DATA]), ("2027-11-01", [SEM_DATA]), ("2027-12-27", [VELHA, SEM_DATA])):
            S.hoje_br, self.lojas.pedidos[:] = (lambda d=d: d), []
            for x in (VELHA, NOVA, SEM_DATA):
                S.site_desde(x)
            self.assertEqual(self.perguntas(), faz, d)

    def test_so_o_dominio_vai_para_fora(self):
        self.S.site_desde(VELHA)
        _, caminho, cab = self.lojas.pedidos[-1]
        self.assertEqual(caminho, "/registro/domain/" + VELHA)
        self.assertEqual(cab.get("User-Agent"), "EconomIA (Home Assistant)")
        self.assertNotIn("Cookie", cab)

    def test_o_que_o_registro_nao_atende(self):
        S = self.S
        for link in ("https://loja.shop/x", "https://www.google.com/shopping/1", "https://ana.myshopify.com/x", None):
            self.assertIsNone(S.loja_desde("Loja da Ana", link)["desde"], link)
        self.assertEqual(self.perguntas(), [])
        self.lojas.sites["amazon.com.br"] = "1999-01-01"
        self.assertEqual(S.loja_desde("Amazon", "https://www.google.com/shopping/1")["desde"], "1999-01-01", "o marketplace pelo nome")

    def test_a_recusa_espera_e_o_guardado_vale(self):
        S, vezes = self.S, []

        def recusa(p):
            vezes.append(p.caminho)
            return 429, "", "text/plain", {"Retry-After": "60"}
        self.lojas.rotas["/registro/domain/" + NOVA] = self.lojas.rotas["/registro/domain/" + VELHA] = recusa
        with self.assertRaises(S.SiteMudo):
            S.site_desde(NOVA)
        with self.assertRaises(S.SiteMudo):
            S.site_desde(VELHA)
        self.assertEqual(len(vezes), 1, "recusou: o mesmo registro espera")
        self.assertGreater(S._SITES["pausa"]["br"], S.time.time() + 6 * 3600 - 60)
        self.lojas.sites["exemplo.com"] = "1995-08-14"
        self.assertEqual(S.site_desde("exemplo.com")["desde"], "1995-08-14", "o outro registro continua")
        self.guarda(lojanovinha_com_br=("2026-12-01", "2026-10-01"))
        self.assertEqual(S.site_desde(NOVA), {"site": NOVA, "desde": "2026-12-01", "novo": True}, "vencido, mas a data não muda")

    def test_as_respostas_estranhas(self):
        S = self.S
        for r, sai in ((lambda p: {"events": [None, {"eventAction": "registration", "eventDate": "ontem"}]}, None), (lambda p: {"events": None}, None),
                       (lambda p: [1], None), (lambda p: (400, ""), None)):
            self.lojas.rotas["/registro/domain/" + NOVA] = r
            self.assertEqual(S._site_pergunta(NOVA) or None, sai)
        for r in (lambda p: (500, ""), lambda p: (200, "<html>")):
            self.lojas.rotas["/registro/domain/" + NOVA] = r
            with self.assertRaises(S.SiteMudo):
                S._site_pergunta(NOVA)
        with mock.patch.object(S._abridor_dados, "open", side_effect=urllib.error.URLError("sem rede")), self.assertRaises(S.SiteMudo):
            S._site_pergunta(NOVA)
        self.assertEqual(S._SITES["pausa"], {})
        S.gravar_json(S.SITES_DESDE, [1])
        self.assertEqual(S.sites_desde(), {})

    def test_o_arquivo_tem_limite_e_sai_no_zero(self):
        S = self.S
        S.SITES_MAX = 2
        S.gravar_json(S.SITES_DESDE, {"a.com": {"desde": None, "em": "2026-01-01"}, "b.com": {"desde": None, "em": "2026-02-01"}, "lixo": 1})
        S.site_desde(VELHA)
        self.assertEqual(sorted(S.sites_desde()), ["b.com", VELHA])
        self.assertIn("sites_desde.json", S.SAI_NO_ZERO)


class Marca(Base):
    def setUp(self):
        super().setUp()
        self.guarda(lojanovinha_com_br=("2026-12-01", HOJE), lojaantiga_com_br=("2009-03-15", HOJE))

    def test_na_lista_nas_promocoes_e_nos_tamanhos(self):
        S, of = self.S, ofertas()
        of["lista"][0].update(tamanhos=[{"rede": "onli-loja-novinha", "quantidade": 250, "preco": 3, "fonte": f"https://{NOVA}/250"}],
                              similares=[{"rede": "onli-loja-novinha", "produto": "Café X", "preco": 2, "fonte": f"https://{NOVA}/x"}])
        antes = json.dumps(of)
        r = S.marca_sites_novos(of)
        self.assertEqual(json.dumps(of), antes, "uma cópia: o ofertas.json não muda")
        i = r["lista"][0]
        self.assertEqual((i["a_parte"], i["sites_novos"]), ({"onli-loja-novinha": "novo"}, {"onli-loja-novinha": "2026-12-01"}))
        self.assertEqual((i["tamanhos"][0]["site_novo"], i["similares"][0]["site_novo"]), ("2026-12-01", "2026-12-01"))
        self.assertEqual([o.get("site_novo") for o in r["categorias"][1]["ofertas"]], ["2026-12-01", None])
        self.assertEqual(S.marca_sites_novos(r), r, "marcar de novo dá o mesmo")

    def test_o_preco_falso_nao_deixa_o_certo_a_parte(self):
        of = ofertas()
        of["lista"][0].update(precos={"merc-super-dia": 20.0, "onli-loja-novinha": 2.0}, a_parte={"merc-super-dia": "kit"})
        self.assertEqual(self.S.marca_sites_novos(of)["lista"][0]["a_parte"], {"onli-loja-novinha": "novo"})
        of["lista"][0].update(precos={"merc-super-dia": 20.0, "merc-outro": 21.0, "onli-loja-novinha": 2.0}, a_parte={"merc-outro": "tamanho"})
        self.assertEqual(self.S.marca_sites_novos(of)["lista"][0]["a_parte"], {"merc-outro": "tamanho", "onli-loja-novinha": "novo"})

    def test_o_unico_preco_tambem_nao_conta(self):
        of = ofertas()
        of["lista"][0]["precos"] = {"onli-loja-novinha": 9.9}
        self.ofertas(of)
        i = self.S.dados_lista()[0][0]
        self.assertIsNone(i["mais_barato"])
        self.assertEqual(i["precos"][0]["site_novo"], "2026-12-01")

    def test_o_que_nao_e_oferta(self):
        S = self.S
        self.assertIsNone(S.marca_sites_novos(None))
        of = {"lista": [None, {"produto": "Leite"}], "categorias": [None, {}]}
        self.assertEqual(S.marca_sites_novos(of), of)
        self.assertEqual(S._sites_das_ofertas(of), [])

    def test_a_loja_do_bairro_nunca(self):
        of = ofertas()
        of["lista"][0]["links"]["merc-super-dia"] = f"https://{NOVA}/x"
        self.assertNotIn("merc-super-dia", self.S.marca_sites_novos(of)["lista"][0]["a_parte"])

    def test_a_lista_a_conversa_e_as_ferramentas(self):
        S = self.S
        self.ofertas(ofertas())
        i = S.dados_lista()[0][0]
        self.assertEqual((i["mais_barato"]["loja"], i["mais_barato"]["preco"]), ("Loja Antiga", 18.5))
        cfg, of = S.ler_config(), S.sem_odiados(S.ler_json(S.OFERTAS, {}))
        aviso = "fora do mais barato, em site novo: Loja Novinha R$ 9,90 (o site existe desde 01/12/2026)"
        conversa = S.contexto_chat("lista")
        self.assertIn("mais barato no Loja Antiga", conversa)
        self.assertIn(aviso, conversa)
        self.assertIn("(também Super Dia R$ 20,00)", conversa, "e não repete a do site novo")
        self.assertIn("site novo (existe desde 01/12/2026): confira bem a loja antes de comprar", conversa)
        self.assertLess(conversa.index("Fone Verde"), conversa.index("Fone Azul"), "o maior desconto é de um site novo: por último")
        lista = S._ferr_lista({}, cfg, of)
        self.assertIn(aviso, lista)
        self.assertIn("R$ 18,50", lista)
        self.assertIn("site novo, fora do mais barato", S._ferr_preco({"produto": "Café Pilão 500 g"}, cfg, of))
        promos = S._ferr_ofertas({"categoria": "online"}, cfg, of)
        self.assertLess(promos.index("Fone Verde"), promos.index("Fone Azul"))
        self.assertIn("site novo (existe desde 01/12/2026)", promos)

    def test_o_item_so_com_o_site_novo(self):
        S, of = self.S, ofertas()
        of["lista"][0]["precos"] = {"onli-loja-novinha": 9.9}
        self.ofertas(of)
        cfg = S.ler_config()
        for t in (S.contexto_chat("lista"), S._ferr_lista({}, cfg, S.sem_odiados(of))):
            self.assertIn("fora do mais barato, em site novo: Loja Novinha R$ 9,90", t)
            self.assertNotIn("sem preço na última busca", t)

    def test_as_ofertas_da_lista_e_o_sensor(self):
        S, of = self.S, ofertas()
        of["categorias"][1]["ofertas"] = [dict(PROMO, id="o3", produto="Café Pilão 500 g", preco_oferta=9.9, preco_normal=30, valido_ate="2026-12-31"),
                                          dict(PROMO2, id="o4", produto="Café Pilão 500 g", preco_oferta=18, preco_normal=20, valido_ate="2026-12-31")]
        self.config(usar_ia=False, categorias=["mercados", "online"], lista=[{"produto": CAFE["produto"]}], lojas_perfil="todas")
        self.ofertas(of)
        cfg = S.ler_config()
        self.assertEqual([x["loja"] for x in S.ofertas_da_lista(cfg, S.sem_odiados(of))[0]], ["Loja Antiga"])
        self.assertEqual([x["loja"] for x in json.loads(S._ferr_promocoes({}, cfg, S.sem_odiados(of)))["itens"]], ["Loja Antiga"])
        self.assertEqual(S.estados_lista(cfg)["binary_sensor.economia_oferta"]["attributes"]["maior_desconto"], 10)

    def test_o_historico_de_hoje(self):
        """O preço do dia foi anotado antes de se saber que o site é novo: sai, e entra o menor dos outros."""
        S = self.S
        os.remove(S.SITES_DESDE)
        self.ofertas(ofertas())
        k = S.norm(CAFE["produto"])
        self.assertEqual(S.ler_json(S.PRECOS_DIA)[k]["dias"][HOJE][:2], [9.9, "Loja Novinha"])
        self.assertEqual(S.conferir_sites(), [NOVA])
        self.assertEqual(S.ler_json(S.PRECOS_DIA)[k]["dias"][HOJE][:2], [18.5, "Loja Antiga"])
        of = ofertas()
        of["lista"][0]["precos"] = {"onli-loja-novinha": 9.9}
        S.gravar_json(S.PRECOS_DIA, {k: {"nome": "Café", "dias": {HOJE: [9.9, "Loja Novinha"]}}})
        self.ofertas(of)
        self.assertEqual(S.ler_json(S.PRECOS_DIA), {}, "sem outro preço, o dia fica sem nenhum")


class PoucosPorVez(Base):
    def test_depois_da_busca_e_no_laco(self):
        S, of = self.S, ofertas()
        of["categorias"][1]["ofertas"] += [dict(PROMO, id=f"x{n}", rede="onli-loja-novinha", fonte=f"https://loja{n}.com.br/x") for n in range(12)]
        self.ofertas(of)
        S._sites_da_busca([CAFE["produto"]])
        self.assertEqual(self.perguntas(), [NOVA, VELHA], "o Buscar o preço pergunta só as do item")
        S._sites_da_busca()
        self.assertEqual(len(self.perguntas()), 2 + 6)
        self.assertEqual(S.sites_na_hora(), [])
        self.assertEqual(len(self.perguntas()), 2 + 6 + 3, "o resto, três por minuto")
        with mock.patch.object(S, "_ocupada", lambda: True):
            S.sites_na_hora()
        self.assertEqual(len(self.perguntas()), 11, "numa busca, espera")
        for _ in range(4):
            S.sites_na_hora()
        self.assertEqual(sorted(set(self.perguntas())), sorted(self.perguntas()))
        self.assertEqual(len(self.perguntas()), 14)
        self.assertFalse(S._SITES["falta"])

    def test_o_registro_fora_do_ar_fica_para_depois(self):
        S, of = self.S, ofertas()
        of["categorias"][1]["ofertas"].append(dict(PROMO, id="x", fonte="https://loja.com/x"))
        self.lojas.sites["loja.com"] = "2001-01-01"
        self.lojas.rotas["/registro/domain/" + NOVA] = lambda p: (503, "")
        self.ofertas(of)
        self.assertEqual(S.conferir_sites(), [])
        self.assertEqual(sorted(S.sites_desde()), ["loja.com"], "o .br não respondeu; o .com, sim")
        self.assertEqual(S.sites_na_hora(), [])
        self.assertEqual(sorted(S.sites_desde()), ["loja.com"], "espera 10 minutos")
        self.assertTrue(any("o registro do .br não respondeu" in m for m in self.log))
        del self.lojas.rotas["/registro/domain/" + NOVA]
        S._SITES["de_novo"] = 0
        self.assertEqual(S.sites_na_hora(), [NOVA])

    def test_o_erro_nao_atrapalha_a_busca(self):
        with mock.patch.object(self.S, "conferir_sites", side_effect=RuntimeError("quebrou")):
            self.S._sites_da_busca()
        self.assertTrue(any("sites das lojas: quebrou" in m for m in self.log))

    def test_as_buscas_perguntam(self):
        S, feitas = self.S, []
        with mock.patch.object(S, "conferir_sites", lambda maximo=6, itens=None: feitas.append(itens)):
            self.config(cep="", categorias=["mercados"])
            S.buscar_itens(["Café"])
            self.assertEqual(feitas, [], "a busca que falhou não pergunta")
            self.config(usar_ia=False, categorias=["mercados"], lista=[{"produto": CAFE["produto"]}])
            self.lojas.catalogo["giassi"] = [prod("Café Pilão Tradicional 500g", 19.90, "Mercearia/Café")]
            S.buscar_itens([CAFE["produto"]])
            self.assertEqual(feitas, [[CAFE["produto"]]])
            S.buscar()
            self.assertEqual(feitas, [[CAFE["produto"]], None])


class Comparar(Base):
    def compara(self, precos, oferta):
        S = self.S
        self.ofertas(ofertas())
        ent = {oferta["produto"]: {"precos": {r: v for r, (v, _) in precos.items()}, "links": {r: u for r, (_, u) in precos.items()}}}
        redes = [{"id": r, "nome": r[5:].replace("-", " ").title()} for r in precos]
        with mock.patch.object(S, "busca_scripts", lambda *a, **k: ([({"id": "online", "redes": redes}, ent)], {}, [])):
            S.comparar_oferta(S.id_oferta(oferta))
        return S.BUSCA["avisos"]

    def test_o_site_novo_nao_e_o_menor(self):
        S = self.S
        precos = {"onli-loja-novinha": (5.0, f"https://{NOVA}/f"), "onli-loja-terceira": (70.0, "https://lojaterceira.com.br/f")}
        self.assertEqual(self.compara(precos, PROMO2), ["Fone Verde: mais barato em Loja Terceira."])
        comp = next(iter(S.comparacoes_da_tela().values()))["precos"]
        self.assertEqual([(p["loja"], p.get("site_novo")) for p in comp], [("Loja Novinha", "2026-12-01"), ("Loja Terceira", None)])
        self.assertNotIn("site_novo", json.dumps(S.comparacoes()), "o guardado não muda")
        self.assertEqual(self.compara({"onli-loja-novinha": (5.0, f"https://{NOVA}/f")}, PROMO2), ["Fone Verde: a oferta é o menor preço."])

    def test_a_oferta_de_um_site_novo_nao_e_o_menor_preco(self):
        self.guarda(lojanovinha_com_br=("2026-12-01", HOJE))
        self.assertEqual(self.compara({"onli-loja-antiga": (70.0, f"https://{VELHA}/f")}, PROMO), [])


class Ferramenta(Base):
    def chama(self, **a):
        return self.S.chamar_ferramenta("site_da_loja", a, "CorrerIA") if hasattr(self.S, "chamar_ferramenta") else self.S._ferr_site(a, self.S.ler_config(), self.S.ler_json(self.S.OFERTAS, {}))

    def test_a_resposta(self):
        self.ofertas(ofertas())
        self.assertEqual(self.chama(site=f"https://www.{NOVA}/x"), f"O site {NOVA} existe desde 01/12/2026: tem menos de 6 meses. Peça para a pessoa "
                                                                   "conferir bem a loja antes de comprar.")
        self.assertEqual(self.chama(loja="Loja Antiga"), f"O site {VELHA} existe desde 15/03/2009.")
        self.assertEqual(self.chama(loja="Loja Qualquer"), "Não consegui saber desde quando o site de Loja Qualquer existe.")
        self.assertEqual(self.chama(site="ana.myshopify.com"), "Não consegui saber desde quando o site myshopify.com existe.")
        with self.assertRaises(self.S.ErroFerramenta):
            self.chama()
        self.lojas.rotas["/registro/domain/exemplo.com.br"] = lambda p: (500, "")
        with self.assertRaisesRegex(self.S.ErroFerramenta, "Não consegui saber agora"):
            self.chama(site="exemplo.com.br")


class Rota(Rotas):
    def test_a_janela_da_loja(self):
        rota = "/api/site-da-loja"
        self.lojas.sites.update({NOVA: self.S.hoje_br(), VELHA: "2009-03-15"})
        self.lojas.rotas["/registro/domain/foradoar.com.br"] = lambda p: (500, "")
        self.assertEqual(self.pede("POST", rota, {"link": "x"})[0], 400)
        self.assertEqual(self.pede("POST", rota, bruto=b"{")[0], 400)
        self.assertEqual(self.pede("POST", rota, {"loja": "Loja Antiga", "link": f"https://{VELHA}/x"}), (200, {"ok": True, "site": VELHA, "desde": "2009-03-15", "novo": False}))
        self.assertEqual(self.pede("POST", rota, {"loja": "Loja Novinha", "link": f"https://{NOVA}/x"})[1]["novo"], True)
        self.assertEqual(self.pede("POST", rota, {"loja": "Loja da Ana"}), (200, {"ok": True, "site": "", "desde": None, "novo": False}))
        st, r = self.pede("POST", rota, {"loja": "Fora", "link": "https://foradoar.com.br"})
        self.assertEqual((st, r["ok"]), (200, False))
        self.assertIn("Não consegui saber agora", r["msg"])

    def test_o_comparar_preco_no_estado(self):
        self.S.gravar_json(self.S.COMPARACOES, {"o1": {"em": HOJE, "precos": [{"loja": "Loja Novinha", "preco": 5, "equivale": 5, "online": True, "fonte": f"https://{NOVA}/f"}, None]}})
        self.S.gravar_json(self.S.SITES_DESDE, {NOVA: {"desde": self.S.hoje_br(), "em": self.S.hoje_br()}})
        self.assertEqual(self.pede("GET", "/api/estado")[1]["comparacoes"]["o1"]["precos"][0]["site_novo"], self.S.hoje_br())
