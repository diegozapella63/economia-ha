"""1.144.0 (a revisão final; a skill textos: «A mensagem do programa vai para o registro; a tela diz o que fazer»): o que a tela
diz quando algo falha. As frases da falta de conexão, do Home Assistant e da IA são as dos 8 apps, o código do erro e o texto do
programa ou do serviço (quase sempre em inglês) ficam no Registro, e os nomes dos botões são os da família."""
import ast
import collections
import os
import re
import unittest
import unittest.mock
import urllib.error

from apoio import Cenario, limpa, servidor

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(RAIZ, "economia", "app")


def le(*partes):
    with open(os.path.join(RAIZ, "economia", *partes), encoding="utf-8") as f:
        return f.read()


PAGINA, SERVIDOR = le("pagina", "painel.html"), le("app", "server.py")


class NaTela(unittest.TestCase):
    def test_as_frases_da_familia(self):
        S, pasta, _ = servidor({})
        self.addCleanup(limpa, pasta)
        self.assertEqual((S.HA_MUDO, S.HA_RECUSOU, S.IA_MUDA, S.IA_COTA, S.IA_FORA_DO_AR), ("O Home Assistant não respondeu. Espere um pouco e tente de novo.",
                                                                                            "O Home Assistant recusou o pedido. Tente de novo.",
                                                                                            "A IA não respondeu. Tente de novo.",
                                                                                            "A IA chegou ao limite de uso por agora. Tente de novo mais tarde.",
                                                                                            "A IA está fora do ar ou sobrecarregada agora. Tente de novo daqui a pouco."))
        for onde, frase, passo in (("rede", "Sem conexão com o Home Assistant.", "Tente de novo."), ("app", "O EconomIA não respondeu.", "Espere um pouco e tente de novo.")):
            self.assertIn(f"{onde}:['{frase}', '{passo}']", PAGINA)
        self.assertIn("As chaves das Integrações não vão junto.", PAGINA)

    def test_os_textos_que_sairam(self):
        """«Não deu para…» virou «Não consegui…»; Remover, Tirar; «Voltar para esta versão?», Restaurar; o CorrerIA e o EconomIA."""
        arvore = ast.parse(SERVIDOR)
        docs = {id(n.body[0].value) for n in ast.walk(arvore) if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Module)) and n.body and isinstance(n.body[0], ast.Expr)}
        servidor = [n.value for n in ast.walk(arvore) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]
        pagina = [re.sub(r"(?:^|\s)//.*", "", x) for x in re.sub(r"/\*.*?\*/", "", PAGINA, flags=re.S).split("\n")]
        self.assertGreater(min(len(servidor), len(pagina)), 5000)
        for nome, textos in (("o servidor", servidor), ("a página", pagina)):
            for ruim in (r"(?:^|['\">✗] ?)Não deu para", r"(?:^|[>'\"])Remover(?:$|[<'\"])", r"Voltar para est[ae] (?:versão|backup)\?", r"\bpela CorrerIA(?! Code)"):
                self.assertEqual([x.strip()[:160] for x in textos if re.search(ruim, x)], [], f"{nome}: {ruim}")

    def test_1_153_0_nenhum_ainda(self):
        """A skill textos, regra 9: nem na tela nem nas ferramentas do CorrerIA um «ainda» («Nenhuma lista ainda.»): o vazio e a
        espera dizem o que houve e o que fazer. Fica o do sentido.py, igual nos apps, que o servidor troca pelo passo no CorrerIA."""
        achei = []
        for nome in sorted(x for x in os.listdir(APP) if x.endswith(".py")):
            arvore = ast.parse(le("app", nome))
            docs = {id(n.body[0].value) for n in ast.walk(arvore) if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Module)) and n.body and isinstance(n.body[0], ast.Expr)}
            achei += [f"{nome}: {n.value.strip()[:160]}" for n in ast.walk(arvore)
                      if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs and re.search(r"\bainda\b", n.value, re.I)]
        self.assertEqual(achei, ["sentido.py: O CorrerIA ainda não tem a chave do Gemini."])
        pagina = re.sub(r"/\*.*?\*/|<!--.*?-->", "", PAGINA, flags=re.S).split("\n")
        self.assertGreater(len(pagina), 5000)
        self.assertEqual([x.strip()[:160] for x in pagina if re.search(r"\bainda\b", re.sub(r"(?:^|\s)//.*", "", x), re.I)], [])

    def test_o_texto_do_programa_nao_vai_para_a_tela(self):
        """Quem pega qualquer erro (Exception, OSError, o da rede) não põe o texto dele numa frase: só no log, no com_motivo e no
        _ha_falhou. Os passos de «Como foi testado» dizem só o código com que o site respondeu."""
        arvore, linhas = ast.parse(SERVIDOR), SERVIDOR.splitlines()
        registro = set()
        for n in ast.walk(arvore):
            if isinstance(n, ast.Call) and getattr(n.func, "id", "") in ("log", "com_motivo", "_ha_falhou", "ErroCota", "_guardar_ruim"):
                registro.update(id(x) for x in ast.walk(n))
        achei = []
        for h in ast.walk(arvore):
            if not isinstance(h, ast.ExceptHandler) or not h.name or not re.search(r"\b(?:Exception|OSError|URLError|HTTPError)\b", ast.unparse(h.type)):
                continue
            for n in ast.walk(h):
                if isinstance(n, ast.JoinedStr) and id(n) not in registro:
                    for v in n.values:
                        t = ast.unparse(v.value) if isinstance(v, ast.FormattedValue) else ""
                        if re.search(rf"\b{h.name}\b", t) and t != f"{h.name}.code":
                            achei.append(f"{n.lineno}: {linhas[n.lineno - 1].strip()[:120]}")
        self.assertEqual(achei, [])

    def test_um_nome_uma_funcao(self):
        """Duas funções com o mesmo nome: a de baixo toma o lugar da de cima, sem erro nenhum ao abrir."""
        for arq in ("server.py", "graficos.py"):
            nomes = collections.Counter(n.name for n in ast.parse(le("app", arq)).body if isinstance(n, (ast.FunctionDef, ast.ClassDef)))
            self.assertEqual([n for n, q in nomes.items() if q > 1], [], arq)
        nomes = collections.Counter(re.findall(r"^  function ([\w$]+)\(", PAGINA, re.M))
        self.assertEqual([n for n, q in nomes.items() if q > 1], [], "a página")


