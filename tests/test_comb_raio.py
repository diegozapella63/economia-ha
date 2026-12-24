"""A Distância dos postos (1.99.0; o dono: "nova sessão de combustiveis, considerar o range para buscar"; 1.100.0: "o range
deve respeitar este daqui", a do Onde, e "configurar a busca automatica do preço do combustivel a cada X tempo"): os postos do mapa
(OpenStreetMap) no raio da casa, ligados às linhas da ANP pela rua e o número ou pelo nome, com a distância de cada um;
as cidades vizinhas do mapa entram na leitura da ANP. A ANP e o mapa são servidores de mentira; cidades, postos, ruas e
preços inventados."""
import http.server
import json
import threading
import unittest
import urllib.parse
from datetime import datetime, timedelta, timezone

from apoio import limpa, servidor

CAB = "Regiao - Sigla;Estado - Sigla;Municipio;Revenda;CNPJ da Revenda;Nome da Rua;Numero Rua;Complemento;Bairro;Cep;Produto;Data da Coleta;Valor de Venda;Valor de Compra;Unidade de Medida;Bandeira"
LAT, LON = -10.0, -50.0
KM = 0.009  # ~1 km em latitude


def linha(cidade, posto, rua, numero, produto, preco, data="23/11/2026"):
    return f"N;EX;{cidade};{posto}; 00.000.000/0001-00;{rua};{numero};;Centro;00000-000;{produto};{data};{preco};;R$ / litro;BRANCA"


GAS = "\n".join([CAB,
    linha("EXEMPLOPOLIS", "POSTO DA ANA LTDA", "RUA DAS FLORES", "10", "GASOLINA", "5,99"),
    linha("EXEMPLOPOLIS", "AUTO POSTO BETO LTDA", "AVENIDA CENTRAL", "200", "GASOLINA", "6,09"),
    linha("VIZINHOPOLIS", "COMERCIO DE COMBUSTIVEIS CARLA", "RUA DO SOL", "5", "GASOLINA", "5,89"),
    linha("EXEMPLOPOLIS", "POSTO LONGE", "RUA DISTANTE", "1", "GASOLINA", "5,50"),
    linha("EXEMPLOPOLIS", "POSTO DAVI", "RUA SEM MAPA", "3", "GASOLINA", "5,70"),
    linha("OUTRAPOLIS", "POSTO DE FORA", "RUA X", "1", "GASOLINA", "4,00"),
    linha("EXEMPLOPOLIS", "POSTO DA ANA LTDA", "RUA DAS FLORES", "10", "ETANOL", "4,19")])
DIESEL = CAB


def no(km, **tags):
    return {"type": "node", "lat": LAT - km * KM, "lon": LON, "tags": dict(tags, amenity="fuel")}


OSM = [
    no(0.5, name="Posto da Ana", **{"addr:street": "Rua das Flores", "addr:housenumber": "10", "addr:city": "Exemplópolis"}),
    no(3.0, name="Posto Beto", **{"addr:street": "Avenida Central"}),
    {"type": "way", "center": {"lat": LAT - 4.0 * KM, "lon": LON},
     "tags": {"brand": "Carla", "amenity": "fuel", "addr:street": "Rua do Sol", "addr:housenumber": "5", "addr:city": "Vizinhópolis"}},
    no(22.0, name="Posto Longe", **{"addr:street": "Rua Distante", "addr:housenumber": "1"}),
    {"type": "node", "tags": {"name": "Sem lugar", "amenity": "fuel"}},
]


class Falso:
    """A ANP (GET dos arquivos) e o Overpass (POST /overpass) de mentira."""
    def __init__(self):
        self.osm, self.osm_status, self.pedidos, self.consultas = list(OSM), 200, [], []
        dono = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                dono.pedidos.append(self.path)
                corpo = {"/ultimas-4-semanas-gasolina-etanol.csv": GAS, "/ultimas-4-semanas-diesel-gnv.csv": DIESEL}.get(self.path)
                self.send_response(200 if corpo is not None else 404)
                self.end_headers()
                self.wfile.write((corpo or "").encode("utf-8"))

            def do_POST(self):
                q = urllib.parse.parse_qs(self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode())["data"][0]
                dono.consultas.append(q)
                self.send_response(dono.osm_status)
                self.end_headers()
                self.wfile.write(json.dumps({"elements": dono.osm}).encode())
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def fechar(self):
        self.srv.shutdown()
        self.srv.server_close()


