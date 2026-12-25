"""1.151.0, Configurações › Dados › Criar backup sozinho (o dono, com o do ResolvIA: um por semana nos 8 apps): o app cria o
mesmo backup do Criar backup quando não há nenhum dos últimos 7 dias. Ligado de início; nada é criado com o arquivo dos dados
estragado, com a casa vazia, sem a pasta share, com pouco espaço livre nem dois ao mesmo tempo. O dia vem no pedido: nada
depende do relógio nem do disco deste computador."""
import os
import threading
import unittest
import unittest.mock
import zipfile
from datetime import datetime, timedelta

from apoio import Cenario

HOJE = datetime(2026, 12, 25, 10, 0, 0)


class BackupSozinho(Cenario):
    def setUp(self):
        super().setUp()
        self.config(lista=[{"produto": "Café Serra Azul"}])

    def poe(self, quando):
        """Um backup deste dia na pasta share."""
        os.makedirs(self.S.SHARE, exist_ok=True)
        with zipfile.ZipFile(os.path.join(self.S.SHARE, f"economia-{quando:%Y%m%d-%H%M%S}.zip"), "w") as z:
            z.writestr("config.json", "{}")

    def test_um_por_semana(self):
        S = self.S
        self.assertTrue(S.falta_backup(HOJE), "nenhum ainda")
        self.poe(HOJE - timedelta(days=7))
        self.assertTrue(S.falta_backup(HOJE), "o de sete dias já conta como velho")
        self.poe(HOJE - timedelta(days=6, hours=23, minutes=59))
        self.assertFalse(S.falta_backup(HOJE), "o de menos de sete dias, seja da pessoa ou o sozinho")
        self.assertTrue(S.falta_backup(HOJE + timedelta(minutes=1)), "um minuto depois, faz falta de novo")
        self.assertTrue(S.falta_backup(HOJE - timedelta(days=30)), "os com a data no futuro (o relógio estava errado) não contam")

    def test_cria_o_mesmo_do_criar_backup(self):
        S = self.S
        nome = S.backup_sozinho()
        self.assertEqual([b["nome"] for b in S.listar_backups()], [nome])
        with zipfile.ZipFile(os.path.join(S.SHARE, nome)) as z:
            self.assertIn("Café Serra Azul", z.read("config.json").decode())
        self.assertIsNone(S.backup_sozinho(), "já há um desta semana")
        self.assertEqual(len(S.listar_backups()), 1)

    def test_desligado_vazia_ou_com_o_arquivo_estragado_nada_e_criado(self):
        S = self.S
        self.config(lista=[{"produto": "Café Serra Azul"}], opcoes={"backup_auto": False})
        self.assertIsNone(S.backup_sozinho())
        self.config(cep="", lista=[])
        self.assertTrue(S.casa_vazia(S.ler_config()))
        self.assertIsNone(S.backup_sozinho(), "a casa vazia")
        for campo in ({"cep": "01001-000"}, {"lista": ["Café"]}, {"historico": [{"produto": "Café"}]}, {"reposicao": [{"nome": "Filtro"}]}, {"cupons_meus": [{"id": "c1"}]}):
            self.assertFalse(S.casa_vazia(campo), campo)
        self.config(lista=[{"produto": "Café Serra Azul"}])
        with open(S.CONFIG, "w", encoding="utf-8") as f:
            f.write("{estragado")
        for v in os.listdir(S.VERSOES) if os.path.isdir(S.VERSOES) else []:
            os.remove(os.path.join(S.VERSOES, v))
        self.assertTrue(S.dados_nao_abriram())
        self.assertIsNone(S.backup_sozinho(), "senão, os bons sairiam um a um")
        self.assertEqual(S.listar_backups(), [])

    def test_sem_a_pasta_share(self):
        S = self.S
        with unittest.mock.patch.object(S, "share_ok", return_value=False):
            self.assertIsNone(S.backup_sozinho())

    def test_com_pouco_espaco_livre_ele_espera(self):
        S = self.S
        self.assertNotIn("sem_espaco", S.backups_da_tela(), "com espaço, a tela nem fica sabendo")
        disco = unittest.mock.Mock(free=1_999_999_999)
        with unittest.mock.patch.object(S, "BACKUP_LIVRE", 2_000_000_000), unittest.mock.patch.object(S.shutil, "disk_usage", return_value=disco) as pergunta:
            self.assertIsNone(S.backup_sozinho())
            pergunta.assert_called_with(S.SHARE)
            self.assertEqual(S.listar_backups(), [])
            self.assertTrue(any("menos de 2 GB livres" in m for m in self.log), self.log)
            self.assertEqual(S.backups_da_tela(), {"disponivel": True, "backups": [], "sem_espaco": True})
            self.assertTrue(S.criar_backup(), "o Criar backup continua valendo")
            disco.free = 2_000_000_000
            self.assertFalse(S.sem_espaco())
            self.assertNotIn("sem_espaco", S.backups_da_tela())
            pergunta.side_effect = OSError("a pasta que não existe")
            self.assertFalse(S.sem_espaco(), "sem como perguntar, vale como tem espaço")

    def test_nunca_dois_ao_mesmo_tempo(self):
        S = self.S
        pronto, solta, r = threading.Event(), threading.Event(), []

        def demora():
            pronto.set()
            solta.wait(10)
            return "economia-20261225-100000.zip"
        with unittest.mock.patch.object(S, "_criar_backup", side_effect=demora) as cria:
            t = threading.Thread(target=lambda: r.append(S.criar_backup()))
            t.start()
            self.assertTrue(pronto.wait(10))
            self.assertIsNone(S.backup_sozinho(), "a pessoa está criando um agora")
            solta.set()
            t.join(10)
        self.assertEqual((r, cria.call_count), (["economia-20261225-100000.zip"], 1))
        self.assertTrue(S.backup_sozinho(), "acabou: agora pode")

    def test_olha_um_minuto_depois_de_abrir_e_de_hora_em_hora(self):
        S = self.S
        esperas = []

        def dorme(s):
            esperas.append(s)
            if len(esperas) == 4:
                raise SystemExit
        S.BACKUP_ESPERA = 60
        with unittest.mock.patch.object(S.time, "sleep", side_effect=dorme), \
                unittest.mock.patch.object(S, "backup_sozinho", side_effect=[None, S.ErroBusca("sem espaço"), None]) as olha:
            with self.assertRaises(SystemExit):
                S.laco_backup()
        self.assertEqual((esperas, olha.call_count), ([60, 3600, 3600, 3600], 3))
        self.assertTrue(any("backup sozinho: sem espaço" in m for m in self.log), "o erro fica no registro, e ele tenta de novo dali a uma hora")

    def test_o_comecar_do_zero_guarda_a_escolha(self):
        S = self.S
        self.config(lista=[{"produto": "Café Serra Azul"}], opcoes={"backup_auto": False})
        S.zerar()
        self.assertFalse(S.opcao("backup_auto"))


if __name__ == "__main__":
    unittest.main()
