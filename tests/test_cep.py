"""1.109.0 (o dono escolheu a BrasilAPI: "o endereço da casa e das lojas pelo CEP, para o Roteiro e as lojas perto de
casa"): o CEP vira rua, bairro, cidade e UF (a BrasilAPI falsa do apoio.py, com endereços inventados), guardado em
/data/cep.json; o CEP que não existe; sem internet, o campo fica à mão; a rota /api/cep, a ferramenta economia_cep do
CorrerIA, o CEP do economia_mudar_opcoes e o endereço na busca com IA. E (o dono: "Essa parte de combustível no roteiro
pode tirar por hora") o Roteiro sem o combustível, com o guardado intacto."""
import json
import os

from apoio import CEP
from test_api_rotas import Rotas


class Cep(Rotas):
    def pedidos_cep(self):
        return [p for p in self.lojas.pedidos if "/brasilapi/" in p[1]]

    def test_o_endereco_pelo_cep_guardado(self):
        S = self.S
        g = S.cep_endereco("01001-000")
        self.assertEqual(g, {"cep": "01001-000", "rua": "Rua das Flores", "bairro": "Jardim Exemplo", "cidade": "Exemplópolis", "uf": "SP",
                             "lat": -23.5, "lon": -46.65})
        self.assertEqual(S.endereco_txt(g), "Rua das Flores, Jardim Exemplo, Exemplópolis - SP")
        self.assertTrue(self.pedidos_cep()[0][2].get("User-Agent", "").startswith("EconomIA/"), "o nome do app, sem dado de ninguém")
        # guardado: a segunda vez não pergunta de novo; sem rede, só o guardado
        self.assertEqual(S.cep_endereco("01001000"), g)
        self.assertEqual(S.cep_endereco("01002-000", rede=False), None)
        self.assertEqual(len(self.pedidos_cep()), 1)
        guardado = json.load(open(os.path.join(self.pasta, "cep.json"), encoding="utf-8"))
        self.assertEqual(list(guardado), ["01001000"])
        # sem as coordenadas (vêm vazias): só o endereço
        self.assertEqual(S.cep_endereco("01002000"), {"cep": "01002-000", "rua": "Avenida dos Ipês", "bairro": "Vila Nova", "cidade": "Exemplópolis", "uf": "SP"})
        # o que não existe: guardado um dia; incompleto: nem pergunta
        self.assertEqual(S.cep_endereco("09999-000"), {"cep": "09999-000", "nada": True})
        n = len(self.pedidos_cep())
        self.assertEqual(S.cep_endereco("09999000"), {"cep": "09999-000", "nada": True})
        self.assertEqual(S.cep_endereco("123"), None)
        self.assertEqual(len(self.pedidos_cep()), n)
        # velho: pergunta de novo
        guardado = json.load(open(os.path.join(self.pasta, "cep.json"), encoding="utf-8"))
        guardado["09999000"]["em"] = "2020-01-01T00:00:00+00:00"
        S.gravar_json(S.CEPS, guardado)
        S.cep_endereco("09999000")
        self.assertEqual(len(self.pedidos_cep()), n + 1)
        # fora do ar (500) e sem internet: None, nada guardado, o campo fica à mão
        self.assertIsNone(S.cep_endereco("05999999"))
        self.assertTrue(any("a BrasilAPI respondeu 500" in m for m in self.log))
        S.BRASILAPI = "http://127.0.0.1:9"
        self.assertIsNone(S.cep_endereco("01003000"))
        self.assertNotIn("05999999", json.load(open(os.path.join(self.pasta, "cep.json"), encoding="utf-8")))
        self.assertEqual(S.endereco_txt({"cidade": "Exemplópolis"}), "Exemplópolis")

    def test_a_rota(self):
        st, d = self.pede("GET", "/api/cep?cep=01001-000")
        self.assertEqual((st, d["ok"], d["endereco"], d["cidade"]), (200, True, "Rua das Flores, Jardim Exemplo, Exemplópolis - SP", "Exemplópolis"))
        self.assertEqual(self.pede("GET", "/api/cep?cep=09999000")[1], {"cep": "09999-000", "nada": True, "ok": False, "endereco": ""})
        self.assertEqual(self.pede("GET", "/api/cep?cep=12")[1], {"ok": False})
        self.assertEqual(self.pede("GET", "/api/cep")[1], {"ok": False})

    def test_o_correria(self):
        S = self.S
        usa = lambda **a: S.usar_ferramenta("cep", a, "Claude")  # noqa: E731
        self.assertEqual(usa(), "CEP 01001-000 (o da casa): Rua das Flores, Jardim Exemplo, Exemplópolis - SP.")
        self.assertEqual(usa(cep="01002000"), "CEP 01002-000: Avenida dos Ipês, Vila Nova, Exemplópolis - SP.")
        self.assertEqual(usa(cep="09999-000"), "O CEP 09999-000 não existe na BrasilAPI. Confira os números.")
        self.assertEqual(usa(cep="05999999"), "A BrasilAPI não respondeu agora (sem internet?). Tente de novo daqui a pouco.")
        self.assertRaisesRegex(S.ErroFerramenta, "cep: os 8 números", usa, cep="123")
        self.config(cep="")
        self.assertRaisesRegex(S.ErroFerramenta, "A casa ainda não tem CEP", usa)
        self.config()
        f = next(x for x in S.FERRAMENTAS_CORRERIA if x["nome"] == "cep")
        self.assertEqual((f["grava"], list(f["entrada"]["properties"])), (False, ["cep"]))
        # o CEP novo da casa vem com o endereço, para conferir
        self.assertIn("CEP 01002-000 (Avenida dos Ipês, Vila Nova, Exemplópolis - SP)", S.usar_ferramenta("mudar_opcoes", {"cep": "01002000"}, "Claude"))
        self.assertIn("CEP 09999-000 (a BrasilAPI não conhece esse CEP)", S.usar_ferramenta("mudar_opcoes", {"cep": "09999-000"}, "Claude"))
        self.assertIn("Opções mudadas: CEP 05999-999.", S.usar_ferramenta("mudar_opcoes", {"cep": "05999999"}, "Claude"))

    def test_a_busca_com_ia_sabe_o_endereco(self):
        S = self.S
        self.config(lojas={"adicionar": [{"categoria": "mercados", "nome": "Mercado da Ana", "cep": "01002-000",
                                          "endereco": "Avenida dos Ipês, 120, Vila Nova, Exemplópolis - SP"}]})
        p = S.instrucoes_para("mercados", S.ler_config())
        self.assertIn(f"perto do CEP {CEP}, num raio", p, "a busca não espera a BrasilAPI: só o guardado")
        self.assertIn("Mercado da Ana (Avenida dos Ipês, 120, Vila Nova, Exemplópolis - SP)", p)
        S.cep_endereco(CEP)
        self.assertIn(f"perto do CEP {CEP} (Rua das Flores, Jardim Exemplo, Exemplópolis - SP), num raio", S.instrucoes_para("mercados", S.ler_config()))


