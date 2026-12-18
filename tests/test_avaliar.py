"""1.111.0, o Avaliar (o dono: um botão Avaliar no item e em cada linha dos Similares e do Comparar tamanhos): a IA com a
busca na web procura as avaliações do produto exato; só fica o que tem link; a média pelas avaliações de cada fonte; 3 prós,
3 contras e 3 alertas; o veredito contra o item de agora; «Não achei avaliações desse produto»; guardada 30 dias (o Avaliar
de novo pergunta outra vez); conta no Uso da IA; a ferramenta economia_avaliar_produto do CorrerIA. A IA é de mentira e os
produtos, inventados."""
import json
from datetime import datetime, timedelta, timezone

from apoio import Cenario
from ha_falso import Erro
from test_api_fluxos import Servidor

LEITE, SERRA = "Leite Vaca Feliz 1 L", "Leite Serra Azul 1 L"
L = "https://avaliacoes.exemplo.test/"
RESP = {"fontes": [{"site": "Mercado Livre", "nota": 4.8, "de": 5, "avaliacoes": "1.000 avaliações", "link": L + "ml"},
                   {"site": "Loja Exemplo", "nota": "8,0", "de": 10, "avaliacoes": 250, "link": L + "loja"},
                   {"site": "Sem link", "nota": 5, "avaliacoes": 9999},
                   {"site": "Sem nota nem número", "link": L + "nada"}],
        "pros": [{"texto": "Cremoso", "link": L + "p1"}, {"texto": "Sem link"}, {"texto": "Rende", "link": L + "p2"},
                 {"texto": "Barato", "link": L + "p3"}, {"texto": "Quarto", "link": L + "p4"}],
        "contras": [{"texto": "Tampa vaza", "link": L + "c1"}, "texto solto"],
        "alertas": [{"texto": "Várias reclamações da tampa", "link": "ftp://errado"}, {"texto": "Embalagem amassa", "link": L + "a1"}],
        "veredito": {"comparado": "melhor", "texto": "Vale a pena."}}


class Limpeza(Cenario):
    def test_so_fica_o_que_tem_link(self):
        S = self.S
        d = S.limpa_avaliacao(RESP, LEITE)
        self.assertEqual([(f["site"], f["nota"], f["avaliacoes"]) for f in d["fontes"]], [("Mercado Livre", 4.8, 1000), ("Loja Exemplo", 4.0, 250)])
        self.assertEqual(d["media"], round((4.8 * 1000 + 4.0 * 250) / 1250, 1))
        self.assertEqual(d["total"], 1250)
        self.assertEqual([p["texto"] for p in d["pros"]], ["Cremoso", "Rende", "Barato"], "sem link sai; no máximo 3")
        self.assertEqual([p["texto"] for p in d["contras"]], ["Tampa vaza"])
        self.assertEqual([p["texto"] for p in d["alertas"]], ["Embalagem amassa"], "um link que não é da web sai")
        self.assertEqual(d["veredito"], {"comparado": "", "texto": "Vale a pena.", "link": L + "ml"}, "sem o item de agora, sem comparação; o link da primeira fonte")
        self.assertFalse(d["nada"])
        c = S.limpa_avaliacao(RESP, SERRA, LEITE)
        self.assertEqual((c["veredito"]["comparado"], c["atual"]), ("melhor", LEITE))
        n = S.limpa_avaliacao({"fontes": [{"site": "X", "nota": 4}], "pros": [{"texto": "sem link"}], "veredito": {"texto": "bom", "link": L}}, LEITE)
        self.assertEqual((n["nada"], n["veredito"], n["media"]), (True, None, None))
        self.assertTrue(S.limpa_avaliacao({"nada": True}, LEITE)["nada"])
        self.assertIsNone(S._qtd_avaliacoes(True))
        self.assertIsNone(S._qtd_avaliacoes(-3))
        self.assertIsNone(S._qtd_avaliacoes("nenhuma"))
        self.assertEqual(S.tipo_uso("EconomIA: Avaliar um produto pelas avaliações"), "avaliar")


