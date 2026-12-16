"""1.21.0: sensor.economia_melhor_loja (onde a lista toda sai mais barata) e binary_sensor.economia_oferta (uma oferta
de um item da lista), com o Home Assistant falso. 1.124.0 (a revisão _revisao/sensores.md; o dono: «pode seguir em todas
sim»): o sensor.economia_hora_de_repor (SE-EC1), o sensor.economia_gasolina (SE-EC2) e a volta dos sensores depois de o
Home Assistant reiniciar (SE-VA2, o rodada_sensores)."""
import unittest
from datetime import datetime, timedelta

from apoio import Cenario, categoria

LISTA = [{"produto": "Arroz 5 kg", "qtd": 2}, {"produto": "Café Pilão 500 g"}, {"produto": "Detergente"}, {"produto": "Sem preço"}]


def ofertas_json(**mais):
    mercados = categoria("mercados", [("giassi", "Giassi", 0.8), ("bistek", "Bistek", 1.5), ("longe", "Longe", 9.0)], ofertas=[
        {"id": "g-cafe", "rede": "giassi", "produto": "Café Pilão 500 g", "preco_normal": 20.0, "preco_oferta": 15.0, "tipo": "promo", "valido_ate": "2099-12-31"},
        {"id": "b-arroz", "rede": "bistek", "produto": "Arroz tipo 1 5 kg", "preco_normal": 30.0, "preco_oferta": 27.0, "tipo": "promo"},
        {"id": "b-leite", "rede": "bistek", "produto": "Leite integral", "preco_normal": 6.0, "preco_oferta": 4.0, "tipo": "promo"}])
    online = categoria("online", [("mercadolivre", "Mercado Livre", None)])
    d = {"versao": 2, "gerado_em": "2026-11-09T08:00:00-03:00", "categorias": [mercados, online], "lista": [
        {"produto": "Arroz 5 kg", "precos": {"giassi": 25.0, "bistek": 28.0, "longe": 10.0, "mercadolivre": {"preco": 5.0, "frete": 0}}},
        {"produto": "Café Pilão 500 g", "precos": {"giassi": 18.0, "bistek": {"preco": 19.0, "clube": 16.0}}},
        {"produto": "Detergente", "precos": {"bistek": 2.5}}]}
    d.update(mais)
    return d


class MelhorLoja(Cenario):
    def estados(self, **cfg):
        self.config(lista=LISTA, categorias=["mercados", "online"], **cfg)
        self.ofertas(ofertas_json())
        return self.S.estados_lista()

    def test_a_loja_com_mais_itens_e_o_menor_total(self):
        m = self.estados()["sensor.economia_melhor_loja"]
        a = m["attributes"]
        self.assertEqual(m["state"], "Bistek", "tem os três itens com preço; o Giassi, só dois")
        self.assertEqual((a["total"], a["itens"], a["faltam"], a["tipo"], a["distancia_km"]), (77.5, 3, 1, "Mercado", 1.5), "2 × 28 + 19 + 2,50")
        self.assertEqual(a["economia"], 0, "mais caro que a média nos dois que o Giassi também tem")
        self.assertEqual(a["segunda"], {"loja": "Giassi", "total": 68.0, "itens": 2})
        self.assertEqual(a["atualizado"], "2026-11-09T08:00:00-03:00")

    def test_socio_do_clube_e_loja_longe_ou_online_ficam_de_fora(self):
        a = self.estados(clubes=["bistek"])["sensor.economia_melhor_loja"]["attributes"]
        self.assertEqual(a["total"], 74.5, "o café com o preço do clube")
        self.assertEqual(a["segunda"]["loja"], "Giassi", "a loja a 9 km (fora do raio) e o Mercado Livre não contam")

    def test_sem_preco_nenhum(self):
        self.config(lista=[{"produto": "Nada"}])
        self.ofertas({"categorias": [], "lista": []})
        m = self.S.estados_lista()["sensor.economia_melhor_loja"]
        self.assertEqual((m["state"], m["attributes"]["itens"], m["attributes"]["faltam"]), ("unknown", 0, 1))
        self.assertEqual(self.S.estados_lista()["binary_sensor.economia_oferta"]["state"], "off")


