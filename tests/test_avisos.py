"""1.101.0 (o dono: "no economia criar opção para buscar novamente os beneficios a cada X tempo e também configurar aviso
da busca e para quem vai a notificação, igual já fizemos nos outros apps"; "e também a opção enconntrar lojas deve ter
opção de a cada quanto tempo vai rodar e quem vai avisar que tem lojas novas"): o Encontrar lojas a cada e o Procurar os
benefícios a cada, sozinhos no laço do servidor, e o aviso no celular de quem foi escolhido (avisos.py, como no GerencIA).
O Home Assistant, o mapa e a IA são de mentira; pessoas, aparelhos e lojas inventados (Ana, Beto, Mercado Exemplo)."""
import json
import os
import types
import unittest
from datetime import datetime, timedelta, timezone

from apoio import categoria, limpa, servidor
from test_api_rotas import Rotas

ESTADOS = [
    {"entity_id": "person.ana", "attributes": {"friendly_name": "Ana", "user_id": "u-ana", "device_trackers": ["device_tracker.meu_celular"]}},
    {"entity_id": "person.beto", "attributes": {"friendly_name": "Beto", "user_id": "u-beto", "device_trackers": ["device_tracker.roteador_beto"]}},
    {"entity_id": "sensor.qualquer", "attributes": {}},
]
SERVICOS = [{"domain": "notify", "services": {"mobile_app_pixel_8": {}, "notify": {}}}]
ENTIDADES = {"entities": [{"ei": "device_tracker.meu_celular", "di": "d1"}, {"ei": "device_tracker.roteador_beto", "di": "d3"}]}
APARELHOS = [{"id": "d1", "name": "Pixel 8", "identifiers": [["mobile_app", "abc"]]}, {"id": "d3", "name": "Roteador", "identifiers": [["unifi", "x"]]}]
AGORA = datetime(2026, 12, 12, 15, 0, tzinfo=timezone.utc)


def ha_falso(enviados, falha=()):
    def rest(metodo, caminho, corpo=None):
        if caminho == "/states":
            return ESTADOS
        if caminho == "/services":
            return SERVICOS
        alvo = caminho.rsplit("/", 1)[1]
        if alvo in falha:
            raise RuntimeError("recusado")
        enviados.append((alvo, corpo))
        return []
    return rest


def ws_falso(comando):
    return {"config/entity_registry/list_for_display": ENTIDADES, "config/device_registry/list": APARELHOS}[comando["type"]]


def ws_fora(comando):
    raise OSError("sem o WebSocket")


def ofertas(*mercados, farmacias=()):
    return {"categorias": [categoria("mercados", list(mercados)), categoria("farmacias", list(farmacias)), categoria("online", [("mkt-ml", "Mercado Livre", None)])]}


class Base(unittest.TestCase):
    def setUp(self):
        self.S, self.pasta, self.log = servidor({"SUPERVISOR_TOKEN": "token-de-teste", "ECONOMIA_HOST": "a1b2c3d4-ofertas-do-bairro"})
        self.addCleanup(limpa, self.pasta)
        import avisos
        self.A = avisos
        self.enviados = []
        self.S.AVISOS = avisos.Avisos(ha_falso(self.enviados), ws_falso, self.log.append)

    def cfg(self, **kw):
        c = {"cep": "00000-000", "raio_km": 2, "categorias": ["mercados", "farmacias", "online"], "online": {"marketplaces": ["mercadolivre"]}}
        c.update(kw)
        self.S.gravar_json(self.S.CONFIG, c)
        return c


