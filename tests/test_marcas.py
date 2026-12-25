"""1.110.0: o Escolher a marca.

O dono: "quero comprar leite, mas não sei qual marca ainda, quero clicar e que ele busque os leites para vender, e traga as
marcas disponíveis, daí eu escolho qual eu gostei e ele traz de volta para a lista"; "Na verdade o Buscar item já poderia
entender e abrir para a marca ao invés de ter outro botão"; "E também que essa tela que você vai virar da marca mostre os
odiados e amados"; e, perguntado se dava para marcar ali mesmo, "Sim". O item sem marca (item_generico) abre a janela; a
busca vai na fila e guarda os produtos de cada loja com busca no site, um por linha, com o menor preço e o preço por litro;
os amados do InventarIA vêm primeiro, os odiados por último; escolher uma linha põe os preços dela com o nome do produto; o
amar e o odiar gravam no InventarIA (POST /api/integracao/gostos, 1.179.3). Produtos e marcas inventados (Vaca Feliz,
Campo Verde, Serra Azul, Doce Lar); as lojas são as falsas (apoio.LojasFalsas)."""
import json
import os
import tempfile
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from apoio import Cenario, prod, ean13
from test_api_fluxos import Servidor

EAN_VACA = ean13("789100000001")
JPEG = b"\xff\xd8\xff\xe0" + b"0" * 200

PRONTA = """# Hortifrúti
Banana prata
Banana nanica
Feijão-verde
Tomate
# Padaria
Pão francês
Pão de forma
# Frios e laticínios
Leite integral
Queijo prato
# Limpeza
Sabão em pó
# Marcas · Laticínios
Leite Vaca Feliz
Pão de forma Nuvem Branca
# Marcas · Higiene
Banana Sol Praia
"""


def com_foto(p, url):
    p["items"][0]["images"] = [{"imageUrl": url}]
    return p


class InventarioGostos:
    """O InventarIA de mentira com os gostos: o GET /api/integracao/consumiveis e o POST /api/integracao/gostos (a chave,
    o tipo, o gosto; tirar e repetir), como o 1.179.3."""

    def __init__(self):
        dono = self
        self.amados, self.odiados, self.pedidos, self.status, self.ligado = [], [], [], 200, True

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _manda(self, st, corpo):
                d = json.dumps(corpo).encode()
                self.send_response(st)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(d)))
                self.end_headers()
                self.wfile.write(d)

            def do_GET(self):
                self._manda(200, {"versao": "1.179.3", "ligado": True, "consumiveis": [], "gostos": [],
                                  "odiados": dono.odiados, "amados": dono.amados})

            def do_POST(self):
                corpo = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                dono.pedidos.append({"caminho": self.path, "corpo": corpo, "chave": self.headers.get("Authorization")})
                if self.headers.get("Authorization") != "Bearer chave-do-inventario":
                    return self._manda(401, {"error": "Chave inválida."})
                if dono.status != 200:
                    return self._manda(dono.status, {"error": "Ligue Usar consumíveis no InventarIA." if dono.status == 409 else "x"})
                mesmo = lambda o: o["nome"].lower() == corpo["nome"].lower() and o["tipo"] == corpo["tipo"]  # noqa: E731
                antes = next(({"gosto": g, **{k: o[k] for k in ("porque", "at", "by") if k in o}}
                              for g, lista in (("amei", dono.amados), ("odiei", dono.odiados)) for o in lista if mesmo(o)), {"gosto": ""})
                dono.amados[:] = [o for o in dono.amados if not mesmo(o)]
                dono.odiados[:] = [o for o in dono.odiados if not mesmo(o)]
                if corpo["gosto"]:
                    (dono.amados if corpo["gosto"] == "amei" else dono.odiados).append(
                        {"tipo": corpo["tipo"], "nome": corpo["nome"], "by": "EconomIA", **({"porque": corpo["porque"]} if corpo.get("porque") else {})})
                self._manda(200, {"nome": corpo["nome"], "tipo": corpo["tipo"], "gosto": corpo["gosto"], "antes": antes,
                                  "mudou": antes["gosto"] != corpo["gosto"], "versao": "1.179.3"})

        self.http = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def liga(self, S, url=None, chave="chave-do-inventario"):
        pasta = os.path.join(S.SHARE_CASA, "inventario")
        os.makedirs(pasta, exist_ok=True)
        with open(os.path.join(pasta, "integracao.json"), "w", encoding="utf-8") as f:
            json.dump({"url": url or f"http://127.0.0.1:{self.http.server_address[1]}", "chave": chave}, f)

    def fecha(self):
        self.http.shutdown()
        self.http.server_close()