class Base(unittest.TestCase):
    def setUp(self):
        self.f = Falso()
        self.addCleanup(self.f.fechar)
        self.S, self.pasta, self.log = servidor({"OFERTAS_ANP": self.f.url, "OFERTAS_OVERPASS": self.f.url + "/overpass",
                                                 "OFERTAS_CASA": f"{LAT},{LON}"})
        self.addCleanup(limpa, self.pasta)
        self.S.gravar_json(self.S.FOLHETOS, {"_cep": {"cep": "00000000", "cidade": "Exemplópolis", "uf": "EX"}})
        self.cfg(2)

    def cfg(self, raio, **mais):
        self.S.gravar_config({"cep": "00000-000", "raio_km": raio, "categorias": ["mercados"], "lista": [], "correria": True, **mais})

    def postos(self, e, produto="gasolina"):
        return [(x["posto"], x.get("km")) for p in e["produtos"] if p["produto"] == produto for x in p["postos"]]


class Regras(Base):
    def test_ler_com_as_cidades_vizinhas(self):
        A = self.S.anp
        so = A.ler(GAS.split("\n"), "Exemplópolis", "EX")
        self.assertEqual({x["posto"] for x in so}, {"Posto Da Ana Ltda", "Auto Posto Beto Ltda", "Posto Longe", "Posto Davi"})
        self.assertNotIn("cidade", so[0], "as da cidade da casa não levam a cidade")
        com = A.ler(GAS.split("\n"), "Exemplópolis", "EX", outras=["Vizinhópolis", "Exemplópolis"])
        carla = [x for x in com if x["posto"].startswith("Comercio")]
        self.assertEqual([x["cidade"] for x in carla], ["Vizinhopolis"], "a vizinha entra com o nome dela")
        self.assertNotIn("Posto De Fora", {x["posto"] for x in com}, "a cidade que o mapa não disse fica de fora")

    def test_a_distancia_e_a_ligacao_com_o_mapa(self):
        S = self.S
        # 1.100.0: a distância é a do Onde (raio_km), de 1 a 30 km; o comb_raio_km de antes não vale
        self.assertEqual([S.comb_raio(c) for c in ({}, {"raio_km": 5}, {"raio_km": "10"}, {"raio_km": 1.5}, {"raio_km": "x"},
                                                   {"raio_km": 99}, {"comb_raio_km": 20}, None)], [2, 5, 10, 1.5, 2, 30, 2, 2])
        self.assertEqual(S.chave_rua("Rua Das Flores 10"), ("flores", "10"))
        self.assertEqual(S.chave_rua("Av. Central"), ("central", ""), "a abreviação do tipo sai")
        self.assertEqual(S.chave_rua("10"), ("10", ""))
        self.assertEqual(S.chave_posto("Auto Posto Beto Ltda"), {"beto"})
        self.assertEqual(S.chave_posto("Posto Shell Centro"), {"centro"}, "a marca e as palavras de posto não contam")
        mapa = [{"nome": "Posto da Ana", "rua": "Rua das Flores", "numero": "10", "km": 0.5},
                {"nome": "Outro", "rua": "Rua das Flores", "numero": "99", "km": 0.9},
                {"nome": "Posto Beto", "rua": "Avenida Central", "km": 3.0},
                {"nome": "Posto Edu", "operador": "Edu Combustíveis", "km": 1.2},
                {"nome": "Posto Gil", "rua": "Rua Um", "km": 2.0}, {"nome": "Posto Gil", "rua": "Rua Dois", "km": 2.5}]
        achar = lambda posto, rua: (S.posto_do_mapa({"posto": posto, "rua": rua}, mapa) or {}).get("km")  # noqa: E731
        self.assertEqual(achar("Qualquer", "Rua Das Flores 10"), 0.5, "a rua e o número")
        self.assertEqual(achar("Posto Da Ana", "Rua Das Flores"), 0.5, "a rua e o nome")
        self.assertEqual(achar("Sem Nome", "Rua Das Flores"), None, "duas na rua, sem número nem nome: nenhuma")
        self.assertEqual(achar("Qualquer Coisa", "Avenida Central 200"), 3.0, "o único da rua")
        self.assertEqual(achar("Edu Comercio De Combustiveis", "Rua Que Nao Tem"), 1.2, "sem a rua, o nome (também o do operador)")
        self.assertEqual(achar("Posto Gil", ""), None, "dois com o mesmo nome: nenhum")
        linhas = [{"posto": "Posto Da Ana", "rua": "Rua Das Flores 10", "preco": 5.99}, {"posto": "Posto Da Ana", "rua": "Rua Das Flores 10", "preco": 4.19},
                  {"posto": "Auto Posto Beto", "rua": "Avenida Central 200", "preco": 6.0}, {"posto": "Zeca", "rua": "Rua Zeca 1", "preco": 5.0}]
        self.assertEqual([(x["preco"], x["km"]) for x in S.postos_no_raio(linhas, mapa, 2)], [(5.99, 0.5), (4.19, 0.5)])