class Textos(Base):
    def test_os_textos_do_aviso(self):
        A = self.A
        self.assertEqual(A.texto_lojas(["Mercado Exemplo"]), {"title": "🏪 Loja nova perto de casa", "message": "• Mercado Exemplo"})
        t = A.texto_lojas([f"Loja {i}" for i in range(7)])
        self.assertEqual(t["title"], "🏪 Lojas novas perto de casa: 7")
        self.assertEqual(t["message"].splitlines()[-1], "e mais 2", "até 5 linhas e o resto contado")
        self.assertEqual(A.texto_beneficios(["Mercado Exemplo: Clube Azul"])["title"], "🎁 Benefício novo de clube")
        self.assertEqual(A.texto_beneficios(["a", "b"])["title"], "🎁 Benefícios novos de clube: 2 lojas")
        self.assertEqual(A.titulo_do_app("🏪 X"), "EconomIA · 🏪 X")
        self.assertEqual(A.titulo_do_app("EconomIA · 🏪 X"), "EconomIA · 🏪 X", "o nome do app uma vez só")
        self.assertEqual(A.titulo_do_app(""), "EconomIA")
        self.assertEqual(A.endereco_app("a1b2c3d4-ofertas-do-bairro"), "/app/a1b2c3d4_ofertas_do_bairro")
        self.assertIsNone(A.endereco_app("meu-computador"), "fora do Home Assistant")

    def test_as_pessoas_e_os_celulares(self):
        A = self.A
        self.assertEqual(A.slug("Relógio da Ana"), "relogio_da_ana")
        self.assertIsNone(A.aparelhos(None, []))
        p = self.S.AVISOS.pessoas()
        self.assertEqual([(x["id"], x["nome"], x["celulares"]) for x in p], [("person.ana", "Ana", ["mobile_app_pixel_8"]), ("person.beto", "Beto", [])],
                         "o celular pelo aparelho do app, não pelo nome do rastreador; o roteador não é celular")
        self.assertIs(self.S.AVISOS.pessoas(), p, "guardado por um minuto")
        sem = A.Avisos(ha_falso([]), ws_fora, self.log.append)
        self.assertEqual(sem.pessoas()[0]["celulares"], [], "sem os registros, pelo id do rastreador (mobile_app_meu_celular não existe)")
        self.assertTrue(any("sem os registros" in str(m) for m in self.log))
        self.assertEqual(A.celulares(["device_tracker.pixel_8"], {"mobile_app_pixel_8"}), ["mobile_app_pixel_8"])

    def test_enviar(self):
        n = self.S.AVISOS.enviar(["mobile_app_pixel_8"], self.A.texto_lojas(["Mercado Exemplo"]), "t1", caminho="/mais/lojas")
        self.assertEqual(n, 1)
        alvo, corpo = self.enviados[0]
        self.assertEqual((alvo, corpo["title"]), ("mobile_app_pixel_8", "EconomIA · 🏪 Loja nova perto de casa"))
        self.assertEqual(corpo["data"]["url"], "/app/a1b2c3d4_ofertas_do_bairro/mais/lojas")
        self.assertEqual((corpo["data"]["notification_icon"], corpo["data"]["group"]), ("mdi:receipt-text-outline", "economia-lojas"))
        ruim = self.A.Avisos(ha_falso([], falha=("mobile_app_pixel_8",)), ws_falso, self.log.append)
        self.assertEqual(ruim.enviar(["mobile_app_pixel_8"], {"title": "x", "message": "y"}, "t"), 0, "o Home Assistant recusou")


class Prazos(Base):
    def test_a_cada(self):
        S = self.S
        self.assertEqual((S.lojas_cada({}), S.ben_cada({})), (0, 0), "de início, Nunca")
        self.assertEqual((S.lojas_cada({"lojas_cada": 15}), S.ben_cada({"ben_cada": 60})), (15, 60))
        # 1.144.0 (o dono: "todos esses casos deve ter uma opção 'Outros'"): qualquer número de 1 a 365
        self.assertEqual((S.lojas_cada({"lojas_cada": 10}), S.lojas_cada({"lojas_cada": 1}), S.ben_cada({"ben_cada": 365})), (10, 1, 365), "o do Outro")
        self.assertEqual((S.lojas_cada({"lojas_cada": 366}), S.lojas_cada({"lojas_cada": -7}), S.lojas_cada({"lojas_cada": True}), S.ben_cada({"ben_cada": "x"}), S.lojas_cada(None)),
                         (0, 0, 0, 0, 0), "fora da faixa, Nunca")

    def test_as_lojas_dos_beneficios(self):
        S = self.S
        cfg = self.cfg(online={"marketplaces": ["mercadolivre", "amazon"]})
        of = ofertas(("m-longe", "Mercado Longe Exemplo", 1.8), ("m-perto", "Mercado Perto Exemplo", 0.4), ("m-fora", "Mercado Fora Exemplo", 9),
                     farmacias=[("f-1", "Farmácia Exemplo", 1.0)])
        S.gravar_json(S.CLUBES_FILE, {S.chave_loja("Farmácia Exemplo"): {"clube": "Clube", "em": (AGORA - timedelta(days=10)).isoformat()},
                                      S.chave_loja("Mercado Longe Exemplo"): {"clube": "Clube", "em": (AGORA - timedelta(days=40)).isoformat()}})
        self.assertEqual(S.lojas_dos_beneficios(cfg, of, 30, AGORA), ["Mercado Perto Exemplo", "Mercado Longe Exemplo", "Mercado Livre", "Amazon"],
                         "da mais perto; a procurada há 10 dias fica, a de 40 dias volta; a longe não é acompanhada; os marketplaces")
        self.assertEqual(S.lojas_dos_beneficios(dict(cfg, categorias=["mercados"]), of, 60, AGORA), ["Mercado Perto Exemplo"])
        self.assertEqual(S.lojas_dos_beneficios(dict(cfg, online={"marketplaces": []}), of, 60, AGORA), ["Mercado Perto Exemplo"], "1.153.0: todas as lojas online desmarcadas")
        muitas = ofertas(*[(f"m{i}", f"Mercado {i:02d}", i / 100) for i in range(30)])
        self.assertEqual(len(S.lojas_dos_beneficios(cfg, muitas, 30, AGORA)), S.BEN_LOTE)


