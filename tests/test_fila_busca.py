"""1.109.0: a fila das buscas e o estado de cada item.

O dono: "não deixa eu buscar mais de um ao mesmo tempo, e daí enquanto buscava um cliquei no outro e daí os dois pararam
de buscar"; depois, "já tem busca em andamento". Agora nada é recusado: o que não começa agora espera na fila, cada item
tem o seu estado (fila, buscando, pronto, erro), a busca presa solta a vez depois do tempo dela, e «não achei» só quando
alguma loja respondeu. E o "não acha um lava louça em pó?": o item que a loja escreve de outro jeito é achado pela busca
mais solta e fica «parecido». Produtos inventados; as lojas são as falsas (apoio.LojasFalsas)."""
import threading
import time

from apoio import Cenario, prod

LISTA = [{"produto": "Café Sol 500 g"}, {"produto": "Sabão Coral 1 kg"}, {"produto": "Ração Rex 2 kg"}]


class Base(Cenario):
    def setUp(self):
        super().setUp()
        self.lojas.catalogo["giassi"] = [prod("Café Sol Tradicional 500g", 19.90, "Mercearia/Café"),
                                         prod("Sabão em Pó Coral 1kg", 12.50, "Limpeza/Roupa")]
        self.lojas.catalogo["angeloni"] = [prod("Café Sol Tradicional 500g", 18.90, "Mercearia/Café", link="/cafe-sol-ang/p")]
        self.config(lista=LISTA, usar_ia=False)
        self.addCleanup(self.S.FILA.clear)

    def lista(self):
        return {i["produto"]: i for i in (self.S.ler_json(self.S.OFERTAS) or {}).get("lista") or []}

    def itens(self):
        return self.S.estado_busca()["itens"]


