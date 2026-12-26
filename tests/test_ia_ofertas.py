"""1.114.0 (o dono, na rodada de melhorias: «pode fazer o 1, 2, 3, 4, 5, 6»; o 2, a IA do EconomIA): a oferta é o item pela
regra do Buscar item (o tipo, a palavra inteira, os compostos e o tamanho), não pelas letras dentro do nome; a oferta
vencida sai; o preço, a lista e as ofertas do CorrerIA com o tamanho, o preço por quilo, litro ou unidade e o dia da busca;
e o item da lista achado pelo plural, pelo acento ou por um erro de digitação, sem nunca escolher um errado calado."""
from apoio import Cenario, categoria

HOJE = "2026-11-02"


def of_(*ofertas, lista=None):
    return {"versao": 2, "gerado_em": "2026-11-01T09:00:00-03:00",
            "categorias": [categoria("mercados", [("solaris", "Mercado Solaris", 1.0), ("lume", "Mercado Lume", 3.0)],
                                     ofertas=[dict({"id": f"o{k}", "rede": "solaris"}, **o) for k, o in enumerate(ofertas)])],
            "lista": lista or []}


class OfertaDoItem(Cenario):
    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: HOJE

    def nomes(self, item, *produtos):
        mesmas, outras = self.S.ofertas_do_item(item, [{"produto": p, "preco_oferta": 10.0} for p in produtos])
        return [o["produto"] for o in mesmas], [o["produto"] for o in outras]

    def test_o_tipo_e_a_palavra_inteira(self):
        self.assertEqual(self.nomes("ovo", "Ovomalte achocolatado 400 g", "Ovos brancos 12 un", "Ovo de páscoa novo"),
                         (["Ovos brancos 12 un", "Ovo de páscoa novo"], []))
        self.assertEqual(self.nomes("Ovos", "Ovomalte 400 g", "Ovo caipira 10 un")[0], ["Ovo caipira 10 un"], "o plural das duas mãos")
        self.assertEqual(self.nomes("leite", "Leite condensado Dunalvi 395 g", "Leite integral Bemtal 1 L", "Doce de leite 400 g")[0],
                         ["Leite integral Bemtal 1 L"])
        self.assertEqual(self.nomes("Leite condensado", "Leite condensado Dunalvi 395 g", "Leite integral 1 L")[0], ["Leite condensado Dunalvi 395 g"])
        self.assertEqual(self.nomes("arroz", "Farinha de arroz 1 kg", "Arroz Alvorix 5 kg", "Biscoito de arroz")[0], ["Arroz Alvorix 5 kg"])
        self.assertEqual(self.nomes("café", "Cafeteira elétrica", "Café Beto 500 g")[0], ["Café Beto 500 g"])
        self.assertEqual(self.nomes("pão", "Pães de queijo 1 kg", "Pão francês kg")[0], ["Pão francês kg"])
        self.assertEqual(self.nomes("pães de queijo", "Pão de queijo Corvelo 1 kg")[0], ["Pão de queijo Corvelo 1 kg"])
        self.assertEqual(self.nomes("", "Arroz"), ([], []))
        self.assertEqual(self.S.ofertas_do_item("arroz", []), ([], []))

    def test_o_tamanho(self):
        self.assertEqual(self.nomes("Arroz 5 kg", "Arroz Alvorix 1 kg", "Arroz Bemtal 5kg", "Arroz Corvelo", "Arroz a granel · 2 x 5 kg"),
                         (["Arroz Bemtal 5kg", "Arroz Corvelo"], ["Arroz Alvorix 1 kg", "Arroz a granel · 2 x 5 kg"]))
        self.assertEqual(self.nomes("Detergente 500 ml", "Detergente Estrevo 1 kg"), ([], ["Detergente Estrevo 1 kg"]), "outra medida")
        S = self.S
        m, o = S.ofertas_do_item("Picanha 1 kg", [{"produto": "Picanha", "preco_oferta": 59.9, "unidade": "kg"}])
        self.assertEqual((len(m), o), (1, []), "a vendida por quilo conta")
        self.assertEqual(S._no_numero_do_item("ovo", "Ovos Brancos · 12 un"), "ovo Brancos · 12 un")
        self.assertEqual(S._no_numero_do_item("Pães de queijo 1 kg", "Pão de Queijo Corvelo"), "paes de Queijo Corvelo")
        self.assertEqual(S._no_numero_do_item("limão", "Limões Tahiti"), "limao Tahiti")
        self.assertEqual(S._no_numero_do_item("couve", "Couve-flor Bemtal"), "Couve-flor Bemtal", "o hífen fica")
        # o tamanho do item é o de cada unidade da oferta: conta como o item
        um = lambda p: {"produto": p, "preco_oferta": 9.9}
        m, o = S.ofertas_do_item("Copo descartável 200 ml", [um("Copo Descartável 200ml Bemtal 100 Unidades"), um("Copo Descartável 300ml Bemtal 100 Unidades")])
        self.assertEqual(([x["produto"] for x in m], [x["produto"] for x in o]), (["Copo Descartável 200ml Bemtal 100 Unidades"], ["Copo Descartável 300ml Bemtal 100 Unidades"]))

    def test_o_texto_do_tamanho(self):
        S = self.S
        self.assertEqual([S.tam_txt(t) for t in ((0.5, "kg"), (1.6, "kg"), (0.2, "L"), (12.0, "un"), (5.0, "kg"), (0.395, "kg"), (2.5, "m"))],
                         ["500 g", "1,6 kg", "200 ml", "12 un", "5 kg", "395 g", "2,5 m"])
        self.assertEqual(S.por_medida_txt(24.9, (5.0, "kg")), "R$ 4,98 por kg")
        self.assertEqual(S.por_medida_txt(9.0, (0.5, "L")), "R$ 18,00 por litro")
        self.assertEqual(S.por_medida_txt(12.0, (12.0, "un")), "R$ 1,00 por unidade")
        self.assertIsNone(S.por_medida_txt(5.0, (1.0, "kg")), "1 da medida: o preço já é esse")
        self.assertIsNone(S.por_medida_txt(5.0, None))


