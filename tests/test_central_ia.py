"""1.119.0: o Claude e o Gemini do CorrerIA nas caixas de seleção das IAs (central_ia.py, igual ao do GerencIA, e o caminho
único do server.py), contra um CorrerIA de mentira em 127.0.0.1:0 (sem rede): o central.json, as caixas com e sem ele e
sem a opção CorrerIA, o corpo e os cabeçalhos, o url e depois o ip_url, cada erro, os anexos (a foto da lista, o encarte, a
nota, a Conversa), a de pesquisar pelo CorrerIA só quando ele pesquisa (1.125.0), a escolhida que saiu (nunca outra no lugar) e o Uso da IA.
Dados inventados."""
import base64
import json
import os
import shutil
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from apoio import APP, Cenario, porta_livre
from ha_falso import estado

import sys
if APP not in sys.path:
    sys.path.insert(0, APP)
import central_ia as C  # noqa: E402

JPG = b"\xff\xd8\xff\xe0" + b"\1" * 300 + b"\xff\xd9"
B64 = "data:image/jpeg;base64," + base64.b64encode(JPG).decode()
USO = {"entrada": 1200, "saida": 300, "custo_usd": 0.0042}
SAIU = "O Claude pelo CorrerIA não está mais disponível. Ligue em Mais › Configurações › Integrações › CorrerIA e confira as Chaves para os apps no CorrerIA."


class CorreriaFalso:
    """O CorrerIA de mentira: responder(corpo) -> (status, json ou bytes, cabeçalhos) ou ("dorme", segundos); guarda os
    pedidos (caminho, cabeçalhos, corpo) em .pedidos."""

    def __init__(self, responder=None):
        self.responder = responder or (lambda corpo: (200, {"data": '{"itens": []}', "ia": corpo["ia"], "modelo": "modelo-x", "uso": USO}, {}))
        self.pedidos = []
        dono = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                corpo = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                dono.pedidos.append((self.path, dict(self.headers), corpo))
                r = dono.responder(corpo)
                if r[0] == "dorme":
                    time.sleep(r[1])
                    r = (200, {"data": "tarde"}, {})
                status, resp, cab = r
                dados = resp if isinstance(resp, bytes) else json.dumps(resp).encode()
                try:
                    self.send_response(status)
                    for k, v in dict({"Content-Type": "application/json"}, **cab).items():
                        self.send_header(k, v)
                    self.send_header("Content-Length", str(len(dados)))
                    self.end_headers()
                    self.wfile.write(dados)
                except OSError:
                    pass  # quem pediu já desistiu (o tempo esgotado)

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.srv.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"
        threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()

    def fechar(self):
        self.srv.shutdown()
        self.srv.server_close()


def central(arq, url, ip_url=None, ia=("correria.claude", "correria.gemini"), rota="/api/central/gerar", pesquisar=False, **extra):
    os.makedirs(os.path.dirname(arq), exist_ok=True)
    nomes = {"correria.claude": "Claude (pelo CorrerIA)", "correria.gemini": "Gemini (pelo CorrerIA)"}
    c = {"versao": 1, "url": url, "ip_url": ip_url, "gerar": dict({"rota": rota}, **({"pesquisar": True} if pesquisar else {})),
         "ia": [{"id": i, "nome": nomes.get(i, i), "modelo": "modelo-" + i[9:]} for i in ia], **extra}
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(c, f)
    return arq


# ---------------------------------------------------------------------------------------------------------------
def com_fala(arq, **mais):
    """O central.json do CorrerIA 1.164.0 com a chave do Gemini: ele também passa a fala para texto."""
    with open(arq, encoding="utf-8") as f:
        c = json.load(f)
    c["transcrever"] = {"id": "correria.gemini", "nome": "Gemini (pelo CorrerIA)", "modelo": "gemini-transcribe-1", "rota": "/api/central/transcrever", **mais}
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(c, f)