class Base(Cenario):
    def setUp(self):
        super().setUp()
        b = self.lojas.base
        self.lojas.catalogo["giassi"] = [
            com_foto(prod("Leite Integral Vaca Feliz 1L", 4.79, "Laticínios/Leite", ean=EAN_VACA, marca="Vaca Feliz"), b + "/giassi/arquivos/ids/5501/leite.jpg"),
            prod("Leite Desnatado Campo Verde 1L", 5.29, "Laticínios/Leite", marca="Campo Verde"),
            prod("Leite Integral Serra Azul 1L", 4.49, "Laticínios/Leite", marca="Serra Azul"),
            prod("Leite Integral Serra Azul 6x1L", 25.90, "Laticínios/Leite", marca="Serra Azul", link="/leite-serra-azul-6/p", un="un"),
        ]
        self.lojas.catalogo["angeloni"] = [prod("Leite Integral Vaca Feliz 1L", 4.59, "Laticínios/Leite", ean=EAN_VACA, marca="Vaca Feliz",
                                                link="/leite-vaca-feliz-ang/p")]
        self.lojas.paginas["/giassi/arquivos/ids/5501-120-120/leite.jpg"] = (200, JPEG, "image/jpeg")
        self.config(lista=[{"produto": "Leite"}], usar_ia=False, repor={"inventario": True})
        self.addCleanup(self.S.FILA.clear)
        self.inv = InventarioGostos()
        self.inv.liga(self.S)
        self.addCleanup(self.inv.fecha)

    def busca(self, nome="Leite"):
        S = self.S
        r = S.pedir_marcas(nome)
        self.assertIn(r["estado"], ("buscando", "fila", "pronto"))
        return self.espera(lambda: (lambda m: m if m["estado"] == "pronto" else None)(S.marcas_do_item(nome)), 15)


class ItemGenerico(Cenario):
    def setUp(self):
        super().setUp()
        f = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8")
        f.write(PRONTA)
        f.close()
        self.addCleanup(os.unlink, f.name)
        self.S.ITENS_ARQ = f.name

    def test_a_regra_do_item_sem_marca(self):
        S = self.S
        S.aprende_nomes([], ["Campo Verde", "Serra", "Leite"])
        ok = {"Leite": True, "leite 1 L": True, "Feijão": True, "Sabão em pó": True, "Leite integral": True, "Pão de forma": True,
              "Leite Vaca Feliz": False,  # «vaca», «feliz»: palavras das linhas de marca da lista pronta
              "Leite Campo Verde": False,  # a marca de duas palavras que as lojas mostraram
              "Leite Serra": False,  # a marca de uma palavra (que não é de item comum)
              "Banana": False, "Tomate": False,  # a granel (Hortifrúti), mesmo com o protetor «Banana Sol Praia» nas marcas
              "Pão francês": False,  # da Padaria, sem linha de marca
              "Leite Integral Zero Lactose Extra": False, "1 kg": False}  # mais de 3 palavras; nenhuma
        self.assertEqual({n: S.item_generico(n) for n in ok}, ok)
        cfg = {"lista": [{"produto": "Leite", "ean": EAN_VACA}]}
        self.assertFalse(S.item_generico("Leite", cfg), "posto pelo código de barras: é aquele produto")
        self.assertTrue(S.item_generico("Leite", {"lista": [{"produto": "Leite"}]}))

    def test_sem_a_lista_pronta(self):
        self.S.ITENS_ARQ = os.path.join(self.pasta, "nao-existe.txt")
        self.assertTrue(self.S.item_generico("Leite"))