class RoteiroSemCombustivel(Rotas):
    def test_o_carro_saiu_e_o_guardado_fica(self):
        S = self.S
        carro = {"ligado": True, "km_l": 12, "combustivel": "etanol", "litro": 4.5}
        self.config(roteiro={"carro": dict(carro)}, lista=[{"produto": "Café Sol 500 g"}])
        with self.assertRaises(S.ErroFerramenta) as e:
            S.usar_ferramenta("mudar_opcoes", {"carro": False}, "Claude")
        self.assertEqual(str(e.exception), "O combustível saiu do Roteiro por enquanto. O preço dos postos fica em economia_combustivel.")
        for k, v in (("consumo_km_l", 10), ("combustivel", "diesel"), ("preco_litro", 5)):
            self.assertRaises(S.ErroFerramenta, S.usar_ferramenta, "mudar_opcoes", {k: v}, "Claude")
        self.assertEqual(S.ler_config()["roteiro"]["carro"], carro, "o guardado fica, para voltar")
        f = next(x for x in S.FERRAMENTAS_CORRERIA if x["nome"] == "mudar_opcoes")
        self.assertFalse({"carro", "consumo_km_l", "combustivel", "preco_litro"} & set(f["entrada"]["properties"]))
        self.assertNotIn("carro", f["descricao"])
        self.assertNotIn("carro", json.loads(S.usar_ferramenta("opcoes", {}, "Claude")))