class Modulo(unittest.TestCase):
    """central_ia.py sozinho: igual nos apps em Python (como o lib/correria.js dos apps em Node)."""

    def setUp(self):
        pasta = tempfile.mkdtemp(prefix="economia-teste-")
        self.addCleanup(shutil.rmtree, pasta, True)
        self.arq = os.path.join(pasta, "correria", "central.json")
        self.cr = CorreriaFalso()
        self.addCleanup(self.cr.fechar)
        self.logs = []

    def gerar(self, ia="correria.claude", pedido=None, arquivos=(), timeout=5):
        return C.gerar(self.arq, ia, "chave-de-teste-1234", "economia", pedido or {"task_name": "t", "instructions": "i"}, arquivos,
                       timeout=timeout, log=self.logs.append)

    def erro(self, responder, **kw):
        self.cr.responder = responder
        with self.assertRaises(C.Erro) as e:
            self.gerar(**kw)
        return e.exception.codigo, str(e.exception)

    def test_falar_pelo_gemini(self):
        """CorrerIA 1.164.0: o Gemini de lá na Fala para texto: o nome dele, o áudio em base64, o texto e cada erro."""
        pcm = b"\0\1" * 8000
        self.assertEqual((C.fala(None), C.fala(self.arq)), ("", ""), "a opção CorrerIA desligada; sem o arquivo")
        central(self.arq, self.cr.url)
        self.assertEqual(C.fala(self.arq), "", "o CorrerIA antigo, ou sem a chave do Gemini")
        for arq in (None, self.arq):
            with self.assertRaises(C.Erro) as e:
                C.transcrever(arq, "k", "app-x", pcm)
            self.assertEqual((e.exception.codigo, str(e.exception)), ("gone", C.saiu("correria.gemini")))
        com_fala(self.arq, rota="/x?y=1")
        self.assertEqual(C.fala(self.arq), "", "uma rota estranha não vale")
        com_fala(self.arq, nome=" ")
        self.assertEqual(C.fala(self.arq), "Gemini pelo CorrerIA", "o nome de reserva")
        com_fala(self.arq)
        self.assertEqual(C.fala(self.arq), "Gemini (pelo CorrerIA)")
        self.cr.responder = lambda corpo: (200, {"texto": " Comprar leite. ", "modelo": "gemini-transcribe-1", "uso": USO}, {})
        self.assertEqual(C.transcrever(self.arq, "chave-de-teste-1234", "app-x", pcm), {"texto": "Comprar leite.", "modelo": "gemini-transcribe-1", "uso": USO})
        rota, cab, corpo = self.cr.pedidos[-1]
        cab = {k.lower(): v for k, v in cab.items()}
        self.assertEqual((rota, cab["authorization"], cab["x-app"], list(corpo)), ("/api/central/transcrever", "Bearer chave-de-teste-1234", "app-x", ["audio"]))
        self.assertEqual(base64.b64decode(corpo["audio"]), pcm)
        for resposta, codigo, texto in (((503, {}, {}), "central_fora", "O Gemini pelo CorrerIA não respondeu. Tente de novo."),
                                        ((200, {"outro": 1}, {}), "formato", "O Gemini pelo CorrerIA não respondeu no formato esperado. Tente de novo."),
                                        ((429, {"espera": 120}, {}), "cota", "O limite do dia no CorrerIA acabou. Tente de novo em 2 min."),
                                        ((401, {}, {}), "central_negou", C.NEGOU)):
            self.cr.responder = lambda corpo, r=resposta: r
            with self.assertRaises(C.Erro) as e:
                C.transcrever(self.arq, "k", "app-x", pcm)
            self.assertEqual((e.exception.codigo, str(e.exception)), (codigo, texto))

    def test_o_arquivo_fica_ao_lado_da_pasta_do_app(self):
        self.assertEqual(C.arquivo("/share/economia"), os.path.join("/share", "correria", "central.json"))
        self.assertEqual(C.arquivo("/share/economia/"), os.path.join("/share", "correria", "central.json"))

    def test_ler_o_central_json(self):
        self.assertIsNone(C.ler(self.arq), "sem o arquivo: o CorrerIA sem chave nenhuma")
        os.makedirs(os.path.dirname(self.arq), exist_ok=True)
        for ruim in ("{", "[]", "3"):
            with open(self.arq, "w") as f:
                f.write(ruim)
            self.assertIsNone(C.ler(self.arq), ruim)
        central(self.arq, "http://correria:8099/", "http://10.0.0.5:8099")
        self.assertEqual(C.ler(self.arq), {"url": "http://correria:8099", "ip_url": "http://10.0.0.5:8099", "rota": "/api/central/gerar",
                                           "ia": [{"id": "correria.claude", "nome": "Claude (pelo CorrerIA)", "modelo": "modelo-claude"},
                                                  {"id": "correria.gemini", "nome": "Gemini (pelo CorrerIA)", "modelo": "modelo-gemini"}]})
        # só os dois ids, sem repetir; o nome de reserva; sem gerar, sem endereço ou com a rota estranha, nenhuma
        with open(self.arq, "w") as f:
            json.dump({"url": "http://x:1", "gerar": {"rota": "/g"}, "ia": [{"id": "correria.gemini", "nome": "  Gemini   lá "}, {"id": "correria.gemini"},
                                                                          {"id": "ai_task.outra"}, "x", {"id": "correria.claude", "nome": " ", "modelo": 3}]}, f)
        self.assertEqual(C.ler(self.arq)["ia"], [{"id": "correria.gemini", "nome": "Gemini lá", "modelo": ""},
                                                 {"id": "correria.claude", "nome": "Claude pelo CorrerIA", "modelo": ""}])
        for c in ({"url": "http://x:1", "ia": [{"id": "correria.claude"}]}, {"url": "ftp://x", "gerar": {"rota": "/g"}, "ia": [{"id": "correria.claude"}]},
                  {"url": "http://x:1", "gerar": {"rota": "/g?x=1"}, "ia": [{"id": "correria.claude"}]}, {"url": "http://x:1", "gerar": {"rota": "/g"}, "ia": {}}):
            with open(self.arq, "w") as f:
                json.dump(c, f)
            self.assertEqual(C.ler(self.arq)["ia"], [], c)
            self.assertEqual(C.opcoes(self.arq), [], c)

    def test_opcoes(self):
        self.assertEqual(C.opcoes(None), [], "a opção CorrerIA desligada no app")
        self.assertEqual(C.opcoes(self.arq), [], "sem o arquivo")
        central(self.arq, self.cr.url, ia=("correria.gemini",))
        self.assertEqual(C.opcoes(self.arq), [{"id": "correria.gemini", "nome": "Gemini (pelo CorrerIA)", "imagens": True, "central": True, "modelo": "modelo-gemini"}])
        self.assertTrue(C.eh_central("correria.claude"))
        self.assertFalse(C.eh_central("ai_task.claude") or C.eh_central(None) or C.eh_central(["correria.claude"]))

    def test_espera_texto(self):
        for seg, txt in ((45, "45 s"), (44.2, "45 s"), (60, "1 min"), (700, "12 min"), (3600, "1 h"), (12000, "3 h 20 min"), ("90", "2 min"),
                         (0, ""), (-5, ""), (None, ""), ("depois", ""), (float("inf"), ""), (float("nan"), "")):
            self.assertEqual(C.espera_texto(seg), txt, seg)

    def test_o_corpo_e_os_cabecalhos(self):
        central(self.arq, self.cr.url)
        estrutura = {"total": {"selector": {"number": {}}}}
        r = self.gerar("correria.gemini", {"task_name": "EconomIA: ler", "instructions": "Leia.", "structure": estrutura, "entity_id": "ignorado"})
        self.assertEqual(r, {"data": '{"itens": []}', "ia": "correria.gemini", "modelo": "modelo-x", "uso": USO})
        caminho, cab, corpo = self.cr.pedidos[-1]
        self.assertEqual(caminho, "/api/central/gerar")
        self.assertEqual((cab["Authorization"], cab["X-App"], cab["Content-Type"]), ("Bearer chave-de-teste-1234", "economia", "application/json"))
        self.assertEqual(corpo, {"ia": "correria.gemini", "task_name": "EconomIA: ler", "instructions": "Leia.", "structure": estrutura},
                         "o mesmo pedido do ai_task.generate_data, sem o entity_id e sem anexos")
        self.assertFalse(any("chave-de-teste" in x for x in self.logs), "o log nunca tem a chave")
        self.cr.responder = lambda c: (200, {"data": "texto", "uso": {"entrada": "x", "saida": -3, "custo_usd": "0.5"}}, {})
        self.assertEqual(self.gerar(), {"data": "texto", "ia": "correria.claude", "modelo": "", "uso": {"entrada": 0, "saida": 0, "custo_usd": 0.5}})
        # 1.122.0: o mês da tabela de preços do CorrerIA 1.141.0 passa quando vale
        for pd, esperado in (("2026-11", {"precos_de": "2026-11"}), ("2026-13", {}), ("novembro", {}), (202611, {})):
            self.cr.responder = lambda c, pd=pd: (200, {"data": "texto", "uso": {"custo_usd": 0.5, "precos_de": pd}}, {})
            self.assertEqual(self.gerar()["uso"], dict({"entrada": 0, "saida": 0, "custo_usd": 0.5}, **esperado), pd)

    def test_os_anexos_em_base64(self):
        central(self.arq, self.cr.url)
        pdf = b"%PDF-1.4 encarte"
        self.gerar(arquivos=[(JPG, "image/jpeg"), (pdf, "application/pdf", "  encarte   dez.pdf "), (B64, "image/png")])
        self.assertEqual(self.cr.pedidos[-1][2]["anexos"], [
            {"nome": "arquivo-1.jpg", "tipo": "image/jpeg", "base64": base64.b64encode(JPG).decode()},
            {"nome": "encarte dez.pdf", "tipo": "application/pdf", "base64": base64.b64encode(pdf).decode()},
            {"nome": "arquivo-3.png", "tipo": "image/png", "base64": base64.b64encode(JPG).decode()}])
        n = len(self.cr.pedidos)
        for arquivos in ([(JPG, "image/jpeg")] * 6, [(b"GIF", "image/bmp")], [("A" * (28 * 1024 * 1024), "image/jpeg")]):
            with self.assertRaises(C.Erro) as e:
                self.gerar(arquivos=arquivos)
            self.assertEqual((e.exception.codigo, str(e.exception)), ("invalid_format", "Pelo CorrerIA vão até 5 arquivos de cada vez (fotos e PDFs), 20 MB ao todo."))
        self.assertEqual(len(self.cr.pedidos), n, "nada vai")
        self.assertEqual(C.anexos([(b"x", None)])[0]["tipo"], "image/jpeg", "sem o tipo: foto")

    def test_url_e_depois_o_ip_url(self):
        central(self.arq, f"http://127.0.0.1:{porta_livre()}", self.cr.url)
        self.assertEqual(self.gerar()["data"], '{"itens": []}', "o url não atende: vai pelo ip_url")
        self.assertEqual(len(self.cr.pedidos), 1)
        central(self.arq, self.cr.url, self.cr.url)
        self.gerar()
        self.assertEqual(len(self.cr.pedidos), 2, "os dois iguais: uma vez só")
        central(self.arq, "", self.cr.url)
        self.gerar()
        self.assertEqual(len(self.cr.pedidos), 3, "só o ip_url")

    def test_tempo_esgotado_nao_tenta_o_ip_url(self):
        lento = CorreriaFalso(lambda c: ("dorme", 1.5))
        self.addCleanup(lento.fechar)
        central(self.arq, lento.url, self.cr.url)
        with self.assertRaises(C.Erro) as e:
            self.gerar(timeout=0.4)
        self.assertEqual((e.exception.codigo, str(e.exception)), ("central_fora", "A IA pelo CorrerIA não respondeu. Tente de novo."))
        self.assertEqual((len(lento.pedidos), len(self.cr.pedidos)), (1, 0), "o CorrerIA pode já estar gerando: não pede de novo")
        self.assertIn("a central não respondeu", self.logs[-1])

    def test_a_resposta_cortada_nao_pede_de_novo(self):
        """A resposta que se corta no meio: o CorrerIA já gerou, e pelo outro endereço a casa pagava duas vezes. O erro cortado vale
        pelo código."""
        cortado = CorreriaFalso(lambda c: (200, b'{"data": {', {"Content-Length": "5000"}))
        self.addCleanup(cortado.fechar)
        central(self.arq, cortado.url, self.cr.url)
        with self.assertRaises(C.Erro) as e:
            self.gerar()
        self.assertEqual((e.exception.codigo, str(e.exception)), ("central_fora", "A IA pelo CorrerIA não respondeu. Tente de novo."))
        self.assertEqual((len(cortado.pedidos), len(self.cr.pedidos)), (1, 0))
        cortado.responder = lambda c: (403, b'{"erro": "a cha', {"Content-Length": "5000"})
        with self.assertRaises(C.Erro) as e:
            self.gerar()
        self.assertEqual(e.exception.codigo, "central_negou")

    def test_ninguem_atende(self):
        central(self.arq, f"http://127.0.0.1:{porta_livre()}", f"http://127.0.0.1:{porta_livre()}")
        with self.assertRaises(C.Erro) as e:
            self.gerar()
        self.assertEqual(e.exception.codigo, "central_fora")

    def test_cada_erro(self):
        central(self.arq, self.cr.url)
        casos = [
            ((429, {"erro": "Limite do dia.", "espera": 12000}, {}), ("cota", "O limite do dia no CorrerIA acabou. Tente de novo em 3 h 20 min.")),
            ((429, {"erro": "Limite do dia."}, {"Retry-After": "45"}), ("cota", "O limite do dia no CorrerIA acabou. Tente de novo em 45 s.")),
            ((429, b"", {}), ("cota", "O limite do dia no CorrerIA acabou. Tente de novo mais tarde.")),
            ((401, {"erro": "A chave não confere."}, {}), ("central_negou", "O CorrerIA não deixou: confira Chaves para os apps no CorrerIA.")),
            ((403, {"erro": "Os apps não podem usar as chaves."}, {}), ("central_negou", "O CorrerIA não deixou: confira Chaves para os apps no CorrerIA.")),
            ((400, {"erro": "Anexo  grande demais."}, {}), ("central_recusou", "O CorrerIA recusou o pedido: Anexo grande demais.")),
            ((400, {}, {}), ("central_recusou", "O CorrerIA recusou o pedido.")),
            ((502, {"erro": "O provedor recusou."}, {}), ("central_fora", "A IA pelo CorrerIA não respondeu. Tente de novo.")),
            ((503, {"erro": "Sem a chave do provedor."}, {}), ("central_fora", "A IA pelo CorrerIA não respondeu. Tente de novo.")),
            ((500, b"<html>", {}), ("central_fora", "A IA pelo CorrerIA não respondeu. Tente de novo.")),
            ((200, {"texto": "sem data"}, {}), ("formato", "A IA pelo CorrerIA não respondeu no formato esperado. Tente de novo.")),
            ((200, b"nada de JSON", {}), ("formato", "A IA pelo CorrerIA não respondeu no formato esperado. Tente de novo.")),
        ]
        for resp, esperado in casos:
            self.assertEqual(self.erro(lambda c, r=resp: r), esperado, resp)
        self.assertIn("respondeu 400 (Anexo grande demais)", "\n".join(self.logs), "o log diz o status e o erro do CorrerIA")

    def test_a_escolhida_saiu(self):
        self.assertEqual(self.erro(lambda c: (200, {"data": 1}, {})), ("gone", SAIU), "sem o arquivo")
        central(self.arq, self.cr.url, ia=("correria.gemini",))
        self.assertEqual(self.erro(lambda c: (200, {"data": 1}, {})), ("gone", SAIU), "o arquivo sem ela")
        with self.assertRaises(C.Erro) as e:
            C.gerar(None, "correria.gemini", "k", "economia", {})
        self.assertEqual(str(e.exception), SAIU.replace("Claude", "Gemini"), "a opção CorrerIA desligada no app")
        self.assertEqual(self.cr.pedidos, [], "nada foi pedido")
        self.assertIn("O CorrerIA não está mais", C.saiu("outra"))