class OfertaDaLista(Cenario):
    def test_oferta_que_bate_com_um_item(self):
        self.config(lista=LISTA, categorias=["mercados", "online"])
        self.ofertas(ofertas_json())
        o = self.S.estados_lista()["binary_sensor.economia_oferta"]
        a = o["attributes"]
        self.assertEqual((o["state"], a["itens"], a["maior_desconto"], a["icon"]), ("on", 2, 25, "mdi:sale"))
        self.assertEqual(a["ofertas"][0], {"item": "Café Pilão 500 g", "produto": "Café Pilão 500 g", "loja": "Giassi", "preco": 15.0,
                                           "preco_normal": 20.0, "desconto": 25, "valido_ate": "2099-12-31"})
        self.assertEqual([x["item"] for x in a["ofertas"]], ["Café Pilão 500 g", "Arroz 5 kg"], "o leite não está na lista")

    def test_escondida_nao_conta(self):
        self.config(lista=[{"produto": "Café Pilão 500 g"}], ocultas=["g-cafe"])
        self.ofertas(ofertas_json())
        self.assertEqual(self.S.estados_lista()["binary_sensor.economia_oferta"]["state"], "off")


class Publicar(Cenario):
    def test_liga_publica_os_dois_e_desliga_tira(self):
        S, ha = self.S, self.ha
        self.config(lista=LISTA, sensores=True)
        self.ofertas(ofertas_json())
        S.publica_sensores_lista()
        self.assertEqual(ha.estados["sensor.economia_melhor_loja"]["state"], "Bistek")
        self.assertEqual(ha.estados["binary_sensor.economia_oferta"]["state"], "on")
        n = len(ha.pedidos_de("/states/sensor.economia_melhor_loja", "POST"))
        S.publica_sensores_lista()
        self.assertEqual(len(ha.pedidos_de("/states/sensor.economia_melhor_loja", "POST")), n, "nada mudou: não manda de novo")
        S._sensores_lista["em"] -= 901
        S.publica_sensores_lista()
        self.assertEqual(len(ha.pedidos_de("/states/sensor.economia_melhor_loja", "POST")), n + 1, "a cada 15 minutos, de novo")
        self.config(lista=LISTA, sensores=False)
        S.publica_sensor_uso()
        self.assertNotIn("sensor.economia_melhor_loja", ha.estados)
        self.assertNotIn("binary_sensor.economia_oferta", ha.estados)

    def test_desligado_ou_sem_home_assistant_nao_publica(self):
        S, ha = self.S, self.ha
        self.config(lista=LISTA)
        S.publica_sensores_lista()
        S.token_ha = lambda: None
        self.config(lista=LISTA, sensores=True)
        S.publica_sensores_lista()
        self.assertFalse(ha.pedidos_de("/states/sensor.economia_melhor_loja"))

    def test_home_assistant_fora_avisa_uma_vez(self):
        S = self.S
        self.config(lista=LISTA, sensores=True)
        S.HA_API = "http://127.0.0.1:9/api"
        S.publica_sensores_lista()
        S.publica_sensores_lista()
        self.assertEqual(len([m for m in self.log if m.startswith("sensores da lista:")]), 1)
        self.assertIsNone(S._sensores_lista["sig"])


def dia(S, k):
    """Hoje mais k dias (AAAA-MM-DD), pelo hoje do app."""
    return (datetime.strptime(S.hoje_br(), "%Y-%m-%d") + timedelta(days=k)).date().isoformat()


