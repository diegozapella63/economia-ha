"""1.116.0: Comparar pelo sentido (os vetores do Gemini pelo CorrerIA; 1.121.0: sem a chave própria): o transporte (sentido.py),
o cache, a escolha, o Uso da IA, a regra do ofertas_do_item e as rotas. Vetores falsos e servidores falsos: nenhum
pedido sai para a rede."""
import json
import math
import os
import threading
import urllib.error
import urllib.request

from apoio import Cenario

EMB = "/gemini/models/gemini-embedding-001:batchEmbedContents"
# os «sentidos» falsos: cada palavra puxa para um eixo; os nomes parecidos ficam perto, os outros longe
EIXOS = {"leite": 0, "integral": 1, "int": 1, "desnatado": 2, "batata": 3, "palha": 4, "ovo": 5, "ovos": 5, "ovomalte": 6,
         "achocolatado": 6, "arroz": 7, "farinha": 8, "cafe": 9, "condensado": 10}
PESO = {"palha": 1.3, "farinha": 1.4, "condensado": 1.2}


def vetor(texto, dim=12):
    import unicodedata
    t = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
    v = [0.0] * dim
    for w in t.replace("-", " ").replace(".", " ").replace(",", " ").split():
        if w in EIXOS:
            v[EIXOS[w]] += PESO.get(w, 1.0)
    v[11] += 0.05  # nenhum vetor zerado
    return v


def gemini_falso(lojas, pedidos, codigo=200):
    def f(p):
        corpo = json.loads(p.corpo)
        pedidos.append((p.cabecalhos, corpo))
        if codigo != 200:
            return codigo, {"error": {"message": "falso"}}
        return {"embeddings": [{"values": vetor(r["content"]["parts"][0]["text"])} for r in corpo["requests"]]}
    lojas.rotas[EMB] = f


def correria_falso(lojas, pedidos, codigo=200):
    """1.121.0: os vetores pela central do CorrerIA (a chave própria saiu)."""
    def f(p):
        pedidos.append(p.cabecalhos)
        if codigo != 200:
            return codigo, {}
        return {"modelo": "gemini-embedding-001", "dim": 768, "vetores": [vetor(t) for t in json.loads(p.corpo)["textos"]]}
    lojas.rotas["/api/central/embeddings"] = f


def central(S, base, com=True):
    os.makedirs(os.path.dirname(S.CENTRAL_ARQ), exist_ok=True)
    with open(S.CENTRAL_ARQ, "w", encoding="utf-8") as f:
        json.dump({"versao": 1, "url": base, "ip_url": None,
                   **({"embeddings": {"modelo": "gemini-embedding-001", "dim": 768, "rota": "/api/central/embeddings"}} if com else {})}, f)


