"""A Minha lista com a lista de tarefas do Home Assistant (todo.*): o que chega do HA (item novo, item concluído =
compra de hoje), o que vai para o HA (item novo do painel, item que está acabando), a primeira vez, opções desligadas,
o diário que junta as mudanças do HA com o painel (aplicar_diario) e o laço de cada minuto; na 1.153.0, a Reposição e o
InventarIA com o item concluído lá, e de volta com ele reaberto."""
import json
import types
import unittest.mock

from apoio import Cenario
from test_compras import InventarioFalso


class BaseSincronizar(Cenario):
    ENT = "todo.compras"

    def setUp(self):
        super().setUp()
        self.ha.lista(self.ENT, "Compras")
        self.ha.lista("todo.casa", "Afazeres da casa")
        self.pao = self.ha.item(self.ENT, "Pão francês")
        self.ha.item(self.ENT, "Leite", "completed")

    def sync(self, **kw):
        return dict({"ativo": True, "entidade": self.ENT}, **kw)

    def lista(self):
        return {i["produto"]: i for i in self.S.ler_config()["lista"]}

    def no_ha(self):
        return [(i["summary"], i["status"]) for i in self.ha.todos[self.ENT]]


class Sincronizar(BaseSincronizar):
    def test_listas_do_home_assistant(self):
        self.assertEqual(self.S.listas_ha(), [{"id": "todo.casa", "nome": "Afazeres da casa"}, {"id": "todo.compras", "nome": "Compras"}])
        self.assertEqual([i["summary"] for i in self.S.itens_ha(self.ENT)], ["Pão francês", "Leite"])
        p = self.ha.pedidos_de("/services/todo/get_items")[-1]
        self.assertEqual(p[3], {"entity_id": self.ENT, "status": ["needs_action", "completed"]})

    def test_a_versao_que_voltou_nao_tira_do_ha(self):
        """1.144.0: o config.json estragou e o app voltou à versão de antes: o que entrou depois dela e está na lista do Home
        Assistant volta para a Minha lista, em vez de sair de lá como se alguém tivesse tirado."""
        S = self.S
        self.config(sync=self.sync(), lista=[{"produto": "Arroz", "compras": []}])
        S.guardar_versao("importar", forcar=True)
        S.sincronizar_lista()
        cfg = S.ler_config()
        cfg["lista"].append({"produto": "Detergente", "compras": []})
        S.gravar_config(cfg)
        S.sincronizar_lista()
        self.assertIn(("Detergente", "needs_action"), self.no_ha())
        with open(S.CONFIG, "w", encoding="utf-8") as f:
            f.write('{"lista": [{"produto": "Arr')
        S.sincronizar_lista()
        self.assertEqual(sorted(self.lista()), ["Arroz", "Detergente", "Pão francês"])
        self.assertIn(("Detergente", "needs_action"), self.no_ha())

    def test_ida_e_volta(self):
        S, ha = self.S, self.ha
        hoje = S.hoje_br()
        d = lambda n: (S.datetime.strptime(hoje, "%Y-%m-%d") - S.timedelta(days=n)).strftime("%Y-%m-%d")  # noqa: E731
        self.config(sync=self.sync(), lista=[{"produto": "Leite", "compras": []}, {"produto": "Café", "compras": [d(20), d(10)]},
                                             {"produto": "Arroz", "compras": [d(12), d(2)]}])
        rev0 = S.ler_config()["rev"]
        S.sincronizar_lista()
        lista = self.lista()
        self.assertEqual(lista["Pão francês"], {"produto": "Pão francês", "compras": [], "origem": "ha"}, "item novo do HA entra na lista")
        self.assertEqual(lista["Leite"]["compras"], [], "o que já estava concluído na primeira vez não vira compra")
        self.assertEqual(self.no_ha(), [("Pão francês", "needs_action"), ("Leite", "completed"), ("Café", "needs_action")],
                         "o Café acaba hoje: vai para a lista do HA; o Arroz ainda tem 8 dias; os da primeira vez não são mandados")
        self.assertEqual(S.ler_config()["rev"], rev0 + 1)
        self.assertEqual([(x["tipo"], x["produto"], x["rev"]) for x in S.DIARIO], [("novo", "Pão francês", rev0 + 1)])
        self.assertEqual((S.SYNC["chegaram"], S.SYNC["enviados"], S.SYNC["erro"]), (1, 1, None))
        self.assertTrue(S.SYNC["ultima"])
        # no HA: o pão foi comprado; no painel: um item novo
        self.pao["status"] = "completed"
        cfg = S.ler_config()
        cfg["lista"].append({"produto": "Detergente", "compras": []})
        S.gravar_config(cfg)
        S.sincronizar_lista()
        self.assertEqual(self.lista()["Pão francês"]["compras"], [hoje], "concluído no HA = comprei hoje")
        self.assertEqual(S.DIARIO[-1], {"tipo": "compra", "produto": "Pão francês", "data": hoje, "rev": S.ler_config()["rev"]})
        self.assertIn(("Detergente", "needs_action"), self.no_ha(), "item novo do painel vai para o HA")
        n = len(ha.todos[self.ENT])
        S.sincronizar_lista()
        self.assertEqual(len(ha.todos[self.ENT]), n, "nada repetido na volta seguinte")
        self.assertEqual(S.SYNC["enviados"], 2)
        estado = S.ler_json(S.SYNC_FILE)
        self.assertEqual(estado["entidade"], self.ENT)
        self.assertIn("cafe", estado["acabando"])

    def test_1_152_0_o_concluido_no_ha_marca_na_lista_pronta(self):
        """O item marcado na lista do Home Assistant continuava para comprar na lista pronta dele."""
        S = self.S
        self.config(sync=self.sync(), opcoes={"listas": True}, listas=[{"id": "sem", "nome": "Semanal"}, {"id": "men", "nome": "Mensal"}],
                    lista=[{"produto": "Pão francês", "compras": [], "listas": ["sem"]}])
        S.sincronizar_lista()
        self.pao["status"] = "completed"
        S.sincronizar_lista()
        c = S.ler_config()
        self.assertEqual((self.lista()["Pão francês"]["compras"], [x.get("comprados") or [] for x in c["listas"]]), ([S.hoje_br()], [[S.norm("Pão francês")], []]))

    def test_1_152_0_reaberto_no_ha(self):
        """Concluir por engano na lista do Home Assistant e reabrir: o app concluía de novo lá no minuto seguinte, e a compra ficava."""
        S = self.S
        hoje, listas = S.hoje_br(), lambda: [x.get("comprados") or [] for x in S.ler_config()["listas"]]
        pao = lambda: self.lista()["Pão francês"]["compras"]  # noqa: E731
        la = lambda: dict(self.no_ha())["Pão francês"]  # noqa: E731
        def passa(situacao=None):
            if situacao:
                self.pao["status"] = situacao
            S.sincronizar_lista()
            return pao(), listas(), la()
        k = S.norm("Pão francês")
        self.config(sync=self.sync(), opcoes={"listas": True}, listas=[{"id": "sem", "nome": "Semanal"}, {"id": "men", "nome": "Mensal", "comprados": ["cafe"]}],
                    lista=[{"produto": "Pão francês", "compras": ["2026-12-01"], "listas": ["sem", "men"]}])
        passa()
        self.assertEqual(passa("completed"), (["2026-12-01", hoje], [[k], ["cafe", k]], "completed"))
        pagina = json.loads(json.dumps(S.ler_config()))
        faltando = (["2026-12-01"], [[], ["cafe"]], "needs_action")
        self.assertEqual(passa("needs_action"), faltando, "a compra de hoje que veio de lá sai, e o item volta a faltar")
        self.assertEqual(passa(), faltando, "e fica assim na volta seguinte")
        S.aplicar_diario(pagina, S.DIARIO[-1])
        self.assertEqual((pagina["lista"][0]["compras"], [x.get("comprados") or [] for x in pagina["listas"]]), faltando[:2], "a página com a revisão velha junta")
        # concluído outra vez no mesmo dia: conta
        self.assertEqual(passa("completed"), (["2026-12-01", hoje], [[k], ["cafe", k]], "completed"))
        # o Comprei daqui, concluído lá pelo app e reaberto lá: a compra anotada aqui fica, e o item volta a faltar
        self.pao["status"] = "needs_action"
        passa()
        cfg = S.ler_config()
        cfg["lista"][0]["compras"].append(hoje)
        S.marca_comprado(cfg, "Pão francês")
        S.gravar_config(cfg)
        self.assertEqual(passa(), (["2026-12-01", hoje], [[k], ["cafe", k]], "completed"), "concluído lá pelo Comprei hoje")
        passa()
        self.assertEqual(passa("needs_action"), (["2026-12-01", hoje], [[], ["cafe"]], "needs_action"))
        self.assertEqual(passa()[2], "needs_action", "o app não conclui de novo")

    def test_1_152_0_o_que_o_app_poe_de_volta_nao_desfaz(self):
        """Um item de todo dia: concluído lá, o app o põe lá para amanhã. Numa lista com um item por nome (o mesmo uid), isso não é
        alguém reabrindo: a compra de hoje fica."""
        S = self.S
        hoje = S.hoje_br()
        d = lambda n: (S.datetime.strptime(hoje, "%Y-%m-%d") - S.timedelta(days=n)).strftime("%Y-%m-%d")  # noqa: E731
        self.config(sync=self.sync(), lista=[{"produto": "Pão francês", "compras": [d(3), d(2), d(1)]}])
        S.sincronizar_lista()
        n = len(self.ha.todos[self.ENT])
        self.pao["status"] = "completed"
        S.sincronizar_lista()
        self.assertEqual(len(self.ha.todos[self.ENT]), n + 1, "posto de volta, para amanhã")
        self.ha.todos[self.ENT].pop()
        self.pao["status"] = "needs_action"
        S.sincronizar_lista()
        self.assertEqual(self.lista()["Pão francês"]["compras"], [d(3), d(2), d(1), hoje])

    def test_as_duas_listas_ficam_iguais(self):
        """1.43.0: o Comprei do EconomIA conclui o item no HA; o Tirar da lista tira de lá; o que é apagado no HA sai da
        Minha lista (vai para o histórico, com as compras); se quase tudo some de uma vez, é o HA que falhou: nada sai."""
        S, hoje = self.S, self.S.hoje_br()
        self.config(sync=self.sync(), lista=[{"produto": "Leite", "compras": []}])
        S.sincronizar_lista()  # a primeira volta: o Pão francês chega
        self.assertIn("Pão francês", self.lista())
        # Comprei no EconomIA -> concluído no HA
        cfg = S.ler_config()
        next(i for i in cfg["lista"] if i["produto"] == "Pão francês")["compras"].append(hoje)
        S.gravar_config(cfg)
        S.sincronizar_lista()
        self.assertIn(("Pão francês", "completed"), self.no_ha(), "Comprei hoje conclui no HA")
        n = len(self.ha.pedidos_de("/services/todo/update_item"))
        S.sincronizar_lista()
        self.assertEqual(len(self.ha.pedidos_de("/services/todo/update_item")), n, "uma vez só")
        # um item novo no painel vai para o HA; tirar da lista tira de lá
        cfg = S.ler_config()
        cfg["lista"].append({"produto": "Detergente", "compras": []})
        S.gravar_config(cfg)
        S.sincronizar_lista()
        self.assertIn(("Detergente", "needs_action"), self.no_ha())
        cfg = S.ler_config()
        cfg["lista"] = [i for i in cfg["lista"] if i["produto"] != "Detergente"]
        S.gravar_config(cfg)
        S.sincronizar_lista()
        self.assertNotIn("Detergente", [x for x, _ in self.no_ha()], "tirado da Minha lista, tirado do HA")
        # apagado no HA -> sai da Minha lista, para o histórico
        self.ha.item(self.ENT, "Manteiga")
        S.sincronizar_lista()
        self.assertIn("Manteiga", self.lista())
        self.ha.todos[self.ENT] = [i for i in self.ha.todos[self.ENT] if i["summary"] != "Manteiga"]
        S.sincronizar_lista()
        self.assertNotIn("Manteiga", self.lista(), "apagado no HA: sai da Minha lista")
        self.assertIn("Manteiga", [h["produto"] for h in S.ler_config().get("historico") or []], "e fica no histórico")
        self.assertEqual(S.DIARIO[-1]["tipo"], "saiu")

    def test_comecar_do_zero_tira_da_lista_do_ha(self):
        """1.66.0 (PADROES.md: "começar do zero é começar do zero mesmo"): o que o app pôs na lista do HA sai de lá na
        sincronização logo depois do Começar do zero; o que já estava concluído lá fica; restaurar a versão põe de volta."""
        S = self.S
        self.config(sync=self.sync(), lista=[{"produto": "Leite", "compras": []}])
        S.sincronizar_lista()  # o Pão francês chega do HA
        cfg = S.ler_config()
        cfg["lista"].append({"produto": "Detergente", "compras": []})
        S.gravar_config(cfg)
        S.sincronizar_lista()
        self.assertIn(("Detergente", "needs_action"), self.no_ha())
        novo = S.zerar()
        self.assertTrue(S.sync_ligado(novo), "a ligação com a lista do HA é uma configuração: fica")
        S.sincronizar_lista()
        self.assertEqual(self.no_ha(), [("Leite", "completed")], "o Pão francês e o Detergente saem da lista do HA; o concluído fica")
        self.assertEqual(S.ler_config().get("lista") or [], [], "e nada volta para a Minha lista")
        v = next(x for x in S.listar_versoes() if x["motivo"] == "antes de começar do zero")
        S.restaurar_versao(v["nome"])
        S.sincronizar_lista()
        pendentes = sorted(x for x, st in self.no_ha() if st == "needs_action")
        self.assertIn("Pão francês", pendentes, "restaurar põe de volta na lista do HA")
        self.assertIn("Detergente", pendentes)
        self.assertEqual(sorted(self.lista()), ["Detergente", "Leite", "Pão francês"], "e a Minha lista restaurada não perde os itens que o app tirou de lá")

    def test_o_ha_que_some_de_repente_nao_apaga_a_lista(self):
        S = self.S
        for n in ("Arroz", "Feijão", "Café", "Açúcar", "Sal"):
            self.ha.item(self.ENT, n)
        self.config(sync=self.sync(), lista=[])
        S.sincronizar_lista()
        self.assertEqual(len(self.lista()), 6)
        self.ha.todos[self.ENT] = [i for i in self.ha.todos[self.ENT] if i["status"] == "completed"]  # o HA devolveu quase nada
        S.sincronizar_lista()
        self.assertEqual(len(self.lista()), 6, "nada sai: fica para a próxima volta")

    def test_o_correria_sincroniza_na_hora(self):
        S = self.S
        self.config(sync=self.sync(), lista=[], correria=True)
        S.sincronizar_lista()
        feitas = []
        from unittest import mock
        with mock.patch.object(S, "_sincronizar_logo", lambda: feitas.append(1) or S._sincronizar_ja()):
            t = S.usar_ferramenta("por_na_lista", {"produto": "Café 500 g"}, "WhatsApp")
        self.assertTrue(t.endswith("A lista do Home Assistant acompanha."), t)
        self.assertEqual(len(feitas), 1)
        self.assertIn(("Café 500 g", "needs_action"), self.no_ha(), "já está na lista do HA")
        self.config(sync={"ativo": False}, lista=[], correria=True)
        self.assertNotIn("Home Assistant", S.usar_ferramenta("por_na_lista", {"produto": "Pão"}, "WhatsApp"))

    def test_opcoes_desligadas(self):
        S, ha = self.S, self.ha
        self.config(sync=self.sync(enviar_novos=False, enviar_acabando=False), lista=[])
        S.sincronizar_lista()
        cfg = S.ler_config()
        cfg["lista"].append({"produto": "Detergente"})
        S.gravar_config(cfg)
        S.sincronizar_lista()
        self.assertNotIn("Detergente", [i["summary"] for i in ha.todos[self.ENT]])
        self.assertFalse(ha.pedidos_de("/services/todo/add_item"))
        for sync in ({"ativo": False, "entidade": self.ENT}, {"ativo": True, "entidade": "sensor.x"}, None):
            self.config(sync=sync)
            n = len(ha.pedidos)
            S.sincronizar_lista()
            self.assertEqual(len(ha.pedidos), n, f"{sync}: não fala com o HA")

    def _com_banana(self, **item):
        """A Banana criada na lista do Home Assistant e já na Minha lista, com estes campos; devolve o item de lá."""
        S = self.S
        self.config(sync=self.sync(), lista=[], listas=[{"id": "sem", "nome": "Semanal", "comprados": ["banana", "leite"]}])
        la = self.ha.item(self.ENT, "Banana")
        S.sincronizar_lista()
        cfg = S.ler_config()
        next(i for i in cfg["lista"] if i["produto"] == "Banana").update(item)
        S.gravar_config(cfg)
        return la

    def test_renomear_no_home_assistant_troca_o_nome_aqui(self):
        """1.144.0 (a revisão final): «Banana» virou «Banana prata» na lista do Home Assistant: é o mesmo item (o uid). Antes
        ficavam os dois na Minha lista, e o Comprei de lá valia só para o novo."""
        S, hoje = self.S, self.S.hoje_br()
        la = self._com_banana(qtd=3, listas=["sem"], compras=["2026-01-10"], ean="7891000000000", similares=True, escolha={"rede": "giassi"})
        pagina = S.ler_config()  # aberta desde antes
        la["summary"] = "Banana prata"
        S.sincronizar_lista()
        lista = self.lista()
        self.assertNotIn("Banana", lista)
        self.assertEqual(lista["Banana prata"], {"produto": "Banana prata", "compras": ["2026-01-10"], "origem": "ha", "qtd": 3, "listas": ["sem"]},
                         "o mesmo item, com as compras, a quantidade e a lista; a loja escolhida e o código eram do outro nome")
        self.assertEqual(S.ler_config()["listas"][0]["comprados"], ["banana prata", "leite"])
        self.assertFalse(S.ler_config().get("historico"), "não é um item que saiu")
        self.assertEqual([x for x in self.no_ha() if "Banana" in x[0]], [("Banana prata", "needs_action")], "lá, um só")
        self.assertEqual((S.DIARIO[-1]["tipo"], S.DIARIO[-1]["produto"], S.DIARIO[-1]["para"]), ("nome", "Banana", "Banana prata"))
        # a página que estava aberta junta a troca ao gravar
        for d in [x for x in S.DIARIO if x["rev"] > pagina["rev"]]:
            S.aplicar_diario(pagina, d)
        self.assertEqual([i["produto"] for i in pagina["lista"] if "Banana" in i["produto"]], ["Banana prata"])
        # concluída lá, é a compra dela
        la["status"] = "completed"
        S.sincronizar_lista()
        self.assertEqual(self.lista()["Banana prata"]["compras"], ["2026-01-10", hoje])
        n = len(self.ha.pedidos_de("/services/todo/"))
        S.sincronizar_lista()
        self.assertEqual(len(self.ha.pedidos_de("/services/todo/")) - n, 1, "depois, nada a mandar: só a leitura")

    def test_renomear_e_concluir_na_mesma_volta(self):
        S, hoje = self.S, self.S.hoje_br()
        la = self._com_banana()
        la.update(summary="Banana prata", status="completed")
        S.sincronizar_lista()
        self.assertEqual([(n, i["compras"]) for n, i in self.lista().items() if "Banana" in n], [("Banana prata", [hoje])])

    def test_renomear_leva_as_compras_do_nome_novo(self):
        """1.153.8: o nome novo já tinha compras no histórico: elas sumiam."""
        S = self.S
        cfg = {"lista": [{"produto": "Banana", "compras": ["2026-01-10"]}], "historico": [{"produto": "Banana Prata", "compras": ["2025-12-01", "2026-01-10", "torta"]}, "x"]}
        self.assertEqual(S.renomear_item(cfg, "Banana", "Banana prata")["compras"], ["2025-12-01", "2026-01-10"])
        self.assertEqual(cfg["historico"], ["x"])

    def test_renomear_para_um_nome_que_ja_esta_na_lista(self):
        """O nome novo já é de outro item: o de antes sai da Minha lista, para o histórico, e fica um só. Apagar um dos dois
        repetidos lá não tira o que sobrou."""
        S = self.S
        la = self._com_banana(compras=["2026-01-10"])
        self.ha.item(self.ENT, "Maçã")
        S.sincronizar_lista()
        la["summary"] = "Maçã"
        S.sincronizar_lista()
        self.assertEqual(sorted(n for n in self.lista() if n in ("Banana", "Maçã")), ["Maçã"])
        self.assertEqual([(h["produto"], h["compras"]) for h in S.ler_config()["historico"]], [("Banana", ["2026-01-10"])])
        self.ha.todos[self.ENT] = [i for i in self.ha.todos[self.ENT] if i is not la]
        S.sincronizar_lista()
        self.assertIn("Maçã", self.lista(), "a outra Maçã continua lá")
        self.assertIn(("Maçã", "needs_action"), self.no_ha())

    def test_renomear_um_que_ja_saiu_daqui(self):
        S = self.S
        la = self._com_banana()
        cfg = S.ler_config()
        cfg["lista"] = [i for i in cfg["lista"] if i["produto"] != "Banana"]
        S.gravar_config(cfg)
        la["summary"] = "Banana prata"
        S.sincronizar_lista()
        self.assertIn("Banana prata", self.lista(), "entra como um item novo de lá")
        self.assertIn(("Banana prata", "needs_action"), self.no_ha())
        self.assertIsNone(S.renomear_item(S.ler_config(), "Não existe", "Outro"))

    def test_o_repetido_ja_concluido_nao_muda_o_que_esta_a_fazer(self):
        """O mesmo nome duas vezes na lista de lá, um concluído há tempos: renomear o antigo não mexe no que está a fazer."""
        S = self.S
        velho = self.ha.item(self.ENT, "Banana", "completed")
        self._com_banana()
        velho["summary"] = "Banana da terra"
        S.sincronizar_lista()
        self.assertEqual([n for n in self.lista() if "Banana" in n], ["Banana"])

    def test_nome_so_com_emoji(self):
        """1.144.0: um emoji sozinho é um nome: entra, e dois diferentes são dois itens."""
        S, hoje = self.S, self.S.hoje_br()
        self.config(sync=self.sync(), lista=[])
        a = self.ha.item(self.ENT, "🍌")
        self.ha.item(self.ENT, "🍎")
        S.sincronizar_lista()
        self.assertEqual([n for n in self.lista() if n in ("🍌", "🍎")], ["🍌", "🍎"])
        a["status"] = "completed"
        S.sincronizar_lista()
        self.assertEqual([self.lista()[n]["compras"] for n in ("🍌", "🍎")], [[hoje], []])

    def test_a_frase_da_lista_so_quando_a_lista_muda(self):
        """1.144.0: «A lista do Home Assistant acompanha.» vinha também ao guardar um cupom ou deixar uma loja."""
        S = self.S
        self.config(sync=self.sync(), lista=[{"produto": "Leite", "compras": []}], correria=True)
        S.sincronizar_lista()
        from unittest import mock
        feitas = []
        with mock.patch.object(S, "_sincronizar_logo", lambda: feitas.append(1)):
            usa = lambda n, **a: S.usar_ferramenta(n, a, "WhatsApp")  # noqa: E731
            for t in (usa("nunca_mostrar", palavra="cigarro"), usa("mudar_item", produto="Leite", quantidade=3), usa("mudar_opcoes", raio_km=3),
                      usa("repor", item="Leite", a_cada=30), usa("comprei", produto="Leite", data="2026-01-10")):
                self.assertNotIn("Home Assistant acompanha", t)
            self.assertEqual(feitas, [], "nada muda lá")
            for t in (usa("comprei", produto="Leite"), usa("tirar_da_lista", produto="Leite"), usa("por_na_lista", produto="Café 500 g")):
                self.assertTrue(t.endswith("A lista do Home Assistant acompanha."), t)
        self.assertEqual(len(feitas), 3)

    def test_trocar_de_lista_comeca_de_novo(self):
        S, ha = self.S, self.ha
        self.config(sync=self.sync(), lista=[])
        S.sincronizar_lista()
        ha.item("todo.casa", "Vassoura")
        self.config(sync=self.sync(entidade="todo.casa"), lista=self.S.ler_config()["lista"])
        S.sincronizar_lista()
        self.assertIn("Vassoura", self.lista())
        self.assertEqual(S.ler_json(S.SYNC_FILE)["entidade"], "todo.casa")

    def test_diario(self):
        S = self.S
        cfg = {"lista": [{"produto": "Leite", "compras": ["2026-10-01"]}]}
        S.aplicar_diario(cfg, {"tipo": "novo", "produto": "Pão francês"})
        S.aplicar_diario(cfg, {"tipo": "compra", "produto": "leite", "data": "2026-11-02"})
        S.aplicar_diario(cfg, {"tipo": "compra", "produto": "Leite", "data": "2026-11-02"})
        S.aplicar_diario(cfg, {"tipo": "compra", "produto": "Ovos", "data": "2026-11-02"})
        self.assertEqual(cfg["lista"], [{"produto": "Leite", "compras": ["2026-10-01", "2026-11-02"]},
                                        {"produto": "Pão francês", "compras": [], "origem": "ha"},
                                        {"produto": "Ovos", "compras": ["2026-11-02"], "origem": "ha"}])
        vazio = {}
        S.aplicar_diario(vazio, {"tipo": "novo", "produto": "Sal"})
        self.assertEqual(vazio, {"lista": [{"produto": "Sal", "compras": [], "origem": "ha"}]})

    def test_laco_de_cada_minuto(self):
        S = self.S

        class Parar(Exception):
            pass

        def para(_):
            raise Parar
        S.time = types.SimpleNamespace(time=S.time.time, sleep=para)
        self.config(sync=self.sync(), lista=[], sensores=True)
        with self.assertRaises(Parar):
            S.laco_sincronizacao()
        self.assertIn("Pão francês", self.lista())
        self.assertIsNone(S.SYNC["erro"])
        self.assertIn("sensor.economia_ia_hoje", self.ha.estados, "na virada do dia o sensor é publicado")
        S.itens_ha = lambda e: [None]
        with self.assertRaises(Parar):
            S.laco_sincronizacao()
        self.assertEqual(S.SYNC["erro"], "Não consegui sincronizar agora. O EconomIA tenta de novo em um minuto.")
        S.HA_API = "http://127.0.0.1:9/api"
        S.itens_ha = lambda e: S.ha_api("POST", "/services/todo/get_items", {})
        with self.assertRaises(Parar):
            S.laco_sincronizacao()
        self.assertEqual(S.SYNC["erro"], "O Home Assistant não respondeu. Espere um pouco e tente de novo.")
        fora = [m for m in self.log if m.startswith("Home Assistant: POST /services/todo/get_items")]
        with self.assertRaises(Parar):
            S.laco_sincronizacao()
        self.assertEqual((len(fora), [m for m in self.log if m.startswith("Home Assistant: POST /services/todo/get_items")]), (1, fora),
                         "1.144.0: o motivo no Registro uma vez, não a cada minuto")

    def test_duas_sincronizacoes_ao_mesmo_tempo_nao_duplicam(self):
        """A revisão: a volta de cada minuto, a do CorrerIA e a da tela podiam rodar juntas; as duas liam o mesmo estado e
        mandavam o mesmo item novo ao HA (duplicado lá, e o uid de um deles perdido). Agora uma espera a outra."""
        import threading
        S = self.S
        self.config(sync=self.sync(), lista=[{"produto": "Leite", "compras": []}])
        S.sincronizar_lista()  # a primeira volta
        cfg = S.ler_config()
        cfg["lista"].append({"produto": "Ovos", "compras": []})
        S.gravar_config(cfg)
        dentro, solta, voltas = threading.Event(), threading.Event(), []
        real = S.itens_ha

        def devagar(ent):
            voltas.append(ent)
            if len(voltas) == 1:
                dentro.set()
                solta.wait(10)
            return real(ent)
        S.itens_ha = devagar
        t1 = threading.Thread(target=S.sincronizar_lista)
        t1.start()
        self.assertTrue(dentro.wait(10))
        t2 = threading.Thread(target=S.sincronizar_lista)
        t2.start()
        t2.join(0.5)
        self.assertTrue(t2.is_alive(), "a segunda espera a primeira terminar")
        solta.set()
        t1.join(10)
        t2.join(10)
        self.assertEqual([x for x, _ in self.no_ha()].count("Ovos"), 1, "o Ovos vai uma vez só")

    def test_home_assistant_recusa(self):
        S, ha = self.S, self.ha
        ha.token = "outra-chave"
        self.config(sync=self.sync())
        with self.assertRaisesRegex(S.ErroBusca, r"^O Home Assistant recusou o pedido. Tente de novo.$"):
            S.sincronizar_lista()


