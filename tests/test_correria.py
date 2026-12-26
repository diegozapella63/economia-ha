"""CorrerIA (o WhatsApp, o Claude e o Gemini) usando o EconomIA pelas ferramentas: o arquivo share/economia/correria.json
(só ligado, permissão do dono, chave própria guardada), a rota /api/integracao/ferramentas (chave, desligado, 404, 400),
cada ferramenta (lista, preço, ofertas, cupons, pôr e tirar da lista, compra e, 1.46.1, a Reposição) com as regras da tela (histórico, nomes
parecidos), o diário que junta a gravação da página com revisão velha, o aviso "pela CorrerIA" e as lojas desligadas em
Online (o marketplace fora da busca e os mercados da região), que não entram nas ofertas."""
import json
import os
import stat
import time
import unittest.mock

from apoio import Cenario, categoria
from test_api_fluxos import Servidor

HOJE = "2026-11-02"

OFERTAS = {"versao": 2, "gerado_em": "2026-11-01T09:00:00-03:00", "categorias": [
    categoria("mercados", [("giassi", "Giassi", 1.0), ("angeloni", "Angeloni", 1.5)],
              ofertas=[{"id": "g1", "rede": "giassi", "produto": "Picanha kg", "preco_normal": 89.9, "preco_oferta": 59.9},
                       {"id": "g2", "rede": "giassi", "produto": "Café Pilão 500 g", "preco_normal": 22.9, "preco_oferta": 19.9},
                       {"id": "a1", "rede": "angeloni", "produto": "Cerveja lata", "preco_normal": 4.0, "preco_oferta": 2.0, "tipo": "clube",
                        "valido_ate": "2026-11-10"},
                       {"id": "a2", "rede": "angeloni", "produto": "Oferta escondida", "preco_normal": 10.0, "preco_oferta": 1.0}],
              cupons=[{"rede": "giassi", "codigo": "VALE10", "beneficio": "R$ 10 de desconto", "condicao": "acima de R$ 150",
                       "valido_ate": "2026-11-30", "status": "confirmado"},
                      {"rede": "giassi", "codigo": "VELHO", "beneficio": "Cupom vencido", "valido_ate": "2026-10-01", "status": "confirmado"}]),
    categoria("online", [("ml", "Mercado Livre", None), ("amazon", "Amazon", None), ("bistek", "Bistek", None, {"regional": True})],
              ofertas=[{"id": "m1", "rede": "ml", "produto": "Detergente Finish 1 kg", "preco_normal": 98.99, "preco_oferta": 48.86, "frete": 15.9},
                       {"id": "z1", "rede": "amazon", "produto": "Café Melitta 500 g", "preco_normal": 25.0, "preco_oferta": 20.0, "frete": 0},
                       {"id": "b1", "rede": "bistek", "produto": "Arroz 5 kg", "preco_normal": 30.0, "preco_oferta": 24.9}])],
    "lista": [{"produto": "Café Pilão 500 g", "precos": {"giassi": 19.9, "angeloni": 21.5}}, {"produto": "Leite integral", "precos": {}}]}


def lista_cfg():
    return [{"produto": "Café Pilão 500 g", "compras": ["2026-10-05", "2026-10-19"]}, {"produto": "Leite integral", "compras": []},
            {"produto": "Leite desnatado", "compras": []}]


