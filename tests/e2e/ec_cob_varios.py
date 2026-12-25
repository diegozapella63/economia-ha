# A cobertura da tela (o PADROES.md: "o minimo para tudo deve ser 95%"): caminhos pequenos de várias funções que os outros
# testes não passam: a validade de um cupom, o Abrir na loja de uma oferta vista numa página geral (a busca do site da loja
# ou o Google só no site), os pets da casa, o Copiar do atalho, o salvar (o servidor que recusa, que junta o que chegou do
# Home Assistant, sem conexão e sem o armazenamento do aparelho), o acompanhar de uma loja sem dados, ligar um marketplace
# e as palavras do Nunca mostrar. Pelo window.ECO_T (por_dentro.py); lojas, itens e valores inventados.
import asyncio
from datetime import datetime, timedelta, timezone

from playwright.async_api import async_playwright

from base_e2e import CEP, App, categoria, check, pagina, resumo
from por_dentro import por_dentro

HOJE = (datetime.now(timezone.utc) - timedelta(hours=3)).date()
D = lambda n: (HOJE + timedelta(days=n)).isoformat()  # noqa: E731

OFERTAS = {"versao": 2, "gerado_em": "2026-11-02T10:00:00-03:00", "categorias": [
    categoria("mercados", [("merc-azul", "Mercado Azul", 0.8)]),
    categoria("online", [("onl-exemplo", "Loja Online Exemplo", None), ("onl-ifood", "iFood · Mercado Exemplo", None, {"regional": True})])], "lista": []}
CFG = {"cep": CEP, "raio_km": 5, "categorias": ["mercados", "online"], "lista": [{"produto": "Arroz de Exemplo"}]}

# o fetch do api/config troca pelo que se pede: {ok: false}, um JSON ou cair
SALVA = """async (modo) => { const T = ECO_T, f0 = window.fetch, t = document.getElementById('toast'); await quieto();
  window.fetch = (u, o) => { if (String(u).indexOf('api/config') < 0) return f0(u, o);
    if (modo === 'cai') return Promise.reject(new TypeError('Failed to fetch'));
    if (modo === 'recusa') return Promise.resolve({ok: false, json: () => Promise.resolve({})});
    const cfg = JSON.parse(JSON.stringify(T.estado));
    if (modo === 'junta') cfg.lista.push({produto: 'Feijão de Exemplo'});
    if (modo === 'sem-rev') cfg.rev = 'x';
    return Promise.resolve({ok: true, json: () => Promise.resolve({config: cfg, mesclado: modo === 'junta'})}); };
  t.hidden = true; t.textContent = '';
  try { await T.salvar(modo === 'sem-rev' ? false : 'Pronto'); await dorme(50); }
  finally { window.fetch = f0; }
  return [t.hidden ? '' : t.textContent, T.estado.lista.map((x) => x.produto)]; }"""


