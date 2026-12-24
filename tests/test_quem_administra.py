"""1.145.0 (o combinado dos 8 apps; o dono: "sim para todos"): só quem administra o Home Assistant importa, restaura e apaga tudo.
O servidor confere antes de olhar o que veio; exportar, criar backup, limpar a lista e gravar continuam para todos. A casa
inventada: a Ana administra, o Beto não. A tela está no e2e/ec_quem_administra.py."""
import base64
import glob
import http.client
import json
import os
from unittest import mock

import test_api_rotas as rotas

CASA = [{"id": "u-ana", "is_owner": True, "group_ids": ["system-admin"]}, {"id": "u-beto", "is_owner": False, "group_ids": ["system-users"]}]
SO = "Só quem administra o Home Assistant "


class SoQuemAdministra(rotas.Rotas):
    def setUp(self):
        super().setUp()
        self.ha.usuarios = CASA

    def como(self, quem, metodo, caminho, corpo=None):
        return self.pede(metodo, caminho, corpo, cab={"X-Remote-User-Id": quem})

    def casa(self):
        cfg = self.S.ler_config()
        return [i["produto"] for i in cfg.get("lista") or []], int(cfg.get("rev") or 0), sorted(glob.glob(os.path.join(self.S.VERSOES, "*")))

    def test_so_quem_administra_importa_restaura_e_apaga(self):
        S = self.S
        cfg = S.ler_config()
        self.assertEqual(self.como("u-beto", "PUT", "/api/config", dict(cfg, lista=cfg["lista"] + [{"produto": "Arroz de Exemplo"}]))[0], 200, "gravar é de todos")
        st, d = self.como("u-beto", "POST", "/api/backup")
        self.assertEqual(st, 200, "criar o backup é de todos")
        backup = d["backups"][0]["nome"]
        st, planilha = self.como("u-beto", "GET", "/api/exportar/lista.xlsx")
        self.assertEqual((st, planilha[:2]), (200, b"PK"), "e exportar também")
        st, d = self.como("u-beto", "POST", "/api/versoes/guardar", {"motivo": "limpar"})
        self.assertEqual(st, 200, "e a cópia de antes de limpar a lista")
        versao = d["nome"]
        self.assertEqual([c for c in self.ha.ws_comandos if c["type"] == "config/auth/list"], [], "sem perguntar nada ao Home Assistant")
        cfg = S.ler_config()
        S.gravar_config(dict(cfg, lista=[{"produto": "Depois"}], rev=int(cfg.get("rev") or 0) + 1))
        antes, xlsx = self.casa(), base64.b64encode(planilha).decode()
        pedidos = (("POST", "/api/importar/planilha", {"xlsx": xlsx}, "importa dados."), ("POST", "/api/importar/planilha", {"xlsx": "isto não é base64!"}, "importa dados."),
                   ("POST", "/api/importar/planilha", {"xlsx": "A" * (5 << 20)}, "importa dados."), ("POST", "/api/versoes/guardar", {"motivo": "importar"}, "importa dados."),
                   ("PUT", "/api/config", dict(S.ler_config(), lista=[], importar=True), "importa dados."), ("POST", "/api/versoes/restaurar", {"nome": versao}, "restaura uma cópia."),
                   ("POST", "/api/versoes/restaurar", {}, "restaura uma cópia."), ("POST", "/api/backup/restaurar", {"nome": backup}, "restaura uma cópia."),
                   ("POST", "/api/zerar", None, "apaga tudo."), ("POST", "/api/zerar", {}, "apaga tudo."))
        for quem in ("u-beto", "u-que-saiu"):
            for metodo, caminho, corpo, fim in pedidos:
                with self.subTest(quem=quem, caminho=caminho, corpo=str(corpo)[:40]):
                    self.assertEqual((self.como(quem, metodo, caminho, corpo), self.casa()), ((403, {"erro": SO + fim, "codigo": "so_adm"}), antes))
        # sem a resposta do Home Assistant, ninguém apaga na dúvida
        nao_sei = {"erro": "Não consegui conferir quem administra o Home Assistant. Espere um pouco e tente de novo.", "codigo": "so_adm"}
        self.ha.ws_aceita = False
        for metodo, caminho, corpo, _ in pedidos:
            self.assertEqual(self.como("u-ana", metodo, caminho, corpo), (503, nao_sei), caminho)
        self.ha.ws_aceita, self.ha.usuarios = True, None  # ele responde que não conhece o pedido
        self.assertEqual(self.como("u-ana", "POST", "/api/zerar"), (503, nao_sei))
        self.assertEqual(self.casa(), antes)
        self.ha.usuarios = CASA
        nomes = ["Leite integral", "Café Pilão 500 g", "Arroz de Exemplo"]
        self.assertEqual([i["produto"] for i in self.como("u-ana", "POST", "/api/importar/planilha", {"xlsx": xlsx})[1]["lista"]], nomes)
        self.assertTrue(self.como("u-ana", "POST", "/api/versoes/guardar", {"motivo": "importar"})[1]["nome"])
        self.assertEqual((self.como("u-ana", "POST", "/api/versoes/restaurar", {"nome": versao})[0], self.casa()[0]), (200, nomes))
        self.assertEqual((self.como("u-ana", "POST", "/api/zerar")[0], self.casa()[0]), (200, []))
        self.assertEqual((self.como("u-ana", "POST", "/api/backup/restaurar", {"nome": backup})[0], self.casa()[0]), (200, nomes))

    def test_sem_ninguem_identificado(self):
        """Sem a pessoa no pedido, só no computador de quem programa (o OFERTAS_ALLOW_ALL dos testes)."""
        with mock.patch.object(self.S, "ALLOW_ALL", False):
            self.assertEqual(self.pede("POST", "/api/zerar"), (403, {"erro": SO + "apaga tudo.", "codigo": "so_adm"}))
        self.assertEqual(len(self.casa()[0]), 2)
        self.assertEqual((self.pede("POST", "/api/zerar")[0], self.casa()[0]), (200, []))

    def test_o_tamanho_do_pedido_que_nao_e_numero(self):
        """A recusa não depende do que veio: com um Content-Length quebrado, a pessoa recebe a mesma frase."""
        c = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=10)
        self.addCleanup(c.close)
        c.putrequest("POST", "/api/importar/planilha")
        c.putheader("Content-Length", "muito")
        c.putheader("X-Remote-User-Id", "u-beto")
        c.endheaders()
        r = c.getresponse()
        self.assertEqual((r.status, json.loads(r.read())["erro"]), (403, SO + "importa dados."))
