"""1.155.0: a Hora de sair do CronologIA. O CronologIA manda o Local de um compromisso; daqui saem o lugar achado pelo Google (Text
Search, guardado 30 dias) e o tempo de carro da casa até ele com o trânsito (computeRoutes, TRAFFIC_AWARE). Só com a chave do Google e
a opção ligada; as consultas são contadas à parte e param antes do limite grátis. Tudo com respostas falsas do Google."""
import json
import os
import time
import unittest.mock
import urllib.error
import urllib.request

from apoio import Cenario
from test_api_fluxos import Servidor

HOJE = "2026-11-02"


class GoogleFalso:
    """O Text Search e o Routes: o que chegou, a recusa e o vazio."""

    def __init__(self, lojas):
        self.buscas, self.rotas, self.campos, self.estado = [], [], [], "ok"
        lojas.rotas["/google/texto"], lojas.rotas["/rotas/rota"] = self.texto, self.rota

    def texto(self, p):
        self.buscas.append(p.json())
        self.campos.append(p.cabecalhos.get("X-Goog-Fieldmask"))
        if self.estado == "erro":
            return (500, {"error": {"code": 500}})
        if "Lugar Nenhum" in p.json()["textQuery"]:
            return {}
        return {"places": [{"id": "pl1", "displayName": {"text": "Clínica Aurora"}, "formattedAddress": "Rua das Flores, 100 - Centro, Exemplópolis",
                            "location": {"latitude": -23.55, "longitude": -46.7}}]}

    def rota(self, p):
        self.rotas.append(p.json())
        self.campos.append(p.cabecalhos.get("X-Goog-Fieldmask"))
        if self.estado == "recusa":
            return (403, {"error": {"code": 403, "message": "Routes API has not been used"}})
        if self.estado == "sem caminho":
            return {}
        return {"routes": [{"duration": "2041s", "staticDuration": "1500s", "distanceMeters": 12340}]}


class HoraDeSair(Cenario):
    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: self.hoje
        self.hoje = HOJE
        self.g = GoogleFalso(self.lojas)
        self.S.grava_segredos({"google": {"key": "chave-google"}})

    def erro(self, dado, texto):
        with self.assertRaisesRegex(self.S.ErroFerramenta, texto):
            self.S.hora_de_sair(dado)

    def test_o_lugar_e_o_tempo_com_o_transito(self):
        r = self.S.hora_de_sair({"local": "Clínica Aurora, Rua das Flores"})
        self.assertEqual(r, {"lugar": "Clínica Aurora", "endereco": "Rua das Flores, 100 - Centro, Exemplópolis", "lat": -23.55, "lon": -46.7,
                             "minutos": 35, "sem_transito": 25, "km": 12.3})
        b, c = self.g.buscas[0], self.g.rotas[0]
        self.assertEqual((b["textQuery"], b["locationBias"]["circle"]["radius"]), ("Clínica Aurora, Rua das Flores", 50000.0))
        self.assertEqual((c["routingPreference"], c["travelMode"], "departureTime" in c), ("TRAFFIC_AWARE", "DRIVE", False))
        self.assertEqual(self.g.campos, ["places.id,places.displayName,places.formattedAddress,places.location", "routes.duration,routes.staticDuration,routes.distanceMeters"])
        # o lugar fica guardado: só o trânsito é pedido de novo; 30 dias depois, os dois
        self.S.hora_de_sair({"local": "clinica aurora,  rua das flores"})
        self.assertEqual((len(self.g.buscas), len(self.g.rotas)), (1, 2))
        self.hoje = "2026-12-05"
        self.S.hora_de_sair({"local": "Clínica Aurora, Rua das Flores", "so_lugar": True})
        self.assertEqual((len(self.g.buscas), len(self.g.rotas)), (2, 2))
        self.assertEqual(len(self.S.ler_json(self.S.LUGARES_ARQ, {})), 1, "o de antes saiu")

    def test_a_hora_prevista_vai_ao_google(self):
        em = time.time() + 7200
        self.S.hora_de_sair({"local": "Clínica Aurora", "sair_em": em})
        self.assertEqual(self.g.rotas[0]["departureTime"], time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(em)))
        for ruim in (time.time() - 5, time.time() + 9 * 86400, True, "amanhã"):
            self.S.hora_de_sair({"local": "Clínica Aurora", "sair_em": ruim})
            self.assertNotIn("departureTime", self.g.rotas[-1])

    def test_para_antes_do_limite_gratis(self):
        S = self.S
        S.hora_de_sair({"local": "Clínica Aurora"})
        self.assertEqual(S.cota_ler("google_transito"), {"usadas": 1, "limite": 4500, "restam": 4499})
        self.assertEqual(S.cota_ler("google_lugar")["usadas"], 1)
        for _ in range(3):
            S.gravar_json(S.COTAS_API, {"google_transito": {"mes": S._mes_br(), "usadas": 4500, "limite": 4500, "restam": 0}})
            self.erro({"local": "Clínica Aurora"}, "consultas grátis do Google deste mês acabaram")
        self.assertEqual(len(self.g.rotas), 1, "não pediu mais")
        self.hoje = "2026-12-01"
        S.hora_de_sair({"local": "Clínica Aurora"})
        self.assertEqual(len(self.g.rotas), 2, "no mês novo, volta")

    def test_o_que_nao_da_certo_diz_o_que_fazer(self):
        self.erro({}, "Mande o local")
        self.erro({"local": "Lugar Nenhum"}, "não achou este lugar. Escreva o Local com a rua")
        self.g.estado = "sem caminho"
        self.erro({"local": "Clínica Aurora"}, "não achou um caminho de carro")
        self.g.estado = "recusa"
        self.erro({"local": "Clínica Aurora"}, "como ativar a Routes API")
        self.S._ROTAS["recusou"] = 0.0
        self.g.estado = "erro"
        self.erro({"local": "Outra clínica"}, "O Google não respondeu")
        with unittest.mock.patch.object(self.S, "google_post", side_effect=OSError("rede")):
            self.erro({"local": "Mais uma clínica"}, "Sem conexão com o Google")
        with unittest.mock.patch.object(self.S, "casa", side_effect=KeyError("latitude")):
            self.erro({"local": "Clínica Aurora"}, "onde fica a casa")

    def test_pelo_correria(self):
        S = self.S
        opcao = lambda: json.loads(S.usar_ferramenta("opcoes", {}, "CorrerIA"))["hora_de_sair_do_cronologia"]  # noqa: E731
        self.config(correria=True)
        self.assertIs(opcao(), False)
        S.usar_ferramenta("mudar_opcoes", {"hora_de_sair_do_cronologia": True}, "CorrerIA")
        self.assertEqual((opcao(), os.path.exists(S.INTEGRACAO_ARQ)), (True, True))
        S.usar_ferramenta("mudar_opcoes", {"hora_de_sair_do_cronologia": False}, "CorrerIA")
        self.assertEqual((opcao(), os.path.exists(S.INTEGRACAO_ARQ)), (False, False))

    def test_guarda_ate_200_lugares(self):
        S = self.S
        S.gravar_json(S.LUGARES_ARQ, {f"lugar {i}": {"nome": "x", "endereco": "", "lat": 1, "lon": 1, "em": "2026-11-01"} for i in range(200)})
        S.hora_de_sair({"local": "Clínica Aurora", "so_lugar": True})
        d = S.ler_json(S.LUGARES_ARQ, {})
        self.assertEqual((len(d), "clinica aurora" in d), (200, True))
        S.gravar_json(S.LUGARES_ARQ, ["estragado"])
        self.assertEqual(S.hora_de_sair({"local": "Clínica Aurora", "so_lugar": True})["lugar"], "Clínica Aurora")


