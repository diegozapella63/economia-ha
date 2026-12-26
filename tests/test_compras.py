"""Compras no EconomIA (1.47.0): o InventarIA mostra, na ficha de um consumível, as compras dele daqui; 1.151.0: também o
CronologIA, com um remédio. O arquivo share/economia/integracao.json (só com Opções › Reposição ligada para quem pede,
permissão do dono, chave própria e nenhum dado da casa), o que o app sabe de um nome (lista, histórico, Reposição), o Pôr na
lista e o Repor com as regras das ferramentas, e a rota /api/integracao/compras (chave, desligado, 400, o X-App). Dados
inventados."""
import json
import os
import stat
import unittest.mock
import urllib.error
import urllib.request

from apoio import Cenario
from test_api_fluxos import Servidor

HOJE = "2026-11-02"


def _ler(arq):
    with open(arq, encoding="utf-8") as f:
        return f.read()


def casa():
    return {"lista": [{"produto": "Sabão líquido 3 L", "compras": ["2026-09-01", "2026-10-05", "2026-10-28"]}, "Leite integral"],
            "historico": [{"produto": "Creme de mãos", "compras": ["2026-08-10"], "saiu": "2026-08-11"}],
            "reposicao": [{"id": "r1", "nome": "Sabão líquido 3 L", "cada": 1, "unidade": "mes", "desde": "2026-10-28"}],
            "repor": {"inventario": True}}


