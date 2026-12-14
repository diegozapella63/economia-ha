"""1.110.2, o que a simulação da busca de itens (tests/simulacao) achou: a seção «Higiene e Beleza» que tirava o item de
higiene, o pet shop e a farmácia nos itens de mercado, o tipo do item em segundo («Pão Bisnaguinha»), o «<item> de <x>» que
ainda é o item, o «Sem Açúcar», o tamanho dos pacotes (Leve e Pague, Fardo, Pack), o vocabulário que quebrava o associadas,
a economia com o preço à parte, o qualificador do tipo («Extrato de tomate») e a outra medida. Produtos e marcas inventados."""
from apoio import Cenario, prod
from test_gostos import categoria

MARCAS = ["Doce Lar", "Flor", "Serra Azul", "Campo Verde", "Sol Nascente", "Brilhex", "Vaca Feliz"]
JEITOS = ["tradicional", "especial", "premium", "classico", "suave", "intenso", "natural", "caseiro", "pratico", "economico"]


def semear(S):
    """Um vocabulário de lojas (mais de 200 nomes): os tipos que abrem os nomes e as variedades conhecidas."""
    nomes = []
    for tipo in ("Pão", "Lenço", "Desinfetante", "Limpador", "Arroz", "Ração", "Leite", "Extrato", "Própolis", "Açúcar",
                 "Biscoito", "Sabonete", "Café", "Feijão", "Óleo", "Detergente", "Esponja", "Vinagre", "Molho", "Queijo"):
        nomes += [f"{tipo} {j} {MARCAS[i % len(MARCAS)]}" for i, j in enumerate(JEITOS)]
    for variedade in ("Macarrão Instantâneo", "Macarrão Espaguete", "Pão Bisnaguinha", "Extrato de Tomate"):
        nomes += [f"{variedade} {j} {MARCAS[i % len(MARCAS)]}" for i, j in enumerate(JEITOS[:6])]
    S.aprende_nomes(nomes, MARCAS)
    S.grava_vocab()


class Tamanho(Cenario):
    def test_leve_e_pague(self):
        t = self.S.tamanho_nome
        self.assertEqual(t("Abacate Doce Lar 1kg Leve 3 Pague 2"), (3.0, "kg"), "vêm 3 de 1 kg")
        self.assertEqual(t("Sabonete Flor Envoltório 510g Leve 6 Pague 5 Unidades"), (0.51, "kg"), "510 g já são os 6")
        self.assertEqual(t("Creme Dental Flor Caixa 70g Cada Leve 6 Pague 5 Unidades"), (0.42, "kg"), "com cada: 6 de 70 g")
        self.assertEqual(t("Escova Dental Flor Leve 3 Pague 2 Unidades"), (3.0, "un"))
        self.assertEqual(t("Cabide Doce Lar Leve 6 Pague 5 Conjunto 6 Unidades"), (6.0, "un"), "as unidades já são o total")
        self.assertEqual(t("Cereal Sol Nascente Caixa Leve 770g Pague 620g"), (0.77, "kg"))
        self.assertEqual(t("Papel Higiênico Flor com 24 Rolos 30 Metros Leve 24 Pague 21"), (720.0, "m"), "não conta duas vezes")

    def test_fardo_e_pack(self):
        t = self.S.tamanho_nome
        self.assertEqual(t("Achocolatado Líquido Vaca Feliz Fardo 27 Unidades 200ml"), (5.4, "L"))
        self.assertEqual(t("Água Serra Azul Pack 6 Unidades 1,5L"), (9.0, "L"))
        self.assertEqual(t("Macarrão Instantâneo Sol Nascente Pacote 510g 6 Unidades"), (0.51, "kg"), "o peso do pacote é o total")
        self.assertEqual(t("Papel Higiênico Flor 30m Pack 12 Unidades"), (360.0, "m"))
        self.assertEqual(t("Papel Higiênico Flor 12x30m"), (360.0, "m"))
        self.assertEqual(t("Lenço Umedecido Flor 50 Unidades c/ 3"), (150.0, "un"))
        self.assertEqual(t("Lenço Umedecido Flor 3x50 Unidades"), (150.0, "un"))
        self.assertEqual(t("Lenço Umedecido Flor 50 Unidades Pack 3 Unidades"), (150.0, "un"))
        self.assertEqual(t("Lenço Umedecido Flor Fardo 3 Unidades 50 Unidades"), (150.0, "un"))

    def test_o_kit_de_um_tamanho_pequeno(self):
        S = self.S
        self.assertEqual(S.qtd_ok(0.0035), 0.0035, "3,5 g não vira zero")
        self.assertIsNone(S.qtd_ok("x"))
        ent = {"base": {"quantidade": 0.0035, "unidade": "kg"}, "precos": {"merc-a": 14.84, "merc-b": 15.58, "merc-c": 178.08},
               "tamanhos": [{"rede": "merc-a", "quantidade": 0.007, "preco": 28.0}]}
        self.assertEqual(S.fora_do_comum(ent), {"merc-c": "kit"})