class Avaliar(Cenario):
    def pronta(self, produto, atual=None):
        return self.espera(lambda: self.S.estado_avaliacao(produto, atual)["estado"] in ("pronto", "erro") and self.S.estado_avaliacao(produto, atual), msg="a avaliação não terminou")

    def test_guarda_30_dias_e_de_novo(self):
        S, ha = self.S, self.ha
        self.config()
        ha.responde_ia("Avaliar um produto", RESP)
        self.assertEqual(S.estado_avaliacao(LEITE)["estado"], "novo")
        st, d = S.pedir_avaliacao(LEITE)
        self.assertEqual((st, d["estado"]), (202, "buscando"))
        d = self.pronta(LEITE)
        self.assertEqual((d["estado"], d["media"], len(d["pros"])), ("pronto", 4.6, 3))
        self.assertEqual(len(ha.chamadas_ia), 1)
        instr = ha.chamadas_ia[0]["instructions"]
        for trecho in (LEITE, "Reclame Aqui", "Mercado Livre", "Amazon", "link", "sem_busca", "Vale a pena"):
            self.assertIn(trecho, instr)
        self.assertEqual(ha.chamadas_ia[0]["task_name"], "EconomIA: Avaliar um produto pelas avaliações")
        self.assertIn("avaliar", json.dumps(S.uso_resumo(), ensure_ascii=False), "conta no Uso da IA")
        # guardada: sem chamar a IA de novo
        self.assertEqual(S.pedir_avaliacao(LEITE)[0], 200)
        self.assertEqual(len(ha.chamadas_ia), 1)
        # o Avaliar de novo pergunta outra vez
        self.assertEqual(S.pedir_avaliacao(LEITE, de_novo=True)[0], 202)
        self.espera(lambda: len(ha.chamadas_ia) == 2 and S.estado_avaliacao(LEITE)["estado"] == "pronto")
        # depois de 30 dias, vale perguntar de novo
        tudo = S.ler_json(S.AVALIACOES)
        tudo[S.chave_avaliacao(LEITE)]["em"] = (datetime.now(timezone.utc) - timedelta(days=31)).isoformat()
        S.gravar_json(S.AVALIACOES, tudo)
        self.assertEqual(S.estado_avaliacao(LEITE)["estado"], "novo")
        tudo[S.chave_avaliacao(LEITE)]["em"] = "não é data"
        S.gravar_json(S.AVALIACOES, tudo)
        self.assertIsNone(S.avaliacao_guardada(LEITE))

    def test_contra_o_item_de_agora(self):
        S, ha = self.S, self.ha
        self.config()
        ha.responde_ia("Avaliar um produto", RESP)
        self.assertEqual(S.pedir_avaliacao(SERRA, LEITE)[0], 202)
        d = self.pronta(SERRA, LEITE)
        self.assertEqual((d["veredito"]["comparado"], d["atual"]), ("melhor", LEITE))
        self.assertIn("compare com o item de agora da lista, «" + LEITE + "»", ha.chamadas_ia[0]["instructions"])
        self.assertEqual(S.estado_avaliacao(SERRA)["estado"], "novo", "sem o item de agora é outra avaliação")
        # o item igual ao produto: sem comparação
        st, d = S.pedir_avaliacao(LEITE, " leite vaca  feliz 1 l ")
        self.assertNotIn("atual", d)
        self.pronta(LEITE)
        self.assertEqual(S.chave_avaliacao(LEITE, LEITE), S.chave_avaliacao(LEITE))

    def test_nada_e_os_erros(self):
        S, ha = self.S, self.ha
        self.config()
        self.assertEqual(S.pedir_avaliacao(" x "), (400, {"erro": "Mande o produto."}))
        ha.responde_ia("Avaliar um produto", {"nada": True}, vezes=1)
        S.pedir_avaliacao(LEITE)
        d = self.pronta(LEITE)
        self.assertTrue(d["nada"])
        self.assertEqual(S.NAO_ACHEI_AVALIACAO, "Não achei avaliações desse produto.")
        # a IA sem a busca na web
        ha.responde_ia("Avaliar um produto", {"erro": "sem_busca"}, vezes=1)
        S.pedir_avaliacao(SERRA)
        d = self.pronta(SERRA)
        self.assertEqual(d["estado"], "erro")
        self.assertIn("A IA escolhida não usou a busca na web", d["msg"])
        # texto solto, sem o JSON
        ha.responde_ia("Avaliar um produto", "Achei que é bom.", vezes=1)
        S.pedir_avaliacao(SERRA, de_novo=True)
        self.espera(lambda: S.estado_avaliacao(SERRA).get("msg") == "A IA não respondeu do jeito esperado. Tente de novo.")
        # a IA falhou depois de uma guardada: fica a guardada, com o porquê
        ha.responde_ia("Avaliar um produto", Erro(500, "falhou"), vezes=1)
        S.pedir_avaliacao(LEITE, de_novo=True)
        d = self.espera(lambda: S.estado_avaliacao(LEITE).get("erro") and S.estado_avaliacao(LEITE))
        self.assertEqual(d["estado"], "pronto")
        # um erro qualquer no meio: a janela não fica girando
        orig = S.limpa_avaliacao
        S.limpa_avaliacao = lambda *a: 1 / 0
        try:
            ha.responde_ia("Avaliar um produto", RESP, vezes=1)
            S.pedir_avaliacao("Sabão Brilhex 1 kg")
            d = self.pronta("Sabão Brilhex 1 kg")
            self.assertEqual((d["estado"], d["msg"]), ("erro", "A avaliação falhou. Tente de novo."))
        finally:
            S.limpa_avaliacao = orig
        # a IA desligada: nem pede
        antes = len(ha.chamadas_ia)
        self.config(usar_ia=False)
        self.assertEqual(S.pedir_avaliacao("Detergente Brilhex 500 ml"), (400, {"erro": S.IA_DESLIGADA}))
        with self.assertRaises(S.ErroBusca):
            S.avaliar_agora("Detergente Brilhex 500 ml")
        self.assertEqual(len(ha.chamadas_ia), antes)

    def test_buscando_nao_pede_duas_vezes(self):
        S = self.S
        self.config()
        with S._AVALIA_TRAVA:
            S.AVALIANDO[S.chave_avaliacao(LEITE)] = {"estado": "buscando"}
        try:
            self.assertEqual(S.pedir_avaliacao(LEITE, de_novo=True), (202, {"produto": LEITE, "estado": "buscando"}))
            self.assertEqual(self.ha.chamadas_ia, [])
        finally:
            S.AVALIANDO.clear()


