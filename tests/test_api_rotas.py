"""Cada rota da API (a classe Painel do server.py) no mesmo processo, com o Home Assistant e as lojas falsas: os caminhos
de sucesso e os de erro (corpo inválido ou grande, IA desligada, HA fora, busca ou teste já rodando), o acesso só pelo
ingress e as chaves que nunca voltam. O test_api.py e o test_api_fluxos.py fazem o mesmo com o servidor num processo."""
import base64
import http.client
import io
import json
import os
import socket
import threading
import urllib.error
import urllib.request
import zipfile
from unittest import mock

from apoio import CEP, Cenario, categoria, prod

PNG = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\0" * 32).decode()


class Rotas(Cenario):
    def setUp(self):
        super().setUp()
        S = self.S
        self.srv = S.ThreadingHTTPServer(("127.0.0.1", 0), S.Painel)
        self.srv.daemon_threads = True
        self.srv.handle_error = lambda *a: None  # cliente que fecha antes da resposta (os testes de tamanho)
        self.porta = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        self.config(lista=[{"produto": "Leite integral"}, {"produto": "Café Pilão 500 g"}])

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        super().tearDown()

    def pede(self, metodo, caminho, corpo=None, bruto=None, cab=None):
        dados = bruto if bruto is not None else (json.dumps(corpo).encode() if corpo is not None else None)
        h = dict({"Content-Type": "application/json"} if dados is not None else {}, **(cab or {}))
        req = urllib.request.Request(f"http://127.0.0.1:{self.porta}{caminho}", data=dados, method=metodo, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                self.cab, d = r.headers, r.read()
                st = r.status
        except urllib.error.HTTPError as e:
            self.cab, d, st = e.headers, e.read(), e.code
        if self.cab.get("Content-Type", "").startswith("application/json"):
            return st, json.loads(d)
        return st, d

    def so_tamanho(self, metodo, caminho, tamanho):
        c = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=10)
        c.putrequest(metodo, caminho)
        c.putheader("Content-Length", str(tamanho))
        c.endheaders()
        r = c.getresponse()
        d = json.loads(r.read() or b"{}")
        c.close()
        return r.status, d

    def espera_leitura(self, job):
        return self.espera(lambda: self.S.LEITURAS[job] if self.S.LEITURAS[job]["status"] != "lendo" else None)


class Pagina(Rotas):
    def test_pagina_e_index(self):
        import gzip as _gzip
        for c in ("/", "/index.html"):
            st, html = self.pede("GET", c)
            self.assertEqual(st, 200)
            self.assertIn(b"<title>EconomIA</title>", html)
            self.assertEqual(self.cab["Cache-Control"], "no-cache")
            self.assertEqual(self.cab["X-Content-Type-Options"], "nosniff")
            self.assertEqual(self.cab["Referrer-Policy"], "same-origin")
            self.assertEqual(self.cab["Cross-Origin-Resource-Policy"], "same-origin")
            self.assertIn("frame-ancestors 'self'", self.cab.get("Content-Security-Policy", ""))
            # a página tem os scripts escritos nela: rodam pelo hash, nunca pelo 'unsafe-inline' (seguranca.py)
            self.assertIn("script-src 'self' 'sha256-", self.cab.get("Content-Security-Policy", ""))
            self.assertNotIn("'unsafe-inline' ", self.cab["Content-Security-Policy"].split("style-src")[0])
            self.assertIn("geolocation=()", self.cab.get("Permissions-Policy", ""))
        etag, csp = self.cab["ETag"], self.cab.get("Content-Security-Policy")
        self.assertTrue(etag)
        st304, _ = self.pede("GET", "/", cab={"If-None-Match": etag})
        # o 304 leva a mesma CSP: o navegador troca a guardada pela do 304, e sem os hashes os scripts da página não rodavam
        self.assertEqual((st304, self.cab.get("Content-Security-Policy")), (304, csp))
        stgz, raw = self.pede("GET", "/", cab={"Accept-Encoding": "gzip"})
        self.assertEqual((stgz, self.cab.get("Content-Encoding"), self.cab.get("Vary")), (200, "gzip", "Accept-Encoding"))
        self.assertIn(b"<title>EconomIA</title>", _gzip.decompress(raw))

    def test_fontes(self):
        st, d = self.pede("GET", "/fonts/barlow-condensed-700.woff")
        self.assertEqual((st, self.cab["Content-Type"], d[:4]), (200, "font/woff", b"wOFF"))
        self.assertIn("immutable", self.cab["Cache-Control"])
        self.assertEqual(self.pede("GET", "/fonts/barlow-condensed-700.woff", cab={"If-None-Match": self.cab["ETag"]})[0], 304)
        self.assertEqual(self.pede("GET", "/fonts/nao-existe.woff")[0], 404)
        st, d = self.pede("GET", "/fonts/OFL.txt")
        self.assertEqual(st, 200, "a licença das fontes (nome com maiúsculas) também abre")
        self.assertIn(b"SIL", d)
        self.assertEqual(self.pede("GET", "/fonts/../server.py")[0], 404, "só nomes simples de fonte")

    def test_saude_e_rota_que_nao_existe(self):
        self.assertEqual(self.pede("GET", "/api/saude"), (200, {"ok": True}))
        self.assertEqual(self.pede("GET", "/api/nada"), (404, {"erro": "Não encontrado"}))
        self.assertEqual(self.pede("PUT", "/api/nada", {"a": 1}), (404, {"erro": "Não encontrado"}))
        self.assertEqual(self.pede("POST", "/api/nada", {"a": 1}), (404, {"erro": "Não encontrado"}))

    def test_so_pelo_ingress(self):
        S = self.S
        S.ALLOW_ALL, S.INGRESS_IPS = False, {"172.30.32.2"}
        st, d = self.pede("GET", "/api/estado")
        self.assertEqual((st, d), (403, {"erro": "Acesso só pelo Home Assistant."}))
        self.assertEqual(self.pede("PUT", "/api/config", {"cep": "1"})[0], 403)
        self.assertEqual(self.pede("POST", "/api/buscar")[0], 403)
        self.assertNotEqual(S.ler_config().get("cep"), "1", "nada gravado")


class Estado(Rotas):
    def test_estado_com_o_usuario_do_ingress(self):
        st, d = self.pede("GET", "/api/estado", cab={"X-Remote-User-Display-Name": "Davi"})
        self.assertEqual(d["usuario"], "Davi")
        self.assertEqual(set(d), {"config", "ofertas", "comparacoes", "usuario", "busca", "sync", "uso_ia", "clubes", "buscas", "similares", "parecidos", "procurados", "precos_dia", "correria", "atalho", "carrinho", "amados", "dados", "sem_resposta", "farmacia_popular", "reclame_aqui", "pela_api"})
        self.assertEqual(d["dados"], {}, "nada a contar do arquivo dos dados")
        self.assertIsNone(self.pede("GET", "/api/estado")[1]["usuario"])

    def test_o_caminho_do_atalho_no_celular(self):
        # Opções › Atalho no celular: o painel do app no Home Assistant, pelo nome do contêiner (o slug com traços)
        self.assertEqual(self.S.atalho("a1b2c3d4-ofertas-do-bairro"), "/app/a1b2c3d4_ofertas_do_bairro")
        self.assertEqual(self.S.atalho("local-ofertas-do-bairro"), "/app/local_ofertas_do_bairro")
        for h in ("meu-computador", "ofertas-do-bairro", "a1b2-resolvia", "A1-ofertas-do-bairro"):
            self.assertIsNone(self.S.atalho(h), h)
        with mock.patch.dict(os.environ, {"OFERTAS_HOST": "a1b2c3d4-ofertas-do-bairro"}):
            self.assertEqual(self.pede("GET", "/api/estado")[1]["atalho"], "/app/a1b2c3d4_ofertas_do_bairro")

    def test_busca_e_uso(self):
        # 1.109.0: mais a fila e o estado de cada item pedido; sem as marcas de tempo e de vez
        self.assertEqual(self.pede("GET", "/api/busca")[1], dict({k: v for k, v in self.S.BUSCA.items() if k not in ("desde", "expira", "vez", "oferta")},
                                                               fila=0, comparando=[], tudo="", itens={}))
        self.assertEqual(self.pede("GET", "/api/uso-ia")[1]["hoje"]["chamadas"], 0)

    def test_corrigir_sem_vocabulario(self):
        self.assertEqual(self.pede("GET", "/api/corrigir?texto=leite")[1], {"texto": None})

    def test_sugestoes_ao_digitar(self):
        self.assertIn("Tira manchas Vanish", self.pede("GET", "/api/sugestoes?q=vanish")[1]["nomes"], "1.33.0: a lista pronta")
        self.S.ITENS_ARQ = ""  # daqui para baixo, só o vocabulário das lojas
        self.assertEqual(self.pede("GET", "/api/sugestoes?q=sab%C3%A3o")[1], {"nomes": []}, "sem vocabulário, nenhuma")
        self.S.aprende_nomes(["Sabão em Pó Marca Um 1kg", "Sabão em Pó Marca Dois 2kg", "Sabão Líquido Marca Um 1L"], ["Marca Um", "Marca Dois"])
        self.S.grava_vocab()  # como depois de uma busca: o vocabulário novo refaz as contas
        self.assertEqual(self.pede("GET", "/api/sugestoes?q=sab%C3%A3o")[1], {"nomes": ["Sabão em pó"]}, "visto duas vezes; o líquido, uma")
        self.assertEqual(self.pede("GET", "/api/sugestoes")[1], {"nomes": []}, "sem o texto")

    def test_o_carrinho_com_a_pagina_de_erro_do_site(self):
        S = self.S
        S.simular_carrinho = lambda *a: json.loads("<html>em manutenção</html>")
        self.assertEqual(self.pede("POST", "/api/carrinho", {"loja": "Giassi", "itens": [{"produto": "Leite integral"}]}),
                         (502, {"erro": "O site da loja não respondeu. Tente de novo."}), "1.144.0: era «Expecting value: line 1 column 1 (char 0)»")
        S.simular_carrinho = lambda *a: (_ for _ in ()).throw(S.ErroBusca("O Giassi não entrega no seu CEP."))
        self.assertEqual(self.pede("POST", "/api/carrinho", {"loja": "Giassi", "itens": []}), (400, {"erro": "O Giassi não entrega no seu CEP."}))

    def test_produto_por_codigo_com_erro(self):
        S = self.S
        S.produto_por_ean = lambda e, c: (_ for _ in ()).throw(RuntimeError("caiu"))
        self.assertEqual(self.pede("GET", "/api/produto-por-codigo?ean=7891000100103")[1], {"ok": False, "msg": "Não consegui procurar agora. Tente de novo."})
        self.assertTrue(any("caiu)" in m for m in self.log), "1.144.0: o texto do programa só no Registro")

    def test_produto_por_codigo_na_loja(self):
        self.lojas.catalogo["giassi"] = [prod("Leite Integral Tirol 1L", 4.89, ean="7891000100103")]
        st, d = self.pede("GET", "/api/produto-por-codigo?ean=7891000100103")
        self.assertEqual((d["ok"], d["fonte"], d["preco"]), (True, "Giassi", 4.89))