class SairPelaAPI(Servidor):
    @classmethod
    def prepara(cls):
        cls.S.gravar_config({"cep": "00000-000", "raio_km": 2, "categorias": ["mercados"]})

    def sair(self, corpo, chave=None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.porta}/api/integracao/sair", method="POST", data=json.dumps(corpo).encode(),
                                     headers={"Authorization": f"Bearer {chave or self.S.integracao_chave()}", "Content-Type": "application/json", "X-App": "CronologIA"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def arquivo(self):
        if not os.path.exists(self.S.INTEGRACAO_ARQ):
            return None
        with open(self.S.INTEGRACAO_ARQ, encoding="utf-8") as f:
            return json.load(f)

    def test_so_com_a_opcao_e_a_chave(self):
        GoogleFalso(self.lojas)
        liga = lambda **r: self.assertEqual(self.pede("PUT", "/api/config", dict(self.pede("GET", "/api/estado")[1]["config"], repor=r))[0], 200)  # noqa: E731
        self.assertEqual(self.sair({"local": "Clínica Aurora"})[0], 401)
        liga(sair=True)
        self.assertIsNone(self.arquivo(), "sem a chave do Google, nada é oferecido")
        st, r = self.sair({"local": "Clínica Aurora"})
        self.assertEqual((st, r["erro"]), (401, "O EconomIA recusou. Lá, ligue Mais › Configurações › Integrações › Mais fontes de preço › Google Places › Hora de sair do CronologIA."))
        self.assertNotIn("sair", self.pede("GET", "/api/integracoes")[1]["google"])
        self.assertEqual(self.pede("PUT", "/api/integracoes", {"google": {"key": "chave-google"}})[0], 200)
        a = self.arquivo()
        self.assertEqual((a["sair"], a["compras_de"]), ("/api/integracao/sair", []), "a chave guardada já oferece")
        self.assertNotIn("chave-google", json.dumps(a), "a chave do Google fica aqui")
        st, r = self.sair({"local": "Clínica Aurora"})
        self.assertEqual((st, r["minutos"], r["lugar"]), (200, 35, "Clínica Aurora"))
        self.assertEqual(self.pede("GET", "/api/integracoes")[1]["google"]["sair"]["usadas"], 1)
        self.assertEqual(self.sair({"local": "x"})[0], 400)
        self.assertEqual(self.sair(["x"])[0], 400)
        self.assertEqual(self.sair({"local": "Clínica Aurora"}, chave="errada")[0], 401)
        liga()
        self.assertIsNone(self.arquivo(), "desligada, o arquivo some")
        liga(sair=True)
        self.assertEqual(self.pede("PUT", "/api/integracoes", {"google": None})[0], 200)
        self.assertIsNone(self.arquivo(), "sem a chave, também")