class Busca(Base):
    def test_as_marcas_de_cada_loja_numa_linha_com_o_menor_preco(self):
        S = self.S
        m = self.busca()
        self.assertEqual((m["item"], m["parecido"], sorted(m["lojas"]), m["gostos"]), ("Leite", False, ["Angeloni", "Giassi"], True))
        nomes = [l["nome"] for l in m["linhas"]]
        self.assertEqual(nomes[:3], ["Leite Integral Serra Azul 1L", "Leite Integral Vaca Feliz 1L", "Leite Desnatado Campo Verde 1L"],
                         "do mais barato por litro para o mais caro")
        vaca = m["linhas"][1]
        self.assertEqual((vaca["preco"], vaca["loja"], vaca["lojas"], vaca["marca"], vaca["unidade"], vaca["por_unidade"]),
                         (4.59, "Angeloni", 2, "Vaca Feliz", "L", 4.59), "o mesmo produto (o código de barras) nas duas lojas: uma linha")
        self.assertNotIn("ean", vaca)
        self.assertRegex(vaca["foto"], r"^[0-9a-f]{16}$")
        self.assertNotIn("foto", m["linhas"][0], "sem foto na loja, sem foto")
        self.assertIn("marcas de Leite: 4 produto(s) em 2 loja(s)", self.log)
        pacote = m["linhas"][3]
        self.assertEqual((pacote["nome"], "por_unidade" in pacote), ("Leite Integral Serra Azul 6x1L", False), "o pacote, sem o preço por litro, no fim")
        self.assertEqual(S.estado_busca()["tipo"], "marcas")
        # fresca: abrir de novo não busca de novo; o Buscar de novo busca
        self.assertEqual(S.pedir_marcas("Leite")["estado"], "pronto")
        self.assertFalse(S.FILA)
        S.pedir_marcas("Leite", de_novo=True)
        self.espera(lambda: S.marcas_do_item("Leite")["estado"] == "pronto", 15)

    def test_a_foto_pela_rota_daqui_so_na_memoria(self):
        S = self.S
        m = self.busca()
        fid = m["linhas"][1]["foto"]
        self.assertEqual(S.foto_marca(fid), (JPEG, "image/jpeg"))
        self.lojas.paginas.clear()
        self.assertEqual(S.foto_marca(fid), (JPEG, "image/jpeg"), "a segunda vez, da memória")
        self.assertIsNone(S.foto_marca("../../etc"), "só o id")
        self.assertIsNone(S.foto_marca("0" * 16), "só o endereço que a loja deu na busca guardada")
        self.assertFalse(any(n.endswith((".jpg", ".png", ".webp")) for _, _, fs in os.walk(self.pasta) for n in fs), "nada no disco")
        # a loja manda outra coisa no lugar da foto, ou nem responde
        S.FOTOS_MARCA.clear()
        self.lojas.paginas["/giassi/arquivos/ids/5501-120-120/leite.jpg"] = (200, b"<html>", "text/html")
        self.assertIsNone(S.foto_marca(fid))
        self.lojas.paginas.clear()
        self.assertIsNone(S.foto_marca(fid))
        S.FOTOS_MARCA_MAX = 1
        S.FOTOS_MARCA.update({"a" * 16: (b"x", "image/png")})
        self.lojas.paginas["/giassi/arquivos/ids/5501-120-120/leite.jpg"] = (200, JPEG, "image/jpeg")
        self.assertEqual(S.foto_marca(fid)[0], JPEG)
        self.assertEqual(list(S.FOTOS_MARCA), [fid], "cheia, a mais velha sai")
        # CDN VTEX mandando WebP com Content-Type image/jpeg e fallback para a URL original quando -120-120/ falha
        S.FOTOS_MARCA.clear()
        S.FOTOS_MARCA_MAX = 120
        webp = b"RIFF\x10\x00\x00\x00WEBPVP8 "
        self.lojas.paginas.clear()
        self.lojas.paginas["/giassi/arquivos/ids/5501/leite.jpg"] = (200, webp, "image/jpeg")
        self.assertEqual(S.foto_marca(fid), (webp, "image/webp"), "aceita WebP mesmo com Content-Type image/jpeg e usa fallback original")
        self.lojas.paginas["/giassi/arquivos/ids/5501-600-600/leite.jpg"] = (200, JPEG, "image/jpeg")
        self.assertEqual(S.foto_marca(fid, grande=True), (JPEG, "image/jpeg"), "grande=True pede versão 600x600")

    def test_escolher_poe_os_precos_com_o_nome_do_produto(self):
        S = self.S
        m = self.busca()
        vaca = next(l for l in m["linhas"] if "Vaca" in l["nome"])
        self.assertEqual(S.escolher_marca("Leite", vaca["chave"]), {"produto": "Leite Integral Vaca Feliz 1L", "ean": EAN_VACA})
        l = {i["produto"]: i for i in S.ler_json(S.OFERTAS)["lista"]}["Leite Integral Vaca Feliz 1L"]
        self.assertEqual(sorted(S.valor_total(v) for v in l["precos"].values()), [4.59, 4.79], "as duas lojas")
        self.assertEqual(S.casados()["leite integral vaca feliz 1l"]["eans"], [EAN_VACA])
        sem_ean = next(l for l in m["linhas"] if "Campo" in l["nome"])
        self.assertEqual(S.escolher_marca("Leite", sem_ean["chave"]), {"produto": "Leite Desnatado Campo Verde 1L"})
        with self.assertRaisesRegex(ValueError, "Buscar de novo"):
            S.escolher_marca("Leite", "nao-tem")
        with self.assertRaisesRegex(ValueError, "Buscar de novo"):
            S.escolher_marca("Café", vaca["chave"])

    def test_nada_pelo_nome_e_parecido_e_nada_de_nada(self):
        S = self.S
        S.vocab()["marcas"].add("brilhex")
        self.lojas.catalogo["giassi"].append(prod("Detergente em Pó para Lava-Louças Brilhex 1kg", 39.90, "Limpeza/Lava-Louças", marca="Brilhex"))
        m = self.busca("Sabão em pó para lava louças 1 kg")
        self.assertTrue(m["parecido"], "a loja escreve de outro jeito: parecido")
        self.assertEqual([l["nome"] for l in m["linhas"]], ["Detergente em Pó para Lava-Louças Brilhex 1kg"])
        m = self.busca("Requeijão")
        self.assertEqual((m["linhas"], m["parecido"]), ([], False), "as lojas responderam e não têm: não achei")

    def test_os_erros_ficam_na_janela(self):
        S = self.S
        self.config(lista=[], categorias=["online"])
        S.pedir_busca("marcas", "Leite")
        self.espera(lambda: S.marcas_do_item("Leite")["estado"] == "erro", 15)
        self.assertIn("Ligue as lojas com busca no site", S.marcas_do_item("Leite")["msg"])
        self.config(cep="")
        S.buscar_marcas("Leite")
        self.assertEqual(S.marcas_do_item("Leite")["msg"], "Salve o CEP em Configurações › Casa antes de buscar.")
        S.MARCAS_ERRO["leite"]["em"] -= S.ITEM_GUARDA + 1
        self.assertEqual(S.marcas_do_item("Leite")["estado"], "", "o erro velho some")
        # nenhuma loja respondeu: tente de novo (não é «não achei»)
        self.config()
        original = S.busca_vtex
        S.busca_vtex = lambda k, *a, **kw: 1 / 0
        S.buscar_marcas("Leite")
        self.assertEqual(S.marcas_do_item("Leite")["msg"], S.NAO_RESPONDERAM)
        self.assertTrue(any("marcas Giassi 'Leite': division by zero" in x for x in self.log))
        # uma loja fora: as outras seguem
        S.busca_vtex = lambda k, *a, **kw: 1 / 0 if k == "giassi" else original(k, *a, **kw)
        S.buscar_marcas("Leite")
        self.assertEqual([l["loja"] for l in S.marcas_do_item("Leite")["linhas"]], ["Angeloni"])
        # nenhuma loja atende o CEP
        S.regiao_direta = lambda k, cep: (None, None)
        S.buscar_marcas("Leite")
        self.assertIn("Nenhuma loja com busca no site atende o seu CEP", S.marcas_do_item("Leite")["msg"])
        S.regiao_direta = lambda k, cep: 1 / 0
        S.buscar_marcas("Leite")
        self.assertIn("Nenhuma loja com busca no site atende o seu CEP", S.marcas_do_item("Leite")["msg"])
        # o inesperado
        S.marcas_nas_lojas = lambda *a: 1 / 0
        S.buscar_marcas("Leite")
        self.assertEqual("A busca falhou. Tente de novo.", S.marcas_do_item("Leite")["msg"])

    def test_a_fila_e_a_guarda(self):
        S = self.S
        solta, original = threading.Event(), S.marcas_nas_lojas

        def segura(*a):
            solta.wait(10)
            return original(*a)
        S.marcas_nas_lojas = segura
        self.assertEqual(S.pedir_marcas("Leite")["estado"], "buscando")
        self.assertEqual(S.pedir_marcas("Café")["estado"], "fila", "a outra espera na fila")
        self.assertEqual(S.pedir_marcas("Café", de_novo=True)["estado"], "fila", "na fila não entra de novo")
        self.assertEqual(sum(1 for j in S.FILA if j["tipo"] == "marcas"), 1)
        solta.set()
        self.espera(lambda: S.marcas_do_item("Café")["estado"] == "pronto", 15)
        # as guardadas: só as mais recentes; a velha não é fresca
        S.MARCAS_GUARDADAS = 1
        S.guarda_marcas("Arroz", {"item": "Arroz", "em": S.agora(), "linhas": []})
        self.assertEqual(list(S._marcas_guardadas()), ["arroz"])
        S.guarda_marcas("Arroz", {"item": "Arroz", "em": "2020-01-01T00:00:00+00:00", "linhas": []})
        self.assertFalse(S.marcas_frescas("Arroz"))
        S.guarda_marcas("Arroz", {"item": "Arroz", "linhas": []})
        self.assertFalse(S.marcas_frescas("Arroz"))
        S.gravar_json(S.MARCAS, [])
        self.assertEqual(S.marcas_do_item("Arroz")["estado"], "")


