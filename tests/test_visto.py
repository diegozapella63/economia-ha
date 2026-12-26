"""1.153.0 (EC-R44): o dia em que o preço foi visto («visto em 21/12»), quando ele não veio na última busca, e a loja que parou de
responder («Sem resposta desde 20/12», em Mais › Lojas). As datas e as lojas são de mentira."""
import types
import unittest

from apoio import Cenario, categoria, prod
from test_api_fluxos import Servidor

ITENS = [{"produto": "Café Pilão 500 g"}, {"produto": "Leite integral 1 L"}]


class SemResposta(Cenario):
    """A loja que não responde em duas buscas seguidas ou mais, e o dia da primeira."""

    def setUp(self):
        super().setUp()
        S = self.S
        S.time = types.SimpleNamespace(time=S.time.time, sleep=lambda s: None, monotonic=S.time.monotonic)
        self.lojas.catalogo["giassi"] = [prod("Café Pilão Tradicional 500g", 19.90, "Mercearia/Café"), prod("Leite Integral Tirol 1L", 5.49, "Laticínios/Leite")]
        self.lojas.catalogo["angeloni"] = [prod("Café Pilão Tradicional 500g", 18.50, "Mercearia/Café")]
        self.config(usar_ia=False, categorias=["mercados"], lista=ITENS)

    def fora(self, *quais):
        de_verdade = type(self.lojas)._get
        self.lojas._get = lambda h: h._out({"erro": 1}, 500) if any(f"/{q}/" in h.path for q in quais) else de_verdade(self.lojas, h)

    def busca(self, dia, como=None):
        self.S.hoje_br = lambda: dia
        (como or self.S.buscar)()
        return self.S.sem_resposta()

    def test_a_partir_da_segunda_e_com_o_dia_da_primeira(self):
        S = self.S
        self.assertEqual(self.busca("2026-12-19"), {})
        self.fora("giassi")
        self.assertEqual(self.busca("2026-12-20"), {}, "uma vez só pode ter sido um soluço")
        self.assertEqual(S.ler_json(S.MUDAS_FILE), {"giassi": {"desde": "2026-12-20", "vezes": 1, "em": "2026-12-20"}})
        self.assertEqual(self.busca("2026-12-21"), {"giassi": "2026-12-20"})
        self.assertEqual(self.busca("2026-12-23"), {"giassi": "2026-12-20"}, "o dia da primeira continua")
        self.assertEqual(S.ler_json(S.MUDAS_FILE)["giassi"]["vezes"], 3)
        self.fora()
        self.assertEqual(self.busca("2026-12-24"), {}, "respondeu: sai")
        self.assertEqual(S.ler_json(S.MUDAS_FILE), {})

    def test_a_que_respondeu_por_um_item_nao_e_muda(self):
        orig, n = self.S.busca_vtex, []

        def soluca(k, *a):
            n.append(k)
            if k == "giassi" and n.count(k) > 1:
                raise OSError("caiu")
            return orig(k, *a)
        self.S.busca_vtex = soluca
        for dia in ("2026-12-20", "2026-12-21"):
            n.clear()
            self.assertEqual(self.busca(dia), {})
        self.assertGreater(n.count("giassi"), 1)

    def test_a_internet_da_casa_nao_conta(self):
        self.fora("giassi", "angeloni")
        for dia in ("2026-12-20", "2026-12-21"):
            self.assertEqual(self.busca(dia), {}, "nenhuma respondeu: foi a internet")
        self.assertIsNone(self.S.ler_json(self.S.MUDAS_FILE))

    def test_a_internet_fora_com_respostas_guardadas(self):
        """A Amazon «responde» do que ficou guardado de manhã: não prova que a internet da casa está de pé."""
        S = self.S

        def anota(dia, rede=False):
            S.zera_consulta()
            for loja, ok in (("Giassi", False), ("Angeloni", False), ("Amazon", True)):
                S._consultou("Café", loja, ok)
            S._conta_fonte(False)
            if rede:  # uma consulta de verdade ao SerpApi, respondida agora
                S.serpapi_pede(S.SERPAPI_API, {"engine": "amazon", "k": "café"})
            S.hoje_br = lambda: dia
            S.anota_mudas()
            return S.sem_resposta()
        self.lojas.rotas["/serpapi"] = lambda p: {"organic_results": []}
        for dia in ("2026-12-20", "2026-12-21"):
            self.assertEqual(anota(dia), {})
        self.assertIsNone(S.ler_json(S.MUDAS_FILE))
        anota("2026-12-22", rede=True)
        self.assertEqual(anota("2026-12-23", rede=True), {"giassi": "2026-12-22", "angeloni": "2026-12-22"}, "a internet está de pé: são as lojas")

    def test_o_marketplace_que_saiu_da_api(self):
        """Sem a chave ou com a opção desligada, quem procura na Amazon é a IA: o aviso de antes não fica 30 dias."""
        S = self.S
        S.gravar_json(S.MUDAS_FILE, {n: {"desde": "2026-12-20", "vezes": 2, "em": "2026-12-21"} for n in ("amazon", "giassi")})
        self.assertEqual(S.sem_resposta(), {"giassi": "2026-12-20"})
        S.grava_segredos({"serpapi": {"key": "k"}})
        self.assertEqual(S.sem_resposta(), {"amazon": "2026-12-20", "giassi": "2026-12-20"})
        S.grava_segredos({"serpapi": {"key": "k", "amazon": False}})
        self.assertEqual(S.sem_resposta(), {"giassi": "2026-12-20"})
        # com a busca do site dela, o app continua perguntando: o aviso fica
        S.gravar_json(S.LOJAS_SITE, {"https://www.amazon.com.br": {"nome": "Amazon", "marketplace": True, "busca": "/s?k={q}"}})
        self.assertEqual(S.sem_resposta(), {"amazon": "2026-12-20", "giassi": "2026-12-20"})

    def test_uma_loja_so(self):
        """Só uma loja perguntada: não há com quem comparar, e o que se sabe é que ela não respondeu."""
        S = self.S
        for dia in ("2026-12-20", "2026-12-21"):
            S.zera_consulta()
            S._consultou("Café", "Giassi", False)
            S.hoje_br = lambda dia=dia: dia
            S.anota_mudas()
        self.assertEqual(S.sem_resposta(), {"giassi": "2026-12-20"})

    def test_o_buscar_de_um_item_o_comparar_e_as_marcas_contam(self):
        S = self.S
        self.busca("2026-12-19")
        self.fora("giassi")
        self.assertEqual(self.busca("2026-12-20", lambda: S.buscar_itens(["Café Pilão 500 g"])), {})
        self.assertEqual(self.busca("2026-12-21", lambda: S.buscar_itens(["Leite integral 1 L"])), {"giassi": "2026-12-20"})
        of = S.ler_json(S.OFERTAS)
        of["categorias"][0]["ofertas"] = [{"id": "o-cafe", "rede": "merc-angeloni", "produto": "Café Pilão 500 g", "preco_oferta": 17.0}]
        S.gravar_json(S.OFERTAS, of)
        self.busca("2026-12-22", lambda: S.comparar_oferta("o-cafe"))
        self.assertEqual(S.ler_json(S.MUDAS_FILE)["giassi"], {"desde": "2026-12-20", "vezes": 3, "em": "2026-12-22"})
        self.fora()
        self.assertEqual(self.busca("2026-12-23", lambda: S.buscar_marcas("Café")), {}, "as marcas perguntam às mesmas lojas")

    def test_as_marcas_com_a_loja_fora(self):
        self.fora("giassi")
        for dia, tem in (("2026-12-20", {}), ("2026-12-21", {"giassi": "2026-12-20"})):
            self.assertEqual(self.busca(dia, lambda: self.S.buscar_marcas("Café")), tem)

    def test_a_que_ninguem_mais_pergunta_sai_depois_de_30_dias(self):
        S = self.S
        S.gravar_json(S.MUDAS_FILE, {"mercado solaris": {"desde": "2026-11-01", "vezes": 4, "em": "2026-11-24"},
                                     "mercado lume": {"desde": "2026-11-20", "vezes": 2, "em": "2026-11-25"}})
        self.assertEqual(self.busca("2026-12-25"), {"mercado lume": "2026-11-20"})
        self.assertEqual(set(S.ler_json(S.MUDAS_FILE)), {"mercado lume"})

    def test_so_no_fim_de_uma_busca(self):
        """O fim de outra coisa (Encontrar lojas) não conta de novo a busca de antes; e o disco cheio não prende a busca."""
        S = self.S
        self.fora("giassi")
        self.busca("2026-12-20")
        S.anota_mudas()
        self.assertEqual(S.ler_json(S.MUDAS_FILE)["giassi"]["vezes"], 1)
        grava = S.gravar_json

        def cheio(path, *a, **k):
            if path == S.MUDAS_FILE:
                raise OSError("disco cheio")
            return grava(path, *a, **k)
        S.gravar_json = cheio
        self.busca("2026-12-21")
        self.assertFalse(S.BUSCA["rodando"])
        self.assertIn("lojas sem resposta: disco cheio", self.log)

    def test_o_teste_que_achou_o_preco_tira(self):
        S = self.S
        mudas = {"giassi": {"desde": "2026-12-20", "vezes": 2, "em": "2026-12-21"}, "amazon": {"desde": "2026-12-20", "vezes": 2, "em": "2026-12-21"}}
        S.gravar_json(S.MUDAS_FILE, mudas)
        S.grava_segredos({"serpapi": {"key": "k"}})
        S.voltou_a_responder({"Giassi": {"como": "ia", "exemplo": None}, "Amazon": {"como": "nenhum", "exemplo": None}, "Mercado Lume": {"como": "site", "exemplo": "Café por R$ 9,90"}})
        self.assertEqual(S.ler_json(S.MUDAS_FILE), mudas, "a IA e o que não achou não provam nada")
        S.voltou_a_responder({"Giassi": {"como": "site", "exemplo": "Café por R$ 19,90"}})
        self.assertEqual(S.sem_resposta(), {"amazon": "2026-12-20"})


