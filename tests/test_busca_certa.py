"""1.110.0, os casos do dono no Buscar item: o «Leite» que trouxe o leite de colônia (COMPOSTOS, cosméticos), a economia
contra uma caixa de 12 (o pacote no tamanho, o preço sem tamanho e o fora do comum à parte), a Shopee que tapava o online
da IA, o galão de 5 L que faltava, o «Procurado em» e o parecido que virou outro tipo de produto (tipo_nucleo). Produtos
e marcas inventados."""
import datetime

from apoio import Cenario, prod

LIMPEZA = "Limpeza/Desinfetantes"
LEITE_SEC = "Laticínios/Leites"


class Casamento(Cenario):
    def test_leite_nao_e_leite_de_colonia_nem_condensado(self):
        S = self.S
        ts = ["Leite Integral Vaca Feliz 1 L", "Leite de Colônia Flor 120 ml", "Leite Condensado Vaca Feliz 395 g",
              "Doce de Leite Campo Verde 400 g", "Leite Semidesnatado Campo Verde 1 L"]
        self.assertEqual(S.casa_lista("Leite", ts), [True, False, False, False, True])
        self.assertFalse(S.combina("Leite", "Leite de Colônia Flor"))
        self.assertFalse(S.combina("Leite", "Leite Condensado Vaca Feliz"))
        self.assertTrue(S.combina("Leite condensado", "Leite Condensado Vaca Feliz 395 g"), "escrito pela pessoa, casa")
        self.assertEqual(S.casa_lista("Leite condensado", ts), [False, False, True, False, False])

    def test_a_regra_geral_vai_pela_maioria(self):
        S = self.S
        leites = ["Leite Integral Vaca Feliz 1 L", "Leite Desnatado Campo Verde 1 L", "Leite de Cabra Serra Azul 1 L"]
        # 1.110.2 (a simulação): "<item> de <x>" ainda é o item ("Leite de cabra" é leite, como o "Macarrão de sêmola")
        self.assertEqual(S.casa_lista("Leite", leites), [True, True, True])
        self.assertEqual(S.casa_lista("Leite de cabra", leites), [False, False, True])
        arroz = ["Arroz Branco Doce Lar 1 kg", "Arroz Parboilizado Flor 1 kg", "Farofa de Arroz Serra Azul 250 g"]
        self.assertEqual(S.casa_lista("Arroz", arroz), [True, True, False], "a maioria é o arroz sozinho: «<x> de arroz» sai")
        oleos = ["Óleo de Soja Sol Dourado 900 ml", "Óleo de Girassol Sol Dourado 900 ml", "Óleo Composto Sol Dourado 500 ml"]
        self.assertEqual(S.casa_lista("Óleo", oleos), [True, True, True], "o óleo se vende assim: fica")

    def test_cosmetico_so_no_item_que_e_disso(self):
        S = self.S
        self.assertFalse(S.combina("Leite", "Leite Hidratante Corporal Flor 200 ml"))
        self.assertFalse(S.combina("Leite", "Leite Flor 200 ml Flor /Perfumaria/Corpo/ /Perfumaria/"), "pela seção da loja")
        self.assertTrue(S.combina("Sabonete", "Sabonete Hidratante Flor 85 g"))
        self.assertTrue(S.combina("Papel higiênico", "Papel Higiênico Nuvem 30 m /Higiene e Beleza/Papel Higiênico/"))

    def test_a_shopee_nao_traz_o_leite_de_colonia(self):
        S = self.S
        S.grava_segredos({"shopee": {"app_id": "1", "secret": "s"}})
        self.lojas.rotas["/shopee"] = lambda p: {"data": {"productOfferV2": {"nodes": [
            {"productName": "Leite de Colônia Flor 12 unidades", "priceMin": "30.31", "ratingStar": "4.9", "productLink": "https://shopee.com.br/colonia"},
            {"productName": "Leite Integral Vaca Feliz 1L", "priceMin": "5.20", "ratingStar": "4.8", "productLink": "https://shopee.com.br/leite"}]}}}
        cfg = self.config(categorias=["online"], lista=[{"produto": "Leite"}], online={"marketplaces": ["shopee"]})
        S._PROCURA.update({"leite": {"achou": [], "nada": [], "falhou": []}})
        (_, parcial), = S.busca_shopee(cfg, ["Leite"])
        self.assertEqual({k: S.valor_total(v) for k, v in parcial["Leite"]["precos"].items()}, {"onli-shopee": 5.2})
        self.assertEqual(S._PROCURA["leite"]["achou"], ["Shopee"])

    def test_o_pacote_no_tamanho(self):
        S = self.S
        self.assertEqual(S.tamanho_nome("Leite Integral Vaca Feliz 12x1L"), (12.0, "L"))
        self.assertEqual(S.tamanho_nome("Leite Vaca Feliz 1 L caixa com 12 unidades"), (12.0, "L"))
        self.assertEqual(S.tamanho_nome("Suco Doce Lar 6 x 200 ml"), (1.2, "L"))
        self.assertEqual(S.tamanho_nome("Ovos Campo Verde 12 unidades"), (12.0, "un"))