class Servidor(Base):
    def test_so_os_postos_no_raio_com_a_distancia(self):
        S = self.S
        self.cfg(5)
        e = S.combustivel_estado(buscar=True, esperar=True)
        self.assertEqual(self.postos(e), [("Comercio De Combustiveis Carla", 4.0), ("Posto Da Ana Ltda", 0.5), ("Auto Posto Beto Ltda", 3.0)],
                         "o mais barato primeiro; a vizinha entra, o de 22 km e o que o mapa não tem, não")
        self.assertEqual((e["raio_km"], e["aviso"], e["erro"]), (5, "", ""))
        self.assertIn("around:5000,-10.0,-50.0", self.f.consultas[0])
        m = S.ler_json(S.POSTOS_MAPA)
        self.assertEqual((m["raio_km"], m["cidades"], len(m["postos"])), (5, ["Vizinhópolis"], 4), "o elemento sem lugar fica de fora")
        self.assertEqual(S.ler_json(S.COMBUSTIVEL)["outras"], ["Vizinhópolis"])
        n = len(self.f.pedidos)
        S.combustivel_estado(buscar=True, esperar=True)
        self.assertEqual((len(self.f.pedidos), len(self.f.consultas)), (n, 1), "dentro do prazo, nem a ANP nem o mapa de novo")
        # outra distância: o mapa é outro
        self.cfg(2)
        e = S.combustivel_estado(buscar=True, esperar=True)
        self.assertEqual(self.postos(e), [("Posto Da Ana Ltda", 0.5)])
        self.assertEqual(self.postos(e, "etanol"), [("Posto Da Ana Ltda", 0.5)])
        self.assertEqual(len(self.f.consultas), 2)
        self.assertIn("around:2000,", self.f.consultas[1])
        # 1.100.0: os Postos de combustível desligados no Onde: nada
        self.cfg(2, postos=False)
        e = S.combustivel_estado(buscar=True)
        self.assertEqual((e["produtos"], e.get("desligado"), e["erro"]), ([], True, "Os Postos de combustível estão desligados em Configurações › Casa › Onde."))

    def test_o_mapa_velho_e_o_que_nao_abriu(self):
        S = self.S
        self.cfg(5)
        self.f.osm_status = 500
        e = S.combustivel_estado(buscar=True, esperar=True)
        self.assertEqual((e["raio_km"], e["aviso"]), (0, "Não consegui abrir o mapa dos postos: aparecem os da cidade toda."))
        self.assertEqual(len(self.postos(e)), 4, "sem o mapa, a cidade toda")
        self.assertTrue(any("Mapa dos postos" in x for x in self.log))
        n = len(self.f.consultas)
        S.combustivel_estado()
        self.assertEqual(len(self.f.consultas), n, "sem o Atualizar, não tenta o mapa de novo")
        self.f.osm_status = 200
        e = S.combustivel_estado(buscar=True, esperar=True)
        self.assertEqual((e["raio_km"], e["aviso"], len(self.postos(e))), (5, "", 3), "o Atualizar tenta de novo")
        m = S.ler_json(S.POSTOS_MAPA)
        m["em"] = (datetime.now(timezone.utc) - timedelta(days=S.COMB_MAPA_DIAS + 1)).isoformat(timespec="seconds")
        S.gravar_json(S.POSTOS_MAPA, m)
        self.assertIsNone(S.postos_mapa_ler(5), "velho")
        e = S.combustivel_estado()
        self.assertEqual(e["aviso"], "Aparecem os postos da cidade toda. Toque em Atualizar para ver só os de até 5 km.")
        S.gravar_json(S.POSTOS_MAPA, {"em": "x"})
        self.assertIsNone(S.postos_mapa_ler(5))
        S.gravar_json(S.POSTOS_MAPA, ["x"])
        self.assertIsNone(S.postos_mapa_ler(5))

    def test_nenhum_posto_no_raio_e_a_cidade_vizinha_nova(self):
        S = self.S
        self.cfg(2)
        self.f.osm = [no(1.0, name="Posto Novo", **{"addr:street": "Rua Nova", "addr:housenumber": "1"})]
        e = S.combustivel_estado(buscar=True, esperar=True)
        self.assertEqual(e["produtos"], [])
        self.assertEqual(e["erro"], "Nenhum posto da pesquisa da ANP a até 2 km de casa. Aumente a Distância em Configurações › Casa › Onde.")
        # o mapa traz uma cidade que a ANP guardada não leu: lê de novo
        m = S.ler_json(S.POSTOS_MAPA)
        m["cidades"] = ["Vizinhópolis"]
        S.gravar_json(S.POSTOS_MAPA, m)
        n = len(self.f.pedidos)
        S.combustivel_estado(buscar=True, esperar=True)
        self.assertGreater(len(self.f.pedidos), n)

    def test_opcoes_e_a_ferramenta(self):
        S = self.S
        cfg = S.ler_config()
        texto, _ = S._ferr_mudar_opcoes({"postos": False}, cfg, {})
        self.assertIn("postos de combustível desligados", texto)
        self.assertIs(cfg["postos"], False)
        self.assertIn('"postos": false', S._ferr_opcoes({}, cfg, {}))
        texto, _ = S._ferr_mudar_opcoes({"postos": True, "buscar_preco_a_cada_dias": 15}, cfg, {})
        self.assertIn("o preço do combustível a cada 15 dias", texto)
        self.assertEqual(cfg["comb_cada"], 15)
        texto, _ = S._ferr_mudar_opcoes({"buscar_preco_a_cada_dias": 0}, cfg, {})
        self.assertIn("só quando pedido", texto)
        livre = dict(cfg)
        self.assertIn("o preço do combustível a cada 10 dias", S._ferr_mudar_opcoes({"buscar_preco_a_cada_dias": 10}, livre, {})[0])
        self.assertEqual(livre["comb_cada"], 10, "1.144.0: o número livre, como o Outro da tela")
        for ruim in ({"postos": "sim"}, {"buscar_preco_a_cada_dias": 366}, {"buscar_preco_a_cada_dias": -1}, {"buscar_preco_a_cada_dias": True}, {"buscar_preco_a_cada_dias": "7"}):
            with self.assertRaises(S.ErroFerramenta):
                S._ferr_mudar_opcoes(ruim, dict(cfg), {})
        o = S._ferr_opcoes({}, cfg, {})
        self.assertIn('"distancia_postos_km": 2', o, "a do Onde")
        self.assertIn('"buscar_preco_a_cada_dias": 0', o)
        cfg["raio_km"] = 5
        S.gravar_config(cfg)
        S.combustivel_estado(buscar=True, esperar=True)
        t = S._ferr_combustivel({}, S.ler_config(), {})
        self.assertIn("Preços dos postos a até 5 km de casa", t)
        self.assertIn("Rua Do Sol 5, Centro, Vizinhopolis, a 4,0 km", t)