class Config(Rotas):
    def test_revisao_antiga_junta_o_que_veio_do_ha(self):
        S = self.S
        rev = S.ler_config()["rev"]
        S.DIARIO.append({"tipo": "novo", "produto": "Pão francês", "rev": rev + 1})
        S.gravar_config(S.ler_config())  # o HA gravou depois
        st, d = self.pede("PUT", "/api/config", {"rev": rev, "cep": CEP, "lista": [{"produto": "Leite integral"}]})
        self.assertTrue(d["mesclado"])
        self.assertEqual([i["produto"] for i in d["config"]["lista"]], ["Leite integral", "Pão francês"])
        self.assertEqual(d["config"]["rev"], rev + 2)

    def test_revisao_em_dia_nao_mistura(self):
        rev = self.S.ler_config()["rev"]
        self.S.DIARIO.append({"tipo": "novo", "produto": "Pão francês", "rev": rev})
        st, d = self.pede("PUT", "/api/config", {"rev": rev, "cep": CEP, "lista": []})
        self.assertEqual((d["mesclado"], d["config"]["lista"]), (False, []))

    def test_revisao_velha_que_o_diario_nao_cobre_da_409(self):
        """A revisão completa: o celular aberto desde ontem não grava por cima do que o computador pôs (antes: «Salvo» e
        os itens do computador sumiam). 409 com a configuração de agora; a mesma página (X-Pagina), com o Salvar de antes
        ainda a caminho, grava; a cor, o restaurar e o Começar do zero não entram no diário; depois de reiniciar, 409."""
        S = self.S
        pc, cel = {"X-Pagina": "pc-ana"}, {"X-Pagina": "celular-beto"}
        rev = S.ler_config()["rev"]
        st, d = self.pede("PUT", "/api/config", {"rev": rev, "cep": CEP, "lista": [{"produto": "Arroz"}]}, cab=pc)
        self.assertEqual((st, d["config"]["rev"]), (200, rev + 1))
        st, d = self.pede("PUT", "/api/config", {"rev": rev, "cep": CEP, "lista": [{"produto": "Arroz"}, {"produto": "Feijão"}]}, cab=pc)
        self.assertEqual((st, d["mesclado"], d["config"]["rev"]), (200, False, rev + 2), "a mesma página, dois Salvar seguidos: grava")
        st, d = self.pede("PUT", "/api/config", {"rev": rev, "cep": CEP, "lista": [{"produto": "Leite integral"}]}, cab=cel)
        self.assertEqual((st, d["erro"]), (409, "A lista mudou em outro aparelho. Confira e tente de novo."))
        self.assertEqual([i["produto"] for i in d["config"]["lista"]], ["Arroz", "Feijão"], "volta o que está gravado, para a página mostrar")
        self.assertEqual([i["produto"] for i in S.ler_config()["lista"]], ["Arroz", "Feijão"], "nada foi gravado por cima")
        self.assertEqual(self.pede("PUT", "/api/config", {"rev": rev, "cep": CEP, "lista": []})[0], 409, "sem dizer a página: também")
        self.assertEqual(self.pede("PUT", "/api/config", {"rev": -10 ** 12, "cep": CEP, "lista": []}, cab=pc)[0], 409, "muito para trás: nem confere")
        # a cor da casa (outro aparelho) não entra no diário; a da mesma página, sim
        rev = S.ler_config()["rev"]
        S.gravar_cor("azul", False)
        self.assertEqual(self.pede("PUT", "/api/config", {"rev": rev, "cep": CEP, "lista": []}, cab=cel)[0], 409)
        rev = S.ler_config()["rev"]
        self.assertEqual(self.pede("POST", "/api/cor", {"cor": "verde", "cor_dia": False}, cab=cel)[1]["rev"], rev + 1)
        st, d = self.pede("PUT", "/api/config", {"rev": rev, "cep": CEP, "lista": [], "cor": "verde", "cor_dia": False}, cab=cel)
        self.assertEqual((st, d["config"]["cor"]), (200, "verde"))
        # Começar do zero em outro aparelho
        rev = S.ler_config()["rev"]
        S.zerar()
        self.assertEqual(self.pede("PUT", "/api/config", {"rev": rev, "cep": CEP, "lista": [{"produto": "Café"}]}, cab=pc)[0], 409)
        # depois de reiniciar: o diário e as páginas de antes ficam na memória do processo que acabou
        rev = S.ler_config()["rev"]
        self.assertEqual(self.pede("PUT", "/api/config", {"rev": rev, "cep": CEP, "lista": []}, cab=pc)[0], 200)
        S.DIARIO.clear()
        S._REV_PAGINA.clear()
        self.assertEqual(self.pede("PUT", "/api/config", {"rev": rev, "cep": CEP, "lista": [{"produto": "Café"}]}, cab=pc)[0], 409)
        self.assertEqual(self.pede("PUT", "/api/config", {"rev": "abc", "cep": CEP}), (400, {"erro": "Revisão inválida."}))
        self.assertEqual(self.pede("PUT", "/api/config", {"rev": [1], "cep": CEP})[0], 400)
        # a página: manda o X-Pagina no Salvar e na cor, e no 409 junta o que está gravado com o que mudou e manda de novo
        with open(os.path.join(os.path.dirname(S.__file__), "..", "pagina", "painel.html"), encoding="utf-8") as f:
            pagina = f.read()
        self.assertIn("fetch('api/config', {method:'PUT', headers:{'Content-Type':'application/json', 'X-Pagina':PAGINA}", pagina)
        self.assertIn("fetch('api/cor', {method:'POST', headers:{'Content-Type':'application/json', 'X-Pagina':PAGINA}", pagina)
        self.assertIn("if (r.status === 409 && vez < 6) return r.json().then(function(j){", pagina)
        self.assertIn("juntaCom(j.config); tudo();", pagina)

    def test_o_disco_cheio_responde_com_o_motivo(self):
        """1.144.0: o erro ao gravar fechava a conexão, e a página dizia «Sem conexão»; agora 500 com o motivo, e nada muda."""
        S = self.S
        rev = S.ler_config()["rev"]
        with mock.patch.object(S, "gravar_config", side_effect=OSError(28, "No space left on device")):
            st, d = self.pede("PUT", "/api/config", {"rev": rev, "cep": CEP, "lista": []})
        self.assertEqual((st, d), (500, {"erro": "Não consegui salvar. Veja se há espaço livre no Home Assistant e tente de novo."}))
        self.assertTrue(any("gravar o config.json" in m and "No space left" in m for m in self.log), self.log)
        self.assertEqual((S.ler_config()["rev"], len(S.ler_config()["lista"])), (rev, 2), "a lista fica como estava")

    def test_ferramenta_que_quebra_responde(self):
        """A revisão: um erro que não é ErroFerramenta (um tipo inesperado num argumento) fechava a conexão sem resposta."""
        S = self.S
        self.config(lista=[{"produto": "Café"}], correria=True)
        cab = {"Authorization": "Bearer " + S.correria_chave(), "X-App": "CorrerIA"}
        with mock.patch.dict(S.FERR_IMPL, {"lista": lambda a, cfg, of: 1 / 0}):
            st, d = self.pede("POST", "/api/integracao/ferramentas", {"nome": "lista"}, cab=cab)
        self.assertEqual((st, d), (500, {"erro": "O EconomIA falhou ao fazer isso. Tente de novo; se repetir, veja o Registro do app."}))
        self.assertTrue(any("ferramenta lista" in m and "division by zero" in m for m in self.log))
        # mudar_opcoes com uma lista dentro da lista: antes, TypeError (unhashable) e a conexão fechava
        st, d = self.pede("POST", "/api/integracao/ferramentas", {"nome": "mudar_opcoes", "argumentos": {"tipos": [["mercados"]]}}, cab=cab)
        self.assertEqual((st, d["erro"]), (400, "tipos: pelo menos um de mercados, farmacias, petshops e online."))

    def test_o_diario_cortado_nao_cobre_a_revisao_que_perdeu_entradas(self):
        """O diário guarda as últimas DIARIO_MAX mudanças: a revisão que perdeu uma parte delas não é juntada pela metade."""
        S = self.S
        S.DIARIO_MAX = 3
        S._no_diario([{"tipo": "novo", "produto": "A"}], 10)
        S._no_diario([{"tipo": "novo", "produto": "B"}, {"tipo": "novo", "produto": "C"}], 11)
        self.assertEqual(S._DIARIO_CORTE["rev"], 0)
        S._no_diario([{"tipo": "novo", "produto": "D"}, {"tipo": "novo", "produto": "E"}], 12)
        self.assertEqual([d["produto"] for d in S.DIARIO], ["C", "D", "E"])
        self.assertEqual(S._DIARIO_CORTE["rev"], 11, "a 11 perdeu o B")
        self.assertTrue(S._sem_juntar(10, 12, ""), "a 11 não está inteira no diário")
        self.assertFalse(S._sem_juntar(11, 12, ""))
        S._REV_PAGINA.clear()
        for r in range(20, 25):
            S._da_pagina(r, "pc-ana")
        S._da_pagina(26, "")
        self.assertEqual(S._REV_PAGINA, {22: "pc-ana", 23: "pc-ana", 24: "pc-ana"}, "ficam as últimas; sem o X-Pagina, nada")

    def test_guarda_versao_e_falha_da_versao_nao_impede(self):
        S = self.S
        self.pede("PUT", "/api/config", {"rev": 99, "cep": CEP})
        self.assertEqual(len(S.listar_versoes()), 1, "cópia automática antes de gravar")
        S.guardar_versao = lambda *a, **k: (_ for _ in ()).throw(OSError("disco cheio"))
        st, d = self.pede("PUT", "/api/config", {"rev": 99, "cep": "2"})
        self.assertEqual((st, d["config"]["cep"]), (200, "2"))
        self.assertIn("versão anterior: disco cheio", self.log)

    def test_beneficios_do_clube_pela_rota(self):
        """1.24.0: POST /api/clube/beneficios; o que a IA achou vai para a página em /api/estado (clubes)."""
        self.ha.responde_ia(("benefícios do clube", "da loja Giassi"), {"clube": "Clube Giassi", "beneficios": [{"titulo": "Preço de clube", "detalhe": "Nos produtos marcados."}]})
        st, d = self.pede("POST", "/api/clube/beneficios", {"nome": "Giassi"})
        self.assertEqual((st, d["clube"]), (200, "Clube Giassi"))
        self.assertEqual(self.pede("GET", "/api/estado")[1]["clubes"][self.S.chave_loja("Giassi")]["beneficios"][0]["titulo"], "Preço de clube")
        self.assertEqual(self.pede("POST", "/api/clube/beneficios", {"nome": ""}), (400, {"erro": "Qual loja?"}))
        self.assertEqual(self.pede("POST", "/api/clube/beneficios", bruto=b"[1]")[0], 400)
        self.config(usar_ia=False)
        self.assertEqual(self.pede("POST", "/api/clube/beneficios", {"nome": "Giassi"})[0], 409)

    def test_mercados_da_regiao_pela_rota(self):
        """1.22.0: POST /api/regiao/atualizar (Mais › Lojas › Compras online); não durante a busca."""
        st, d = self.pede("POST", "/api/regiao/atualizar", {"mercados_entrega": False})
        self.assertEqual((st, d), (200, {"ok": True, "msg": ""}))
        st, d = self.pede("POST", "/api/regiao/atualizar", bruto=b"[1]")
        self.assertEqual(st, 200, "corpo estranho: vale a configuração gravada")
        self.S.BUSCA["rodando"] = True
        try:
            self.assertEqual(self.pede("POST", "/api/regiao/atualizar", {})[1], {"ok": False, "msg": "Espere a busca terminar."})
        finally:
            self.S.BUSCA["rodando"] = False

    def test_ligar_sensores_publica_no_ha(self):
        st, d = self.pede("PUT", "/api/config", {"rev": 99, "cep": CEP, "sensores": True})
        self.espera(lambda: "sensor.economia_ia_hoje" in self.ha.estados, msg="o sensor não apareceu")
        # 1.66.0: com o Usar IA desligado, o sensor da IA sai e os da lista ficam
        self.pede("PUT", "/api/config", {"rev": 99, "cep": CEP, "sensores": True, "usar_ia": False})
        self.espera(lambda: "sensor.economia_ia_hoje" not in self.ha.estados, msg="sem a IA, o sensor da IA não saiu")
        self.assertIn("sensor.economia_melhor_loja", self.ha.estados, "os da lista ficam")
        self.pede("PUT", "/api/config", {"rev": 99, "cep": CEP, "sensores": True, "usar_ia": True})
        self.espera(lambda: "sensor.economia_ia_hoje" in self.ha.estados, msg="com a IA de novo, o sensor não voltou")
        self.pede("PUT", "/api/config", {"rev": 99, "cep": CEP, "sensores": False})
        self.espera(lambda: "sensor.economia_ia_hoje" not in self.ha.estados, msg="o sensor não saiu")

    def test_desligar_os_postos_tira_o_sensor_da_gasolina(self):
        # 1.124.0 (sensores.md, SE-EC2): o sensor da gasolina só com os Postos de combustível, na hora
        self.pede("PUT", "/api/config", {"rev": 99, "cep": CEP, "sensores": True})
        self.espera(lambda: "sensor.economia_gasolina" in self.ha.estados, msg="o sensor da gasolina não apareceu")
        self.pede("PUT", "/api/config", {"rev": 99, "cep": CEP, "sensores": True, "postos": False})
        self.espera(lambda: "sensor.economia_gasolina" not in self.ha.estados, msg="sem os Postos, o sensor da gasolina não saiu")
        self.assertIn("sensor.economia_hora_de_repor", self.ha.estados, "o da hora de repor fica")

    def test_corpo_vazio_invalido_ou_grande(self):
        self.assertEqual(self.pede("PUT", "/api/config", bruto=b""), (400, {"erro": "O pedido veio vazio."}))
        self.assertEqual(self.pede("PUT", "/api/config", bruto=b"[1]"), (400, {"erro": "Conteúdo inválido."}))
        self.assertEqual(self.pede("PUT", "/api/config", bruto="ç".encode("latin-1")), (400, {"erro": "Conteúdo inválido."}))
        self.assertEqual(self.so_tamanho("PUT", "/api/config", 2 * 1024 * 1024 + 1)[0], 413)

    def test_corpo_invalido_em_cada_rota(self):
        for metodo, rota in (("PUT", "/api/integracoes"), ("PUT", "/api/ofertas"), ("POST", "/api/ler-encarte"), ("POST", "/api/ler-lista"),
                             ("POST", "/api/integracoes/ml/conectar"), ("POST", "/api/memoria-ia"), ("POST", "/api/cor"), ("POST", "/api/graficos/ordem"),
                             ("POST", "/api/backup/restaurar"), ("POST", "/api/versoes/restaurar"), ("POST", "/api/versoes/guardar"),
                             ("POST", "/api/importar/planilha"), ("POST", "/api/testar-ia"), ("POST", "/api/chat"), ("POST", "/api/reposicao/comprado"), ("POST", "/api/reposicao/desfeito"),
                             ("POST", "/api/limpar-preco"), ("POST", "/api/avaliar"), ("POST", "/api/marcas"), ("POST", "/api/marcas/escolher"),
                             ("POST", "/api/gostos"), ("POST", "/api/carrinho"), ("POST", "/api/comparar"), ("POST", "/api/buscar-itens")):
            with self.subTest(rota=rota):
                self.assertEqual(self.pede(metodo, rota, bruto=b'["nao", "objeto"]'), (400, {"erro": "Conteúdo inválido."}))
        self.assertEqual(self.S.segredos(), {}, "nada gravado")
        self.assertIsNone(self.S.ler_json(self.S.OFERTAS))

    def test_put_ofertas(self):
        self.assertEqual(self.pede("PUT", "/api/ofertas", {"lista": []}), (400, {"erro": "Faltou a lista de categorias."}))
        self.assertEqual(self.pede("PUT", "/api/ofertas", {"categorias": [], "lista": []}), (200, {"ok": True}))
        self.assertEqual(self.S.ler_json(self.S.OFERTAS), {"categorias": [], "lista": []})

    def test_limpar_o_preco_de_um_item(self):
        """1.130.3: o item volta a ficar sem preço, e só ele."""
        S = self.S
        S.gravar_json(S.OFERTAS, {"categorias": [], "lista": [{"produto": "Leite integral", "precos": {}}, {"produto": "Café Pilão 500 g", "precos": {}}],
                                  "relatorio": {"sem_preco": ["LEITE integral", "Arroz"], "sugestoes": {"Leite integral": ["Leite"], "Arroz": ["Arroz 5 kg"]}}})
        guardados = (S.PARECIDOS, S.PROCURADOS, S.MARCAS, S.SIMILARES_FILE)
        for arq in guardados:
            S.gravar_json(arq, {"leite integral": {"x": 1}, "cafe pilao 500 g": {"x": 2}})
        self.assertEqual(self.pede("POST", "/api/limpar-preco", {"produto": "  Leite   integral "}), (200, {"ok": True, "produto": "Leite integral"}))
        of = S.ler_json(S.OFERTAS)
        self.assertEqual([i["produto"] for i in of["lista"]], ["Café Pilão 500 g"])
        self.assertEqual(of["relatorio"], {"sem_preco": ["Arroz"], "sugestoes": {"Arroz": ["Arroz 5 kg"]}})
        self.assertEqual([list(S.ler_json(arq)) for arq in guardados], [["cafe pilao 500 g"]] * 4)
        self.assertEqual(self.pede("POST", "/api/limpar-preco", {"produto": " "}), (400, {"erro": "Mande o produto."}))

    def test_a_memoria_da_ia(self):
        st, d = self.pede("POST", "/api/memoria-ia", {"acao": "nova", "texto": "O café é sempre o da marca azul"}, cab={"X-Remote-User-Name": "ana"})
        self.assertEqual((st, [x["texto"] for x in d["lista"]]), (200, ["O café é sempre o da marca azul"]))
        self.assertEqual(self.pede("POST", "/api/memoria-ia", {"acao": "nova", "texto": " "}), (400, {"erro": "Escreva o que é para lembrar."}))

    def test_o_inventaria_pela_rota_das_compras(self):
        S = self.S
        self.config(lista=[{"produto": "Leite integral"}], repor={"inventario": True})
        S.publicar_integracao()
        cab = {"Authorization": "Bearer " + S.ler_json(S.INTEGRACAO_ARQ)["chave"]}
        st, d = self.pede("POST", "/api/integracao/compras", {"nome": "Creme de mãos", "acao": "lista"}, cab=cab)
        self.assertEqual((st, d["na_lista"], bool(d["texto"])), (200, True, True))
        self.assertIn("Creme de mãos", [i["produto"] for i in S.ler_config()["lista"]])
        self.assertEqual(self.pede("POST", "/api/integracao/compras", {"nome": "Creme de mãos", "acao": "outra"}, cab=cab)[0], 400)
        self.assertEqual(self.pede("POST", "/api/integracao/compras", bruto=b"[1]", cab=cab), (400, {"erro": "Conteúdo inválido."}))
        self.assertEqual(self.pede("GET", "/api/integracao/compras?nome=", cab=cab), (400, {"erro": "Mande nome."}))
        self.assertEqual(self.pede("POST", "/api/integracao/compras", {"nome": "Creme de mãos", "acao": "lista"})[0], 401, "sem a chave")