class Compras(Cenario):
    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: HOJE

    def test_o_arquivo_so_com_a_chave_ligada_e_sem_dados_da_casa(self):
        self.config(**casa())
        self.S.publicar_integracao()
        arq = self.S.INTEGRACAO_ARQ
        a = json.loads(_ler(arq))
        self.assertEqual(sorted(a), ["app", "chave", "compras", "compras_de", "gravado_em", "ip_url", "nome", "nota", "url", "versao"])
        self.assertEqual((a["app"], a["nome"], a["compras"], a["versao"], a["compras_de"]),
                         ("economia", "EconomIA", "/api/integracao/compras", self.S.VERSAO, ["InventarIA"]))
        self.assertGreaterEqual(len(a["chave"]), 32)
        self.assertNotEqual(a["chave"], self.S.correria_chave(), "uma chave só dela")
        if os.name != "nt":  # o Windows não guarda o 600
            self.assertEqual(stat.S_IMODE(os.stat(arq).st_mode), 0o600)
        if os.name != "nt":  # o Windows não guarda o 600
            self.assertEqual(stat.S_IMODE(os.stat(self.S.INTEGRACAO_CHAVE).st_mode), 0o600)
        self.assertNotIn("Sabão", _ler(arq), "nada da lista vai para a pasta share")
        self.S.publicar_integracao()
        self.assertEqual(json.loads(_ler(arq))["chave"], a["chave"], "a chave fica")
        self.config(**dict(casa(), repor={"inventario": False}))
        self.S.publicar_integracao()
        self.assertFalse(os.path.exists(arq), "desligado, o arquivo some")
        self.S.publicar_integracao()  # sem arquivo, nada quebra

    def test_quem_pode_pedir_vai_no_arquivo_e_muda_na_hora(self):
        """1.151.0: o `compras_de` diz quem está ligado. Ligar ou desligar uma das duas grava o arquivo na hora (antes, a chave
        ligada pela tela só valia quando o app reiniciava); outra mudança não mexe nele."""
        S = self.S
        de = lambda: json.loads(_ler(S.INTEGRACAO_ARQ))["compras_de"] if os.path.exists(S.INTEGRACAO_ARQ) else None  # noqa: E731
        self.config()
        self.assertIsNone(de(), "nenhuma ligada: sem arquivo")
        self.config(repor={"cronologia": True})
        self.assertEqual(de(), ["CronologIA"])
        chave = json.loads(_ler(S.INTEGRACAO_ARQ))["chave"]
        self.config(repor={"cronologia": True, "inventario": True})
        self.assertEqual(de(), ["InventarIA", "CronologIA"])
        os.remove(S.INTEGRACAO_ARQ)
        self.config(repor={"cronologia": True, "inventario": True}, lista=[{"produto": "Leite"}])
        self.assertIsNone(de(), "a lista mudou, quem pede não: o arquivo não é gravado de novo")
        S.usar_ferramenta("mudar_opcoes", {"remedios_do_cronologia": False}, "CorrerIA")
        self.assertEqual((de(), json.loads(_ler(S.INTEGRACAO_ARQ))["chave"]), (["InventarIA"], chave), "pelo CorrerIA também, com a mesma chave")
        self.config(repor={})
        self.assertIsNone(de(), "as duas desligadas: o arquivo some")
        with unittest.mock.patch.object(S.os, "replace", side_effect=OSError("sem espaço")):
            S.integracao_conferir({"repor": {"cronologia": True}})
        self.assertTrue(any("não consegui gravar" in m for m in self.log))
        S.integracao_conferir({"repor": {"cronologia": True}})
        self.assertEqual(de(), ["CronologIA"], "o que não gravou é gravado na próxima mudança")
        S.NAO_ABRIU["visto"] = None
        S.integracao_conferir({})
        self.assertEqual(de(), ["CronologIA"], "com o arquivo dos dados estragado, o de antes fica")

    def test_quem_pede_pelo_x_app(self):
        q = lambda v: self.S.compras_quem({"X-App": v} if v is not None else {})  # noqa: E731
        self.assertEqual([q(v) for v in (None, "", "InventarIA", "inventaria", "inventario", "CronologIA", "cronologia", "MemorIA", "x")],
                         ["InventarIA"] * 5 + ["CronologIA"] * 2 + ["MemorIA", None])

    def test_o_pedido_do_cronologia_leva_o_nome_dele(self):
        """1.151.0: no aviso da página, no registro e na origem da Reposição, que vai também no diário (a página aberta que
        gravava depois perdia a origem)."""
        S = self.S
        self.config(repor={"cronologia": True}, reposicao=[{"id": "r9", "nome": "Vitamina D", "cada": 1, "unidade": "mes", "desde": "2026-10-28"}])
        r = S.compras_fazer({"nome": "Dipirona 500 mg", "acao": "lista"}, "CronologIA")
        self.assertTrue(r["na_lista"])
        self.assertEqual(S.ler_config()["mudou_por"], "CronologIA")
        self.assertTrue(any(m.startswith("CronologIA: lista Dipirona") for m in self.log), self.log[-3:])
        S.compras_fazer({"nome": "Dipirona 500 mg", "acao": "repor", "dias": 30}, "CronologIA")
        S.compras_fazer({"nome": "Vitamina D", "acao": "repor", "dias": 60}, "CronologIA")
        self.assertEqual({x["nome"]: (x["cada"], x["origem"]) for x in S.ler_config()["reposicao"]}, {"Dipirona 500 mg": (1, "cronologia"), "Vitamina D": (2, "cronologia")})
        self.assertEqual([d["item"]["origem"] for d in S.DIARIO[-2:]], ["cronologia"] * 2, "a origem vai no diário")
        velho = {"reposicao": []}
        S.aplicar_diario(velho, S.DIARIO[-1])
        self.assertEqual((velho["reposicao"][0]["nome"], velho["reposicao"][0]["origem"]), ("Vitamina D", "cronologia"), "a página aberta junta com a origem")
        self.assertIn("Tirei Dipirona", S.compras_fazer({"nome": "Dipirona", "acao": "tirar_lista"}, "CronologIA")["texto"])
        self.assertIn("Tirado da Reposição", S.compras_fazer({"nome": "Vitamina D", "acao": "tirar_repor"}, "CronologIA")["texto"])

    def test_o_que_o_app_sabe_de_um_nome(self):
        self.config(**casa())
        c = self.S.compras_de("sabao liquido 3 l")
        self.assertEqual((c["na_lista"], c["vezes"], c["ultima"], c["compras"]), (True, 3, "2026-10-28", ["2026-10-28", "2026-10-05", "2026-09-01"]))
        self.assertEqual(c["reposicao"], {"nome": "Sabão líquido 3 L", "cada": 1, "unidade": "mes", "texto": self.S._repor_cada({"cada": 1, "unidade": "mes"}), "proxima": "2026-11-28", "na_hora": False})
        h = self.S.compras_de("Creme de Mãos")
        self.assertEqual((h["na_lista"], h["vezes"], h["ultima"], h["reposicao"]), (False, 1, "2026-08-10", None), "fora da lista: as compras do histórico")
        s = self.S.compras_de("Leite integral")
        self.assertEqual((s["na_lista"], s["vezes"], s["ultima"]), (True, 0, ""), "um item só com o nome")
        n = self.S.compras_de("Pasta térmica")
        self.assertEqual((n["na_lista"], n["vezes"], n["compras"], n["reposicao"]), (False, 0, [], None))

    def test_o_nome_parecido_acha_o_item(self):
        """1.48.0: "Creme de Mãos" (o consumível) acha "Creme de mãos 50 g" (o item daqui); nunca outro tipo de coisa."""
        P = self.S.nome_parecido
        nomes = ["Creme de leite", "Creme de mãos Nivea 50 g", "Sabão líquido 3 L", "Sabão em pó", "Leite integral"]
        self.assertEqual(P("Creme de Mãos", nomes), "Creme de mãos Nivea 50 g")
        self.assertEqual(P("creme para a mão", nomes), "Creme de mãos Nivea 50 g", "sem o plural e sem as palavras vazias")
        self.assertEqual(P("Sabão líquido", nomes), "Sabão líquido 3 L")
        self.assertEqual(P("Sabão", nomes), "Sabão líquido 3 L", "dois igualmente perto: o primeiro da lista")
        self.assertEqual(P("Sabão líquido de coco", nomes + ["Sabão líquido de coco Ypê 1 L"]), "Sabão líquido de coco Ypê 1 L", "entre vários, o de nome mais perto")
        self.assertEqual(P("sabao liquido 3 l", nomes), "Sabão líquido 3 L", "o igual vem antes do parecido")
        self.assertIsNone(P("Creme dental", nomes), "uma palavra a mais dos dois lados: outro produto")
        self.assertIsNone(P("Leite de coco", nomes))
        self.assertIsNone(P("Mãos", nomes), "o tipo (a primeira palavra) tem de ser o mesmo")
        self.assertIsNone(P("500 g", nomes), "só o tamanho não é um nome")
        self.assertIsNone(P("Pasta térmica", []))
        self.config(**dict(casa(), lista=[{"produto": "Creme de mãos Nivea 50 g", "compras": ["2026-10-30"]}], historico=[],
                           reposicao=[{"id": "r2", "nome": "Creme de mãos Nivea 50 g", "cada": 2, "unidade": "mes", "desde": "2026-10-30"}]))
        c = self.S.compras_de("Creme de Mãos")
        self.assertEqual((c["item"], c["na_lista"], c["ultima"], c["reposicao"]["nome"]), ("Creme de mãos Nivea 50 g", True, "2026-10-30", "Creme de mãos Nivea 50 g"))
        r = self.S.compras_fazer({"nome": "Creme de Mãos", "acao": "lista"})
        self.assertIn("já está na lista", r["texto"])
        self.assertEqual(len(self.S.ler_config()["lista"]), 1, "não entra outro com o nome do InventarIA")
        r = self.S.compras_fazer({"nome": "Creme de Mãos", "acao": "repor", "dias": 180})
        reps = self.S.ler_config()["reposicao"]
        self.assertEqual([(x["nome"], x["cada"]) for x in reps], [("Creme de mãos Nivea 50 g", 6)], "muda a Reposição do item parecido")
        self.assertEqual(self.S.compras_de("Pasta térmica")["item"], "")

    def test_com_varias_listas_prontas_usa_a_lista_padrao_quando_nao_diz_qual(self):
        self.config(**dict(casa(), opcoes={"listas": True}, listas=[{"id": "l1", "nome": "Mercado"}, {"id": "l2", "nome": "Farmácia", "padrao": True}]))
        self.assertEqual(self.S.compras_de("Pasta térmica")["listas"], ["Mercado", "Farmácia"])
        self.assertEqual(self.S.compras_de("Pasta térmica")["lista_padrao"], "Farmácia")
        # sem informar lista, entra automaticamente na lista padrão
        r_pad = self.S.compras_fazer({"nome": "Pasta térmica", "acao": "lista"})
        self.assertIn("Farmácia", r_pad["texto"])
        item = next(i for i in self.S.ler_config()["lista"] if isinstance(i, dict) and i.get("produto") == "Pasta térmica")
        self.assertEqual(item["listas"], ["l2"])
        # informando outra lista explícita, entra também na escolhida
        r = self.S.compras_fazer({"nome": "Pasta térmica", "acao": "lista", "lista": "mercado"})
        self.assertIn("Mercado", r["texto"])
        item = next(i for i in self.S.ler_config()["lista"] if isinstance(i, dict) and i.get("produto") == "Pasta térmica")
        self.assertEqual(item["listas"], ["l2", "l1"])
        # sem nenhuma marcada como padrão no JSON, a primeira vira padrão automaticamente
        self.config(**dict(casa(), opcoes={"listas": True}, listas=[{"id": "l1", "nome": "Mercado"}, {"id": "l2", "nome": "Farmácia"}]))
        self.assertEqual(self.S.compras_de("Pasta térmica")["lista_padrao"], "Mercado")
        self.config(**dict(casa(), opcoes={"listas": True}, listas=[{"id": "l1", "nome": "Mercado"}]))
        self.assertEqual(self.S.compras_de("Pasta térmica")["listas"], [], "uma lista só: não há o que perguntar")
        self.config(**casa())
        self.assertEqual(self.S.compras_de("Pasta térmica")["listas"], [], "sem as listas prontas")

    def test_por_na_lista_traz_do_historico_e_repor_pela_duracao(self):
        self.config(**casa())
        r = self.S.compras_fazer({"nome": "Creme de mãos", "acao": "lista"})
        self.assertEqual((r["na_lista"], r["vezes"]), (True, 1))
        self.assertIn("Pus Creme de mãos na lista", r["texto"])
        cfg = self.S.ler_config()
        self.assertEqual([x for x in cfg["historico"] if x["produto"] == "Creme de mãos"], [], "saiu do histórico")
        self.assertIn("já está na lista", self.S.compras_fazer({"nome": "Creme de mãos", "acao": "lista"})["texto"])
        r = self.S.compras_fazer({"nome": "Creme de mãos", "acao": "repor", "dias": 180})
        self.assertEqual((r["reposicao"]["cada"], r["reposicao"]["unidade"], r["reposicao"]["proxima"]), (6, "mes", "2027-05-02"))
        rep = next(x for x in self.S.ler_config()["reposicao"] if x["nome"] == "Creme de mãos")
        self.assertEqual(rep["origem"], "inventario")
        self.assertEqual(self.S.DIARIO[-1]["tipo"], "repor")
        self.assertEqual([self.S._dias_em_cada(d) for d in (7, 14, 15, 30, 365, 730, 3650, 3651, 0, -3, "x", True, None)],
                         [(1, "semanas"), (2, "semanas"), (15, "dias"), (1, "meses"), (365, "dias"), (24, "meses"), (122, "meses"), None, None, None, None, None, None])
        for ruim, diz in (({"nome": "Creme", "acao": "apagar"}, "acao vale lista, repor, tirar_lista ou tirar_repor"), ({"nome": "Creme", "acao": "repor"}, "mande dias"),
                          ({"nome": "", "acao": "lista"}, "")):
            with self.assertRaises(self.S.ErroFerramenta) as e:
                self.S.compras_fazer(ruim)
            self.assertIn(diz, str(e.exception))
        # 1.94.0: tirar da lista e tirar da Reposição pela ficha do consumível
        r = self.S.compras_fazer({"nome": "Creme de mãos", "acao": "tirar_lista"})
        self.assertFalse(r["na_lista"])
        self.assertIn("Tirei Creme de mãos da lista", r["texto"])
        self.assertIn("não está na lista", self.S.compras_fazer({"nome": "Creme de mãos", "acao": "tirar_lista"})["texto"])
        r = self.S.compras_fazer({"nome": "Creme de mãos", "acao": "tirar_repor"})
        self.assertIsNone(r["reposicao"])
        self.assertIn("Tirado da Reposição", r["texto"])
        self.assertIn("não está na Reposição", self.S.compras_fazer({"nome": "Creme de mãos", "acao": "tirar_repor"})["texto"])