class Casamento(Cenario):
    def test_o_cosmetico_pelo_nome_e_nao_pela_secao(self):
        S = self.S
        nome = "Enxaguante Bucal Flor Menta 500ml"
        texto = nome + " Flor /Higiene e Beleza/Higiene Bucal/ /Higiene e Beleza/"
        self.assertEqual(S.casa_lista("Enxaguante bucal", [texto], nomes=[nome]), [True], "«beleza» é da seção, não do produto")
        self.assertEqual(S.casa_lista("Leite", ["Leite Hidratante Corporal Flor 200 ml Flor"], nomes=["Leite Hidratante Corporal Flor 200 ml"]), [False])
        self.assertEqual(S.casa_lista("Batom", ["Batom Flor Hidratante Rosa 3,6g"]), [True], "o batom é de beleza")

    def test_sem_e_zero(self):
        S = self.S
        self.assertEqual(S.casa_lista("Açúcar", ["Açúcar Refinado Doce Lar 1 kg", "Maracujá Flor Sem Açúcar 100 ml"]), [True, False])
        self.assertEqual(S.casa_lista("Leite sem lactose", ["Leite Zero Lactose Vaca Feliz 1 L"]), [True], "o item também nega")
        self.assertEqual(S.casa_lista("Chocolate", ["Chocolate Zero Açúcar Doce Lar 80 g"]), [True])

    def test_item_de_x_ainda_e_o_item(self):
        S = self.S
        ts = ["Macarrão de Sêmola Espaguete Sol Nascente 500g", "Macarrão de Sêmola com Ovos Espaguete Doce Lar 500g",
              "Macarrão Espaguete Campo Verde 500g", "Macarrão Espaguete Serra Azul 500g"]
        self.assertEqual(S.casa_lista("Macarrão espaguete", ts), [True] * 4)
        vs = ["Vinagre de Álcool Flor 750ml", "Vinagre Branco Doce Lar 750ml", "Vinagre Tinto Serra Azul 750ml", "Vinagre de Álcool Flor 2l"]
        self.assertEqual(S.casa_lista("Vinagre", vs), [True] * 4)
        self.assertEqual(S.casa_lista("Arroz", ["Arroz Branco Doce Lar 1 kg", "Arroz Parboilizado Flor 1 kg", "Sabonete de Arroz Flor 90 g"]),
                         [True, True, False], "«<x> de <item>» é outro produto")

    def test_o_tipo_em_segundo(self):
        S = self.S
        semear(S)
        self.assertTrue(S._familia("pao", "bisnaguinha", ()), "os nomes vistos dizem «Pão Bisnaguinha»")
        self.assertFalse(S._familia("lenco", "desinfetante", ()), "e não «Lenço desinfetante»")
        self.assertTrue(S._familia("limpador", "desengordurante", ["limpeza", "desengordurantes"]), "pela seção da loja")
        self.assertEqual(S.casa_lista("Bisnaguinha", ["Pão Bisnaguinha Doce Lar 300 g"]), [True])
        self.assertEqual(S.casa_lista("Desinfetante", ["Lenço Desinfetante Flor 20 un"]), [False])
        self.assertEqual(S.casa_lista("Desinfetante", ["Lenço Desinfetante Flor 20 un"], segunda=True), [True], "a busca direta confere")
        self.assertFalse(S.tipo_na_frente("Desinfetante", {"nome": "Lenço Desinfetante Flor 20 un"}))
        self.assertTrue(S.tipo_na_frente("Desinfetante", {"nome": "Desinfetante Pinho Brilhex 1 L"}))

    def test_o_vocabulario_novo_nao_quebra_o_associadas(self):
        S = self.S
        semear(S)
        S.stats_vocab()
        S.associadas("leite")
        S.aprende_nomes([f"Quelbina Zorvex {j} Flor" for j in JEITOS[:3]])
        self.assertIsInstance(S.associadas("quelbina"), set, "as contas são refeitas com os nomes novos")
        self.assertEqual(S.vocab()["assoc"].keys() - {"quelbina"}, set(), "as associações de antes saíram")


