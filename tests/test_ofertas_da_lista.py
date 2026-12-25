"""1.151.0, o cartão Ofertas: as ordens do Ordenar por (EC-R03) e o Só o que está na lista (EC-R04). Quais ofertas são um item
da lista quem diz é o servidor (ofertas_na_lista, a regra do Buscar item, a mesma do sensor e do economia_promocoes), na rota
/api/ofertas/da-lista; o economia_ofertas do CorrerIA tem as mesmas ordens e o mesmo filtro. Dados inventados."""
import json
import threading
import unittest
import unittest.mock
import urllib.error
import urllib.request

from apoio import Cenario, categoria


def oferta(oid, produto, preco, normal=None, rede="merc-solaris", **mais):
    return dict({"id": oid, "rede": rede, "produto": produto, "preco_oferta": preco, "preco_normal": normal, "tipo": "promo", "tags": []}, **mais)


OFERTAS = [oferta("cafe", "Café Serra Azul Torrado e Moído 500 g", 15.0, 20.0),
           oferta("leite", "Leite UHT Integral Vale Verde 1 L", 4.5, 5.0),
           oferta("arroz1", "Arroz Branco Doce Lar 1 kg", 6.0, 12.0),
           oferta("arroz5", "Arroz Branco Doce Lar 5 kg", 24.0, 30.0),
           oferta("vinho", "Vinho Tinto Serra Alta 750 ml", 30.0, 60.0, tags=["bebidas"]),
           oferta("clube", "Azeite Doce Lar 500 ml", 20.0, 50.0, tipo="clube"),
           oferta("sem", "Detergente Lume Neutro 500 ml", 2.0)]


class DaLista(Cenario):
    def setUp(self):
        super().setUp()
        self.config(lista=[{"produto": "Café"}, {"produto": "Leite integral"}, {"produto": "Arroz 5 kg"}, {"produto": "Pasta térmica"}])
        self.ofertas({"gerado_em": "2026-12-25T08:00:00", "categorias": [categoria("mercados", [("merc-solaris", "Mercado Solaris", 0.5)], OFERTAS)]})

    def na_lista(self, nomes):
        return self.S.ofertas_na_lista(self.S.ler_config(), self.S.ler_json(self.S.OFERTAS), nomes)

    def test_a_regra_e_a_do_sensor(self):
        S = self.S
        nomes = S.nomes_da_lista(S.ler_config())
        r = self.na_lista(nomes)
        self.assertEqual(r, {"cafe": ["Café"], "leite": ["Leite integral"], "arroz5": ["Arroz 5 kg"]}, "o arroz de 1 kg é outro tamanho")
        achadas, _ = S.ofertas_da_lista(S.ler_config(), S.ler_json(S.OFERTAS))
        self.assertEqual({a["produto"] for a in achadas}, {o["produto"] for o in OFERTAS if o["id"] in r})
        self.assertEqual(self.na_lista(["Café", "Café  ", "", "Café Serra Azul"]), {"cafe": ["Café", "Café Serra Azul"]}, "dois itens numa oferta; o repetido conta uma vez")
        self.assertEqual(self.na_lista([]), {})
        # sem o id, a loja e o produto, como na página
        self.assertEqual(S.id_oferta({"rede": "merc-solaris", "produto": "Café"}), "merc-solaris|Café")

    def test_a_mesma_lista_nao_conta_de_novo(self):
        S = self.S
        with unittest.mock.patch.object(S, "ofertas_do_item", wraps=S.ofertas_do_item) as conta:
            self.na_lista(["Café", "Leite integral"])
            n = conta.call_count
            self.assertEqual(n, 2)
            self.na_lista(["Café", "Leite integral"])
            self.assertEqual(conta.call_count, n, "nada mudou")
            self.assertEqual(self.na_lista(["Café"]), {"cafe": ["Café"]})
            self.assertEqual(self.na_lista(["Vinho tinto", "Café"]), {"vinho": ["Vinho tinto"], "cafe": ["Café"]})
            self.assertEqual(conta.call_count, n + 1, "só o item novo")
            self.config(ocultas=["cafe"], lista=[{"produto": "Café"}])
            self.assertEqual(self.na_lista(["Café"]), {}, "a escondida sai")

    def test_a_rota(self):
        S = self.S
        srv = S.ThreadingHTTPServer(("127.0.0.1", 0), S.Painel)
        threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def pede(corpo):
            req = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/api/ofertas/da-lista", data=json.dumps(corpo).encode(), headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    return r.status, json.loads(r.read())
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read())
        self.assertEqual(pede({"itens": ["Vinho tinto", 3, None]}), (200, {"da_lista": {"vinho": ["Vinho tinto"]}}), "os itens da página, também o que não foi salvo")
        self.assertEqual(pede({"itens": "x"}), (200, {"da_lista": {}}))
        self.assertEqual(pede({}), (200, {"da_lista": {}}))
        self.assertEqual(pede([1])[0], 400)

    def test_o_correria_ordena_e_filtra_como_a_tela(self):
        S = self.S
        usa = lambda **a: S.usar_ferramenta("ofertas", a, "CorrerIA")  # noqa: E731
        nomes = lambda t: [next(o["id"] for o in OFERTAS if o["produto"] in li) for li in t.split("\n")[1:]]  # noqa: E731
        t = usa()
        self.assertIn("as de maior desconto primeiro", t)
        self.assertEqual(nomes(t), ["clube", "arroz1", "vinho", "cafe", "arroz5", "leite", "sem"])
        t = usa(ordem="preco")
        self.assertIn("as de menor preço primeiro", t)
        self.assertEqual(nomes(t), ["sem", "leite", "arroz1", "cafe", "clube", "arroz5", "vinho"])
        self.config(lista=S.ler_config()["lista"], perfil={"interesses": ["bebidas"]})
        self.assertEqual(nomes(usa(ordem="para_voce")), ["cafe", "arroz5", "leite", "vinho", "arroz1", "sem", "clube"],
                         "as da lista, a do interesse, o desconto; a do clube de que a casa não é, no fim")
        self.config(lista=S.ler_config()["lista"], clubes=["merc-solaris"])
        self.assertEqual(nomes(usa(ordem="para_voce"))[3], "clube", "da casa, o clube vale o desconto dele")
        t = usa(so_da_lista=True)
        self.assertTrue(t.startswith("Ofertas da lista (3 de 3, as de maior desconto primeiro"), t)
        self.assertEqual(nomes(t), ["cafe", "arroz5", "leite"])
        self.assertEqual(nomes(usa(so_da_lista=True, ordem="preco")), ["leite", "cafe", "arroz5"])
        self.assertEqual(usa(so_da_lista=True, categoria="farmacias"), "Nenhuma oferta de um item da lista com esse filtro nas lojas acompanhadas.")
        self.config(lista=[{"produto": "Pasta térmica"}])
        self.assertEqual(usa(so_da_lista=True), "Nenhuma oferta de um item da lista nas lojas acompanhadas.")
        with self.assertRaisesRegex(S.ErroFerramenta, "ordem vale: desconto, preco, para_voce"):
            usa(ordem="nome")
        with self.assertRaisesRegex(S.ErroFerramenta, "so_da_lista"):
            usa(so_da_lista="sim")


if __name__ == "__main__":
    unittest.main()