class Fila(Base):
    def test_duas_buscas_de_item_terminam_cada_uma_com_o_seu_preco(self):
        S = self.S
        solta, original = threading.Event(), S.busca_scripts

        def segura(cfg, cats, itens, **kw):
            if "Café Sol 500 g" in itens:
                solta.wait(10)  # a primeira fica rodando enquanto a pessoa toca no segundo item
            return original(cfg, cats, itens, **kw)
        S.busca_scripts = segura
        self.assertEqual(S.pedir_busca("itens", ["Café Sol 500 g"]), {"Café Sol 500 g": {"estado": "buscando", "msg": ""}})
        self.assertEqual(S.pedir_busca("itens", ["Sabão Coral 1 kg"]), {"Sabão Coral 1 kg": {"estado": "fila", "msg": ""}},
                         "o segundo espera na fila; não para o primeiro")
        self.assertEqual(S.pedir_busca("itens", ["Café Sol 500 g"]), {"Café Sol 500 g": {"estado": "buscando", "msg": ""}},
                         "tocar de novo no que está buscando só diz o andamento")
        st = S.estado_busca()
        self.assertEqual((st["rodando"], st["tipo"]), (True, "itens"))
        self.assertNotIn("expira", st)
        solta.set()
        self.espera(lambda: all(e["estado"] == "pronto" for e in self.itens().values()) and len(self.itens()) == 2, 15)
        self.assertEqual(self.itens(), {"Café Sol 500 g": {"estado": "pronto", "msg": ""}, "Sabão Coral 1 kg": {"estado": "pronto", "msg": ""}})
        lista = self.lista()
        self.assertEqual({k: S.valor_total(v) for k, v in lista["Café Sol 500 g"]["precos"].items()}, {"merc-giassi": 19.9, "merc-angeloni": 18.9})
        self.assertEqual({k: S.valor_total(v) for k, v in lista["Sabão Coral 1 kg"]["precos"].items()}, {"merc-giassi": 12.5},
                         "cada um com o seu preço")
        self.espera(lambda: not S.estado_busca()["rodando"])

    def test_a_busca_presa_solta_a_vez_depois_do_tempo(self):
        S = self.S
        nunca = threading.Event()
        self.addCleanup(nunca.set)
        S.buscar = lambda: nunca.wait(10)  # uma busca que nunca termina (e nunca solta a vez)
        self.assertEqual(S.pedir_busca("tudo"), "agora")
        self.assertEqual(S.pedir_busca("itens", ["Ração Rex 2 kg"])["Ração Rex 2 kg"]["estado"], "fila")
        S.BUSCA["expira"] = time.time() - 1  # passou do tempo
        self.espera(lambda: self.itens().get("Ração Rex 2 kg", {}).get("estado") == "pronto", 15)
        self.assertEqual(self.itens()["Ração Rex 2 kg"]["msg"], "Não achei preço. Tente com marca e tamanho.",
                         "as lojas responderam e não têm: aí sim, não achei")
        self.assertIn("a busca (tudo) passou do tempo sem terminar: solta a vez", self.log)
        # a busca presa, quando enfim acaba, não solta a vez da outra
        vez = S.BUSCA["vez"]
        S._solta(vez - 5)
        self.assertEqual(S.BUSCA["vez"], vez)

    def test_o_item_que_estava_buscando_quando_expirou_vira_erro(self):
        S = self.S
        S.BUSCA_ITENS["cafe sol 500 g"] = {"nome": "Café Sol 500 g", "estado": "buscando", "msg": "", "em": time.time()}
        S.BUSCA.update(rodando=True, tipo="itens", expira=time.time() - 1)
        self.assertEqual(self.itens()["Café Sol 500 g"], {"estado": "erro", "msg": S.NAO_RESPONDERAM})
        self.assertEqual(S.BUSCA["erro"], "A busca demorou demais e parou. Tente de novo.")
        # o pronto e o erro somem depois de um tempo
        S.BUSCA_ITENS["cafe sol 500 g"]["em"] = time.time() - S.ITEM_GUARDA - 1
        self.assertEqual(self.itens(), {})

    def test_comparar_e_buscar_tudo_entram_na_fila_na_ordem(self):
        S = self.S
        feitas, solta = [], threading.Event()
        self.addCleanup(solta.set)

        def tudo():
            vez = S.BUSCA["vez"]
            feitas.append("tudo")
            solta.wait(10)
            S._solta(vez)

        def comparar(oid):
            vez = S.BUSCA["vez"]
            feitas.append(oid)
            feitas.append(S.estado_busca()["comparando"])  # a oferta que está rodando
            S._solta(vez)
        S.buscar, S.comparar_oferta = tudo, comparar
        self.assertEqual(S.pedir_busca("tudo"), "agora")
        self.assertEqual(S.pedir_busca("comparar", "o-1"), "fila")
        self.assertEqual(S.pedir_busca("comparar", "o-1"), "fila", "o mesmo pedido não entra duas vezes")
        self.assertEqual(S.pedir_busca("tudo"), "fila")
        self.assertEqual(S.estado_busca()["fila"], 2)
        self.assertEqual(S.estado_busca()["comparando"], ["o-1"], "a oferta na fila")
        self.assertEqual(S.estado_busca()["tudo"], "buscando")
        solta.set()
        self.espera(lambda: feitas == ["tudo", "o-1", ["o-1"], "tudo"] and not S.BUSCA["rodando"])
        self.assertEqual((S.estado_busca()["fila"], S.estado_busca()["tudo"]), (0, ""))


class SemResposta(Base):
    def test_as_lojas_nao_responderam_nao_e_nao_achei(self):
        S = self.S
        S.VTEX_TESTE = "http://127.0.0.1:9"  # os sites das lojas fora do ar
        S.buscar_itens(["Café Sol 500 g"])
        self.assertEqual(S.BUSCA["erro"], S.NAO_RESPONDERAM)
        self.assertNotIn("Café Sol 500 g", self.lista(), "nada gravado como «sem preço»")

    def test_sem_os_sites_e_sem_a_ia(self):
        S, ha = self.S, self.ha
        from ha_falso import Erro
        self.config(lista=LISTA)
        S.VTEX_TESTE = "http://127.0.0.1:9"
        ha.responde_ia("os itens sem preço", Erro(500, "boom"))
        S.buscar_itens(["Café Sol 500 g"])
        self.assertTrue(S.BUSCA["erro"].startswith("As lojas não responderam, e a IA "), S.BUSCA["erro"])

    def test_o_erro_fica_so_no_item_dele(self):
        S = self.S
        S.VTEX_TESTE = "http://127.0.0.1:9"
        S.pedir_busca("itens", ["Café Sol 500 g"])
        self.espera(lambda: self.itens().get("Café Sol 500 g", {}).get("estado") == "erro", 15)
        S.VTEX_TESTE = self.lojas.base + "/"
        S.pedir_busca("itens", ["Sabão Coral 1 kg"])
        self.espera(lambda: self.itens().get("Sabão Coral 1 kg", {}).get("estado") == "pronto", 15)
        self.assertEqual(self.itens(), {"Café Sol 500 g": {"estado": "erro", "msg": S.NAO_RESPONDERAM},
                                        "Sabão Coral 1 kg": {"estado": "pronto", "msg": ""}})