class Transporte(Cenario):
    def test_o_cache(self):
        sen = self.S.sentido
        self.assertEqual(sen.chave_cache("m", 768, " Leite  Integral "), sen.chave_cache("m", 768, "leite integral"))
        self.assertNotEqual(sen.chave_cache("m", 768, "leite"), sen.chave_cache("outro", 768, "leite"), "outro modelo, outro vetor")
        self.assertNotEqual(sen.chave_cache("m", 768, "leite"), sen.chave_cache("m", 256, "leite"))
        arq = os.path.join(self.pasta, "vet.json")
        c = sen.Cache(arq)
        c.poe("m", 3, [("leite", [3, 4, 0])])
        v = sen.Cache(arq).pega("m", 3, "LEITE")
        self.assertTrue(all(abs(a - b) < 0.001 for a, b in zip(v, [0.6, 0.8, 0])), v)
        self.assertIsNone(c.pega("m", 3, "arroz"))
        if os.name != "nt":
            self.assertEqual(os.stat(arq).st_mode & 0o777, 0o600)
        c.MAX = 2
        c.poe("m", 3, [("a", [1, 0, 0]), ("b", [0, 1, 0])])
        self.assertIsNone(c.pega("m", 3, "leite"), "o mais velho sai")
        with open(arq, "w", encoding="utf-8") as f:
            f.write("quebrado")
        self.assertIsNone(sen.Cache(arq).pega("m", 3, "a"))
        c.d = {sen.chave_cache("m", 3, "x"): "!!"}
        self.assertIsNone(c.pega("m", 3, "x"))
        self.assertAlmostEqual(sen.cosseno(sen.unitario([1, 1]), sen.unitario([1, 1])), 1.0)
        self.assertAlmostEqual(sen.cosseno(sen.unitario([1, 0]), sen.unitario([0, 0])), 0.0)

    def test_pelo_gemini_em_lotes_e_uma_vez(self):
        sen, pedidos = self.S.sentido, []
        gemini_falso(self.lojas, pedidos)
        c = sen.Cache(os.path.join(self.pasta, "vet.json"))
        textos = [f"Produto {i}" for i in range(250)] + ["Produto 1", "  "]
        out = sen.vetores(textos, lambda lote: sen.pelo_gemini(lote, "chave-teste"), c, sen.MODELO)
        self.assertEqual(len(out), 250)
        self.assertEqual([len(b["requests"]) for _, b in pedidos], [100, 100, 50], "de 100 em 100")
        cab, corpo = pedidos[0]
        self.assertEqual(cab.get("X-Goog-Api-Key") or cab.get("x-goog-api-key"), "chave-teste")
        self.assertEqual(corpo["requests"][0], {"model": "models/gemini-embedding-001", "content": {"parts": [{"text": "Produto 0"}]},
                                                "taskType": "SEMANTIC_SIMILARITY", "outputDimensionality": 768})
        sen.vetores(textos, lambda lote: sen.pelo_gemini(lote, "chave-teste"), c, sen.MODELO)
        self.assertEqual(len(pedidos), 3, "o mesmo nome não é pedido de novo")
        self.assertAlmostEqual(math.sqrt(sum(x * x for x in out["Produto 0"])), 1.0, places=5)

    def test_a_espera_pedida_torta(self):
        """A cobertura: a resposta de erro que não se lê e o Retry-After que não é número: a espera de sempre."""

        class Erro:
            headers = {"Retry-After": "logo"}

            def read(self, _n):
                raise OSError("caiu")

        self.assertEqual(self.S.sentido._espera(Erro(), 30), (30.0, {}))

    def test_os_erros_do_gemini(self):
        sen = self.S.sentido
        for codigo, msg in ((403, r"recusou a chave \(403\)"), (500, "erro 500")):
            gemini_falso(self.lojas, [], codigo)
            with self.assertRaisesRegex(sen.ErroSentido, msg) as e:
                sen.pelo_gemini(["leite"], "x")
            self.assertEqual(e.exception.codigo, codigo)
        self.lojas.rotas[EMB] = lambda p: (429, {"error": {}})
        with self.assertRaises(sen.ErroSentido) as e:
            sen.pelo_gemini(["leite"], "x")
        self.assertEqual((e.exception.codigo, e.exception.espera), (429, 30), "sem Retry-After, 30 s")
        self.lojas.rotas[EMB] = lambda p: {"embeddings": [{"values": []}]}
        with self.assertRaisesRegex(sen.ErroSentido, "sem os vetores"):
            sen.pelo_gemini(["leite"], "x")
        os.environ["SENTIDO_GEMINI"] = "http://127.0.0.1:9/nada"
        with self.assertRaisesRegex(sen.ErroSentido, "Sem conexão"):
            sen.pelo_gemini(["leite"], "x")

    def test_pelo_correria(self):
        sen, pedidos = self.S.sentido, []

        def central(p):
            pedidos.append((p.cabecalhos, json.loads(p.corpo)))
            return {"modelo": "gemini-embedding-001", "dim": 768, "vetores": [vetor(t) for t in json.loads(p.corpo)["textos"]]}
        self.lojas.rotas["/api/central/embeddings"] = central
        c = {"versao": 1, "url": "http://127.0.0.1:9", "ip_url": self.lojas.base, "embeddings": {"modelo": "gemini-embedding-001", "dim": 768,
                                                                                                    "rota": "/api/central/embeddings"}}
        modelo, vs = sen.pelo_correria(["Leite integral", "x" * 3000], c, "chave-do-app", "economia")
        self.assertEqual((modelo, len(vs)), ("gemini-embedding-001", 2), "o url não responde: o ip_url")
        cab, corpo = pedidos[0]
        self.assertEqual((cab.get("Authorization"), cab.get("X-App")), ("Bearer chave-do-app", "economia"))
        self.assertEqual((corpo["tipo"], len(corpo["textos"][1])), ("SEMANTIC_SIMILARITY", 2000))
        for codigo, corpo_r, msg, espera in ((401, {}, "a chave não confere ou a central está desligada", None), (403, {}, "a chave não confere", None),
                                             (429, {"espera": 12}, "pediu para esperar", 12), (503, {"erro": "Sem a chave do Gemini no CorrerIA."}, "Sem a chave do Gemini", None)):
            self.lojas.rotas["/api/central/embeddings"] = lambda p, c_=codigo, r_=corpo_r: (c_, r_)
            with self.assertRaisesRegex(sen.ErroSentido, msg) as e:
                sen.pelo_correria(["leite"], c, "k", "economia")
            self.assertEqual((e.exception.codigo, e.exception.espera), (codigo, espera))
        self.lojas.rotas["/api/central/embeddings"] = lambda p: {"vetores": []}
        with self.assertRaisesRegex(sen.ErroSentido, "sem os vetores"):
            sen.pelo_correria(["leite"], c, "k", "economia")
        with self.assertRaisesRegex(sen.ErroSentido, "ainda não tem a chave"):
            sen.pelo_correria(["leite"], {"url": self.lojas.base}, "k", "economia")
        with self.assertRaisesRegex(sen.ErroSentido, "Sem conexão com o CorrerIA"):
            sen.pelo_correria(["leite"], dict(c, ip_url=None), "k", "economia")