# ---------------------------------------------------------------------------------------------------------------
class ComCorreria(Cenario):
    """O server.py de verdade: o Home Assistant de mentira (com uma tarefa de IA) e o CorrerIA de mentira, com a opção
    CorrerIA ligada (o correria.json gravado) e o central.json ao lado da pasta share do app."""

    def setUp(self):
        super().setUp()
        self.cr = CorreriaFalso()
        self.addCleanup(self.cr.fechar)
        self.ha.tarefa_ia("ai_task.da_casa", "IA da casa")
        self.arq = central(self.S.CENTRAL_ARQ, self.cr.url)
        self.config(correria=True)

    def ajusta(self, **ia):
        return self.config(correria=True, ia=ia)

    def ids(self):
        return [x["id"] for x in self.S.ias_disponiveis().get("centrais", [])]


class Caixas(ComCorreria):
    def test_com_e_sem_o_central_json_e_a_opcao(self):
        S = self.S
        r = S.ias_disponiveis()
        self.assertEqual([x["id"] for x in r["tarefas"]], ["ai_task.da_casa"])
        self.assertEqual([(x["id"], x["nome"], x["imagens"]) for x in r["centrais"]],
                         [("correria.claude", "Claude (pelo CorrerIA)", True), ("correria.gemini", "Gemini (pelo CorrerIA)", True)],
                         "as do Home Assistant e, à parte, as do CorrerIA pelo nome do central.json")
        self.assertEqual(S.CENTRAL_ARQ, C.arquivo(S.SHARE), "o arquivo ao lado da pasta share do app")
        os.remove(self.arq)
        self.assertNotIn("centrais", S.ias_disponiveis(), "sem o central.json: nenhuma (e a resposta de antes)")
        central(self.arq, self.cr.url, ia=("correria.gemini",))
        self.assertEqual(self.ids(), ["correria.gemini"], "só o que o central.json lista")
        self.config(correria=False)
        self.assertEqual(self.ids(), [], "a opção CorrerIA desligada")
        self.assertFalse(os.path.exists(S.CORRERIA_ARQ))
        self.config(correria=True)
        os.remove(S.CORRERIA_ARQ)
        self.assertEqual(self.ids(), [], "sem o correria.json (a chave que a central confere), nenhuma")
        self.assertEqual(self.cr.pedidos, [], "listar não pede nada ao CorrerIA")

    def test_a_de_pesquisar_pelo_correria_so_quando_ele_pesquisa(self):
        """1.125.0 (o dono: "nao aparece a opção no pesquisar na internet para o claude direto pelo correria")."""
        S = self.S
        self.ajusta(conversa="correria.claude")
        self.assertEqual((S.ia_conversa(), S.ia_escolhida("fotos"), S.ia_escolhida("conversa-fotos")), ("correria.claude",) * 3,
                         "conversar e ler fotos (vazia: a de conversar)")
        self.assertEqual((S.ia_escolhida("busca"), S.ia_da_conversa(web=True), S.ia_escolhida("avaliar")), ("", "", ""),
                         "o CorrerIA que não pesquisa: em branco, a padrão do Home Assistant")
        self.assertFalse(any(x.get("pesquisar") for x in S.ias_disponiveis()["centrais"]))
        central(self.arq, self.cr.url, pesquisar=True)
        self.assertEqual([x.get("pesquisar") for x in S.ias_disponiveis()["centrais"]], [True, True], "a caixa de pesquisar também as mostra")
        self.assertEqual((S.ia_escolhida("busca"), S.ia_da_conversa(web=True), S.ia_escolhida("avaliar")), ("correria.claude",) * 3,
                         "o CorrerIA que pesquisa: em branco, a de conversar")
        self.ajusta(conversa="correria.claude", busca="correria.gemini", fotos="correria.gemini")
        self.assertEqual((S.ia_escolhida("busca"), S.ia_escolhida("avaliar"), S.ia_escolhida("fotos")), ("correria.gemini",) * 3)
        central(self.arq, self.cr.url)
        self.assertEqual(S.ia_escolhida("busca"), "correria.gemini", "a escolhida vale sempre: o pedido diz que ela saiu")
        self.ajusta(conversa="ai_task.da_casa", fotos="correria.gemini", busca="ai_task.da_casa")
        self.assertEqual((S.ia_escolhida("busca"), S.ia_da_conversa(web=True), S.ia_escolhida("fotos")), ("ai_task.da_casa", "ai_task.da_casa", "correria.gemini"))

    def test_a_pesquisa_vai_com_o_pesquisar(self):
        S = self.S
        central(self.arq, self.cr.url, pesquisar=True)
        self.ajusta(busca="correria.claude")
        self.cr.responder = lambda c: (200, {"data": '{"busca": true, "exemplo": "Mercado Aurora R$ 19,90", "fonte": "https://aurora.example/cafe"}', "uso": USO}, {})
        self.assertEqual(S.testar_ia("busca"), {"ok": True, "msg": "Pronta para buscar ofertas. Exemplo: Mercado Aurora R$ 19,90"})
        _, _, corpo = self.cr.pedidos[-1]
        self.assertEqual((corpo["ia"], corpo.get("pesquisar"), "anexos" in corpo), ("correria.claude", True, False))
        self.assertEqual(self.ha.chamadas_ia, [], "o Home Assistant não é chamado")
        self.cr.responder = lambda c: (200, {"data": '{"erro": "sem_busca"}', "uso": USO}, {})
        self.assertEqual(S.testar_ia("busca"), {"ok": False, "msg": "A IA escolhida não usou a busca na web. Tente de novo."},
                         "pelo CorrerIA não há o que ligar")
        self.ajusta(conversa="correria.claude", fotos="correria.gemini")
        self.cr.responder = lambda c: (200, {"data": '{"itens": []}', "uso": USO}, {})
        S.chamar_ai_task("EconomIA: Ler a lista de uma foto ou mensagem", "x", uso="fotos", arquivos=[(b"img", "image/jpeg")])
        self.assertNotIn("pesquisar", self.cr.pedidos[-1][2], "ler fotos não pesquisa (e leva os anexos)")
        central(self.arq, self.cr.url)
        self.ajusta(busca="correria.claude")
        n = len(self.cr.pedidos)
        r = S.testar_ia("busca")
        self.assertEqual((r["ok"], len(self.cr.pedidos)), (False, n), "o CorrerIA deixou de pesquisar: a escolhida saiu, sem pedido")
        self.assertIn("Claude", r["msg"])

    def test_verificar_a_de_fotos(self):
        S = self.S
        self.ajusta(fotos="correria.gemini")
        self.assertEqual(S.testar_ia("fotos"), {"ok": True, "msg": "Pronta para ler fotos."})
        central(self.arq, self.cr.url, ia=("correria.claude",))
        self.assertEqual(S.testar_ia("fotos"), {"ok": False, "msg": SAIU.replace("Claude", "Gemini")})
        self.assertEqual(self.cr.pedidos, [], "verificar não gasta: só confere o central.json")