class APartes(Cenario):
    def test_o_preco_sem_tamanho_fica_a_parte(self):
        """O desinfetante de 360 ml nos mercados e a Shopee sem tamanho no título: fora das contas, com o porquê."""
        S = self.S
        merc = {"Desinfetante Serra Azul": {"precos": {"merc-x": 9.9}, "base": {"quantidade": 0.36, "unidade": "L"}, "tamanhos": [], "links": {}, "vistos": {}}}
        onli = {"Desinfetante Serra Azul": {"precos": {"onli-shopee": {"preco": 38.99, "frete": None, "carrinho": True}}, "base": None,
                                            "tamanhos": [], "links": {}, "vistos": {}}}
        for ordem in ([merc, onli], [onli, merc]):
            lista = S.juntar_categorias(ordem)
            it = S.item_ofertas("Desinfetante Serra Azul", lista["Desinfetante Serra Azul"])
            self.assertEqual(it["a_parte"], {"onli-shopee": "tamanho"})
            self.assertEqual(set(it["precos"]), {"merc-x", "onli-shopee"})
        # outra medida (em unidades) também não se compara
        un = {"Desinfetante Serra Azul": {"precos": {"onli-x": 20.0}, "base": {"quantidade": 12, "unidade": "un"}, "tamanhos": [], "links": {}, "vistos": {}}}
        lista = S.juntar_categorias([merc, un])
        self.assertEqual(S.item_ofertas("Desinfetante Serra Azul", lista["Desinfetante Serra Azul"])["a_parte"], {"onli-x": "tamanho"})
        # só ele: nada à parte (não há com o que comparar)
        lista = S.juntar_categorias([onli])
        self.assertNotIn("a_parte", S.item_ofertas("Desinfetante Serra Azul", lista["Desinfetante Serra Azul"]))

    def test_o_preco_fora_do_comum_e_kit(self):
        S = self.S
        ent = {"base": {"quantidade": 1, "unidade": "L"}, "precos": {"a": 4.49, "b": 4.99, "c": {"preco": 30.31, "frete": None}},
               "tamanhos": [{"rede": "a", "quantidade": 2, "preco": 8.9}], "links": {}, "vistos": {}}
        self.assertEqual(S.fora_do_comum(ent), {"c": "kit"})
        self.assertEqual(S.item_ofertas("Leite", ent)["a_parte"], {"c": "kit"})
        self.assertEqual(S.fora_do_comum({"base": {"quantidade": 1, "unidade": "L"}, "precos": {"a": 4.49}}), {}, "sozinho: sem com o que comparar")
        self.assertEqual(S.fora_do_comum({"base": None, "precos": {"a": 4.49}}), {})

    def test_o_preco_baixo_demais_sai_antes(self):
        """1.144.0 (a revisão final): o preço errado para baixo ganhava, e o certo é que ficava à parte como kit."""
        S = self.S
        def f(precos, tams=(), **x):
            return S.fora_do_comum({"base": {"quantidade": 0.5, "unidade": "L"}, "precos": precos, "tamanhos": [dict(zip(("rede", "quantidade", "preco"), t)) for t in tams]}, **x)
        self.assertEqual(f({"merc-a": 0.9, "merc-b": 39.9}), {"merc-a": "baixo"}, "30 vezes menor: nenhum kit tem tanto")
        self.assertEqual(f({"merc-a": 3.99, "merc-b": 39.9, "merc-c": 37.5}), {"merc-a": "baixo"}, "duas lojas de rua concordam")
        self.assertEqual(f({"merc-a": 3.99, "merc-b": 39.9}, [("merc-c", 1, 78.0)]), {"merc-a": "baixo"}, "o outro tamanho também é prova")
        self.assertEqual(f({"merc-a": 3.99, "merc-b": 39.9}), {"merc-b": "confira"}, "duas lojas de rua, sem histórico: não dá para saber")
        # o kit do online continua sendo o kit, mesmo com dois deles
        self.assertEqual(f({"merc-a": 4.49, "onli-shopee": {"preco": 53.9, "frete": None}}), {"onli-shopee": "kit"})
        self.assertNotIn("merc-a", f({"merc-a": 4.49, "onli-shopee": {"preco": 53.9}, "onli-ml": {"preco": 54.0}}))
        self.assertEqual(f({"merc-a": 4.49, "merc-b": 4.99, "merc-c": 30.31}), {"merc-c": "kit"}, "há outro preço perto do mais baixo")
        # com o de costume do item, é ele que diz quem foge
        self.assertEqual(f({"merc-a": 9.99, "merc-b": 39.9}, costume=38.0), {"merc-a": "baixo"})
        self.assertEqual(f({"merc-a": 4.49, "merc-b": 53.9}, costume=4.6), {"merc-b": "kit"})
        self.assertEqual(f({"merc-a": 4.49, "merc-b": 53.9, "merc-c": 52.0}, costume=4.6).get("merc-a"), None)
        # todos fogem do de costume (o item mudou): ninguém fica à parte
        ent = {"base": {"quantidade": 0.5, "unidade": "L"}, "precos": {"merc-a": 9.0}, "tamanhos": [], "links": {}, "vistos": {}}
        self.assertNotIn("a_parte", S.item_ofertas("Azeite", ent, {"azeite": 90.0}))

    def test_o_preco_de_costume_vem_do_historico(self):
        S = self.S
        hoje = S.hoje_br()
        d = lambda n: (datetime.date.fromisoformat(hoje) - datetime.timedelta(days=n)).isoformat()  # noqa: E731
        S.gravar_json(S.PRECOS_DIA, {"azeite 500 ml": {"nome": "Azeite 500 ml", "dias": {d(90): [5, "Giassi"], d(9): [38, "Giassi"], d(5): [40.5, "Giassi"], d(2): [39, "Fort"], hoje: [3.99, "Fort"]}},
                                     "cafe": {"nome": "Café", "dias": {d(3): [20, "Giassi"], d(2): [20, "Giassi"]}}, "ruim": "x", "sem": {"dias": {d(1): []}}})
        self.assertEqual(S.precos_de_costume(), {"azeite 500 ml": 39}, "a mediana dos últimos 60 dias, sem o de hoje; com menos de 3 dias, nada")
        cfg = self.config(lista=[{"produto": "Azeite 500 ml"}])
        self.ofertas({"categorias": [], "lista": [{"produto": "Azeite 500 ml", "base": {"quantidade": 0.5, "unidade": "L"}, "precos": {"merc-x": 3.99, "merc-y": 39.9}}]})
        S.mesclar_resultado([], cfg)
        self.assertEqual(S.ler_json(S.OFERTAS)["lista"][0]["a_parte"], {"merc-x": "baixo"}, "a busca usa o de costume")
        S.gravar_json(S.PRECOS_DIA, [])
        self.assertEqual(S.precos_de_costume(), {})

    def test_a_proxima_busca_guarda_o_sem_tamanho(self):
        S = self.S
        cfg = self.config(lista=[{"produto": "Desinfetante Serra Azul"}])
        self.ofertas({"categorias": [], "lista": [{"produto": "Desinfetante Serra Azul", "base": {"quantidade": 0.36, "unidade": "L"},
                                                   "precos": {"merc-x": 9.9, "onli-shopee": {"preco": 38.99, "frete": None, "carrinho": True}},
                                                   "a_parte": {"onli-shopee": "tamanho", "merc-x": "kit"}}]})
        S.mesclar_resultado([], cfg)
        it = S.ler_json(S.OFERTAS)["lista"][0]
        self.assertEqual(it["a_parte"], {"onli-shopee": "tamanho"}, "o kit é conta de agora; o sem tamanho fica")