class LojasSozinho(Base):
    def setUp(self):
        super().setUp()
        self.mapa = []
        S = self.S

        def mapa(dado):
            self.mapa.append(dado)
            if self.falha:
                return {"ok": False, "msg": "O mapa não respondeu."}
            S.gravar_json(S.OFERTAS, ofertas(("m-a", "Mercado Azul Exemplo", 0.5), ("m-n", "Mercado Exemplo Novo", 1.0)))
            S.gravar_json(S.LOJAS_MAPA, {"em": S.agora(), "lojas": []})
            return {"ok": True, "msg": "ok"}
        self.falha = False
        S.atualizar_lojas_mapa = mapa
        S.gravar_json(S.OFERTAS, ofertas(("m-a", "Mercado Azul Exemplo", 0.5)))

    def roda(self):
        t = self.S.lojas_na_hora(AGORA)
        if t:
            t.join(5)
        return t

    def test_nunca_nao_roda(self):
        self.cfg()
        self.assertIsNone(self.roda())
        self.assertEqual(self.mapa, [])

    def test_a_loja_nova_vai_para_o_celular(self):
        S = self.S
        self.cfg(lojas_cada=7, lojas_aviso=True, lojas_para=["person.ana", "person.beto"])
        S.gravar_json(S.LOJAS_MAPA, {"em": (AGORA - timedelta(days=8)).isoformat()})
        self.assertIsNotNone(self.roda())
        self.assertEqual(len(self.mapa), 1)
        self.assertEqual([(a, c["title"], c["message"]) for a, c in self.enviados],
                         [("mobile_app_pixel_8", "EconomIA · 🏪 Loja nova perto de casa", "• Mercado Exemplo Novo")], "a Ana; o Beto não tem celular")
        self.assertFalse(S.ROTINA["lojas_rodando"])
        self.assertIsNone(S.lojas_na_hora(datetime.now(timezone.utc)), "o mapa acabou de ser lido")

    def test_sem_aviso_e_o_prazo(self):
        S = self.S
        self.cfg(lojas_cada=15, lojas_aviso=False, lojas_para=["person.ana"])
        S.gravar_json(S.LOJAS_MAPA, {"em": (AGORA - timedelta(days=10)).isoformat()})
        self.assertIsNone(self.roda(), "ainda no prazo")
        S.gravar_json(S.LOJAS_MAPA, {"em": (AGORA - timedelta(days=16)).isoformat()})
        self.assertIsNotNone(self.roda())
        self.assertEqual(self.enviados, [], "o Avisar no celular desligado")
        self.cfg(lojas_cada=15, lojas_aviso=True, lojas_para=[])
        self.assertEqual(S.avisar(S.ler_config(), "lojas", {"title": "x", "message": "y"}, "g", "c"), 0, "ninguém escolhido")
        self.cfg(lojas_cada=15, lojas_aviso=True, lojas_para=["person.beto"])
        self.assertEqual(S.avisar(S.ler_config(), "lojas", {"title": "x", "message": "y"}, "g", "c"), 0, "só quem não tem celular")

        def fora(metodo, caminho, corpo=None):
            raise S.ErroBusca("Não consegui falar com o Home Assistant.")
        S.AVISOS = self.A.Avisos(fora, ws_falso, self.log.append)
        self.assertEqual(S.avisar(S.ler_config(), "lojas", {"title": "x", "message": "y"}, "g", "c"), 0, "o Home Assistant fora")
        self.assertIn("Aviso no celular: Não consegui falar com o Home Assistant.", self.log)

    def test_a_busca_rodando_e_o_mapa_que_falhou(self):
        S = self.S
        self.cfg(lojas_cada=7)
        S.BUSCA["rodando"] = True
        self.addCleanup(S.BUSCA.__setitem__, "rodando", False)
        self.assertIsNone(self.roda(), "uma busca rodando")
        S.BUSCA["rodando"] = False
        self.falha = True
        self.assertIsNotNone(self.roda(), "sem o mapa guardado")
        self.assertEqual(S.ROTINA["lojas_falhou"], AGORA)
        self.assertIn("Encontrar lojas sozinho: O mapa não respondeu.", self.log)
        self.assertIsNone(S.lojas_na_hora(AGORA + timedelta(hours=1)), "espera 6 horas depois da falha")
        self.falha = False
        t = S.lojas_na_hora(AGORA + timedelta(hours=7))
        t.join(5)
        self.assertIsNone(S.ROTINA["lojas_falhou"])


