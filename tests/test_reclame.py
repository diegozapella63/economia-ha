"""1.153.0 (EC-R46): a nota da loja da internet no Reclame Aqui, pelo SerpApi: a empresa casada pelo site antes do nome (sem
certeza, nenhuma), guardada por 30 dias, no Comparar preço da tela e na ferramenta do CorrerIA. O SerpApi é de mentira."""
import json
import os

from apoio import Cenario, categoria
from test_api_fluxos import Servidor


def empresa(nome, site="", **mais):
    """Uma empresa como o SerpApi manda (o companies do engine=reclameaqui)."""
    return dict({"name": nome, "company_id": "abc", "shortname": nome.lower().replace(" ", "-"), "website": site,
                 "link": "https://www.reclameaqui.com.br/empresa/" + nome.lower().replace(" ", "-") + "/", "location": "Exemplópolis - EX",
                 "reputation": "Ótima", "reputation_status": "great", "reputation_score": 8.4, "solved_rate": 90.2, "complaints": 1234}, **mais)


class Base(Cenario):
    def setUp(self):
        super().setUp()
        self.S.grava_segredos({"serpapi": {"key": "chave-serpapi"}})
        self.achadas, self.pedidos = {}, []

        def serp(p):
            self.pedidos.append(p.query["q"][0])
            self.assertEqual((p.query["engine"], p.query["tab"]), (["reclameaqui"], ["companies"]))
            r = self.achadas.get(p.query["q"][0], [])
            return {"companies": r} if isinstance(r, list) else r
        self.lojas.rotas["/serpapi"] = serp


class Casar(Base):
    def test_o_dominio(self):
        d = self.S.dominio_de
        for u, sai in (("https://www.loja.exemplo.com.br/x?y=1", "exemplo.com.br"), ("exemplo.com.br", "exemplo.com.br"), ("www.exemplo.com", "exemplo.com"),
                       ("https://pt.exemplo.com/a", "exemplo.com"), ("http://loja.exemplo.co.uk:8080/", "exemplo.co.uk"), ("https://exemplo.eco.br", "exemplo.eco.br"),
                       ("com.br", ""), ("localhost", ""), ("https://192.168.0.10/x", ""), ("", ""), (None, ""), ("uma loja", ""), ("https://[::1", "")):
            self.assertEqual(d(u), sai, u)

    def test_o_dominio_da_loja(self):
        f = self.S._dominio_da_loja
        for nome, link, sai in (("Magalu", "https://www.google.com/shopping/product/1", "magazineluiza.com.br"), ("Magazine Luiza", None, "magazineluiza.com.br"),
                                ("Amazon", None, "amazon.com.br"), ("Amazonas Pneus", None, ""),  # não é a Amazon
                                ("Loja Lume", "https://www.lojalume.com.br/cafe/p", "lojalume.com.br"),
                                ("Loja Lume", "https://www.mercadolivre.com.br/lume/p/MLB1", ""), ("Loja Lume", "https://www.google.com/url?q=lume", ""),
                                ("Loja Lume", "https://www.outracoisa.com.br/cafe", ""), ("Loja Lume", None, ""), ("Loja Lume", "sem endereço", "")):
            self.assertEqual(f(nome, link), sai, (nome, link))

    def test_a_empresa_certa(self):
        S = self.S
        nome = lambda *a: (S._empresa_certa(*a) or {}).get("name")  # noqa: E731
        varias = [empresa("Lume Pneus", "lumepneus.com.br"), empresa("Loja Lume - Lojas Físicas", "www.lojalume.com.br", complaints=9000),
                  empresa("Loja Lume - Loja Online", "https://lojalume.com.br/", complaints=50)]
        self.assertEqual(nome(varias, "Loja Lume", "lojalume.com.br"), "Loja Lume - Loja Online", "do mesmo site, a da loja online")
        self.assertEqual(nome(varias + [empresa("Loja Lume", "lojalume.com.br", complaints=1)], "Loja Lume", "lojalume.com.br"), "Loja Lume", "a do mesmo nome, antes")
        self.assertEqual(nome([empresa("A", "x.com.br", complaints=1), empresa("B", "x.com.br", complaints=7)], "Loja X", "x.com.br"), "B", "a com mais reclamações")
        self.assertIsNone(nome(varias, "Loja Lume", ""), "sem o site e sem o nome igual, nenhuma")
        self.assertEqual(nome([empresa("LOJA LUME", "")], "Loja Lume", "lojalume.com.br"), "LOJA LUME", "o nome igual, sem site para comparar")
        self.assertEqual(nome([empresa("Loja Lume", "lojalume.com")], "Loja Lume", "lojalume.com.br"), "Loja Lume", "o .com da mesma loja")
        self.assertIsNone(nome([empresa("Loja Lume", "lumemoveis.com.br")], "Loja Lume", "lojalume.com.br"), "o nome igual com outro site é outra empresa")
        self.assertIsNone(nome([empresa("Loja Lume"), empresa("Loja Lume")], "Loja Lume", ""), "duas com o mesmo nome: não dá para saber")
        self.assertIsNone(nome([empresa("Loja Lume", link="https://exemplo.com/loja-lume"), None, {"name": "Loja Lume"}], "Loja Lume", ""), "o link tem de ser do Reclame Aqui")
        self.assertIsNone(nome([empresa("Loja Lume", link="javascript://www.reclameaqui.com.br/%0aalert(1)")], "Loja Lume", ""), "e um endereço da internet, que o botão abre")
        self.assertIsNone(nome(None, "Loja Lume", ""))


