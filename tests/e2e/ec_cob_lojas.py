# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): os caminhos do pintaLojas (Mais › Lojas) que os
# outros testes não passam: a loja longe que você acompanha e a que não, a loja sem localização, o encarte do Instagram, o
# folheto e o encarte lido do site, a loja adicionada por você (com e sem a IA), os marketplaces que a busca ainda não
# trouxe (com e sem fonte de preço), o Só sem fonte, o Procurar sem nada e a aba Online antes da primeira busca com ela.
# Pelo window.ECO_T (por_dentro.py); lojas, endereços e sites inventados.
import asyncio

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

MERC = categoria("mercados", [
    ("merc-azul", "Mercado Azul", 0.8, {"endereco": "Rua Exemplo, 10", "site": "https://azul.exemplo", "fontes": ["Mapa", "Site", "Instagram", "Folheto", "Encarte"],
                                       "instagram": "https://www.instagram.com/azul.exemplo", "instagram_ate": "2026-12-10", "encarte_auto": True,
                                       "folheto": True, "folheto_ate": "2026-12-12", "preco_fonte": {"como": "ia", "em": "2026-11-01T10:00:00-03:00"}}),
    ("merc-verde", "Mercado Verde", 9.0, {"preco_fonte": {"como": "site"}}),
    ("merc-roxo", "Mercado Roxo", 12.0, {"preco_fonte": {"como": "site"}}),
    ("merc-cinza", "Mercado Cinza", None, {"fontes": []}),
    ("merc-ponto", "Mercado Ponto", None, {"lat": -23.5, "lon": -46.6, "fontes": [], "instagram": "https://www.instagram.com/ponto.exemplo", "folheto": True})])
MERC["fontes_mkt"] = {}
ONL = categoria("online", [("onl-exemplo", "Loja Online Exemplo", None)])
ONL["fontes_mkt"] = {"rappi": {"como": "nenhum"}, "ifood": {"como": "ia"}}
OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [MERC, ONL], "lista": []}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "online"], "lista": [{"produto": "Arroz de Exemplo"}],
       "lojas": {"manter": ["merc-verde"], "adicionar": [{"categoria": "mercados", "nome": "Mercado Novo Exemplo", "site": "https://novo.exemplo"},
                                                          {"categoria": "mercados", "nome": "Mercado Sem Site"}]},
       "online": {"marketplaces": ["ifood", "rappi"]}}