class TipoDoProduto(Cenario):
    ITEM = "Lava-louças em pó Brilhex 3 em 1 com secante 1 kg"

    def test_o_tipo(self):
        S = self.S
        self.assertEqual(S.tipo_nucleo(self.ITEM), "Lava-louças em pó")
        self.assertEqual(S.tipo_nucleo("Sabão líquido Brilhex 3 L"), "Sabão líquido")
        self.assertEqual(S.tipo_nucleo("Amaciante Doce Lar 2 L"), "Amaciante")
        self.assertEqual(S.tipo_nucleo(""), "")
        # com o uso depois da forma, o uso manda: a loja escreve «Detergente em Pó para Lava-Louças»
        self.assertEqual(S.palavras_tipo("Sabão em pó para lava louças Brilhex 1 kg"), ["po", "lava", "loucas"])
        self.assertEqual(S.palavras_tipo("Sabão em pó para lava-louças Brilhex"), ["po", "lava", "loucas"])
        self.assertEqual(S.palavras_tipo("Amaciante Doce Lar 2 L"), ["amaciante"])
        self.assertEqual(S.termos_relaxados(self.ITEM)[-1], ("Lava-louças em pó", []), "por último, só o tipo")
        self.assertEqual(S.termo_nucleo(self.ITEM), "Lava-louças em pó")
        self.assertEqual(S.termo_nucleo("Detergente perfumado Brilhex"), "Detergente Brilhex" if "brilhex" in S.vocab()["marcas"] else "Detergente")

    def test_o_parecido_nunca_e_outro_tipo(self):
        S = self.S
        ts = ["Limpador Cremoso Serra Azul Louças 1 kg", "Lava Louças em Pó Doce Lar 1 kg", "Lava Louças Líquido Doce Lar 500 ml"]
        self.assertEqual(S.casa_solto("Lava-louças em pó", ts, [], self.ITEM), [False, True, False])

    def test_pela_loja_o_parecido_e_lava_loucas_e_a_ia_ainda_procura(self):
        S, ha = self.S, self.ha
        sec = "Limpeza/Lava-louças"
        self.lojas.catalogo["giassi"] = [prod("Limpador Cremoso Serra Azul Louças 1 kg", 86.90, sec), prod("Lava Louças em Pó Doce Lar 1 kg", 39.90, sec)]
        self.lojas.catalogo["angeloni"] = []
        self.config(categorias=["mercados"], lista=[{"produto": self.ITEM}])
        ha.responde_ia("os itens sem preço", {"lista": []})
        S.buscar_itens([self.ITEM])
        it = S.ler_json(S.OFERTAS)["lista"][0]
        self.assertEqual({k: S.valor_total(v) for k, v in it["precos"].items()}, {"merc-giassi": 39.9}, "o limpador cremoso não é lava-louças em pó")
        self.assertEqual(S.ler_json(S.PARECIDOS)[S.norm(self.ITEM)], ["Giassi"])
        self.assertEqual(len(ha.chamadas_ia), 1, "só o parecido: a IA procura nas outras lojas")
        p = S.ler_json(S.PROCURADOS)[S.norm(self.ITEM)]
        self.assertEqual((p["achou"], p["nada"], p["ia"]["estado"]), (["Giassi"], ["Angeloni"], "sem_online"))