class BeneficiosSozinho(Base):
    def setUp(self):
        super().setUp()
        S = self.S
        self.pedidos, self.resp, self.erro = [], {}, None

        def clube(dado):
            self.pedidos.append(dado["nome"])
            if self.erro:
                raise S.ErroBusca(self.erro)
            r = dict(self.resp.get(dado["nome"]) or {"clube": None, "beneficios": []}, em=S.agora(), loja=dado["nome"])
            todos = S.ler_json(S.CLUBES_FILE, {}) or {}
            todos[S.chave_loja(dado["nome"])] = r
            S.gravar_json(S.CLUBES_FILE, todos)
            return r
        S.beneficios_clube = clube
        S.gravar_json(S.OFERTAS, ofertas(("m-a", "Mercado Azul Exemplo", 0.5), ("m-v", "Mercado Verde Exemplo", 1.0)))

    def roda(self):
        t = self.S.ben_na_hora(AGORA)
        if t:
            t.join(5)
        return t

    def test_ben_novos(self):
        S = self.S
        r = {"clube": "Clube Azul", "beneficios": [{"titulo": "Preço de clube"}, {"titulo": "Cashback"}, {"titulo": "Frete grátis"}]}
        self.assertEqual(S.ben_novos({}, r), "Clube Azul", "o clube que apareceu")
        self.assertEqual(S.ben_novos({"clube": "Clube Azul", "beneficios": [{"titulo": "preço de clube"}]}, r), "Clube Azul · Cashback e mais 1")
        self.assertEqual(S.ben_novos({"clube": "Clube Azul", "beneficios": [{"titulo": "Preço de clube"}, {"titulo": "Frete grátis"}]}, r), "Clube Azul · Cashback")
        self.assertEqual(S.ben_novos(r, r), "", "nada novo")
        self.assertEqual(S.ben_novos({}, {"clube": None}), "", "sem clube")

    def test_uma_vez_por_dia_e_so_com_a_ia(self):
        S = self.S
        self.cfg(ben_cada=30, usar_ia=False)
        self.assertIsNone(self.roda(), "a IA desligada")
        self.cfg(ben_cada=0)
        self.assertIsNone(self.roda(), "Nunca")
        self.cfg(ben_cada=30, ben_aviso=True, ben_para=["person.ana"])
        self.resp = {"Mercado Azul Exemplo": {"clube": "Clube Azul", "beneficios": [{"titulo": "Preço de clube", "detalhe": ""}]}}
        self.assertIsNotNone(self.roda())
        self.assertEqual(self.pedidos, ["Mercado Azul Exemplo", "Mercado Verde Exemplo", "Mercado Livre"])
        self.assertEqual([(c["title"], c["message"]) for _, c in self.enviados], [("EconomIA · 🎁 Benefício novo de clube", "• Mercado Azul Exemplo: Clube Azul")])
        self.assertEqual(S.ROTINA["ben_dia"], S.hoje_br())
        self.assertIsNone(self.roda(), "uma vez por dia")
        S.ROTINA["ben_dia"] = ""
        self.assertIsNone(self.roda(), "todas procuradas há pouco")

    def test_tres_erros_seguidos_param(self):
        S = self.S
        S.gravar_json(S.OFERTAS, ofertas(*[(f"m{i}", f"Mercado {i}", i / 10) for i in range(6)]))
        self.cfg(ben_cada=60, ben_aviso=True, ben_para=["person.ana"])
        self.erro = "A IA não respondeu."
        self.assertIsNotNone(self.roda())
        self.assertEqual(len(self.pedidos), 3)
        self.assertEqual(self.enviados, [])
        self.assertFalse(S.ROTINA["ben_rodando"])
        self.assertIn("Benefícios de Mercado 0: A IA não respondeu.", self.log)

    def test_a_cota_acabou(self):
        S = self.S
        self.cfg(ben_cada=90)
        S.gravar_json(S.CLUBES_FILE, {S.chave_loja("Mercado Verde Exemplo"): {"clube": "Clube Verde", "em": "2026-12-01"}})
        S.beneficios_clube = lambda dado: (self.pedidos.append(dado["nome"]), (_ for _ in ()).throw(S.ErroCota("A cota da IA acabou.")))
        self.assertIsNotNone(self.roda())
        self.assertEqual(self.pedidos, ["Mercado Azul Exemplo"], "a cota acabou: para na hora")
        self.assertIn("Mercado Verde Exemplo", S.lojas_dos_beneficios(S.ler_config(), S.ler_json(S.OFERTAS, {}), 90, AGORA), "a data sem o fuso conta como velha")