class InventarioFalso:
    """O InventarIA de mentira: /api/integracao/consumiveis e, 1.87.0 de lá, o POST .../comprado (guarda o que recebeu)."""

    def __init__(self, consumiveis):
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        dono = self
        self.pedidos, self.consumiveis, self.status = [], consumiveis, 200
        self.mudo = False  # 1.153.6: fechado (a leitura e os pedidos)
        self.cai = False  # 1.153.8: recebe o pedido e não responde
        self.extra = {}  # 1.105.0: o que mais vai na resposta (os gostos e os odiados)
        self.resposta = {"id": "con-001", "dura_ate": "2027-05-02"}  # a do comprado e a do desfazer

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _manda(self, st, corpo):
                dado = json.dumps(corpo).encode()
                self.send_response(st)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(dado)))
                self.end_headers()
                self.wfile.write(dado)

            def do_GET(self):
                if dono.mudo:
                    return self._manda(503, {"error": "fechado"})
                self._manda(200, dict({"versao": "1.87.0", "ligado": True, "consumiveis": dono.consumiveis}, **dono.extra))

            def do_POST(self):
                corpo = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                if dono.mudo:
                    return self._manda(503, {"error": "fechado"})
                dono.pedidos.append({"caminho": self.path, "corpo": corpo, "chave": self.headers.get("Authorization")})
                if dono.cai:
                    return
                if dono.status != 200:
                    return self._manda(dono.status, {"error": "x"})
                self._manda(200, dono.resposta)

        self.http = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def liga(self, S):
        pasta = os.path.join(S.SHARE_CASA, "inventario")
        os.makedirs(pasta, exist_ok=True)
        with open(os.path.join(pasta, "integracao.json"), "w", encoding="utf-8") as f:
            json.dump({"url": f"http://127.0.0.1:{self.http.server_address[1]}", "chave": "chave-do-inventario"}, f)

    def fecha(self):
        self.http.shutdown()
        self.http.server_close()