class Regra(Cenario):
    """O ofertas_do_item com os vetores falsos (a função no lugar da rede)."""

    def of(self, *nomes):
        return [{"produto": n, "preco_oferta": 9.9} for n in nomes]

    def vet(self, textos):
        return {self.S.sentido.texto_limpo(t): self.S.sentido.unitario(vetor(t)) for t in textos}

    def nomes(self, r):
        return [o["produto"] for o in r[0]]

    def test_o_sentido_aceita_recusa_e_deixa_as_letras(self):
        S = self.S
        ofs = self.of("Leite UHT Int. Bemtal 1 litro", "Leite condensado Dunalvi 395 g", "Ovomalte achocolatado 400 g")
        self.assertEqual(self.nomes(S.ofertas_do_item("Leite integral", ofs)), [], "pelas letras, o «Int.» não é integral")
        self.assertEqual(self.nomes(S.ofertas_do_item("Leite integral", ofs, self.vet)), ["Leite UHT Int. Bemtal 1 litro"],
                         "pelo sentido, é: o tipo inteiro no nome e o sentido acima do SENTIDO_ACEITA")
        self.assertEqual(self.nomes(S.ofertas_do_item("Ovo", ofs, self.vet)), [], "«ovo» não é «Ovomalte»: nem candidato")
        # as letras batem, o sentido diz que não (abaixo do SENTIDO_RECUSA)
        bp = self.of("Batata palha Bemtal 1 kg", "Batata inglesa Corvelo 1 kg")
        self.assertEqual(self.nomes(S.ofertas_do_item("Batata", bp)), ["Batata palha Bemtal 1 kg", "Batata inglesa Corvelo 1 kg"])
        self.assertEqual(self.nomes(S.ofertas_do_item("Batata", bp, self.vet)), ["Batata inglesa Corvelo 1 kg"])
        # sem os vetores (erro, desligado): as letras, como antes
        self.assertEqual(self.nomes(S.ofertas_do_item("Batata", bp, lambda t: None)), ["Batata palha Bemtal 1 kg", "Batata inglesa Corvelo 1 kg"])
        self.assertEqual(self.nomes(S.ofertas_do_item("Batata", bp, lambda t: {})), ["Batata palha Bemtal 1 kg", "Batata inglesa Corvelo 1 kg"])

    def test_a_folga_sobre_o_outro_item_da_lista(self):
        S = self.S
        ofs = self.of("Leite UHT Int. Bemtal 1 litro")

        def quase(textos):  # o desnatado quase tão perto quanto o integral: sem folga, as letras decidem
            v = self.vet(textos)
            v["Leite desnatado"] = S.sentido.unitario([1.0, 0.9, 0.3] + [0.0] * 8 + [0.05])
            return v
        self.assertEqual(self.nomes(S.ofertas_do_item("Leite integral", ofs, quase, ["Leite integral", "Leite desnatado"])), [])
        self.assertEqual(self.nomes(S.ofertas_do_item("Leite integral", ofs, self.vet, ["Leite integral", "Leite desnatado"])),
                         ["Leite UHT Int. Bemtal 1 litro"], "com folga, o sentido decide")

    def test_o_meio_fica_com_as_letras(self):
        S = self.S
        ofs = self.of("Leite integral Bemtal 1 L")

        def meio(textos):
            v = self.vet(textos)
            v[S.sentido.texto_limpo("Leite integral Bemtal 1 L")] = S.sentido.unitario([1.0, 0.4] + [0.0] * 9 + [0.5])
            return v
        self.assertEqual(self.nomes(S.ofertas_do_item("Leite integral", ofs, meio)), ["Leite integral Bemtal 1 L"], "entre os dois: as letras")


