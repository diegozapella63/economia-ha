"""server.py: o que o servidor faz com pedidos fora do comum (o HEAD numa rota da API, o byte nulo, o corpo vazio, o
tamanho que não é número, o corpo grande demais) e com as respostas (o gzip, o Vary) e a gravação dos arquivos (o
temporário que não sobra, uma vez por arquivo, a pasta no cartão)."""
import gzip
import http.client
import json
import os
import socket
import time
from unittest import mock

from test_api_rotas import Rotas


def bruto(porta, pedido):
    """O pedido escrito à mão: o urllib não deixa mandar um byte nulo nem um Content-Length que não é número."""
    with socket.create_connection(("127.0.0.1", porta), timeout=10) as s:
        s.sendall(pedido)
        dados = b""
        while True:
            parte = s.recv(65536)
            if not parte:
                return dados
            dados += parte


class TestHttpRobusto(Rotas):
    def cru(self, metodo, caminho, cab=None):
        """O pedido sem ler o JSON: o HEAD não tem corpo e o gzip chega comprimido."""
        c = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=20)
        c.request(metodo, caminho, headers=cab or {})
        r = c.getresponse()
        self.cab, d = r.headers, r.read()
        c.close()
        return r.status, d

    def test_head_numa_rota_da_api_e_405(self):
        st, d = self.cru("HEAD", "/api/estado")
        self.assertEqual((st, self.cab.get("Allow"), d), (405, "GET, POST", b""), "o GET inteiro não roda à toa")
        st, d = self.cru("HEAD", "/")
        self.assertEqual((st, d), (200, b""), "na página, o HEAD vale")
        self.assertGreater(int(self.cab["Content-Length"]), 0)

    def test_o_byte_nulo_no_caminho_nao_derruba(self):
        r = bruto(self.porta, b"GET /fonts/a\x00.woff2 HTTP/1.0\r\nConnection: close\r\n\r\n")
        self.assertTrue(r.startswith(b"HTTP/1.0 404"), r[:60])

    def test_o_vary_tambem_na_resposta_pequena(self):
        st, d = self.pede("GET", "/api/nada", cab={"Accept-Encoding": "gzip"})
        self.assertEqual(st, 404)
        self.assertEqual(self.cab.get("Vary"), "Accept-Encoding")
        self.assertIsNone(self.cab.get("Content-Encoding"), "menos de 1 KB vai sem comprimir")

    def test_o_json_vai_no_gzip_rapido(self):
        with mock.patch.object(self.S.gzip, "compress", wraps=gzip.compress) as comp:
            st, d = self.cru("GET", "/api/estado", cab={"Accept-Encoding": "gzip"})
        self.assertEqual((st, self.cab.get("Content-Encoding"), self.cab.get("Vary")), (200, "gzip", "Accept-Encoding"))
        self.assertIn("lista", json.loads(gzip.decompress(d))["config"])
        self.assertEqual(comp.call_args.kwargs.get("compresslevel"), 1, "o que muda a cada pedido, no nível 1")

    def test_o_tamanho_do_pedido(self):
        self.assertEqual(self.pede("PUT", "/api/config", bruto=b""), (400, {"erro": "O pedido veio vazio."}))
        r = bruto(self.porta, b"PUT /api/config HTTP/1.0\r\nContent-Length: -3\r\nConnection: close\r\n\r\n")
        self.assertTrue(r.startswith(b"HTTP/1.0 400"), r[:60])
        self.assertIn("Tamanho do pedido inválido.".encode(), r)
        # o corpo grande de verdade é lido e jogado fora: quem mandou recebe o 413
        c = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=20)
        c.request("PUT", "/api/config", body=b"x" * (self.S.MAX_BODY + 10), headers={"Content-Type": "application/json"})
        r = c.getresponse()
        self.assertEqual((r.status, json.loads(r.read())), (413, {"erro": "O pedido é grande demais."}))
        c.close()

    def test_quem_so_diz_o_tamanho_nao_prende_o_servidor(self):
        with mock.patch.object(self.S.Painel, "ESPERA_DESCARTE", 0.2):
            inicio = time.monotonic()
            st, d = self.so_tamanho("PUT", "/api/config", self.S.MAX_BODY + 1)
        self.assertEqual((st, d), (413, {"erro": "O pedido é grande demais."}))
        self.assertLess(time.monotonic() - inicio, 5, "espera só o prazo, não os 15 s da conexão")
        st, d = self.so_tamanho("PUT", "/api/config", 65 * 1024 * 1024)
        self.assertEqual(st, 413, "mais de 64 MB: nem tenta ler, fecha a conexão")


class TestGravar(Rotas):
    def setUp(self):
        super().setUp()
        self.dir_r = os.path.join(self.pasta, "robusto")  # dentro da pasta do Cenario, que o tearDown apaga
        os.makedirs(self.dir_r, exist_ok=True)
        self.arq = os.path.join(self.dir_r, "x.json")

    def test_a_gravacao_que_falha_nao_deixa_o_temporario(self):
        self.S.gravar_json(self.arq, {"a": 1})
        with mock.patch.object(self.S.os, "replace", side_effect=OSError("cheio")):
            with self.assertRaises(OSError):
                self.S.gravar_json(self.arq, {"a": 2})
        self.assertEqual(os.listdir(self.dir_r), ["x.json"], "nenhum .tmp sobra")
        with open(self.arq, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"a": 1}, "o de antes fica inteiro")

    def test_o_windows_que_nega_a_troca_tenta_de_novo(self):
        """1.142.0: o arquivo aberto por outro programa (no Windows, o os.replace dá PermissionError): tenta de novo até
        1 s; negando sempre, o erro sobe e o de antes fica inteiro."""
        S, real = self.S, os.replace
        S.gravar_json(self.arq, {"a": 1})
        vezes = []

        def nega_duas(a, b):
            vezes.append(1)
            if len(vezes) <= 2:
                raise PermissionError(13, "Acesso negado")
            return real(a, b)
        with mock.patch.object(S.os, "replace", side_effect=nega_duas), mock.patch.object(S.time, "sleep") as dorme:
            S.gravar_json(self.arq, {"a": 2})
        self.assertEqual(len(vezes), 3)
        self.assertEqual(dorme.call_count, 2)
        with open(self.arq, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"a": 2}, "gravou na terceira")
        with mock.patch.object(S.os, "replace", side_effect=PermissionError(13, "Acesso negado")) as troca, \
                mock.patch.object(S.time, "sleep"):
            with self.assertRaises(PermissionError):
                S.gravar_json(self.arq, {"a": 3})
        self.assertEqual(troca.call_count, 20, "desiste depois de 20 vezes")
        self.assertEqual(os.listdir(self.dir_r), ["x.json"], "nenhum .tmp sobra")
        with open(self.arq, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"a": 2})

    def test_uma_trava_por_arquivo(self):
        S = self.S
        a = S._trava_do_arquivo(self.arq)
        self.assertIs(a, S._trava_do_arquivo(os.path.join(self.dir_r, "..", "robusto", "x.json")))
        self.assertIsNot(a, S._trava_do_arquivo(os.path.join(self.dir_r, "y.json")))

    def test_firmar_a_pasta_nunca_derruba(self):
        S = self.S
        with mock.patch.object(S.os, "open", side_effect=OSError("pasta")):
            self.assertIsNone(S._firmar_pasta(self.dir_r))
        with mock.patch.object(S.os, "open", return_value=99), mock.patch.object(S.os, "fsync", side_effect=OSError("x")), \
                mock.patch.object(S.os, "close") as fechar:
            S._firmar_pasta(self.dir_r)
        fechar.assert_called_once_with(99)