class Visto(Cenario):
    """O preço que não veio na última busca leva o dia dele, também no CorrerIA."""

    def of(self, **vistos):
        return {"versao": 2, "gerado_em": "2026-12-23T01:30:00+00:00", "categorias": [categoria("mercados", [("solaris", "Mercado Solaris", 0.8), ("lume", "Mercado Lume", 1.2)])],
                "lista": [{"produto": "Café Pilão 500 g", "precos": {"solaris": 18.0, "lume": 21.0}, "base": {"quantidade": 0.5, "unidade": "kg"},
                           "vistos": {r: {"em": em, "via": "site"} for r, em in vistos.items()}}]}

    def test_a_conta(self):
        S = self.S
        antes = lambda of: S.vistos_antes(of["lista"][0], of["gerado_em"])
        # 01:30 em UTC é o dia 22, às 22:30, no Brasil
        self.assertEqual(antes(self.of(solaris="2026-12-21T12:00:00+00:00", lume="2026-12-23T01:30:00+00:00")), {"solaris": "2026-12-21"})
        self.assertEqual(antes(self.of(solaris="2026-12-22T12:00:00+00:00", lume="2026-12-23T01:30:00+00:00")), {}, "no mesmo dia: nada")
        # a busca só do item, depois da de todos: o outro preço é de antes
        self.assertEqual(antes(self.of(solaris="2026-12-23T01:30:00+00:00", lume="2026-12-24T12:00:00+00:00")), {"solaris": "2026-12-22"})
        # a busca que passa da meia-noite é uma só
        self.assertEqual(S.vistos_antes({"vistos": {"a": {"em": "2026-12-23T02:40:00+00:00"}, "b": {"em": "2026-12-23T03:20:00+00:00"}}}), {})
        self.assertEqual((S.vistos_antes({}), S.vistos_antes({"vistos": {"a": {}, "b": None}}, "ontem")), ({}, {}))

    def test_no_correria(self):
        S = self.S
        self.config(correria={"ligado": True}, categorias=["mercados"], lista=[{"produto": "Café Pilão 500 g"}])
        self.ofertas(self.of(solaris="2026-12-21T12:00:00+00:00", lume="2026-12-23T01:30:00+00:00"))
        t = S.usar_ferramenta("lista", {}, "Claude")
        self.assertIn("mais barato no Mercado Solaris, R$ 18,00, visto em 21/12 (Mercado Lume R$ 21,00)", t)
        self.ofertas(self.of(solaris="2026-12-23T01:30:00+00:00", lume="2026-12-21T12:00:00+00:00"))
        self.assertIn("mais barato no Mercado Solaris, R$ 18,00 (Mercado Lume R$ 21,00 visto em 21/12)", S.usar_ferramenta("lista", {}, "Claude"))
        self.assertNotIn("sem resposta", S.usar_ferramenta("lojas", {}, "Claude"))
        S.gravar_json(S.MUDAS_FILE, {"mercado lume": {"desde": "2026-12-20", "vezes": 2, "em": "2026-12-22"}, "mercado solaris": {"desde": "2026-12-22", "vezes": 1, "em": "2026-12-22"}})
        t = S.usar_ferramenta("lojas", {}, "Claude")
        self.assertRegex(t, r"- Mercado Lume \([^)]*\): sem resposta desde 20/12\n?")
        self.assertEqual(t.count("sem resposta"), 1, "uma busca só não conta")
        self.config(correria={"ligado": True}, categorias=["mercados"], lista=[{"produto": "Café Pilão 500 g"}], lojas={"ignorar": ["lume"]})
        t = S.usar_ferramenta("lojas", {}, "Claude")
        self.assertIn("Inativas (1):\n- Mercado Lume", t)
        self.assertNotIn("sem resposta", t, "a inativa ninguém pergunta")

    def test_em_todo_lugar_que_mostra_a_lista(self):
        S = self.S
        cfg = self.config(correria={"ligado": True}, categorias=["mercados"], lista=[{"produto": "Café Pilão 500 g"}])
        velho = self.of(solaris="2026-12-21T12:00:00+00:00", lume="2026-12-23T01:30:00+00:00")
        novo = self.of(solaris="2026-12-23T01:30:00+00:00", lume="2026-12-23T01:30:00+00:00")
        for of, tem in ((velho, True), (novo, False)):
            self.ofertas(of)
            t = {"o agora do CorrerIA": S.usar_ferramenta("agora", {}, "Claude"), "o roteiro": S.usar_ferramenta("roteiro", {}, "Claude"),
                 "a Conversa": S.contexto_chat("lista", cfg, of), "o Exportar": S.exportar("json")[0].decode("utf-8")}
            acha = {"o agora do CorrerIA": "R$ 18,00 · Mercado Solaris · visto em 21/12", "o roteiro": "Alguns preços são de antes da última busca",
                    "a Conversa": "R$ 18,00, visto em 21/12", "o Exportar": '"visto": "2026-12-21"'}
            self.assertEqual({k: acha[k] in t[k] for k in t}, dict.fromkeys(t, tem))
            self.assertEqual("; os com «visto em» são de antes dela." in t["a Conversa"], tem)
            self.assertEqual(S.dados_graficos(cfg, of)["lista"], [{"produto": "Café Pilão 500 g", "loja": "Mercado Solaris", "preco": 18.0, **({"visto": "2026-12-21"} if tem else {})}])

    def test_o_historico_e_o_aviso_so_com_o_preco_do_dia(self):
        """O Giassi não respondeu e o preço dele ficou: não é o preço de hoje, não puxa a média e não «baixou»."""
        S = self.S
        cfg = self.config(categorias=["mercados"], lista=[{"produto": "Café Pilão 500 g"}])
        S.gravar_json(S.PRECOS_DIA, {"cafe pilao 500 g": {"nome": "Café Pilão 500 g", "dias": {f"2026-12-{d}": [21.0, "Mercado Lume"] for d in (18, 19, 20)}}})
        of = self.of(solaris="2026-12-21T12:00:00+00:00", lume="2026-12-23T01:30:00+00:00")
        of["lista"][0]["precos"]["solaris"] = 10.0
        S.hoje_br = lambda: "2026-12-22"
        self.assertEqual(S.abaixo_da_media(cfg, of), ([], {"cafe pilao 500 g"}), "o de agora é o do Lume, na média")
        self.assertTrue(S.anotar_precos(cfg, of, "2026-12-22"))
        self.assertEqual(S.ler_json(S.PRECOS_DIA)["cafe pilao 500 g"]["dias"]["2026-12-22"], [21.0, "Mercado Lume"])
        self.assertFalse(S.anotar_precos(cfg, of, "2026-12-24"), "nada foi visto no dia 24")
        of["lista"][0]["vistos"]["solaris"]["em"] = "2026-12-23T01:30:00+00:00"
        self.assertEqual([(x["loja"], x["preco"]) for x in S.abaixo_da_media(cfg, of)[0]], [("Mercado Solaris", 10.0)], "respondeu agora: baixou")
        self.assertTrue(S.anotar_precos(cfg, of, "2026-12-22"))
        self.assertEqual(S.ler_json(S.PRECOS_DIA)["cafe pilao 500 g"]["dias"]["2026-12-22"][:2], [10.0, "Mercado Solaris"])

    def test_a_loja_que_so_tem_outro_tamanho_tambem_tem_o_dia(self):
        S = self.S
        cfg = {"lista": [{"produto": "Café Pilão 500 g"}], "lojas": {"manter": [], "adicionar": []}, "raio_km": 2}
        bruto = {"_via": "site", "lojas": [], "ofertas": [], "lista": [{"item": 1, "base": {"quantidade": 0.5, "unidade": "kg"},
                 "precos": [{"rede": "Mercado Solaris", "preco": 18.0}], "tamanhos": [{"rede": "Mercado Lume", "quantidade": 1, "preco": 34.0}]}]}
        _, parcial = S.normalizar("mercados", bruto, cfg)
        ent = parcial["Café Pilão 500 g"]
        self.assertEqual([t["rede"] for t in ent["tamanhos"]], ["merc-mercado-lume"])
        self.assertEqual(set(ent["vistos"]), {"merc-mercado-solaris", "merc-mercado-lume"})
        out = S.item_ofertas("Café Pilão 500 g", ent, {})
        self.assertEqual(set(out["vistos"]), {"merc-mercado-solaris", "merc-mercado-lume"}, "o dia vai para a página")
        ent["tamanhos"] = []
        self.assertEqual(set(S.item_ofertas("Café Pilão 500 g", ent, {})["vistos"]), {"merc-mercado-solaris"}, "sem o preço, sem o dia")

    def test_juntar_os_dias(self):
        S = self.S
        v = lambda d: {"em": f"2026-12-{d}T10:00:00+00:00", "via": "site"}
        meio, quilo = {"quantidade": 0.5, "unidade": "kg"}, {"quantidade": 1, "unidade": "kg"}
        dest = {"base": meio, "precos": {"a": 18.0}, "tamanhos": [], "links": {}, "vistos": {"a": v(20)}}
        # a mesma loja, noutro tipo, só com outro tamanho: o dia do preço no tamanho de sempre não muda
        S.juntar_item(dest, {"base": meio, "precos": {"b": 19.0}, "tamanhos": [{"rede": "a", "quantidade": 1, "preco": 30.0}], "links": {}, "vistos": {"a": v(23), "b": v(23)}})
        self.assertEqual({r: x["em"][8:10] for r, x in dest["vistos"].items()}, {"a": "20", "b": "23"})
        # a que usou outro tamanho como base vira tamanho e leva o dia dela
        S.juntar_item(dest, {"base": quilo, "precos": {"c": 33.0, "a": 31.0}, "tamanhos": [], "links": {}, "vistos": {"c": v(24), "a": v(24)}})
        self.assertEqual({r: x["em"][8:10] for r, x in dest["vistos"].items()}, {"a": "20", "b": "23", "c": "24"})


class NoEstado(Servidor):
    def test_o_estado_diz_e_o_zero_apaga(self):
        S = self.S
        st, d = self.pede("GET", "/api/estado")
        self.assertEqual((st, d["sem_resposta"]), (200, {}))
        S.gravar_json(S.MUDAS_FILE, {"mercado lume": {"desde": "2026-12-20", "vezes": 2, "em": "2026-12-22"}, "mercado solaris": {"desde": "2026-12-22", "vezes": 1, "em": "2026-12-22"}})
        self.assertEqual(self.pede("GET", "/api/estado")[1]["sem_resposta"], {"mercado lume": "2026-12-20"})
        S.zerar()
        self.assertEqual(self.pede("GET", "/api/estado")[1]["sem_resposta"], {}, "Começar do zero")


if __name__ == "__main__":
    unittest.main()