class Nota(Base):
    def test_pelo_site_e_guardada_por_30_dias(self):
        S = self.S
        self.achadas["magazineluiza.com.br"] = [empresa("Magazine Luiza - Loja Online", "www.magazineluiza.com.br"), empresa("Outra", "outra.com.br")]
        r = S.reclame_aqui("Magalu", "https://www.google.com/shopping/product/1")
        self.assertEqual(r["empresa"], {"nome": "Magazine Luiza - Loja Online", "link": "https://www.reclameaqui.com.br/empresa/magazine-luiza---loja-online/",
                                        "site": "magazineluiza.com.br", "reputacao": "Ótima", "nota": 8.4, "resolve": 90.2, "reclamacoes": 1234})
        self.assertEqual(S.reclame_aqui("Magazine Luiza"), r, "a mesma loja, por outro nome")
        self.assertEqual(self.pedidos, ["magazineluiza.com.br"], "uma consulta só, por 30 dias")
        g = S.ler_json(S.RECLAME_AQUI, {})
        g["magazineluiza.com.br"]["hora"] -= S.RECLAME_TTL
        S.gravar_json(S.RECLAME_AQUI, g)
        S.reclame_aqui("Magalu")
        self.assertEqual(len(self.pedidos), 2, "depois de 30 dias, pergunta de novo")

    def test_pelo_nome_quando_o_site_nao_acha(self):
        S = self.S
        self.achadas["Loja Lume"] = [empresa("Loja Lume", "", reputation_status="ra1000")]
        r = S.reclame_aqui("Loja Lume (loja oficial)", "https://www.lojalume.com.br/p")
        self.assertEqual((r["empresa"]["reputacao"], self.pedidos), ("RA1000", ["lojalume.com.br", "Loja Lume"]))

    def test_sem_certeza_nao_mostra_e_guarda(self):
        S = self.S
        self.achadas["Loja Lume"] = [empresa("Lume Pneus", "lumepneus.com.br")]
        for _ in range(2):
            self.assertIsNone(S.reclame_aqui("Loja Lume")["empresa"])
        self.assertEqual(self.pedidos, ["Loja Lume"], "a que não achou também fica guardada")

    def test_sem_nota_e_status_novo(self):
        S = self.S
        sem = empresa("Loja Lume", "", reputation="Sem reputação", reputation_status="no_index", complaints=0)
        del sem["reputation_score"], sem["solved_rate"]
        self.achadas.update({"Loja Lume": [sem], "Loja Sol": [empresa("Loja Sol", reputation="Outra", reputation_status="novo")],
                             "Loja Lua": [empresa("Loja Lua", reputation=None, reputation_status=None)]})
        self.assertEqual({k: S.reclame_aqui("Loja Lume")["empresa"][k] for k in ("reputacao", "nota", "resolve", "reclamacoes")},
                         {"reputacao": "Sem reputação", "nota": None, "resolve": None, "reclamacoes": 0})
        self.assertEqual((S.reclame_aqui("Loja Sol")["empresa"]["reputacao"], S.reclame_aqui("Loja Lua")["empresa"]["reputacao"]), ("Outra", "Sem reputação"))

    def test_a_que_nao_resolve_nada(self):
        """O 0 é resposta, e é a que mais interessa: não some como o que não veio."""
        S = self.S
        self.achadas["Loja Lume"] = [empresa("Loja Lume", reputation="Não recomendada", reputation_status="not_recommended", reputation_score=0, solved_rate=0.0, complaints=37)]
        e = S.reclame_aqui("Loja Lume")["empresa"]
        self.assertEqual((e["reputacao"], e["nota"], e["resolve"], e["reclamacoes"]), ("Não recomendada", 0, 0, 37))
        self.assertIn("Não recomendada, nota 0 de 10, resolve 0% das reclamações, 37 reclamações.", S.FERR_IMPL["reclame_aqui"]({"loja": "Loja Lume"}, S.ler_config(), {}))

    def test_erros_nao_ficam_guardados(self):
        S = self.S
        self.achadas["Loja Lume"] = {"error": "Your account has run out of searches."}
        with self.assertRaisesRegex(S.ErroSerpApi, "Acabou o limite"):
            S.reclame_aqui("Loja Lume")
        self.achadas["Loja Lume"] = {"error": "Reclame Aqui hasn't returned any results for this query."}
        self.assertIsNone(S.reclame_aqui("Loja Lume")["empresa"], "respondeu que não tem: não é erro")
        S.grava_segredos({})
        with self.assertRaisesRegex(S.ErroSerpApi, "Falta a chave"):
            S.reclame_aqui("Loja Lume")

    def test_as_mais_antigas_saem(self):
        S = self.S
        S.RECLAME_MAX = 2
        for i, n in enumerate(("Loja Um", "Loja Dois", "Loja Tres")):
            S.reclame_aqui(n)
            g = S.ler_json(S.RECLAME_AQUI, {})
            g[S.norm(n)]["hora"] += i
            S.gravar_json(S.RECLAME_AQUI, g)
        self.assertEqual(set(S.ler_json(S.RECLAME_AQUI, {})), {"loja dois", "loja tres"})

    def test_o_comecar_do_zero_e_o_tirar_a_chave_limpam(self):
        S = self.S
        self.config()
        S.reclame_aqui("Loja Lume")
        self.assertTrue(os.path.exists(S.RECLAME_AQUI))
        S.zerar()
        self.assertFalse(os.path.exists(S.RECLAME_AQUI))