class Escolha(Cenario):
    def central(self, url=None, com=True):
        central(self.S, url or self.lojas.base, com)

    def test_o_modo(self):
        S = self.S
        self.config()
        self.assertIsNone(S.sentido_modo(S.ler_config()), "sem nada: as letras")
        self.assertIsNone(S._sentido_de(S.ler_config()))
        self.assertEqual(S.sentido_estado(S.ler_config())["correria"], {"ok": False, "msg": "Ligue o Usar com o CorrerIA, aqui em Integrações."})
        self.config(correria=True)
        self.assertEqual(S.sentido_estado(S.ler_config())["correria"]["msg"],
                         "No CorrerIA, ligue Dividir com os outros apps em Configurações › Integrações › Chaves para os apps.")
        self.central(com=False)
        self.assertIsNone(S.sentido_modo(S.ler_config()), "o central.json sem os embeddings")
        self.central()
        self.assertEqual(S.sentido_modo(S.ler_config()), "correria", "sem escolha, o CorrerIA quando dá")
        self.assertEqual(S.sentido_estado(S.ler_config())["correria"], {"ok": True, "msg": ""})
        self.config(correria=True, sentido="desligado")
        self.assertIsNone(S.sentido_modo(S.ler_config()))
        self.config(correria=True, usar_ia=False)  # 1.125.0: o Achar parecidos fica no cartão da IA e vai com o Usar IA
        self.assertIsNone(S.sentido_modo(S.ler_config()), "sem o Usar IA: as letras")
        self.assertEqual(S.sentido_estado(S.ler_config())["escolha"], "", "nenhuma escolhida (o config() grava tudo de novo)")
        # 1.121.0 (o dono: "pode tirar fora, ou usa do correria ou não usa"): a chave própria não vale mais
        self.config(correria=True, sentido="chave")
        self.assertEqual((S.sentido_modo(S.ler_config()), S.sentido_estado(S.ler_config())["escolha"]), ("correria", ""), "a chave de antes: o CorrerIA")
        self.assertFalse(hasattr(S, "_gemini_tela") or hasattr(S, "gemini_chave"), "sem a leitura da chave")

    def test_a_migracao_da_chave_propria(self):
        """1.121.0: ao iniciar, a chave própria do Gemini sai. Quem a escolheu passa ao CorrerIA, quando a central dele
        oferece o uso; senão, Desligado. A chave guardada é apagada; as outras ficam."""
        S = self.S
        S.grava_segredos({"gemini": {"key": "AIza-teste-1234"}, "brave": {"key": "b"}})
        self.config(correria=True, sentido="chave", preco_bom="chave")
        self.central()  # com os embeddings, sem o buscar
        rev = S.ler_config()["rev"]
        S.gemini_migrar()
        c = S.ler_config()
        self.assertEqual((c["sentido"], c["preco_bom"]), ("correria", "chave"), "o sentido tem a central; 1.125.0: o preço bom não tem mais escolha")
        self.assertEqual(S.segredos(), {"brave": {"key": "b"}}, "só a chave do Gemini sai")
        self.assertIn("Gemini: a chave própria foi apagada (1.121.0)", self.log)
        self.assertGreater(c["rev"], rev)
        self.assertEqual([(m["chave"], m["valor"], m["rev"]) for m in S.DIARIO[-1:]], [("sentido", "correria", c["rev"])],
                         "no diário: a página com a revisão de antes não perde a troca")
        rev, n = c["rev"], len(self.log)
        S.gemini_migrar()
        self.assertEqual((S.ler_config()["rev"], len(self.log)), (rev, n), "de novo: nada muda")
        self.config(sentido="chave")  # sem o CorrerIA: desligado
        S.gemini_migrar()
        self.assertEqual(S.ler_config()["sentido"], "desligado")

    def test_pelo_correria(self):
        S, pedidos = self.S, []

        def f(p):
            pedidos.append(p.cabecalhos)
            return {"modelo": "gemini-embedding-002", "dim": 768, "vetores": [vetor(t) for t in json.loads(p.corpo)["textos"]]}
        self.lojas.rotas["/api/central/embeddings"] = f
        self.config(correria=True)
        self.central()
        vs = S.sentido_vetores(S.ler_config(), ["Leite integral"])
        self.assertEqual(list(vs), ["Leite integral"])
        self.assertEqual(pedidos[0]["Authorization"], "Bearer " + S.correria_chave())
        self.assertIn("Gemini pelo CorrerIA", S.uso_resumo()["hoje"]["ias"])
        self.assertIsNotNone(S._SENTIDO_CACHE.pega("gemini-embedding-002", 768, "leite integral"), "guardado com o modelo que voltou")
        self.lojas.rotas["/api/central/embeddings"] = lambda p: (403, {})
        S._SENTIDO_CACHE.d = {}
        self.assertIsNone(S.sentido_vetores(S.ler_config(), ["Arroz"]))
        self.assertEqual(S.sentido_estado(S.ler_config())["erro"], S.LIGAR_NO_CORRERIA, "1.121.0: na tela, o que fazer")
        self.assertIn("comparar pelo sentido: O CorrerIA recusou o pedido: a chave não confere ou a central está desligada no CorrerIA.", self.log)

    def test_o_item_da_lista_pelo_sentido(self):
        S = self.S
        correria_falso(self.lojas, [])
        self.config(correria=True, lista=[{"produto": "Leite integral"}, {"produto": "Leite desnatado"}])
        self.central()
        cfg = S.ler_config()
        with self.assertRaises(S.ErroAmbiguo):
            S._indice_na_lista(cfg, "leite")
        self.assertEqual(S._melhor_pelo_sentido(cfg, "leite integral Bemtal", [(0, "Leite integral"), (1, "Leite desnatado")]), 0)
        self.assertIsNone(S._melhor_pelo_sentido(S.ler_config() | {"sentido": "desligado"}, "x", [(0, "a")]))


