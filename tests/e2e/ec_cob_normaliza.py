# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os caminhos do normaliza, a limpeza do que chega
# do servidor ou de um arquivo importado, que nenhum teste passava: as listas prontas com o ícone, os itens com tudo o que
# um item pode ter, o histórico, os descontos, o roteiro com o carro e a Reposição. Pelo window.ECO_T (por_dentro.py);
# nomes, lojas e valores inventados.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, check, pagina, resumo
from por_dentro import por_dentro

CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados"], "lista": [{"produto": "Arroz de Exemplo 5kg"}]}


async def main():
    with App(CFG, buscar=False) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)

            # nada (ou não um objeto): tudo de início
            vazio = await pg.evaluate("[ECO_T.normaliza(null), ECO_T.normaliza('texto')]")
            for v in vazio:
                check(v["lista"] == [] and v["raio_km"] == 2 and v["roteiro"]["paradas"] == 2 and v["cotidiano"]["estoque"] == "normal",
                      "sem configuração: os valores de início")
            check(vazio[0]["categorias"] == await pg.evaluate("ECO_T.D.categorias.map((x) => x.id)"), "sem categorias: as de início")

            icone, setor = await pg.evaluate("[ECO_T.ICONES_LISTA[0], Object.keys(ECO_T.SETORES)[0]]")
            n = await pg.evaluate("(c) => ECO_T.normaliza(c)", {
                "categorias": ["mercados"],
                "sync": {"ativo": True, "entidade": "todo.compras_exemplo", "enviar_novos": False},
                "listas": [None, {"id": "Com Espaço", "nome": "Ruim"}, {"id": "sem-nome", "nome": "   "},
                           {"id": "semanal", "nome": "Compra semanal", "icone": icone}, {"id": "mensal", "nome": "Compra mensal", "icone": "nao-existe"}],
                "lista": ["Feijão de Exemplo", {"produto": ""}, {"compras": []},
                          {"produto": "Café de Exemplo", "origem": "ha", "similares": 1, "ean": "7891234567895", "qtd": 3, "setor": setor,
                           "desde": "2026-01-02T10:00:00-03:00", "listas": ["semanal", "semanal", "nao-existe"],
                           "escolha": {"rede": "merc-azul", "q": "x", "obs": "Pacote", "sim": 1}},
                          {"produto": "Sal de Exemplo", "origem": "outro", "ean": "123", "setor": "nao-existe", "desde": "2026-01-02",
                           "listas": ["nao-existe"], "escolha": {"q": 2}}],
                "historico": [None, {"compras": []},
                              {"produto": "Óleo de Exemplo", "compras": ["2026-01-01", "ontem"], "ean": "12345678", "similares": True, "setor": setor, "saiu": "2026-02-01"},
                              {"produto": "Açúcar de Exemplo", "ean": "1", "similares": "sim", "setor": "nao-existe"}],
                "perfil": {"nunca_produtos": ["   ", "Leite de Exemplo"]},
                "cotidiano": {"estoque": "bastante", "avisar": "dia"},
                "descontos": {"vazio": None},
                "roteiro": {"paradas": "muitas", "escopo": "acabando", "online": False, "listas": ["semanal"],
                            "carro": {"ligado": True, "km_l": 50, "combustivel": "etanol", "litro": 5.5}},
                "cor": "verde", "cor_dia": True, "usar_ia": False, "sensores": True, "correria": True,
                "opcoes": {"listas": True, "folhetos": False},
                "reposicao": [None, {"nome": "   "},
                              {"id": "abcd1", "nome": "Filtro de Exemplo", "cada": 400, "unidade": "semana", "desde": "2026-01-01", "origem": "cronologia"},
                              {"id": "x", "nome": "Gás de Exemplo", "cada": 10, "unidade": "mes", "origem": "outro"},
                              {"nome": "Ração de Exemplo", "cada": 7, "origem": "inventario"}],
                "repor": {"cronologia": True},
            })
            check(n["sync"] == {"ativo": True, "entidade": "todo.compras_exemplo", "enviar_novos": False, "enviar_acabando": True}, f"sync ({n['sync']})")
            check(n["categorias"] == ["mercados", "online"], "quem já usava ganha a aba Online")
            check([(x["id"], x.get("icone")) for x in n["listas"]] == [("semanal", icone), ("mensal", None)], f"listas: o id e o nome valem; o ícone só dos conhecidos ({n['listas']})")
            prods = [i["produto"] for i in n["lista"]]
            check(prods == ["Feijão de Exemplo", "Café de Exemplo", "Sal de Exemplo"], f"os itens sem produto saem ({prods})")
            cafe, sal = n["lista"][1], n["lista"][2]
            check(cafe["origem"] == "ha" and cafe["similares"] is True and cafe["ean"] == "7891234567895" and cafe["qtd"] == 3 and cafe["setor"] == setor
                  and cafe["desde"].startswith("2026-01-02T") and cafe["listas"] == ["semanal"]
                  and cafe["escolha"] == {"rede": "merc-azul", "q": None, "obs": "Pacote", "sim": True}, f"o item com tudo ({cafe})")
            check(all(sal.get(k) is None for k in ("origem", "ean", "setor", "desde", "listas", "escolha")), f"o item com o que não vale ({sal})")
            h = n["historico"]
            check([x["produto"] for x in h] == ["Óleo de Exemplo", "Açúcar de Exemplo"] and h[0]["compras"] == ["2026-01-01"] and h[0]["ean"] == "12345678"
                  and h[0]["similares"] is True and h[0]["setor"] == setor and all(h[1].get(k) is None for k in ("ean", "similares", "setor")),
                  f"o histórico ({h})")
            check(n["perfil"]["nunca_produtos"] == ["Leite de Exemplo"], "nunca: o texto vazio sai")
            check(n["cotidiano"]["estoque"] == "bastante" and n["cotidiano"]["avisar"] == "dia", "o cotidiano")
            check(n["descontos"] == {}, "o desconto sem nada sai")
            ro = n["roteiro"]
            check(ro["paradas"] == 2 and ro["escopo"] == "acabando" and ro["online"] is False and ro["listas"] == ["semanal"], f"o roteiro ({ro})")
            check(ro["carro"] == {"ligado": True, "km_l": 10, "combustivel": "etanol", "litro": 5.5}, f"o carro: o consumo fora de 3 a 40 volta a 10 ({ro['carro']})")
            check(n["cor"] == "verde" and n["cor_dia"] is True and n["usar_ia"] is False and n["sensores"] and n["correria"], "as chaves da casa")
            check(n["opcoes"]["listas"] is True and n["opcoes"]["folhetos"] is False, "as opções")
            rep = n["reposicao"]
            check([r["nome"] for r in rep] == ["Filtro de Exemplo", "Gás de Exemplo", "Ração de Exemplo"], f"a Reposição sem nome sai ({rep})")
            check(rep[0]["id"] == "abcd1" and rep[0]["cada"] == 30 and rep[0]["unidade"] == "semana" and rep[0]["desde"] == "2026-01-01" and rep[0]["origem"] == "cronologia",
                  f"cada fora de 1 a 365 volta a 30 ({rep[0]})")
            check(rep[1]["id"].startswith("r1") and rep[1]["cada"] == 10 and rep[1]["unidade"] == "mes" and "origem" not in rep[1] and len(rep[1]["desde"]) == 10,
                  f"o id que não vale ganha um; sem o desde, hoje ({rep[1]})")
            check(rep[2]["unidade"] == "dia" and rep[2]["origem"] == "inventario", f"sem a unidade, dia ({rep[2]})")
            check(n["repor"] == {"cronologia": True, "inventario": False}, "as chaves da Reposição")
            car = await pg.evaluate("(c) => ECO_T.normaliza(c).roteiro.carro", {"roteiro": {"carro": "não é um objeto"}})
            check(car == {"ligado": False, "km_l": 10, "combustivel": "gasolina", "litro": None}, f"o carro que não é um objeto: o de início ({car})")

            # -- repParecido (o Comprei hoje acha o item da Reposição pelo nome igual ou parecido)
            par = await pg.evaluate("""(() => { const P = ECO_T.repParecido, L = ['Filtro de Água', 'Filtro de água grande', 'Ração de Gato', 'Sabão'];
              return [P('filtro de agua', L), P('', L), P('Filtro', L), P('Filtro de água grande azul', L), P('Ração de Cachorro', L), P('Detergente', L), P('Sabão em pó', ['', 'Sabão'])]; })()""")
            check(par[0] == "Filtro de Água", f"repParecido: o nome igual, sem acento nem maiúscula ({par[0]})")
            check(par[1] is None, "repParecido: sem palavras, nada")
            check(par[2] == "Filtro de Água", f"repParecido: as palavras dele dentro das do outro, o de menos diferença ({par[2]})")
            check(par[3] == "Filtro de água grande", f"repParecido: as palavras do outro dentro das dele ({par[3]})")
            check(par[4] is None and par[5] is None, f"repParecido: a outra palavra ou outra coisa, nada ({par[4:6]})")
            check(par[6] == "Sabão", f"repParecido: o nome vazio da lista fica de fora ({par[6]})")

            # -- precoLitro (o custo do deslocamento: o litro escrito ou a média da ANP)
            litro = await pg.evaluate("""(() => { const c = ECO_T.estado.roteiro.carro, comb = ECO_T.COMB, r = [];
              c.litro = 6.1; r.push(ECO_T.precoLitro());
              c.litro = null; c.combustivel = 'etanol'; ECO_T.COMB = {produtos: [{produto: 'gasolina', media: 6.3}, {produto: 'etanol', media: 4.2}]}; r.push(ECO_T.precoLitro());
              c.combustivel = 'diesel'; r.push(ECO_T.precoLitro());
              ECO_T.COMB = null; r.push(ECO_T.precoLitro());
              ECO_T.COMB = comb; return r; })()""")
            check(litro == [{"v": 6.1, "anp": False}, {"v": 4.2, "anp": True}, None, None], f"precoLitro ({litro})")

            # -- as medidas (o tamanho, o preço por unidade e o nome da unidade)
            med = await pg.evaluate("""(() => { const T = ECO_T, L = {unidade: 'L'}, K = {unidade: 'kg'}, U = {unidade: 'un'}, R = {unidade: 'un', rotulo: 'rolo'}, M = {unidade: 'm'};
              return [T.medidaTxt(0.5, L), T.medidaTxt(0.25, K), T.medidaTxt(2, R), T.medidaTxt(1, R), T.medidaTxt(1, U), T.medidaTxt(3, U), T.medidaTxt(2, M), T.medidaTxt(2, L),
                T.porUn(10, 2, U), T.porUn(10, 4, R), T.porUn(9, 3, K),
                T.nomeUn(R), T.nomeUn(U), T.nomeUn(L), T.nomeUn(K), T.nomeUn(M)].map((s) => s.replace(/\\u00a0/g, ' ')); })()""")
            check(med == ["500 ml", "250 g", "2 rolos", "1 rolo", "1 unidade", "3 unidades", "2 m", "2 L",
                          "R$ 5,00 por unidade", "R$ 2,50 por rolo", "R$ 3,00/kg",
                          "rolo", "unidade", "litro", "quilo", "metro"], f"as medidas ({med})")

            # -- decisaoOnline: na loja ou pedir online
            dec = await pg.evaluate("""(() => { const T = ECO_T, G = T.G; G['onl-exemplo'] = {nome: 'Loja Online Exemplo', cat: 'online'}; G['merc-exemplo'] = {nome: 'Mercado Exemplo', cat: 'mercados'};
              const loja = (v) => ({id: 'merc-exemplo', v, online: false}), net = (v, x) => Object.assign({id: 'onl-exemplo', v, online: true, frete: 0}, x || {});
              const D = (r, p, dc) => { const d = document.createElement('div'); d.innerHTML = T.decisaoOnline(r, p, dc); return d.textContent.replace(/\\u00a0/g, ' '); };
              return [
                D({}, [loja(10)]),
                D({}, [net(9, {prazo: 0, obs: 'Pacote econômico'})]),
                D({dias: 2, media: 30}, [loja(10), net(8, {prazo: 5})]),
                D({dias: 2}, [loja(10), net(8, {prazo: 5})]),
                D({}, [loja(10), net(8, {carrinho: true})]),
                D({dias: 20}, [loja(10), net(8, {prazo: 1})]),
                D({}, [loja(10), net(12, {carrinho: true})]),
                D({}, [loja(10), net(12, {frete: 4})]),
                D({}, [loja(10), net(12)]),
                D({}, [loja(10), net(12, {prazo: 3})], {online: false, porBase: 9, id: 'merc-exemplo', como: 'Pacote 5 kg', porUn: 9, un: 'quilo', q0: 1}),
                D({}, [loja(10), net(12, {prazo: 3})], {online: true, porBase: 9})]; })()""")
            check(dec[0] == "", "sem online, nada")
            check("Só online" in dec[1] and "chega hoje · Pacote econômico" in dec[1], f"só online, chega hoje ({dec[1]})")
            check("Compra na loja agora" in dec[2] and "chega depois de acabar. Na próxima, peça até" in dec[2], f"chega depois de acabar ({dec[2]})")
            check("Compra na loja agora" in dec[3] and "Na próxima" not in dec[3] and "chega em 5 dias" in dec[3], f"sem o ritmo, sem a próxima ({dec[3]})")
            check("Confira o frete" in dec[4] and "antes do frete, que só aparece no carrinho" in dec[4], f"o frete no carrinho ({dec[4]})")
            check("Compensa pedir" in dec[5] and "Economiza R$ 2,00 pedindo online. Peça até" in dec[5] and "chega em 1 dia" in dec[5], f"compensa pedir ({dec[5]})")
            check("Mesmo antes do frete, o online sai R$ 2,00 mais caro" in dec[6], f"mais caro antes do frete ({dec[6]})")
            check("Com o frete de R$ 4,00, o online sai R$ 2,00 mais caro." in dec[7], f"mais caro com o frete ({dec[7]})")
            check("Mesmo com frete grátis" in dec[8], f"mais caro com frete grátis ({dec[8]})")
            check(dec[9].startswith("Compra na loja") and "Avulso online: R$ 12,00" in dec[9] and "Pacote 5 kg na Mercado Exemplo sai R$ 9,00 por quilo" in dec[9],
                  f"o tamanho maior na loja vence o avulso online ({dec[9]})")
            check("Avulso online: R$ 12,00" in dec[10] and "chega em 3 dias" in dec[10], f"o avulso online, com o tamanho maior online ({dec[10]})")

            # -- linhaOferta: o que a linha de uma oferta diz (o frete, o prazo, o vendedor, o importado, o menu de esconder)
            of = await pg.evaluate("""(() => { const T = ECO_T, G = T.G; G['onl-exemplo'] = {nome: 'Loja Online Exemplo', cat: 'online'};
              const txt = (h) => { const d = document.createElement('div'); d.innerHTML = h; return d.textContent.replace(/\\u00a0/g, ' '); };
              const o = (x) => Object.assign({rede: 'onl-exemplo', produto: 'Café de Exemplo 500 g', preco_oferta: 15, fonte: 'https://loja.exemplo/cafe'}, x);
              const r = [txt(T.linhaOferta(o({frete: 5, prazo_dias: 0, vendedor: 'Exemplo Ltda', importado: true}), null)),
                txt(T.linhaOferta(o({frete: 0, prazo_dias: 1, vendedor: 'Exemplo Ltda', oficial: true}), null)),
                txt(T.linhaOferta(o({frete_carrinho: true, prazo_dias: 4, preco_normal: 20, tipo: 'promo'}), null))];
              const a = o({produto: 'Biscoito de Exemplo', tags: ['bebe']}), id = T.idOf(a), m0 = T.menuAberto, t0 = T.termoAberto;
              T.menuAberto = id; T.termoAberto = null; r.push(txt(T.linhaOferta(a, null)));
              T.termoAberto = id; r.push(T.linhaOferta(a, null).includes('termo-form'));
              T.menuAberto = m0; T.termoAberto = t0;
              r.push(T.idOf({rede: 'x', produto: 'y'}), T.idOf({id: 'z'}), T.precoDaOferta({preco_oferta: '10', frete: 2}), T.precoDaOferta({preco_oferta: 10}));
              return r; })()""")
            check("Frete R$ 5,00" in of[0] and "Chega hoje" in of[0] and "Vendido por Exemplo Ltda" in of[0] and "Importado" in of[0], f"a oferta com frete ({of[0]})")
            check("Frete grátis" in of[1] and "Chega em 1 dia" in of[1] and "Loja oficial" in of[1], f"a oferta com frete grátis ({of[1]})")
            check("Frete no carrinho" in of[2] and "Chega em 4 dias" in of[2] and "R$ 20,00" in of[2], f"a oferta com o frete no carrinho ({of[2]})")
            check("Só esta oferta" in of[3] and "Nunca “" in of[3] and "Cancelar" in of[3], f"o menu de esconder ({of[3]})")
            check(of[4] is True, "o Nunca com a palavra para trocar")
            check(of[5:] == ["x|y", "z", 12, 10], f"idOf e precoDaOferta ({of[5:]})")

            # -- blocoComparar: o Comparar preço de uma oferta
            cmp = await pg.evaluate("""(() => { const T = ECO_T, C = T.COMP, o = {rede: 'onl-exemplo', produto: 'Café de Exemplo', preco_oferta: 15};
              const txt = (h) => { const d = document.createElement('div'); d.innerHTML = h; return [d.textContent.replace(/\\u00a0/g, ' '), d.querySelectorAll('li.barato').length, d.querySelectorAll('a.i-chip').length, d.querySelectorAll('[title]').length]; };
              C.c1 = {em: '2026-01-05T12:00:00-03:00', precos: [{loja: 'Mercado A', preco: 12, equivale: 12, quantidade: 0.5, unidade: 'kg', fonte: 'https://a.exemplo/cafe', obs: 'Pacote'}, {loja: 'Mercado B', preco: 14, equivale: 14, carrinho: true}]};
              C.c2 = {precos: [{loja: 'Mercado A', preco: 12, equivale: 12}]};
              C.c3 = {em: new Date().toISOString(), precos: [{loja: 'Mercado C', preco: 18, equivale: 18}]};
              C.c4 = {precos: []};
              const r = ['c1', 'c2', 'c3', 'c4', 'nenhum'].map((k) => txt(T.blocoComparar(o, k)));
              ['c1', 'c2', 'c3', 'c4'].forEach((k) => delete C[k]); return r; })()""")
            check(cmp[0][0].startswith("Mais barato em 2 lojas · 05/01") and cmp[0][1:] == [2, 1, 1] and "500 g" in cmp[0][0] and "+ frete" in cmp[0][0], f"mais barato em 2 lojas, com o dia ({cmp[0]})")
            check(cmp[1][0].startswith("Mais barato em outra loja"), f"mais barato em outra loja ({cmp[1]})")
            check(cmp[2][0].startswith("Menor preço entre 2 lojas") and "·" not in cmp[2][0].split("Mercado")[0], f"o menor, de hoje sem o dia ({cmp[2]})")
            check(cmp[3][0] == "Não achei em outras lojas", f"nada nas outras ({cmp[3]})")
            check(cmp[4][0] == "", "sem comparar, nada")
            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


if __name__ == "__main__":
    asyncio.run(main())
    resumo()