class Gostos(Base):
    def test_os_amados_primeiro_e_os_odiados_por_ultimo(self):
        S = self.S
        self.inv.amados[:] = [{"tipo": "produto", "nome": "Leite Integral Vaca Feliz 1 L", "porque": "O mais cremoso"},
                              {"tipo": "produto", "nome": "Leite"}]  # o nome do item: não marca todas
        self.inv.odiados[:] = [{"tipo": "marca", "nome": "Serra Azul"}]
        S.gostos_casa(esperar=True)
        m = self.busca()
        self.assertEqual([(l["nome"], "amado" in l, "odiado" in l) for l in m["linhas"]],
                         [("Leite Integral Vaca Feliz 1L", True, False), ("Leite Desnatado Campo Verde 1L", False, False),
                          ("Leite Integral Serra Azul 1L", False, True), ("Leite Integral Serra Azul 6x1L", False, True)])
        self.assertEqual(m["linhas"][0]["amado"], {"nome": "Leite Integral Vaca Feliz 1 L", "tipo": "produto", "porque": "O mais cremoso"})
        self.assertEqual(m["linhas"][-1]["odiado"], {"nome": "Serra Azul", "tipo": "marca"})
        # a ferramenta do CorrerIA diz o mesmo
        t = S._ferr_marcas({"produto": "Leite"}, S.ler_config(), None)
        self.assertIn("1. Leite Integral Vaca Feliz 1L: R$ 4,59 no Angeloni (em 2 lojas), R$ 4,59 por litro · Vocês amam (O mais cremoso)", t)
        self.assertIn("Leite Integral Serra Azul 1L: R$ 4,49 no Giassi, R$ 4,49 por litro · Vocês não gostam", t)

    def test_marcar_grava_no_inventario_e_a_dica_usa_na_hora(self):
        S = self.S
        self.assertEqual(S.gostos_casa(esperar=True), {"amados": [], "odiados": []})
        st, r = S.marcar_gosto({"nome": "Leite Integral Vaca Feliz 1L", "tipo": "produto", "gosto": "amei", "extra": "não vai"})
        self.assertEqual((st, r["antes"], r["gostos"]["amados"]), (200, {"gosto": ""}, [{"nome": "Leite Integral Vaca Feliz 1L", "tipo": "produto"}]))
        p = self.inv.pedidos[-1]
        self.assertEqual((p["caminho"], p["chave"], p["corpo"]), ("/api/integracao/gostos", "Bearer chave-do-inventario",
                                                                 {"nome": "Leite Integral Vaca Feliz 1L", "tipo": "produto", "gosto": "amei"}),
                         "só o nome, o tipo e a marcação")
        self.assertEqual(S.gostos_casa()["amados"], [{"nome": "Leite Integral Vaca Feliz 1L", "tipo": "produto"}], "sem esperar os 60 segundos")
        # odiar o mesmo: sai dos amados; tirar: some; o Desfazer manda o de antes de volta
        st, r = S.marcar_gosto({"nome": "Leite Integral Vaca Feliz 1L", "tipo": "produto", "gosto": "odiei"})
        self.assertEqual((r["antes"]["gosto"], r["gostos"]["amados"], [o["nome"] for o in r["gostos"]["odiados"]]),
                         ("amei", [], ["Leite Integral Vaca Feliz 1L"]))
        st, r = S.marcar_gosto({"nome": "Leite Integral Vaca Feliz 1L", "tipo": "produto", "gosto": ""})
        self.assertEqual((st, r["gostos"]), (200, {"amados": [], "odiados": []}))
        st, r = S.marcar_gosto({"nome": "Leite Integral Vaca Feliz 1L", "tipo": "produto", "gosto": "odiei", "porque": "Azedou", "at": "2026-01-02", "by": "Ana"})
        self.assertEqual(self.inv.pedidos[-1]["corpo"]["porque"], "Azedou")
        self.assertEqual(S.ler_json(S.CONFIG)["lista"], [{"produto": "Leite"}], "nada gravado no EconomIA")

    def test_marcar_sem_o_inventario(self):
        S = self.S
        S.GOSTOS["dados"] = None
        bom = {"nome": "Leite Integral Vaca Feliz 1L", "tipo": "produto", "gosto": "amei"}
        self.assertEqual(S.marcar_gosto({"nome": "", "tipo": "produto", "gosto": "amei"})[0], 400)
        self.assertEqual(S.marcar_gosto({"nome": "x", "tipo": "loja", "gosto": "amei"})[0], 400)
        self.assertEqual(S.marcar_gosto({"nome": "x", "tipo": "produto", "gosto": "talvez"})[0], 400)
        self.assertEqual(S.marcar_gosto("x")[0], 400)
        self.inv.status = 409
        self.assertEqual(S.marcar_gosto(bom), (409, {"erro": "Ligue Usar consumíveis no InventarIA."}))
        self.inv.status = 500
        self.assertEqual(S.marcar_gosto(bom)[0], 502)
        self.inv.status = 404
        self.assertIn("Atualize o InventarIA", S.marcar_gosto(bom)[1]["erro"])
        self.inv.status = 200
        self.inv.liga(S, chave="errada")
        self.assertEqual(S.marcar_gosto(bom)[0], 502)
        self.inv.liga(S, url="http://127.0.0.1:9")  # fora do ar
        self.assertEqual(S.marcar_gosto(bom), (502, {"erro": "O InventarIA não respondeu. Tente de novo."}))
        self.assertIsNone(S.GOSTOS["dados"], "nada mudou aqui")
        self.config(lista=[], repor={"inventario": False})
        self.assertEqual(S.marcar_gosto(bom)[0], 409)
        self.assertFalse(S.gostos_ligados(S.ler_config()))
        # sem nada lido antes: lê do InventarIA depois de gravar
        self.config(lista=[], repor={"inventario": True})
        self.inv.liga(S)
        self.assertEqual(S.marcar_gosto(bom)[1]["gostos"]["amados"], [{"tipo": "produto", "nome": "Leite Integral Vaca Feliz 1L"}])