class NaHora(Base):
    """1.100.0: o Buscar o preço a cada (Configurações › Opções › Combustíveis): o laço do servidor busca sozinho."""

    def esperar(self):
        for _ in range(400):
            if not self.S.COMB["rodando"]:
                return
            threading.Event().wait(0.02)

    def test_a_cada_tantos_dias(self):
        S = self.S
        self.assertEqual(S.comb_cada({}), 0, "de início, Nunca")
        self.assertEqual([S.comb_cada({"comb_cada": v}) for v in (7, "15", 3, 366, -1, True, "x", None)], [7, 15, 3, 0, 0, 0, 0, 0])
        self.assertFalse(S.combustivel_na_hora(), "Nunca: nada sozinho")
        self.assertEqual(self.f.pedidos, [])
        self.cfg(2, comb_cada=7)
        self.assertTrue(S.combustivel_na_hora(), "sem nada guardado, busca")
        self.esperar()
        self.assertTrue(self.f.pedidos)
        n = len(self.f.pedidos)
        self.assertFalse(S.combustivel_na_hora(), "dentro do prazo, não")
        c = S.ler_json(S.COMBUSTIVEL)
        c["buscado_em"] = (datetime.now(timezone.utc) - timedelta(days=8)).isoformat(timespec="seconds")
        S.gravar_json(S.COMBUSTIVEL, c)
        self.assertTrue(S.combustivel_na_hora(), "passou dos 7 dias: de novo")
        self.esperar()
        self.assertGreater(len(self.f.pedidos), n)
        self.assertFalse(S.combustivel_na_hora(datetime.now(timezone.utc) + timedelta(days=3)))
        c = S.ler_json(S.COMBUSTIVEL)
        c["buscado_em"] = "x"
        S.gravar_json(S.COMBUSTIVEL, c)
        with S._comb_trava:
            S.COMB["rodando"] = True
        self.assertFalse(S.combustivel_na_hora(), "uma busca de cada vez")
        S.COMB["rodando"] = False
        self.cfg(2, comb_cada=7, postos=False)
        self.assertFalse(S.combustivel_na_hora(), "com os postos desligados, não")
        S.gravar_json(S.FOLHETOS, {})
        self.cfg(2, comb_cada=7, cep="")
        self.assertFalse(S.combustivel_na_hora(), "sem o CEP, não")


if __name__ == "__main__":
    unittest.main()
