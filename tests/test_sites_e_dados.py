"""Preços sem IA nas páginas das lojas (schema.org, meta tags, dados embutidos, texto), busca do site com robots.txt,
Shopee Afiliados (assinatura), versões da configuração, uso da IA, exportar e categoria das lojas."""
import hashlib
import http.server
import io
import json
import os
import threading
import time
import unittest
import unittest.mock
import urllib.error
import urllib.parse
import urllib.request
import zipfile

from apoio import LojasFalsas, limpa, servidor

LD = """<html><head><script type="application/ld+json">{"@context":"https://schema.org","@graph":[
 {"@type":"Product","name":"Detergente Ypê Neutro 500ml","offers":{"@type":"Offer","price":"2.39","availability":"https://schema.org/InStock"}},
 {"@type":"Product","name":"Detergente Limpol 500ml","offers":{"@type":"Offer","price":"2.19","availability":"https://schema.org/InStock"}},
 {"@type":"Product","name":"Detergente Esgotado 500ml","offers":{"@type":"Offer","price":"1.99","availability":"https://schema.org/OutOfStock"}}]}
</script></head><body></body></html>"""

TEXTO = """<div class="card"><h3>Ração Golden Gatos Castrados 1kg</h3><s>R$ 39,90</s><span>R$ 34,90</span></div>
<div class="card"><h3>Areia Higiênica Pipicat 4kg</h3><span>R$ 21,50</span><small>3x de R$ 7,17</small></div>
<p>Frete grátis acima de R$ 99,00</p>"""


class Base(unittest.TestCase):
    def setUp(self):
        self.lojas = LojasFalsas().__enter__()
        self.S, self.pasta, self.log = servidor(self.lojas.env())

    def tearDown(self):
        self.lojas.__exit__()
        limpa(self.pasta)


class PaginasDaLoja(Base):
    def test_schema_org_em_grafo_sem_esgotado(self):
        ofs = self.S.ofertas_da_pagina(LD)
        self.assertEqual([(o["produto"], o["preco"]) for o in ofs], [("Detergente Ypê Neutro 500ml", 2.39), ("Detergente Limpol 500ml", 2.19)])

    def test_cartoes_de_texto_com_preco_riscado_e_sem_parcela(self):
        ofs = {o["produto"]: o for o in self.S.ofertas_da_pagina(TEXTO)}
        self.assertEqual(ofs["Ração Golden Gatos Castrados 1kg"]["preco"], 34.90)
        self.assertEqual(ofs["Ração Golden Gatos Castrados 1kg"]["preco_normal"], 39.90)
        self.assertEqual(ofs["Areia Higiênica Pipicat 4kg"]["preco"], 21.50, "a parcela 3x de R$ 7,17 não é o preço")
        self.assertFalse(any("Frete" in n for n in ofs))

    def test_pagina_de_produto_por_meta_tags(self):
        h = ('<meta property="og:title" content="Fralda Pampers Confort Sec G 46un">'
             '<meta content="89.90" property="product:price:amount"><meta property="product:sale_price:amount" content="79,90">'
             '<meta property="product:availability" content="in stock">')
        r = self.S.preco_da_pagina(h)
        self.assertEqual((r["nome"], r["preco"]), ("Fralda Pampers Confort Sec G 46un", 79.90), "vale o menor entre preço e promoção")

    def test_busca_do_site_respeita_robots_e_tenta_o_nucleo(self):
        S = self.S
        origem = self.lojas.base + "/loja"
        self.lojas.paginas["/loja/busca"] = (200, LD, "text/html")
        info = {"regras": S.robots_regras("User-agent: *\nDisallow: /busca\n"), "busca": "/busca?q={}"}
        self.assertEqual(S.busca_do_site(origem, info, "Detergente"), [], "o robots.txt proíbe a busca")
        self.assertFalse(self.lojas.pedidos_de("/loja/busca"))
        info = {"regras": [], "busca": "/busca?q={}"}
        ofs = S.busca_do_site(origem, info, "Detergente Ypê")
        self.assertEqual([o["produto"] for o in ofs], ["Detergente Ypê Neutro 500ml"])

    def test_sem_busca_que_funcione_espera_uma_semana(self):
        S = self.S
        origem = self.lojas.base + "/vazia"
        info = {"regras": []}
        self.assertEqual(S.busca_do_site(origem, info, "Leite"), [])
        self.assertIn("sem_busca", info)
        n = len(self.lojas.pedidos)
        self.assertEqual(S.busca_do_site(origem, info, "Leite"), [])
        self.assertEqual(len(self.lojas.pedidos), n, "não tenta de novo antes de uma semana")
        S.busca_do_site(origem, info, "Leite", forcar=True)
        self.assertGreater(len(self.lojas.pedidos), n)

    def test_procura_catalogo_pelo_endereco(self):
        S = self.S
        urls = ["https://loja.com/detergente-ype-neutro-500ml/p", "https://loja.com/detergente-limpol-500ml/p",
                "https://loja.com/amaciante-comfort-1l/p", "https://loja.com/detergente-ype-neutro-5l/p"]
        r = S.procura_catalogo(urls, "Detergente Ypê")
        self.assertEqual(r, ["https://loja.com/detergente-ype-neutro-5l/p", "https://loja.com/detergente-ype-neutro-500ml/p"],
                         "do endereço mais curto para o mais longo")
        self.assertEqual(S.procura_catalogo(urls, "Amaciante ou detergente Limpol"),
                         ["https://loja.com/amaciante-comfort-1l/p", "https://loja.com/detergente-limpol-500ml/p"])