class ComprouAvisaOInventario(Cenario):
    """1.49.0: o Comprei hoje (da tela e da CorrerIA) recomeça a Reposição do item e avisa o InventarIA."""

    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: HOJE
        self.inv = InventarioFalso([{"id": "con-001", "nome": "Creme de mãos", "categoria": "Higiene", "duracao_dias": 180}])
        self.inv.liga(self.S)
        self.addCleanup(self.inv.fecha)

    def test_o_aviso_ao_inventario(self):
        self.config(**casa())
        r = self.S.inventario_comprado("Creme de mãos", 90)
        self.assertEqual(r, {"ok": True, "dura_ate": "2027-05-02", "aviso": ""})
        p = self.inv.pedidos[-1]
        self.assertEqual((p["caminho"], p["corpo"], p["chave"]), ("/api/integracao/consumiveis/comprado", {"nome": "Creme de mãos", "dias": 90}, "Bearer chave-do-inventario"))
        self.S.inventario_comprado("Creme de mãos")
        self.assertEqual(self.inv.pedidos[-1]["corpo"], {"nome": "Creme de mãos"}, "sem os dias: só recomeça a contar")
        self.inv.status = 404
        self.assertEqual(self.S.inventario_comprado("Leite"), {"ok": False, "aviso": ""}, "não é um consumível de lá: nada a dizer")
        self.inv.status = 500
        self.assertEqual(self.S.inventario_comprado("Creme de mãos")["aviso"], "O InventarIA não respondeu: a compra fica guardada e vai para lá depois.")
        n = len(self.inv.pedidos)
        self.config(**dict(casa(), repor={"inventario": False}))
        self.assertEqual(self.S.inventario_comprado("Creme de mãos"), {"ok": False, "aviso": ""})
        self.assertEqual(len(self.inv.pedidos), n, "com a chave desligada, nada é chamado")

    def test_a_compra_pela_correria_recomeca_a_reposicao_e_avisa(self):
        self.config(**dict(casa(), lista=[{"produto": "Creme de mãos Nivea 50 g", "compras": []}, {"produto": "Sabão líquido 3 L", "compras": []}], historico=[]))
        cfg = self.S.ler_config()
        texto, mud = self.S._ferr_comprei({"produto": "Creme de mãos Nivea 50 g", "dura_dias": 90}, cfg, {})
        rep = next(x for x in cfg["reposicao"] if x["nome"] == "Creme de mãos")
        self.assertEqual((rep["cada"], rep["unidade"], rep["desde"], rep["origem"]), (3, "mes", HOJE, "inventario"), "entra na Reposição com o nome do consumível")
        self.assertIn("volta em 02/02/2027", texto)
        self.assertIn("O InventarIA já sabe.", texto)
        self.assertEqual(self.inv.pedidos[-1]["corpo"], {"nome": "Creme de mãos", "dias": 90})
        self.assertEqual(mud["repor"]["nome"], "Creme de mãos", "a Reposição vai no diário, para a página aberta juntar")
        velho = {"reposicao": []}
        self.S.aplicar_diario(velho, dict(mud, rev=9))
        self.assertEqual(velho["reposicao"][0]["nome"], "Creme de mãos")
        n = len(self.inv.pedidos)
        texto, mud = self.S._ferr_comprei({"produto": "Sabão líquido 3 L"}, cfg, {})
        sab = next(x for x in cfg["reposicao"] if x["nome"] == "Sabão líquido 3 L")
        self.assertEqual((sab["desde"], sab["cada"]), (HOJE, 1), "sem a duração: a mesma, contando da compra")
        self.assertEqual(len(self.inv.pedidos), n, "não é um consumível: o InventarIA não é chamado")
        with self.assertRaises(self.S.ErroFerramenta):
            self.S._ferr_comprei({"produto": "Sabão líquido 3 L", "data": "2026-11-01", "dura_dias": 0}, cfg, {})

    def test_o_inventario_e_chamado_fora_da_trava_da_configuracao(self):
        """A revisão: o InventarIA responde em até 6 s por endereço; com o comprei segurando a _cfg_trava, o Salvar da tela
        esperava esse tempo todo. E a compra recusada (dura_dias errado) não anota o preço pago."""
        S = self.S
        self.config(**dict(casa(), lista=[{"produto": "Creme de mãos Nivea 50 g", "compras": []}], historico=[]))
        travada = []
        cons, avisa = S.consumiveis_inventario, S.inventario_comprado
        S.consumiveis_inventario = lambda: (travada.append(S._cfg_trava.locked()), cons())[1]
        S.inventario_comprado = lambda *a: (travada.append(S._cfg_trava.locked()), avisa(*a))[1]
        with self.assertRaisesRegex(S.ErroFerramenta, "dura_dias"):
            S.usar_ferramenta("comprei", {"produto": "Creme de mãos Nivea 50 g", "preco_pago": 32.9, "dura_dias": 0}, "CorrerIA")
        self.assertEqual(S.pagos_de("Creme de mãos Nivea 50 g"), [], "recusada: nada anotado")
        texto = S.usar_ferramenta("comprei", {"produto": "Creme de mãos Nivea 50 g", "preco_pago": 32.9, "dura_dias": 90}, "CorrerIA")
        self.assertEqual(travada[-2:], [False, False], "a lista dos consumíveis e o aviso, os dois sem a trava")
        self.assertTrue(texto.startswith("Anotei a compra de Creme de mãos Nivea 50 g em 02/11/2026. Pago: R$ 32,90. Na Reposição, Creme de mãos volta em"), texto)
        self.assertTrue(texto.endswith(" O InventarIA já sabe."), texto)
        self.assertEqual(self.inv.pedidos[-1]["corpo"], {"nome": "Creme de mãos", "dias": 90})
        self.assertEqual(S.ler_config()["reposicao"][-1]["origem"], "inventario")
        self.assertEqual(S.DIARIO[-1]["repor"]["nome"], "Creme de mãos")


