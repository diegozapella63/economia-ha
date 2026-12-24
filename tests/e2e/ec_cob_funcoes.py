# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): as funções da página que nenhum teste chamava.
# Pelo window.ECO_T (por_dentro.py), as contas puras são chamadas direto e conferidas; os eventos (toque, tecla, mudança)
# vão para os elementos de verdade; com a rede cortada, os avisos de falha. Nomes, lojas e preços inventados.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, check, pagina, resumo
from por_dentro import por_dentro

CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Arroz de Exemplo 5kg"}]}

# o estado estranho que o normaliza limpa: os pets numa lista, a lista pronta com os comprados, o folheto, o desconto
ESTRANHO = {
    "perfil": {"pets": ["cachorro", "zebra"], "interesses": ["pet"], "restricoes": ["lactose"], "nunca": ["alcool"]},
    "cotidiano": {"mercado": ["Mercado Azul"], "farmacia": ["Farmácia Exemplo"]},
    "listas": [{"id": "semanal", "nome": "Compra semanal", "comprados": ["arroz", "", 3]}],
    "online": {"entrega_sim": ["merc-azul", "", None]},
    "lojas": {"folhetos": [{"nome": "Folheto Exemplo"}, {}]},
    "descontos": {"merc-azul": {"pct": 5, "como": "Cartão"}, "outra": {"pct": 90}},
    "roteiro": {"listas": ["semanal", "semanal", "nao-existe"]},
}