class ItemBaixou(Base):
    """1.152.0 (a ideia aprovada EC-R41): o Item da lista baixou de preço: depois da busca, uma mensagem só com até 3 itens abaixo da
    média do histórico; o mesmo preço não avisa de novo, nem quando a loja falha uma busca e volta."""

    def setUp(self):
        super().setUp()
        self.hoje = "2026-12-12"
        self.S.hoje_br = lambda: self.hoje

    def monta(self, **kw):
        self.cfg(**dict(dict(baixou_aviso=True, baixou_para=["person.ana"], lista=[{"produto": p} for p in ("Café 500 g", "Leite integral", "Arroz 5 kg", "Azeite 500 ml", "Banana")]), **kw))

    def busca(self, dia=None, **precos):
        """O que a busca deixa gravado: o preço de agora de cada item (no Mercado Azul Exemplo); depois dela, o aviso."""
        S = self.S
        self.hoje = dia or self.hoje
        nomes = {"cafe": "Café 500 g", "leite": "Leite integral", "arroz": "Arroz 5 kg", "azeite": "Azeite 500 ml", "banana": "Banana"}
        S.gravar_json(S.OFERTAS, dict(ofertas(("m-a", "Mercado Azul Exemplo", 0.5)), lista=[{"produto": nomes[k], "precos": {"m-a": v}} for k, v in precos.items()]))
        self.enviados.clear()
        return [x["produto"] for x in S.avisar_o_que_baixou()]

    def historico(self, **precos):
        nomes = {"cafe": "cafe 500 g", "leite": "leite integral", "arroz": "arroz 5 kg", "azeite": "azeite 500 ml", "banana": "banana"}
        self.S.gravar_json(self.S.PRECOS_DIA, {nomes[k]: {"nome": nomes[k], "dias": {f"2026-12-{d:02d}": [v, "Mercado Azul Exemplo"] for d in (2, 5, 8)}} for k, v in precos.items()})

    def test_uma_mensagem_so_com_os_de_maior_diferenca(self):
        S = self.S
        self.monta()
        self.historico(cafe=20, leite=5, arroz=30, azeite=40, banana=7)
        self.assertEqual(self.busca(cafe=16, leite=4.9, arroz=20, azeite=36, banana=6), ["Arroz 5 kg", "Café 500 g", "Banana", "Azeite 500 ml"], "o leite, 2% abaixo, não")
        self.assertEqual(len(self.enviados), 1)
        alvo, m = self.enviados[0]
        self.assertEqual((alvo, m["title"]), ("mobile_app_pixel_8", "EconomIA · 📉 Itens da lista baixaram de preço: 4"))
        self.assertEqual(m["message"], "• Arroz 5 kg: R$ 20,00 em Mercado Azul Exemplo, 27% abaixo da média\n• Café 500 g: R$ 16,00 em Mercado Azul Exemplo, 16% abaixo da média\n"
                                       "• Banana: R$ 6,00 em Mercado Azul Exemplo, 11% abaixo da média\ne mais 1")
        self.assertEqual((m["data"]["url"], m["data"]["tag"], m["data"]["channel"]), ("/app/a1b2c3d4_ofertas_do_bairro/agora", "economia-precos", "Preços que baixaram"))
        self.assertEqual((self.busca(cafe=16, leite=4.9, arroz=20, azeite=36, banana=6), self.enviados), ([], []), "a busca seguinte, com os mesmos preços")
        self.assertEqual(self.busca(cafe=14, leite=4.9, arroz=21, azeite=36, banana=6), ["Café 500 g"], "mais baixo avisa; mais alto que o do aviso, não")
        self.assertEqual(self.enviados[0][1]["title"], "EconomIA · 📉 Item da lista baixou de preço")
        self.assertEqual(S.ler_json(S.BAIXOU)["cafe 500 g"], {"preco": 14, "visto": "2026-12-12"})

    def test_o_que_subiu_e_voltou(self):
        self.monta()
        self.historico(cafe=20)
        self.assertEqual(self.busca(cafe=15), ["Café 500 g"])
        self.assertEqual(self.busca("2026-12-13", cafe=20), [])
        self.assertEqual(self.busca("2026-12-14", cafe=15), [], "a loja falhou uma busca: não é novidade")
        self.assertEqual(self.busca("2026-12-15", cafe=20), [])
        self.assertEqual(self.busca("2026-12-22", cafe=15), ["Café 500 g"], "uma semana sem o preço baixo: avisa outra vez")
        self.assertEqual(self.busca("2027-01-20", cafe=15), [], "o mesmo preço, buscado um mês depois")

    def test_quem_nao_entra(self):
        S = self.S
        self.historico(cafe=20, leite=5, arroz=30, azeite=40)
        h = S.ler_json(S.PRECOS_DIA)
        h["arroz 5 kg"]["dias"] = {"2026-12-02": [30, "Mercado Azul Exemplo"]}
        S.gravar_json(S.PRECOS_DIA, h)
        precos = dict(cafe=10, leite=3, arroz=15, azeite=20, banana=1)
        listas = {"opcoes": {"listas": True}, "listas": [{"id": "s", "nome": "Semanal", "comprados": ["leite integral"]}]}
        self.monta(lista=[{"produto": "Café 500 g", "compras": ["2026-12-12"]}, {"produto": "Leite integral", "listas": ["s"]}, {"produto": "Arroz 5 kg"}, {"produto": "Banana"}], **listas)
        self.assertEqual(self.busca(**precos), [], "o comprado hoje, o comprado na lista pronta, o de 2 dias de preço, o sem histórico e o fora da lista")
        self.assertEqual(self.S.abaixo_da_media(S.ler_config())[1], {"arroz 5 kg", "banana"})
        self.monta(baixou_aviso=False)
        self.assertEqual((self.busca(**precos), S.ler_json(S.BAIXOU)), ([], None), "desligada")
        self.monta(baixou_para=[])
        self.assertEqual((self.busca(**precos), S.ler_json(S.BAIXOU)), ([], None), "sem ninguém escolhido, nada fica como avisado")
        self.monta()
        self.assertEqual(self.busca(**precos), ["Azeite 500 ml", "Café 500 g", "Leite integral"], "a mesma diferença: pelo nome")

    def test_o_aviso_que_nao_foi_e_o_que_saiu_da_lista(self):
        S = self.S
        self.monta()
        self.historico(cafe=20)
        S.AVISOS = self.A.Avisos(ha_falso(self.enviados, falha=("mobile_app_pixel_8",)), ws_falso, self.log.append)
        self.assertEqual((self.busca(cafe=15), S.ler_json(S.BAIXOU)), ([], None), "o Home Assistant recusou")
        S.AVISOS = self.A.Avisos(ha_falso(self.enviados), ws_falso, self.log.append)
        self.assertEqual(self.busca(cafe=15), ["Café 500 g"], "vai na próxima")
        S.gravar_json(S.BAIXOU, dict(S.ler_json(S.BAIXOU), estranho=7, leite={"preco": "x"}))
        self.monta(lista=[{"produto": "Leite integral"}])
        self.assertEqual((self.busca(leite=5), S.ler_json(S.BAIXOU)), ([], {}), "o que saiu da lista é esquecido")
        S.gravar_json(S.BAIXOU, ["ruim"])
        self.assertEqual((self.busca(leite=5), S.ler_json(S.BAIXOU)), ([], {}))
        self.assertIn("baixou.json", S.ARQ_BACKUP)
        S.zerar()
        self.assertFalse(os.path.exists(S.BAIXOU), "o Começar do zero apaga")