class Ferramentas(Cenario):
    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: HOJE
        self.config(correria=True, raio_km=5, lista=[{"produto": "Arroz 5 kg"}, {"produto": "Leite integral"}, {"produto": "Leite desnatado"},
                                          {"produto": "Papel higiênico"}, {"produto": "Pão de queijo"}])
        self.ofertas(of_({"produto": "Arroz Alvorix 1 kg", "preco_normal": 7.9, "preco_oferta": 5.99},
                         {"produto": "Arroz Bemtal 5 kg", "rede": "lume", "preco_normal": 29.9, "preco_oferta": 24.9, "valido_ate": "2026-11-05"},
                         {"produto": "Farinha de arroz 1 kg", "preco_normal": 12.0, "preco_oferta": 8.5},
                         {"produto": "Ovos brancos 12 un", "preco_normal": 14.0, "preco_oferta": 10.8},
                         {"produto": "Ovomalte 400 g", "preco_normal": 15.0, "preco_oferta": 9.9},
                         {"produto": "Leite condensado Dunalvi 395 g", "preco_normal": 8.0, "preco_oferta": 5.49},
                         {"produto": "Picanha", "preco_normal": 89.9, "preco_oferta": 59.9, "unidade": "kg", "valido_ate": "2026-11-01"},
                         {"produto": "Lava-roupas Líquido Concentrado Alvorix 3 L", "preco_normal": 40.0, "preco_oferta": 30.0},
                         lista=[{"produto": "Arroz 5 kg", "precos": {"solaris": 27.9, "lume": 24.9}, "base": {"quantidade": 5, "unidade": "kg"},
                                 "vistos": {"solaris": {"em": "2026-11-01T09:00:00-03:00"}, "lume": {"em": "2026-10-28T10:00:00-03:00"}}},
                                {"produto": "Leite integral", "precos": {"solaris": 5.29, "lume": 4.5}, "base": {"quantidade": 1, "unidade": "L"},
                                 "a_parte": {"lume": "tamanho"}},
                                {"produto": "Leite desnatado", "precos": {"solaris": 5.49}}]))

    def usa(self, _nome, **a):
        return self.S.usar_ferramenta(_nome, a, "Claude")

    def test_ofertas(self):
        t = self.usa("ofertas", busca="ovos")
        self.assertIn("Ovos brancos 12 un", t)
        self.assertNotIn("Ovomalte", t)
        self.assertIn("Ovos brancos 12 un", self.usa("ofertas", busca="ovo"))
        self.assertTrue(t.startswith("Ofertas (1 de 1, as de maior desconto primeiro; da busca de 01/11/2026):"), t)
        self.assertIn("- Ovos brancos 12 un, no Mercado Solaris: R$ 10,80 (era R$ 14,00, 23% menos), 12 un (R$ 0,90 por unidade) [Mercados]", t)
        t = self.usa("ofertas", busca="leite")  # o leite condensado não é leite: só com a palavra no nome, e dito
        self.assertTrue(t.startswith("Ofertas (1 de 1, as de maior desconto primeiro; da busca de 01/11/2026): Nenhuma é «leite» "
                                     "mesmo: estas só têm a palavra no nome e podem ser outro produto.\n- Leite condensado"), t)
        self.assertIn("Leite condensado Dunalvi", self.usa("ofertas", busca="leite condensado"))
        t = self.usa("ofertas", busca="arroz 5 kg")
        self.assertIn("- Arroz Bemtal 5 kg, no Mercado Lume: R$ 24,90 (era R$ 29,90, 17% menos), 5 kg (R$ 4,98 por kg), até 05/11/2026 [Mercados]", t)
        self.assertIn("Em outro tamanho (compare pelo preço por quilo, litro ou unidade):\n- Arroz Alvorix 1 kg", t)
        self.assertNotIn("Farinha", t)
        self.assertTrue(self.usa("ofertas", busca="arroz 2 kg").startswith("Nenhuma oferta de «arroz 2 kg» nesse tamanho (da busca de 01/11/2026)."))
        # a vencida sai (ontem), a de hoje fica
        self.assertEqual(self.usa("ofertas", busca="picanha"), "Nenhuma oferta com esse filtro nas lojas acompanhadas.")
        # a marca que o vocabulário conhece: tudo dela, também no fim do nome
        self.assertNotIn("Lava-roupas", self.usa("ofertas", busca="Alvorix"))
        self.S.vocab()["marcas"].add("alvorix")
        t = self.usa("ofertas", busca="Alvorix")
        self.assertIn("Lava-roupas Líquido Concentrado Alvorix 3 L", t)
        self.assertIn("Arroz Alvorix 1 kg", t)
        self.assertNotIn("Nenhuma é", t)
        self.assertIn("Ofertas (", self.usa("ofertas", loja="lume"))

    def test_preco(self):
        t = self.usa("preco", produto="arroz")
        self.assertIn("Arroz 5 kg (na lista, 5 kg), da busca de 01/11/2026: Mercado Lume R$ 24,90 (R$ 4,98 por kg, de 28/10); "
                      "Mercado Solaris R$ 27,90 (R$ 5,58 por kg).", t)
        self.assertIn("Ofertas que batem (da busca de 01/11/2026):\n- Arroz Bemtal 5 kg", t)
        self.assertIn("Ofertas em outro tamanho (da busca de 01/11/2026); compare pelo preço por quilo, litro ou unidade:\n- Arroz Alvorix 1 kg", t)
        self.assertNotIn("Farinha", t)
        # os dois leites: cada um, nunca um escolhido
        t = self.usa("preco", produto="leite")
        self.assertIn('"leite" bate com 2 itens da lista: Leite integral; Leite desnatado. Diga o preço de cada um, separado, ou pergunte qual.', t)
        self.assertIn("Leite integral (na lista, 1 L), da busca de 01/11/2026: Mercado Lume R$ 4,50 (sem tamanho no nome, à parte); Mercado Solaris R$ 5,29.", t)
        self.assertIn("Leite desnatado (na lista), da busca de 01/11/2026: Mercado Solaris R$ 5,49.", t)
        self.assertNotIn("condensado", t)
        t = self.usa("preco", produto="ovo")
        self.assertIn("Ovos brancos", t)
        self.assertNotIn("Ovomalte", t)
        self.assertIn("Papel higiênico está na lista, mas ficou sem preço", self.usa("preco", produto="papel higienico"))

    def test_lista(self):
        t = self.usa("lista")
        self.assertIn("- Arroz 5 kg: mais barato no Mercado Lume, R$ 24,90, visto em 28/10 (Mercado Solaris R$ 27,90), 5 kg (R$ 4,98 por kg)", t)
        self.assertIn("- Leite integral: mais barato no Mercado Solaris, R$ 5,29, 1 L", t, "o à parte não é o mais barato nem um dos outros")
        self.assertNotIn("Mercado Lume R$ 4,50", t)

    def test_promocoes_e_o_sensor(self):
        import json
        S = self.S
        itens = json.loads(self.usa("promocoes"))["itens"]
        self.assertEqual([x["produto"] for x in itens], ["Arroz Bemtal 5 kg"], "só o item da lista, no tamanho dele")
        achadas, com = S.ofertas_da_lista(S.ler_config(), S.ler_json(S.OFERTAS))
        self.assertEqual(com, {"Arroz 5 kg"})