class Ferramentas(Cenario):
    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: HOJE
        self.prepara()

    def prepara(self, **kw):
        cfg = dict(categorias=["mercados", "online"], raio_km=2, lista=lista_cfg(), ocultas=["a2"], correria=True,
                   historico=[{"produto": "Sabonete Dove", "compras": ["2026-09-01", "2026-10-01"], "saiu": "2026-10-02", "ean": "7891150037356"}],
                   cupons_meus=[{"id": "m1", "rede": "giassi", "beneficio": "20% em Colgate", "valido_ate": "2026-12-01"}],
                   online={"marketplaces": ["mercadolivre"], "mercados_entrega": False})
        cfg.update(kw)
        self.config(**cfg)
        self.ofertas(OFERTAS)

    def usa(self, _nome, **a):
        return self.S.usar_ferramenta(_nome, a, "Claude")

    def test_ler_arquivo_a_foto_da_conversa_lida_como_lista(self):
        """1.50.0: a foto que a pessoa mandou no CorrerIA, lida pela IA daqui (o Ler com IA da lista); nada entra na lista."""
        import base64
        S = self.S
        f = next(x for x in S.FERRAMENTAS_CORRERIA if x["nome"] == "ler_arquivo")
        self.assertEqual((f["grava"], f["apaga"], f["anexo"]), (False, False, ["image/jpeg", "image/png", "image/webp"]))
        foto = {"tipo": "image/jpeg", "nome": "lista.jpg", "b64": "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8" + b"x" * 50).decode()}
        antes = json.dumps(S.ler_config().get("lista"), sort_keys=True)
        self.ha.responde_ia("foto ou mensagem", {"itens": [{"produto": "leite integral", "quantidade": "2"}, {"produto": "Sabão em pó", "obs": "o grande"}]})
        txt = S.usar_ferramenta("ler_arquivo", {"dica": "a lista da geladeira"}, "CorrerIA", anexo=foto)
        self.assertEqual(txt, "Na foto (lida pela IA do EconomIA) há 2 itens:\n- Leite integral (2) [já está na lista]\n- Sabão em pó (o grande)\n"
                              "Nada foi posto na lista. Mostre à pessoa e use economia_por_na_lista com os que ela quiser.")
        self.assertEqual(json.dumps(S.ler_config().get("lista"), sort_keys=True), antes, "a lista não muda")
        self.assertFalse([k for k in S.LEITURAS if k.startswith("correria-")], "a leitura não fica guardada")
        with unittest.mock.patch.object(S, "chamar_ai_task", return_value={"itens": []}):
            self.assertIn("não achou nenhum item de compra", S.usar_ferramenta("ler_arquivo", {}, "CorrerIA", anexo=foto))
        with unittest.mock.patch.object(S, "chamar_ai_task", side_effect=S.ErroBusca("A IA está desligada.")):
            with self.assertRaises(S.ErroFerramenta) as cm:
                S.usar_ferramenta("ler_arquivo", {}, "CorrerIA", anexo=foto)
        self.assertIn("não conseguiu ler a foto: A IA está desligada. Diga isso à pessoa, sem inventar", str(cm.exception))
        for anexo, parte in ((None, "Falta a foto"), (dict(foto, tipo="application/pdf"), "PDF, não"), (dict(foto, b64="data:image/jpeg;base64,"), "Falta a foto"),
                             (dict(foto, b64=base64.b64encode(b"x" * (6 * 1024 * 1024 + 1)).decode()), "grande demais")):
            with self.assertRaises(S.ErroFerramenta) as cm:
                S.usar_ferramenta("ler_arquivo", {}, "CorrerIA", anexo=anexo)
            self.assertIn(parte, str(cm.exception))

    def test_1_90_ler_arquivo_com_varias_fotos(self):
        """1.90.0 (o dono: "Veja se tem outros apps assim que só vai deixar uma foto tem que ajustar todos"): todas as fotos da
        mensagem vão juntas para a IA, a lista e a nota; o PDF fica de fora."""
        import base64
        S = self.S
        foto = {"tipo": "image/jpeg", "nome": "a.jpg", "b64": base64.b64encode(b"\xff\xd8" + b"x" * 50).decode()}
        pdf = {"tipo": "application/pdf", "nome": "b.pdf", "b64": base64.b64encode(b"%PDF").decode()}
        anexos = [foto, pdf, dict(foto, tipo="image/png"), dict(foto, b64="")]
        with unittest.mock.patch.object(S, "chamar_ai_task", return_value={"itens": [{"produto": "Arroz"}]}) as ia:
            txt = S.usar_ferramenta("ler_arquivo", {}, "CorrerIA", anexo=foto, anexos=anexos)
        self.assertEqual(len(ia.call_args.kwargs["arquivos"]), 2, "as duas fotos, sem o PDF (1.119.0: pelo caminho único)")
        self.assertTrue(txt.startswith("Nas 2 fotos (lidas pela IA do EconomIA) há 1 item:"), txt)
        with unittest.mock.patch.object(S, "chamar_ai_task", return_value={"itens": [{"produto": "Arroz", "preco": 10}]}) as ia:
            S.usar_ferramenta("ler_arquivo", {"nota": True}, "CorrerIA", anexo=foto, anexos=[foto] * 8)
        self.assertEqual(len(ia.call_args.kwargs["arquivos"]), 6, "até 6")
        self.assertEqual(ia.call_args.kwargs["prefixo"], "nota")
        self.assertIn("As 6 imagens em anexo são partes de uma nota", ia.call_args[0][1])
        pasta = os.path.join(S.MEDIA, "economia")
        self.assertFalse(os.path.isdir(pasta) and [f for f in os.listdir(pasta) if f.startswith("nota-")], "as fotos saem da pasta de mídia")
        for anexos, parte in (([pdf, pdf], "PDF, não"), ([foto, dict(foto, b64=base64.b64encode(b"x" * (6 * 1024 * 1024 + 1)).decode())], "Uma das fotos")):
            with self.assertRaises(S.ErroFerramenta) as cm:
                S.usar_ferramenta("ler_arquivo", {}, "CorrerIA", anexo=foto, anexos=anexos)
            self.assertIn(parte, str(cm.exception))

    def test_ler_arquivo_a_nota_de_compra(self):
        """1.62.0: a foto de uma nota de compra: a loja, o dia, o total e o preço de cada item, com os que estão na lista."""
        import base64
        S = self.S
        foto = {"tipo": "image/png", "nome": "nota.png", "b64": base64.b64encode(b"\x89PNG" + b"x" * 50).decode()}
        self.ha.responde_ia("nota ou o cupom fiscal", {"loja": "Mercado Bom", "data": HOJE, "total": 61.4, "cpf": "000", "itens": [
            {"produto": "Café Pilão 500 g", "quantidade": 2, "preco": 43}, {"produto": "Biscoito", "quantidade": 1, "preco": 18.4},
            {"produto": "", "preco": 3}, {"produto": "Sacola", "preco": 0}, "lixo"]})
        txt = S.usar_ferramenta("ler_arquivo", {"nota": True, "dica": "a nota do mercado"}, "CorrerIA", anexo=foto)
        linhas = txt.split("\n")
        self.assertEqual(linhas[:3], [f"Nota de compra (lida pela IA do EconomIA; loja: Mercado Bom; data: {HOJE}; total: R$ 61,40), 2 itens:",
                                      "- Café Pilão 500 g (2): R$ 43,00 [na lista: «Café Pilão 500 g»]", "- Biscoito: R$ 18,40"])
        self.assertIn("economia_comprei", linhas[3])
        self.assertNotIn("000", txt)
        pedido = self.ha.tudo_que_chegou()
        self.assertIn("A pessoa disse: a nota do mercado", pedido)
        self.assertFalse([f for f in os.listdir(os.path.join(S.MEDIA, "economia")) if f.startswith("nota-")], "a foto sai da pasta de mídia")
        with unittest.mock.patch.object(S, "chamar_ai_task", return_value={"data": "2999-01-01", "itens": [{"produto": "Arroz", "preco": 10}, {"produto": "Feijão", "preco": 5}]}):
            self.assertIn("(lida pela IA do EconomIA; total: R$ 15,00), 2 itens", S.usar_ferramenta("ler_arquivo", {"nota": True}, "CorrerIA", anexo=foto))
        with unittest.mock.patch.object(S, "chamar_ai_task", return_value={"itens": [{"produto": "Arroz", "preco": 10}]}):
            self.assertIn("1 item:", S.usar_ferramenta("ler_arquivo", {"nota": True}, "CorrerIA", anexo=foto))
        with unittest.mock.patch.object(S, "chamar_ai_task", return_value=None):
            self.assertIn("não achou uma nota de compra", S.usar_ferramenta("ler_arquivo", {"nota": True}, "CorrerIA", anexo=foto))
        with unittest.mock.patch.object(S, "chamar_ai_task", side_effect=S.ErroBusca("A IA está desligada.")):
            with self.assertRaisesRegex(S.ErroFerramenta, "não conseguiu ler a foto: A IA está desligada"):
                S.usar_ferramenta("ler_arquivo", {"nota": True}, "CorrerIA", anexo=foto)
        with unittest.mock.patch.object(S.os, "makedirs", side_effect=OSError("cheio")):
            with self.assertRaisesRegex(S.ErroFerramenta, "pasta de mídia"):
                S.usar_ferramenta("ler_arquivo", {"nota": True}, "CorrerIA", anexo=foto)

    def test_o_catalogo(self):
        S = self.S
        nomes = [f["nome"] for f in S.FERRAMENTAS_CORRERIA]
        self.assertEqual(nomes, ["lista", "indicadores", "cotas", "agora", "preco", "escolher_marca", "avaliar_produto", "historico_precos", "preco_bom", "cep", "combustivel", "carrinho", "ofertas", "promocoes", "roteiro", "cupons", "por_na_lista", "por_acabando", "tirar_da_lista", "comprei", "reposicao", "repor", "repor_dias", "reposto", "ler_arquivo",
                                 "mudar_item", "nova_lista", "guardar_cupom", "lojas", "mudar_loja", "buscar_agora",
                                 "opcoes", "mudar_opcoes", "esconder_oferta", "nunca_mostrar", "clube", "desconto_loja", "escolher_loja", "apagar_cupom",
                                 "tirar_da_reposicao", "editar_lista", "fazer_backup", "reclame_aqui", "site_da_loja"])
        self.assertEqual(set(nomes), set(S.FERR_IMPL))
        for f in S.FERRAMENTAS_CORRERIA:
            self.assertRegex(f["nome"], r"^[a-z0-9_]{1,40}$")
            self.assertEqual(f["entrada"]["type"], "object")
            self.assertEqual(set(f) - {"anexo"}, {"nome", "titulo", "descricao", "entrada", "grava", "apaga"})  # 1.50.0: a que recebe a foto leva `anexo`
        self.assertEqual([f["nome"] for f in S.FERRAMENTAS_CORRERIA if f["grava"]], ["por_na_lista", "por_acabando", "tirar_da_lista", "comprei", "repor", "repor_dias", "reposto", "mudar_item", "nova_lista", "guardar_cupom", "mudar_loja", "buscar_agora",
                                                                                 "mudar_opcoes", "esconder_oferta", "nunca_mostrar", "clube", "desconto_loja", "escolher_loja", "apagar_cupom",
                                                                                 "tirar_da_reposicao", "editar_lista", "fazer_backup"])
        self.assertIn("economia_lista", S.CORRERIA_INSTRUCOES)
        self.assertIn("economia_reposicao", S.CORRERIA_INSTRUCOES)

    def test_1_133_0_sem_a_lista_dita_a_ia_usa_a_padrao(self):
        """O dono, com a IA perguntando «Semanal ou Mensal?»: "a ia precisa saber se eu nao mandei a lista, que é na lista padrão"."""
        listas = [{"id": "l1", "nome": "Semanal"}, {"id": "l2", "nome": "Mensal", "padrao": True}]
        com = self.S.instrucoes_correria({"opcoes": {"listas": True}, "listas": listas})
        self.assertIn("use a lista padrão, «Mensal»", com)
        self.assertIn("não pergunte em qual lista", com)
        self.assertIn("«Semanal»", self.S.instrucoes_correria({"opcoes": {"listas": True}, "listas": listas[:1]}), "sem marcada, a primeira")
        self.assertNotIn("lista padrão", self.S.instrucoes_correria({"opcoes": {"listas": False}, "listas": listas}), "listas prontas desligadas")
        self.assertNotIn("lista padrão", self.S.instrucoes_correria({"opcoes": {"listas": True}, "listas": []}), "nenhuma lista")
        desc = next(f for f in self.S.FERRAMENTAS_CORRERIA if f["nome"] == "por_na_lista")["descricao"]
        self.assertIn("entra na lista padrão: não pergunte qual", desc)

    def test_lista(self):
        t = self.usa("lista")
        self.assertTrue(t.startswith("Lista de compras (3 itens). Preços da última busca, de 01/11/2026."), t)
        self.assertIn("- Café Pilão 500 g: mais barato no Giassi, R$ 19,90 (Angeloni R$ 21,50); comprado 2 vezes, a última em 19/10/2026, "
                      "a cada 14 dias; deve acabar hoje", t)
        self.assertIn("- Leite integral: sem preço na última busca", t)
        self.config(lista=[], categorias=["mercados"], correria=True)
        self.assertEqual(self.usa("lista"), "A lista de compras está vazia.")

    def test_roteiro(self):
        """1.43.0: as lojas acompanhadas e o total da lista em cada loja física (a conta da melhor loja e do Roteiro)."""
        t = self.usa("roteiro")
        self.assertIn("Lojas acompanhadas: ", t)
        self.assertIn("Giassi (1,0 km)", t)
        self.assertIn("Total da lista em cada loja física (de 3 itens;", t)
        self.assertIn("- Giassi: 1 item, R$ 19,90 (2 sem preço nela)", t)
        self.assertIn("- Angeloni: 1 item, R$ 21,50", t)
        self.assertLess(t.index("Giassi:"), t.index("Angeloni:"), "a de menor total primeiro")
        self.assertNotIn("Mercado Livre:", t, "só as lojas físicas no total")
        self.config(lista=["Sabão em pó"], categorias=["mercados"], correria=True)
        self.assertTrue(self.usa("roteiro").endswith("\nNenhum item da lista tem preço nas lojas físicas. Para buscar os preços, use economia_buscar_agora."))
        self.config(lista=[], categorias=["mercados"], correria=True)
        self.assertTrue(self.usa("roteiro").endswith("\nA lista de compras está vazia."))
        self.ofertas({"categorias": [], "lista": []})
        self.assertEqual(self.usa("roteiro"), "Nenhuma loja acompanhada. Veja as lojas em economia_lojas.")

    def test_1_153_0_o_roteiro_sem_o_que_ja_foi_comprado(self):
        """O que já foi comprado hoje não entra no total, como no Roteiro da tela: antes, a resposta somava a lista toda depois de
        metade dela estar em casa. Numa lista pronta, vale o que está marcado nela. O sensor da melhor loja segue com a lista toda."""
        S = self.S
        of = dict(OFERTAS, lista=[OFERTAS["lista"][0], {"produto": "Leite integral", "precos": {"giassi": 5.0}}])

        def casa(cafe, **kw):
            lc = lista_cfg()
            lc[0].update(cafe)
            self.prepara(**dict({"lista": lc}, **kw))
            self.ofertas(of)
            return self.usa("roteiro")
        hoje = {"compras": ["2026-10-19", HOJE]}
        t = casa({})
        self.assertIn("Total da lista em cada loja física (de 3 itens; com a quantidade;", t)
        self.assertIn("- Giassi: 2 itens, R$ 24,90 (1 sem preço nela)", t)
        t = casa(hoje)
        self.assertIn("Total do que falta comprar em cada loja física (de 2 itens; 1 já comprado fora da conta; com a quantidade;", t)
        self.assertIn("- Giassi: 1 item, R$ 5,00 (1 sem preço nela)", t)
        self.assertNotIn("Angeloni: ", t, "só o café tinha preço lá")
        self.assertIn("Total do que falta comprar em cada loja física (os itens com preço nela, de 2;", S.contexto_chat("roteiro"), "a Conversa diz o mesmo")
        a = S.estados_lista()["sensor.economia_melhor_loja"]["attributes"]
        self.assertEqual((a["itens"], a["total"]), (2, 24.9), "o sensor, a lista toda")
        # a compra anotada pelo CorrerIA sai da conta na resposta seguinte, até não faltar nada
        self.usa("comprei", produto="Leite integral", outros=["Leite desnatado"])
        t = self.usa("roteiro")
        self.assertTrue(t.endswith("\nTudo comprado."), t)
        self.assertNotIn("Total", t)
        # as listas prontas: conta enquanto falta em alguma das dele, mesmo comprado hoje (o Começar de novo pede tudo outra vez)
        cafe = S.norm("Café Pilão 500 g")
        for marcado, itens in ((("sem", "men"), 2), (("sem",), 3), ((), 3)):
            listas = [{"id": x, "nome": f"Compra {x}", "comprados": [cafe] if x in marcado else []} for x in ("sem", "men")]
            t = casa(dict(hoje, listas=["sem", "men"]), opcoes={"listas": True}, listas=listas)
            self.assertIn(f"em cada loja física (de {itens} itens;", t, marcado)
        t = casa(dict(hoje, listas=["apagada"]), opcoes={"listas": True}, listas=listas)
        self.assertIn("(de 2 itens; 1 já comprado", t, "a lista dele não existe mais: vale a compra de hoje")
        t = casa(dict(hoje, listas=["sem"]), opcoes={"listas": False}, listas=listas)
        self.assertIn("(de 2 itens; 1 já comprado", t, "com as listas desligadas, também")
        self.assertIn("(o que já foi comprado hoje não conta)", next(x for x in S.FERRAMENTAS_CORRERIA if x["nome"] == "roteiro")["descricao"])

    def test_1_70_desconto_e_combustivel(self):
        """1.70.0 (as ideias combinadas com o dono: os descontos fixos por loja e o custo do deslocamento no roteiro): o desconto
        vale no total da lista e no mais barato. O carro do Roteiro (o combustível da ida e volta) saiu no 1.109.0."""
        S = self.S
        self.assertEqual(self.usa("desconto_loja", loja="giassi", pct=10, como="Cartão da loja"), "Desconto fixo de 10% em Giassi (Cartão da loja): vale no mais barato e no roteiro.")
        self.assertEqual(S.ler_config()["descontos"], {"giassi": {"pct": 10.0, "como": "Cartão da loja"}})
        t = self.usa("roteiro")
        self.assertIn("com o desconto fixo de Giassi 10%", t)
        self.assertIn("- Giassi: 1 item, R$ 17,91", t)
        itens, _ = S.dados_lista()
        mb = [i["mais_barato"] for i in itens if i["mais_barato"] and i["mais_barato"]["loja"] == "Giassi"][0]
        self.assertEqual((mb["preco"], mb["desconto"]), (17.91, 10.0))
        velho = {}
        S.aplicar_diario(velho, S.DIARIO[-1])
        self.assertEqual(velho["descontos"], {"giassi": {"pct": 10.0, "como": "Cartão da loja"}}, "a página com a revisão velha refaz")
        self.assertEqual(json.loads(self.usa("opcoes"))["descontos"], {"Giassi": {"pct": 10.0, "como": "Cartão da loja"}})
        self.assertEqual(self.usa("desconto_loja", loja="giassi", tirar=True), "Sem desconto fixo: Giassi.")
        self.assertEqual(self.usa("desconto_loja", loja="giassi", tirar=True), "Giassi não tinha desconto fixo.")
        for args, erro in ((dict(loja="giassi"), "pct: o desconto"), (dict(loja="giassi", pct=80), "de 0,5 a 50"), (dict(loja="!!!", pct=5), "Loja não encontrada")):
            with self.assertRaisesRegex(S.ErroFerramenta, erro):
                self.usa("desconto_loja", **args)
        # 1.100.0 (o dono: "essa opção do % desconto deve valer para qualquer loja"): a que a busca não trouxe, pelo nome
        self.assertEqual(self.usa("desconto_loja", loja="Loja Exemplo Online", pct=4), "Desconto fixo de 4% em Loja Exemplo Online: vale no mais barato e no roteiro.")
        self.usa("desconto_loja", loja="Loja Exemplo Online", tirar=True)
        # 1.109.0 (o dono: "Essa parte de combustível no roteiro pode tirar por hora"): o carro guardado não entra mais na conta
        self.prepara(roteiro={"carro": {"ligado": True, "km_l": 10, "combustivel": "etanol", "litro": 6}})
        t = self.usa("roteiro")
        self.assertIn("- Giassi: 1 item, R$ 19,90", t)
        self.assertNotIn("combustível", t)

    def test_historico_precos(self):
        """1.58.0: o menor preço de cada item da lista, um por dia (gravado junto com as ofertas), e o de hoje contra a média."""
        S = self.S
        k = S.norm("Café Pilão 500 g")
        self.assertEqual(S.ler_json(S.PRECOS_DIA, {})[k]["dias"], {HOJE: [19.9, "Giassi", 20.7]}, "gravar as ofertas anota o preço do dia (1.112.0: e a média das lojas)")
        self.assertIn("Nenhum item da lista tem 2 dias de preço guardado.", self.usa("historico_precos"))
        self.assertIn('Não há preço guardado de "abacaxi"', self.usa("historico_precos", produto="abacaxi"))
        self.assertFalse(S.anotar_precos(), "o mesmo preço no mesmo dia não regrava")
        self.assertTrue(S.anotar_precos(hoje="2026-10-20"))
        h = S.ler_json(S.PRECOS_DIA, {})
        h[k]["dias"].update({"2026-10-10": [25.9, "Angeloni"], "2026-10-20": [23.9, "Giassi"], "ruim": [1], "2026-10-16": "x"})
        S.gravar_json(S.PRECOS_DIA, h)
        t = self.usa("historico_precos", produto="café pilão")
        self.assertEqual(t.splitlines()[0], "Café Pilão 500 g: R$ 19,90 (Giassi) em 02/11/2026, 14% abaixo da média.")
        self.assertIn("3 dias com preço guardado, desde 10/10/2026: o menor foi R$ 19,90 em 02/11/2026 (Giassi), o maior R$ 25,90 em 10/10/2026 (Angeloni), a média R$ 23,23.".replace(" (Angeloni), a", ", a"), t)
        self.assertIn("São poucos dias para dizer se é promoção de verdade.", t)
        self.assertIn("Os últimos: 10/10 R$ 25,90; 20/10 R$ 23,90; 02/11 R$ 19,90.", t)
        t = self.usa("historico_precos")
        self.assertEqual(t.splitlines()[0], "1 item da lista com histórico de preços; 1 abaixo da média hoje:")
        self.assertIn("- Café Pilão 500 g: R$ 19,90 (Giassi), 14% abaixo da média de 3 dias (R$ 23,23); o menor foi R$ 19,90.", t)
        self.assertEqual(S._contra_media(10, 10), "na média")
        self.assertEqual(S._contra_media(11, 10), "10% acima da média")
        self.assertIn("precos_dia.json", S.ARQ_BACKUP)
        # 1.60.0: para o gráfico da tela, os itens da lista com dois dias ou mais
        self.assertEqual(S.precos_da_tela(), {k: [["2026-10-10", 25.9, "Angeloni"], ["2026-10-20", 23.9, "Giassi"], ["2026-11-02", 19.9, "Giassi"]]})
        self.assertEqual(S.precos_da_tela(dias=1)[k], [["2026-11-02", 19.9, "Giassi"]])
        S.gravar_json(S.PRECOS_DIA, [1])
        self.assertTrue(S.anotar_precos(), "um arquivo estragado recomeça")
        # um item só com dias estragados não tem histórico; o que passa do limite sai (o de preço mais antigo primeiro)
        h = S.ler_json(S.PRECOS_DIA, {})
        h["velho"] = {"nome": "Velho", "dias": {"2020-01-01": [1.0, "Loja"]}}
        h["ruim"] = {"nome": "Ruim", "dias": {"x": [1]}}
        S.gravar_json(S.PRECOS_DIA, h)
        self.assertIsNone(S._resumo_precos(h["ruim"]))
        velho_max, S.PRECOS_ITENS_MAX = S.PRECOS_ITENS_MAX, 2
        self.addCleanup(setattr, S, "PRECOS_ITENS_MAX", velho_max)
        h[k]["dias"].pop(HOJE, None)
        S.gravar_json(S.PRECOS_DIA, {kk: v for kk, v in h.items() if kk != "ruim"} | {"outro": {"nome": "Outro", "dias": {"2026-01-01": [2.0, ""]}}})
        self.assertTrue(S.anotar_precos())
        self.assertNotIn("velho", S.ler_json(S.PRECOS_DIA, {}))
        # o histórico nunca atrapalha a gravação das ofertas
        from unittest import mock
        with mock.patch.object(S, "anotar_precos", side_effect=RuntimeError("quebrou")):
            S.gravar_json(S.OFERTAS, S.ler_json(S.OFERTAS, {}))

    def test_comprei_com_o_preco_pago(self):
        """1.61.0: o preço pago e a loja de uma compra (da nota), guardados à parte e ditos no histórico de preços."""
        S = self.S
        t = self.usa("comprei", produto="café pilão", preco_pago=21.5, loja=" Giassi  Centro ")
        self.assertIn(" Pago: R$ 21,50 (Giassi Centro).", t)
        k = S.norm("Café Pilão 500 g")
        self.assertEqual(S.ler_json(S.PAGOS, {})[k], [[HOJE, 21.5, "Giassi Centro"]])
        self.assertEqual(self.usa("comprei", produto="café pilão", preco_pago=20), f"A compra de Café Pilão 500 g em {S.br_data(HOJE)} já estava anotada. Pago: R$ 20,00.")
        self.assertEqual(S.pagos_de("Café Pilão 500 g"), [[HOJE, 20.0, ""]], "o preço do mesmo dia troca o de antes")
        self.usa("comprei", produto="café pilão", data="2026-10-20", preco_pago=23.9, loja="Angeloni")
        h = S.ler_json(S.PRECOS_DIA, {})
        h[k]["dias"]["2026-10-10"] = [25.9, "Angeloni"]
        S.gravar_json(S.PRECOS_DIA, h)
        self.assertIn("Você pagou: R$ 23,90 em 20/10/2026 (Angeloni); R$ 20,00 em 02/11/2026.", self.usa("historico_precos", produto="café pilão"))
        for v in (0, -1, "caro", 1000000, [12]):
            with self.assertRaisesRegex(S.ErroFerramenta, "preco_pago"):
                self.usa("comprei", produto="café pilão", preco_pago=v)
        # a revisão: "12,50" (como a pessoa escreve) passava no numero() e quebrava no 0 < "12,50"; a conexão fechava sem resposta
        self.assertEqual(self.usa("comprei", produto="café pilão", data="2026-10-20", preco_pago="12,50"),
                         "A compra de Café Pilão 500 g em 20/10/2026 já estava anotada. Pago: R$ 12,50.")
        self.assertIn(["2026-10-20", 12.5, ""], S.pagos_de("Café Pilão 500 g"))
        self.assertIn("pagos.json", S.ARQ_BACKUP)
        self.assertEqual(S.pagos_de("nada"), [])
        velho, S.PRECOS_ITENS_MAX = S.PRECOS_ITENS_MAX, 1
        self.addCleanup(setattr, S, "PRECOS_ITENS_MAX", velho)
        S.anotar_pago("Outro item", "2026-01-01", 5)
        S.anotar_pago("Café Pilão 500 g", HOJE, 19)
        self.assertEqual(list(S.ler_json(S.PAGOS, {})), [k], "passou do limite: sai o de compra mais antiga")

    def test_lojas_e_mudar_loja(self):
        """1.59.0: Mais › Lojas pelo CorrerIA: ver, deixar de acompanhar e acompanhar de novo."""
        S = self.S
        t = self.usa("lojas")
        self.assertEqual(t.splitlines()[:4], ["Acompanhadas (3):", "- Giassi (Mercado, 1,0 km)", "- Angeloni (Mercado, 1,5 km)", "- Mercado Livre (Online)"])
        self.assertIn("Inativas (2):\n- Amazon (Online)", t)
        self.assertEqual(self.usa("mudar_loja", loja="angeloni", acompanhar=False), "Angeloni: inativa; as ofertas e os preços dela saem.")
        self.assertEqual(S.ler_config()["lojas"], {"ignorar": ["angeloni"], "manter": []})
        self.assertEqual(self.usa("lojas", categoria="mercados").splitlines(), ["Acompanhadas (1):", "- Giassi (Mercado, 1,0 km)", "Inativas (1):", "- Angeloni (Mercado, 1,5 km)"])
        self.assertEqual(S.DIARIO[-1]["tipo"], "loja")
        velho = {"lojas": {"ignorar": [], "manter": []}}
        S.aplicar_diario(velho, S.DIARIO[-1])
        self.assertEqual(velho["lojas"]["ignorar"], ["angeloni"], "a página aberta com a revisão velha junta a mudança")
        self.assertEqual(self.usa("mudar_loja", loja="Angeloni", acompanhar=True), "Angeloni: acompanhada de novo; as ofertas e os preços dela voltam.")
        self.assertEqual(S.ler_config()["lojas"], {"ignorar": [], "manter": ["angeloni"]})
        self.assertEqual(self.usa("mudar_loja", loja="giassi", acompanhar=True), "Giassi já é acompanhada.")
        self.assertEqual(self.usa("lojas", categoria="farmacias"), "Nenhuma loja desse tipo na última busca.")
        for args, erro in ((dict(loja="nada", acompanhar=True), "Não achei a loja"), (dict(loja="giassi"), 'Falta "acompanhar"'), (dict(loja=" ", acompanhar=True), 'Falta "loja"'), (dict(loja="a", acompanhar=False), "Mais de uma loja"),
                           (dict(loja="bistek", acompanhar=True), "não volta por aqui")):
            with self.assertRaisesRegex(S.ErroFerramenta, erro):
                self.usa("mudar_loja", **args)
        self.ofertas({"categorias": []})
        self.assertEqual(self.usa("lojas"), "Nenhuma loja: a primeira busca do app é que acha as lojas perto do CEP. Comece uma com economia_buscar_agora.")

    def test_a_loja_online_sai_e_volta_para_as_marcadas(self):
        """1.153.0: deixada pela CorrerIA, a loja online ficava marcada em Mais › Lojas › Online, e a busca seguia nela."""
        S, bairro = self.S, OFERTAS["categorias"][0]
        self.ofertas({"categorias": [bairro, categoria("online", [("onli-mercado-livre", "Mercado Livre", None), ("onli-amazon", "Amazon", None)])]})
        marcadas = lambda: S.ler_config()["online"]["marketplaces"]  # noqa: E731
        self.assertEqual(self.usa("mudar_loja", loja="amazon", acompanhar=True), "Amazon: acompanhada de novo; as ofertas e os preços dela voltam.")
        self.assertEqual((marcadas(), S.ler_config()["lojas"]), (["mercadolivre", "amazon"], {"ignorar": [], "manter": []}))
        self.usa("mudar_loja", loja="amazon", acompanhar=False)
        self.usa("mudar_loja", loja="mercado livre", acompanhar=False)
        self.assertEqual((marcadas(), S.mkts_online(S.ler_config())), ([], []))
        velho = {"online": {"marketplaces": ["mercadolivre", "amazon"], "assinaturas": ["prime"]}}
        S.aplicar_diario(velho, S.DIARIO[-1])
        self.assertEqual(velho["online"], {"marketplaces": ["amazon"], "assinaturas": ["prime"]}, "a página aberta com a revisão velha junta a mudança")
        # nenhuma marcada: as Lojas dizem o porquê; a última busca não trouxe nenhuma, e ela volta pelo nome
        self.assertEqual(self.usa("lojas").splitlines()[-1], S.SEM_LOJA_ONLINE)
        self.assertNotIn(S.SEM_LOJA_ONLINE, self.usa("lojas", categoria="mercados"))
        self.ofertas({"categorias": [bairro]})
        self.assertEqual(self.usa("lojas", categoria="online"), S.SEM_LOJA_ONLINE)
        self.assertEqual(self.usa("mudar_loja", loja="Amazon", acompanhar=False), "Amazon já está inativa.")
        self.assertEqual(self.usa("mudar_loja", loja="Amazon", acompanhar=True), "Amazon: acompanhada de novo; os preços dela vêm na próxima busca.")
        self.assertEqual((marcadas(), S.ler_config()["lojas"]["ignorar"]), (["amazon"], ["onli-mercado-livre"]))
        # a mesma loja com o outro nome sai junto das escondidas; o mercado dentro do iFood, não
        self.prepara(online={"marketplaces": []}, lojas={"ignorar": ["onli-magazine-luiza", "onli-ifood-mercado-lume", "angeloni"]})
        self.usa("mudar_loja", loja="Magalu", acompanhar=True)
        self.usa("mudar_loja", loja="iFood", acompanhar=True)
        self.assertEqual((marcadas(), S.ler_config()["lojas"]["ignorar"]), (["magalu", "ifood"], ["onli-ifood-mercado-lume", "angeloni"]))
        self.prepara(categorias=["mercados"])
        self.ofertas({"categorias": [bairro]})
        with self.assertRaisesRegex(S.ErroFerramenta, 'Não achei a loja "Amazon"'):
            self.usa("mudar_loja", loja="Amazon", acompanhar=True)  # com o Online desligado, só as do bairro

    def test_1_64_o_que_so_a_tela_fazia(self):
        """1.64.0: a auditoria da tela contra as ferramentas: opções, esconder, nunca mostrar, clube, escolher a loja,
        apagar cupom, tirar da Reposição, as listas prontas e o backup; cada uma entra no diário e a página com a revisão velha refaz."""
        S = self.S
        o = json.loads(self.usa("opcoes"))
        self.assertEqual((o["raio_km"], o["tipos"], o["listas_prontas"], o["nunca_mostrar"]), (2, ["mercados", "online"], False, []))
        t = self.usa("mudar_opcoes", cep="01000000", raio_km=5, adultos=2, gatos=1, listas_prontas=True, sensores=True)
        # 1.109.0: a BrasilAPI confere o CEP novo (a falsa não conhece este, e diz); 1.113.0: nem o número nem o endereço voltam
        self.assertEqual(t, "Opções mudadas: CEP da casa trocado (a BrasilAPI não conhece esse CEP: confira os números); raio de 5 km; adultos 2; gatos 1; listas prontas ligado; sensores ligados. Para os preços da região nova, economia_buscar_agora.")
        c = S.ler_config()
        self.assertEqual((c["cep"], c["raio_km"], c["perfil"]["adultos"], c["perfil"]["pets"]["gato"], c["opcoes"]["listas"], c["sensores"]), ("01000-000", 5, 2, 1, True, True))
        velho = {"perfil": {}}
        S.aplicar_diario(velho, S.DIARIO[-1])
        self.assertEqual((velho["cep"], velho["perfil"]["adultos"]), ("01000-000", 2), "a página com a revisão velha refaz")
        for args, erro in ((dict(cep="123"), "8 números"), (dict(raio_km=50), "de 1 a 30"), (dict(tipos=["bares"]), "pelo menos um"), (dict(bebes=-1), "de 0 a 20"),
                           (dict(encartes="sim"), "true ou false"), (dict(remedios_do_cronologia=1), "true ou false"), (dict(sensores="x"), "true ou false"), ({}, "Nada a mudar")):
            with self.assertRaisesRegex(S.ErroFerramenta, erro):
                self.usa("mudar_opcoes", **args)
        with unittest.mock.patch.object(S, "publicar_integracao") as pub:
            self.usa("mudar_opcoes", consumiveis_do_inventario=True, receitas_do_memoria=True, tipos=["mercados"], itens_sem_preco=False, lojas_diretas=True)
            pub.assert_called_once()
        self.assertTrue(json.loads(self.usa("opcoes"))["receitas_do_memoria"])
        self.usa("mudar_opcoes", consumiveis_do_inventario=False, receitas_do_memoria=False)
        # 1.151.0: o Criar backup sozinho, ligado de início; só o desligado fica guardado
        self.assertTrue(o["backup_sozinho"])
        self.assertIn("backup sozinho desligado", self.usa("mudar_opcoes", backup_sozinho=False))
        self.assertIs(S.ler_config()["opcoes"]["backup_auto"], False)
        self.assertFalse(json.loads(self.usa("opcoes"))["backup_sozinho"])
        self.assertIn("backup sozinho ligado", self.usa("mudar_opcoes", backup_sozinho=True))
        self.assertNotIn("backup_auto", S.ler_config()["opcoes"])
        with self.assertRaisesRegex(S.ErroFerramenta, "backup_sozinho: true ou false"):
            self.usa("mudar_opcoes", backup_sozinho="sim")
        self.usa("mudar_opcoes", tipos=["mercados", "online"])
        # 1.152.0: os mercados que entregam (a chave e a distância do Onde), que são lidos de novo, como na tela
        self.assertEqual((o["mercados_que_entregam"], o["distancia_entrega_km"]), (False, 15), "a casa do teste tem a chave desligada; a distância é a de sempre")
        with unittest.mock.patch.object(S, "atualizar_regiao", side_effect=RuntimeError("fora do ar")) as reg:
            self.assertEqual(self.usa("mudar_opcoes", mercados_que_entregam=True, distancia_entrega_km=22.5),
                             "Opções mudadas: mercados da região que entregam ligados; mercados que entregam até 22,5 km.")
            for _ in range(100):
                if reg.called:
                    break
                time.sleep(0.02)
            reg.assert_called_once_with({})
            self.assertEqual({k: S.ler_config()["online"][k] for k in ("mercados_entrega", "entrega_km")}, {"mercados_entrega": True, "entrega_km": 22.5})
            self.assertIn("que entregam desligados", self.usa("mudar_opcoes", mercados_que_entregam=False))
            n = json.loads(self.usa("opcoes"))
            self.assertEqual((n["mercados_que_entregam"], n["distancia_entrega_km"]), (False, 22.5), "desligados, a distância fica")
            velho = {"online": {"marketplaces": ["amazon"]}}
            S.aplicar_diario(velho, S.DIARIO[-1])
            self.assertEqual(velho["online"], {"marketplaces": ["amazon"], "mercados_entrega": False}, "a página com a revisão velha refaz")
            for args, erro in ((dict(mercados_que_entregam="sim"), "true ou false"), (dict(distancia_entrega_km=5), "mais que os 5 km das lojas de perto, até 50"),
                               (dict(distancia_entrega_km=51), "até 50"), (dict(distancia_entrega_km=True), "até 50")):
                with self.assertRaisesRegex(S.ErroFerramenta, erro):
                    self.usa("mudar_opcoes", **args)
        # esconder e mostrar uma oferta
        self.assertEqual(self.usa("esconder_oferta", produto="picanha"), "Oferta escondida: Picanha kg, no Giassi (fica em Escondidas).")
        self.assertIn("g1", S.ler_config()["ocultas"])
        self.assertNotIn("Picanha", self.usa("ofertas"))
        velho = {"ocultas": []}
        S.aplicar_diario(velho, S.DIARIO[-1])
        self.assertEqual(velho["ocultas"], ["g1"])
        self.assertEqual(self.usa("esconder_oferta", produto="g1", mostrar=True), "Volta a aparecer: g1.")
        self.assertIn("Picanha", self.usa("ofertas"))
        with self.assertRaisesRegex(S.ErroFerramenta, "Nenhuma oferta à vista"):
            self.usa("esconder_oferta", produto="café", loja="angeloni")
        with self.assertRaisesRegex(S.ErroFerramenta, "Nenhuma oferta à vista"):
            self.usa("esconder_oferta", produto="abacaxi")
        with self.assertRaisesRegex(S.ErroFerramenta, "Nenhuma oferta escondida"):
            self.usa("esconder_oferta", produto="abacaxi", mostrar=True)
        # a revisão: mostrar de novo várias de uma vez; a página com a revisão velha refaz todas (antes, só a primeira)
        cfg = S.ler_config()
        cfg["ocultas"] = ["a2", "giassi|Café Pilão 500 g", "amazon|Café Melitta 500 g"]
        S.gravar_config(cfg)
        self.assertEqual(self.usa("esconder_oferta", produto="café", mostrar=True), "Voltam a aparecer 2 ofertas: café.")
        velho = {"ocultas": ["a2", "giassi|Café Pilão 500 g", "amazon|Café Melitta 500 g"]}
        S.aplicar_diario(velho, S.DIARIO[-1])
        self.assertEqual(velho["ocultas"], ["a2"])
        # nunca mostrar
        self.assertEqual(self.usa("nunca_mostrar", palavra="cerveja"), "Nenhuma oferta com «cerveja» aparece mais.")
        self.assertEqual(self.usa("nunca_mostrar", palavra="Cerveja"), "Cerveja já está em Nunca mostrar.")
        self.assertEqual(self.usa("nunca_mostrar"), "Nunca mostrar: cerveja.")
        self.assertEqual(self.usa("nunca_mostrar", palavra="cerveja", tirar=True), "Volta a aparecer: cerveja.")
        with self.assertRaisesRegex(S.ErroFerramenta, "não está em Nunca mostrar"):
            self.usa("nunca_mostrar", palavra="vinho", tirar=True)
        self.assertEqual(self.usa("nunca_mostrar"), "Nenhuma palavra em Nunca mostrar.")
        # a revisão: o mesmo tamanho da tela (40 letras; o campo e o normaliza da página); antes, 60 aqui, e a página cortava
        # para 40 ao gravar: o tirar com a palavra inteira não achava mais
        longa = "Ração úmida para gatos filhotes sabor salmão ao molho"
        self.usa("nunca_mostrar", palavra=longa)
        self.assertEqual(S.ler_config()["perfil"]["nunca_produtos"], [longa[:40].strip()])
        self.assertEqual(self.usa("nunca_mostrar", palavra=longa, tirar=True), f"Volta a aparecer: {longa[:40].strip()}.")
        with open(os.path.join(os.path.dirname(S.__file__), "..", "pagina", "painel.html"), encoding="utf-8") as f:
            pagina = f.read()
        self.assertIn(f"nunca_produtos:arr(p.nunca_produtos).map(function(t){{ return corta(String(t).trim(), {S.NUNCA_MAX}); }})", pagina)
        self.assertIn(f'id="nuncaProdIn" placeholder="Ex.: energético" maxlength="{S.NUNCA_MAX}"', pagina)
        # clube e a loja escolhida
        self.assertEqual(self.usa("clube", loja="angeloni", ligado=True), "Preço de clube ligado: Angeloni.")
        self.assertEqual(S.ler_config()["clubes"], ["angeloni"])
        self.assertIn("já estava ligado", self.usa("clube", loja="Angeloni", ligado=True))
        velho = {}
        S.aplicar_diario(velho, {"tipo": "refaz", "nome": "clube", "args": {"_rede": "angeloni", "ligado": True}})
        self.assertEqual(velho["clubes"], ["angeloni"])
        self.assertEqual(self.usa("clube", loja="angeloni", ligado=False), "Preço de clube desligado: Angeloni.")
        with self.assertRaisesRegex(S.ErroFerramenta, "ligado: true"):
            self.usa("clube", loja="angeloni")
        with self.assertRaisesRegex(S.ErroFerramenta, "Loja não encontrada: nada"):
            self.usa("clube", loja="nada", ligado=True)
        self.assertEqual(self.usa("escolher_loja", produto="café pilão 500 g", loja="angeloni"), "Escolhido: Angeloni para Café Pilão 500 g.")
        self.assertEqual(S.ler_config()["lista"][0]["escolha"], {"rede": "angeloni", "q": None, "obs": ""})
        self.assertEqual(self.usa("escolher_loja", produto="café pilão", automatico=True), "Café Pilão 500 g: volta ao mais barato.")
        self.assertIn("já estava no mais barato", self.usa("escolher_loja", produto="café pilão", automatico=True))
        with self.assertRaisesRegex(S.ErroFerramenta, "Diga a loja"):
            self.usa("escolher_loja", produto="café pilão")
        # cupom, Reposição e listas prontas
        with self.assertRaisesRegex(S.ErroFerramenta, "Cupom não encontrado. Os guardados: 20% em Colgate"):
            self.usa("apagar_cupom", cupom="nada")
        self.assertEqual(self.usa("apagar_cupom", cupom="colgate", loja="giassi"), "Cupom apagado: 20% em Colgate.")
        self.assertEqual(S.ler_config()["cupons_meus"], [])
        self.usa("repor", item="Filtro de água", a_cada=6, unidade="mes")
        self.assertEqual(self.usa("tirar_da_reposicao", item="filtro"), "Tirado da Reposição: Filtro de água.")
        self.assertEqual(S.ler_config().get("reposicao"), [])
        self.usa("nova_lista", nome="Churrasco")
        self.usa("por_na_lista", produto="Carvão", lista="Churrasco")
        self.assertEqual(self.usa("editar_lista", lista="churras", novo_nome="Festa", recomecar=True), "Lista Festa: agora se chama Festa, pronta para a próxima compra.")
        with self.assertRaisesRegex(S.ErroFerramenta, "Diga o que muda"):
            self.usa("editar_lista", lista="Festa")
        with self.assertRaisesRegex(S.ErroFerramenta, "Lista não encontrada. As listas prontas: Festa"):
            self.usa("editar_lista", lista="Feira", apagar=True)
        self.assertEqual(self.usa("editar_lista", lista="festa", apagar=True), "Lista Festa apagada (os itens continuam na lista de compras).")
        c = S.ler_config()
        self.assertEqual((c["listas"], [i for i in c["lista"] if i.get("produto") == "Carvão"][0].get("listas")), ([], None))
        # backup
        with unittest.mock.patch.object(S, "criar_backup"), unittest.mock.patch.object(S, "listar_backups", return_value=[{"nome": "economia-20261102-090000.zip"}]):
            self.assertEqual(self.usa("fazer_backup"), "Backup salvo em share/economia/economia-20261102-090000.zip.")
        with unittest.mock.patch.object(S, "criar_backup", side_effect=S.ErroBusca(S.SEM_SHARE)):
            with self.assertRaisesRegex(S.ErroFerramenta, "pasta do Home Assistant onde ficam os backups"):
                self.usa("fazer_backup")
        # um diário de ferramenta que não vale mais na página (o item saiu) não atrapalha
        S.aplicar_diario({"lista": []}, {"tipo": "refaz", "nome": "escolher_loja", "args": {"produto": "Nada", "_rede": "giassi"}})

    def test_buscar_agora(self):
        """1.59.0: o Buscar da tela pelo CorrerIA: começa em segundo plano; uma busca rodando não começa outra."""
        import threading
        S = self.S
        feitas, pronto = [], threading.Event()
        S.buscar = lambda: (feitas.append("tudo"), pronto.set())
        S.buscar_itens = lambda itens: (feitas.append(itens), pronto.set())
        self.addCleanup(lambda: S.BUSCA.update(rodando=False, etapa=None))
        self.assertTrue(next(f for f in S.FERRAMENTAS_CORRERIA if f["nome"] == "buscar_agora")["grava"])
        with self.assertRaisesRegex(S.ErroFerramenta, "Nenhum desses itens"):
            self.usa("buscar_agora", itens=["abacaxi"])
        self.assertTrue(self.usa("buscar_agora").startswith("Comecei a busca de ofertas e de preços."))
        self.assertTrue(pronto.wait(5) and S.BUSCA["rodando"])
        S.BUSCA["etapa"] = "mercados"
        # 1.109.0: a mesma fila da tela: com outra rodando, espera a vez (nunca recusa)
        self.assertEqual(self.usa("buscar_agora"), "Pus a busca de ofertas e de preços na fila: começa quando a busca de agora terminar. "
                                                   "O resultado vem em economia_lista e economia_preco.")
        S.BUSCA.update(rodando=False, etapa=None)
        S.FILA.clear()
        pronto.clear()
        self.assertEqual(self.usa("buscar_agora", itens=["café pilão 500 g", "nada"]).split(".")[0], "Comecei a busca de Café Pilão 500 g")
        self.assertTrue(pronto.wait(5))
        self.assertEqual(feitas, ["tudo", ["Café Pilão 500 g"]])
        S.BUSCA["rodando"] = False
        self.config(lista=lista_cfg(), correria=True, cep="")
        with self.assertRaisesRegex(S.ErroFerramenta, "Falta o CEP"):
            self.usa("buscar_agora")

    def test_preco(self):
        t = self.usa("preco", produto="café pilão")
        self.assertIn("Café Pilão 500 g (na lista), da busca de 01/11/2026: Giassi R$ 19,90; Angeloni R$ 21,50.", t)
        self.assertIn("Ofertas que batem (da busca de 01/11/2026):\n- Café Pilão 500 g, no Giassi: R$ 19,90 (era R$ 22,90, 13% menos), "
                      "500 g (R$ 39,80 por kg) [Mercados]", t)
        self.assertIn("Leite integral está na lista, mas ficou sem preço na última busca.", self.usa("preco", produto="Leite integral"))
        self.assertEqual(self.usa("preco", produto="Abacaxi"),
                         'Não achei preço de "Abacaxi" na última busca. Com economia_por_na_lista, o preço vem na próxima busca do app.')
        self.assertIn("Ofertas que batem (da busca de 01/11/2026):\n- Picanha kg", self.usa("preco", produto="picanha"), "fora da lista, só as ofertas")
        with self.assertRaisesRegex(self.S.ErroFerramenta, 'Falta "produto"'):
            self.usa("preco")

    def test_ofertas_sem_as_palavras_de_nunca_mostrar(self):
        """1.11.0: uma palavra em Mais › Casa › Nunca mostrar ("cerveja") tira a oferta de qualquer loja, também das
        ferramentas; só no começo de uma palavra do nome, sem acento e maiúscula ou minúscula."""
        self.prepara(perfil={"nunca_produtos": ["CERVEJA", "", 7, "pão"]})
        t = self.usa("ofertas")
        self.assertNotIn("Cerveja", t)
        self.assertIn("Picanha", t, "o resto continua")
        S = self.S
        self.assertTrue(S.nunca_produto({"perfil": {"nunca_produtos": ["energético"]}}, "Energético Lata 473 ml"))
        self.assertTrue(S.nunca_produto({"perfil": {"nunca_produtos": ["Energetico"]}}, "Bebida ENERGÉTICA? não: Kit ENERGÉTICO 2 un"))
        self.assertFalse(S.nunca_produto({"perfil": {"nunca_produtos": ["getico"]}}, "Energético Lata"), "no começo de uma palavra")
        self.assertFalse(S.nunca_produto({"perfil": {}}, "Energético"))
        self.assertFalse(S.nunca_produto(None, "Energético"))

    def test_ofertas_e_filtros(self):
        S = self.S
        t = self.usa("ofertas")
        self.assertTrue(t.startswith("Ofertas (4 de 4, as de maior desconto primeiro; da busca de 01/11/2026):"), t)
        linhas = t.splitlines()[1:]
        self.assertTrue(linhas[0].startswith("- Detergente Finish 1 kg, no Mercado Livre: R$ 48,86 (era R$ 98,99, 51% menos), 1 kg, frete R$ 15,90 [Online]"), linhas)
        self.assertIn("- Cerveja lata, no Angeloni: R$ 2,00 (era R$ 4,00, 50% menos), com o clube da loja, até 10/11/2026 [Mercados]", linhas)
        self.assertNotIn("escondida", t, "a escondida pela pessoa não vai")
        self.assertNotIn("Amazon", t, "o marketplace fora da busca não vai")
        self.assertNotIn("Bistek", t, "os mercados da região com a opção desligada não vão")
        self.assertIn("Picanha", self.usa("ofertas", categoria="mercados", loja="gias"))
        self.assertNotIn("Detergente", self.usa("ofertas", categoria="mercados"))
        self.assertEqual(self.usa("ofertas", busca="café", limite=1).splitlines()[0], "Ofertas (1 de 1, as de maior desconto primeiro; da busca de 01/11/2026):")
        self.assertEqual(len(self.usa("ofertas", limite=2).splitlines()), 3)
        self.assertEqual(self.usa("ofertas", busca="abacaxi"), "Nenhuma oferta com esse filtro nas lojas acompanhadas.")
        with self.assertRaisesRegex(S.ErroFerramenta, "categoria vale: farmacias, mercados, petshops, online"):
            self.usa("ofertas", categoria="padarias")
        with self.assertRaisesRegex(S.ErroFerramenta, "limite é um número"):
            self.usa("ofertas", limite="muitos")
        self.prepara(online={"marketplaces": ["mercadolivre", "amazon"], "mercados_entrega": True})
        t = self.usa("ofertas")
        self.assertIn("Amazon", t)
        self.assertIn("Bistek", t)
        self.assertIn("frete grátis", t)
        self.prepara(categorias=["mercados"])
        self.assertNotIn("[Online]", self.usa("ofertas"), "categoria desligada não vai")

    def test_1_76_promocoes(self):
        """1.76.0 (o dono, aos quadros novos do CorrerIA: "Todos"): os itens da lista em oferta agora, em JSON, para o quadro
        Promoções: as ofertas do aviso de oferta da lista (o ofertas_da_lista), o maior desconto primeiro, até 12."""
        self.assertEqual(json.loads(self.usa("promocoes")), {"itens": [{"produto": "Café Pilão 500 g", "loja": "Giassi", "preco": 19.9, "preco_normal": 22.9}]})
        self.prepara(lista=[{"produto": p} for p in ("Café", "Café Pilão", "Cerveja lata", "Picanha", "Detergente Finish", "Oferta escondida", "Arroz 5 kg")])
        # a escondida, a do marketplace fora da busca (Café Melitta) e a dos mercados da região desligados (Arroz) não vão;
        # a oferta que bate com dois itens (Café e Café Pilão) vai uma vez
        self.assertEqual(json.loads(self.usa("promocoes"))["itens"], [
            {"produto": "Detergente Finish 1 kg", "loja": "Mercado Livre", "preco": 48.86, "preco_normal": 98.99},
            {"produto": "Cerveja lata", "loja": "Angeloni", "preco": 2.0, "preco_normal": 4.0, "ate": "2026-11-10"},
            {"produto": "Picanha kg", "loja": "Giassi", "preco": 59.9, "preco_normal": 89.9},
            {"produto": "Café Pilão 500 g", "loja": "Giassi", "preco": 19.9, "preco_normal": 22.9}])
        self.assertEqual(self.S.estados_lista()["binary_sensor.economia_oferta"]["attributes"]["itens"], 5, "o aviso de oferta da lista é a mesma conta")
        muitas = [{"id": f"x{i}", "rede": "giassi", "produto": f"Bolacha sabor {i}", "preco_oferta": 3 + i} for i in range(14)]
        self.ofertas({"versao": 2, "gerado_em": "2026-11-01T09:00:00-03:00", "categorias": [categoria("mercados", [("giassi", "Giassi", 1.0)], ofertas=muitas)]})
        self.config(categorias=["mercados"], lista=[{"produto": "Bolacha"}], correria=True)
        r = json.loads(self.usa("promocoes"))["itens"]
        self.assertEqual((len(r), r[0]), (12, {"produto": "Bolacha sabor 0", "loja": "Giassi", "preco": 3}), "sem o preço de antes: o mais barato primeiro")
        self.config(categorias=["mercados"], lista=[], correria=True)
        self.assertEqual(json.loads(self.usa("promocoes")), {"itens": []})

    def test_cupons(self):
        t = self.usa("cupons")
        self.assertEqual(t, "Cupons válidos:\n- Giassi: R$ 10 de desconto (código VALE10) (acima de R$ 150) até 30/11/2026\n"
                            "- Giassi: 20% em Colgate até 01/12/2026, guardado pela pessoa")
        self.config(categorias=["mercados"], correria=True)
        self.ofertas({"categorias": []})
        self.assertEqual(self.usa("cupons"), "Nenhum cupom válido nas lojas acompanhadas.")

    def test_por_na_lista(self):
        S = self.S
        rev = S.ler_config()["rev"]
        self.assertEqual(self.usa("por_na_lista", produto="  Pão   de forma "), "Pus Pão de forma na lista. O preço vem na próxima busca do app.")
        cfg = S.ler_config()
        self.assertEqual(cfg["lista"][-1], {"produto": "Pão de forma", "compras": []})
        self.assertEqual((cfg["rev"], cfg["mudou_por"]), (rev + 1, "CorrerIA"))
        self.assertEqual(S.DIARIO[-1], {"tipo": "novo", "produto": "Pão de forma", "item": {"produto": "Pão de forma", "compras": []}, "rev": rev + 1})
        self.assertEqual(self.usa("por_na_lista", produto="sabonete dove"),
                         "Pus Sabonete Dove na lista, de volta do histórico com 2 compra(s). O preço vem na próxima busca do app.")
        cfg = S.ler_config()
        self.assertEqual(cfg["lista"][-1], {"produto": "Sabonete Dove", "compras": ["2026-09-01", "2026-10-01"], "ean": "7891150037356"})
        self.assertEqual(cfg["historico"], [], "sai do histórico")
        self.assertEqual(self.usa("por_na_lista", produto="LEITE INTEGRAL"), "Leite integral já está na lista.")
        self.assertEqual(S.ler_config()["rev"], rev + 2, "nada mudou: nem grava")
        with self.assertRaisesRegex(S.ErroFerramenta, 'Falta "produto"'):
            self.usa("por_na_lista", produto="x")
        self.assertTrue(os.listdir(os.path.join(S.DATA, "versoes")), "guarda a versão anterior antes de gravar")

    def test_por_na_lista_com_listas_prontas(self):
        """1.27.0: com as listas prontas ligadas, todo item fica numa lista: a dita, ou a única."""
        S = self.S
        lc = lista_cfg()
        lc[0]["listas"] = ["sem"]
        self.prepara(opcoes={"listas": True}, listas=[], lista=lc)
        with self.assertRaisesRegex(S.ErroFerramenta, "não há nenhuma: crie uma com economia_nova_lista, ou no app em Agora › Nova lista"):
            self.usa("por_na_lista", produto="Pão de forma")
        self.prepara(opcoes={"listas": True}, listas=[{"id": "sem", "nome": "Compra semanal"}], lista=lc)
        self.assertEqual(self.usa("por_na_lista", produto="Pão de forma"), "Pus Pão de forma na lista Compra semanal. O preço vem na próxima busca do app.")
        self.assertEqual(S.ler_config()["lista"][-1], {"produto": "Pão de forma", "compras": [], "listas": ["sem"]}, "a única lista")
        self.prepara(opcoes={"listas": True}, listas=[{"id": "sem", "nome": "Compra semanal"}, {"id": "men", "nome": "Compra mensal"}], lista=lc)
        # 1.132.0: sem dizer qual lista, entra automaticamente na lista padrão (primeira quando nenhuma marcada)
        self.assertEqual(self.usa("por_na_lista", produto="Leite em pó"), "Pus Leite em pó na lista Compra semanal. O preço vem na próxima busca do app.")
        self.assertEqual(S.ler_config()["lista"][-1], {"produto": "Leite em pó", "compras": [], "listas": ["sem"]})
        # marcando outra como padrão, sem dizer qual lista vai para ela
        self.prepara(opcoes={"listas": True}, listas=[{"id": "sem", "nome": "Compra semanal"}, {"id": "men", "nome": "Compra mensal", "padrao": True}], lista=lc)
        self.assertEqual(self.usa("por_na_lista", produto="Manteiga"), "Pus Manteiga na lista Compra mensal. O preço vem na próxima busca do app.")
        self.assertEqual(S.ler_config()["lista"][-1], {"produto": "Manteiga", "compras": [], "listas": ["men"]})
        self.prepara(opcoes={"listas": True}, listas=[{"id": "sem", "nome": "Compra semanal"}, {"id": "men", "nome": "Compra mensal"}], lista=lc)
        with self.assertRaisesRegex(S.ErroFerramenta, r"lista vale: Compra semanal, Compra mensal\."):
            self.usa("por_na_lista", produto="Pão de forma", lista="Feira")
        self.assertEqual(self.usa("por_na_lista", produto="Pão de forma", lista="mensal"), "Pus Pão de forma na lista Compra mensal. O preço vem na próxima busca do app.")
        # já na lista, noutra lista pronta: entra também nesta (e a página que estava aberta junta)
        pagina = json.loads(json.dumps(S.ler_config()))
        self.assertEqual(self.usa("por_na_lista", produto="café pilão 500 g", lista="Compra mensal"), "Pus Café Pilão 500 g na lista Compra mensal.")
        self.assertEqual(S.ler_config()["lista"][0]["listas"], ["sem", "men"])
        self.assertEqual(S.DIARIO[-1], {"tipo": "lista", "produto": "Café Pilão 500 g", "lista": "men", "rev": S.ler_config()["rev"]})
        S.aplicar_diario(pagina, S.DIARIO[-1])
        self.assertEqual(pagina["lista"][0]["listas"], ["sem", "men"])
        self.assertEqual(self.usa("por_na_lista", produto="Café Pilão 500 g", lista="Compra semanal"), "Café Pilão 500 g já está na lista Compra semanal.")
        # economia_lista diz em qual lista está cada item e qual é a padrão
        t = self.usa("lista")
        self.assertIn("Listas prontas: Compra semanal (padrão), Compra mensal.", t)
        self.assertIn("- Café Pilão 500 g: em Compra semanal e Compra mensal; mais barato no Giassi", t)
        self.assertIn("- Leite integral: sem lista; sem preço na última busca", t)
        self.prepara(opcoes={"listas": True}, listas=[], lista=lc)
        self.assertIn("Listas prontas: nenhuma. Crie uma com economia_nova_lista.", self.usa("lista"))
        self.prepara(opcoes={"listas": False}, listas=[{"id": "sem", "nome": "Compra semanal"}], lista=lc)
        self.assertEqual(self.usa("por_na_lista", produto="Pão de forma"), "Pus Pão de forma na lista. O preço vem na próxima busca do app.", "desligadas: como antes")
        self.assertNotIn("Listas prontas", self.usa("lista"))

    def test_tirar_da_lista(self):
        S = self.S
        self.assertEqual(self.usa("tirar_da_lista", produto="cafe pilao"), "Tirei Café Pilão 500 g da lista. Ficou no histórico, com as compras.")
        cfg = S.ler_config()
        self.assertEqual([i["produto"] for i in cfg["lista"]], ["Leite integral", "Leite desnatado"])
        self.assertEqual(cfg["historico"][-1], {"produto": "Café Pilão 500 g", "compras": ["2026-10-05", "2026-10-19"], "saiu": HOJE})
        self.assertEqual(S.DIARIO[-1]["tipo"], "saiu")
        with self.assertRaisesRegex(S.ErroAmbiguo, '"leite" bate com mais de um item da lista: Leite integral; Leite desnatado. Pergunte qual e use o nome inteiro.'):
            self.usa("tirar_da_lista", produto="leite")
        with self.assertRaisesRegex(S.ErroFerramenta, '"Abacaxi" não está na lista'):
            self.usa("tirar_da_lista", produto="Abacaxi")
        self.usa("por_na_lista", produto="Café Pilão 500 g")
        self.usa("comprei", produto="Café Pilão 500 g")
        self.usa("tirar_da_lista", produto="Café Pilão 500 g")
        h = [x for x in S.ler_config()["historico"] if x["produto"] == "Café Pilão 500 g"]
        self.assertEqual((len(h), h[0]["compras"]), (1, ["2026-10-05", "2026-10-19", HOJE]), "de novo no histórico: junta as compras")
        # 1.30.0: os similares ligados vão e voltam com o item
        cfg = S.ler_config()
        cfg["lista"][0]["similares"] = True
        S.gravar_config(cfg)
        nome = cfg["lista"][0]["produto"]
        self.usa("tirar_da_lista", produto=nome)
        self.assertTrue(next(x for x in S.ler_config()["historico"] if x["produto"] == nome).get("similares"))
        self.usa("por_na_lista", produto=nome)
        self.assertIs(next(x for x in S.ler_config()["lista"] if x["produto"] == nome).get("similares"), True)
        self.usa("tirar_da_lista", produto=nome)
        cfg = S.ler_config()
        next(x for x in cfg["historico"] if x["produto"] == nome)["similares"] = True
        cfg["lista"].append({"produto": nome, "compras": []})
        S.gravar_config(cfg)
        self.usa("tirar_da_lista", produto=nome)
        self.assertNotIn("similares", next(x for x in S.ler_config()["historico"] if x["produto"] == nome), "saiu sem similares: o histórico também")

    def test_comprei(self):
        S = self.S
        self.assertEqual(self.usa("comprei", produto="Café Pilão 500 g"), "Anotei a compra de Café Pilão 500 g em 02/11/2026; deve acabar em 14 dia(s).")
        self.assertEqual(S.ler_config()["lista"][0]["compras"], ["2026-10-05", "2026-10-19", HOJE])
        self.assertEqual(self.usa("comprei", produto="Café Pilão 500 g"), "A compra de Café Pilão 500 g em 02/11/2026 já estava anotada.")
        self.assertEqual(self.usa("comprei", produto="leite integral", data="2026-10-30"), "Anotei a compra de Leite integral em 30/10/2026.")
        for ruim in ("2026-11-03", "ontem", "2026-13-01"):
            with self.assertRaisesRegex(S.ErroFerramenta, "data vale AAAA-MM-DD, até hoje"):
                self.usa("comprei", produto="Leite integral", data=ruim)
        self.config(lista=["Pão francês"], correria=True)
        self.usa("comprei", produto="pão francês")
        self.assertEqual(S.ler_config()["lista"], [{"produto": "Pão francês", "compras": [HOJE]}], "item antigo em texto vira item")

    def test_1_152_0_comprei_marca_nas_listas_prontas(self):
        """A compra de hoje pelo CorrerIA marca o item nas listas prontas em que ele está, como o Comprei hoje da tela: ele continuava
        para comprar na lista e no Roteiro."""
        S = self.S
        lc, cafe, hoje = lista_cfg(), S.norm("Café Pilão 500 g"), S.hoje_br()
        lc[0]["listas"], lc[1]["listas"] = ["sem", "men"], ["sem"]
        casa = lambda **kw: self.prepara(**dict({"opcoes": {"listas": True}, "lista": json.loads(json.dumps(lc)),  # noqa: E731
                                                 "listas": [{"id": "sem", "nome": "Compra semanal"}, {"id": "men", "nome": "Compra mensal", "comprados": ["sabao"]}]}, **kw))
        marcados = lambda c: {x["id"]: x.get("comprados") or [] for x in c["listas"]}  # noqa: E731
        casa()
        pagina = json.loads(json.dumps(S.ler_config()))
        self.usa("comprei", produto="café pilão 500 g")
        self.assertEqual(marcados(S.ler_config()), {"sem": [cafe], "men": ["sabao", cafe]}, "em todas as dele")
        self.assertNotIn(cafe, S.nomes_para_comprar(S.ler_config()))
        S.aplicar_diario(pagina, S.DIARIO[-1])
        self.assertEqual(marcados(pagina), {"sem": [cafe], "men": ["sabao", cafe]}, "a página com a revisão velha junta")
        # desmarcado na tela e comprado outra vez no mesmo dia: a data já está, a marca volta
        c = S.ler_config()
        c["listas"][0]["comprados"] = []
        S.gravar_config(c)
        self.assertIn("já estava anotada", self.usa("comprei", produto="Café Pilão 500 g"))
        self.assertEqual((marcados(S.ler_config())["sem"], S.ler_config()["lista"][0]["compras"].count(hoje)), ([cafe], 1))
        rev = S.ler_config()["rev"]
        self.usa("comprei", produto="Café Pilão 500 g")
        self.assertEqual(S.ler_config()["rev"], rev, "nada mudou, nada gravado")
        # vários itens da mesma compra
        casa()
        self.usa("comprei", produto="Café Pilão 500 g", outros=[lc[1]["produto"]])
        self.assertEqual(marcados(S.ler_config()), {"sem": [cafe, S.norm(lc[1]["produto"])], "men": ["sabao", cafe]})
        # a compra de outro dia só anota a data; com as listas desligadas, também
        for kw, data in (({}, "2026-10-30"), ({"opcoes": {"listas": False}}, hoje)):
            casa(**kw)
            self.usa("comprei", produto="Café Pilão 500 g", data=data)
            self.assertEqual(marcados(S.ler_config()), {"sem": [], "men": ["sabao"]}, (kw, data))
            self.assertIn(data, S.ler_config()["lista"][0]["compras"])

    def test_diario_junta_a_gravacao_da_pagina(self):
        """A página abriu antes: a gravação dela (revisão velha) não perde o que a CorrerIA fez."""
        S = self.S
        pagina = json.loads(json.dumps(S.ler_config()))
        self.usa("por_na_lista", produto="Sabonete Dove")
        self.usa("tirar_da_lista", produto="Leite desnatado")
        self.usa("comprei", produto="Leite integral")
        for d in [x for x in S.DIARIO if x["rev"] > pagina["rev"]]:
            S.aplicar_diario(pagina, d)
        self.assertEqual([i["produto"] for i in pagina["lista"]], ["Café Pilão 500 g", "Leite integral", "Sabonete Dove"])
        self.assertEqual(pagina["lista"][1]["compras"], [HOJE])
        self.assertEqual([h["produto"] for h in pagina["historico"]], ["Leite desnatado"], "o Sabonete sai e o Leite desnatado entra")

    def test_mudar_item_nova_lista_e_cupom(self):
        """1.51.0 (o dono: "todas"): a quantidade e o setor, a lista pronta nova e o cupom guardado, com o diário."""
        S = self.S
        pagina = json.loads(json.dumps(S.ler_config()))
        self.assertEqual(self.usa("mudar_item", produto="leite integral", quantidade=3, setor="farmacia"), "Leite integral: 3 unidades, comprar na farmácia.")
        it = S.ler_config()["lista"][1]
        self.assertEqual((it["qtd"], it["setor"]), (3, "farmacias"))
        self.usa("mudar_item", produto="Leite integral", quantidade=1)
        self.assertNotIn("qtd", S.ler_config()["lista"][1], "1 é o padrão: sai")
        for args, erro in (({"produto": "Leite integral"}, "quantidade, setor ou lista"), ({"produto": "Leite integral", "quantidade": 0}, "de 1 a 99"),
                           ({"produto": "Leite integral", "setor": "padaria"}, "mercado, farmacia, petshop ou automatico"),
                           ({"produto": "Leite integral", "lista": "Semanal"}, "listas prontas estão desligadas"), ({"produto": "Leite"}, "mais de um item")):
            with self.assertRaisesRegex(S.ErroFerramenta, erro):
                self.usa("mudar_item", **args)
        with self.assertRaisesRegex(S.ErroFerramenta, "listas prontas estão desligadas"):
            self.usa("nova_lista", nome="Churrasco")
        self.prepara(opcoes={"listas": True}, listas=[{"id": "sem", "nome": "Compra semanal"}])
        pagina = json.loads(json.dumps(S.ler_config()))
        self.assertTrue(self.usa("nova_lista", nome="Churrasco").startswith("Lista pronta criada: Churrasco."))
        self.assertEqual([x["nome"] for x in S.ler_config()["listas"]], ["Compra semanal", "Churrasco"])
        with self.assertRaisesRegex(S.ErroFerramenta, "Já tem uma lista"):
            self.usa("nova_lista", nome="churrasco")
        self.assertEqual(self.usa("por_na_lista", produto="Picanha", lista="Churrasco"), "Pus Picanha na lista Churrasco. O preço vem na próxima busca do app.")
        t = self.usa("guardar_cupom", loja="giassi", beneficio="15% em carnes", codigo="CARNE15", valido_ate="2026-11-20")
        self.assertEqual(t, "Cupom guardado: Giassi, 15% em carnes (código CARNE15), até 20/11/2026.")
        self.assertIn("15% em carnes", self.usa("cupons"))
        with self.assertRaisesRegex(S.ErroFerramenta, "já está guardado"):
            self.usa("guardar_cupom", loja="Giassi", beneficio="15% em carnes", codigo="CARNE15")
        with self.assertRaisesRegex(S.ErroFerramenta, "Loja não encontrada: Padaria. As lojas acompanhadas: "):
            self.usa("guardar_cupom", loja="Padaria", beneficio="x")
        for dia in ("amanhã", "2027-02-31"):  # 1.153.6: um dia que não existe passava
            with self.assertRaisesRegex(S.ErroFerramenta, "valido_ate"):
                self.usa("guardar_cupom", loja="Giassi", beneficio="y", valido_ate=dia)
        with self.assertRaisesRegex(S.ErroFerramenta, "^Falta a loja. As lojas acompanhadas: "):
            self.usa("guardar_cupom", beneficio="y")
        self.usa("mudar_item", produto="Café Pilão 500 g", setor="mercado", quantidade=2)
        # 1.54.0: o Mover para a lista e o Automático do Selecionar
        self.assertEqual(self.usa("mudar_item", produto="Picanha", lista="Compra semanal"), "Picanha: na lista Compra semanal.")
        self.assertEqual(next(i for i in S.ler_config()["lista"] if i["produto"] == "Picanha")["listas"], ["sem"], "sai das outras")
        with self.assertRaisesRegex(S.ErroFerramenta, "lista vale: Compra semanal, Churrasco"):
            self.usa("mudar_item", produto="Picanha", lista="Feira")
        self.usa("mudar_item", produto="Leite integral", setor="farmacia")
        self.assertEqual(self.usa("mudar_item", produto="Leite integral", setor="automatico"), "Leite integral: onde comprar automático.")
        self.assertNotIn("setor", next(i for i in S.ler_config()["lista"] if i["produto"] == "Leite integral"))
        # a página que estava aberta junta tudo ao gravar
        for d in [x for x in S.DIARIO if x["rev"] > pagina["rev"]]:
            S.aplicar_diario(pagina, d)
        self.assertEqual([x["nome"] for x in pagina["listas"]], ["Compra semanal", "Churrasco"])
        self.assertEqual(pagina["cupons_meus"][-1]["beneficio"], "15% em carnes")
        cafe = next(i for i in pagina["lista"] if i["produto"] == "Café Pilão 500 g")
        self.assertEqual((cafe["qtd"], cafe["setor"]), (2, "mercados"))
        self.assertEqual(next(i for i in pagina["lista"] if i["produto"] == "Picanha")["listas"], ["sem"])
        self.assertNotIn("setor", next(i for i in pagina["lista"] if i["produto"] == "Leite integral"))

    # ----- 1.46.1: a Reposição (HOJE é 2026-11-02) -----
    REPOR = [{"id": "aaaa1", "nome": "Filtro de água", "cada": 6, "unidade": "mes", "desde": "2026-04-30"},
             {"id": "bbbb2", "nome": "Ração 15 kg", "cada": 30, "unidade": "dia", "desde": "2026-10-20"},
             {"id": "cccc3", "nome": "Vitamina D", "cada": 2, "unidade": "semana", "desde": "2026-10-19", "origem": "cronologia"},
             {"id": "dddd4", "nome": "Pilhas AA", "cada": "muitas", "unidade": "ano", "desde": "2026-11-01", "origem": "inventario"},
             {"nome": "", "cada": 1}, {"id": "eeee5", "nome": "Sem data", "cada": 1}, "torto"]

    def test_reposicao(self):
        self.assertEqual(self.usa("reposicao"), "A Reposição está vazia.")
        self.prepara(reposicao=json.loads(json.dumps(self.REPOR)))
        self.assertEqual(self.usa("reposicao").split("\n"), [
            "Reposição (4 itens; 2 para repor).",
            "- Filtro de água: a cada 6 meses; na hora de repor, desde 30/10/2026",
            "- Vitamina D (remédio do CronologIA): a cada 2 semanas; na hora de repor",
            "- Ração 15 kg: a cada 30 dias; volta em 19/11/2026",
            "- Pilhas AA (consumível do InventarIA): a cada 30 dias; volta em 01/12/2026"])
        self.assertEqual(self.S.ler_config()["reposicao"], self.REPOR, "ler não grava nada")

    def test_1_144_0_a_reposicao_diz_o_mesmo_que_o_agora(self):
        """1.144.0 (a revisão final): dizia «1 na hora de repor», e o Pôr todos do Agora (economia_por_acabando) punha seis: os
        que vencem em até 7 dias e os que acabam no InventarIA não apareciam."""
        rep = [{"id": "r1", "nome": "Café", "cada": 2, "unidade": "semana", "desde": "2026-10-19"},  # hoje
               {"id": "r2", "nome": "Detergente", "cada": 30, "unidade": "dia", "desde": "2026-10-10"},  # 09/11: daqui a 7 dias
               {"id": "r3", "nome": "Arroz", "cada": 1, "unidade": "mes", "desde": "2026-08-15"},  # venceu, e já está na lista
               {"id": "r4", "nome": "Sabonete", "cada": 30, "unidade": "dia", "desde": "2026-10-11"}]  # 10/11: daqui a 8 dias
        self.prepara(reposicao=rep, lista=[{"produto": "Fio dental"}, {"produto": "Arroz"}], repor={"inventario": True})
        with self._cons():
            t = self.usa("reposicao").split("\n")
            linhas = [x for x in json.loads(self.usa("agora"))["linhas"] if x["tipo"] != "compras"]
            texto = self.usa("por_acabando")
        self.assertEqual(t, [
            "Reposição (4 itens; 2 para repor).",
            "- Arroz: a cada 1 mês; na hora de repor, desde 15/09/2026; já está na lista",
            "- Café: a cada 2 semanas; na hora de repor",
            "- Detergente: a cada 30 dias; volta em 09/11/2026, já no Para repor",
            "- Sabonete: a cada 30 dias; volta em 10/11/2026",
            "Acabando no InventarIA (4): Vitamina D (acabou em 01/10), Pilhas AA (acabou em 25/10), Pasta térmica (acaba hoje), Esponja (acaba em 09/11)."])
        self.assertEqual(len(linhas), 6, "o Agora mostra os mesmos 2 + 4")
        self.assertTrue(texto.startswith("Pus 6 itens na lista: Café, Detergente, Vitamina D, Pilhas AA, Pasta térmica, Esponja."), texto)
        self.prepara(reposicao=[], lista=[], repor={"inventario": True})
        with self._cons([{"nome": "Esponja", "dura_ate": "2026-11-09"}]):
            self.assertEqual(self.usa("reposicao"), "A Reposição está vazia.\nAcabando no InventarIA (1): Esponja (acaba em 09/11).")

    def test_1_144_0_argumento_que_a_ferramenta_nao_tem(self):
        """FA-L02: a IA mandava a quantidade no por_na_lista, o app respondia «Pus …» e a quantidade se perdia. A frase do
        InventarIA e do OdisseIA, com o que vale: a IA corrige na hora."""
        S = self.S
        antes = S.ler_config()
        for nome, a, msg in (("por_na_lista", {"produto": "Leite", "quantidade": 3}, "Argumento desconhecido: quantidade. Valem: produto, lista."),
                             ("lista", {"cor": "azul", "agora": 1}, "Argumento desconhecido: agora, cor. Valem: nenhum."),
                             ("ler_arquivo", {"foto": "x"}, "Argumento desconhecido: foto. Valem: dica, nota."),
                             ("fazer_backup", {"nome": "x"}, "Argumento desconhecido: nome. Valem: nenhum.")):
            with self.subTest(nome=nome), self.assertRaises(S.ErroFerramenta) as e:
                S.usar_ferramenta(nome, a, "Claude")
            self.assertEqual(str(e.exception), msg)
        self.assertEqual(S.ler_config(), antes, "nada foi gravado")
        self.assertIn("lista", self.usa("por_na_lista", produto="Pão de queijo"))

    def test_1_65_agora(self):
        """1.65.0: o agora do Agora do CorrerIA: o que está na hora de repor (e não está na lista) e, 1.97.0, cada item da lista
        (o dono: "colocar do economia a lista de compras mesmo e não só a info que tem 14"), com quantas unidades e o mais barato."""
        self.prepara(reposicao=json.loads(json.dumps(self.REPOR)))
        r = json.loads(self.usa("agora"))
        self.assertEqual(r["linhas"], [{"texto": "Filtro de água", "detalhe": "venceu em 30/10", "tom": "hoje", "tipo": "repor"},
                                       {"texto": "Vitamina D", "detalhe": "hora de repor", "tom": "hoje", "tipo": "repor"},
                                       {"texto": "Café Pilão 500 g", "detalhe": "R$ 19,90 · Giassi", "tipo": "compras"},
                                       {"texto": "Leite integral", "tipo": "compras"},
                                       {"texto": "Leite desnatado", "tipo": "compras"}])
        self.assertEqual(r["total"], 5)
        self.prepara(reposicao=json.loads(json.dumps(self.REPOR)), lista=[{"produto": "Vitamina D"}])
        self.assertEqual(json.loads(self.usa("agora"))["linhas"], [{"texto": "Filtro de água", "detalhe": "venceu em 30/10", "tom": "hoje", "tipo": "repor"},
                                                                    {"texto": "Vitamina D", "tipo": "compras"}], "o que já está na lista sai do Para repor")
        self.prepara(lista=[{"produto": "Leite integral", "qtd": 3}, {"produto": "leite integral"}, {"produto": "Café Pilão 500 g", "qtd": 2}])
        self.assertEqual(json.loads(self.usa("agora")), {"linhas": [{"texto": "Leite integral", "detalhe": "3 unidades", "tipo": "compras"},
                                                                    {"texto": "Café Pilão 500 g", "detalhe": "2 unidades · R$ 19,90 · Giassi", "tipo": "compras"}],
                                                         "total": 2}, "o mesmo item uma vez só; as unidades e o preço juntos")
        self.prepara(lista=[{"produto": f"Item {k}"} for k in range(45)])
        r = json.loads(self.usa("agora"))
        self.assertEqual((len(r["linhas"]), r["total"], r["linhas"][-1]["texto"]), (40, 45, "Item 39"), "até 40 linhas; o total conta todos")
        self.prepara(lista=[])
        self.assertEqual(json.loads(self.usa("agora")), {"linhas": [], "total": 0})

    # ----- 1.133.0 (o dono: "a reposição são compras fixas, então a cada X tempo tem que aparecer para adicionar no agora do
    # economia os da reposição, e tem os consumiveis que acabaram e estão acabando no inventaria, eles também devem ter opção
    # para adicionar no agora") -----
    CONS = [{"nome": "Pilhas AA", "detalhe": "Casa", "dura_ate": "2026-10-25"}, {"nome": "Pasta térmica", "dura_ate": "2026-11-02"},
            {"nome": "Fio dental", "dura_ate": "2026-11-03"}, {"nome": "Esponja", "dura_ate": "2026-11-09"}, {"nome": "Sabão em pó", "dura_ate": "2026-11-10"},
            {"nome": "Sem data"}, {"nome": "Data torta", "dura_ate": "amanhã"}, {"nome": "Vitamina D", "dura_ate": "2026-10-01"}, "torto"]

    def _cons(self, itens=None):
        self.S._CONS_GUARDADOS.update(t=0.0, itens=None)
        return unittest.mock.patch.object(self.S, "consumiveis_inventario", return_value={"itens": self.CONS if itens is None else itens, "aviso": ""})

    def test_1_133_0_o_agora_com_o_que_acaba_no_inventaria(self):
        S = self.S
        self.prepara(reposicao=json.loads(json.dumps(self.REPOR)), lista=[{"produto": "Fio dental"}], repor={"inventario": True})
        with self._cons() as ler:
            r = json.loads(self.usa("agora"))
            self.usa("agora")
        self.assertEqual(ler.call_count, 1, "o CorrerIA relê o agora a cada minuto: o InventarIA, de 60 em 60 s")
        self.assertEqual([x for x in r["linhas"] if x["tipo"] != "compras"], [
            {"texto": "Filtro de água", "detalhe": "venceu em 30/10", "tom": "hoje", "tipo": "repor"},
            {"texto": "Vitamina D", "detalhe": "hora de repor", "tom": "hoje", "tipo": "repor"},
            {"texto": "Pilhas AA", "detalhe": "acabou em 25/10 no InventarIA", "tom": "hoje", "tipo": "inventario"},
            {"texto": "Pasta térmica", "detalhe": "acaba hoje no InventarIA", "tom": "hoje", "tipo": "inventario"},
            {"texto": "Esponja", "detalhe": "acaba em 09/11 no InventarIA", "tipo": "inventario"}],
            "a Vitamina D na hora de repor uma vez só; o Fio dental já está na lista; o Sabão em pó acaba daqui a 8 dias")
        self.assertEqual(S._acaba_txt("2026-11-03", HOJE), "acaba amanhã")
        self.prepara(reposicao=json.loads(json.dumps(self.REPOR)), lista=[])
        with self._cons() as ler:
            self.assertEqual([x["tipo"] for x in json.loads(self.usa("agora"))["linhas"]], ["repor", "repor"], "sem Consumíveis do InventarIA, nada de lá")
        self.assertFalse(ler.called)

    def test_1_134_0_o_para_repor_vai_7_dias_antes(self):
        """1.134.0 (o dono: "Sim, 7 dias antes"; "e também mostra as que já venceram na reposição"): o agora e o por_acabando
        levam o vencido, o do dia e o que vence em até 7 dias, o mais atrasado primeiro; nunca antes de um dia da contagem."""
        S = self.S
        rep = [{"id": "r1", "nome": "Sabonete", "cada": 30, "unidade": "dia", "desde": "2026-10-11"},  # 10/11: daqui a 8 dias
               {"id": "r2", "nome": "Detergente", "cada": 30, "unidade": "dia", "desde": "2026-10-10"},  # 09/11: daqui a 7 dias
               {"id": "r3", "nome": "Amaciante", "cada": 1, "unidade": "mes", "desde": "2026-10-03"},  # 03/11: amanhã
               {"id": "r4", "nome": "Café", "cada": 2, "unidade": "semana", "desde": "2026-10-19"},  # hoje
               {"id": "r5", "nome": "Arroz", "cada": 1, "unidade": "mes", "desde": "2026-08-15"},  # venceu em 15/09
               {"id": "r6", "nome": "Pão", "cada": 1, "unidade": "semana", "desde": HOJE},  # recomeçou hoje: só daqui a 1 dia
               {"id": "r7", "nome": "Leite", "cada": 1, "unidade": "semana", "desde": "2026-11-01"},  # 08/11, 6 dias antes
               {"id": "r8", "nome": "Banana", "cada": 2, "unidade": "dia", "desde": "2026-11-01"}]  # 03/11: um dia antes
        self.prepara(reposicao=rep, lista=[])
        self.assertEqual(json.loads(self.usa("agora"))["linhas"], [
            {"texto": "Arroz", "detalhe": "venceu em 15/09", "tom": "hoje", "tipo": "repor"},
            {"texto": "Café", "detalhe": "hora de repor", "tom": "hoje", "tipo": "repor"},
            {"texto": "Amaciante", "detalhe": "repor amanhã", "tipo": "repor"},
            {"texto": "Banana", "detalhe": "repor amanhã", "tipo": "repor"},
            {"texto": "Leite", "detalhe": "repor em 08/11", "tipo": "repor"},
            {"texto": "Detergente", "detalhe": "repor em 09/11", "tipo": "repor"}],
            "o Sabonete (8 dias) fica de fora; o Pão, que recomeçou hoje, também")
        self.assertEqual([S.repor_no_agora(dict(rep[5], desde=d), HOJE) for d in ("2026-11-01", "2026-10-27", "2026-10-26")], [True, True, True])
        self.assertEqual([S.repor_no_agora({"nome": "x", "cada": 1, "unidade": "dia", "desde": d}, HOJE) for d in (HOJE, "2026-11-01", "2026-10-01")],
                         [False, True, True], "o de 1 dia só no dia (ou vencido)")
        self.assertEqual(S.estado_hora_de_repor(S.ler_config(), HOJE)["state"], 2, "o sensor conta só o que já venceu")
        txt = self.usa("por_acabando", de="reposicao")
        self.assertEqual(txt, "Pus 6 itens na lista: Arroz, Café, Amaciante, Banana, Leite, Detergente. O preço vem na próxima busca do app.")
        self.assertEqual({r["nome"]: r["desde"] for r in S.ler_config()["reposicao"]}["Sabonete"], "2026-10-11", "fora dos 7 dias, a contagem fica")

    def test_1_133_0_com_listas_prontas_o_agora_olha_a_padrao(self):
        """O «já está na lista» do agora é o da lista em que a IA põe: a padrão (como o Agora da tela, com a lista aberta)."""
        listas = [{"id": "sem", "nome": "Semanal", "padrao": True}, {"id": "mes", "nome": "Mensal"}]
        self.prepara(reposicao=json.loads(json.dumps(self.REPOR)), opcoes={"listas": True}, listas=listas,
                     lista=[{"produto": "Vitamina D", "listas": ["mes"]}, {"produto": "Filtro de água", "listas": ["sem"]}])
        r = json.loads(self.usa("agora"))
        self.assertEqual([x["texto"] for x in r["linhas"] if x["tipo"] == "repor"], ["Vitamina D"], "na Mensal não é na Semanal, a padrão")
        self.assertEqual(r["linhas"][0]["detalhe"], "hora de repor · já em outra lista")
        self.assertNotIn("precisam_de_atencao", r, "1.144.0: os dois já estão em alguma lista: nada a fazer")

    def test_1_144_0_o_numero_do_agora(self):
        """O número vermelho do Agora (o dono: "vamos entender aquele numero que aparece no agora em vermelho por: tudo que eu
        preciso tomar alguma ação."): as linhas do Para repor e do Acabando no InventarIA fora de toda lista de compras."""
        self.prepara(reposicao=json.loads(json.dumps(self.REPOR)), lista=[{"produto": "Fio dental"}], repor={"inventario": True})
        with self._cons():
            r = json.loads(self.usa("agora"))
        self.assertEqual(r["precisam_de_atencao"], 5, "2 para repor e 3 acabando; o Fio dental já está na lista")
        listas = [{"id": "sem", "nome": "Semanal", "padrao": True, "comprados": ["filtro de agua"]}, {"id": "mes", "nome": "Mensal"}]
        self.prepara(reposicao=json.loads(json.dumps(self.REPOR)), opcoes={"listas": True}, listas=listas,
                     lista=[{"produto": "Vitamina D", "listas": ["mes"]}, {"produto": "Filtro de água", "listas": ["sem"]}])
        r = json.loads(self.usa("agora"))
        self.assertEqual((r["precisam_de_atencao"], [x["texto"] for x in r["linhas"] if x["tipo"] == "repor"]), (1, ["Filtro de água", "Vitamina D"]),
                         "o comprado nesta rodada, de novo na hora de repor, falta; o da Mensal, não")
        antes = json.loads(json.dumps(self.S.ler_config()))
        self.assertTrue(self.usa("por_acabando", de="reposicao").startswith("Pus 2 itens na lista Semanal: Filtro de água, Vitamina D."))
        cfg = self.S.ler_config()
        self.assertEqual(cfg["listas"][0].get("comprados"), [], "volta a faltar na Semanal, como no Pôr na lista da tela")
        self.assertNotIn("precisam_de_atencao", json.loads(self.usa("agora")))
        self.S.aplicar_diario(antes, {"tipo": "lista", "produto": "Filtro de água", "lista": "sem"})
        self.assertEqual((antes["listas"][0]["comprados"], antes["lista"][1]["listas"]), ([], ["sem"]), "e na página que gravou com a revisão de antes")

    def test_1_133_0_por_acabando(self):
        S = self.S
        listas = [{"id": "sem", "nome": "Semanal", "padrao": True}, {"id": "mes", "nome": "Mensal"}]
        self.prepara(reposicao=json.loads(json.dumps(self.REPOR)), opcoes={"listas": True}, listas=listas, repor={"inventario": True},
                     lista=[{"produto": "Fio dental", "listas": ["sem"]}, {"produto": "Esponja", "listas": ["mes"]}],
                     historico=[{"produto": "Pilhas AA", "compras": ["2026-05-01"], "saiu": "2026-06-01"}])
        pagina = json.loads(json.dumps(S.ler_config()))
        with self._cons():
            txt = self.usa("por_acabando")
        self.assertEqual(txt, "Pus 5 itens na lista Semanal: Filtro de água, Vitamina D, Pilhas AA, Pasta térmica, Esponja. O preço vem na próxima busca do app.")
        cfg = S.ler_config()
        na = {i["produto"]: i.get("listas") for i in cfg["lista"]}
        self.assertEqual((na["Esponja"], na["Fio dental"], na["Pilhas AA"]), (["mes", "sem"], ["sem"], ["sem"]), "a Esponja da Mensal entra também na Semanal")
        self.assertEqual(next(i for i in cfg["lista"] if i["produto"] == "Pilhas AA")["compras"], ["2026-05-01"], "volta do histórico com as compras")
        self.assertEqual({r["nome"]: r["desde"] for r in cfg["reposicao"] if isinstance(r, dict) and r.get("id") in ("aaaa1", "cccc3", "bbbb2")},
                         {"Filtro de água": HOJE, "Vitamina D": HOJE, "Ração 15 kg": "2026-10-20"}, "a contagem recomeça só do que entrou")
        with self._cons():
            self.assertEqual(self.usa("por_acabando"), "Nada para repor nem acabando no InventarIA fora da lista Semanal.")
            self.assertEqual(self.usa("por_acabando", de="reposicao", lista="mensal"), "Nada para repor fora da lista Mensal.", "a contagem já recomeçou")
            self.assertEqual(self.usa("por_acabando", de="inventario", lista="Mensal"), "Pus 4 itens na lista Mensal: Vitamina D, Pilhas AA, Pasta térmica, Fio dental. O preço vem na próxima busca do app.")
            self.assertEqual(self.usa("por_acabando", de="inventario", lista="Mensal"), "Nada acabando no InventarIA fora da lista Mensal.")
            with self.assertRaisesRegex(S.ErroFerramenta, "de vale tudo, reposicao ou inventario"):
                self.usa("por_acabando", de="geladeira")
        # a página com a revisão de antes: o diário refaz com os nomes, sem ler o InventarIA de novo
        pagina["lista"] = [i for i in pagina["lista"] if i["produto"] != "Esponja"]  # enquanto isso, a pessoa tirou a esponja na tela
        with self._cons() as ler:
            for d in [x for x in S.DIARIO if x["rev"] > pagina["rev"]]:
                S.aplicar_diario(pagina, d)
        self.assertFalse(ler.called)
        self.assertEqual(sorted(i["produto"] for i in pagina["lista"] if "sem" in (i.get("listas") or [])),
                         ["Esponja", "Filtro de água", "Fio dental", "Pasta térmica", "Pilhas AA", "Vitamina D"])
        self.assertEqual(next(r for r in pagina["reposicao"] if isinstance(r, dict) and r.get("id") == "aaaa1")["desde"], HOJE)

    def test_1_133_0_por_acabando_sem_listas_prontas_e_sem_o_inventaria(self):
        self.prepara(reposicao=json.loads(json.dumps(self.REPOR)), lista=[{"produto": "Vitamina D"}])
        with self._cons() as ler:
            self.assertEqual(self.usa("por_acabando"), "Pus 1 item na lista: Filtro de água. O preço vem na próxima busca do app.")
            self.assertEqual(self.usa("por_acabando", de="inventario"), "Nada acabando no InventarIA fora da lista.")
        self.assertFalse(ler.called, "sem Consumíveis do InventarIA, o InventarIA nem é lido")

    def test_reposicao_os_meses_pelo_calendario(self):
        prox = lambda desde, n, un="mes": self.S.repor_proxima({"desde": desde, "cada": n, "unidade": un})
        self.assertEqual([prox("2026-01-31", 1), prox("2026-08-31", 6), prox("2026-11-15", 2), prox("2026-12-31", 12), prox("2024-01-31", 1)],
                         ["2026-02-28", "2027-02-28", "2027-01-15", "2027-12-31", "2024-02-29"])
        self.assertEqual([prox("2026-12-25", 1, "semana"), prox("2026-12-25", 10, "dia")], ["2027-01-01", "2027-01-04"])

    def test_repor(self):
        S = self.S
        self.prepara(reposicao=json.loads(json.dumps(self.REPOR)))
        rev = S.ler_config()["rev"]
        self.assertEqual(self.usa("repor", item="Sabão em pó", a_cada=3, unidade="semanas"), "Pus Sabão em pó na Reposição, a cada 3 semanas: volta em 23/11/2026.")
        c = S.ler_config()
        novo = c["reposicao"][-1]
        self.assertEqual((c["rev"], c["mudou_por"], {k: v for k, v in novo.items() if k != "id"}),
                         (rev + 1, "CorrerIA", {"nome": "Sabão em pó", "cada": 3, "unidade": "semana", "desde": HOJE}))
        self.assertRegex(novo["id"], r"^r[0-9a-f]{8}$")
        self.assertEqual(len(c["reposicao"]), 5, "o que não valia (sem nome, sem data) sai ao gravar")
        # o mesmo item com outro intervalo: muda, e o tempo continua de onde estava
        self.assertEqual(self.usa("repor", item="ração 15 KG", a_cada=1, unidade="meses"), "Ração 15 kg agora volta a cada 1 mês: a próxima em 20/11/2026.")
        r = next(x for x in S.ler_config()["reposicao"] if x["id"] == "bbbb2")
        self.assertEqual((r["cada"], r["unidade"], r["desde"]), (1, "mes", "2026-10-20"))
        self.assertEqual(self.usa("repor", item="Ração 15 kg", a_cada=1, unidade="mês"), "Ração 15 kg já está na Reposição, a cada 1 mês.")
        self.assertEqual(self.usa("repor", item="Fio dental", a_cada=45), "Pus Fio dental na Reposição, a cada 45 dias: volta em 17/12/2026.", "sem a unidade, dias")
        self.assertEqual(S.ler_config()["rev"], rev + 3, "o que não mudou não grava")
        for ruim in ({"item": "Fio", "a_cada": 0}, {"item": "Fio", "a_cada": 366}, {"item": "Fio", "a_cada": "x"}, {"item": "Fio", "a_cada": True},
                     {"item": "Fio", "a_cada": 2, "unidade": "anos"}, {"item": "Fio"}):
            with self.assertRaises(S.ErroFerramenta) as e:
                self.usa("repor", **ruim)
            self.assertEqual(str(e.exception), "a_cada vale de 1 a 365, e unidade, dias, semanas ou meses.", ruim)
        with self.assertRaises(S.ErroFerramenta):
            self.usa("repor", item="", a_cada=2)
        self.prepara(reposicao=[{"id": f"r{i:04d}", "nome": f"Item {i}", "cada": 1, "unidade": "dia", "desde": HOJE} for i in range(200)])
        with self.assertRaises(S.ErroFerramenta) as e:
            self.usa("repor", item="Mais um", a_cada=2)
        self.assertEqual(str(e.exception), "A Reposição chegou a 200 itens.")

    def test_repor_dias(self):
        """1.108.0: o − e o + da linha da Reposição, pelo CorrerIA: o intervalo em dias, de 1 a 365, o tempo de onde estava."""
        S = self.S
        self.prepara(reposicao=json.loads(json.dumps(self.REPOR)))
        rev = S.ler_config()["rev"]
        self.assertEqual(self.usa("repor_dias", item="Ração 15 kg", dias=3), "Ração 15 kg agora volta a cada 33 dias: a próxima em 22/11/2026.")
        self.assertEqual(self.usa("repor_dias", item="ração 15 KG", dias=-2), "Ração 15 kg agora volta a cada 31 dias: a próxima em 20/11/2026.")
        r = next(x for x in S.ler_config()["reposicao"] if x["id"] == "bbbb2")
        self.assertEqual((r["cada"], r["unidade"], r["desde"]), (31, "dia", "2026-10-20"))
        # os meses e as semanas viram dias: 6 meses de 30/04 vão até 30/10 (183 dias)
        self.assertEqual(self.usa("repor_dias", item="Filtro de água", dias=1), "Filtro de água agora volta a cada 184 dias: a próxima em 31/10/2026.")
        self.assertEqual(self.usa("repor_dias", item="Vitamina D", dias=-1), "Vitamina D agora volta a cada 13 dias: a próxima em 01/11/2026.")
        self.assertEqual(next(x for x in S.ler_config()["reposicao"] if x["id"] == "cccc3")["origem"], "cronologia", "o de outro app continua dele")
        self.assertEqual(self.usa("repor_dias", item="Vitamina D", dias=-40), "Vitamina D agora volta a cada 1 dia: a próxima em 20/10/2026.", "nunca abaixo de 1")
        self.assertEqual(self.usa("repor_dias", item="Vitamina D", dias=-1), "Vitamina D já volta a cada 1 dia: não fica abaixo disso.")
        self.assertEqual(S.ler_config()["rev"], rev + 5, "o que não mudou não grava")
        with self.assertRaises(S.ErroFerramenta) as e:
            self.usa("repor_dias", item="Filtro de água", dias=200)
        self.assertIn("vai até 365", str(e.exception))
        for ruim in (0, "2", True, 366, -366, None):
            with self.assertRaises(S.ErroFerramenta) as e:
                self.usa("repor_dias", item="Ração 15 kg", dias=ruim)
            self.assertEqual(str(e.exception), "dias vale de -365 a 365 (sem o zero): os dias a mais, ou a menos com o sinal de menos.", ruim)
        with self.assertRaises(S.ErroFerramenta) as e:
            self.usa("repor_dias", item="Arroz", dias=1)
        self.assertEqual(str(e.exception), '"Arroz" não está na Reposição. Veja os nomes em economia_reposicao.')

    def test_reposto(self):
        S = self.S
        self.prepara(reposicao=json.loads(json.dumps(self.REPOR)), sync={"ativo": True, "entidade": "todo.compras"})
        self.assertEqual(self.usa("reposto", item="filtro"), "Filtro de água: a contagem recomeçou hoje; volta em 02/05/2027.")
        self.assertEqual(next(x for x in S.ler_config()["reposicao"] if x["id"] == "aaaa1")["desde"], HOJE)
        self.assertEqual(self.usa("reposto", item="Filtro de água"), "A contagem de Filtro de água já começou hoje: volta em 02/05/2027.")
        self.assertIn("; 1 para repor)", self.usa("reposicao"))
        for nome, msg in (("Arroz", '"Arroz" não está na Reposição. Veja os nomes em economia_reposicao.'),
                          ("a", 'Falta "item": o nome do produto, como "Café Pilão 500 g".')):
            with self.assertRaises(S.ErroFerramenta) as e:
                self.usa("reposto", item=nome)
            self.assertEqual(str(e.exception), msg)
        self.prepara(reposicao=[dict(self.REPOR[0]), dict(self.REPOR[0], id="ffff6", nome="Filtro do ar")])
        with self.assertRaises(S.ErroFerramenta) as e:
            self.usa("reposto", item="filtro")
        self.assertEqual(str(e.exception), '"filtro" bate com mais de um item: Filtro de água, Filtro do ar. Veja os nomes em economia_reposicao.')

    def test_reposicao_o_diario_junta_a_gravacao_da_pagina(self):
        """A página abriu antes: a gravação dela (revisão velha) não perde o que a CorrerIA fez na Reposição."""
        S = self.S
        self.prepara(reposicao=json.loads(json.dumps(self.REPOR[:3])))
        pagina = json.loads(json.dumps(S.ler_config()))
        self.usa("repor", item="Sabão em pó", a_cada=3, unidade="semanas")
        self.usa("reposto", item="Vitamina D")
        self.usa("repor", item="Ração 15 kg", a_cada=45)
        pagina["reposicao"] = [r for r in pagina["reposicao"] if r["id"] != "aaaa1"]  # enquanto isso, a pessoa apagou o filtro na tela
        for d in [x for x in S.DIARIO if x["rev"] > pagina["rev"]]:
            S.aplicar_diario(pagina, d)
        self.assertEqual(sorted((r["nome"], r["cada"], r["unidade"], r["desde"], r.get("origem")) for r in pagina["reposicao"]),
                         [("Ração 15 kg", 45, "dia", "2026-10-20", None), ("Sabão em pó", 3, "semana", HOJE, None), ("Vitamina D", 2, "semana", HOJE, "cronologia")])
        sem = {"lista": []}
        S.aplicar_diario(sem, next(x for x in S.DIARIO if x["tipo"] == "repor"))
        self.assertEqual([r["nome"] for r in sem["reposicao"]], ["Sabão em pó"], "numa configuração sem a Reposição")

    def test_arquivo_para_o_correria(self):
        S = self.S
        S.publicar_correria()
        with open(S.CORRERIA_ARQ, encoding="utf-8") as f:
            a = json.load(f)
        if os.name != "nt":  # o Windows não guarda o 600
            self.assertEqual(stat.S_IMODE(os.stat(S.CORRERIA_ARQ).st_mode), 0o600)
        self.assertEqual({k: a[k] for k in ("app", "nome", "ferramentas")}, {"app": "economia", "nome": "EconomIA", "ferramentas": "/api/integracao/ferramentas"})
        self.assertEqual(a["versao"], S.Painel.server_version.split("/")[1])
        self.assertTrue(a["url"].startswith("http://") and a["url"].endswith(f":{S.PORT}"), a["url"])
        self.assertGreaterEqual(len(a["chave"]), 32)
        self.assertNotIn("rota", a, "sem conversa pela IA daqui: só as ferramentas")
        chave = a["chave"]
        S.publicar_correria()
        with open(S.CORRERIA_ARQ, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["chave"], chave, "a chave fica guardada")
        if os.name != "nt":  # o Windows não guarda o 600
            self.assertEqual(stat.S_IMODE(os.stat(S.CORRERIA_CHAVE).st_mode), 0o600)
        os.environ["OFERTAS_URL_INTERNA"] = "http://economia.local:8099/"
        try:
            self.assertEqual(S.correria_endereco(), ("http://economia.local:8099", None))
        finally:
            os.environ.pop("OFERTAS_URL_INTERNA")
        self.config(correria=False)
        S.publicar_correria()
        self.assertFalse(os.path.exists(S.CORRERIA_ARQ), "desligado: o arquivo some")
        S.publicar_correria()  # desligado e sem arquivo: nada
        S.SHARE = S.CORRERIA_ARQ = "/proc/nao-pode/correria.json"
        self.config(correria=True)
        S.publicar_correria()
        self.assertTrue(any("CorrerIA: não consegui gravar" in m for m in self.log))

    def arquivo(self):
        with open(self.S.CORRERIA_ARQ, encoding="utf-8") as f:
            return json.load(f)

    def test_1_79_novos_e_tela(self):
        """1.79.0 (o Adicionar do CorrerIA): o correria.json diz o que dá para criar aqui (`novos`) e o endereço da tela
        (`tela`, o X-Ingress-Path), e é gravado de novo quando um dos dois muda."""
        S = self.S
        ITEM, REP = {"tipo": "item", "nome": "Item", "ic": "shopping-cart"}, {"tipo": "reposicao", "nome": "Reposição", "ic": "repeat"}
        a = self.arquivo()
        self.assertEqual(a["novos"], [ITEM, REP], "o item da lista de compras e a Nova reposição, na ordem da tela")
        self.assertNotIn("tela", a, "o app nunca aberto desde que instalou: sem a chave")
        self.assertIsNone(S.tela_lida())
        # as listas prontas ligadas sem lista nenhuma: sem lista aberta, nada entra; o arquivo muda sozinho ao gravar
        self.config(correria=True, opcoes={"listas": True}, listas=[])
        self.assertEqual(self.arquivo()["novos"], [REP])
        self.config(correria=True, opcoes={"listas": True}, listas=[{"id": "l1", "nome": "Compra semanal"}])
        self.assertEqual(self.arquivo()["novos"], [ITEM, REP])
        # gravar sem mudar o que dá para criar não grava o arquivo de novo
        gravou = []
        with unittest.mock.patch.object(S, "publicar_correria", side_effect=lambda cfg=None: gravou.append(cfg)):
            self.config(correria=True, opcoes={"listas": True}, listas=[{"id": "l1", "nome": "Compra semanal"}, {"id": "l2", "nome": "Mensal"}])
            self.assertEqual(gravou, [], "os mesmos novos: o arquivo fica")
            self.config(opcoes={"listas": False}, correria=False)
            self.assertEqual(len(gravou), 1, "desligado: o arquivo some")
        # o endereço da tela: só o do ingress, sem a barra do fim, guardado com 600 e no arquivo
        self.config(correria=True)
        for ruim in (None, "", "/api/hassio_ingress/curto", "/outra/coisa/abcdefghij", "/api/hassio_ingress/abc def ghi1"):
            S.anotar_tela(ruim)
        self.assertIsNone(S.TELA["caminho"])
        self.assertFalse(os.path.exists(S.TELA_ARQ))
        S.anotar_tela("/api/hassio_ingress/Tok3n_de-Teste/")
        self.assertEqual(self.arquivo()["tela"], "/api/hassio_ingress/Tok3n_de-Teste")
        with open(S.TELA_ARQ, encoding="utf-8") as f:
            self.assertEqual(f.read(), "/api/hassio_ingress/Tok3n_de-Teste")
        if os.name != "nt":  # o Windows não guarda o 600
            self.assertEqual(stat.S_IMODE(os.stat(S.TELA_ARQ).st_mode), 0o600)
        self.assertEqual(S.tela_lida(), "/api/hassio_ingress/Tok3n_de-Teste", "depois de reiniciar, o mesmo endereço")
        with unittest.mock.patch.object(S, "publicar_correria") as pub:
            S.anotar_tela("/api/hassio_ingress/Tok3n_de-Teste")
            pub.assert_not_called()
            S.anotar_tela("/api/hassio_ingress/OutroToken99")
            pub.assert_called_once_with()
        self.assertEqual(S.tela_lida(), "/api/hassio_ingress/OutroToken99", "o token novo (uma instalação nova) fica guardado")
        # um tela.txt mexido à mão: fica de fora
        with open(S.TELA_ARQ, "w", encoding="utf-8") as f:
            f.write("https://fora.exemplo/x")
        self.assertIsNone(S.tela_lida())
        # sem poder guardar o tela.txt: o endereço vai assim mesmo para o correria.json, e o log diz
        S.TELA_ARQ = os.path.join(S.CORRERIA_ARQ, "tela.txt")  # dentro de um arquivo: não dá para gravar
        S.anotar_tela("/api/hassio_ingress/TerceiroToken")
        self.assertEqual(self.arquivo()["tela"], "/api/hassio_ingress/TerceiroToken")
        self.assertTrue(any("não consegui guardar o endereço da tela" in m for m in self.log))

    def test_1_133_0_bordas_das_ferramentas(self):
        """A cobertura (o CI pede 97% das linhas): os cantos das ferramentas que os outros testes não passam."""
        S = self.S
        # o item da lista guardado só como texto (de uma versão antiga): o tirar e o mudar viram o formato de hoje
        cfg = {"lista": ["Arroz de Exemplo", {"produto": "Feijão de Exemplo"}], "historico": []}
        texto, mud = S._ferr_tirar({"produto": "Arroz de Exemplo"}, cfg, {})
        self.assertTrue(texto.startswith("Tirei Arroz de Exemplo da lista.") and mud["tipo"] == "saiu")
        self.assertEqual([h["produto"] for h in cfg["historico"]], ["Arroz de Exemplo"])
        cfg = {"lista": ["Arroz de Exemplo"]}
        S._ferr_mudar({"produto": "Arroz de Exemplo", "quantidade": 2}, cfg, {})
        self.assertEqual((cfg["lista"][0]["produto"], cfg["lista"][0].get("qtd")), ("Arroz de Exemplo", 2))
        # a lista nova: sem nome, recusa; a padrão nova tira o selo da de antes
        cfg = {"opcoes": {"listas": True}, "listas": [{"id": "semanal", "nome": "Semanal", "padrao": True}, "torta"]}
        with self.assertRaisesRegex(S.ErroFerramenta, "Falta o nome da lista"):
            S._ferr_nova_lista({"nome": "  "}, cfg, {})
        S._ferr_nova_lista({"nome": "Churrasco", "padrao": True}, cfg, {})
        self.assertEqual([x.get("padrao") for x in cfg["listas"] if isinstance(x, dict)], [None, True])
        # o cupom sem o benefício
        with self.assertRaisesRegex(S.ErroFerramenta, "Falta o beneficio"):
            self.usa("guardar_cupom", loja="Giassi", beneficio="  ")
        # as cotas: o SerpApi com e sem a conta do mês
        with unittest.mock.patch.object(S, "serpapi_chave", return_value="chave-de-exemplo"), \
                unittest.mock.patch.object(S, "serpapi_conta", autospec=True, return_value={"mes": 250, "usadas": 10, "restam": 240}):
            self.assertEqual(json.loads(S._ferr_cotas({}, {}, {}))["apis"][0], {"nome": "SerpApi", "periodo": "mes", "usadas": 10, "limite": 250, "restam": 240, "real": True})
        with unittest.mock.patch.object(S, "serpapi_chave", return_value="chave-de-exemplo"), unittest.mock.patch.object(S, "serpapi_conta", autospec=True, return_value=None):
            self.assertIsNone(json.loads(S._ferr_cotas({}, {}, {}))["apis"][0]["limite"])
        # o que vem torto do arquivo das ofertas fica de fora
        self.assertEqual(S._parecidos_na_lista("  ", [(0, "Arroz")]), [])
        torto = {"categorias": ["torta", {"id": "online", "lojas": [{"rede": "ml"}]}]}
        self.assertEqual(S._lojas_com_lugar({}, torto), {})
        self.assertEqual(S._ofertas_vivas({}, torto)[0], [])
        # o tipo da foto pelos primeiros bytes
        self.assertEqual((S._tipo_foto_bytes(b"\x89PNG\r\n\x1a\n"), S._tipo_foto_bytes(b"GIF89a....")), ("image/png", "image/gif"))


