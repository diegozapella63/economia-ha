"""1.117.0: de carro, pelo Routes do Google (a chave do Google Places). A ida da casa a cada loja acompanhada
(computeRouteMatrix), guardada por 30 dias e com a casa só resumida; a melhor ordem do Roteiro (computeRoutes com
optimizeWaypointOrder); a recusa (a linha na tela e uma hora sem pedir) e os outros erros (só no registro); o Testar do
Google Places; a ferramenta do CorrerIA e as rotas /api/rotas. Tudo com respostas falsas do Routes."""
import os

from apoio import Cenario, categoria
from test_api_fluxos import Servidor
from test_mapa import BaseMapa

HOJE = "2026-11-02"
LUGAR = {(-23.509, -46.65): (1400, 300), (-23.5, -46.664): (2100, 420), (-23.518, -46.65): (3000, 600)}  # (metros, segundos)
OFERTAS = {"versao": 2, "gerado_em": "2026-11-01T09:00:00-03:00", "categorias": [
    categoria("mercados", [("aurora", "Mercado Aurora", 1.0, {"lat": -23.509, "lon": -46.65}),
                           ("brisa", "Mercado Brisa", 1.5, {"lat": -23.5, "lon": -46.664}),
                           ("cedro", "Mercado Cedro", 2.0, {"lat": -23.518, "lon": -46.65}),
                           ("duna", "Mercado Duna", 1.2)])],  # a Duna sem o lugar no mapa
    "lista": [{"produto": "Café Vale 500 g", "precos": {"aurora": 19.9, "brisa": 18.5, "cedro": 21.0}},
              {"produto": "Arroz Campo 5 kg", "precos": {"aurora": 25.0, "brisa": 27.0}}]}
LISTA = [{"produto": "Café Vale 500 g", "compras": []}, {"produto": "Arroz Campo 5 kg", "compras": []}]
RECUSA = (403, {"error": {"code": 403, "message": "Routes API has not been used in project 1 before or it is disabled.", "status": "PERMISSION_DENIED"}})


class RoutesFalso:
    """As duas rotas do Routes, com a chave conferida; recusa, erro 500 ou a resposta."""

    def __init__(self, lojas):
        self.matrizes, self.rotas, self.estado, self.sem_rota = [], [], "ok", False
        lojas.rotas["/rotas/matriz"], lojas.rotas["/rotas/rota"] = self.matriz, self.rota

    def _confere(self, p):
        if self.estado == "recusa" or p.cabecalhos.get("X-Goog-Api-Key") != "chave-google":
            return RECUSA
        if self.estado == "erro":
            return (500, {"error": {"code": 500}})
        return None

    def matriz(self, p):
        self.matrizes.append((p.json(), p.cabecalhos))
        erro = self._confere(p)
        if erro:
            return erro
        out = []
        for i, d in enumerate(p.json()["destinations"]):
            ll = d["waypoint"]["location"]["latLng"]
            m, s = LUGAR.get((round(ll["latitude"], 3), round(ll["longitude"], 3)), (900, 170))
            e = {"originIndex": 0, "destinationIndex": i, "distanceMeters": m, "duration": f"{s}s", "condition": "ROUTE_EXISTS", "status": {}}
            if self.sem_rota and round(ll["latitude"], 3) == -23.518:
                e = {"destinationIndex": i, "condition": "ROUTE_NOT_FOUND", "status": {}}
            if i == 0:
                del e["destinationIndex"], e["originIndex"]  # o zero vem sem o campo
            out.append(e)
        return out

    def rota(self, p):
        self.rotas.append(p.json())
        erro = self._confere(p)
        if erro:
            return erro
        n = len(p.json()["intermediates"])
        return {"routes": [{"distanceMeters": 7400, "duration": "1500s", "optimizedIntermediateWaypointIndex": list(range(n))[::-1]}]}