class VariosDeUmaVez(Cenario):
    """1.154.0 (a ideia ME-N01): os ingredientes de uma folha do MemorIA."""
    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: HOJE

    def varios(self, acao, *nomes):
        return self.S.compras_fazer({"acao": acao, "nomes": list(nomes)}, "MemorIA")

    def lista(self):
        return [self.S.nome_item(i) for i in self.S.ler_config()["lista"]]

    def test_saber_so_le(self):
        self.config(**dict(casa(), repor={"memoria": True}))
        rev = self.S.ler_config()["rev"]
        r = {x["nome"]: x for x in self.varios("saber_varios", "Leite", " Creme  de mãos ", "Canela", "leite", "x", "")["itens"]}
        self.assertEqual(list(r), ["Leite", "Creme de mãos", "Canela"], "um de cada nome, sem os vazios")
        self.assertEqual(r["Leite"], {"nome": "Leite", "item": "Leite integral", "na_lista": True, "ultima": r["Leite"]["ultima"]})
        self.assertEqual((r["Creme de mãos"]["na_lista"], r["Creme de mãos"]["ultima"]), (False, "2026-08-10"))
        self.assertEqual((r["Canela"]["na_lista"], r["Canela"]["ultima"] or ""), (False, ""))
        self.assertEqual(self.S.ler_config()["rev"], rev, "nada foi gravado")

    def test_por_e_tirar_numa_gravacao_so(self):
        self.config(**dict(casa(), repor={"memoria": True}))
        rev, antes = self.S.ler_config()["rev"], self.lista()
        r = self.varios("lista_varios", "Leite", "Creme de mãos", "Farinha", "Leite integral")
        self.assertEqual((r["postos"], r["novos"], r["lista"]), (["Leite", "Creme de mãos", "Farinha"],) * 2 + ("",), "o Leite escolhido é outro produto; o Leite integral já estava")
        self.assertEqual(self.lista(), antes + ["Leite", "Creme de mãos", "Farinha"])
        self.assertEqual(self.S.ler_config()["rev"], rev + 1, "uma gravação só")
        creme = next(i for i in self.S.ler_config()["lista"] if self.S.nome_item(i) == "Creme de mãos")
        self.assertEqual(creme["compras"], ["2026-08-10"], "volta do histórico com as compras")
        self.assertEqual(self.varios("lista_varios", "Farinha"), {"versao": self.S.VERSAO, "postos": [], "novos": [], "lista": ""})
        self.assertEqual(self.varios("tirar_varios", "Leite", "Creme de mãos", "Farinha", "Canela")["tirados"], ["Leite", "Creme de mãos", "Farinha"])
        self.assertEqual(self.lista(), antes)
        self.assertEqual(next(h for h in self.S.ler_config()["historico"] if h["produto"] == "Creme de mãos")["compras"], ["2026-08-10"])

    def test_com_listas_prontas_vai_para_a_padrao(self):
        self.config(**dict(casa(), lista=[{"produto": "Leite integral", "compras": [], "listas": ["men"]}], repor={"memoria": True}, opcoes={"listas": True},
                           listas=[{"id": "sem", "nome": "Semanal", "padrao": True}, {"id": "men", "nome": "Mensal"}]))
        r = self.varios("lista_varios", "Farinha", "Leite integral")
        self.assertEqual((r["postos"], r["novos"], r["lista"]), (["Farinha", "Leite integral"], ["Farinha"], "Semanal"), "o que já existia entra na lista, e o Desfazer não o apaga")

    def test_os_nomes(self):
        self.config(**dict(casa(), repor={"memoria": True}))
        for nomes in ([], None, "Leite", ["", "x"]):
            with self.assertRaisesRegex(self.S.ErroFerramenta, "Mande nomes"):
                self.S.compras_fazer({"acao": "lista_varios", "nomes": nomes}, "MemorIA")

    def test_a_versao_anterior_que_nao_grava_nao_segura(self):
        self.config(**dict(casa(), repor={"memoria": True}))
        with unittest.mock.patch.object(self.S, "guardar_versao", side_effect=OSError("disco")), unittest.mock.patch.object(self.S, "sync_ligado", return_value=True), \
                unittest.mock.patch.object(self.S, "_sincronizar_logo") as sync:
            self.assertEqual(self.varios("lista_varios", "Farinha")["postos"], ["Farinha"])
        sync.assert_called_once()