class FerramentasPelaAPI(Servidor):
    def chave(self):
        with open(os.path.join(self.pasta, "share", "correria.json"), encoding="utf-8") as f:
            return json.load(f)["chave"]

    def ferr(self, metodo="GET", corpo=None, chave=None):
        cab = {"Authorization": "Bearer " + (chave if chave is not None else self.chave()), "X-App": "CorrerIA"}
        return self.pede(metodo, "/api/integracao/ferramentas", corpo, cab=cab)

    def test_rota(self):
        st, d = self.pede("GET", "/api/integracao/ferramentas")
        self.assertEqual((st, d["erro"]), (401, "Chave inválida ou CorrerIA desligado no EconomIA."))
        self.config(lista=[{"produto": "Café Pilão 500 g", "compras": []}], correria=True)
        self.assertTrue(os.path.exists(os.path.join(self.pasta, "share", "correria.json")), "ligar grava o arquivo")
        self.assertEqual(self.ferr(chave="errada")[0], 401)
        self.assertEqual(self.pede("GET", "/api/integracao/ferramentas", cab={"Authorization": "Basic x"})[0], 401)
        st, d = self.ferr()
        self.assertEqual(st, 200)
        # 1.63.0: a rota do cartão Combustível (sem CEP na cidade guardada, só diz o que falta ou o que há)
        self.S.combustivel_cidade = lambda cfg=None: ("Exemplópolis", "SC")
        st, c = self.pede("GET", "/api/combustivel")
        self.assertEqual((st, c["cidade"], c["produtos"], c["buscando"]), (200, "Exemplópolis", [], False))
        # 1.125.0: 40, com o economia_preco_bom (o Esse preço está bom? vai pela IA de pesquisar: com o Usar IA, sem depender do
        # Gemini do CorrerIA)
        self.assertEqual(len(d["ferramentas"]), 43)  # 1.133.0: com a por_acabando; 1.76.0: com a promocoes; 1.104.0: com o carrinho; 1.108.0: com a repor_dias; 1.109.0: com a cep; 1.110.0: com a escolher_marca; 1.111.0: com a avaliar_produto; 1.112.0: com a indicadores; com a cotas
        self.assertIn("economia_lista", d["instrucoes"])
        st, d = self.ferr("POST", {"nome": "por_na_lista", "argumentos": {"produto": "Pão de forma"}, "pessoa": {"id": "p1", "nome": "Ana"}, "cliente": "Claude"})
        self.assertEqual((st, d), (200, {"texto": "Pus Pão de forma na lista. O preço vem na próxima busca do app."}))
        st, est = self.pede("GET", "/api/estado")
        self.assertEqual([i["produto"] for i in est["config"]["lista"]], ["Café Pilão 500 g", "Pão de forma"])
        self.assertEqual(est["config"]["mudou_por"], "CorrerIA")
        self.assertEqual((est["correria"]["ligada"], est["correria"]["ultimo"]["app"], est["correria"]["ultimo"]["nome"]), (True, "Claude", "por_na_lista"))
        # 1.65.0: o agora (o Agora do CorrerIA pede a cada minuto) não conta como uso
        st, d = self.ferr("POST", {"nome": "agora", "cliente": "CorrerIA"})
        # 1.97.0: cada item da lista, no lugar do «Lista de compras · 2 itens»
        self.assertEqual((st, json.loads(d["texto"])["linhas"]), (200, [{"texto": "Café Pilão 500 g", "tipo": "compras"}, {"texto": "Pão de forma", "tipo": "compras"}]))
        self.assertEqual(self.pede("GET", "/api/estado")[1]["correria"]["ultimo"]["nome"], "por_na_lista")
        st, d = self.ferr("POST", {"nome": "lista"})
        self.assertIn("- Pão de forma: sem preço na última busca", d["texto"])
        self.assertEqual(self.ferr("POST", {"nome": "apagar_tudo"})[0], 404)
        st, d = self.ferr("POST", {"nome": "tirar_da_lista", "argumentos": {"produto": "Abacaxi"}})
        self.assertEqual(st, 400)
        self.assertIn("não está na lista", d["erro"])
        self.assertEqual(self.ferr("POST", [1, 2])[0], 400)
        # a página gravou com a revisão de antes: junta o que a CorrerIA fez
        rev_velha = est["config"]["rev"] - 1
        st, d = self.pede("PUT", "/api/config", dict(est["config"], rev=rev_velha, lista=[{"produto": "Café Pilão 500 g", "compras": []}], mudou_por=None))
        self.assertEqual((st, d["mesclado"]), (200, True))
        self.assertIn("Pão de forma", [i["produto"] for i in d["config"]["lista"]])
        # 1.46.1: a Reposição pela rota, e a página com a revisão de antes junta também
        antes = d["config"]
        st, d = self.ferr("POST", {"nome": "repor", "argumentos": {"item": "Filtro de água", "a_cada": 6, "unidade": "meses"}, "cliente": "WhatsApp"})
        self.assertEqual(st, 200)
        self.assertIn("Pus Filtro de água na Reposição, a cada 6 meses", d["texto"])
        st, d = self.ferr("POST", {"nome": "repor", "argumentos": {"item": "Filtro de água", "a_cada": 900}})
        self.assertEqual((st, d["erro"]), (400, "a_cada vale de 1 a 365, e unidade, dias, semanas ou meses."))
        self.assertIn("- Filtro de água: a cada 6 meses; volta em", self.ferr("POST", {"nome": "reposicao"})[1]["texto"])
        st, d = self.pede("PUT", "/api/config", dict(antes, mudou_por=None))
        self.assertEqual((st, d["mesclado"], [r["nome"] for r in d["config"]["reposicao"]]), (200, True, ["Filtro de água"]))
        self.assertNotIn("mudou_por", d["config"], "gravado pela página: o aviso some")
        # 1.79.0: um pedido da tela pelo ingress (o cabeçalho X-Ingress-Path) põe o endereço dela no correria.json e no tela.txt
        self.assertEqual(self.pede("GET", "/api/estado", cab={"X-Ingress-Path": "/api/hassio_ingress/TokenDaTela1"})[0], 200)
        with open(os.path.join(self.pasta, "share", "correria.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["tela"], "/api/hassio_ingress/TokenDaTela1")
        with open(os.path.join(self.pasta, "tela.txt"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "/api/hassio_ingress/TokenDaTela1")
        # 1.153.1: o cabeçalho novo do Home Assistant vale quando o de sempre não vem
        for cab, vale in (({"X-Ingress-Path": "/api/hassio_ingress/TokenDaTela1", "X-Forwarded-Prefix": "/api/hassio_ingress/Outro"}, "TokenDaTela1"),
                          ({"X-Forwarded-Prefix": "/api/hassio_ingress/TokenDaTela2"}, "TokenDaTela2")):
            self.assertEqual(self.pede("GET", "/api/estado", cab=cab)[0], 200)
            with open(os.path.join(self.pasta, "tela.txt"), encoding="utf-8") as f:
                self.assertEqual(f.read(), "/api/hassio_ingress/" + vale)
        # desligar: o arquivo some e a rota fecha
        self.config(correria=False)
        self.assertFalse(os.path.exists(os.path.join(self.pasta, "share", "correria.json")))
        self.assertEqual(self.pede("GET", "/api/integracao/ferramentas", cab={"Authorization": "Bearer x"})[0], 401)