class Integracoes(Rotas):
    def test_shopee_guarda_mantem_e_apaga(self):
        S = self.S
        st, d = self.pede("PUT", "/api/integracoes", {"shopee": {"app_id": " 183 0000 0001 ", "secret": "s1"}})
        self.assertEqual(d["shopee"], {"app_id": "18300000001", "tem_senha": True})
        self.pede("PUT", "/api/integracoes", {"shopee": {"app_id": "18300000001", "secret": ""}})
        self.assertEqual(S.segredos()["shopee"]["secret"], "s1", "senha em branco mantém a guardada")
        self.pede("PUT", "/api/integracoes", {"shopee": {"app_id": "999", "secret": ""}})
        self.assertEqual(S.segredos()["shopee"]["secret"], "", "outro App ID: a senha antiga não vale")
        self.assertEqual(self.pede("PUT", "/api/integracoes", {"shopee": {"app_id": "", "secret": "x"}})[0], 400)
        self.pede("PUT", "/api/integracoes", {"shopee": None})
        self.assertNotIn("shopee", S.segredos())

    def test_aliexpress_guarda_mantem_e_apaga(self):
        """1.40.0: App Key e App Secret, como a Shopee; o App Secret nunca volta."""
        S = self.S
        st, d = self.pede("PUT", "/api/integracoes", {"aliexpress": {"app_key": " 512 345 ", "secret": " seg redo "}})
        self.assertEqual(d["aliexpress"], {"app_key": "512345", "tem_senha": True})
        self.assertEqual(S.segredos()["aliexpress"], {"app_key": "512345", "secret": "segredo"})
        self.pede("PUT", "/api/integracoes", {"aliexpress": {"app_key": "512345", "secret": ""}})
        self.assertEqual(S.segredos()["aliexpress"]["secret"], "segredo", "App Secret em branco mantém o guardado")
        st, d = self.pede("GET", "/api/integracoes")
        self.assertEqual(d["aliexpress"], {"app_key": "512345", "tem_senha": True})
        self.assertNotIn("segredo", json.dumps(d))
        self.pede("PUT", "/api/integracoes", {"aliexpress": {"app_key": "999", "secret": ""}})
        self.assertEqual(S.segredos()["aliexpress"]["secret"], "", "outro App Key: o App Secret antigo não vale")
        self.assertEqual(self.pede("PUT", "/api/integracoes", {"aliexpress": {"app_key": "", "secret": "x"}}), (400, {"erro": "Falta o App Key do AliExpress."}))
        self.pede("PUT", "/api/integracoes", {"aliexpress": None})
        self.assertNotIn("aliexpress", S.segredos())

    def test_serpapi_guarda_mantem_e_apaga(self):
        S = self.S
        self.assertEqual(self.pede("PUT", "/api/integracoes", {"serpapi": {"key": " "}}), (400, {"erro": "Falta a chave do SerpApi."}))
        st, d = self.pede("PUT", "/api/integracoes", {"serpapi": {"key": " chave 123 "}})
        self.assertEqual(S.segredos()["serpapi"], {"key": "chave123", "amazon": True, "shopping": True, "ml": True})
        self.assertNotIn("chave123", json.dumps(d), "a chave nunca volta para a página")
        self.pede("PUT", "/api/integracoes", {"serpapi": {"amazon": False}})
        self.assertEqual(S.segredos()["serpapi"], {"key": "chave123", "amazon": False, "shopping": True, "ml": True}, "sem a chave no pedido, vale a guardada")
        S.gravar_json(S.SERPAPI_CACHE, {"leite": {}})
        self.pede("PUT", "/api/integracoes", {"serpapi": None})
        self.assertNotIn("serpapi", S.segredos())
        self.assertIsNone(S.ler_json(S.SERPAPI_CACHE), "sem a chave, os preços guardados dele saem")

    def test_reclame_aqui(self):
        """1.153.0 (EC-R46): a nota da loja da internet que o Comparar preço pede; o resto, no test_reclame.py."""
        S, rota = self.S, "/api/reclame-aqui"
        self.assertEqual(self.pede("POST", rota, bruto=b""), (400, {"erro": "O pedido veio vazio."}))
        self.assertEqual(self.pede("POST", rota, {"loja": " "}), (400, {"erro": "Mande a loja."}))
        self.assertEqual(self.pede("POST", rota, {"loja": "Loja Lume"}),
                         (200, {"ok": False, "msg": "Falta a chave do SerpApi em Mais › Configurações › Integrações › Mais fontes de preço."}))
        with mock.patch.object(S, "reclame_aqui", lambda nome, link: {"empresa": {"nome": nome, "link": link}, "em": "2026-12-21T10:00:00-03:00"}):
            self.assertEqual(self.pede("POST", rota, {"loja": "Loja Lume", "link": "https://lojalume.com.br/x"}),
                             (200, {"empresa": {"nome": "Loja Lume", "link": "https://lojalume.com.br/x"}, "em": "2026-12-21T10:00:00-03:00", "ok": True}))

    def test_google_brave_e_instagram(self):
        S = self.S
        S.gravar_json(S.LOJAS_MAPA, {"lojas": {}})
        st, d = self.pede("PUT", "/api/integracoes", {"google": {"key": " AIza 123 "}, "brave": {"key": "BSA1"}, "instagram": {"token": "EAAG 1"}})
        self.assertEqual(d["google"], {"tem_chave": True})
        self.assertEqual(S.segredos()["google"], {"key": "AIza123"})
        self.assertEqual(S.segredos()["instagram"], {"token": "EAAG1"})
        self.assertIsNone(S.ler_json(S.LOJAS_MAPA), "trocar a chave do Google lê o mapa de novo")
        st, d = self.pede("GET", "/api/integracoes")
        self.assertEqual((d["google"], d["brave"], d["instagram"]), ({"tem_chave": True, "sair": {"usadas": 0, "limite": 4500, "restam": 4500}}, {"tem_chave": True}, {"tem_chave": True, "usuario": None}))
        self.assertNotIn("AIza123", json.dumps(d))
        self.pede("PUT", "/api/integracoes", {"google": None, "brave": None, "instagram": None})
        self.assertEqual(S.segredos(), {})

    def test_mercado_livre(self):
        S = self.S
        self.assertEqual(self.pede("PUT", "/api/integracoes", {"ml": {"app_id": "abc", "url_retorno": "https://x.com"}})[0], 400)
        self.assertEqual(self.pede("PUT", "/api/integracoes", {"ml": {"app_id": "12", "url_retorno": "ftp://x"}})[0], 400)
        st, d = self.pede("PUT", "/api/integracoes", {"ml": {"app_id": "123456", "secret": "segredo-ml", "url_retorno": "https://www.google.com"}})
        self.assertEqual((d["ml"]["app_id"], d["ml"]["tem_senha"], d["ml"]["conectado"]), ("123456", True, False))
        seg = S.segredos()
        seg["ml"].update(access_token="tok", refresh_token="r", expira=9e9)
        S.grava_segredos(seg)
        st, d = self.pede("PUT", "/api/integracoes", {"ml": {"app_id": "123456", "secret": "", "url_retorno": "https://www.google.com"}})
        self.assertTrue(d["ml"]["conectado"], "sem mudar nada, continua autorizado")
        self.assertNotIn("tok", json.dumps(self.pede("GET", "/api/integracoes")[1]["ml"]))
        self.pede("PUT", "/api/integracoes", {"ml": None})
        self.assertNotIn("ml", S.segredos())

    def test_conectar_mercado_livre(self):
        S = self.S
        st, d = self.pede("POST", "/api/integracoes/ml/conectar", {"codigo": "sem código"})
        self.assertEqual(st, 400)
        self.assertFalse(d["ok"])
        S.ml_conectar = lambda t: (_ for _ in ()).throw(KeyError("x"))
        st, d = self.pede("POST", "/api/integracoes/ml/conectar", {"codigo": "code=TG-1"})
        self.assertEqual((st, d["msg"]), (400, "Não consegui conectar. Tente de novo."))
        S.ml_conectar = lambda t: None
        S.testar_ml = lambda: {"ok": True, "msg": "Conectado."}
        self.assertEqual(self.pede("POST", "/api/integracoes/ml/conectar", {"codigo": "code=TG-1"}), (200, {"ok": True, "msg": "Conectado."}))
        self.assertEqual(self.pede("POST", "/api/integracoes/ml/conectar", bruto=b""), (400, {"erro": "O pedido veio vazio."}))

    def test_testar_cada_servico(self):
        S = self.S
        for s, f in (("google", "testar_google"), ("instagram", "testar_instagram"), ("brave", "testar_brave"), ("ml", "testar_ml"), ("shopee", "testar_shopee"),
                     ("aliexpress", "testar_aliexpress")):
            setattr(S, f, (lambda n: lambda: {"ok": True, "msg": n})(s))
            self.assertEqual(self.pede("POST", "/api/integracoes/testar", {"servico": s})[1], {"ok": True, "msg": s})
        self.assertEqual(self.pede("POST", "/api/integracoes/testar", bruto=b"{quebrado")[1]["msg"], "shopee", "sem serviço: a Shopee")
        self.assertEqual(self.pede("POST", "/api/integracoes/testar")[1]["msg"], "shopee")