class PeloCorreria(ComCorreria):
    def test_a_conversa_pelo_claude(self):
        S = self.S
        self.ajusta(conversa="correria.claude")
        self.cr.responder = lambda c: (200, {"data": '{"resposta": "Oi, Ana.", "acoes": []}', "uso": USO}, {})
        r = S.conversar({"mensagens": [{"de": "eu", "texto": "oi"}], "tela": "lista"})
        self.assertEqual(r["resposta"], "Oi, Ana.")
        _, cab, corpo = self.cr.pedidos[-1]
        self.assertEqual((cab["Authorization"], cab["X-App"]), ("Bearer " + S.correria_chave(), "economia"), "a chave do correria.json daqui")
        self.assertEqual((corpo["ia"], corpo["task_name"], "anexos" in corpo, "structure" in corpo), ("correria.claude", "EconomIA: Conversa por chat", False, False))
        self.assertTrue(corpo["instructions"].startswith(S.IA_SO_MATERIAL), "a guarda vale igual, na frente")
        self.assertEqual(self.ha.chamadas_ia, [], "o Home Assistant não é chamado")
        self.cr.responder = lambda c: (200, {"data": "Texto solto."}, {})
        self.assertEqual(S.conversar({"mensagens": [{"de": "eu", "texto": "e?"}], "tela": "lista"})["resposta"], "Texto solto.")

    def test_a_foto_da_lista_pelo_gemini_vai_em_base64(self):
        S = self.S
        self.ajusta(conversa="ai_task.da_casa", fotos="correria.gemini")
        self.cr.responder = lambda c: (200, {"data": {"itens": [{"produto": "Arroz"}]}, "uso": USO}, {})
        job = S._nova_leitura()
        S.ler_lista(job, [(JPG, "image/jpeg"), (JPG, "image/png")], "")
        self.assertEqual([i["produto"] for i in S.LEITURAS[job]["itens"]], ["Arroz"])
        corpo = self.cr.pedidos[-1][2]
        self.assertEqual(corpo["anexos"], [{"nome": "arquivo-1.jpg", "tipo": "image/jpeg", "base64": base64.b64encode(JPG).decode()},
                                           {"nome": "arquivo-2.png", "tipo": "image/png", "base64": base64.b64encode(JPG).decode()}])
        pasta = os.path.join(S.MEDIA, "economia")
        self.assertFalse(os.path.isdir(pasta) and os.listdir(pasta), "nada na pasta de mídia")
        self.assertEqual(self.ha.chamadas_ia, [])
        # o encarte por foto e a nota (a ferramenta do CorrerIA) também
        S.ler_encarte_fotos(S._nova_leitura(), [(JPG, "image/jpeg")], {"nome": "Mercado Solaris", "categoria": "mercados", "rede": "solaris"})
        self.assertEqual(self.cr.pedidos[-1][2]["task_name"], "EconomIA: Ler os encartes das lojas")
        self.cr.responder = lambda c: (200, {"data": {"itens": [{"produto": "Feijão", "preco": 8}]}}, {})
        self.assertIn("Feijão", S.ler_nota_correria([(JPG, "image/jpeg")]))
        self.assertEqual(len(self.cr.pedidos[-1][2]["anexos"]), 1)
        # na Conversa, o arquivo vai para a de ler fotos e PDFs
        self.cr.responder = lambda c: (200, {"data": '{"resposta": "Uma nota."}'}, {})
        S.conversar({"mensagens": [{"de": "eu", "texto": "e isto?"}], "tela": "lista", "anexos": [{"nome": "nota.jpg", "b64": B64}]})
        self.assertEqual((self.cr.pedidos[-1][2]["ia"], self.cr.pedidos[-1][2]["anexos"][0]["tipo"]), ("correria.gemini", "image/jpeg"))
        self.assertEqual(self.ha.chamadas_ia, [], "nada pelo Home Assistant")
        self.ha.responde_ia("Conversa", {"resposta": "Oi."})
        S.conversar({"mensagens": [{"de": "eu", "texto": "sem foto"}], "tela": "lista"})
        self.assertEqual(self.ha.chamadas_ia[-1]["entity_id"], "ai_task.da_casa", "o texto, pela de conversar do Home Assistant")

    def test_a_escolhida_que_saiu_nunca_vira_outra(self):
        S = self.S
        self.ajusta(conversa="correria.claude")
        os.remove(self.arq)
        with self.assertRaises(S.ErroCentral) as e:
            S.chamar_ai_task("EconomIA: Conversa por chat", "oi", uso="conversa")
        self.assertEqual((str(e.exception), e.exception.codigo), (SAIU, "gone"))
        job = S._nova_leitura()
        S.ler_lista(job, [(JPG, "image/jpeg")], "")
        self.assertEqual(S.LEITURAS[job]["erro"], SAIU, "a foto também (a de fotos vazia é a de conversar)")
        self.assertEqual((self.ha.chamadas_ia, self.cr.pedidos), ([], []), "nem o Home Assistant nem o CorrerIA")
        # a opção desligada: o mesmo
        central(self.arq, self.cr.url)
        self.config(correria=False, ia={"conversa": "correria.claude"})
        with self.assertRaisesRegex(S.ErroCentral, "não está mais disponível"):
            S.chamar_ai_task("EconomIA: Conversa por chat", "oi", uso="conversa")
        self.assertEqual((self.ha.chamadas_ia, self.cr.pedidos), ([], []))
        self.assertEqual(S.uso_resumo()["hoje"]["erros"], 3, "conta como erro no Uso da IA")

    def test_os_erros_dizem_o_que_houve(self):
        S = self.S
        self.ajusta(conversa="correria.claude")
        self.cr.responder = lambda c: (401, {"erro": "A chave não confere."}, {})
        with self.assertRaisesRegex(S.ErroCentral, "^O CorrerIA não deixou: confira Chaves para os apps no CorrerIA.$"):
            S.chamar_ai_task("EconomIA: Conversa por chat", "oi", uso="conversa")
        self.cr.responder = lambda c: (429, {"erro": "Limite.", "espera": 700}, {})
        with self.assertRaises(S.ErroCota) as e:
            S.chamar_ai_task("EconomIA: Conversa por chat", "oi", uso="conversa")
        self.assertEqual(str(e.exception), "O limite do dia no CorrerIA acabou. Tente de novo em 12 min.", "o limite do dia é uma cota (a busca para)")
        u = S.uso_resumo()["hoje"]
        self.assertEqual((u["chamadas"], u["erros"], u["cota"]), (2, 1, 1), "o limite conta como sem cota")
        self.cr.responder = lambda c: (200, {"data": "sem JSON nenhum"}, {})
        with self.assertRaises(S.ErroFormato):
            S.chamar_ai_task("EconomIA: Ler a lista de uma foto ou mensagem", "i", uso="fotos")
        with self.assertRaisesRegex(S.ErroCentral, "até 5 arquivos"):
            S.chamar_ai_task("EconomIA: Ler a lista de uma foto ou mensagem", "i", uso="fotos", arquivos=[(JPG, "image/jpeg")] * 6)
        r = self.pede_nota()
        self.assertIn("não conseguiu ler a foto: Pelo CorrerIA vão até 5 arquivos", r)

    def pede_nota(self):
        try:
            self.S.ler_nota_correria([(JPG, "image/jpeg")] * 6)
        except self.S.ErroFerramenta as e:
            return str(e)
        return ""

    def test_uso_da_ia_com_os_tokens_e_o_custo(self):
        S = self.S
        self.ajusta(conversa="correria.claude")
        self.cr.responder = lambda c: (200, {"data": '{"resposta": "Oi."}', "uso": USO}, {})
        S.chamar_ai_task("EconomIA: Conversa por chat", "oi", uso="conversa")
        S.chamar_ai_task("EconomIA: Conversa por chat", "oi", uso="conversa")
        c = S.uso_resumo()["ultimas"][0]
        self.assertEqual((c["ia"], c["tokens"], c["custo_usd"], c["resultado"], c["tipo"]), ("correria.claude", 1500, 0.0042, "ok", "conversa"),
                         "os tokens de verdade e o custo")
        u = S.uso_resumo()
        self.assertEqual((u["hoje"]["custo_usd"], u["semana"]["custo_usd"], u["mes"]["custo_usd"]), (0.0084, 0.0084, 0.0084))
        self.assertEqual(u["hoje"]["ias"], {"correria.claude": 2})
        self.assertEqual(u["hoje"]["tokens"], 3000)
        # pelo Home Assistant, os tokens continuam estimados e sem custo
        self.ajusta(conversa="ai_task.da_casa")
        self.ha.responde_ia("Conversa", {"resposta": "Oi."})
        S.chamar_ai_task("EconomIA: Conversa por chat", "oi", uso="conversa")
        self.assertNotIn("custo_usd", S.uso_resumo()["ultimas"][0])
        self.assertEqual(S.uso_resumo()["hoje"]["custo_usd"], 0.0084)
        self.assertEqual(S.uso_resumo()["mes"]["custo_tipos"], {"conversa": {"usd": 0.0084, "tokens": 3000}}, "o pedido sem custo fica fora da lista")

    def test_o_custo_por_tipo(self):
        """1.121.0 (o dono: "organizar isso aqui, olha a zona"): o custo e os tokens de cada tipo, por dia (custo_tipos), e a
        soma no hoje, na semana e no mês, para a lista do Custo pelo CorrerIA; o dia do mês anterior fica fora do mês."""
        S = self.S
        S.hoje_br = lambda: "2026-12-02"
        u = S.uso_resumo()
        self.assertEqual((u["hoje"]["custo_tipos"], u["semana"]["custo_tipos"], u["mes"]["custo_tipos"]), ({}, {}, {}), "vazio")
        S.registra_uso("EconomIA: Conversa por chat", "correria.claude", 0, 0, 0, 1, "ok", {"entrada": 1000, "saida": 200, "custo_usd": 0.004})
        self.assertEqual(S.uso_resumo()["mes"]["custo_tipos"], {"conversa": {"usd": 0.004, "tokens": 1200}}, "um")
        S.registra_uso("EconomIA: Conversa por chat", "correria.claude", 0, 0, 0, 1, "ok", {"entrada": 500, "saida": 100, "custo_usd": 0.002})
        S.registra_uso("EconomIA: Ler a lista de uma foto ou mensagem", "correria.gemini", 0, 0, 1, 1, "ok", {"entrada": 3000, "saida": 0, "custo_usd": 0.01})
        S.registra_uso("EconomIA: Conversa por chat", "ai_task.da_casa", 400, 0, 0, 1, "ok")  # pelo Home Assistant: sem custo
        dia = S.ler_json(S.USO_FILE)["dias"]["2026-12-02"]["custo_tipos"]
        self.assertEqual(dia, {"conversa": {"usd": 0.006, "tokens": 1800}, "fotos": {"usd": 0.01, "tokens": 3000}}, "vários, no dia")
        S.hoje_br = lambda: "2026-11-30"  # o mês anterior, dentro dos 7 dias
        S.registra_uso("EconomIA: Conversa por chat", "correria.claude", 0, 0, 0, 1, "ok", {"entrada": 100, "saida": 0, "custo_usd": 0.5})
        S.hoje_br = lambda: "2026-12-02"
        u = S.uso_resumo()
        self.assertEqual(u["mes"]["custo_tipos"], {"conversa": {"usd": 0.006, "tokens": 1800}, "fotos": {"usd": 0.01, "tokens": 3000}}, "o mês anterior fora")
        self.assertEqual(u["semana"]["custo_tipos"]["conversa"], {"usd": 0.506, "tokens": 1900}, "na semana, junto")
        self.assertEqual(u["hoje"]["custo_tipos"], u["mes"]["custo_tipos"])
        u2 = S.ler_json(S.USO_FILE)
        u2["dias"]["2026-12-01"] = {"chamadas": 1, "custo_tipos": {"conversa": "x", "fotos": {"usd": None, "tokens": None}}}
        S.gravar_json(S.USO_FILE, u2)
        self.assertEqual(S.uso_resumo()["mes"]["custo_tipos"]["fotos"], {"usd": 0.01, "tokens": 3000}, "o que não é número não quebra")

    def test_o_mes_da_tabela_de_precos(self):
        """1.122.0 (o dono: «Pode colocar o mês»): o precos_de que o CorrerIA 1.141.0 manda no uso fica no dia, e o resumo põe
        no mês o do último dia deste mês que trouxe um; o de outro mês fica fora; sem nenhum, o mês fica sem ele."""
        S = self.S
        S.hoje_br = lambda: "2026-12-10"
        S.registra_uso("EconomIA: Conversa por chat", "correria.claude", 0, 0, 0, 1, "ok", {"entrada": 10, "saida": 0, "custo_usd": 0.01})
        self.assertNotIn("precos_de", S.uso_resumo()["mes"], "sem o mês da tabela, nada")
        S.hoje_br = lambda: "2026-11-28"  # o mês anterior
        S.registra_uso("EconomIA: Conversa por chat", "correria.claude", 0, 0, 0, 1, "ok", {"entrada": 10, "saida": 0, "custo_usd": 0.01, "precos_de": "2026-10"})
        S.hoje_br = lambda: "2026-12-10"
        self.assertNotIn("precos_de", S.uso_resumo()["mes"], "o de novembro não vale em dezembro")
        S.hoje_br = lambda: "2026-12-02"
        S.registra_uso("EconomIA: Conversa por chat", "correria.claude", 0, 0, 0, 1, "ok", {"entrada": 10, "saida": 0, "custo_usd": 0.01, "precos_de": "2026-10"})
        S.hoje_br = lambda: "2026-12-08"
        S.registra_uso("EconomIA: Ler a lista de uma foto ou mensagem", "correria.gemini", 0, 0, 1, 1, "ok", {"entrada": 10, "saida": 0, "custo_usd": 0.01, "precos_de": "2026-11"})
        S.hoje_br = lambda: "2026-12-09"
        S.registra_uso("EconomIA: Conversa por chat", "ai_task.da_casa", 400, 0, 0, 1, "ok")  # pelo Home Assistant: sem o mês
        S.hoje_br = lambda: "2026-12-10"
        S.registra_uso("EconomIA: Conversa por chat", "correria.claude", 0, 0, 0, 1, "ok", {"entrada": 10, "saida": 0, "custo_usd": 0.01})
        dias = S.ler_json(S.USO_FILE)["dias"]
        self.assertEqual({k: v.get("precos_de") for k, v in dias.items()},
                         {"2026-11-28": "2026-10", "2026-12-02": "2026-10", "2026-12-08": "2026-11", "2026-12-09": None, "2026-12-10": None},
                         "guardado no dia")
        u = S.uso_resumo()
        self.assertEqual(u["mes"]["precos_de"], "2026-11", "o do último dia deste mês que trouxe um")
        self.assertNotIn("precos_de", u["hoje"])
        # pela central de verdade: o precos_de da resposta chega ao dia
        self.ajusta(conversa="correria.claude")
        self.cr.responder = lambda c: (200, {"data": '{"resposta": "Oi."}', "uso": dict(USO, precos_de="2026-12")}, {})
        S.chamar_ai_task("EconomIA: Conversa por chat", "oi", uso="conversa")
        self.assertEqual(S.uso_resumo()["mes"]["precos_de"], "2026-12")

    def test_sem_o_home_assistant_o_correria_continua(self):
        S = self.S
        self.ajusta(conversa="correria.claude")
        S.token_ha = lambda: ""
        self.cr.responder = lambda c: (200, {"data": '{"resposta": "Oi."}'}, {})
        self.assertEqual(S.chamar_ai_task("EconomIA: Conversa por chat", "oi", uso="conversa"), {"resposta": "Oi."})
        self.ajusta(conversa="ai_task.da_casa")
        with self.assertRaisesRegex(S.ErroBusca, "não tem acesso ao Home Assistant"):
            S.chamar_ai_task("EconomIA: Conversa por chat", "oi", uso="conversa")