class BuscaSolta(Cenario):
    def test_o_qualificador_do_tipo(self):
        S = self.S
        semear(S)
        self.assertEqual(S.tipo_nucleo("Extrato de tomate"), "Extrato de tomate")
        self.assertEqual(S.qualificador("Extrato de tomate Doce Lar"), ("extrato", "tomate"))
        self.assertIsNone(S.qualificador("Macarrão espaguete"))
        self.assertEqual(S.termos_relaxados("Extrato de tomate"), [("Extrato", [])], "a primeira palavra, conferida pelo casa_solto")
        ok = S.casa_solto("Extrato", ["Extrato de Própolis Verde Flor 30ml", "Extrato de Tomate Doce Lar 300g", "Extrato Flor 300 g"],
                          item="Extrato de tomate")
        self.assertEqual(ok, [False, True, True], "«Extrato de Própolis» é outro produto")

    def test_outra_variedade_conhecida(self):
        S = self.S
        semear(S)
        ok = S.casa_solto("Macarrão", ["Macarrão Instantâneo Flor 85g", "Macarrão Doce Lar 500g"], item="Macarrão espaguete")
        self.assertEqual(ok, [False, True])
        self.assertEqual(S.casa_solto("Leite", ["Leite UHT Integral Flor 1L"], item="Leite LV"), [True], "a variedade escrita de outro jeito")