class HomeAssistant(Rotas):
    def test_listas_e_ias(self):
        self.ha.lista("todo.compras", "Compras")
        self.ha.tarefa_ia("ai_task.claude", "Claude")
        self.assertEqual(self.pede("GET", "/api/todos")[1], {"listas": [{"id": "todo.compras", "nome": "Compras"}]})
        self.assertEqual(self.pede("GET", "/api/ias")[1]["tarefas"], [{"id": "ai_task.claude", "nome": "Claude", "anexos": True}])

    def test_ha_fora(self):
        self.S.HA_API = "http://127.0.0.1:9/api"
        self.assertEqual(self.pede("GET", "/api/todos"), (502, {"erro": "O Home Assistant não respondeu. Espere um pouco e tente de novo."}))
        self.assertEqual(self.pede("GET", "/api/ias"), (502, {"erro": "O Home Assistant não respondeu. Espere um pouco e tente de novo.", "tarefas": [], "agentes": []}))

    def test_sincronizar(self):
        self.ha.lista("todo.compras", "Compras")
        self.ha.item("todo.compras", "Ovos")
        self.config(lista=[], sync={"ativo": True, "entidade": "todo.compras"})
        st, d = self.pede("POST", "/api/sincronizar-lista")
        self.assertEqual((d["sync"]["chegaram"], d["sync"]["erro"]), (1, None))
        self.S.HA_API = "http://127.0.0.1:9/api"
        st, d = self.pede("POST", "/api/sincronizar-lista")
        self.assertEqual((st, d["sync"]["erro"]), (200, "O Home Assistant não respondeu. Espere um pouco e tente de novo."))
        # a revisão: outro erro (uma resposta estranha do HA) também responde, em vez de fechar a conexão
        self.S.sincronizar_lista = lambda: (_ for _ in ()).throw(KeyError("uid"))
        st, d = self.pede("POST", "/api/sincronizar-lista")
        self.assertEqual((st, d["sync"]["erro"]), (200, "Não consegui sincronizar agora. O EconomIA tenta de novo em um minuto."))
        self.assertIn("Não consegui sincronizar agora. O EconomIA tenta de novo em um minuto. ('uid')", self.log)

    def test_testar_ia(self):
        self.ha.responde_ia("Testar a IA", {"busca": True, "fonte": "https://x.com/y"})
        self.assertEqual(self.pede("POST", "/api/testar-ia", {"uso": "busca"})[1], {"ok": True, "msg": "Pronta para buscar ofertas."})
        self.assertEqual(self.pede("POST", "/api/testar-ia", {"uso": "fotos"})[1], {"ok": False, "msg": "Nenhuma tarefa de IA no Home Assistant."})
        self.S.testar_ia = lambda uso: (_ for _ in ()).throw(self.S.ErroBusca("sem HA"))
        self.assertEqual(self.pede("POST", "/api/testar-ia", {"uso": "busca"})[1], {"ok": False, "msg": "sem HA"})

    def test_voz(self):
        S = self.S
        self.assertFalse(self.pede("GET", "/api/voz/status")[1]["pronta"], "sem fala para texto no HA")
        # 1.46.0: um motor instalado depois só aparece passado o minuto guardado; o Verificar de novo (?novo=1) lê na hora
        from ha_falso import estado
        self.ha.estados["stt.faster_whisper"] = estado("stt.faster_whisper", "unknown", friendly_name="Faster Whisper")
        self.assertFalse(self.pede("GET", "/api/voz/status")[1]["pronta"], "ainda o que estava guardado")
        st = self.pede("GET", "/api/voz/status?novo=1")[1]
        self.assertEqual((st["pronta"], st["nome"], [o["id"] for o in st["opcoes"]]), (True, "Faster Whisper", ["stt.faster_whisper"]))
        self.assertEqual(self.so_tamanho("POST", "/api/voz", 0), (413, {"erro": "Fale até 2 minutos de cada vez."}))
        self.assertEqual(self.so_tamanho("POST", "/api/voz", S.voz.MAX_BYTES + 5000)[0], 413)
        self.assertEqual(self.so_tamanho("POST", "/api/voz", "abc"), (400, {"erro": "Tamanho do pedido inválido."}), "a revisão: antes, a conexão fechava")
        S.voz_texto = lambda pcm: {"texto": f"{len(pcm)} bytes", "nome": "x"}
        self.assertEqual(self.pede("POST", "/api/voz", bruto=b"\0" * 1000)[1], {"texto": "1000 bytes", "nome": "x"})
        S.voz_texto = lambda pcm: (_ for _ in ()).throw(S.ErroBusca("Não ouvi nada."))
        self.assertEqual(self.pede("POST", "/api/voz", bruto=b"\0" * 10), (400, {"erro": "Não ouvi nada."}))