class Rotas(Cenario):
    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: HOJE
        self.g = RoutesFalso(self.lojas)
        self.config(lista=LISTA, categorias=["mercados"], correria=True)
        self.ofertas(OFERTAS)
        self.S.grava_segredos({"google": {"key": "chave-google"}})

    def cfg_of(self):
        return self.S.ler_config(), self.S.ler_json(self.S.OFERTAS, {})

    def test_a_ida_de_carro_guardada(self):
        S = self.S
        r = S.rotas_lojas(*self.cfg_of())
        self.assertEqual(r, {"aurora": {"km": 1.4, "min": 5}, "brisa": {"km": 2.1, "min": 7}, "cedro": {"km": 3.0, "min": 10}})
        corpo, cab = self.g.matrizes[0]
        self.assertEqual(corpo["origins"], [{"waypoint": {"location": {"latLng": {"latitude": -23.5, "longitude": -46.65}}}}])
        self.assertEqual(len(corpo["destinations"]), 3, "a loja sem o lugar no mapa não vai")
        self.assertEqual(corpo["travelMode"], "DRIVE")
        self.assertIn("distanceMeters", cab.get("X-Goog-Fieldmask") or cab.get("X-Goog-FieldMask"))
        self.assertEqual(S.rotas_lojas(*self.cfg_of()), r)
        self.assertEqual(len(self.g.matrizes), 1, "guardada: não pede de novo")
        with open(S.ROTAS_ARQ, encoding="utf-8") as f:
            txt = f.read()
        self.assertNotIn("23.5", txt, "a casa entra só resumida")
        self.assertNotIn("46.6", txt)
        if os.name != "nt":
            self.assertEqual(os.stat(S.ROTAS_ARQ).st_mode & 0o777, 0o600)

    def test_sem_rota_de_carro(self):
        S = self.S
        self.g.sem_rota = True
        self.assertNotIn("cedro", S.rotas_lojas(*self.cfg_of()), "sem rota: fica sem os km de carro")
        S.rotas_lojas(*self.cfg_of())
        self.assertEqual(len(self.g.matrizes), 1, "e não pede de novo")

    def test_30_dias_e_outra_casa(self):
        S = self.S
        S.rotas_lojas(*self.cfg_of())
        d = S.ler_json(S.ROTAS_ARQ, {})
        d["lojas"]["brisa"]["em"] = "2026-10-02"  # 31 dias
        S.gravar_json(S.ROTAS_ARQ, d)
        S.rotas_lojas(*self.cfg_of())
        self.assertEqual(len(self.g.matrizes[1][0]["destinations"]), 1, "só a de mais de 30 dias")
        S.CASA_TESTE = "-23.4000,-46.6000"
        S.rotas_lojas(*self.cfg_of())
        self.assertEqual(len(self.g.matrizes[2][0]["destinations"]), 3, "outra casa: tudo de novo")

    def test_sem_chave_nada_sai(self):
        S = self.S
        S.grava_segredos({"google": None})
        self.assertEqual(S.rotas_lojas(*self.cfg_of()), {})
        self.assertIsNone(S.rota_roteiro(*self.cfg_of(), ["aurora", "brisa"]))
        self.assertEqual((self.g.matrizes, self.g.rotas), ([], []))
        self.assertNotIn("De carro", S.usar_ferramenta("roteiro", {}, "Claude"))

    def test_recusa_vira_a_linha_e_pausa(self):
        S = self.S
        self.g.estado = "recusa"
        self.assertEqual(S.rotas_lojas(*self.cfg_of()), {})
        self.assertEqual(S._ROTAS["erro"], S.ROTAS_RECUSA)
        self.assertIn("ative também a Routes API", S.ROTAS_RECUSA)
        self.assertIsNone(S.rota_roteiro(*self.cfg_of(), ["aurora", "brisa"]))
        S.rotas_lojas(*self.cfg_of())
        self.assertEqual((len(self.g.matrizes), len(self.g.rotas)), (1, 0), "uma hora sem pedir depois da recusa")
        t = S.usar_ferramenta("roteiro", {}, "Claude")
        self.assertIn(S.ROTAS_RECUSA, t)
        self.assertNotIn("De carro", t)
        self.assertTrue(any("Routes: O Google recusou o Routes" in str(x) for x in self.log))
        self.assertFalse(any("23.5" in str(x) for x in self.log), "a casa nunca no registro")

    def test_outro_erro_so_no_registro(self):
        S = self.S
        self.g.estado = "erro"
        self.assertEqual(S.rotas_lojas(*self.cfg_of()), {})
        self.assertIsNone(S._ROTAS["erro"])
        self.assertTrue(any("respondeu com erro 500" in str(x) for x in self.log))
        self.assertNotIn("Routes", S.usar_ferramenta("roteiro", {}, "Claude"))
        self.g.estado = "ok"
        self.assertIn("aurora", S.rotas_lojas(*self.cfg_of()), "sem pausa depois de um erro comum")

    def test_a_melhor_ordem(self):
        S = self.S
        r = S.rota_roteiro(*self.cfg_of(), ["aurora", "brisa", "cedro", "duna"])
        self.assertEqual(r, {"ordem": ["cedro", "brisa", "aurora"], "km": 7.4, "min": 25})
        c = self.g.rotas[0]
        self.assertEqual(c["origin"], c["destination"], "ida e volta")
        self.assertEqual((len(c["intermediates"]), c["optimizeWaypointOrder"]), (3, True))
        self.assertEqual(S.rota_roteiro(*self.cfg_of(), ["cedro", "aurora", "brisa"]), r, "a mesma: guardada")
        self.assertEqual(len(self.g.rotas), 1)
        self.assertEqual(S.rota_roteiro(*self.cfg_of(), ["aurora"])["ordem"], ["aurora"])
        self.assertFalse(self.g.rotas[1]["optimizeWaypointOrder"], "uma loja só: nada para ordenar")
        self.assertIsNone(S.rota_roteiro(*self.cfg_of(), ["duna"]), "sem o lugar no mapa")

    def test_a_ferramenta_do_correria(self):
        t = self.S.usar_ferramenta("roteiro", {}, "Claude")
        self.assertIn("De carro, da casa até a loja (só a ida), pelo Google: Mercado Aurora 1,4 km, 5 min; Mercado Brisa 2,1 km, 7 min; "
                      "Mercado Cedro 3 km, 10 min.", t)
        self.assertIn("Para passar nas 3 de menor total, a melhor ordem: Mercado Cedro › Mercado Brisa › Mercado Aurora, 7,4 km e 25 min, "
                      "ida e volta, de carro.", t)
        f = next(x for x in self.S.FERRAMENTAS_CORRERIA if x["nome"] == "roteiro")
        self.assertIn("em que ordem eu passo?", f["descricao"])

    def test_textos(self):
        S = self.S
        self.assertEqual([S._min_txt(m) for m in (5, 60, 75)], ["5 min", "1 h", "1 h 15"])
        self.assertEqual((S._km_txt(3.0), S._km_txt(7.4)), ("3", "7,4"))
        self.assertEqual((S._segundos("90s"), S._segundos(None), S._segundos("x")), (90, 0, 0))