class FalarPeloGemini(ComCorreria):
    def test_1_149_0_a_opcao_o_texto_e_os_erros(self):
        """O Gemini do CorrerIA na Fala para texto: mais uma opção da lista, só para quem a escolhe; o áudio vai ao CorrerIA, e
        os tokens e o custo ficam no Uso da IA."""
        S, pcm = self.S, b"\0\1" * 8000
        self.ha.estados["stt.casa"] = estado("stt.casa", "unknown", friendly_name="Voz da casa")
        ids = lambda: [(o["id"], o["nome"]) for o in S.voz_status()["opcoes"]]  # noqa: E731
        self.assertEqual(ids(), [("stt.casa", "Voz da casa")], "o CorrerIA sem a chave do Gemini")
        com_fala(self.arq)
        self.assertEqual(ids()[1:], [("correria.gemini", "Gemini pelo CorrerIA")], "o nome das caixas das IAs")
        self.assertEqual(S.voz_status()["motor"], "stt.casa", "o automático nunca é o Gemini")
        self.ajusta(voz="correria.gemini")
        st = S.voz_status()
        self.assertEqual((st["pronta"], st["motor"], st["nome"], st["selecionada"], st["escolha_sumiu"]),
                         (True, "correria.gemini", "Gemini pelo CorrerIA", "correria.gemini", False))
        self.cr.responder = lambda corpo: (200, {"texto": "Compra leite.", "uso": USO}, {})
        self.assertEqual(S.voz_texto(pcm), {"texto": "Compra leite.", "nome": "Gemini pelo CorrerIA"})
        rota, _, corpo = self.cr.pedidos[-1]
        self.assertEqual((rota, base64.b64decode(corpo["audio"])), ("/api/central/transcrever", pcm))
        c = S.uso_resumo()["ultimas"][0]
        self.assertEqual((c["tipo"], c["ia"], c["tokens"], c["custo_usd"], c["resultado"]), ("voz", "correria.gemini", 1500, 0.0042, "ok"))
        for resposta, texto, fim in (((200, {"texto": " ", "uso": USO}, {}), "Não entendi. Tente de novo, mais perto do microfone.", "ok"),
                                     ((429, {"espera": 120}, {}), "O limite do dia no CorrerIA acabou. Tente de novo em 2 min.", "cota"),
                                     ((503, {}, {}), "O Gemini pelo CorrerIA não respondeu. Tente de novo.", "erro")):
            self.cr.responder = lambda corpo, r=resposta: r
            with self.assertRaises(S.ErroBusca) as e:
                S.voz_texto(pcm)
            self.assertEqual((str(e.exception), S.uso_resumo()["ultimas"][0]["resultado"]), (texto, fim))
        os.remove(self.arq)
        st = S.voz_status()
        self.assertEqual((st["motor"], st["selecionada"], st["escolha_sumiu"], len(st["opcoes"])), ("stt.casa", "", True, 1), "a que saiu: o automático, e a tela diz")
        with self.assertRaisesRegex(S.voz.ErroVoz, "não está mais disponível"):
            S.gemini_texto(pcm)

    def test_sem_fala_para_texto_no_home_assistant(self):
        S = self.S
        com_fala(self.arq)
        st = S.voz_status()
        self.assertEqual((st["pronta"], [o["id"] for o in st["opcoes"]]), (False, ["correria.gemini"]), "dá para escolher o Gemini")
        self.ajusta(voz="correria.gemini")
        self.assertTrue(S.voz_status()["pronta"])