class Rotas(Cenario):
    def setUp(self):
        super().setUp()
        S = self.S
        self.srv = S.ThreadingHTTPServer(("127.0.0.1", 0), S.Painel)
        self.srv.daemon_threads = True
        self.porta = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        self.config()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        super().tearDown()

    def pede(self, metodo, caminho, corpo=None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.porta}{caminho}", data=json.dumps(corpo).encode() if corpo is not None else None,
                                     method=metodo, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            return json.loads(e.read())

    def test_a_escolha_no_diario(self):
        """1.117.0: a escolha gravada pelo servidor entra no diário: a página que grava com a revisão de antes (e sem ela,
        como a página velha) não dá conflito e não perde a escolha."""
        S = self.S
        rev = S.ler_config()["rev"]
        self.pede("PUT", "/api/integracoes", {"sentido": "desligado"})
        cfg = dict(S.ler_config(), rev=rev, lista=[{"produto": "Café Vale 500 g"}])
        cfg.pop("sentido")
        j = self.pede("PUT", "/api/config", cfg)
        self.assertTrue(j.get("ok"), j)
        self.assertEqual((S.ler_config()["sentido"], S.ler_config()["lista"]), ("desligado", [{"produto": "Café Vale 500 g"}]))

    def test_a_chave_pela_tela(self):
        """1.121.0 (o dono: "pode tirar fora, ou usa do correria ou não usa"): só Pelo CorrerIA ou Desligado; sem as rotas
        da chave própria."""
        S = self.S
        j = self.pede("GET", "/api/integracoes")
        self.assertNotIn("gemini", j, "sem a chave própria na tela")
        self.assertEqual((j["sentido"]["escolha"], j["sentido"]["modo"], j["sentido"]["correria"]["ok"]), ("", "", False))
        j = self.pede("PUT", "/api/integracoes", {"gemini": {"key": "AIza teste 9876"}, "sentido": "chave"})
        self.assertNotIn("gemini", S.segredos(), "a chave não é mais guardada")
        self.assertNotIn("gemini", j)
        self.assertNotEqual(S.ler_config().get("sentido"), "chave", "a chave própria não é uma escolha")
        self.assertEqual(self.pede("POST", "/api/integracoes/testar", {"servico": "sentido"})["msg"], "Ligue o Usar com o CorrerIA, aqui em Integrações.")
        j = self.pede("PUT", "/api/integracoes", {"sentido": "desligado"})
        self.assertEqual((j["sentido"]["escolha"], S.ler_config()["sentido"]), ("desligado", "desligado"))
        self.assertEqual(self.pede("PUT", "/api/integracoes", {"sentido": "outra"})["sentido"]["escolha"], "desligado", "valor fora da lista: nada muda")
        self.assertEqual(self.pede("PUT", "/api/integracoes", {"sentido": "correria"})["sentido"]["escolha"], "correria")

    def test_o_teste_pelo_correria(self):
        S = self.S
        self.lojas.rotas["/api/central/embeddings"] = lambda p: {"modelo": "gemini-embedding-001", "dim": 3, "vetores": [[1, 0, 0]]}
        self.config(correria=True)
        os.makedirs(os.path.dirname(S.CENTRAL_ARQ), exist_ok=True)
        with open(S.CENTRAL_ARQ, "w", encoding="utf-8") as f:
            json.dump({"versao": 1, "url": self.lojas.base, "embeddings": {"modelo": "gemini-embedding-001", "dim": 768, "rota": "/api/central/embeddings"}}, f)
        self.assertEqual(self.pede("POST", "/api/integracoes/testar", {"servico": "sentido"}), {"ok": True, "msg": "Pronto para comparar."})
        for codigo, corpo, msg in ((503, {"erro": "O CorrerIA ainda não tem a chave do Gemini."}, S.LIGAR_NO_CORRERIA), (403, {}, S.LIGAR_NO_CORRERIA),
                                   (401, {}, "O CorrerIA não reconheceu o EconomIA. Desligue e ligue de novo o Usar com o CorrerIA, aqui em Integrações."),
                                   (429, {"espera": 45}, "O limite do dia no CorrerIA acabou. Tente de novo em 45 s."),
                                   (429, {}, "O limite do dia no CorrerIA acabou. Tente de novo em 30 s."),
                                   (500, {}, "O Gemini pelo CorrerIA não respondeu. Tente de novo.")):
            self.lojas.rotas["/api/central/embeddings"] = lambda p, c=codigo, b=corpo: (c, b)
            self.assertEqual(self.pede("POST", "/api/integracoes/testar", {"servico": "sentido"}), {"ok": False, "msg": msg}, codigo)
        j = self.pede("POST", "/api/integracoes/testar", {"servico": "gemini"})
        self.assertNotEqual(j.get("msg"), "Pronto para comparar.", "1.121.0: o teste da chave própria saiu")