class Ferramenta(Base):
    def test_a_ferramenta_comeca_a_busca_e_depois_responde(self):
        S = self.S
        self.assertIn("escolher_marca", S.FERR_IMPL)
        self.assertFalse(next(f for f in S.FERRAMENTAS_CORRERIA if f["nome"] == "escolher_marca")["grava"])
        solta, original = threading.Event(), S.marcas_nas_lojas

        def segura(*a):
            solta.wait(10)
            return original(*a)
        S.marcas_nas_lojas = segura
        self.assertIn("Comecei a buscar as marcas de Leite", S._ferr_marcas({"produto": "Leite"}, S.ler_config(), None))
        self.assertIn("Estou buscando as marcas de Leite", S._ferr_marcas({"produto": "Leite"}, S.ler_config(), None))
        solta.set()
        self.espera(lambda: S.marcas_do_item("Leite")["estado"] == "pronto", 15)
        t = S._ferr_marcas({"produto": "Leite"}, S.ler_config(), None)
        self.assertTrue(t.startswith("As marcas de Leite nas lojas:\n1. Leite Integral Serra Azul 1L: R$ 4,49 no Giassi, R$ 4,49 por litro\n"), t)
        self.assertIn("4. Leite Integral Serra Azul 6x1L: R$ 25,90 no Giassi\n", t + "\n")
        S.guarda_marcas("Café", {"item": "Café", "em": S.agora(), "linhas": [], "lojas": ["Giassi"], "parecido": False})
        self.assertIn("Não achei Café nas lojas com busca no site (Giassi)", S._ferr_marcas({"produto": "Café"}, S.ler_config(), None))
        S.guarda_marcas("Chá", {"item": "Chá", "em": S.agora(), "linhas": [{"chave": "a", "nome": "Chá Mate 250 g", "marca": "Sol", "preco": 7.5,
                                                                            "loja": "Giassi", "lojas": [{}]}], "parecido": True})
        t = S._ferr_marcas({"produto": "Chá"}, S.ler_config(), None)
        self.assertIn("(parecidos: as lojas não têm com esse nome)", t)
        self.assertIn("1. Chá Mate 250 g (Sol): R$ 7,50 no Giassi", t, "a marca que não está no nome")
        self.config(cep="")
        with self.assertRaisesRegex(S.ErroFerramenta, "Falta o CEP"):
            S._ferr_marcas({"produto": "Arroz"}, S.ler_config(), None)