class Online(Cenario):
    ITEM = "Leite Integral Vaca Feliz 1 L"

    def setUp(self):
        super().setUp()
        leite = prod("Leite Integral Vaca Feliz 1 L", 4.49, LEITE_SEC)
        self.lojas.catalogo["giassi"] = [leite]
        self.lojas.catalogo["angeloni"] = [dict(leite, link="/leite-ang/p")]
        self.S.grava_segredos({"shopee": {"app_id": "1", "secret": "s"}})
        self.lojas.rotas["/shopee"] = lambda p: {"data": {"productOfferV2": {"nodes": [
            {"productName": "Leite Integral Vaca Feliz 1L", "priceMin": "5.20", "ratingStar": "4.8", "productLink": "https://shopee.com.br/leite"}]}}}

    def test_a_shopee_nao_tapa_o_online_da_ia(self):
        S, ha = self.S, self.ha
        self.config(categorias=["mercados", "online"], lista=[{"produto": self.ITEM}], online={"marketplaces": ["mercadolivre", "amazon", "shopee"]})
        visto = {}

        def ia(corpo):  # na hora da IA, o que os sites acharam já está no ofertas.json e o item diz «online»
            visto["precos"] = sorted((S.ler_json(S.OFERTAS)["lista"][0]["precos"]))
            visto["msg"] = S.BUSCA_ITENS.get(S.norm(self.ITEM), {}).get("msg")
            return {"lista": [{"item": 1, "produto": self.ITEM, "precos": [
                {"rede": "Mercado Livre", "categoria": "online", "preco": 4.10, "frete": 0, "fonte": "https://www.mercadolivre.com.br/leite/p/MLB123456789"}]}]}
        ha.responde_ia("os itens sem preço", ia)
        S.pedir_busca("itens", [self.ITEM])
        self.espera(lambda: S.BUSCA_ITENS[S.norm(self.ITEM)]["estado"] == "pronto", 20)
        self.assertEqual(len(ha.chamadas_ia), 1)
        ins = ha.chamadas_ia[0]["instructions"]
        self.assertIn("Mercado Livre", ins)
        self.assertIn("Amazon", ins)
        self.assertEqual(visto, {"precos": ["merc-angeloni", "merc-giassi", "onli-shopee"], "msg": "online"})
        it = S.ler_json(S.OFERTAS)["lista"][0]
        self.assertIn("onli-mercado-livre", it["precos"])
        p = S.ler_json(S.PROCURADOS)[S.norm(self.ITEM)]
        self.assertEqual((p["achou"], p["ia"]), (["Giassi", "Angeloni", "Shopee"], {"mkts": ["Mercado Livre", "Amazon"], "estado": "ok"}))

    def test_o_procurado_com_a_ia_desligada_ou_falhando(self):
        from ha_falso import Erro
        S, ha = self.S, self.ha
        self.config(categorias=["mercados", "online"], lista=[{"produto": self.ITEM}], usar_ia=False)
        S.buscar_itens([self.ITEM])
        self.assertEqual(S.ler_json(S.PROCURADOS)[S.norm(self.ITEM)]["ia"]["estado"], "desligada")
        self.assertEqual(ha.chamadas_ia, [])
        self.config(categorias=["mercados", "online"], lista=[{"produto": self.ITEM}])
        ha.responde_ia("os itens sem preço", Erro(500, "falhou"))
        S.buscar_itens([self.ITEM])
        self.assertEqual(S.ler_json(S.PROCURADOS)[S.norm(self.ITEM)]["ia"]["estado"], "falhou")

    def test_as_lojas_novas_desligadas_de_inicio(self):
        S = self.S
        self.assertEqual((S.MARKETPLACES["carrefour"], S.MARKETPLACES["samsclub"]), ("Carrefour", "Sam's Club"))
        self.assertIn("samsclub", S.MKT_SITES)
        self.assertEqual(S.mkts_online(self.config(categorias=["online"])), ["Mercado Livre", "Amazon"])