class SincronizarBordas(BaseSincronizar):
    """Nomes curtos demais, item concluído no HA que ninguém tinha na lista, e itens estranhos na lista do painel."""

    def test_nome_curto_e_concluido_fora_da_lista(self):
        S, ha = self.S, self.ha
        hoje = S.hoje_br()
        ha.item(self.ENT, "x")
        ha.item(self.ENT, "  ")
        sabao = ha.item(self.ENT, "Sabão em pó", "needs_action")
        self.config(sync=self.sync(), lista=[])
        S.sincronizar_lista()
        self.assertNotIn("x", self.lista(), "nome de uma letra fica de fora")
        cfg = S.ler_config()
        cfg["lista"] = [i for i in cfg["lista"] if i["produto"] != "Sabão em pó"]  # tirado do painel
        S.gravar_config(cfg)
        sabao["status"] = "completed"
        S.sincronizar_lista()
        self.assertEqual(self.lista()["Sabão em pó"], {"produto": "Sabão em pó", "compras": [hoje], "origem": "ha"},
                         "concluído no HA sem estar na lista: volta, com a compra de hoje")

    def test_itens_estranhos_na_lista_do_painel(self):
        S = self.S
        self.config(sync=self.sync(), lista=["Café solto", {"produto": ""}])
        S.sincronizar_lista()
        self.config(sync=self.sync(), lista=["Café solto", {"produto": ""}, {"produto": "Detergente", "compras": []}])
        S.sincronizar_lista()
        self.assertIn(("Detergente", "needs_action"), self.no_ha())
        self.assertNotIn("", [s for s, _ in self.no_ha()])