class ItemNaLista(Cenario):
    def setUp(self):
        super().setUp()
        self.lista = [{"produto": "Arroz 5 kg"}, {"produto": "Leite integral"}, {"produto": "Leite desnatado"}, {"produto": "Papel toalha"},
                      {"produto": "Pão de queijo"}, {"produto": "Limão"}, {"produto": "Detergente Alvorix"}, {"produto": "Feijão"}]

    def acha(self, nome):
        S = self.S
        try:
            return self.lista[S._indice_na_lista({"lista": self.lista}, nome)]["produto"]
        except S.ErroAmbiguo as e:
            return [self.lista[i]["produto"] for i in e.candidatos]
        except S.ErroFerramenta:
            return None

    def test_o_plural_o_acento_e_a_digitacao(self):
        self.assertEqual(self.acha("arroz 5 kg"), "Arroz 5 kg")
        self.assertEqual(self.acha("arroz"), "Arroz 5 kg")
        self.assertEqual(self.acha("pães de queijo"), "Pão de queijo")
        self.assertEqual(self.acha("limoes"), "Limão")
        self.assertEqual(self.acha("papel tolha"), "Papel toalha", "um erro de digitação")
        self.assertEqual(self.acha("arros"), "Arroz 5 kg")
        self.assertEqual(self.acha("detergentes"), "Detergente Alvorix")
        self.assertEqual(self.acha("feijoes"), "Feijão")

    def test_na_duvida_lista_os_candidatos(self):
        S = self.S
        self.assertEqual(self.acha("leite"), ["Leite integral", "Leite desnatado"])
        self.assertEqual(self.acha("leites"), ["Leite integral", "Leite desnatado"], "o plural também não escolhe")
        with self.assertRaisesRegex(S.ErroAmbiguo, "bate com mais de um item da lista: Leite integral; Leite desnatado. Pergunte qual"):
            S._indice_na_lista({"lista": self.lista}, "leite")
        self.assertIsNone(self.acha("leite condensado"), "nunca o leite comum")
        self.assertIsNone(self.acha("pá"), "palavra curta: só igual")
        self.assertIsNone(self.acha("Xampu"))
        self.assertIsNone(self.acha("de"))
        self.assertEqual(self.acha("leite integrau"), "Leite integral")
        self.lista.append({"produto": "Leite integrol"})
        self.assertEqual(self.acha("leite integrau"), ["Leite integral", "Leite integrol"], "dois perto: pergunta")

    def test_as_palavras(self):
        S = self.S
        self.assertEqual([S._singular(w) for w in ("ovos", "paes", "pao", "limoes", "papeis", "flores", "bombons", "lapis", "virus", "gas", "de")],
                         ["ovo", "pao", "pao", "limao", "papel", "flor", "bombom", "lapis", "virus", "ga", "de"])
        self.assertTrue(S._palavra_quase("detergente", "detregente"))
        self.assertFalse(S._palavra_quase("arroz", "barroz"), "a primeira letra igual")
        self.assertFalse(S._palavra_quase("500", "600"))
        self.assertTrue(S._palavra_quase("amaciante", "amacinate"))