class HoraDeRepor(Cenario):
    def reposicao(self, S):
        return [{"nome": "Papel-toalha", "cada": 7, "unidade": "dia", "desde": dia(S, -10)},  # na hora desde 3 dias atrás
                {"nome": "Detergente", "cada": 7, "unidade": "dia", "desde": dia(S, -10)},  # na hora, mas já na lista
                {"nome": "Água sanitária", "cada": 1, "unidade": "semana", "desde": dia(S, -7)},  # na hora hoje
                {"nome": "Sabão em pó", "cada": 7, "unidade": "dia", "desde": dia(S, -3)},  # volta em 4 dias
                {"nome": "Esponja", "cada": 1, "unidade": "mes", "desde": dia(S, -1)}]  # volta em um mês: fora

    def test_os_da_reposicao_na_hora_que_nao_estao_na_lista(self):
        S = self.S
        self.config(lista=[{"produto": "Detergente"}], reposicao=self.reposicao(S))
        self.ofertas({"categorias": [], "lista": []})
        e = S.estados_lista()[S.SENSOR_REPOR]
        a = e["attributes"]
        self.assertEqual(e["state"], 2)
        self.assertEqual(a["itens"], [{"nome": "Papel-toalha", "desde": dia(S, -3)}, {"nome": "Água sanitária", "desde": dia(S, 0)}])
        self.assertEqual(a["proximos_7_dias"], [{"nome": "Sabão em pó", "quando": dia(S, 4)}])
        self.assertEqual((a["friendly_name"], a["unit_of_measurement"], a["state_class"], a["icon"]),
                         ("EconomIA: hora de repor", "itens", "measurement", "mdi:cart-arrow-down"))
        self.assertEqual(S.dados_graficos(S.ler_config())["hora_de_repor"], 2, "a mesma conta do indicadores hora_de_repor")

    def test_reposicao_vazia(self):
        self.config()
        e = self.S.estado_hora_de_repor(self.S.ler_config())
        self.assertEqual((e["state"], e["attributes"]["itens"], e["attributes"]["proximos_7_dias"], e["attributes"]["icon"]), (0, [], [], "mdi:cart-check"))


class Gasolina(Cenario):
    def serie(self, meses):
        self.S.gravar_json(self.S.COMB_MES, {"versao": 1, "cidade": "Cidade Exemplo", "uf": "SC", "meses": meses})

    def test_o_preco_o_etanol_e_a_variacao(self):
        S = self.S
        mes = S.hoje_br()[:7]
        a, m = int(mes[:4]), int(mes[5:])
        antes = f"{a - (m == 1):04d}-{(m - 2) % 12 + 1:02d}"
        self.serie({antes: {"gasolina": [6.0, 10]}, mes: {"gasolina": [6.2, 10], "etanol": [4.2, 8]}})
        self.config()
        e = S.estados_lista()[S.SENSOR_GASOLINA]
        a = e["attributes"]
        self.assertEqual((e["state"], a["etanol"], a["abasteca_com"], a["variacao_mes"]), (6.2, 4.2, "etanol", 3.3), "o etanol a 68% da gasolina")
        self.assertEqual((a["friendly_name"], a["unit_of_measurement"], a["state_class"]), ("EconomIA: gasolina", "R$/L", "measurement"))
        self.assertNotIn("device_class", a, "o monetary não aceita por litro")
        self.serie({mes: {"gasolina": [6.0, 10], "etanol": [4.5, 8]}})
        a = S.estado_gasolina()["attributes"]
        self.assertEqual((a["abasteca_com"], a["variacao_mes"]), ("gasolina", None), "75%: gasolina; sem o mês de antes, sem a variação")

    def test_sem_preco_e_sem_os_postos(self):
        S = self.S
        self.config()
        e = S.estado_gasolina()
        self.assertEqual((e["state"], e["attributes"]["etanol"], e["attributes"]["abasteca_com"]), ("unknown", None, None))
        self.serie({dia(S, -70)[:7]: {"gasolina": [5.8, 3]}, S.hoje_br()[:7]: {"gasolina": [6.0, 3]}})
        self.assertIsNone(S.estado_gasolina()["attributes"]["variacao_mes"], "o mês de antes sem preço: sem a variação")
        self.config(postos=False)
        self.assertNotIn(S.SENSOR_GASOLINA, S.estados_lista())

    def test_desligar_os_postos_tira_do_home_assistant(self):
        S, ha = self.S, self.ha
        self.config(sensores=True)
        S.publica_sensores_lista()
        self.assertIn(S.SENSOR_GASOLINA, ha.estados)
        self.config(sensores=True, postos=False)
        S.publica_sensores_lista()
        self.assertNotIn(S.SENSOR_GASOLINA, ha.estados)
        n = len(ha.pedidos_de("/states/" + S.SENSOR_GASOLINA, "DELETE"))
        S._sensores_lista["em"] -= 901
        S.publica_sensores_lista()
        self.assertEqual(len(ha.pedidos_de("/states/" + S.SENSOR_GASOLINA, "DELETE")), n, "já tirado: não pede de novo")
        S.publica_sensores_lista(forcar=True)
        self.assertEqual(len(ha.pedidos_de("/states/" + S.SENSOR_GASOLINA, "DELETE")), n + 1, "forçado: o que ficou de antes")