class Shopee(Base):
    def test_assinatura_e_erros(self):
        S = self.S
        with self.assertRaises(S.ErroShopee):
            S.shopee_consulta("{x}")
        seg = S.segredos()
        seg["shopee"] = {"app_id": "18300000001", "secret": "segredo"}
        S.grava_segredos(seg)
        S.SHOPEE_API = self.lojas.base + "/shopee"
        self.lojas.paginas["/shopee"] = (200, "{}", "application/json")

        capturado = {}

        def post(h, corpo):
            capturado["auth"], capturado["corpo"] = h.headers.get("Authorization"), corpo
            h._out({"data": {"productOfferV2": {"nodes": [{"productName": "Ração Golden 10kg", "priceMin": "129.9"}]}}})
        self.lojas._post = post
        nodes = S.shopee_produtos("Ração Golden")
        self.assertEqual(nodes[0]["productName"], "Ração Golden 10kg")
        cred = dict(x.split("=", 1) for x in capturado["auth"].replace("SHA256 ", "").split(", "))
        esperado = hashlib.sha256((cred["Credential"] + cred["Timestamp"] + capturado["corpo"] + "segredo").encode()).hexdigest()
        self.assertEqual(cred["Signature"], esperado, "SHA256(app_id + timestamp + corpo + senha)")
        self.assertLess(abs(int(cred["Timestamp"]) - time.time()), 60)


class Versoes(Base):
    def test_guarda_lista_e_restaura(self):
        S = self.S
        S.gravar_config({"cep": "1", "lista": [{"produto": "A"}]})
        n1 = S.guardar_versao("auto", forcar=True)
        self.assertIsNone(S.guardar_versao("auto"), "menos de 10 minutos depois: não guarda de novo")
        S.gravar_config({"cep": "2", "lista": []})
        v = S.listar_versoes()
        self.assertEqual(v[0]["nome"], n1)
        self.assertEqual((v[0]["itens"], v[0]["cep"]), (1, "1"))
        novo = S.restaurar_versao(n1)
        self.assertEqual(novo["cep"], "1")
        self.assertTrue(any(x["nome"].endswith("-restaurar.json") for x in S.listar_versoes()), "guarda a de antes de restaurar")
        with self.assertRaises(S.ErroBusca):
            S.restaurar_versao("../segredos.json")

    def test_so_as_tres_mais_recentes(self):
        S = self.S
        S.gravar_config({"cep": "1"})
        os.makedirs(S.VERSOES, exist_ok=True)
        for i in range(5):
            with open(os.path.join(S.VERSOES, f"config-2026010{i}-120000-auto.json"), "w") as f:
                f.write("{}")
        S.guardar_versao("auto", forcar=True)
        self.assertEqual(len(S.listar_versoes()), S.MAX_VERSOES)

    def test_as_automaticas_nao_tiram_as_de_antes(self):
        """A revisão completa de 9/12: ficam as 3 automáticas e as 3 de antes mais recentes, cada uma à parte."""
        S = self.S
        S.gravar_config({"cep": "1"})
        os.makedirs(S.VERSOES, exist_ok=True)
        for i, m in enumerate(("zerar", "importar", "restaurar", "limpar")):
            with open(os.path.join(S.VERSOES, f"config-2026010{i + 1}-120000-{m}.json"), "w") as f:
                f.write("{}")
        for i in range(5):
            with open(os.path.join(S.VERSOES, f"config-2026020{i + 1}-120000-auto.json"), "w") as f:
                f.write("{}")
        auto = S.guardar_versao("auto", forcar=True)
        nomes = [v["nome"] for v in S.listar_versoes()]
        self.assertEqual(sum(n.endswith("-auto.json") for n in nomes), S.MAX_VERSOES)
        self.assertEqual(len(nomes), S.MAX_VERSOES + 4, "uma automática não tira nenhuma de antes")
        self.assertIn(auto, nomes)
        antes = S.guardar_versao("importar", forcar=True)
        nomes = [v["nome"] for v in S.listar_versoes()]
        self.assertEqual(sorted(n for n in nomes if not n.endswith("-auto.json")),
                         ["config-20260103-120000-restaurar.json", "config-20260104-120000-limpar.json", antes])
        self.assertEqual(sum(n.endswith("-auto.json") for n in nomes), S.MAX_VERSOES, "a de antes não tira automática")


    def test_sem_pasta_e_nome_estranho(self):
        S = self.S
        self.assertEqual(S.listar_versoes(), [], "sem nenhuma versão guardada")
        S.gravar_config({"cep": "1", "lista": ["Café", {"produto": ""}]})
        n = S.guardar_versao("qualquer", forcar=True)
        self.assertTrue(n.endswith("-auto.json"), "motivo desconhecido vira automática")
        open(os.path.join(S.VERSOES, "anotacoes.txt"), "w").close()
        open(os.path.join(S.VERSOES, "config-x.json"), "w").close()
        self.assertEqual([(v["nome"], v["itens"], v["motivo"]) for v in S.listar_versoes()], [(n, 1, "automática")], "só os arquivos de versão")
        with self.assertRaisesRegex(S.ErroBusca, "Versão não encontrada."):
            S.restaurar_versao("config-20200101-000000-auto.json")