class Leituras(Rotas):
    def test_ler_lista(self):
        self.ha.responde_ia("foto ou mensagem", {"itens": [{"produto": "Ovos"}]})
        self.assertEqual(self.pede("POST", "/api/ler-lista", {"texto": ""}), (400, {"erro": "Escolha uma foto ou cole o texto da mensagem."}))
        st, d = self.pede("POST", "/api/ler-lista", {"texto": "ovos"})
        self.assertEqual(st, 202)
        r = self.espera_leitura(d["id"])
        self.assertEqual(self.pede("GET", "/api/ler-lista?id=" + d["id"])[1], r)
        self.assertEqual(r["itens"], [{"produto": "Ovos", "ja_na_lista": False}])
        self.assertEqual(self.pede("GET", "/api/ler-lista")[0], 404)
        self.assertEqual(self.so_tamanho("POST", "/api/ler-lista", 16 * 1024 * 1024 + 1)[0], 413)

    def test_ler_encarte(self):
        self.ha.responde_ia(("Ler os encartes", "Solaris"), {"ofertas": [{"produto": "Café Pilão 500 g", "preco": 15.9}]})
        self.assertEqual(self.pede("POST", "/api/ler-encarte", {"imagens": [PNG]})[0], 400)
        st, d = self.pede("POST", "/api/ler-encarte", {"imagens": [PNG], "loja": "Solaris", "categoria": "farmacias"})
        r = self.espera_leitura(d["id"])
        self.assertEqual((r["status"], r["ofertas"]), ("pronto", 1))
        cat = next(c for c in self.S.ler_json(self.S.OFERTAS)["categorias"] if c["id"] == "farmacias")
        self.assertEqual(cat["redes"][0]["nome"], "Solaris")

    def test_ia_desligada(self):
        self.config(usar_ia=False)
        for c in ("/api/ler-lista", "/api/ler-encarte"):
            self.assertEqual(self.pede("POST", c, {"texto": "x", "imagens": [PNG], "loja": "X"}), (400, {"erro": self.S.IA_DESLIGADA}))