class Caminhos(Cenario):
    """1.120.0: o sentido também nos preços das lojas (_casa_busca), nas ferramentas ofertas e preco e no histórico do
    Esse preço está bom?; com ele desligado, as letras e nenhum pedido."""

    def vet(self, textos):
        return {self.S.sentido.texto_limpo(t): self.S.sentido.unitario(vetor(t)) for t in textos}

    def res(self, *nomes):
        return [{"nome": n, "busca_em": n} for n in nomes]

    def test_os_precos_das_lojas(self):
        S = self.S
        res = self.res("Batata palha Bemtal 1 kg", "Batata inglesa Corvelo 1 kg")
        self.assertEqual([c["nome"] for c in S._casa_busca("Batata", res)], [c["nome"] for c in res], "sem o sentido: as letras")
        self.assertEqual([c["nome"] for c in S._casa_busca("Batata", res, self.vet, ["Batata", "Arroz"], segunda=True)],
                         ["Batata inglesa Corvelo 1 kg"], "o sentido tira a armadilha")
        self.assertEqual(S._casa_busca("Batata", [], self.vet), [])
        # o que o sentido não decide fica como as letras disseram, o «parecido» também
        self.assertEqual(S._pelo_sentido("Leite integral", ["Leite integral Bemtal 1 L"], ["parecido"], lambda t: None, []), ["parecido"])

        def meio(textos):
            v = self.vet(textos)
            v[S.sentido.texto_limpo("Leite integral Bemtal 1 L")] = S.sentido.unitario([1.0, 0.4] + [0.0] * 9 + [0.5])
            return v
        self.assertEqual(S._pelo_sentido("Leite integral", ["Leite integral Bemtal 1 L"], ["parecido"], meio, []), ["parecido"])

    def ofertas_e_historico(self):
        self.ofertas({"gerado_em": "2026-12-01T10:00:00", "categorias": [{"id": "mercados", "nome": "Mercados", "singular": "Mercado",
                      "redes": [{"id": "m-sol", "nome": "Mercado Solaris"}], "lojas": [{"rede": "m-sol", "distancia_km": 1}],
                      "ofertas": [{"rede": "m-sol", "produto": "Batata palha Bemtal 1 kg", "preco_oferta": 9.9, "preco_normal": 12.9},
                                  {"rede": "m-sol", "produto": "Batata inglesa Corvelo 1 kg", "preco_oferta": 5.9, "preco_normal": 7.9}],
                      "cupons": []}]})
        hoje = self.S.hoje_br()
        self.S.gravar_json(self.S.PRECOS_DIA, {"batata": {"nome": "Batata", "dias": {hoje: [6.5]}}})

    def test_as_ferramentas_e_o_historico(self):
        S, pedidos = self.S, []
        correria_falso(self.lojas, pedidos)
        self.ofertas_e_historico()
        self.config(sentido="desligado", lista=[{"produto": "Batata"}])
        self.assertIsNone(S._sentido_de(S.ler_config()))
        self.assertIn("Batata palha", S.usar_ferramenta("ofertas", {"busca": "batata"}, "CorrerIA"), "desligado: as letras")
        self.assertIn("Batata palha", S.usar_ferramenta("preco", {"produto": "batata"}, "CorrerIA"))
        self.assertEqual(S._hist_do_produto("Batata palha Bemtal 1 kg"), [6.5], "pelas letras, a batata da lista é a palha")
        self.assertEqual(pedidos, [], "desligado: nenhum pedido")
        self.config(correria=True, lista=[{"produto": "Batata"}])
        central(S, self.lojas.base)
        r = S.usar_ferramenta("ofertas", {"busca": "batata"}, "CorrerIA")
        self.assertIn("Batata inglesa", r)
        self.assertNotIn("Batata palha", r, "o sentido tira a armadilha")
        r = S.usar_ferramenta("preco", {"produto": "batata"}, "CorrerIA")
        self.assertIn("Batata inglesa", r)
        self.assertNotIn("Batata palha", r)
        self.assertEqual(S._hist_do_produto("Batata palha Bemtal 1 kg", S._sentido_de(S.ler_config())), [])
        self.assertEqual(S._hist_do_produto("Batata inglesa Corvelo 1 kg", S._sentido_de(S.ler_config())), [6.5])
        self.assertEqual(len(pedidos), 1, "um pedido só: o resto do cache")
