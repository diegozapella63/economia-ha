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
            "[['', 'Automático', T_IC.zap]].concat(cs.map(function(c){ return [c, SETORES[c], IC_PICK[c]]; }))",
            "[l.id, l.nome, icLista(l.id)]",  # 1.144.0: o emoji da lista, ou o IC_PICK.lista
            # Mover itens
            "aria-pressed=\"' + (ed.alvo === id) + '\">' + icPick(icLista(id))",
            # Alterar os selecionados (1.126.0: na janela, com as escolhas da família, .seg.escolhas)
            "bt('setor', '', 'Manter', IC_IGUAL) + bt('setor', 'auto', 'Automático', T_IC.zap)",
            "bt('setor', s, SETORES[s], IC_PICK[s])", "bt('lista', '', 'Manter', IC_IGUAL)", "bt('lista', l.id, l.nome, icLista(l.id))",
            "function icLista(id){ var l = listaObj(id); return l && l.icone || IC_PICK.lista; }",
            # 1.144.0: as Ações do item, o A cada da Nova reposição e o Tipo de loja da Nova loja (eram caixas de seleção)
            "escolhasHtml(opcoesSetor(cs), s)", "cap(REP_UN[k][1]), IC_PICK.cal]", "[x.id, x.singular, IC_PICK[x.id]]",

            "'\">' + icPick(ic) + '<span>' + esc(nome) + '</span></button>'",
            # o Roteiro, a Reposição e o Desconto fixo
            "(m ? T_IC.pin : IC_PICK.online) + '</svg>' + (m ? paradasTxt(m) : 'Só online')",
            # 1.144.0: todo prazo em botões (a ligaPrazo): o calendário, o x do Nunca e o lápis do Outro
            "ic:x.n ? IC_PICK.cal : IC_PICK.nunca}; }).concat({id:'outro', nome:'Outro', ic:T_IC.edit})",
            "icPick(T_IC.tag) + '<span>' + n + '%</span></button>'", "icPick(T_IC.edit) + '<span>Outro</span></button>",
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

    def test_cada_opcao_da_casa_com_o_seu_desenho(self):
        """1.144.0 (a revisão final): em Interesses, as seis opções tinham o mesmo coração; em Restrições e Nunca mostrar, o
        mesmo sinal."""
        mapa = re.search(r"var IC_TAG = \{(.*?)\};\n", self.p, re.S).group(1)
        desenho = dict(re.findall(r"(\w+):('<[^']*'|IC_PICK\.\w+)", mapa))
        interesses = re.findall(r"'(\w+)'", re.search(r"var INTERESSES = \[([^\]]*)\]", self.p).group(1))
        nunca = re.findall(r"'(\w+)'", re.search(r"var NUNCA = \[([^\]]*)\]", self.p).group(1))
        restr = re.findall(r"\{id:'(\w+)'", re.search(r"var RESTR = \[(.*?)\];", self.p).group(1))
        self.assertEqual((len(interesses), len(nunca), len(restr)), (6, 6, 4))
        for grupo in (interesses, nunca, restr):
            self.assertEqual(len({desenho[k] for k in grupo}), len(grupo), grupo)


if __name__ == "__main__":
    unittest.main()