class MarcasPelaAPI(Servidor):
    @classmethod
    def prepara(cls):
        cls.inv = InventarioGostos()
        cls.inv.amados.append({"tipo": "marca", "nome": "Vaca Feliz"})
        cls.inv.liga(cls.S)
        cls.S.gravar_config({"cep": "01001000", "raio_km": 2, "categorias": ["mercados"], "repor": {"inventario": True}, "usar_ia": False,
                             "lista": [{"produto": "Leite"}, {"produto": "Café Pilão Tradicional 500 g"}]})
        cls.S.gravar_json(cls.S.MARCAS, {"leite": {"item": "Leite", "em": cls.S.agora(), "parecido": False, "lojas": ["Giassi"], "fotos": {},
                                               "linhas": [{"chave": "c1", "nome": "Leite Integral Vaca Feliz 1L", "marca": "Vaca Feliz", "preco": 4.79,
                                                           "loja": "Giassi", "quantidade": 1, "unidade": "L", "por_unidade": 4.79,
                                                           "lojas": [{"loja": "Giassi", "preco": 4.79, "link": "https://exemplo.com/leite/p", "cat": "mercados", "site": ""}]}]}})

    @classmethod
    def tearDownClass(cls):
        cls.inv.fecha()
        super().tearDownClass()

    def test_as_rotas(self):
        st, r = self.pede("GET", "/api/marcas?item=Leite")
        self.assertEqual((st, r["estado"], r["gostos"], r["linhas"][0]["amado"]), (200, "pronto", True, {"nome": "Vaca Feliz", "tipo": "marca"}))
        self.assertEqual(self.pede("GET", "/api/marcas")[1], {"erro": "Mande o item."})
        st, r = self.pede("POST", "/api/marcas", {"item": "Café Pilão Tradicional 500 g", "so_generico": True})
        self.assertEqual((st, r), (200, {"item": "Café Pilão Tradicional 500 g", "generico": False}), "com marca: a busca de sempre")
        st, r = self.pede("POST", "/api/marcas", {"item": "Leite", "so_generico": True})
        self.assertEqual((st, r["generico"], r["estado"]), (202, True, "pronto"), "fresca: não busca de novo")
        self.assertEqual(self.pede("POST", "/api/marcas", {"item": ""})[0], 400)
        st, r = self.pede("POST", "/api/marcas/escolher", {"item": "Leite", "chave": "c1"})
        self.assertEqual((st, r), (200, {"produto": "Leite Integral Vaca Feliz 1L", "ok": True}))
        self.assertEqual(self.pede("POST", "/api/marcas/escolher", {"item": "Leite", "chave": "x"})[0], 400)
        self.assertEqual(self.pede("GET", "/api/marcas/foto?id=abc")[0], 404)
        st, r = self.pede("POST", "/api/gostos", {"nome": "Leite Integral Vaca Feliz 1L", "tipo": "produto", "gosto": "odiei"})
        self.assertEqual((st, r["ok"], r["antes"]), (200, True, {"gosto": ""}))
        st, g = self.pede("GET", "/api/gostos")
        self.assertEqual((g["ligados"], g["odiados"]), (True, [{"tipo": "produto", "nome": "Leite Integral Vaca Feliz 1L"}]))
        self.assertEqual(self.pede("POST", "/api/gostos", {"nome": "x", "tipo": "y", "gosto": "amei"})[0], 400)

    def test_sem_cep(self):
        cfg = self.S.ler_json(self.S.CONFIG)
        self.S.gravar_json(self.S.CONFIG, dict(cfg, cep=""))
        try:
            st, r = self.pede("POST", "/api/marcas", {"item": "Arroz"})
            self.assertEqual((st, r["erro"]), (400, "Salve o CEP em Configurações › Casa antes de buscar."))
        finally:
            self.S.gravar_json(self.S.CONFIG, cfg)