class ComprasPelaAPI(Servidor):
    @classmethod
    def prepara(cls):
        cls.S.gravar_config(dict({"cep": "88000-000", "raio_km": 2, "categorias": ["mercados"]}, **casa()))

    def pedir(self, metodo="GET", caminho="/api/integracao/compras?nome=Creme%20de%20m%C3%A3os", corpo=None, chave=None, app=None):
        chave = self.S.integracao_chave() if chave is None else chave
        req = urllib.request.Request(f"http://127.0.0.1:{self.porta}{caminho}", method=metodo,
                                     data=json.dumps(corpo).encode() if corpo is not None else None,
                                     headers=dict({"Authorization": f"Bearer {chave}", "Content-Type": "application/json"}, **({"X-App": app} if app else {})))
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def test_a_rota_com_a_chave(self):
        self.assertEqual(self.pedir(chave="errada")[0], 401)
        self.assertEqual(self.pedir(chave=self.S.correria_chave())[0], 401, "a chave do CorrerIA não vale aqui")
        st, c = self.pedir()
        self.assertEqual((st, c["na_lista"], c["ultima"]), (200, False, "2026-08-10"))
        self.assertEqual(self.pedir(caminho="/api/integracao/compras")[0], 400)
        st, r = self.pedir("POST", "/api/integracao/compras", {"nome": "Creme de mãos", "acao": "lista"})
        self.assertEqual((st, r["na_lista"]), (200, True))
        self.assertEqual(self.pedir("POST", "/api/integracao/compras", {"nome": "Creme de mãos", "acao": "x"})[0], 400)
        self.assertEqual(self.pedir("POST", "/api/integracao/compras", ["x"])[0], 400)
        # 1.49.0: a rota da página para o Comprei hoje (pelo ingress, sem chave): sem o InventarIA na casa, nada a fazer
        st, r = self.pedir("POST", "/api/reposicao/comprado", {"nome": "Creme de mãos", "dias": 90}, chave="")
        self.assertEqual((st, r["ok"]), (200, False))
        self.assertEqual(self.pedir("POST", "/api/reposicao/comprado", {"nome": "Creme de mãos", "dias": 0}, chave="")[0], 400)
        self.assertEqual(self.pedir("POST", "/api/reposicao/comprado", {"nome": ""}, chave="")[0], 400)
        # 1.153.0: e o Desfazer dele
        st, r = self.pedir("POST", "/api/reposicao/desfeito", {"nome": "Creme de mãos", "dura_ate": "2026-08-20"}, chave="")
        self.assertEqual((st, r["ok"]), (200, False))
        self.assertEqual(self.pedir("POST", "/api/reposicao/desfeito", {"nome": "Creme de mãos", "dura_ate": ""}, chave="")[0], 200, "1.153.4: vazio, não tinha duração")
        for ruim in ({"nome": "", "dura_ate": "2026-08-20"}, {"nome": "Creme de mãos"}, {"nome": "Creme de mãos", "dura_ate": None}, {"nome": "Creme de mãos", "dura_ate": 0}, {"nome": "Creme de mãos", "dura_ate": "20/08"}, ["x"]):
            self.assertEqual(self.pedir("POST", "/api/reposicao/desfeito", ruim, chave="")[0], 400)
        self.assertTrue(os.path.exists(self.S.INTEGRACAO_ARQ), "o servidor grava o arquivo ao subir")

    def test_os_ingredientes_do_memoria(self):
        """1.154.0: o MemorIA, com a chave dele, pergunta, põe e tira vários nomes de uma vez."""
        cfg = self.pede("GET", "/api/estado")[1]["config"]
        self.addCleanup(lambda: self.pede("PUT", "/api/config", dict(self.pede("GET", "/api/estado")[1]["config"], repor={"inventario": True})))
        rota = "/api/integracao/compras"
        self.assertEqual(self.pedir("POST", rota, {"acao": "saber_varios", "nomes": ["Farinha"]}, app="MemorIA")[0], 401)
        self.assertEqual(self.pede("PUT", "/api/config", dict(cfg, repor={"memoria": True}))[0], 200)
        self.assertEqual(json.loads(_ler(self.S.INTEGRACAO_ARQ))["compras_de"], ["MemorIA"])
        st, r = self.pedir("POST", rota, {"acao": "saber_varios", "nomes": ["Farinha", "Leite"]}, app="MemorIA")
        self.assertEqual((st, [(x["nome"], x["na_lista"]) for x in r["itens"]]), (200, [("Farinha", False), ("Leite", True)]))
        st, r = self.pedir("POST", rota, {"acao": "lista_varios", "nomes": ["Farinha", "Ovos"]}, app="MemorIA")
        self.assertEqual((st, r["postos"], r["novos"]), (200, ["Farinha", "Ovos"], ["Farinha", "Ovos"]))
        self.assertEqual(self.pede("GET", "/api/estado")[1]["config"]["mudou_por"], "MemorIA")
        self.assertEqual(self.pedir("POST", rota, {"acao": "tirar_varios", "nomes": ["Farinha", "Ovos"]}, app="MemorIA")[1]["tirados"], ["Farinha", "Ovos"])
        self.assertEqual(self.pedir("POST", rota, {"acao": "lista_varios", "nomes": []}, app="MemorIA")[0], 400)

    def test_cada_app_com_a_chave_dele(self):
        """1.151.0: o CronologIA só com os Remédios do CronologIA ligados, e o InventarIA só com os Consumíveis do InventarIA. A
        recusa diz qual opção ligar, e a tela ligando vale na hora."""
        def liga(**repor):
            cfg = self.pede("GET", "/api/estado")[1]["config"]
            self.assertEqual(self.pede("PUT", "/api/config", dict(cfg, repor=repor))[0], 200)
        nao = lambda opcao: (401, {"erro": f"O EconomIA recusou. Lá, ligue Mais › Configurações › Opções › {opcao}."})  # noqa: E731
        rota, corpo = "/api/integracao/compras", {"nome": "Dipirona", "acao": "lista"}
        self.addCleanup(liga, inventario=True)
        liga(inventario=True)
        self.assertEqual(self.pedir("POST", rota, corpo, app="CronologIA"), nao("Reposição › Remédios do CronologIA"))
        self.assertEqual(self.pedir(app="InventarIA")[0], 200)
        liga(cronologia=True)
        self.assertEqual(json.loads(_ler(self.S.INTEGRACAO_ARQ))["compras_de"], ["CronologIA"], "o arquivo muda na hora")
        st, r = self.pedir("POST", rota, corpo, app="CronologIA")
        self.assertEqual((st, r["na_lista"], r["item"]), (200, True, "Dipirona"))
        self.assertEqual(self.pede("GET", "/api/estado")[1]["config"]["mudou_por"], "CronologIA")
        self.assertEqual(self.pedir(app="InventarIA"), nao("Reposição › Consumíveis do InventarIA"))
        self.assertEqual(self.pedir(), nao("Reposição › Consumíveis do InventarIA"), "sem o X-App, quem pede é o InventarIA")
        self.assertEqual(self.pedir(app="MemorIA"), nao("Lista de compras › Receitas do MemorIA"))
        self.assertEqual(self.pedir(app="CronologIA", chave="errada"), nao("Reposição › Remédios do CronologIA"))
        liga()
        self.assertEqual(self.pedir("POST", rota, corpo, app="CronologIA"), nao("Reposição › Remédios do CronologIA"))
        self.assertFalse(os.path.exists(self.S.INTEGRACAO_ARQ))