class Secoes(Cenario):
    def test_a_categoria_do_item(self):
        S = self.S
        self.assertEqual(S.categoria_do_item("Arroz", {"arroz": "farmacias"}, {"mercados": {"a"}}), "farmacias", "o setor escolhido")
        self.assertEqual(S.categoria_do_item("Arroz", {}, {"mercados": {"a", "b"}, "petshops": {"c"}}), "mercados")
        self.assertEqual(S.categoria_do_item("Arroz", {}, {"mercados": {"a"}, "farmacias": {"c"}}), "mercados", "no empate, mercados")
        self.assertEqual(S.categoria_do_item("Ração", {}, {"mercados": {"a"}}, ["pet/caes/racao", "pet/gatos", "mercearia"]), "petshops")
        self.assertEqual(S.categoria_do_item("Própolis", {}, {"mercados": {"a"}}, ["saude/propolis"]), "farmacias")
        self.assertIsNone(S.categoria_do_item("Arroz", {}, {}))

    def test_secao_de_bicho_e_de_saude(self):
        S = self.S
        self.assertTrue(S.secao_de_fora("gatos/alimentacao/racao umida", "mercados", "petshops"))
        self.assertFalse(S.secao_de_fora("gatos/alimentacao/racao umida", "petshops", "petshops"))
        self.assertTrue(S.secao_de_fora("saudaveis/ghee", "mercados", "farmacias"))
        self.assertFalse(S.secao_de_fora("saudaveis/granola", "mercados", "mercados"), "a seção de saúde do próprio mercado fica")
        self.assertFalse(S.secao_de_fora("mercearia/arroz", None, "mercados"), "sem a categoria do item, nada sai")
        cand = [{"nome": "Ração Gatos Flor", "secao": "pet/gatos", "ean": "1"}, {"nome": "Arroz Doce Lar", "secao": "mercearia/arroz"}]
        self.assertEqual([c["nome"] for c in S.sem_secao_de_fora("Arroz", cand, set(), "mercados", "mercados")], ["Arroz Doce Lar"])
        self.assertEqual(len(S.sem_secao_de_fora("Arroz", cand, {"1"}, "mercados", "mercados")), 2, "o do código de barras fica")

    def test_na_busca_direta(self):
        S = self.S
        semear(S)
        self.lojas.catalogo["giassi"] = [prod("Arroz Integral Doce Lar 1 kg", 6.9, "Mercearia/Arroz"),
                                         prod("Desinfetante Pinho Brilhex 1 L", 8.9, "Limpeza/Desinfetantes"),
                                         prod("Pão Bisnaguinha Doce Lar 300 g", 9.9, "Padaria/Pães")]
        self.lojas.catalogo["angeloni"] = [prod("Ração Gatos Flor Atum e Arroz Integral 1 kg", 19.9, "Pet/Gatos/Ração"),
                                           prod("Lenço Desinfetante Flor 20 un", 12.9, "Limpeza/Lenços"),
                                           prod("Pão Bisnaguinha Serra Azul 300 g", 10.5, "Padaria/Pães")]
        itens = ["Arroz integral", "Desinfetante", "Bisnaguinha"]
        cfg = self.config(lista=[{"produto": i} for i in itens])
        achou = {}
        for _, parcial in S.busca_direta(cfg, itens, relaxar=True):
            for nome, ent in parcial.items():
                achou[nome] = sorted(ent["precos"])
        self.assertEqual(achou["Arroz integral"], ["merc-giassi"], "a ração do corredor de pet não é o arroz")
        self.assertEqual(achou["Desinfetante"], ["merc-giassi"], "o lenço não é o desinfetante: outra loja tem o tipo na frente")
        self.assertEqual(achou["Bisnaguinha"], ["merc-angeloni", "merc-giassi"], "as duas lojas escrevem «Pão Bisnaguinha»")


class Economia(Cenario):
    def test_o_preco_a_parte_fica_fora(self):
        S = self.S
        of = {"categorias": [categoria("mercados", [("merc-a", "Mercado A", 1.0), ("merc-b", "Mercado B", 1.5), ("merc-c", "Mercado C", 2.0)])],
              "lista": [{"produto": "Café", "precos": {"merc-a": 18.0, "merc-b": 19.5, "merc-c": 220.0}, "a_parte": {"merc-c": "kit"}}]}
        itens, _ = S.dados_lista({"lista": [{"produto": "Café"}]}, of)
        self.assertEqual(itens[0]["economia"], 1.5, "a caixa de Mercado C não conta")
        self.assertEqual(itens[0]["mais_barato"]["loja"], "Mercado A")
        self.assertEqual([p.get("a_parte") for p in itens[0]["precos"]], [None, None, "kit"])

    def test_outra_medida_e_outro_produto(self):
        S = self.S
        litro = {"Leite sem lactose": {"precos": {"merc-a": 5.38}, "base": {"quantidade": 1.0, "unidade": "L"}, "tamanhos": []}}
        po = {"Leite sem lactose": {"precos": {"farm-b": 29.49}, "base": {"quantidade": 0.26, "unidade": "kg"}, "tamanhos": []}}
        ent = S.juntar_categorias([litro, po])["Leite sem lactose"]
        self.assertEqual(sorted(ent["precos"]), ["merc-a"], "o leite em pó, em quilo, não entra no item de litro")
