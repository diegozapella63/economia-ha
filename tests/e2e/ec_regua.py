# A régua da família (tests/regua.py) no EconomIA: cada tela com nomes de 60 letras, em 320, 390 e 1280 px, nos dois temas.
import datetime, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from regua import Regua
from base_e2e import CEP, CONFIG_ABAS, App

HOJE = datetime.date.today()
DIA = lambda n: (HOJE + datetime.timedelta(days=n)).isoformat()  # noqa: E731
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "farmacias"], "lista": [{"produto": "Café Sol 500 g"}, {"produto": "Leite integral 1 L"}],
       "reposicao": [{"id": "aaaa1", "nome": "Ração Rex", "cada": 30, "unidade": "dia", "desde": DIA(-10)}, {"id": "bbbb2", "nome": "Sabão Coral", "cada": 2, "unidade": "semana", "desde": DIA(-20)}]}
TOCA = "(a) => { const L = [...document.querySelectorAll(a)], b = L.find((x) => x.getClientRects().length) || L[0]; if (!b) throw new Error('sem ' + a); b.click(); }"


def clica(*alvos):
    def ir(pg):
        for a in alvos:
            pg.evaluate(TOCA, a)
            pg.wait_for_timeout(300)
    return ir


vista = lambda v: clica(f'.tabbar [data-view="{v}"], #lado [data-lado="{v}"]')  # noqa: E731
mais = lambda t: clica('.tabbar [data-view="mais"], #lado [data-lado="mais"]', f'#maisMenu [data-mais="{t}"]')  # noqa: E731
aba = lambda a: clica('.tabbar [data-view="mais"], #lado [data-lado="mais"]', '#maisMenu [data-mais="config"]', f"#aba-{a}")  # noqa: E731
NOMES = {"integracoes": "Integrações", "casa": "Casa", "dados": "Dados", "aparencia": "Aparência", "opcoes": "Opções"}
TELAS = [("Agora", vista("lista")), ("Ofertas", vista("ofertas")), ("Roteiro", vista("roteiro")), ("Mais", vista("mais")), ("Lojas", mais("lojas")), ("Reposição", mais("reposicao")), ("Combustível", mais("combustivel")), ("Gráficos", mais("graficos")),
         ("Relatório", mais("relatorio")), ("Sobre", mais("sobre"))] + [(NOMES[a], aba(a)) for a in CONFIG_ABAS]

with App(CFG, buscar=True) as app:
    erros = Regua(app.url, TELAS, pronto=":is(.tabbar, #lado):visible", fora=["Ana", "Beto"], aceitos=[
        (r"^toque: .*uso-bar", "as 7 barras do Uso da IA dividem a largura do celular de 320 px"),
        (r"^(toque|encostado): .*picks\.dias", "os 7 dias da semana dividem a largura do celular"),
    ]).medir()
for e in erros:
    print("FAIL " + e)
print(f"{len(erros)} FAILED" if erros else "1 checks passed")
sys.exit(1 if erros else 0)