class Rota(ComCorreria):
    def test_api_ias_com_o_home_assistant_fora(self):
        S = self.S
        srv = S.ThreadingHTTPServer(("127.0.0.1", 0), S.Painel)
        srv.daemon_threads = True
        threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def pede():
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{srv.server_address[1]}/api/ias", timeout=20) as r:
                    return r.status, json.loads(r.read())
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read())
        st, d = pede()
        self.assertEqual((st, [x["id"] for x in d["tarefas"]], [x["id"] for x in d["centrais"]]), (200, ["ai_task.da_casa"], ["correria.claude", "correria.gemini"]))
        S.token_ha = lambda: ""
        st, d = pede()
        self.assertEqual((st, d["tarefas"], [x["id"] for x in d["centrais"]]), (502, [], ["correria.claude", "correria.gemini"]),
                         "o Home Assistant fora: as do CorrerIA continuam na caixa")


class CaminhoUnico(unittest.TestCase):
    def test_um_lugar_so_chama_a_ia(self):
        """Toda chamada à IA passa pelo chamar_ai_task: um lugar só chama o ai_task.generate_data, monta os anexos da pasta
        de mídia e pede à central do CorrerIA; nenhum outro lugar grava arquivo para a IA."""
        with open(os.path.join(APP, "server.py"), encoding="utf-8") as f:
            fonte = f.read()
        self.assertEqual(fonte.count("ai_task/generate_data"), 1)
        self.assertEqual(fonte.count("media_content_id"), 1)
        self.assertEqual(fonte.count("central_ia.gerar("), 1)
        self.assertEqual(fonte.count("_chamar_ai_task("), 2, "a definição e a chamada do chamar_ai_task")
        with open(os.path.join(APP, "central_ia.py"), "rb") as f:
            self.assertNotIn(b"economia", f.read().lower(), "nada do app no arquivo igual")


if __name__ == "__main__":
    unittest.main()