async def main():
    with App(CFG, buscar=False) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)

            # -- contas puras
            n = await pg.evaluate("(c) => ECO_T.normaliza(c)", ESTRANHO)
            check(n["perfil"]["pets"] == {"cachorro": 1, "gato": 0, "outros": 0}, f"os pets numa lista: só os que existem ({n['perfil']['pets']})")
            check(n["listas"][0]["comprados"] == ["arroz"], "os comprados da lista pronta: só os textos")
            check(n["online"]["entrega_sim"] == ["merc-azul"], "as lojas que entregam: só os textos")
            check([f["nome"] for f in n["lojas"]["folhetos"]] == ["Folheto Exemplo"], "os folhetos sem nome saem")
            check(list(n["descontos"]) == ["merc-azul"], "o desconto fora de 0,5 a 50% sai")
            check(n["roteiro"]["listas"] == ["semanal"], f"o roteiro: a repetida e a que não existe saem ({n['roteiro']['listas']})")
            dois = await pg.evaluate("(c) => ECO_T.normaliza(c).roteiro.listas", {**ESTRANHO, "listas": ESTRANHO["listas"] + [{"id": "mensal", "nome": "Compra mensal"}], "roteiro": {"listas": ["semanal", "mensal"]}})
            check(dois == [], f"o roteiro com duas listas fica sem nenhuma ({dois})")
            tag = await pg.evaluate("[ECO_T.tagPrincipal({tags: ['alimentos', 'bebe']}), ECO_T.tagPrincipal({tags: ['alimentos']}), ECO_T.tagPrincipal({})]")
            check(tag[0] == "bebe" and tag[1] is None and tag[2] is None, f"tagPrincipal: a das que nunca aparecem primeiro ({tag})")
            msgs = await pg.evaluate("""['NotAllowedError', 'NotFoundError', 'NotReadableError', 'NoApi', 'Outro'].map((n) => ECO_T.erroMicrofone({name: n}))""")
            check(msgs[0].startswith("O microfone está bloqueado") and msgs[1] == "Não achei um microfone neste aparelho." and len(set(msgs)) == 5,
                  "erroMicrofone: uma frase para cada erro")
            alvo = await pg.evaluate("""(() => { const s = ECO_T.estado, A = ECO_T.ALVO; s.perfil.interesses = ['pet']; s.perfil.restricoes = ['lactose'];
              s.perfil.nunca = ['alcool']; s.cotidiano.mercado = ['M']; s.cotidiano.farmacia = ['F'];
              return [A.pInt(), A.pRestr(), A.pNunca(), A.dMercado(), A.dFarmacia()]; })()""")
            check(alvo == [["pet"], ["lactose"], ["alcool"], ["M"], ["F"]], "ALVO: a lista de cada campo do perfil")
            nome = await pg.evaluate("""(async () => { const m = ECO_T.MODO; ECO_T.MODO = 'exemplo';
              try { return await ECO_T.nomeDoItem('Arroz de Exemplo 5kg'); } finally { ECO_T.MODO = m; } })()""")
            check(nome == "Arroz de Exemplo", f"nomeDoItem na prévia: só sai o tamanho ({nome})")
            # 1.144.0 (a revisão final: o «Detergente… perfume de limão» e o abacaxi ganhavam uma maçã): o desenho é o da
            # palavra que vem primeiro no nome, e cada fruta tem a dela
            DESENHOS = {"Detergente líquido perfume de limão": "🧽", "Desinfetante lavanda e limão": "🧹", "Suco de laranja": "🧃", "Refrigerante de laranja 2 L": "🥤",
                        "Bolo de cenoura": "🍰", "Ração para gatos sabor frango": "🐾", "Sabonete de aveia": "🧴", "Chocolate ao leite": "🍫", "Pão de queijo": "🍞",
                        "Abacaxi": "🍍", "Banana prata": "🍌", "Limão taiti": "🍋", "Uva sem semente": "🍇", "Maçã gala": "🍎", "Laranja pera": "🍊", "Morango": "🍓",
                        "Lenço umedecido": "🍼", "Água sanitária": "🧹", "Água de coco": "🥥", "Água mineral": "💧", "Creme de leite": "🥛", "Creme dental": "🪥",
                        "Cápsulas de café": "☕", "Leite UHT integral": "🥛", "Peito de frango": "🍗", "Vela Flor": "🛒"}
            ic = await pg.evaluate("(ns) => ns.map((n) => ECO_T.iconeItem(n).replace(/<[^>]+>/g, ''))", list(DESENHOS))
            ruins = {n: v for n, v in zip(DESENHOS, ic) if v != DESENHOS[n]}
            check(not ruins, f"iconeItem: o desenho da palavra que vem primeiro no nome ({ruins})")
            cancel = await pg.evaluate("(() => { const g = {iv: setInterval(() => {}, 1000)}; ECO_T.GravadorSimulado.prototype.cancel.call(g); return true; })()")
            check(cancel, "GravadorSimulado.cancel para o relógio")

            # -- a rede cortada: o aviso ao Inventário não quebra a tela
            await pg.route("**/api/reposicao/comprado", lambda r: r.abort())
            await pg.evaluate("ECO_T.repAvisaInventario('Arroz de Exemplo', 30)")
            await pg.evaluate("ECO_T.repAvisaInventario('', 0)")
            await pg.wait_for_timeout(300)
            check(not erros, f"o aviso sem rede não dá erro ({erros})")

            # -- os eventos que nenhum teste mandava
            fez = await pg.evaluate("""(() => {
              const ev = (id, tipo, init) => { const e = document.getElementById(id); if (!e) return id; e.dispatchEvent(tipo === 'keydown' ? new KeyboardEvent('keydown', {bubbles: true, ...init}) : new Event(tipo, {bubbles: true})); return ''; };
              document.dispatchEvent(new Event('touchcancel'));
              return [ev('cmpCancel', 'click'), ev('memBuscaX', 'click'), ev('cfgBuscaIn', 'input'), ev('cfgBuscaX', 'click'), ev('syncAcabando', 'change'),
                ev('repCadaTit', 'keydown', {key: 'Enter'}), ev('wish', 'keydown', {key: 'Enter'}), ev('chatArqs', 'click'),
                ev('encPrev', 'click'), ev('cupLista', 'click'), ev('pCaes', 'change')].filter(Boolean); })()""")
            check(fez == [], f"os elementos existem ({fez})")
            await pg.wait_for_timeout(400)
            check(not erros, f"nenhum erro na tela ({erros})")
            await pg.evaluate("ECO_T.toast('Aviso de exemplo')")
            await pg.wait_for_timeout(7300)
            check(await pg.locator("#toast").is_hidden(), "o aviso some sozinho depois de 7 s")
            await b.close()
    resumo()


asyncio.run(main())