class NoRegistro(Cenario):
    def test_a_frase_na_tela_e_o_motivo_no_registro(self):
        S = self.S
        self.assertEqual(S.com_motivo("Não consegui salvar.", "erro 500:\n  boom"), "Não consegui salvar.")
        self.assertEqual(self.log[-1], "Não consegui salvar. (erro 500: boom)", "numa linha só")
        S.com_motivo("Não consegui salvar.", TimeoutError())
        self.assertEqual(self.log[-1], "Não consegui salvar. (TimeoutError)", "sem texto, o nome do erro")
        S.com_motivo("Não consegui salvar.", "x" * 900)
        self.assertEqual(len(self.log[-1]), len("Não consegui salvar. ()") + 300)

    def test_o_home_assistant_fora_e_uma_linha(self):
        """O laço da lista pergunta a cada minuto: o mesmo motivo entra uma vez no Registro, e de novo só depois que ele voltar."""
        S = self.S
        fora = lambda: [m for m in self.log if m.startswith("Home Assistant: GET /states")]  # noqa: E731
        with unittest.mock.patch.object(S.urllib.request, "urlopen", side_effect=urllib.error.URLError("Connection refused")):
            for _ in range(3):
                with self.assertRaises(S.ErroBusca) as e:
                    S.ha_api("GET", "/states")
        self.assertEqual((str(e.exception), len(fora())), (S.HA_MUDO, 1), fora())
        self.assertIn("Connection refused", fora()[0])
        S.ha_api("GET", "/states")
        with unittest.mock.patch.object(S.urllib.request, "urlopen", side_effect=urllib.error.URLError("Connection refused")):
            with self.assertRaises(S.ErroBusca):
                S.ha_api("GET", "/states")
        self.assertEqual(len(fora()), 2, "voltou e caiu de novo: outra linha")

    def test_o_backup_sem_espaco(self):
        S = self.S
        os.makedirs(S.SHARE, exist_ok=True)
        with unittest.mock.patch.object(S, "share_ok", return_value=True), \
                unittest.mock.patch.object(S.os, "replace", side_effect=OSError(28, "No space left on device")):
            with self.assertRaises(S.ErroBusca) as e:
                S.criar_backup()
        self.assertEqual(str(e.exception), "Não consegui criar o backup. Veja se há espaço livre no Home Assistant e tente de novo.")
        self.assertIn("No space left on device", self.log[-1])
        self.assertEqual([f for f in os.listdir(S.SHARE) if f.endswith(".tmp")], [], "a metade do .zip não fica na pasta")


class NaPagina(unittest.TestCase):
    def test_nenhuma_funcao_com_o_nome_de_outra(self):
        """1.153.0: numa página só, a segunda função com o mesmo nome fica no lugar da primeira, e uma tela sem nada a ver quebra."""
        nomes = collections.Counter(re.findall(r"^  (?:async )?function (\w+)\(", PAGINA, re.M))
        self.assertGreater(len(nomes), 500)
        self.assertEqual([n for n, k in nomes.items() if k > 1], [])

    def test_as_chaves_dos_servicos_ficam_no_mais_fontes_de_preco(self):
        """1.153.0 (EC-R43): o cartão nasce fechado; quem manda até ele diz o nome."""
        self.assertIn('<section class="panel settings" aria-labelledby="h-fontes" data-inicio-fechado>', PAGINA)
        for frase in re.findall(r'"[^"\n]*(?:chave do|App ID|App Key|API de afiliados|ligue o Instagram)[^"\n]*Integrações[^"\n]*"', SERVIDOR):
            self.assertIn("Integrações › Mais fontes de preço", frase)


if __name__ == "__main__":
    unittest.main()