class TestarGoogle(BaseMapa):
    def test_o_testar_pede_o_routes(self):
        S = self.S
        g = RoutesFalso(self.lojas)
        self.com_google()
        base = "Pronta: 1 farmácias a até 1 km, a mais perto é Drogaria Catarina (0,8 km)."
        r = S.testar_google()
        self.assertEqual((r["ok"], r["msg"]), (True, base + " De carro até ela, pelo Routes: 0,9 km, 3 min."))
        self.assertGreaterEqual(r["cota"]["usadas"], 2)
        g.estado = "recusa"
        self.assertEqual(S.testar_google()["msg"], base + " O Routes recusou: ative também a Routes API e inclua na restrição da chave, para os km de carro.")
        g.estado = "erro"
        self.assertEqual(S.testar_google()["msg"], base, "outro erro: a mensagem de antes")
        self.assertEqual(len(g.matrizes), 3, "o Testar pede de novo mesmo depois da recusa")


class RotasPelaAPI(Servidor):
    @classmethod
    def prepara(cls):
        cls.S.gravar_config({"cep": "00000-000", "raio_km": 2, "categorias": ["mercados"], "lista": LISTA})
        cls.S.gravar_json(cls.S.OFERTAS, OFERTAS)
        cls.S.grava_segredos({"google": {"key": "chave-google"}})

    def test_as_rotas(self):
        g = RoutesFalso(self.lojas)
        st, j = self.pede("GET", "/api/rotas")
        self.assertEqual((st, j["ligado"], j["erro"]), (200, True, None))
        self.assertEqual(j["lojas"]["brisa"], {"km": 2.1, "min": 7})
        st, j = self.pede("POST", "/api/rotas/roteiro", {"ids": ["aurora", "brisa"]})
        self.assertEqual((st, j["ordem"], j["km"]), (200, ["brisa", "aurora"], 7.4))
        st, j = self.pede("POST", "/api/rotas/roteiro", {"ids": "aurora"})
        self.assertEqual((st, j), (200, {"erro": None}))
        self.assertEqual(len(g.matrizes), 1)