class Maiores(Cenario):
    def test_o_galao_quando_so_vieram_os_pequenos(self):
        S = self.S
        pedidos = []
        galao = {"nome": "Desinfetante Pinho Serra Azul 5 L", "busca_em": "Desinfetante Pinho Serra Azul 5 L", "tam": (5.0, "L"), "preco": 39.0,
                 "secao": "limpeza/desinfetantes", "link": "/galao/p"}

        def vtex(chave, termo, reg, count=12, facetas=None):
            pedidos.append(termo)
            return [galao, dict(galao, nome="Desinfetante Pinho Serra Azul 500 ml", busca_em="Desinfetante Pinho Serra Azul 500 ml", tam=(0.5, "L"))]
        S.busca_vtex = vtex
        pequenos = [{"nome": "Desinfetante Pinho Serra Azul 2 L", "tam": (2.0, "L"), "secao": "limpeza/desinfetantes"},
                    {"nome": "Desinfetante Pinho Serra Azul 1 L", "tam": (1.0, "L"), "secao": "limpeza/desinfetantes"}]
        self.assertEqual(S._maiores("giassi", "Desinfetante Pinho 2 L", None, pequenos), [galao])
        self.assertEqual(pedidos, ["Desinfetante Pinho 5 L"])
        self.assertEqual(S._maiores("giassi", "Desinfetante Pinho", None, pequenos + [galao]), [], "o galão já veio")
        self.assertEqual(S._maiores("giassi", "Leite", None, [{"nome": "Leite 1 L", "tam": (1.0, "L"), "secao": "laticinios/leites"}]), [], "não é de granel")
        self.assertEqual(len(pedidos), 1)

    def test_o_contexto_de_cada_marca(self):
        S = self.S
        self.config(lista=[{"produto": "Leite"}])
        S.guarda_marcas("Leite", {"item": "Leite", "em": S.agora(), "lojas": ["Giassi"], "fotos": {}, "parecido": False, "linhas": [
            {"chave": "a", "nome": "Leite Vaca Feliz 1 L", "marca": "Vaca Feliz", "preco": 4.0, "loja": "Giassi", "quantidade": 1, "unidade": "L", "por_unidade": 4.0, "lojas": []},
            {"chave": "b", "nome": "Leite Campo Verde 1 L", "marca": "Campo Verde", "preco": 5.0, "loja": "Giassi", "quantidade": 1, "unidade": "L", "por_unidade": 5.0, "lojas": []},
            {"chave": "c", "nome": "Leite Serra Azul", "marca": "Serra Azul", "preco": 6.0, "loja": "Giassi", "lojas": []}]})
        ls = {l["chave"]: l for l in S.marcas_do_item("Leite", gostos={})["linhas"]}
        self.assertEqual((ls["a"]["contra"], ls["b"]["contra"], "contra" in ls["c"]), (0, 25, False))