class Ferramentas(Base):
    def test_o_aviso_do_que_baixou(self):
        """1.152.0: a chave Item da lista baixou de preço, pelo CorrerIA."""
        S = self.S
        self.cfg(baixou_para=["person.ana"])
        usa = lambda nome, **a: S.usar_ferramenta(nome, a, "Claude")  # noqa: E731
        self.assertIs(json.loads(usa("opcoes"))["avisar_item_que_baixou"], False, "desligada de início")
        self.assertEqual(usa("mudar_opcoes", avisar_item_que_baixou=True), "Opções mudadas: avisa os itens da lista que baixaram de preço no celular.")
        self.assertEqual((S.ler_config()["baixou_aviso"], json.loads(usa("opcoes"))["avisar_item_que_baixou"]), (True, True))
        self.assertIn("não avisa os itens da lista", usa("mudar_opcoes", avisar_item_que_baixou=False))
        with self.assertRaisesRegex(S.ErroFerramenta, "avisar_item_que_baixou: true ou false"):
            usa("mudar_opcoes", avisar_item_que_baixou="sim")

    def test_opcoes_e_mudar_opcoes(self):
        S = self.S
        self.cfg()
        usa = lambda nome, **a: S.usar_ferramenta(nome, a, "Claude")  # noqa: E731
        t = usa("mudar_opcoes", encontrar_lojas_a_cada_dias=15, beneficios_a_cada_dias=90, avisar_lojas_novas=True, avisar_beneficios_novos=False)
        self.assertEqual(t, "Opções mudadas: encontrar lojas a cada 15 dias; procurar os benefícios a cada 90 dias; avisa as lojas novas no celular; não avisa os benefícios novos no celular.")
        op = json.loads(usa("opcoes"))
        self.assertEqual((op["encontrar_lojas_a_cada_dias"], op["beneficios_a_cada_dias"], op["avisar_lojas_novas"], op["avisar_beneficios_novos"]), (15, 90, True, False))
        self.assertIn("encontrar lojas só quando pedido", usa("mudar_opcoes", encontrar_lojas_a_cada_dias=0))
        self.assertIn("encontrar lojas a cada 10 dias; procurar os benefícios a cada 1 dia", usa("mudar_opcoes", encontrar_lojas_a_cada_dias=10, beneficios_a_cada_dias=1))
        self.assertEqual(json.loads(usa("opcoes"))["encontrar_lojas_a_cada_dias"], 10, "o número livre, como o Outro da tela")
        for args, erro in ((dict(encontrar_lojas_a_cada_dias=366), "encontrar_lojas_a_cada_dias: de 1 a 365 dias, ou 0"), (dict(beneficios_a_cada_dias=True), "de 1 a 365 dias"),
                           (dict(avisar_lojas_novas="sim"), "true ou false")):
            with self.assertRaisesRegex(S.ErroFerramenta, erro):
                usa("mudar_opcoes", **args)


