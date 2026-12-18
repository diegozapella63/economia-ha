"""1.109.0 (o dono, em Mais › Reposição: "Se tem a foto você mostra aqui?"): a foto do consumível do InventarIA na linha da
Reposição. O InventarIA de mentira (o do test_reposicao) diz `foto: true` e dá a miniatura (bytes inventados que começam como
um JPEG); o EconomIA guarda em /data/fotos-rep por um dia e manda pela rota dele. Nomes inventados."""
import json
import os
import time

from test_api_rotas import Rotas
from test_reposicao import InventarioFalso

JPG = b"\xff\xd8\xff\xe0" + b"miniatura inventada " * 20


class FotoReposicao(Rotas):
    def setUp(self):
        super().setUp()
        self.inv = InventarioFalso()
        self.inv.fotos = {"c1": JPG}
        pasta = os.path.join(self.S.SHARE_CASA, "inventario")
        os.makedirs(pasta, exist_ok=True)
        self.integracao = os.path.join(pasta, "integracao.json")
        with open(self.integracao, "w", encoding="utf-8") as f:
            json.dump({"url": "http://127.0.0.1:9", "ip_url": self.inv.url, "chave": self.inv.chave}, f)
        self.config(repor={"inventario": True})

    def tearDown(self):
        self.inv.fecha()
        super().tearDown()

    def fotos_pedidas(self):
        return [p for p in self.inv.pedidos if p[0].endswith("/foto")]

    def envelhece(self, arq, horas=25):
        os.utime(arq, (time.time() - horas * 3600,) * 2)

    def test_o_foto_da_lista(self):
        self.inv.resposta = (200, {"versao": "1.179.2", "ligado": True, "consumiveis": [
            {"id": "c1", "nome": "Sabão Coral", "categoria": "Limpeza", "foto": True},
            {"id": "c2", "nome": "Ração Rex", "categoria": "", "foto": False},
            {"id": "c/3", "nome": "Café Sol 500 g", "categoria": "", "foto": True},
            {"id": "c4", "nome": "Pilhas AA", "foto": "sim"}]})
        self.assertEqual(self.S.reposicao_fontes()["inventario"]["itens"], [
            {"nome": "Sabão Coral", "detalhe": "Limpeza", "foto": "c1", "id": "c1"}, {"nome": "Ração Rex", "detalhe": "", "id": "c2"},
            {"nome": "Café Sol 500 g", "detalhe": ""}, {"nome": "Pilhas AA", "detalhe": "", "id": "c4"}],
            "o id de lá na foto, só com foto: true e um id limpo; 1.134.0: o id limpo também sozinho, para abrir a ficha")

    def test_a_miniatura_guardada_por_um_dia(self):
        S = self.S
        self.assertEqual(S.foto_inventario("c1"), JPG)
        arq = os.path.join(self.pasta, "fotos-rep", "c1.jpg")
        self.assertTrue(os.path.isfile(arq))
        self.assertEqual(self.fotos_pedidas(), [("/api/integracao/consumiveis/c1/foto", "Bearer chave-inv", "EconomIA")], "pelo endereço que responde, com a chave")
        self.assertEqual(S.foto_inventario("c1"), JPG)
        self.assertEqual(len(self.fotos_pedidas()), 1, "guardada: não pede de novo")
        # velha: pede de novo; com o InventarIA sem responder, a velha
        self.envelhece(arq)
        self.inv.fotos = {"c1": JPG + b"nova"}
        self.assertEqual(S.foto_inventario("c1"), JPG + b"nova")
        self.envelhece(arq)
        self.inv.resposta_foto = (500, {"error": "Erro interno."})
        self.assertEqual(S.foto_inventario("c1"), JPG + b"nova", "sem resposta, a guardada")
        # o que não é JPEG ou é grande demais não fica
        for ruim in (b"<html>nada</html>", b"\xff\xd8" + b"0" * S.FOTO_REP_MAX):
            self.inv.resposta_foto = (200, ruim)
            self.assertIsNone(S.foto_inventario("c2"))
            self.assertFalse(os.path.exists(os.path.join(self.pasta, "fotos-rep", "c2.jpg")))
        # a foto saiu no InventarIA (404): a guardada sai
        self.inv.resposta_foto, self.inv.fotos = None, {}
        self.envelhece(arq)
        self.assertIsNone(S.foto_inventario("c1"))
        self.assertFalse(os.path.exists(arq))
        # um id torto nem pergunta
        n = len(self.fotos_pedidas())
        for torto in ("", None, "../c1", "c 1", "x" * 65):
            self.assertIsNone(S.foto_inventario(torto), torto)
        self.assertEqual(len(self.fotos_pedidas()), n)

    def test_as_velhas_de_quem_saiu_e_sem_o_inventario(self):
        S = self.S
        os.makedirs(os.path.join(self.pasta, "fotos-rep"))
        velha, nova = (os.path.join(self.pasta, "fotos-rep", n) for n in ("c9.jpg", "c8.jpg"))
        for arq in (velha, nova):
            with open(arq, "wb") as f:
                f.write(JPG)
        self.envelhece(velha, 31 * 24)
        self.assertEqual(S.foto_inventario("c1"), JPG)
        self.assertEqual((os.path.exists(velha), os.path.exists(nova)), (False, True), "um mês sem ser pedida: sai")
        # sem o InventarIA na casa (ou sem a chave): nada
        os.remove(self.integracao)
        self.assertIsNone(S.foto_inventario("c2"))

    def test_a_rota_da_pagina(self):
        st, d = self.pede("GET", "/api/reposicao/foto?id=c1")
        self.assertEqual((st, self.cab["Content-Type"], d), (200, "image/jpeg", JPG))
        self.assertIn("max-age=3600", self.cab["Cache-Control"])
        self.assertEqual(self.pede("GET", "/api/reposicao/foto?id=c2"), (404, {"erro": "Sem foto."}))
        self.assertEqual(self.pede("GET", "/api/reposicao/foto")[0], 404)
        self.config(repor={"inventario": False})
        self.assertEqual(self.pede("GET", "/api/reposicao/foto?id=c1")[0], 404, "a chave desligada: nada (nem a guardada)")
