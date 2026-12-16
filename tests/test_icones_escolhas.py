"""1.123.2 (o dono, com o print de escolhas sem ícone noutro app: «nao temos algum padrão que todos os botões tem que ter
icones?»; «revisar todos os apps»): as escolhas em botões que ainda não tinham o ícone. Confere na fonte da página."""
import os
import re
import unittest

PAGINA = os.path.join(os.path.dirname(__file__), "..", "economia", "pagina", "painel.html")


class IconesDasEscolhas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(PAGINA, encoding="utf-8") as f:
            cls.p = f.read()

    def test_cada_escolha_com_o_icone(self):
        for trecho in (
            # o Onde comprar e a Lista do Novo item
            "icPick(o[2]) + '<span>' + esc(o[1])",
            "[['', 'Qualquer', T_IC.pin]].concat(cs.map(function(c){ return [c, SETORES[c], IC_PICK[c]]; }))",
            "[l.id, rotuloLista(l.id), IC_PICK.lista]",
            # Mover itens
            "aria-pressed=\"' + (ed.alvo === id) + '\">' + icPick(IC_PICK.lista)",
            # Alterar os selecionados
            "chip('setor', '', 'Manter', T_IC.check) + chip('setor', 'auto', 'Automático', T_IC.zap)",
            "chip('setor', s, SETORES[s], IC_PICK[s])", "chip('lista', '', 'Manter', T_IC.check)", "chip('lista', l.id, l.nome, IC_PICK.lista)",
            # o Roteiro, a Reposição e o Desconto fixo
            "(m ? T_IC.pin : IC_PICK.online) + '</svg>' + (m ? paradasTxt(m) : 'Só online')",
            "icPick(IC_PICK.cal) + '<span>' + d[1]",
            "icPick(T_IC.tag) + n + '%</button>'", "icPick(T_IC.edit) + 'Outro</button>",
            # o Pronto da câmera e o Avaliar de novo, pelo começo do texto
            "[/^Pronto$/, 'check'], [/^Avaliar de novo/, 'refresh']",
        ):
            self.assertIn(trecho, self.p, trecho)

    def test_os_icones_existem(self):
        for nome in ("pin", "check", "zap", "tag", "edit", "refresh"):
            self.assertRegex(self.p, r"(\b" + nome + r": '<|T_IC\." + nome + r" = '<)", nome)
        for nome in ("lista", "cal", "online"):
            self.assertRegex(self.p, r"\b" + nome + r":'<", nome)
        setores = re.search(r"var SETORES = \{([^}]*)\}", self.p).group(1)
        for k in re.findall(r"(\w+):", setores):
            self.assertRegex(self.p, r"\b" + k + r":'<", f"o setor {k} tem o ícone no IC_PICK")


if __name__ == "__main__":
    unittest.main()