class Celular(Base):
    def test_pessoas_e_testar(self):
        S = self.S
        self.cfg()
        self.assertEqual(S.pessoas_aviso("u-ana"), [{"id": "person.ana", "nome": "Ana", "celular": True, "eu": True},
                                                    {"id": "person.beto", "nome": "Beto", "celular": False, "eu": False}])
        self.assertEqual(S.testar_aviso("u-ana", "lojas"), {"enviados": 1})
        self.assertEqual(self.enviados[-1][1]["message"], "Exemplo:\n• Mercado Exemplo", "sem lojas, o exemplo")
        S.gravar_json(S.CLUBES_FILE, {"a": {"clube": "Clube Azul", "loja": "Mercado Azul Exemplo", "em": "2026-12-01"}, "b": {"clube": None}})
        S.testar_aviso("u-ana", "beneficios")
        self.assertEqual((self.enviados[-1][1]["message"], self.enviados[-1][1]["data"]["tag"]), ("Exemplo:\n• Mercado Azul Exemplo: Clube Azul", "economia-beneficios-teste"))
        S.testar_aviso("u-ana", "baixou")  # 1.152.0
        self.assertEqual(self.enviados[-1][1]["message"], "Exemplo:\n• Café 500 g: R$ 18,90 em Mercado Exemplo, 12% abaixo da média", "nada abaixo da média: o exemplo")
        self.cfg(lista=[{"produto": "Arroz 5 kg"}])
        S.gravar_json(S.PRECOS_DIA, {"arroz 5 kg": {"nome": "Arroz 5 kg", "dias": {f"2026-12-{d:02d}": [30, "Mercado Azul Exemplo"] for d in (2, 5, 8)}}})
        S.gravar_json(S.OFERTAS, dict(ofertas(("m-a", "Mercado Azul Exemplo", 0.5)), lista=[{"produto": "Arroz 5 kg", "precos": {"m-a": 20}}]))
        S.testar_aviso("u-ana", "baixou")
        m = self.enviados[-1][1]
        self.assertEqual((m["message"], m["data"]["tag"], m["data"]["url"]), ("Exemplo:\n• Arroz 5 kg: R$ 20,00 em Mercado Azul Exemplo, 27% abaixo da média", "economia-precos-teste", "/app/a1b2c3d4_ofertas_do_bairro/agora"))
        self.assertIsNone(S.ler_json(S.BAIXOU), "o Testar não conta como avisado")
        for uid, erro in (("u-beto", "Nenhum celular ligado a você"), ("u-outro", "não está ligada a uma pessoa"), (None, "não está ligada a uma pessoa")):
            with self.assertRaisesRegex(S.ErroBusca, erro):
                S.testar_aviso(uid)
        S.AVISOS = self.A.Avisos(ha_falso([], falha=("mobile_app_pixel_8",)), ws_falso, self.log.append)
        with self.assertRaisesRegex(S.ErroBusca, "não entregou"):
            S.testar_aviso("u-ana")

    def test_pessoas_com_a_cor_da_cronologia(self):
        """1.139.0: a `cor` de cada pessoa vem do `pessoas` do integracao.json da CronologIA, achada pelo nome (o inteiro ou,
        senão, o primeiro nome que só uma tem); sem achar, sem cor."""
        S = self.S
        self.cfg()
        os.makedirs(os.path.dirname(S.CRONOLOGIA_ARQ), exist_ok=True)
        with open(S.CRONOLOGIA_ARQ, "w", encoding="utf-8") as f:
            json.dump({"app": "cronologia", "pessoas": [{"nome": "Ana Souza", "pet": False, "cor": "rosa"}, {"nome": "Rex", "pet": True, "cor": "ouro"}]}, f)
        self.addCleanup(os.remove, S.CRONOLOGIA_ARQ)
        self.assertEqual([p.get("cor") for p in S.pessoas_aviso("u-ana")], ["rosa", None])

    def test_fora_do_home_assistant(self):
        S = self.S
        S.token_ha = lambda: ""
        for f in (lambda: S.pessoas_aviso("u-ana"), lambda: S.testar_aviso("u-ana")):
            with self.assertRaisesRegex(S.ErroBusca, "Fora do Home Assistant"):
                f()
        self.cfg(lojas_aviso=True, lojas_para=["person.ana"])
        self.assertEqual(S.avisar(S.ler_config(), "lojas", {"title": "x", "message": "y"}, "g", "c"), 0)