class SincronizarAReposicao(BaseSincronizar):
    """1.153.0: concluir um item na lista do Home Assistant é o Comprei hoje da tela: a Reposição dele recomeça de hoje e o
    InventarIA fica sabendo. Reabrir no mesmo dia desfaz. Antes, só a compra entrava, e o item seguia na hora de repor."""
    HOJE = "2026-11-02"

    def setUp(self):
        super().setUp()
        S = self.S
        S.hoje_br = lambda: self.HOJE
        self.inv = InventarioFalso([{"id": "con-001", "nome": "Creme de mãos", "duracao_dias": 180, "dura_ate": "2026-11-05"}])
        self.inv.liga(S)
        self.addCleanup(self.inv.fecha)
        self.creme = self.ha.item(self.ENT, "Creme de mãos Nivea 50 g")
        self.config(sync=self.sync(), repor={"inventario": True}, lista=[{"produto": "Creme de mãos Nivea 50 g", "compras": []}, {"produto": "Pão francês", "compras": []}],
                    reposicao=[{"id": "r1", "nome": "Creme de mãos", "cada": 6, "unidade": "mes", "desde": "2026-05-05", "origem": "inventario"},
                               {"id": "r2", "nome": "Pão francês", "cada": 3, "unidade": "dia", "desde": "2026-10-29"}])
        S.sincronizar_lista()

    def passa(self, item=None, situacao=None):
        if item:
            item["status"] = situacao
        self.S.sincronizar_lista()

    def desde(self, cfg=None):
        return {r["nome"]: r["desde"] for r in (cfg or self.S.ler_config())["reposicao"]}

    def compras(self, nome="Creme de mãos Nivea 50 g"):
        return self.lista()[nome]["compras"]

    def ao_inventario(self):
        return [(p["caminho"].rsplit("/", 1)[1], p["corpo"]) for p in self.inv.pedidos]

    def test_concluir_recomeca_e_avisa_e_reabrir_desfaz(self):
        S = self.S
        antes, comprou = {"Creme de mãos": "2026-05-05", "Pão francês": "2026-10-29"}, {"Creme de mãos": self.HOJE, "Pão francês": "2026-10-29"}
        aviso, volta = ("comprado", {"nome": "Creme de mãos"}), ("desfazer", {"nome": "Creme de mãos", "dura_ate": "2026-11-05"})
        pagina = json.loads(json.dumps(S.ler_config()))
        self.passa(self.creme, "completed")
        self.assertEqual((self.compras(), self.desde(), self.ao_inventario()), ([self.HOJE], comprou, [aviso]))
        self.assertEqual(self.inv.pedidos[-1]["chave"], "Bearer chave-do-inventario")
        S.aplicar_diario(pagina, S.DIARIO[-1])
        self.assertEqual((pagina["lista"][0]["compras"], self.desde(pagina)), ([self.HOJE], comprou), "a página com a revisão velha junta")
        self.passa()
        self.assertEqual(self.ao_inventario(), [aviso], "uma vez só")
        self.passa(self.creme, "needs_action")
        self.assertEqual((self.compras(), self.desde(), self.ao_inventario()), ([], antes, [aviso, volta]))
        S.aplicar_diario(pagina, S.DIARIO[-1])
        self.assertEqual((pagina["lista"][0]["compras"], self.desde(pagina)), ([], antes))
        self.passa()
        self.assertEqual((self.compras(), self.desde(), len(self.inv.pedidos)), ([], antes, 2), "e fica assim")
        self.passa(self.creme, "completed")
        self.assertEqual((self.compras(), self.desde(), self.ao_inventario()[2:]), ([self.HOJE], comprou, [aviso]), "concluído outra vez: conta")

    def test_o_inventario_so_quando_ha_uma_compra_nova(self):
        """Ele responde em até 6 s por endereço: só é chamado quando há o que dizer, e fora da _cfg_trava (o Salvar da tela esperava)."""
        S, vezes = self.S, []
        for nome in ("consumiveis_inventario", "inventario_comprado", "inventario_desfazer"):
            def faz(*a, _nome=nome, _de=getattr(S, nome)):
                vezes.append((_nome, S._cfg_trava.locked()))
                return _de(*a)
            setattr(S, nome, faz)
        self.passa()
        self.assertEqual(vezes, [])
        self.passa(self.creme, "completed")
        self.passa(self.creme, "needs_action")
        self.assertEqual(vezes, [("consumiveis_inventario", False), ("inventario_comprado", False), ("inventario_desfazer", False)])
        del vezes[:]
        # o Comprei daqui já avisou: o item que o app conclui lá não avisa outra vez
        cfg = S.ler_config()
        cfg["lista"][0]["compras"].append(self.HOJE)
        S.gravar_config(cfg)
        self.passa()
        self.assertEqual(self.creme["status"], "completed")
        self.passa()
        # desligado em Opções › Reposição, só a Reposição daqui
        self.config(**dict(S.ler_config(), repor={"inventario": False}))
        self.passa(self.pao, "completed")
        self.assertEqual((vezes, self.desde()["Pão francês"]), ([], self.HOJE))

    def test_reabrir_noutro_dia_nao_desfaz(self):
        self.passa(self.creme, "completed")
        dia, self.S.hoje_br = self.HOJE, lambda: "2026-11-03"
        self.passa(self.creme, "needs_action")
        self.assertEqual((self.compras(), self.desde()["Creme de mãos"], len(self.inv.pedidos)), ([dia], dia, 1), "é para comprar outra vez")

    def test_o_que_a_pessoa_mudou_depois_fica(self):
        S = self.S
        for mud, fica in ((dict(desde="2026-11-01"), "2026-11-01"), (dict(cada=2), "2026-05-05")):
            self.passa(self.creme, "completed")
            cfg = S.ler_config()
            cfg["reposicao"][0].update(mud)
            S.gravar_config(cfg)
            self.passa(self.creme, "needs_action")
            self.assertEqual((self.compras(), self.desde()["Creme de mãos"]), ([], fica), mud)
            cfg = S.ler_config()
            cfg["reposicao"][0]["desde"] = "2026-05-05"
            S.gravar_config(cfg)
        self.assertEqual(S.ler_config()["reposicao"][0]["cada"], 2, "o intervalo novo fica")
        # tirado da Reposição no meio
        self.passa(self.creme, "completed")
        self.config(**dict(S.ler_config(), reposicao=[]))
        self.passa(self.creme, "needs_action")
        self.assertEqual((self.compras(), S.ler_config()["reposicao"], S.SYNC["erro"]), ([], [], None))

    def test_dois_itens_com_a_mesma_reposicao(self):
        """O Leite integral e o Leite desnatado concluídos no mesmo dia, com um Leite só na Reposição: reabrir um não desfaz o outro."""
        S, antes = self.S, "2026-10-01"
        self.inv.consumiveis = [{"nome": "Leite", "duracao_dias": 5, "dura_ate": "2026-10-06"}]
        leites = [self.ha.item(self.ENT, "Leite integral"), self.ha.item(self.ENT, "Leite desnatado")]
        self.config(**dict(S.ler_config(), reposicao=[{"id": "r3", "nome": "Leite", "cada": 5, "unidade": "dia", "desde": antes}]))
        self.passa()
        for primeiro, segundo in (leites, leites[::-1]):
            del self.inv.pedidos[:]
            leites[0]["status"] = "completed"
            self.passa(leites[1], "completed")
            self.assertEqual((self.desde(), self.ao_inventario()), ({"Leite": self.HOJE}, [("comprado", {"nome": "Leite"})]))
            self.passa(primeiro, "needs_action")
            self.assertEqual((self.desde(), len(self.inv.pedidos)), ({"Leite": self.HOJE}, 1), "o outro continua comprado")
            self.passa(segundo, "needs_action")
            self.assertEqual((self.desde(), self.ao_inventario()[1:]), ({"Leite": antes}, [("desfazer", {"nome": "Leite", "dura_ate": "2026-10-06"})]))

    def test_sem_duracao_a_validade_volta(self):
        """1.153.4: lá, a compra tira a validade da embalagem antiga: o Desfazer vai também com o Dura até vazio."""
        S = self.S
        self.inv.consumiveis = [{"nome": "Creme de mãos"}]
        self.passa(self.creme, "completed")
        self.passa(self.creme, "needs_action")
        volta = ("desfazer", {"nome": "Creme de mãos", "dura_ate": ""})
        self.assertEqual((self.compras(), self.ao_inventario(), S.SYNC["erro"]), ([], [("comprado", {"nome": "Creme de mãos"}), volta], None))
        # o de antes recusa o vazio, e o de agora diz que não havia nada para devolver: nenhum dos dois é «não respondeu»
        for status, resposta in ((400, None), (409, None), (200, {"ok": False, "aviso": "Ficou como estava."})):
            del self.inv.pedidos[:]
            self.inv.status, self.inv.resposta = status, resposta
            self.assertEqual((S.inventario_desfazer("Creme de mãos", ""), len(self.inv.pedidos)), ({"ok": False, "aviso": ""}, 1), status)

    def test_o_arquivo_da_1_152_0(self):
        """A 1.152.0 guardava só o dia: o item concluído antes de atualizar e reaberto depois desfaz a compra, como antes."""
        S = self.S
        self.passa(self.creme, "completed")
        estado = S.ler_json(S.SYNC_FILE, {})
        estado["de_la"] = {k: self.HOJE for k in estado["de_la"]}
        S.gravar_json(S.SYNC_FILE, estado)
        self.passa()
        self.assertEqual(S.ler_json(S.SYNC_FILE, {})["de_la"], estado["de_la"])
        self.passa(self.creme, "needs_action")
        self.assertEqual((self.compras(), len(self.inv.pedidos), S.SYNC["erro"]), ([], 1, None))

    def test_o_inventario_que_nao_responde(self):
        S = self.S
        with unittest.mock.patch.object(S, "consumiveis_inventario", return_value={"itens": [], "aviso": "O InventarIA não respondeu."}):
            self.passa(self.creme, "completed")
        self.assertEqual((self.compras(), self.desde()["Creme de mãos"], self.inv.pedidos), ([self.HOJE], self.HOJE, []))
        self.passa(self.creme, "needs_action")
        self.passa(self.creme, "completed")
        self.inv.status = 404  # o InventarIA sem a rota de desfazer
        self.passa(self.creme, "needs_action")
        self.assertEqual((self.compras(), self.desde()["Creme de mãos"], S.SYNC["erro"]), ([], "2026-05-05", None))

    def test_o_home_assistant_que_para_no_meio(self):
        """A compra já entrou aqui, e o Home Assistant para antes de receber o item novo do painel: reabrir continua desfazendo."""
        S, certo = self.S, self.S.ha_api

        def para(metodo, caminho, corpo=None, **kw):
            if caminho.endswith("/add_item"):
                raise S.ErroBusca(S.HA_MUDO)
            return certo(metodo, caminho, corpo, **kw)
        cfg = S.ler_config()
        cfg["lista"].append({"produto": "Detergente", "compras": []})
        S.gravar_config(cfg)
        self.creme["status"] = "completed"
        with unittest.mock.patch.object(S, "ha_api", side_effect=para), self.assertRaises(S.ErroBusca):
            S.sincronizar_lista()
        self.assertEqual((self.compras(), self.desde()["Creme de mãos"], len(self.inv.pedidos)), ([self.HOJE], self.HOJE, 1))
        self.passa(self.creme, "needs_action")
        self.assertEqual((self.compras(), self.desde()["Creme de mãos"], len(self.inv.pedidos)), ([], "2026-05-05", 2))
        self.assertIn(("Detergente", "needs_action"), self.no_ha(), "e o item novo vai na volta seguinte")

    def test_reaberto_com_outro_nome(self):
        self.passa(self.pao, "completed")
        self.pao["summary"] = "Pão francês fresco"
        self.passa()
        self.passa(self.pao, "needs_action")
        self.assertEqual((self.compras("Pão francês fresco"), self.desde()["Pão francês"]), ([], "2026-10-29"))
