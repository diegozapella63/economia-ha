"""1.100.0 (o dono, com o print do Desconto das lojas: "essa opção do % desconto deve valer para qualquer loja"): o desconto
fixo também na loja que ainda não tem a rede (o marketplace que a busca não trouxe, a loja posta à mão), guardado pelo nome
(`desc_chave`) e achado pelo nome quando a loja aparece. Lojas inventadas."""
import unittest

from apoio import limpa, servidor


class DescontoPeloNome(unittest.TestCase):
    def setUp(self):
        self.S, self.pasta, self.log = servidor()
        self.addCleanup(limpa, self.pasta)

    def test_pelo_nome_e_pela_rede(self):
        S = self.S
        self.assertEqual(S.desc_chave("Mercado Azul Exemplo"), "nome:mercado azul exemplo")
        cfg = {"descontos": {"nome:mercado azul exemplo": {"pct": 5}, "r-verde": {"pct": 3}, "nome:loja ruim": {"pct": 90}}}
        self.assertEqual(S.desconto_pct(cfg, "r-azul", "Mercado Azul Exemplo"), 5, "a rede nova acha pelo nome")
        self.assertEqual(S.desconto_pct(cfg, "r-azul"), 0, "sem o nome, só a rede")
        self.assertEqual(S.desconto_pct(cfg, "r-verde", "Mercado Azul Exemplo"), 3, "o da rede vem primeiro")
        self.assertEqual(S.desconto_pct(cfg, "r-x", "Loja Ruim"), 0, "fora de 0,5 a 50, nada")
        self.assertEqual(S.valor_loja(cfg, "r-azul", 10.0, nome="Mercado Azul Exemplo"), 9.5)

    def test_a_ferramenta_com_uma_loja_que_a_busca_nao_trouxe(self):
        S = self.S
        cfg = {"cep": "00000-000", "raio_km": 2, "categorias": ["mercados"], "lista": []}
        texto, refaz = S._ferr_desconto({"loja": "Loja Exemplo Online", "pct": 4, "como": "cashback"}, cfg, {})
        self.assertIn("Desconto fixo de 4% em Loja Exemplo Online (cashback)", texto)
        self.assertEqual(cfg["descontos"], {"nome:loja exemplo online": {"pct": 4.0, "como": "cashback"}})
        self.assertIsNotNone(refaz)
        self.assertIn('"loja exemplo online": {"pct": 4.0', S._ferr_opcoes({}, cfg, {}), "nas opções, pelo nome")
        texto, _ = S._ferr_desconto({"loja": "Loja Exemplo Online", "tirar": True}, cfg, {})
        self.assertEqual((texto, cfg["descontos"]), ("Sem desconto fixo: Loja Exemplo Online.", {}))
        texto, refaz = S._ferr_desconto({"loja": "Loja Exemplo Online", "tirar": True}, cfg, {})
        self.assertEqual((texto, refaz), ("Loja Exemplo Online não tinha desconto fixo.", None))
        with self.assertRaises(S.ErroFerramenta):
            S._ferr_desconto({"loja": "!!!", "pct": 4}, cfg, {})


if __name__ == "__main__":
    unittest.main()