class RotasDoAviso(Rotas):
    def test_as_rotas(self):
        import avisos
        S, enviados = self.S, []
        S.token_ha = lambda: "token-de-teste"
        S.AVISOS = avisos.Avisos(ha_falso(enviados), ws_falso, lambda *a: None)
        st, d = self.pede("GET", "/api/avisos/pessoas", cab={"X-Remote-User-Id": "u-beto"})
        self.assertEqual((st, [(p["nome"], p["eu"]) for p in d["pessoas"]]), (200, [("Ana", False), ("Beto", True)]))
        self.assertEqual(self.pede("POST", "/api/avisos/testar", {"tipo": "beneficios"}, cab={"X-Remote-User-Id": "u-ana"}), (200, {"enviados": 1}))
        self.assertEqual(enviados[-1][1]["data"]["group"], "economia-beneficios")
        for tipo, grupo in (("baixou", "economia-precos"), ("lojas", "economia-lojas"), (["x"], "economia-lojas")):
            self.assertEqual(self.pede("POST", "/api/avisos/testar", {"tipo": tipo}, cab={"X-Remote-User-Id": "u-ana"})[0], 200)
            self.assertEqual(enviados[-1][1]["data"]["group"], grupo)
        self.assertEqual(self.pede("POST", "/api/avisos/testar", {}, cab={"X-Remote-User-Id": "u-beto"}), (400, {"erro": "Nenhum celular ligado a você no Home Assistant (Configurações › Pessoas)."}))
        S.token_ha = lambda: ""
        self.assertEqual(self.pede("GET", "/api/avisos/pessoas")[1], {"pessoas": None, "erro": "Fora do Home Assistant não dá para avisar no celular."})

        def quebra(forcar=False):
            raise RuntimeError("caiu")
        S.token_ha = lambda: "token-de-teste"
        S.AVISOS.pessoas = quebra
        self.assertEqual(self.pede("GET", "/api/avisos/pessoas")[1], {"pessoas": None, "erro": "Não consegui ver as pessoas da casa."})


class NoLaco(Base):
    def test_o_laco_chama_os_dois(self):
        S = self.S
        chamados = []
        S.lojas_na_hora = lambda: chamados.append("lojas")

        def quebra():
            raise RuntimeError("caiu")
        S.ben_na_hora = quebra
        S.combustivel_na_hora = lambda: None
        S.publica_sensores_lista = lambda: None
        S.sincronizar_lista = lambda: None
        S.publica_sensor_uso = lambda: None

        class Fim(Exception):
            pass

        def para(_):
            raise Fim
        S.time = types.SimpleNamespace(time=S.time.time, sleep=para)
        with self.assertRaises(Fim):
            S.laco_sincronizacao()
        self.assertEqual(chamados, ["lojas"])
        self.assertIn("quebra: caiu", self.log)


if __name__ == "__main__":
    unittest.main()