class Ferramenta(Cenario):
    def test_economia_avaliar_produto(self):
        S, ha = self.S, self.ha
        cfg = self.config()
        ha.responde_ia("Avaliar um produto", RESP)
        d = json.loads(S._ferr_avaliar({"produto": SERRA, "comparar_com": LEITE}, cfg, {}))
        self.assertEqual((d["produto"], d["atual"], d["veredito"]["comparado"], d["media"]), (SERRA, LEITE, "melhor", 4.6))
        self.assertNotIn("nada", d)
        S._ferr_avaliar({"produto": SERRA, "comparar_com": LEITE}, cfg, {})
        self.assertEqual(len(ha.chamadas_ia), 1, "a guardada")
        S._ferr_avaliar({"produto": SERRA, "comparar_com": SERRA, "de_novo": True}, cfg, {})
        self.assertEqual(len(ha.chamadas_ia), 2)
        ha.responde_ia("Avaliar um produto", {"nada": True}, vezes=1)
        ha.regras_ia.insert(0, ha.regras_ia.pop())
        self.assertEqual(S._ferr_avaliar({"produto": LEITE}, cfg, {}), "Não achei avaliações desse produto.")
        ha.responde_ia("Avaliar um produto", Erro(500, "falhou"), vezes=1)
        ha.regras_ia.insert(0, ha.regras_ia.pop())
        with self.assertRaises(S.ErroFerramenta):
            S._ferr_avaliar({"produto": "Café Serra Azul 500 g"}, cfg, {})
        with self.assertRaises(S.ErroFerramenta):
            S._ferr_avaliar({"produto": "x"}, cfg, {})
        sem = self.config(usar_ia=False)
        with self.assertRaises(S.ErroFerramenta):
            S._ferr_avaliar({"produto": LEITE}, sem, {})
        self.assertNotIn("avaliar_produto", [f["nome"] for f in S.ferramentas_ligadas(sem)])
        self.assertIn("avaliar_produto", [f["nome"] for f in S.ferramentas_ligadas(cfg)])


class Rotas(Servidor):
    def test_rotas(self):
        self.config()
        self.ha.responde_ia("Avaliar um produto", RESP)
        self.assertEqual(self.pede("GET", "/api/avaliar?produto=x"), (200, {"erro": "Mande o produto."}))
        self.assertEqual(self.pede("GET", "/api/avaliar?produto=" + LEITE.replace(" ", "%20"))[1]["estado"], "novo")
        st, d = self.pede("POST", "/api/avaliar", {"produto": LEITE, "atual": SERRA})
        self.assertEqual((st, d["estado"], d["atual"]), (202, "buscando", SERRA))
        self.espera("/api/avaliar?produto=" + LEITE.replace(" ", "%20") + "&atual=" + SERRA.replace(" ", "%20"), lambda d: d["estado"] == "pronto")
        st, d = self.pede("POST", "/api/avaliar", {"produto": LEITE, "atual": SERRA})
        self.assertEqual((st, d["estado"], d["media"]), (200, "pronto", 4.6))
        self.assertEqual(self.pede("POST", "/api/avaliar", {"produto": ""})[0], 400)
        self.assertEqual(self.pede("POST", "/api/avaliar", bruto=b"{")[0], 400)