class Correria(Base):
    def test_a_ferramenta(self):
        S = self.S
        cfg = self.config(lojas={"adicionar": [{"nome": "Loja Sol", "categoria": "mercados", "site": "https://lojasol.com.br"}]})
        self.assertIn("reclame_aqui", [f["nome"] for f in S.ferramentas_ligadas(cfg)])
        self.assertIs(S.recursos(cfg)["reclame_aqui"], True)
        # o site da loja vem do link de um preço dela, do cadastro ou do que a pessoa diz
        self.ofertas({"categorias": [categoria("online", [("onli-loja-lume", "Loja Lume", None)])],
                      "lista": [{"produto": "Café", "precos": {"onli-loja-lume": {"preco": 20}}, "links": {"onli-loja-lume": "https://www.lojalume.com.br/cafe"}}]})
        self.achadas.update({"lojalume.com.br": [empresa("Loja Lume", "lojalume.com.br")], "lojasol.com.br": [empresa("Loja Sol", "lojasol.com.br", complaints=1, solved_rate=None)],
                             "lojalua.com.br": [empresa("Loja Lua", "lojalua.com.br", reputation_score=None)]})
        self.assertEqual(S.usar_ferramenta("reclame_aqui", {"loja": "Loja Lume"}),
                         "Loja Lume (lojalume.com.br) no Reclame Aqui: Ótima, nota 8,4 de 10, resolve 90,2% das reclamações, 1234 reclamações. "
                         "https://www.reclameaqui.com.br/empresa/loja-lume/")
        self.assertIn("Ótima, nota 8,4 de 10, 1 reclamação. ", S.usar_ferramenta("reclame_aqui", {"loja": "Loja Sol"}))
        self.assertIn("Ótima, resolve 90,2%", S.usar_ferramenta("reclame_aqui", {"loja": "Loja Lua", "site": "lojalua.com.br"}))
        # o site que a pessoa diz vale mesmo sem o nome da loja nele: a nota é a dele, não a da outra de nome igual
        self.achadas.update({"cbstore.com.br": [empresa("Casa Aurora", "cbstore.com.br", reputation="Ruim", reputation_status="bad")],
                             "Casa Aurora": [empresa("Casa Aurora", "casaaurora.com.br")]})
        self.assertIn("Casa Aurora (cbstore.com.br) no Reclame Aqui: Ruim", S.usar_ferramenta("reclame_aqui", {"loja": "Casa Aurora", "site": "https://www.cbstore.com.br/x"}))
        self.assertIn("Casa Aurora (casaaurora.com.br) no Reclame Aqui: Ótima", S.usar_ferramenta("reclame_aqui", {"loja": "Casa Aurora", "site": "https://www.google.com.br/x"}))
        # o marketplace é achado pelo nome, também com outro endereço dito
        self.achadas["magazineluiza.com.br"] = [empresa("Magazine Luiza", "magazineluiza.com.br")]
        self.assertIn("Magazine Luiza (magazineluiza.com.br) no Reclame Aqui", S.usar_ferramenta("reclame_aqui", {"loja": "Magalu", "site": "https://www.magalu.com"}))
        self.assertEqual(S.usar_ferramenta("reclame_aqui", {"loja": "Loja Nenhuma"}), "Não achei a loja Loja Nenhuma no Reclame Aqui com certeza de que é ela.")
        with self.assertRaisesRegex(S.ErroFerramenta, "nome da loja"):
            S.usar_ferramenta("reclame_aqui", {"loja": " "})
        S.grava_segredos({})
        self.assertNotIn("reclame_aqui", [f["nome"] for f in S.ferramentas_ligadas(cfg)], "sem a chave do SerpApi, a ferramenta não aparece")
        with self.assertRaisesRegex(S.ErroFerramenta, "Falta a chave"):
            S.usar_ferramenta("reclame_aqui", {"loja": "Loja Lume"})

    def test_o_comparar_diz_quais_sao_da_internet(self):
        S = self.S
        ent = {"base": {"quantidade": 1, "unidade": "un"}, "precos": {"merc-lume": 20.0, "onli-loja-sol": {"preco": 18.0, "carrinho": True}},
               "links": {"onli-loja-sol": "https://lojasol.com.br/x"}}
        ps = S.comparar_precos(ent, {"merc-lume": "Mercado Lume", "onli-loja-sol": "Loja Sol"}, {"produto": "Café Solar", "rede": "merc-solaris"}, "Mercado Solaris")
        self.assertEqual([(p["loja"], p.get("online"), p.get("fonte")) for p in ps], [("Loja Sol", True, "https://lojasol.com.br/x"), ("Mercado Lume", None, None)])


