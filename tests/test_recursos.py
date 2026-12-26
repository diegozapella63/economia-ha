"""1.110.1, a revisão das configurações (o dono: «Revisar se as configurações de cada app ativam e desativam tudo
relacionado a ela em todos os apps»; «Sim, todos»): a Shopee desmarcada não consulta a API, os Folhetos nas opções do
CorrerIA, a lista de ferramentas pelas chaves, os `recursos` no correria.json e o aviso do InventarIA que não compartilha."""
import json
import os

from apoio import Cenario
from test_api_fluxos import Servidor

def ler(arq):
    with open(arq, encoding="utf-8") as f:
        return json.load(f)


SHOPEE = {"data": {"productOfferV2": {"nodes": [
    {"productName": "Leite Integral Vaca Feliz 1L", "priceMin": "5.20", "ratingStar": "4.8", "productLink": "https://shopee.com.br/leite"}]}}}


class Shopee(Cenario):
    def test_desmarcada_nao_consulta(self):
        S = self.S
        S.grava_segredos({"shopee": {"app_id": "1", "secret": "s"}})
        self.lojas.rotas["/shopee"] = lambda p: SHOPEE
        cfg = self.config(categorias=["online"], lista=[{"produto": "Leite"}], online={"marketplaces": ["mercadolivre", "amazon"]})
        self.assertEqual(S.busca_shopee(cfg, ["Leite"]), [])
        self.assertEqual(self.lojas.pedidos_de("/shopee"), [], "nenhuma consulta à Shopee")
        self.assertFalse(S.recursos(cfg)["shopee"])
        cfg = self.config(categorias=["online"], lista=[{"produto": "Leite"}], online={"marketplaces": ["shopee"]})
        self.assertEqual(len(S.busca_shopee(cfg, ["Leite"])), 1)
        self.assertTrue(self.lojas.pedidos_de("/shopee"))
        self.assertEqual(S.mkts_online(cfg), [], "marcada e pela API: a IA não procura nela")


class Opcoes(Cenario):
    def test_os_folhetos_nas_opcoes_do_correria(self):
        S = self.S
        cfg = self.config()
        self.assertIs(json.loads(S._ferr_opcoes({}, cfg, {}))["folhetos"], True)
        S._ferr_mudar_opcoes({"folhetos": False}, cfg, {})
        self.assertIs(cfg["opcoes"]["folhetos"], False)
        self.assertIs(json.loads(S._ferr_opcoes({}, cfg, {}))["folhetos"], False)
        with self.assertRaises(S.ErroFerramenta):
            S._ferr_mudar_opcoes({"folhetos": "sim"}, cfg, {})
        esquema = next(f for f in S.FERRAMENTAS_CORRERIA if f["nome"] == "mudar_opcoes")["entrada"]["properties"]
        self.assertEqual(esquema["folhetos"], {"type": "boolean"})

    def test_a_lista_de_ferramentas_pelas_chaves(self):
        S = self.S
        nomes = lambda cfg: [f["nome"] for f in S.ferramentas_ligadas(cfg)]  # noqa: E731
        todas = [f["nome"] for f in S.FERRAMENTAS_CORRERIA]
        cfg = self.config(postos=True, correria=True)  # 1.125.0: o Esse preço está bom? vai com o Usar IA
        self.assertEqual(nomes(cfg), [n for n in todas if n != "reclame_aqui"], "1.153.0: o Reclame Aqui vem com a chave do SerpApi")
        S.grava_segredos({"serpapi": {"key": "chave-inventada"}})
        self.assertEqual(nomes(cfg), todas)
        S.grava_segredos({"serpapi": {}})
        sem = nomes(self.config(postos=False, usar_ia=False))
        self.assertNotIn("combustivel", sem)
        self.assertNotIn("ler_arquivo", sem)
        self.assertNotIn("avaliar_produto", sem, "1.111.0: o Avaliar é da IA")
        self.assertNotIn("preco_bom", sem, "1.118.0: só com o Esse preço está bom? ligado (1.125.0: o Usar IA)")
        self.assertEqual(len(sem), len(todas) - 5)
        desc = next(f for f in S.ferramentas_ligadas(self.config(postos=False)) if f["nome"] == "mudar_opcoes")["descricao"]
        self.assertNotIn("economia_combustivel", desc)
        self.assertIn("economia_combustivel", next(f for f in S.FERRAMENTAS_CORRERIA if f["nome"] == "mudar_opcoes")["descricao"], "a lista fixa fica")
        self.assertIn(" e online", S.instrucoes_correria(self.config(categorias=["mercados", "online"])))
        self.assertNotIn(" e online", S.instrucoes_correria(self.config(categorias=["mercados"])))


class Rota(Servidor):
    def test_a_rota_das_ferramentas(self):
        self.config(correria=True, postos=False, usar_ia=False, categorias=["mercados"])
        with open(os.path.join(self.pasta, "share", "correria.json"), encoding="utf-8") as f:
            arq = json.load(f)
        self.assertEqual(arq["recursos"], {"online": False, "shopee": False, "postos": False, "repor": False, "folhetos": True, "ia": False, "preco_bom": False, "reclame_aqui": False})
        st, d = self.pede("GET", "/api/integracao/ferramentas", cab={"Authorization": "Bearer " + arq["chave"], "X-App": "CorrerIA"})
        self.assertEqual(st, 200)
        nomes = [f["nome"] for f in d["ferramentas"]]
        self.assertNotIn("combustivel", nomes)
        self.assertNotIn("ler_arquivo", nomes)
        self.assertNotIn(" e online", d["instrucoes"])

    def test_os_recursos_no_correria_json(self):
        S = self.S
        cfg = self.config(correria=True, postos=False, categorias=["mercados"], repor={"inventario": True})
        S.publicar_correria(cfg)
        d = ler(S.CORRERIA_ARQ)
        self.assertEqual(d["recursos"], {"online": False, "shopee": False, "postos": False, "repor": True, "folhetos": True, "ia": True, "preco_bom": True, "reclame_aqui": False})
        cfg = self.config(correria=True, postos=True, categorias=["mercados", "online"], opcoes={"folhetos": False}, usar_ia=False)
        S.correria_conferir(cfg)
        d = ler(S.CORRERIA_ARQ)
        self.assertEqual(d["recursos"], {"online": True, "shopee": False, "postos": True, "repor": False, "folhetos": False, "ia": False, "preco_bom": False, "reclame_aqui": False})
        os.remove(S.CORRERIA_ARQ)
        S.correria_conferir(cfg)
        self.assertFalse(os.path.exists(S.CORRERIA_ARQ), "nada mudou: não grava de novo")

    def test_o_inventario_que_nao_compartilha(self):
        S = self.S
        cfg = self.config(repor={"inventario": True}, lista=[{"produto": "Leite"}])
        self.assertEqual(S.marcas_do_item("Leite", cfg)["aviso_gostos"], "O InventarIA não está compartilhando: ligue em InventarIA › Opções.")
        self.assertNotIn("aviso_gostos", S.marcas_do_item("Leite", self.config(lista=[{"produto": "Leite"}])), "desligado aqui: nada a dizer")