class Dados(Rotas):
    def test_versoes(self):
        S = self.S
        st, d = self.pede("POST", "/api/versoes/guardar", {"motivo": "limpar"})
        self.assertTrue(d["nome"].endswith("-limpar.json"))
        st, d = self.pede("POST", "/api/versoes/guardar", {"motivo": "inventado"})
        self.assertTrue(d["nome"].endswith("-auto.json"), "motivo desconhecido vira automática")
        self.assertEqual(len(self.pede("GET", "/api/versoes")[1]["versoes"]), 2)
        S.guardar_versao = lambda *a, **k: (_ for _ in ()).throw(OSError("sem espaço"))
        self.assertEqual(self.pede("POST", "/api/versoes/guardar", {"motivo": "auto"}), (500, {"erro": "Não consegui guardar a cópia. Veja se há espaço livre no Home Assistant e tente de novo."}))

    def test_restaurar(self):
        nome = self.pede("POST", "/api/versoes/guardar", {"motivo": "importar"})[1]["nome"]
        self.config(lista=[])
        st, d = self.pede("POST", "/api/versoes/restaurar", {"nome": nome})
        self.assertEqual([i["produto"] for i in d["config"]["lista"]], ["Leite integral", "Café Pilão 500 g"])
        self.assertEqual(self.pede("POST", "/api/versoes/restaurar", {"nome": "config-20200101-000000-x.json"}), (400, {"erro": "Versão não encontrada."}))

    def test_exportar(self):
        self.ofertas({"gerado_em": "2026-11-01T10:00:00", "categorias": [categoria("mercados", [("merc-giassi", "Giassi", 1.0)])],
                      "lista": [{"produto": "Leite integral", "precos": {"merc-giassi": 4.89}}]})
        st, j = self.pede("GET", "/api/exportar/lista.json")
        self.assertEqual(j["lista"][0]["mais_barato"], {"loja": "Giassi", "tipo": "Mercado", "preco": 4.89})
        # 1.144.0: com as listas desligadas (ou sem elas), o arquivo não leva lista nenhuma; o resto vai se existe
        self.assertFalse({"listas", "historico", "reposicao", "cupons_meus"} & set(j))
        self.assertIn('filename="economia-minha-lista-', self.cab["Content-Disposition"])
        st, x = self.pede("GET", "/api/exportar/lista.xlsx")
        self.assertIn("Leite integral", zipfile.ZipFile(io.BytesIO(x)).read("xl/worksheets/sheet1.xml").decode())
        st, o = self.pede("GET", "/api/exportar/ofertas.json")
        self.assertEqual(o["gerado_em"], "2026-11-01T10:00:00")