class Dados19(Base):
    """1.9.0: Backup na pasta share, Começar do zero e a planilha do Exportar no Importar."""

    def test_restaurar_e_tudo_ou_nada(self):
        """A revisão completa de 9/12: um arquivo que falha no meio do restaurar, ou o config.json que não grava, e os que
        já tinham mudado voltam como estavam."""
        S = self.S
        S.gravar_config({"cep": "1", "lista": [{"produto": "Café"}]})
        S.gravar_json(S.OFERTAS, {"gerado_em": "no backup", "categorias": []})
        nome = S.criar_backup()
        for arq in ("comparacoes.json", "precos_dia.json", "pagos.json"):
            S.gravar_json(os.path.join(S.DATA, arq), {"depois": arq})
        S.gravar_json(S.OFERTAS, {"gerado_em": "hoje", "categorias": []})
        S.gravar_config(dict(S.ler_config(), cep="2"))

        def estado():
            return {a: S.ler_json(os.path.join(S.DATA, a)) for a in S.DADOS_COPIA}
        antes = estado()
        real = os.remove

        def falha(p, *a, **k):
            if str(p).endswith("pagos.json"):
                raise OSError("sem permissão")
            return real(p, *a, **k)
        with unittest.mock.patch.object(S.os, "remove", side_effect=falha):
            with self.assertRaisesRegex(S.ErroBusca, "^Não consegui restaurar. Veja se há espaço livre no Home Assistant e tente de novo.$"):
                S.restaurar_backup(nome)
        self.assertEqual(estado(), antes, "o pagos.json não saiu: o ofertas.json e os outros voltam como estavam")
        with unittest.mock.patch.object(S, "gravar_config", side_effect=OSError("disco cheio")):
            with self.assertRaisesRegex(S.ErroBusca, "^Não consegui restaurar. Veja se há espaço livre no Home Assistant e tente de novo.$"):
                S.restaurar_backup(nome)
        self.assertEqual(estado(), antes, "o config.json não gravou: os dados também não mudam")
        self.assertEqual(S.ler_config()["cep"], "2")
        S._desfazer_dados({"pasta-que-nao-existe/a.json": b"{}"})
        self.assertTrue(any("não deu para voltar" in m for m in self.log), "o que não volta fica no registro")
        S.restaurar_backup(nome)
        self.assertEqual(S.ler_json(S.OFERTAS)["gerado_em"], "no backup")
        self.assertEqual(S.ler_config()["cep"], "1")

    def test_backup_lista_restaura_e_guarda_os_dez_mais_recentes(self):
        S = self.S
        S.gravar_config({"cep": "1", "lista": [{"produto": "Café"}], "usar_ia": False})
        S.gravar_json(S.OFERTAS, {"gerado_em": "x", "categorias": []})
        open(os.path.join(S.DATA, "segredos.json"), "w").write('{"google": {"key": "segredo"}}')
        self.assertTrue(S.share_ok())
        nome = S.criar_backup()
        b = S.listar_backups()
        self.assertEqual(b[0]["nome"], nome)
        self.assertGreater(b[0]["tamanho"], 0)
        with zipfile.ZipFile(os.path.join(S.SHARE, nome)) as z:
            self.assertEqual(sorted(z.namelist()), ["config.json", "ofertas.json"], "sem as chaves das integrações")
        S.gravar_config({"cep": "2", "lista": []})
        os.remove(S.OFERTAS)
        novo = S.restaurar_backup(nome)
        self.assertEqual((novo["cep"], novo["lista"][0]["produto"]), ("1", "Café"))
        self.assertTrue(os.path.exists(S.OFERTAS), "o resultado da busca volta junto")
        self.assertTrue(any(v["nome"].endswith("-restaurar.json") for v in S.listar_versoes()), "antes, uma versão do que existia")
        for i in range(12):
            open(os.path.join(S.SHARE, f"economia-202601{i % 9 + 1:02d}-1200{i:02d}.zip"), "w").close()
        open(os.path.join(S.SHARE, "economia-20261399-000000.zip"), "w").close()  # uma data que não existe: fica de fora
        S.criar_backup()
        self.assertEqual(len(S.listar_backups()), S.MAX_BACKUPS)
        with self.assertRaisesRegex(S.ErroBusca, "Backup não encontrado."):
            S.restaurar_backup("../config.json")
        open(os.path.join(S.SHARE, "economia-20200101-000000.zip"), "w").write("não é zip")
        with self.assertRaisesRegex(S.ErroBusca, "^Este arquivo não é um backup do EconomIA. Escolha outro backup.$"):
            S.restaurar_backup("economia-20200101-000000.zip")

    def test_um_backup_que_cresce_demais_ao_abrir_nao_entra(self):
        S = self.S
        S.gravar_config({"cep": "2", "lista": []})
        nome = "economia-20260101-000000.zip"
        self.assertTrue(S.share_ok())  # cria a pasta
        with zipfile.ZipFile(os.path.join(S.SHARE, nome), "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("config.json", '{"cep": "1", "lista": []}')
            z.writestr("ofertas.json", "{}" + " " * (3 * 1048576))
        self.assertLess(os.path.getsize(os.path.join(S.SHARE, nome)), 8000)
        with unittest.mock.patch.object(S, "MAX_BACKUP", 2 * 1048576), self.assertRaisesRegex(S.ErroBusca, "^O backup passa de 2 MB depois de aberto, o máximo para restaurar. Escolha outro backup.$"):
            S.restaurar_backup(nome)
        self.assertEqual(S.ler_config()["cep"], "2", "nada mudou")
        S.restaurar_backup(nome)  # dentro do limite, entra
        self.assertEqual(S.ler_config()["cep"], "1")

    def test_sem_pasta_share(self):
        S = self.S
        S.SHARE = os.path.join(S.DATA, "arquivo")
        open(S.SHARE, "w").close()  # um arquivo no lugar da pasta: não dá para gravar
        self.assertFalse(S.share_ok())
        self.assertEqual(S.listar_backups(), [])
        with self.assertRaisesRegex(S.ErroBusca, "^O app não consegue gravar na pasta do Home Assistant onde ficam os backups. Confira se há espaço livre"):
            S.criar_backup()

    def test_zerar_deixa_so_os_ajustes(self):
        S = self.S
        S.gravar_config({"cep": "1", "lista": [{"produto": "Café"}], "historico": [{"produto": "Pão"}], "perfil": {"adultos": 3},
                         "usar_ia": False, "sensores": True, "cor": "azul", "cor_dia": False, "opcoes": {"folhetos": False},
                         "reposicao": [{"id": "aaaa1", "nome": "Filtro de água", "cada": 6, "unidade": "mes", "desde": "2026-11-04"}], "repor": {"cronologia": True}})
        S.gravar_json(S.OFERTAS, {"categorias": []})
        novo = S.zerar()
        self.assertEqual({k for k in novo if k not in ("rev", "atualizado_em")}, {"usar_ia", "sensores", "cor", "cor_dia", "opcoes", "repor"},
                         "1.46.1: a Reposição sai com a lista; as chaves de Opções › Reposição ficam, como as outras opções")
        self.assertFalse(os.path.exists(S.OFERTAS))
        v = S.listar_versoes()
        self.assertEqual((v[0]["motivo"], v[0]["itens"]), ("antes de começar do zero", 1), "uma versão antes, que traz tudo de volta")

    def test_a_versao_antes_do_zero_traz_de_volta_tudo_o_que_ele_apaga(self):
        """A revisão (PADROES.md: a cópia antes de começar do zero leva tudo o que o app apaga, e restaurar traz de volta): o
        resultado da busca, as comparações, o histórico de preços e o «Você pagou» vão na versão e voltam com ela."""
        S = self.S
        S.gravar_config({"cep": "1", "lista": [{"produto": "Café"}]})
        dados = {"ofertas.json": {"gerado_em": "ontem", "categorias": []}, "comparacoes.json": {"c1": {"ok": True}},
                 "precos_dia.json": {"cafe": {"nome": "Café", "dias": {"2026-11-01": [19.9, "Giassi"]}}},
                 "pagos.json": {"cafe": [["2026-11-01", 18.5, "Giassi"]]}}
        for arq, d in dados.items():  # o ofertas.json primeiro: ele anota o histórico de preços, que vem depois
            S.gravar_json(os.path.join(S.DATA, arq), d)
        S.guardar_versao("auto", forcar=True)
        auto = S.listar_versoes()[0]["nome"]
        self.assertNotIn("_dados", S.ler_json(os.path.join(S.VERSOES, auto)), "a automática continua só com a configuração")
        S.zerar()
        self.assertEqual([a for a in dados if os.path.exists(os.path.join(S.DATA, a))], [])
        antes_zero = S.listar_versoes()[0]
        self.assertEqual((antes_zero["motivo"], antes_zero["itens"]), ("antes de começar do zero", 1))
        novo = S.restaurar_versao(antes_zero["nome"])
        self.assertEqual(novo["lista"], [{"produto": "Café"}])
        self.assertNotIn("_dados", novo)
        self.assertNotIn("_dados", S.ler_config(), "os dados voltam para os arquivos deles, não para o config.json")
        for arq, d in dados.items():
            self.assertEqual(S.ler_json(os.path.join(S.DATA, arq)), d, arq)
        # a de antes de restaurar (feita depois do zero, sem os arquivos) volta como era: sem eles
        antes_rest = next(v["nome"] for v in S.listar_versoes() if v["nome"].endswith("-restaurar.json"))
        S.restaurar_versao(antes_rest)
        self.assertEqual([a for a in dados if os.path.exists(os.path.join(S.DATA, a))], [])
        self.assertEqual(S.ler_config().get("lista"), None)
        self.assertFalse([f for f in os.listdir(S.DATA) if f.endswith(".tmp")])
        # sem poder gravar um dos arquivos: o erro vai para a tela, em português
        S.gravar_json(S.OFERTAS, {"gerado_em": "de novo", "categorias": []})
        S.zerar()
        antes_zero = next(v["nome"] for v in S.listar_versoes() if v["nome"].endswith("-zerar.json"))
        real = os.replace

        def falha(a, b, *k):
            if str(b).endswith("ofertas.json"):
                raise OSError("disco cheio")
            return real(a, b, *k)
        with unittest.mock.patch.object(S.os, "replace", side_effect=falha):
            with self.assertRaisesRegex(S.ErroBusca, "^Não consegui restaurar. Veja se há espaço livre no Home Assistant e tente de novo.$"):
                S.restaurar_versao(antes_zero)

    def test_restaurar_backup_grava_cada_arquivo_inteiro_e_tira_o_que_ele_nao_tem(self):
        """A revisão: o restaurar do backup grava como o resto do app (num arquivo à parte e troca), e o que o backup não
        tem (o histórico de preços de depois dele) sai; a versão de antes de restaurar guarda tudo."""
        S = self.S
        S.gravar_config({"cep": "1", "lista": [{"produto": "Café"}]})
        S.gravar_json(S.OFERTAS, {"gerado_em": "no backup", "categorias": []})
        nome = S.criar_backup()
        for arq in ("comparacoes.json", "precos_dia.json", "pagos.json"):
            S.gravar_json(os.path.join(S.DATA, arq), {"depois": True})
        S.gravar_json(S.OFERTAS, {"gerado_em": "hoje", "categorias": []})
        real = os.replace

        def falha(a, b, *k):
            if str(b).endswith("ofertas.json"):
                raise OSError("disco cheio")
            return real(a, b, *k)
        with unittest.mock.patch.object(S.os, "replace", side_effect=falha):
            with self.assertRaisesRegex(S.ErroBusca, "^Não consegui restaurar. Veja se há espaço livre no Home Assistant e tente de novo.$"):
                S.restaurar_backup(nome)
        self.assertEqual(S.ler_json(S.OFERTAS)["gerado_em"], "hoje", "o arquivo de antes fica inteiro")
        self.assertFalse([f for f in os.listdir(S.DATA) if f.endswith(".tmp")], "o arquivo à parte não fica")
        S.restaurar_backup(nome)
        self.assertEqual(S.ler_json(S.OFERTAS)["gerado_em"], "no backup")
        self.assertEqual([a for a in ("comparacoes.json", "precos_dia.json", "pagos.json") if os.path.exists(os.path.join(S.DATA, a))], [],
                         "o que o backup não tem sai")
        antes = next(v["nome"] for v in S.listar_versoes() if v["nome"].endswith("-restaurar.json"))
        S.restaurar_versao(antes)
        self.assertEqual(S.ler_json(S.PAGOS), {"depois": True}, "a versão de antes de restaurar traz de volta")

    def test_cor_da_casa_so_mexe_na_cor(self):
        S = self.S
        S.gravar_config({"cep": "1", "lista": [{"produto": "Café"}]})
        rev = S.gravar_cor("magenta", False)
        c = S.ler_config()
        self.assertEqual((c["cor"], c["cor_dia"], c["rev"], c["cep"]), ("rosa", False, rev, "1"), "Magenta de antes é Rosa; o resto fica")
        S.gravar_cor("nada", True)
        self.assertEqual((S.ler_config()["cor"], S.ler_config()["cor_dia"]), ("rosa", True), "uma cor fora da paleta não muda a cor")
        S.gravar_cor(None, None)
        self.assertNotIn("cor", S.ler_config())

    def test_planilha_do_exportar_volta_no_importar(self):
        S = self.S
        S.gravar_config({"lista": [{"produto": "Leite integral", "compras": ["2026-10-01", "2026-10-11"], "qtd": 6}, {"produto": "Café & Cia", "qtd": "x"},
                                   {"produto": "ab"}, {"produto": "Arroz", "qtd": 500}]})
        corpo, _ = S.exportar("xlsx")
        d = S.ler_planilha(corpo)
        self.assertEqual(d["lista"], [{"produto": "Leite integral", "compras": ["2026-10-01", "2026-10-11"], "qtd": 6}, {"produto": "Café & Cia", "compras": []},
                                      {"produto": "Arroz", "compras": []}], "1.14.0: a quantidade vai e volta (fora de 1 a 99, vale 1)")
        self.assertEqual([i["quantidade"] for i in json.loads(S.exportar("json")[0])["lista"]], [6, 1, 1, 1])
        with self.assertRaisesRegex(S.ErroBusca, "^O arquivo está danificado. Exporte de novo e tente outra vez.$"):
            S.ler_planilha(b"isto nao e um zip")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:  # 1.121.0: um .zip que não é a planilha
            z.writestr("leia.txt", "oi")
        with self.assertRaisesRegex(S.ErroBusca, "^Este arquivo não é do EconomIA. Escolha o .json ou a planilha de um Exportar.$"):
            S.ler_planilha(buf.getvalue())
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:  # outra planilha (texto compartilhado), sem a coluna Produto
            z.writestr("xl/worksheets/sheet1.xml", '<worksheet><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c></row></sheetData></worksheet>')
            z.writestr("xl/sharedStrings.xml", "<sst><si><t>Nome</t></si></sst>")
        with self.assertRaisesRegex(S.ErroBusca, "^A planilha não tem a coluna Produto. Use a planilha do Exportar como veio.$"):
            S.ler_planilha(buf.getvalue())
        # 1.153.1: a planilha de poucos KB que cresce demais ao abrir não é lida
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("xl/worksheets/sheet1.xml", "<worksheet>" + " " * (3 * 1048576) + "</worksheet>")
        self.assertLess(len(buf.getvalue()), 8000)
        with unittest.mock.patch.object(S, "MAX_ABERTO", 2 * 1048576), self.assertRaisesRegex(S.ErroBusca, "^O arquivo passa de 2 MB depois de aberto, o máximo para importar.$"):
            S.ler_planilha(buf.getvalue())
        # e a que se estragou no meio diz isso, em vez de um erro sem explicação
        with zipfile.ZipFile(io.BytesIO(corpo)) as z:
            quando = z.getinfo("xl/worksheets/sheet1.xml").header_offset + 60
        with self.assertRaisesRegex(S.ErroBusca, "^O arquivo está danificado. Exporte de novo e tente outra vez.$"):
            S.ler_planilha(corpo[:quando] + b"\xff" * 40 + corpo[quando + 40:])


class UsoDaIA(Base):
    def test_conta_chamadas_tokens_e_erros(self):
        S = self.S
        S.registra_uso("buscar ofertas", "ai_task.claude", 4000, 400, 0, 12.3, "ok")
        S.registra_uso("ler encarte", None, 400, 0, 2, 3, "erro")
        S.registra_uso("buscar ofertas", "ai_task.claude", 0, 0, 0, 1, "cota")
        r = S.uso_resumo()
        h = r["hoje"]
        self.assertEqual((h["chamadas"], h["erros"], h["cota"], h["imagens"]), (3, 1, 1, 2))
        self.assertEqual(h["tokens"], 1100 + 100)
        self.assertEqual(h["ias"]["padrão do Home Assistant"], 1)
        self.assertEqual(len(r["dias"]), 7)
        self.assertEqual(r["ultimas"][0]["resultado"], "cota")


class Exportar(Base):
    def prepara(self):
        S = self.S
        S.gravar_config({"cep": "01001000", "raio_km": 5, "categorias": ["mercados"], "lista": [
            {"produto": "Leite integral", "compras": ["2026-10-01", "2026-10-11"]}, {"produto": "Café"}]})
        S.gravar_json(S.OFERTAS, {"gerado_em": "2026-11-02T10:00:00", "categorias": [
            {"id": "mercados", "nome": "Mercados", "singular": "Mercado", "redes": [{"id": "merc-giassi", "nome": "Giassi"}, {"id": "merc-fort", "nome": "Fort"}],
             "lojas": [{"rede": "merc-giassi", "distancia_km": 1.0}, {"rede": "merc-fort", "distancia_km": 2.0}]}],
            "lista": [{"produto": "Leite integral", "precos": {"merc-giassi": 4.89, "merc-fort": 4.49}}]})

    def test_json(self):
        self.prepara()
        corpo, tipo = self.S.exportar("json")
        d = json.loads(corpo)
        self.assertEqual(d["app"], "EconomIA")
        leite = next(i for i in d["lista"] if i["produto"] == "Leite integral")
        self.assertEqual(leite["mais_barato"]["loja"], "Fort")
        self.assertEqual(leite["economia"], 0.4)

    def test_planilha(self):
        self.prepara()
        corpo, tipo = self.S.exportar("xlsx")
        self.assertIn("spreadsheetml", tipo)
        z = zipfile.ZipFile(io.BytesIO(corpo))
        self.assertIn("xl/worksheets/sheet1.xml", z.namelist())
        folha = z.read("xl/worksheets/sheet1.xml").decode()
        self.assertIn("Leite integral", folha)
        self.assertIn("Giassi R$ 4,89", folha)


    def test_lojas_que_nao_contam(self):
        S = self.S
        S.gravar_config({"raio_km": "perto", "categorias": ["mercados", "online"], "clubes": ["merc-fort"],
                         "lojas": {"ignorar": ["merc-ignorada"], "manter": ["merc-mantida"]},
                         "lista": [{"produto": "Leite", "compras": ["2026-10-01", "x", "2026-10-03", "2026-10-08"]}, {"produto": ""}, "Café"]})
        S.gravar_json(S.OFERTAS, {"categorias": ["x", {"id": "mercados", "singular": "Mercado", "redes": [
            {"id": "merc-perto", "nome": "Perto"}, {"id": "merc-longe", "nome": "Longe"}, {"id": "merc-ignorada", "nome": "Ignorada"},
            {"id": "merc-mantida", "nome": "Mantida"}, {"id": "merc-sem-loja", "nome": "Sem loja"}, {"id": "merc-fort", "nome": "Fort"}, "y"],
            "lojas": [{"rede": "merc-perto", "distancia_km": 1.0}, {"rede": "merc-longe", "distancia_km": 2.5}, {"rede": "merc-ignorada", "distancia_km": 1.0},
                      {"rede": "merc-mantida", "distancia_km": 9.0}, {"rede": "merc-fort", "distancia_km": 1.5}, "z"]},
            {"id": "farmacias", "redes": [{"id": "farm-x", "nome": "X"}], "lojas": [{"rede": "farm-x", "distancia_km": 1}]}],
            "lista": [{"produto": "Leite", "precos": {"merc-perto": 5.0, "merc-longe": 4.0, "merc-ignorada": 3.0, "merc-mantida": 4.5,
                                                      "merc-sem-loja": 2.0, "farm-x": 1.0, "merc-desconhecida": 1.5,
                                                      "merc-fort": {"preco": 6.0, "clube": 4.2}}}]})
        itens = json.loads(S.exportar("json")[0])["lista"]
        self.assertEqual([i["produto"] for i in itens], ["Leite", "Café"], "sem nome: fica de fora")
        leite = itens[0]
        self.assertEqual([(p["loja"], p["preco"]) for p in leite["precos"]], [("Fort", 4.2), ("Mantida", 4.5), ("Perto", 5.0)],
                         "raio inválido: 2 km; sem a longe, a ignorada, a sem loja, a de categoria desmarcada e a desconhecida; clube do sócio")
        self.assertEqual((leite["compras"], leite["compra_a_cada_dias"], leite["economia"]), (["2026-10-01", "2026-10-03", "2026-10-08"], 4, 0.8))
        self.assertEqual((itens[1]["precos"], itens[1]["mais_barato"], itens[1]["compra_a_cada_dias"]), ([], None, None))


class CategoriaDaLoja(Base):
    def test_loja_do_bairro_e_online(self):
        S = self.S
        S.gravar_json(S.OFERTAS, {"categorias": [
            {"id": "mercados", "redes": [{"id": "merc-fort", "nome": "Fort Atacadista"}, {"id": "merc-longe", "nome": "Mercado Longe"},
                                         {"id": "merc-sem", "nome": "Sem Endereço"}],
             "lojas": [{"rede": "merc-fort", "distancia_km": 4.2}, {"rede": "merc-longe", "distancia_km": 12}, {"rede": "merc-sem", "distancia_km": None}]},
            {"id": "online", "redes": [{"id": "onli-amazon", "nome": "Amazon"}], "lojas": [{"rede": "onli-amazon", "distancia_km": 1}]}]})
        perto = S.lojas_perto_cat({"raio_km": 5})
        self.assertEqual(perto, {"fort atacadista": "mercados"})
        self.assertEqual(S.categoria_da_loja("Fort Atacadista", perto), "mercados")
        self.assertEqual(S.categoria_da_loja("Fort", perto), "mercados", "pelo nome da rede")
        self.assertEqual(S.categoria_da_loja("Sem Endereço", perto), "online", "sem localização = online")
        self.assertEqual(S.categoria_da_loja("Mercado Longe", perto), "online", "fora do raio entrega")



class EnderecosDaInternet(Base):
    """A revisão completa de 9/12: o site da loja, o encarte, o sitemap e as páginas de produto só abrem na internet; cada
    redirecionamento é conferido de novo (só http e https) e a conexão vai no IP conferido."""

    def setUp(self):
        super().setUp()

        class Loja(http.server.BaseHTTPRequestHandler):
            def do_GET(h):
                if h.path.startswith("/ir?"):
                    h.send_response(302)
                    h.send_header("Location", urllib.parse.unquote(h.path[4:]))
                    h.end_headers()
                    return
                corpo = ("oi " + (h.headers.get("Host") or "")).encode()
                h.send_response(200)
                h.send_header("Content-Type", "text/plain")
                h.send_header("Content-Length", str(len(corpo)))
                h.end_headers()
                h.wfile.write(corpo)

            def log_message(h, *a):
                pass
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Loja)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.porta = self.srv.server_address[1]
        self.S.REDE_LOCAL_TESTE = False  # aqui, como na casa: a rede da casa não abre

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        super().tearDown()

    def test_so_a_internet(self):
        S = self.S
        for u in (f"http://127.0.0.1:{self.porta}/ok", "http://10.0.0.5/", "http://169.254.169.254/latest/meta-data",
                  "http://192.168.0.1/", "http://[::1]/", "https://10.0.0.5/"):
            with self.assertRaisesRegex(S.EnderecoBloqueado, "não é um endereço da internet", msg=u):
                S.baixar(u, 1000, timeout=3)
        with self.assertRaisesRegex(S.EnderecoBloqueado, "não achei o endereço"):
            S.baixar("http://nao-existe.invalid/", 1000, timeout=3)
        with self.assertRaises(S.EnderecoBloqueado):
            S.baixar("http://loja:abc/", 1000, timeout=3)
        with self.assertRaisesRegex(S.EnderecoBloqueado, "só http e https"):
            S.baixar("file:///etc/passwd", 1000)
        with self.assertRaises(S.EnderecoBloqueado):
            S.http_json("http://10.0.0.5/api/checkout/pub/regions")
        with self.assertRaises(S.EnderecoBloqueado):
            S.pagina_resp(f"http://127.0.0.1:{self.porta}/ok")

    def test_cada_redirecionamento_conferido(self):
        S = self.S
        base = f"http://127.0.0.1:{self.porta}"
        real = S.ips_conferidos

        def so_a_loja(host, porta):  # a loja de mentira vale como da internet; o resto, a conta de verdade
            return ["127.0.0.1"] if porta == self.porta else real(host, porta)
        with unittest.mock.patch.object(S, "ips_conferidos", side_effect=so_a_loja):
            self.assertEqual(S.baixar(base + "/ok", 1000)[0], f"oi 127.0.0.1:{self.porta}".encode())
            self.assertEqual(S.baixar(base + "/ir?" + urllib.parse.quote(base + "/ok", safe=""), 1000)[0],
                             f"oi 127.0.0.1:{self.porta}".encode(), "um redirecionamento para a internet abre")
            for para in ("http://10.1.2.3/painel", "http://192.168.1.1/", "ftp://10.0.0.1/x"):
                with self.assertRaises(S.EnderecoBloqueado, msg=para):
                    S.baixar(base + "/ir?" + urllib.parse.quote(para, safe=""), 1000, timeout=3)
            with self.assertRaises(urllib.error.HTTPError, msg="o urllib já recusa o file"):
                S.baixar(base + "/ir?" + urllib.parse.quote("file:///etc/passwd", safe=""), 1000, timeout=3)
            with self.assertRaises(S.EnderecoBloqueado):
                S.pagina_resp(base + "/ir?" + urllib.parse.quote("http://10.1.2.3/", safe=""))

    def test_o_ip_da_internet(self):
        """Um endereço da internet volta como está (sem perguntar ao DNS); um esquema que não é da web nem chega a ele."""
        S = self.S
        self.assertEqual(S.ips_conferidos("8.8.8.8", 443), ["8.8.8.8"])
        with self.assertRaisesRegex(S.EnderecoBloqueado, "só http e https"):
            S._ips_do_pedido(urllib.request.Request("ftp://exemplo.com/a"))

    def test_conecta_no_ip_conferido(self):
        """O nome fica no Host; a conexão vai no IP que foi conferido (o DNS não é perguntado de novo)."""
        S = self.S
        with unittest.mock.patch("urllib.request.getproxies", return_value={}):
            ab = S._abridor_internet()
        with unittest.mock.patch.object(S, "ips_conferidos", return_value=["127.0.0.1"]) as conf:
            with ab.open(urllib.request.Request(f"http://loja.invalid:{self.porta}/ok"), timeout=5) as r:
                self.assertEqual(r.read(), f"oi loja.invalid:{self.porta}".encode())
        conf.assert_called_once_with("loja.invalid", self.porta)

    def test_o_primeiro_endereco_que_nao_responde(self):
        """1.144.0: a loja que responde um IPv6 na frente, numa casa sem IPv6, abre pelo endereço seguinte; sem nenhum, é o erro de sempre."""
        S = self.S
        with unittest.mock.patch("urllib.request.getproxies", return_value={}):
            ab = S._abridor_internet()
        tentou, liga = [], S.socket.create_connection

        def so_o_v4(end, *r):
            tentou.append(end[0])
            if ":" in end[0]:
                raise OSError(101, "Network is unreachable")
            return liga(end, *r)
        dns = [(0, 0, 0, "", ("2001:4860:4860::8888", 0, 0, 0)), (0, 0, 0, "", ("8.8.8.8", 0)), (0, 0, 0, "", ("8.8.8.8", 0))]
        with unittest.mock.patch.object(S.socket, "getaddrinfo", return_value=dns):
            self.assertEqual(S.ips_conferidos("loja.invalid", 443), ["2001:4860:4860::8888", "8.8.8.8"], "os dois, sem repetir")
        with unittest.mock.patch.object(S.socket, "create_connection", side_effect=so_o_v4):
            with unittest.mock.patch.object(S, "ips_conferidos", return_value=["2001:db8::1", "127.0.0.1"]):
                with ab.open(urllib.request.Request(f"http://loja.invalid:{self.porta}/ok"), timeout=5) as r:
                    self.assertEqual(r.read(), f"oi loja.invalid:{self.porta}".encode())
            self.assertEqual(tentou, ["2001:db8::1", "127.0.0.1"])
            with unittest.mock.patch.object(S, "ips_conferidos", return_value=["2001:db8::1", "2001:db8::2"]):
                with self.assertRaisesRegex(urllib.error.URLError, "unreachable"):
                    ab.open(urllib.request.Request(f"http://loja.invalid:{self.porta}/ok"), timeout=5)


if __name__ == "__main__":
    unittest.main()