class Rota(Servidor):
    def test_a_nota_pela_tela(self):
        S = self.S
        self.config(correria=True)
        self.assertIs(self.pede("GET", "/api/estado")[1]["reclame_aqui"], False)
        ferr = lambda: json.load(open(os.path.join(self.pasta, "share", "correria.json"), encoding="utf-8"))["recursos"]["reclame_aqui"]  # noqa: E731
        self.assertIs(ferr(), False)
        st, d = self.pede("POST", "/api/reclame-aqui", {"loja": "Loja Lume"})
        self.assertEqual((st, d["ok"]), (200, False))
        self.assertIn("Falta a chave do SerpApi", d["msg"])
        self.assertEqual(self.pede("PUT", "/api/integracoes", {"serpapi": {"key": "chave-nova"}})[0], 200)
        self.assertIs(self.pede("GET", "/api/estado")[1]["reclame_aqui"], True)
        self.assertIs(ferr(), True, "o CorrerIA fica sabendo na hora")
        self.lojas.rotas["/serpapi"] = lambda p: {"companies": [empresa("Loja Lume", "lojalume.com.br")]}
        st, d = self.pede("POST", "/api/reclame-aqui", {"loja": "Loja Lume", "link": "https://lojalume.com.br/cafe"})
        self.assertEqual((st, d["ok"], d["empresa"]["nota"], d["empresa"]["site"]), (200, True, 8.4, "lojalume.com.br"))
        self.assertNotIn("chave-nova", json.dumps(d))
        for corpo in ({}, {"loja": ""}, {"loja": None}):
            self.assertEqual(self.pede("POST", "/api/reclame-aqui", corpo)[0], 400)
        self.assertTrue(os.path.exists(S.RECLAME_AQUI))
        self.pede("PUT", "/api/integracoes", {"serpapi": None})
        self.assertFalse(os.path.exists(S.RECLAME_AQUI), "sem a chave, as notas guardadas saem")
        self.assertIs(ferr(), False)