class DadosEstragados(Rotas):
    """1.144.0 (a revisão final): o config.json cortado (a luz que caiu, o cartão com defeito) era lido como uma casa vazia, e a
    gravação seguinte punha o vazio por cima."""
    NAO = "Não consegui abrir os dados guardados, e nada foi gravado. Restaure um backup em Mais › Configurações › Dados."

    def corta(self, caminho=None):
        caminho = caminho or self.S.CONFIG
        with open(caminho, "rb") as f:
            b = f.read()
        with open(caminho, "wb") as f:
            f.write(b[:len(b) // 2])
        return b[:len(b) // 2]

    def le(self, caminho):
        with open(caminho, "rb") as f:
            return f.read()

    def ruins(self, nome="config.json"):
        return sorted(f for f in os.listdir(self.S.DATA) if f.startswith(nome + ".ruim-"))

    def produtos(self, cfg):
        return [i["produto"] for i in cfg["lista"]]

    def test_volta_a_versao_mais_nova_que_abre(self):
        S = self.S
        boa = S.guardar_versao("importar", forcar=True)
        self.config(lista=[{"produto": "Arroz"}])
        with open(os.path.join(S.VERSOES, "config-29991231-235959-auto.json"), "w", encoding="utf-8") as f:
            f.write('{"lista": [')  # a mais nova também não abre: passa para a seguinte
        rev = S.ler_config()["rev"]
        cortado = self.corta()
        st, e = self.pede("GET", "/api/estado")
        self.assertEqual(self.produtos(e["config"]), ["Leite integral", "Café Pilão 500 g"])
        quando = S.datetime.strptime(boa[7:22], "%Y%m%d-%H%M%S").isoformat()
        self.assertEqual(e["dados"], {"voltou": quando})
        self.assertGreater(e["config"]["rev"], rev, "a página aberta com a revisão de antes junta, não grava por cima")
        self.assertEqual(self.produtos(json.loads(self.le(S.CONFIG))), ["Leite integral", "Café Pilão 500 g"], "gravado como os dados de agora")
        self.assertEqual([self.le(os.path.join(S.DATA, f)) for f in self.ruins()], [cortado], "a cópia do estragado fica ao lado")
        self.assertRegex(self.ruins()[0], r"^config\.json\.ruim-\d{8}-\d{6}$")
        self.assertEqual([v["nome"] for v in self.pede("GET", "/api/versoes")[1]["versoes"]], [boa], "a versão que não abre não aparece")
        # o aviso fica até alguém tocar em Entendi, também com o app de novo no ar (o voltou.json) e com a casa em uso
        self.assertEqual(self.pede("PUT", "/api/config", dict(e["config"], raio_km=3))[0], 200)
        self.assertEqual(self.pede("GET", "/api/estado")[1]["dados"], {"voltou": quando})
        self.assertEqual(self.pede("POST", "/api/dados/entendi"), (200, {"ok": True, "dados": {}}))
        self.assertEqual(self.pede("GET", "/api/estado")[1]["dados"], {})
        self.assertEqual(len(self.ruins()), 1)

    def test_a_pagina_aberta_nao_grava_por_cima(self):
        S = self.S
        S.guardar_versao("importar", forcar=True)
        aberta = self.pede("GET", "/api/estado")[1]["config"]
        self.corta()
        st, d = self.pede("PUT", "/api/config", aberta)
        self.assertEqual((st, self.produtos(d["config"])), (409, ["Leite integral", "Café Pilão 500 g"]))
        self.assertEqual(self.pede("PUT", "/api/config", dict(aberta, rev=d["config"]["rev"]))[0], 200)

    def test_sem_versao_boa_nada_e_gravado_por_cima(self):
        S = self.S
        self.config(lista=[{"produto": "Leite integral"}], correria=True, repor={"inventario": True})
        chaves = {}
        S.publicar_correria()  # uma vez só, antes de ler: o arquivo leva a hora em que foi gravado
        S.publicar_integracao()
        for arq, ferr in ((S.CORRERIA_ARQ, "/api/integracao/ferramentas"), (S.INTEGRACAO_ARQ, "/api/integracao/compras?nome=leite")):
            chaves[arq] = self.le(arq)
            cab = {"Authorization": "Bearer " + json.loads(chaves[arq])["chave"]}
            self.assertEqual(self.pede("GET", ferr, cab=cab)[0], 200)
        cortado = self.corta()
        st, e = self.pede("GET", "/api/estado")
        self.assertEqual((e["config"], e["dados"]), (None, {"nao_abriu": True}))
        nao = (503, {"erro": self.NAO})
        self.assertEqual(self.pede("PUT", "/api/config", {"rev": 0, "cep": CEP, "lista": [{"produto": "Café"}]}), nao)
        self.assertEqual(self.pede("POST", "/api/cor", {"cor": "azul"}), nao)
        self.assertEqual(self.pede("POST", "/api/graficos/ordem", {"graficos_ordem": []}), nao)
        self.assertEqual(self.pede("GET", "/api/exportar/lista.json"), nao)
        self.assertEqual(self.pede("GET", "/api/exportar/lista.xlsx"), nao)
        self.assertEqual(self.pede("GET", "/api/graficos?larg=300"), nao, "nem os zeros de uma casa vazia nos Gráficos e no Relatório")
        self.assertEqual(self.pede("GET", "/api/relatorio.pdf?itens=1"), nao)
        os.makedirs(S.SHARE, exist_ok=True)
        antes = sorted(os.listdir(S.SHARE))
        self.assertEqual(self.pede("POST", "/api/backup"), (400, {"erro": self.NAO}))
        self.assertEqual(sorted(os.listdir(S.SHARE)), antes, "um backup vazio não toma o lugar dos bons")
        self.assertEqual(self.pede("POST", "/api/versoes/guardar", {"motivo": "importar"}), (200, {"nome": None}))
        self.assertEqual(S.listar_versoes(), [])
        # os outros apps recebem o erro, não uma casa vazia, e os arquivos da ligação ficam como estavam
        for arq, ferr in ((S.CORRERIA_ARQ, "/api/integracao/ferramentas"), (S.INTEGRACAO_ARQ, "/api/integracao/compras?nome=leite")):
            S.publicar_correria()
            S.publicar_integracao()
            self.assertEqual(self.le(arq), chaves[arq])
            self.assertEqual(self.pede("GET", ferr, cab={"Authorization": "Bearer " + json.loads(chaves[arq])["chave"]}), nao)
            self.assertEqual(self.pede("GET", ferr, cab={"Authorization": "Bearer outra"})[0], 401)
        self.assertEqual(self.le(S.CONFIG), cortado, "o arquivo continua como estava")
        self.assertEqual([self.le(os.path.join(S.DATA, f)) for f in self.ruins()], [cortado], "uma cópia só, com muitas leituras")
        # o Importar é uma das três saídas
        st, d = self.pede("PUT", "/api/config", {"rev": 0, "importar": True, "cep": CEP, "lista": [{"produto": "Café"}]})
        self.assertEqual((st, self.produtos(d["config"])), (200, ["Café"]))
        self.assertNotIn("importar", json.loads(self.le(S.CONFIG)))
        self.assertEqual(self.pede("GET", "/api/estado")[1]["dados"], {})

    def test_restaurar_um_backup_e_comecar_do_zero(self):
        S = self.S
        os.makedirs(S.SHARE, exist_ok=True)
        zip_ = self.pede("POST", "/api/backup")[1]["backups"][0]["nome"]
        S.gravar_json(S.GASTOS, {"2026-12": [1]})
        self.corta()
        st, d = self.pede("POST", "/api/backup/restaurar", {"nome": zip_})
        self.assertEqual((st, self.produtos(d["config"])), (200, ["Leite integral", "Café Pilão 500 g"]))
        self.assertEqual(self.pede("GET", "/api/estado")[1]["dados"], {})
        self.assertEqual(len(self.ruins("gastos.json")), 1, "sem uma versão de antes, o que ia ser trocado ficou ao lado")
        self.corta()
        st, d = self.pede("POST", "/api/zerar")
        self.assertEqual((st, d["config"]["lista"] if "lista" in d["config"] else []), (200, []))
        self.assertEqual(self.pede("GET", "/api/estado")[1]["dados"], {})
        self.assertEqual(len(self.ruins()), 2, "cada arquivo ruim com a sua cópia")

    def test_o_cartao_que_nao_leu_nao_e_um_arquivo_estragado(self):
        S = self.S
        S.guardar_versao("importar", forcar=True)
        antes, abre = self.le(S.CONFIG), S._abrir_config

        def nega():
            raise PermissionError(13, "em uso")
        S._abrir_config = nega
        self.assertEqual(self.pede("GET", "/api/estado")[1]["dados"], {"nao_abriu": True})
        self.assertEqual(self.pede("PUT", "/api/config", {"rev": 0, "lista": []})[0], 503)
        S._abrir_config = abre
        self.assertEqual((self.pede("GET", "/api/estado")[1]["dados"], self.le(S.CONFIG), self.ruins()), ({}, antes, []), "abriu depois: nada voltou")

    def test_outra_coisa_no_lugar_dos_dados(self):
        """Um JSON inteiro que não é a casa (uma lista) também não abre, nem como versão."""
        S = self.S
        boa = S.guardar_versao("importar", forcar=True)
        with open(S.CONFIG, "w", encoding="utf-8") as f:
            f.write("[1, 2]")
        with mock.patch.object(S, "listar_versoes", lambda: [{"nome": "config-29991231-235959-auto.json", "quando": "x"}, {"nome": boa, "quando": "2026-12-22T22:10:00"}]):
            with open(os.path.join(S.VERSOES, "config-29991231-235959-auto.json"), "w", encoding="utf-8") as f:
                f.write('["outra coisa"]')
            self.assertEqual(self.produtos(S.config_cru()), ["Leite integral", "Café Pilão 500 g"])
        self.assertEqual(self.pede("GET", "/api/estado")[1]["dados"], {"voltou": "2026-12-22T22:10:00"})

    def test_o_disco_cheio_na_hora_de_voltar(self):
        """Sem lugar para a cópia do estragado, nada muda; sem lugar para gravar a versão, ela espera a próxima vez."""
        S = self.S
        S.guardar_versao("importar", forcar=True)
        cortado = self.corta()

        def cheio(*a, **k):
            raise OSError(28, "sem espaço")
        with mock.patch.object(S.shutil, "copy2", cheio):
            self.assertEqual((S.config_cru(), S.dados_nao_abriram(), self.ruins()), ({}, True, []))
        S.NAO_ABRIU.clear()
        with mock.patch.object(S, "gravar_json", cheio):
            self.assertEqual((S.config_cru(), S.dados_nao_abriram()), ({}, True))
        self.assertEqual((self.le(S.CONFIG), len(self.ruins())), (cortado, 1), "o estragado continua no lugar dele, com a cópia ao lado")
        S.NAO_ABRIU.clear()
        self.assertEqual(self.produtos(S.config_cru()), ["Leite integral", "Café Pilão 500 g"])

    def test_dois_pedidos_ao_mesmo_tempo(self):
        """O primeiro já voltou a versão (ou apagou o arquivo) quando o segundo consegue a trava."""
        S, abre = self.S, self.S._abrir_config
        for depois, espera in ((abre, ["Leite integral", "Café Pilão 500 g"]), (mock.Mock(side_effect=FileNotFoundError()), None)):
            vezes = []

            def le_config():
                vezes.append(1)
                if len(vezes) == 1:
                    raise ValueError("cortado")
                return depois()
            with mock.patch.object(S, "_abrir_config", le_config):
                v = S.config_cru()
            self.assertEqual((self.produtos(v) if v else None, bool(S.NAO_ABRIU), self.ruins()), (espera, False, []))

    def test_o_arquivo_em_uso_por_um_instante(self):
        """O antivírus do Windows com o arquivo na mão: lê de novo, sem dizer que os dados não abriram."""
        S, vezes = self.S, []

        def abre_depois(caminho, *a, **k):
            vezes.append(caminho)
            if len(vezes) < 3:
                raise PermissionError(13, "em uso")
            return open(caminho, *a, **k)
        with mock.patch.object(S, "open", abre_depois, create=True):
            self.assertEqual(self.produtos(S.config_cru()), ["Leite integral", "Café Pilão 500 g"])
        self.assertEqual((len(vezes), S.dados_nao_abriram()), (3, False))

    def test_os_outros_arquivos_deixam_a_copia(self):
        S = self.S
        S.gravar_json(S.GASTOS, {"2026-12": {"mercados": 120.5}})
        cortado = self.corta(S.GASTOS)
        self.assertEqual([S.ler_json(S.GASTOS, {}) for _ in range(3)], [{}, {}, {}])
        S.gravar_json(S.GASTOS, {"2027-01": {}})
        self.assertEqual([self.le(os.path.join(S.DATA, f)) for f in self.ruins("gastos.json")], [cortado])


class Mapa(Rotas):
    def test_atualizar_ocupado(self):
        S = self.S
        S.BUSCA["rodando"] = True
        self.assertEqual(self.pede("POST", "/api/lojas-mapa/atualizar", {})[1], {"ok": False, "msg": "Espere a busca terminar."})
        S.BUSCA["rodando"], S.SONDA["rodando"] = False, True
        self.assertEqual(self.pede("POST", "/api/lojas-mapa/atualizar", {})[1]["msg"], "Estou testando as lojas. Espere terminar.")

    def test_atualizar_com_corpo_ruim(self):
        S = self.S
        S.atualizar_lojas_mapa = lambda d: {"ok": True, "recebi": d}
        self.assertEqual(self.pede("POST", "/api/lojas-mapa/atualizar", bruto=b"{x")[1]["recebi"], {})
        self.assertEqual(self.pede("POST", "/api/lojas-mapa/atualizar", bruto=b"[1]")[1]["recebi"], {})
        self.assertEqual(self.pede("POST", "/api/lojas-mapa/atualizar", {"raio_km": 1})[1]["recebi"], {"raio_km": 1})

    def test_testar_uma_loja(self):
        S = self.S
        feito = threading.Event()
        S.sonda_loja = lambda cfg, c, r: (feito.set(), S.SONDA.update(rodando=False))
        self.assertEqual(self.pede("POST", "/api/lojas-mapa/testar-loja", {"categoria": "x", "rede": "y"}), (400, {"ok": False, "msg": "Loja inválida."}))
        self.assertEqual(self.pede("POST", "/api/lojas-mapa/testar-loja", {"categoria": "mercados", "rede": ""})[0], 400)
        self.assertEqual(self.pede("POST", "/api/lojas-mapa/testar-loja", bruto=b"{x")[0], 400)
        self.assertEqual(self.pede("POST", "/api/lojas-mapa/testar-loja", {"categoria": "online", "rede": "mkt:shopee"}), (200, {"ok": True}))
        self.assertTrue(feito.wait(5))
        S.SONDA["rodando"] = True
        self.assertEqual(self.pede("POST", "/api/lojas-mapa/testar-loja", {"categoria": "mercados", "rede": "merc-x"})[0], 409)

    def test_consultas(self):
        S = self.S
        S.gravar_json(S.LOJAS_MAPA, {"fontes": ["OpenStreetMap"], "em": "2026-11-01", "lojas": {"mercados": [{"nome": "X"}]}, "sites": {"segredo": 1}})
        self.assertEqual(self.pede("GET", "/api/lojas-mapa")[1], {"fontes": ["OpenStreetMap"], "em": "2026-11-01", "lojas": {"mercados": [{"nome": "X"}]}})
        self.assertEqual(self.pede("GET", "/api/lojas-mapa/teste")[1], S.SONDA)
        self.assertEqual(self.pede("GET", "/api/folhetos")[1], {"lojas": []})
        self.assertEqual([x["id"] for x in self.pede("GET", "/api/lojas-diretas")[1]["lojas"]], ["giassi", "angeloni"])


class CorpoLido(Rotas):
    """1.94.16: as rotas que respondem cedo (a busca ou o teste rodando, a IA desligada) e as que trocam o corpo grande
    por {} leem o pedido inteiro antes da resposta. Antes, o corpo ficava na conexão e, no Windows, ela caía (WinError
    10053) antes de o cliente ler a resposta."""

    def servidor_que_conta(self):
        S, lidos = self.S, []

        class Conta:  # o rfile que conta o que o servidor leu (o cabeçalho e o corpo)
            def __init__(self, f):
                self.f, self.n = f, 0

            def read(self, *a):
                d = self.f.read(*a)
                self.n += len(d)
                return d

            def readline(self, *a):
                d = self.f.readline(*a)
                self.n += len(d)
                return d

            def __getattr__(self, k):
                return getattr(self.f, k)

        class Painel(S.Painel):
            def setup(self):
                super().setup()
                self.rfile = Conta(self.rfile)

            def finish(self):
                lidos.append(self.rfile.n)
                super().finish()

        srv = S.ThreadingHTTPServer(("127.0.0.1", 0), Painel)
        srv.daemon_threads = True
        threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        return srv.server_address[1], lidos

    def manda(self, porta, caminho, corpo, tamanho=None):
        pedido = (f"POST {caminho} HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\n"
                  f"Content-Length: {len(corpo) if tamanho is None else tamanho}\r\n\r\n").encode() + corpo
        with socket.create_connection(("127.0.0.1", porta), timeout=10) as s:
            s.sendall(pedido)
            resp = b""
            while bloco := s.recv(65536):
                resp += bloco
        cab, _, d = resp.partition(b"\r\n\r\n")
        return len(pedido), int(cab.split()[1]), json.loads(d)

    def test_o_corpo_e_lido_antes_da_resposta(self):
        S = self.S
        porta, lidos = self.servidor_que_conta()
        corpo = json.dumps({"mercados_entrega": False, "raio_km": 3, "categoria": "mercados", "rede": "merc-x", "nome": "Giassi"}).encode()
        casos = [("BUSCA", "/api/regiao/atualizar", corpo, 200, {"ok": False, "msg": "Espere a busca terminar."}),
                 ("BUSCA", "/api/lojas-mapa/atualizar", corpo, 200, {"ok": False, "msg": "Espere a busca terminar."}),
                 ("SONDA", "/api/lojas-mapa/testar-loja", corpo, 409, {"ok": False, "msg": "Já tem um teste rodando. Espere ele terminar."}),
                 ("IA", "/api/clube/beneficios", corpo, 409, None),
                 ("", "/api/regiao/atualizar", b'{"x": "' + b"a" * 3000 + b'"}', 200, {"ok": True, "msg": ""})]
        for ocupado, caminho, dado, st, esperado in casos:
            with self.subTest(caminho=caminho, ocupado=ocupado):
                S.BUSCA["rodando"], S.SONDA["rodando"] = ocupado == "BUSCA", ocupado == "SONDA"
                self.config(usar_ia=ocupado != "IA")
                antes = len(lidos)
                enviado, status, d = self.manda(porta, caminho, dado)
                self.assertEqual(status, st)
                if esperado is not None:
                    self.assertEqual(d, esperado)
                self.espera(lambda: len(lidos) > antes, msg="o pedido não terminou")
                self.assertEqual(lidos[antes], enviado, "o servidor deixou o corpo na conexão")
        S.BUSCA["rodando"] = S.SONDA["rodando"] = False

    def test_o_403_le_o_corpo(self):
        """1.94.19: fora do ingress, o corpo é lido antes do 403 (o test_so_pelo_ingress caía no Windows, WinError 10053)."""
        S = self.S
        porta, lidos = self.servidor_que_conta()
        S.ALLOW_ALL, S.INGRESS_IPS = False, {"172.30.32.2"}
        enviado, status, d = self.manda(porta, "/api/clube/beneficios", json.dumps({"cep": "1" * 500}).encode())
        self.assertEqual((status, d), (403, {"erro": "Acesso só pelo Home Assistant."}))
        self.espera(lambda: lidos, msg="o pedido não terminou")
        self.assertEqual(lidos[0], enviado, "o servidor deixou o corpo na conexão")
        self.assertEqual(self.manda(porta, "/api/clube/beneficios", b"", tamanho="x")[1], 403, "o tamanho estragado")

    def test_o_tamanho_que_nao_e_numero(self):
        """O Content-Length estragado não diz onde o corpo acaba: vale {} e a conexão fecha depois da resposta."""
        porta, _ = self.servidor_que_conta()
        self.S.BUSCA["rodando"] = True
        try:
            self.assertEqual(self.manda(porta, "/api/regiao/atualizar", b"", tamanho="x")[1:],
                             (200, {"ok": False, "msg": "Espere a busca terminar."}))
        finally:
            self.S.BUSCA["rodando"] = False
        S = self.S
        fake = type("F", (), {"headers": {"Content-Length": "5"}, "rfile": io.BytesIO(b"[1,2]"), "close_connection": False})()
        self.assertEqual(S.Painel._corpo_pequeno(fake, 100), {}, "uma lista vira {}")
        fake.headers, fake.rfile = {"Content-Length": "3"}, io.BytesIO(b"{x}")
        self.assertEqual(S.Painel._corpo_pequeno(fake, 100), {}, "o JSON estragado vira {}")
        self.assertEqual(fake.rfile.tell(), 3)


class Buscar(Rotas):
    def test_buscar(self):
        S = self.S
        comecou = threading.Event()
        S.buscar = lambda: (comecou.set(), S.BUSCA.update(rodando=False))
        self.assertEqual(self.pede("POST", "/api/buscar"), (202, {"ok": True, "fila": False}))
        self.assertTrue(comecou.wait(5))
        S.BUSCA["rodando"] = True
        # 1.109.0: com outra rodando, entra na fila (nunca recusa); de novo, não repete
        self.assertEqual(self.pede("POST", "/api/buscar"), (202, {"ok": True, "fila": True}))
        self.assertEqual(self.pede("POST", "/api/buscar"), (202, {"ok": True, "fila": True}))
        self.assertEqual(len(S.FILA), 1)
        S.BUSCA["rodando"] = False
        S.FILA.clear()
        self.config(cep="")
        self.assertEqual(self.pede("POST", "/api/buscar"), (400, {"erro": "Salve o CEP em Configurações › Casa antes de buscar."}))

    def test_buscar_itens(self):
        S = self.S
        pedidos = []
        S.buscar_itens = lambda itens: (pedidos.append(itens), S.BUSCA.update(rodando=False))
        self.assertEqual(self.pede("POST", "/api/buscar-itens", {"itens": ["nada"]}), (400, {"erro": "Esse item não está na lista."}))
        self.assertEqual(self.pede("POST", "/api/buscar-itens", bruto=b""), (400, {"erro": "O pedido veio vazio."}))
        self.config(lista=[{"produto": f"Item {i}"} for i in range(12)])
        self.assertEqual(self.pede("POST", "/api/buscar-itens", {"itens": [f"item {i}" for i in range(12)] + ["Item 0"]})[0], 202)
        self.espera(lambda: pedidos)
        self.assertEqual(pedidos[0], [f"Item {i}" for i in range(8)], "o nome da lista, sem repetir, até 8")
        self.assertEqual(self.pede("POST", "/api/buscar-itens", {"itens": "Item 0"}), (400, {"erro": "Esse item não está na lista."}))

    def test_comparar(self):
        S = self.S
        pedidos = []
        S.comparar_oferta = lambda oid: (pedidos.append(oid), S.BUSCA.update(rodando=False))
        sumiu = (400, {"erro": "Essa oferta não está mais nas ofertas. Toque em Buscar para atualizar."})
        self.assertEqual(self.pede("POST", "/api/comparar", {"id": "o-1"}), sumiu)
        self.assertEqual(self.pede("POST", "/api/comparar", {"id": 3}), sumiu)
        self.assertEqual(self.pede("POST", "/api/comparar", bruto=b"[1]")[0], 400)
        self.assertEqual(self.pede("POST", "/api/comparar", bruto=b""), (400, {"erro": "O pedido veio vazio."}))
        S.gravar_json(S.OFERTAS, {"categorias": [{"id": "mercados", "redes": [{"id": "merc-a", "nome": "A"}], "ofertas": [
            {"id": "o-1", "rede": "merc-a", "produto": "Café 500 g", "preco_oferta": 20}, {"id": "o-2", "rede": "merc-a", "produto": "Sem preço"}]}]})
        self.assertEqual(self.pede("POST", "/api/comparar", {"id": "o-2"}), sumiu, "oferta sem preço não se compara")
        self.assertEqual(self.pede("POST", "/api/comparar", {"id": "o-1"}), (202, {"ok": True, "fila": False}))
        self.espera(lambda: pedidos)
        self.assertEqual(pedidos, ["o-1"])
        S.BUSCA["rodando"] = True
        self.assertEqual(self.pede("POST", "/api/comparar", {"id": "o-1"}), (202, {"ok": True, "fila": True}), "1.109.0: uma de cada vez, na fila")
        S.BUSCA["rodando"] = False
        S.FILA.clear()
        S.guarda_comparacao("o-1", {"em": "2026-11-08T10:00:00-03:00", "produto": "Café", "preco": 20, "precos": []})
        self.assertEqual(self.pede("GET", "/api/estado")[1]["comparacoes"], {"o-1": {"em": "2026-11-08T10:00:00-03:00", "produto": "Café", "preco": 20, "precos": []}})