class Parecido(Base):
    def test_a_loja_escreve_de_outro_jeito(self):
        """O tipo do item não é o da loja ("Sabão em pó para lava-louças" contra "Detergente em Pó para Lava-Louças"):
        nada pelo nome inteiro; a busca mais solta acha, e o preço fica marcado como parecido nessa loja."""
        S = self.S
        S.vocab()["marcas"].add("brilhex")
        self.lojas.catalogo["giassi"] = [prod("Detergente em Pó para Lava-Louças Brilhex 1kg", 39.90, "Limpeza/Lava-Louças"),
                                         prod("Sabão em Barra Coral 5un", 9.90, "Limpeza/Roupa")]
        self.lojas.catalogo["angeloni"] = [prod("Sabão em Pó para Lava-Louças Brilhex 1kg", 41.90, "Limpeza/Lava-Louças", link="/lava-ang/p")]
        item = "Sabão em pó para lava louças Brilhex 1kg"
        self.config(lista=[{"produto": item}], usar_ia=False)
        S.buscar_itens([item])
        self.assertIsNone(S.BUSCA["erro"])
        precos = {k: S.valor_total(v) for k, v in self.lista()[item]["precos"].items()}
        self.assertEqual(precos, {"merc-giassi": 39.9, "merc-angeloni": 41.9})
        self.assertEqual(S.ler_json(S.PARECIDOS), {S.norm(item): ["Giassi"]}, "só o da loja que escreve de outro jeito")
        self.assertTrue(any("nada pelo nome; parecido por" in m for m in self.log))
        self.assertEqual(self.lista()[item].get("similares") or [], [], "o parecido não vira similar")

    def test_os_termos_cada_vez_mais_soltos(self):
        S = self.S
        S.vocab()["marcas"].add("brilhex")
        self.assertEqual(S.termos_relaxados("Detergente em pó Brilhex 3 em 1 com secante pote 1 kg"), [
            ("Detergente em pó Brilhex com secante", ["brilhex"]),  # sem o tamanho e a embalagem
            ("Detergente em pó Brilhex", ["brilhex"]),  # a marca e o tipo
            ("Detergente em pó", [])])  # só o tipo
        self.assertEqual(S.termos_relaxados("Café"), [], "uma palavra: nada mais solto")

    def test_o_casamento_solto(self):
        S = self.S
        nomes = ["Detergente em Pó Lava-Louças Brilhex 1kg", "Lava Roupas em Pó Brilhex 1kg", "Leite em Pó Integral 400g"]
        self.assertEqual(S.casa_solto("pó lava louças", nomes), [True, False, False],
                         "lava-roupas não é lava-louças; leite em pó também não")
        self.assertEqual(S.casa_solto("sabão em pó para lava louças", nomes[:1]), [True], "o tipo pode ser outro")
        self.assertEqual(S.casa_solto("sabão lava", nomes[:1]), [False], "com menos de 3 palavras, todas")
        self.assertEqual(S.casa_solto("pó lava louças brilhex", nomes, ["brilhex"]), [True, False, False])
        self.assertEqual(S.casa_solto("pó lava louças", ["Detergente em Pó Lavagem Louças"]), [False], "lavagem não é lava")
        self.assertEqual(S.casa_solto("leite em pó", ["Leite em Pó Integral 400g"], item="Leite em pó sem lactose"), [False],
                         "a restrição do item nunca fica de fora")
        self.assertEqual(S.casa_solto("sabão", ["Sabão em Barra"]), [True])

    def test_o_nome_certo_tira_a_marca_de_parecido(self):
        S = self.S
        S.gravar_json(S.PARECIDOS, {"cafe sol 500 g": ["Giassi", "Angeloni"], "outro": ["Giassi"]})
        S.guarda_parecidos({"Café Sol 500 g": {"Giassi": False, "Angeloni": True}, "Outro": {"Giassi": False}})
        self.assertEqual(S.ler_json(S.PARECIDOS), {"cafe sol 500 g": ["Angeloni"]})
        S.guarda_parecidos({})
        self.assertEqual(S.ler_json(S.PARECIDOS), {"cafe sol 500 g": ["Angeloni"]})