class Volta(Cenario):
    """SE-VA2: o Home Assistant que reiniciou esquece os sensores; o laço confere a cada 5 minutos."""

    def test_um_sumido_manda_todos_de_novo(self):
        S, ha = self.S, self.ha
        self.config(lista=LISTA, sensores=True)
        self.ofertas(ofertas_json())
        S.publica_sensor_uso()
        S.rodada_sensores(agora=1000.0)
        self.assertEqual(S.sensores_mandados(), sorted(S.SENSORES_LISTA + (S.SENSOR_USO,)))
        ha.estados.clear()  # o Home Assistant reiniciou
        S.rodada_sensores(agora=1100.0)
        self.assertEqual(ha.estados, {}, "antes dos 5 minutos: nem pergunta")
        S.rodada_sensores(agora=1400.0)
        self.assertTrue(ha.pedidos_de("/states/binary_sensor.economia_oferta", "GET"), "pergunta pelo primeiro, em ordem alfabética")
        for ent in S.SENSORES_LISTA + (S.SENSOR_USO,):
            self.assertIn(ent, ha.estados, f"{ent} volta na hora")

    def test_o_que_existe_ou_fora_do_ar_nao_manda(self):
        S, ha = self.S, self.ha
        self.config(lista=LISTA, sensores=True)
        S.rodada_sensores(agora=1000.0)
        n = len(ha.pedidos_de("/states/sensor.economia_melhor_loja", "POST"))
        S.rodada_sensores(agora=1400.0)
        self.assertEqual(len(ha.pedidos_de("/states/sensor.economia_melhor_loja", "POST")), n, "está lá: nada muda")
        S.HA_API = "http://127.0.0.1:9/api"
        S.rodada_sensores(agora=1800.0)  # fora do ar: a volta seguinte vê
        self.assertEqual(len(ha.pedidos_de("/states/sensor.economia_melhor_loja", "POST")), n)

    def test_sem_nada_mandado_ou_sem_home_assistant_nao_pergunta(self):
        S, ha = self.S, self.ha
        self.config(lista=LISTA)
        S.rodada_sensores(agora=1000.0)
        S.token_ha = lambda: None
        S.rodada_sensores(agora=2000.0)
        self.assertFalse([p for p in ha.pedidos_de("/states/sensor.economia_melhor_loja")])

    def test_desligar_esquece_os_mandados(self):
        S = self.S
        self.config(lista=LISTA, sensores=True)
        S.publica_sensor_uso()
        self.assertTrue(S.sensores_mandados())
        self.config(lista=LISTA, sensores=False)
        S.publica_sensor_uso()
        self.assertEqual(S.sensores_mandados(), [])


if __name__ == "__main__":
    unittest.main()