class NotaFiscal(Cenario):
    """1.158.0 (a ideia EC-N01): a nota fiscal lida no InventarIA marca a lista daqui, com o preço pago."""

    def setUp(self):
        super().setUp()
        self.S.hoje_br = lambda: HOJE

    def casa(self, *nomes, **mais):
        self.config(**{"lista": [{"produto": n, "compras": []} for n in nomes], "repor": {"inventario": True}, **mais})

    def ver(self, *linhas, **mais):
        r = self.S.compras_fazer({"acao": "nota_ver", "data": HOJE, "itens": [x if isinstance(x, dict) else {"nome": x} for x in linhas], **mais})
        nome = lambda n: linhas[n]["nome"] if isinstance(linhas[n], dict) else linhas[n]  # noqa: E731
        return {c["produto"]: [nome(n) for n in c["linhas"]] for c in r["certos"]}, {nome(d["linha"]): d["opcoes"] for d in r["duvidas"]}

    def item(self, nome):
        return next(i for i in self.S.ler_config()["lista"] if self.S.nome_item(i) == nome)

    def test_o_que_casa_com_certeza(self):
        self.casa("Leite", "Leite integral", "Arroz 5 kg", "Bananas", "Pão", "Queijo", "Açúcar", "Coxinha da asa ou asinha", "Creme de leite")
        certos, duvidas = self.ver("LEITE INTEGRAL AURORA 1L", "ARROZ LUME T1 5KG", {"nome": "BANANA PRATA", "un": "KG"}, "PAO FRANCES", "PAO DE QUEIJO LUME 400G",
                                   "Leite Condensado Lume 395g", "ACUCAR REFINADO LUME 1KG", "ACUCAR CRISTAL AURORA 1KG", "ASINHA FGO CONG 1KG", "SACOLA PLASTICA", "", "x")
        self.assertEqual(certos, {"Leite integral": ["LEITE INTEGRAL AURORA 1L"], "Arroz 5 kg": ["ARROZ LUME T1 5KG"], "Bananas": ["BANANA PRATA"], "Pão": ["PAO FRANCES"],
                                  "Açúcar": ["ACUCAR REFINADO LUME 1KG", "ACUCAR CRISTAL AURORA 1KG"], "Coxinha da asa ou asinha": ["ASINHA FGO CONG 1KG"]},
                         "o Leite integral, que diz mais que o Leite; o pão de queijo não é o Pão nem o Queijo")
        self.assertEqual(duvidas, {})

    def test_o_que_a_pessoa_escolhe(self):
        self.casa("Leite", "Sabão em pó", "Arroz 5 kg", "Creme de leite", "Café Lume tradicional", "Café Lume forte", "Detergente neutro", "Pão")
        certos, duvidas = self.ver("SAB PO LUME 800G", "LTE DESN AURORA 1L", "CR LEITE AURORA 200G", "ARROZ LUME 1KG", "CAFE LUME 500G", "PO DESCOLORANTE", "MACA GALA")
        self.assertEqual(certos, {})
        self.assertEqual(duvidas, {"SAB PO LUME 800G": ["Sabão em pó"], "LTE DESN AURORA 1L": ["Leite"], "CR LEITE AURORA 200G": ["Creme de leite", "Leite"],
                                   "ARROZ LUME 1KG": ["Arroz 5 kg"], "CAFE LUME 500G": ["Café Lume forte", "Café Lume tradicional"]},
                         "abreviado, de outro tamanho ou com menos palavras: pergunta")
        self.casa("Leite")
        self.assertEqual(self.ver("LEITE AURORA 1L", "LTE DESN AURORA 1L"), ({"Leite": ["LEITE AURORA 1L"]}, {}), "o Leite já está certo: a abreviada não pergunta")
        self.casa("Leite", "leite 1 L")
        self.assertEqual(self.ver("LEITE AURORA 1L"), ({}, {"LEITE AURORA 1L": ["Leite", "leite 1 L"]}), "dois que dizem o mesmo: pergunta")

    def test_o_nome_da_nota_e_o_completo(self):
        self.casa("Detergente neutro")
        self.assertEqual(self.ver({"nome": "Detergente Neutro Lume 500 ml", "original": "DET NEUT LUME"})[0], {"Detergente neutro": ["Detergente Neutro Lume 500 ml"]})
        self.S.vocab()["marcas"].add("aurora")
        self.addCleanup(self.S.vocab()["marcas"].discard, "aurora")
        self.assertEqual(self.ver("Aurora Detergente Neutro")[0], {"Detergente neutro": ["Aurora Detergente Neutro"]}, "a marca na frente")
        for itens in (None, [], [{"nome": ""}, "x"], "Leite"):
            with self.assertRaisesRegex(self.S.ErroFerramenta, "Mande os itens da nota"):
                self.S.compras_fazer({"acao": "nota_ver", "itens": itens})

    def comprei(self, *itens, **mais):
        return self.S.compras_fazer({"acao": "nota_comprei", "data": HOJE, "loja": "SUPERMERCADO SOLARIS LTDA", "total": 60.5,
                                     "itens": [{"produto": p, "valor": v, "qtd": q} for p, v, q in itens], **mais})

    def test_marca_com_o_preco_e_desfaz(self):
        S = self.S
        self.casa(lista=[{"produto": "Leite", "compras": ["2026-10-20"], "listas": ["sem", "men"]}, {"produto": "Café", "compras": [], "listas": ["sem"]}, "Pão"],
                  opcoes={"listas": True}, listas=[{"id": "sem", "nome": "Semanal", "padrao": True}, {"id": "men", "nome": "Mensal", "comprados": ["leite"]}],
                  reposicao=[{"id": "r1", "nome": "Café", "cada": 1, "unidade": "mes", "desde": "2026-10-01"}])
        antes, rev = S.ler_config(), S.ler_config()["rev"]
        with unittest.mock.patch.object(S, "inventario_comprado") as avisou, unittest.mock.patch.object(S, "_sincronizar_logo") as ha:
            r = self.comprei(("Leite", 9.98, 2), ("Leite", 6.02, 1), ("Café", "21,90", 1), ("Pão", 5.32, 0.532), ("Arroz", 30, 1))
            self.assertEqual((r["marcados"], avisou.called, ha.called), (["Leite", "Café", "Pão"], False, False), "o Arroz não está na lista; o InventarIA já sabe")
        cfg = S.ler_config()
        self.assertEqual(cfg["rev"], rev + 1, "uma gravação só")
        self.assertEqual([self.item(n)["compras"] for n in ("Leite", "Café", "Pão")], [["2026-10-20", HOJE], [HOJE], [HOJE]])
        self.assertEqual([sorted(l.get("comprados") or []) for l in cfg["listas"]], [["cafe", "leite"], ["leite"]])
        self.assertEqual(cfg["reposicao"][0]["desde"], HOJE, "a Reposição recomeça")
        self.assertEqual([S.pagos_de(n)[-1][:2] for n in ("Leite", "Café", "Pão")], [[HOJE, 5.33], [HOJE, 21.9], [HOJE, 10.0]], "o preço de um, e o do quilo")
        self.assertEqual([(e["fonte"], e["total"]) for e in S.gastos_ler(HOJE)["dias"][HOJE]], [("nota", 60.5)], "o total da nota, uma vez")
        self.assertEqual(self.ver("LEITE AURORA 1L", "CAFE LUME 500G"), ({}, {}), "a mesma nota de novo: nada a marcar")
        self.assertEqual(S.compras_fazer({"acao": "nota_desfazer", "id": r["id"]})["ok"], True)
        cfg = S.ler_config()
        self.assertEqual([self.item(n)["compras"] for n in ("Leite", "Café", "Pão")], [["2026-10-20"], [], []])
        self.assertEqual([sorted(l.get("comprados") or []) for l in cfg["listas"]], [[], ["leite"]], "o que a Mensal já tinha fica")
        self.assertEqual((cfg["reposicao"][0]["desde"], [S.pagos_de(n) for n in ("Leite", "Café", "Pão")]), ("2026-10-01", [[], [], []]))
        self.assertFalse(S.gastos_ler(HOJE)["dias"].get(HOJE))
        self.assertEqual(len(antes["lista"]), len(cfg["lista"]))
        with self.assertRaisesRegex(S.ErroFerramenta, "não dá mais para desfazer"):
            S.compras_fazer({"acao": "nota_desfazer", "id": r["id"]})

    def test_a_nota_de_outro_dia(self):
        S = self.S
        self.casa(lista=[{"produto": "Leite", "compras": ["2026-10-30"], "listas": ["sem"]}, {"produto": "Café", "compras": [], "listas": ["sem"]}], opcoes={"listas": True},
                  listas=[{"id": "sem", "nome": "Semanal"}], reposicao=[{"id": "r1", "nome": "Leite", "cada": 1, "unidade": "semana", "desde": "2026-10-30"}],
                  sync={"ativo": True, "entidade": "todo.casa"})
        with unittest.mock.patch.object(S, "_sincronizar_logo") as ha:
            r = self.comprei(("Leite", 5, 1), ("Café", 0, 0), data="2026-10-25", total=None)
            self.assertTrue(ha.called)
        cfg = S.ler_config()
        self.assertEqual((cfg["listas"][0]["comprados"], cfg["reposicao"][0]["desde"]), (["cafe"], "2026-10-30"), "o Leite foi comprado depois da nota: segue como está")
        self.assertEqual((self.item("Leite")["compras"], S.pagos_de("Leite"), S.pagos_de("Café")), (["2026-10-25", "2026-10-30"], [["2026-10-25", 5.0, "SUPERMERCADO SOLARIS LTDA"]], []))
        diario = S.DIARIO[-2:]
        pagina = {"lista": [{"produto": "Leite", "compras": []}, {"produto": "Café", "compras": [], "listas": ["sem"]}], "opcoes": {"listas": True}, "listas": [{"id": "sem", "nome": "Semanal"}]}
        for d in diario:
            S.aplicar_diario(pagina, d)
        self.assertEqual((pagina["listas"][0]["comprados"], pagina["lista"][1]["compras"]), (["cafe"], ["2026-10-25"]), "a página aberta junta a compra de outro dia")
        S.compras_fazer({"acao": "nota_desfazer", "id": r["id"]})
        S.aplicar_diario(pagina, S.DIARIO[-1])
        self.assertEqual((pagina["listas"][0]["comprados"], pagina["lista"][1]["compras"]), ([], []))
        self.assertEqual(S._nota_dia({"data": "2026-12-25"}), HOJE, "um dia que não chegou é hoje")

    def test_a_loja_com_o_nome_das_ofertas(self):
        S, of = self.S, {"categorias": [{"id": "mercados", "redes": [{"id": "lume", "nome": "Lume"}, {"id": "lumec", "nome": "Lume Center"}]}]}
        self.assertEqual([S._loja_da_nota(n, {}, of) for n in ("SUPERMERCADO LUME LTDA", "LUME CENTER S/A", "Mercado  da Ana", None)], ["Lume", "Lume Center", "Mercado da Ana", ""])

    def test_o_que_nao_da(self):
        S = self.S
        self.casa("Leite")
        with self.assertRaisesRegex(S.ErroFerramenta, "não estão mais na lista"):
            self.comprei(("Arroz", 5, 1))
        with self.assertRaisesRegex(S.ErroFerramenta, "acao vale"):
            S.compras_fazer({"acao": "nota_ver", "nome": "Leite", "itens": [{"nome": "Leite"}]}, "CronologIA")
        ids = []
        with unittest.mock.patch.object(S, "guardar_versao", side_effect=OSError("cheio")):
            for _ in range(31):
                ids.append(self.comprei(("Leite", 5, 1))["id"])
        with self.assertRaisesRegex(S.ErroFerramenta, "não dá mais"):
            S.compras_fazer({"acao": "nota_desfazer", "id": ids[0]})
        S.PAGO_FEITOS.clear()
        self.assertTrue(S.compras_fazer({"acao": "nota_desfazer", "id": ids[-1]})["ok"], "sem o preço para desfazer, a compra volta")