async def main():
    with App(CFG, buscar=False, antes=lambda S: S.gravar_json(S.OFERTAS, OFERTAS)) as app:
        async with async_playwright() as p:
            b, pg = await pagina(p, sem_csp=True)
            erros = []
            pg.on("pageerror", lambda e: erros.append(str(e)))
            await por_dentro(pg, app.url)

            # -- a validade de um cupom
            v = await pg.evaluate("(ds) => [{status: 'testar'}, {status: 'login'}, {}].concat(ds.map((d) => ({valido_ate: d}))).map((c) => ECO_T.validade(c).t)",
                                  [D(0), D(1), D(3)])
            check(v == ["Não confirmado", "Sem data de validade", "Sem data de validade", "Vence hoje", "Vence em 1 dia", "Vence em 3 dias"], f"a validade ({v})")

            # -- o Abrir na loja de uma oferta vista na página de ofertas
            lk = await pg.evaluate("""() => { const T = ECO_T, o = {rede: 'merc-azul', produto: 'Café de Exemplo · 500 g', fonte: 'https://azul.exemplo/ofertas'};
              const sem = T.linkOferta(o); T.BUSCAS_SITE = {[T.chaveLoja('Mercado Azul')]: 'https://azul.exemplo/busca?q={}'};
              const com = T.linkOferta(o); T.BUSCAS_SITE = {};
              return [sem, com, T.paginaGeral('nao e um endereco'), T.paginaGeral('https://azul.exemplo/produto/cafe-123')]; }""")
            check(lk[0]["url"].startswith("https://www.google.com/search?q=site%3Aazul.exemplo%20Caf") and lk[0]["achado"] is False, f"no Google, só no site ({lk[0]})")
            check(lk[1] == {"url": "https://azul.exemplo/busca?q=Caf%C3%A9%20de%20Exemplo", "achado": False}, f"na busca do site ({lk[1]})")
            check(lk[2:] == [True, False], f"a página geral ({lk[2:]})")

            pets = await pg.evaluate("ECO_T.descrevePets({cachorro: 1, gato: 2, outros: 0})")
            check(pets.startswith("1 ") and " e 2 " in pets, f"os pets ({pets})")

            # -- o Copiar do atalho: copiou, recusou ou sem a área de transferência
            cp = await pg.evaluate("""async () => { ECO_T.pintaAtalho('/app/economia_exemplo'); const r = [], t = document.getElementById('toast');
              for (const w of [() => Promise.resolve(), () => Promise.reject(new Error('não')), () => { throw new Error('sem'); }]) {
                Object.defineProperty(navigator, 'clipboard', {value: {writeText: w}, configurable: true});
                t.hidden = true; document.getElementById('opAtalhoCopiar').click(); await dorme(60); r.push(t.textContent); }
              return r; }""")
            check(cp == ["Caminho copiado", "Toque e segure no texto para copiar", "Toque e segure no texto para copiar"], f"o Copiar ({cp})")

            # -- o salvar
            r = await pg.evaluate(SALVA, "recusa")
            check(r[0] == "Não consegui salvar. Tente de novo.", f"o servidor recusou ({r})")
            r = await pg.evaluate(SALVA, "cai")
            check(r[0] == "Sem conexão. A mudança vai quando a conexão voltar.", f"sem conexão ({r})")  # 1.144.0: a mudança espera a rede
            r = await pg.evaluate(SALVA, "sem-rev")
            check(r[0] == "", f"sem aviso ({r})")
            r = await pg.evaluate(SALVA, "junta")
            check(r[0] == "Salvo, junto com o que chegou do Home Assistant" and "Feijão de Exemplo" in r[1], f"junto com o que chegou ({r})")
            loc = await pg.evaluate("""async () => { const T = ECO_T, s0 = Storage.prototype.setItem, t = document.getElementById('toast');
              T.MODO = 'exemplo'; Storage.prototype.setItem = () => { throw new Error('cheio'); };
              try { t.hidden = true; await T.salvar(); return t.textContent; } finally { Storage.prototype.setItem = s0; T.MODO = 'addon'; } }""")
            check(loc == "Salvo só até fechar a página", f"sem o armazenamento do aparelho ({loc})")

            # -- acompanhar: a rede sem loja (a gêmea vale), a online sem dados, o raio do online, ligar um marketplace
            ac = await pg.evaluate("""() => { const T = ECO_T;
              T.G['merc-gemea'] = {nome: 'Mercado Azul', cat: 'mercados'}; T.G['merc-orfa'] = {nome: 'Mercado Sumido', cat: 'mercados'};
              T.G['onl-solta'] = {nome: 'Loja Solta', cat: 'online'};
              const r = [T.acompanha('merc-gemea'), T.acompanha('merc-orfa'), T.acompanha('onl-solta'), T.raioDe('onl-exemplo') > 0];
              ['merc-gemea', 'merc-orfa', 'onl-solta'].forEach((k) => delete T.G[k]);
              T.estado.online.mercados_entrega = false;
              T.setAcompanha('onl-ifood', true);
              r.push(T.estado.online.marketplaces.indexOf('ifood') >= 0, T.estado.online.mercados_entrega);
              T.setAcompanha('onl-ifood', false);
              r.push(T.estado.online.marketplaces.indexOf('ifood') >= 0);
              return r; }""")
            check(ac == [True, False, True, True, True, True, False], f"acompanhar ({ac})")

            # -- o Nunca mostrar
            nu = await pg.evaluate("""() => { const T = ECO_T, n0 = T.estado.perfil.nunca_produtos; T.estado.perfil.nunca_produtos = ['', 'energ'];
              const r = [T.termoNunca({produto: 'Energético de Exemplo'}), T.termoNunca({}), T.palavraDe('12 kg 5 L'), T.palavraDe('')];
              T.estado.perfil.nunca_produtos = n0; return r; }""")
            check(nu == ["energ", None, "12", ""], f"o Nunca mostrar ({nu})")

            check(not erros, f"nenhum erro na tela ({erros})")
            await b.close()


asyncio.run(main())
resumo()
