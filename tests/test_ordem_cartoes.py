"""1.122.0 (o dono: «falei para você fazer a ordem dos cards igual do resolvia que fica direto na aba lá embaixo num botão
ordem dos cards»; «No resolvia também opção de inativar um card»; «E em todos os apps onde fizemos a ordem dos cards também
deve ter o botão voltar ao original, o mesmo do resolvia»): Mais › Gráficos › Ordem dos cartões. As contas do graficos.py
(o padrão, a ordem guardada, os escondidos, um cartão novo no fim e ligado, os desconhecidos e os repetidos fora), a rota
api/graficos/ordem (só as duas listas no config.json, o 400, o diário para a página com a revisão de antes) e o Começar do
zero, que guarda a ordem."""
import json
import sys
import threading
import unittest
import urllib.error
import urllib.request

from apoio import APP, Cenario

if APP not in sys.path:
    sys.path.insert(0, APP)
import graficos as G  # noqa: E402

SEMPRE = ["pago_acima", "economia", "gasto", "reposicao", "combustivel"]


class Contas(unittest.TestCase):
    def test_o_padrao_e_a_ordem_de_hoje_com_todos(self):
        self.assertEqual(list(G.GRAF_CARTOES), SEMPRE, "a ordem de sempre é a do blocos")
        self.assertEqual([b["id"] for b in G.blocos(G.dados({}, {}, {}, [], {}, "2026-12-14", comb={}))], SEMPRE, "a mesma da tela")
        for vazio in (None, {}, {"graficos_ordem": [], "graficos_ocultos": []}, "x", {"graficos_ordem": "gasto", "graficos_ocultos": 3}):
            self.assertEqual(G.graficos_a_mostrar(vazio), SEMPRE, vazio)
            self.assertEqual(G.ordem_graficos((vazio or {}).get("graficos_ordem") if isinstance(vazio, dict) else vazio), SEMPRE)

    def test_a_ordem_salva(self):
        self.assertEqual(G.ordem_graficos(["gasto", "reposicao"]), ["gasto", "reposicao", "pago_acima", "economia", "combustivel"],
                         "a guardada primeiro; os que ela não tem, na ordem de sempre")
        self.assertEqual(G.graficos_a_mostrar({"graficos_ordem": ["combustivel", "economia", "pago_acima", "gasto", "reposicao"]}),
                         ["combustivel", "economia", "pago_acima", "gasto", "reposicao"])

    def test_os_escondidos(self):
        cfg = {"graficos_ordem": ["gasto", "pago_acima"], "graficos_ocultos": ["pago_acima", "combustivel"]}
        self.assertEqual(G.graficos_a_mostrar(cfg), ["gasto", "economia", "reposicao"], "sem os escondidos, na ordem da casa")
        self.assertEqual(G.ordem_graficos(cfg["graficos_ordem"]), ["gasto", "pago_acima", "economia", "reposicao", "combustivel"],
                         "o escondido continua com o lugar dele na ordem")
        self.assertEqual(G.graficos_a_mostrar({"graficos_ocultos": SEMPRE}), [], "todos escondidos")

    def test_um_cartao_novo_entra_no_fim_ligado(self):
        todos = G.GRAF_CARTOES + ("novo",)
        cfg = {"graficos_ordem": ["gasto", "economia", "pago_acima", "reposicao", "combustivel"], "graficos_ocultos": ["economia"]}
        self.assertEqual(G.graficos_a_mostrar(cfg, todos), ["gasto", "pago_acima", "reposicao", "combustivel", "novo"])
        self.assertEqual(G.ordem_graficos([], todos), SEMPRE + ["novo"], "a ordem de sempre (vazia) o põe no lugar dele")
        self.assertEqual(G.ordem_para_guardar(SEMPRE, todos), [], "a ordem de sempre fica vazia")

    def test_os_desconhecidos_e_os_repetidos_saem(self):
        self.assertEqual(G.cartoes_graficos(["gasto", "velho", 3, None, "gasto", {"id": "economia"}, "economia"]), ["gasto", "economia"])
        self.assertEqual(G.cartoes_graficos("gasto"), [])
        cfg = {"graficos_ordem": ["velho", "reposicao", "reposicao"], "graficos_ocultos": ["velho", "gasto", "gasto"]}
        self.assertEqual(G.graficos_a_mostrar(cfg), ["reposicao", "pago_acima", "economia", "combustivel"])

    def test_o_que_vai_para_o_config(self):
        self.assertEqual(G.ordem_para_guardar(SEMPRE), [], "a ordem de sempre fica vazia")
        self.assertEqual(G.ordem_para_guardar(["pago_acima", "economia"]), [], "o começo da ordem de sempre também")
        self.assertEqual(G.ordem_para_guardar(["economia", "x", "pago_acima"]), ["economia", "pago_acima"])
        self.assertEqual(G.ordem_para_guardar(None), [])