# pinta as Lojas com o que se pede e devolve o texto da lista (e se as abas aparecem)
PINTA = """(o) => { const T = ECO_T, antes = {aba: T.ui.lojasAba, ia: T.estado.usar_ia, sem: T.SO_SEM_FONTE, termo: T.TERMO_LOJA, cats: T.D.categorias, ecats: T.estado.categorias};
  if (o.cats) T.estado.categorias = o.cats;
  if ('aba' in o) T.ui.lojasAba = o.aba;
  if ('ia' in o) T.estado.usar_ia = o.ia;
  if ('sem' in o) T.SO_SEM_FONTE = o.sem;
  if ('termo' in o) T.TERMO_LOJA = o.termo;
  if (o.semOnline) T.D.categorias = T.D.categorias.filter((c) => c.id !== 'online');
  if (o.so) T.D.categorias = T.D.categorias.map((c) => c.id !== o.so ? c : Object.assign({}, c, {lojas: c.lojas.filter((l) => l.preco_fonte && l.preco_fonte.como === 'site')}));
  try { T.pintaLojas();
    return {txt: document.getElementById('lojasCats').textContent.replace(/\\u00a0/g, ' '), abas: [...document.querySelectorAll('#lojasAbas button')].map((b) => b.textContent),
            abasOcultas: document.getElementById('lojasAbas').hidden};
  } finally { T.ui.lojasAba = antes.aba; T.estado.usar_ia = antes.ia; T.SO_SEM_FONTE = antes.sem; T.TERMO_LOJA = antes.termo; T.D.categorias = antes.cats; T.estado.categorias = antes.ecats; }
}"""


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)
            pinta = lambda **o: pg.evaluate(PINTA, o)  # noqa: E731

            # -- a aba dos mercados (a aba guardada que não existe: a primeira)
            m = await pinta(aba="nao-existe")
            t = m["txt"]
            check("Mais longe, mas você acompanha" in t and "Mais longe que 5 km" in t, f"as lojas longe ({t[:300]})")
            check("Encarte do Instagram até 10/12" in t and "Encarte lido do site azul.exemplo" in t and "Folheto da semana até 12/12" in t,
                  f"o Instagram, o encarte do site e o folheto ({t[:600]})")
            check("Folheto da semana" in t.split("Mercado Ponto")[1] and "Mercado Cinza" not in t, "o folheto sem data; a loja sem localização vai para Online")
            check(m["abas"] == ["Mercados", "Online"] and not m["abasOcultas"], f"as abas ({m['abas']})")

            # -- a aba Online: os marketplaces que a busca ainda não trouxe, as sem localização dos mercados
            o = await pinta(aba="online")
            t = o["txt"]
            check("iFood" in t and "Rappi" in t and "Entrega no seu CEP" in t and "Amazon" in t and "Você não acompanha" not in t, f"os marketplaces, o desmarcado sem a frase (1.126.2) ({t[:500]})")
            check("Mercados sem localização" in t and "Mercado Cinza" in t, f"os mercados sem localização em Online ({t[-500:]})")
            check("Mercado Novo Exemplo" in t and "o encarte de novo.exemplo é lido a cada busca" in t and "entra na próxima busca" in t,
                  f"as adicionadas por você, com a IA ({t[-400:]})")
            o2 = await pinta(aba="online", ia=False)
            check("Sem fonte de preço" in o2["txt"], "sem a IA, o marketplace sem fonte")
            check("Adicionada por você" in o2["txt"] and "entra na próxima busca" not in o2["txt"], "sem a IA, a adicionada sem a busca")
            # só os sem fonte de preço, em Online
            o3 = await pinta(aba="online", sem=True, ia=False)
            check("Rappi" in o3["txt"] and "iFood" in o3["txt"], f"só sem fonte: os marketplaces sem fonte ({o3['txt'][:300]})")
            o4 = await pinta(aba="online", sem=True, ia=True)
            check("Rappi" in o4["txt"] and "iFood" not in o4["txt"], f"só sem fonte, com a IA: o iFood tem fonte ({o4['txt'][:300]})")

            # -- procurar pelo nome
            p1 = await pinta(termo="azul")
            check("Mercado Azul" in p1["txt"] and "Mercado Verde" not in p1["txt"], "procurando, só o nome")
            p2 = await pinta(termo="nao existe nada")
            check("Nada com esse nome. Tente outra palavra." in p2["txt"], f"procurando sem nada ({p2['txt']})")
            p3 = await pinta(termo="novo")
            check("Mercado Novo Exemplo" in p3["txt"], f"procurando a adicionada ({p3['txt'][:200]})")

            # -- só as sem fonte, numa aba em que todas têm
            q = await pinta(aba="mercados", sem=True, so="mercados", semOnline=True)
            check(q["txt"] == "Todas as lojas têm fonte de preço.", f"todas com fonte ({q['txt']})")
            # a aba Online antes da primeira busca com ela
            n = await pinta(aba="online", semOnline=True)
            check(n["abas"] == ["Mercados", "Online"], f"a aba Online antes da busca ({n['abas']})")
            # sem a categoria Online: as sem localização na aba delas
            n2 = await pinta(aba="mercados", semOnline=True, cats=["mercados"])
            check("Mercados sem localização" in n2["txt"] and "Mercado Cinza" in n2["txt"] and n2["abasOcultas"], f"sem Online, na aba delas ({n2['txt'][-300:]})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