class Rota(Cenario):
    def setUp(self):
        super().setUp()
        S = self.S
        self.srv = S.ThreadingHTTPServer(("127.0.0.1", 0), S.Painel)
        self.srv.daemon_threads = True
        self.porta = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        self.config(lista=[{"produto": "Café Serra Azul"}])

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        super().tearDown()

    def pede(self, metodo, caminho, corpo=None, cab=None):
        dados = json.dumps(corpo).encode() if corpo is not None else None
        h = dict({"Content-Type": "application/json"} if dados is not None else {}, **(cab or {}))
        req = urllib.request.Request(f"http://127.0.0.1:{self.porta}{caminho}", data=dados, method=metodo, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"null")

    def test_grava_so_as_duas_listas_limpas(self):
        S = self.S
        rev = S.ler_config()["rev"]
        st, j = self.pede("POST", "/api/graficos/ordem", {"graficos_ordem": ["gasto", "velho", "gasto", "pago_acima"], "lista": []})
        self.assertEqual((st, j), (200, {"ok": True, "rev": rev + 1, "graficos_ordem": ["gasto", "pago_acima"]}))
        cfg = S.ler_config()
        self.assertEqual((cfg["graficos_ordem"], cfg["lista"], "graficos_ocultos" in cfg), (["gasto", "pago_acima"], [{"produto": "Café Serra Azul"}], False),
                         "só a ordem muda; a lista que veio no pedido não")
        st, j = self.pede("POST", "/api/graficos/ordem", {"graficos_ocultos": ["combustivel", "x", "combustivel"]})
        self.assertEqual((st, j["graficos_ocultos"], S.ler_config()["graficos_ordem"]), (200, ["combustivel"], ["gasto", "pago_acima"]),
                         "o escondido não mexe na ordem")
        self.assertEqual(G.graficos_a_mostrar(S.ler_config()), ["gasto", "pago_acima", "economia", "reposicao"])
        # Voltar à ordem de sempre: só a ordem (o escondido continua escondido)
        st, j = self.pede("POST", "/api/graficos/ordem", {"graficos_ordem": []})
        self.assertEqual((st, S.ler_config()["graficos_ordem"], S.ler_config()["graficos_ocultos"]), (200, [], ["combustivel"]))
        st, j = self.pede("POST", "/api/graficos/ordem", {"graficos_ordem": SEMPRE})
        self.assertEqual(S.ler_config()["graficos_ordem"], [], "a ordem de sempre fica vazia")

    def test_pedido_invalido(self):
        S = self.S
        rev = S.ler_config()["rev"]
        for corpo in ({}, {"outra": 1}, {"graficos_ordem": "gasto"}, {"graficos_ocultos": {"a": 1}}, {"graficos_ordem": ["gasto"] * 51},
                      {"graficos_ordem": [], "graficos_ocultos": None}):
            st, j = self.pede("POST", "/api/graficos/ordem", corpo)
            self.assertEqual((st, j), (400, {"erro": "Pedido inválido."}), corpo)
        self.assertEqual(S.ler_config()["rev"], rev, "nada gravado")

    def test_a_pagina_com_a_revisao_de_antes_junta(self):
        """Outro aparelho mudou a ordem: o Salvar da página com a revisão de antes junta (o diário), sem conflito."""
        S = self.S
        cfg = S.ler_config()
        self.pede("POST", "/api/graficos/ordem", {"graficos_ordem": ["reposicao"], "graficos_ocultos": ["gasto"]}, cab={"X-Pagina": "celular-beto"})
        pc = dict(cfg, lista=[{"produto": "Café Serra Azul"}, {"produto": "Arroz Doce Lar"}])
        req = urllib.request.Request(f"http://127.0.0.1:{self.porta}/api/config", data=json.dumps(pc).encode(), method="PUT",
                                     headers={"Content-Type": "application/json", "X-Pagina": "pc-ana"})
        with urllib.request.urlopen(req, timeout=20) as r:
            j = json.loads(r.read())
        self.assertTrue(j["mesclado"])
        novo = S.ler_config()
        self.assertEqual((novo["graficos_ordem"], novo["graficos_ocultos"], len(novo["lista"])), (["reposicao"], ["gasto"], 2))
        # a mesma página que gravou a ordem não dá conflito no Salvar seguinte
        st, j = self.pede("POST", "/api/graficos/ordem", {"graficos_ordem": ["economia"]}, cab={"X-Pagina": "pc-ana"})
        req = urllib.request.Request(f"http://127.0.0.1:{self.porta}/api/config", data=json.dumps(dict(novo, graficos_ordem=["economia"])).encode(), method="PUT",
                                     headers={"Content-Type": "application/json", "X-Pagina": "pc-ana"})
        with urllib.request.urlopen(req, timeout=20) as r:
            self.assertEqual(r.status, 200)
        self.assertEqual(S.ler_config()["graficos_ordem"], ["economia"])

    def test_o_comecar_do_zero_guarda_a_ordem(self):
        S = self.S
        self.pede("POST", "/api/graficos/ordem", {"graficos_ordem": ["gasto"], "graficos_ocultos": ["economia"]})
        st, j = self.pede("POST", "/api/zerar", {})
        self.assertEqual(st, 200)
        cfg = S.ler_config()
        self.assertEqual((cfg["graficos_ordem"], cfg["graficos_ocultos"], cfg.get("lista")), (["gasto"], ["economia"], None))


if __name__ == "__main__":
    unittest.main()
