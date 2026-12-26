"""Base dos testes visuais do EconomIA: lojas falsas, dados preparados pela busca de verdade, o servidor do add-on
num processo e o Chromium do Playwright. Cada teste é um script: python3 tests/e2e/ec_lista.py

- check(cond, texto) imprime PASS ou FAIL (o run.sh falha com qualquer FAIL ou Traceback)
- as capturas vão para $E2E_TMP/shots (sem E2E_TMP, uma pasta temporária)
- png_codigo() desenha um código de barras EAN-13/EAN-8 num PNG, sem biblioteca de imagem
"""
import asyncio
import json
import os
import random
import socket
import struct
import subprocess
import sys
import tempfile
import time
import zlib

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))  # tests/, para o apoio.py

from apoio import APP, CEP, LojasFalsas, categoria, ean13, porta_livre, prod, servidor  # noqa: E402,F401
from ha_falso import Erro, HAFalso, estado  # noqa: E402,F401

# a cobertura da tela (tools/cobertura_tela.py): com COBERTURA_TELA=<pasta>, o tests/cobertura_tela.py (igual nos apps em
# Python da família) liga a medida do V8 em cada página que o teste abre (a API assíncrona do Playwright também).
# Sem a variável, nada muda.
if os.environ.get("COBERTURA_TELA"):
    import cobertura_tela  # noqa: E402,F401 (o ligar() dele lê a variável)

TMP = os.environ.get("E2E_TMP") or tempfile.mkdtemp(prefix="economia-e2e-")
SHOTS = os.path.join(TMP, "shots")
os.makedirs(SHOTS, exist_ok=True)

_passou, _falhou = 0, []


def check(cond, texto):
    global _passou
    print(("PASS " if cond else "FAIL ") + " ".join(str(texto).split()), flush=True)
    if cond:
        _passou += 1
    else:
        _falhou.append(texto)


def resumo():
    print(f"{_passou} checks passed" if not _falhou else f"{len(_falhou)} FAILED, {_passou} passed", flush=True)


def shot(pg, nome, **kw):
    return pg.screenshot(path=os.path.join(SHOTS, nome + ".png"), **kw)


class App:
    """Lojas falsas + dados + servidor do add-on. Use com `with App(...) as app:`; app.url é o endereço da página.
    ha=HAFalso() liga o Home Assistant falso (IA, listas, fala para texto); servicos=True aponta o mapa, o Brave, o
    Instagram, a Shopee e os sites de encartes para as lojas falsas; env: variáveis a mais para o servidor."""

    def __init__(self, config, buscar=True, preparar=None, antes=None, ha=None, servicos=False, env=None):
        self.config, self.buscar, self.preparar, self.antes = config, buscar, preparar, antes
        self.ha, self.servicos, self.env_extra = ha, servicos, env or {}

    def __enter__(self):
        self.lojas = LojasFalsas().__enter__()
        if self.ha:
            self.ha.__enter__()
        if self.preparar:
            self.preparar(self.lojas)
        S, self.pasta, self.log = servidor(self.lojas.env())
        self.S = S
        S.gravar_config(dict(self.config))
        if self.antes:  # o que o teste quer pronto antes da busca (vocabulário, segredos…)
            self.antes(S)
        if self.buscar:  # a busca de verdade, contra as lojas falsas, grava o ofertas.json que a página mostra
            S.mesclar_resultado(S.busca_direta(S.ler_config()), S.ler_config(), completa=True)
            S.grava_vocab()
        self.porta = porta_livre()
        env = dict(os.environ, OFERTAS_DATA=self.pasta, OFERTAS_PORT=str(self.porta), OFERTAS_ALLOW_ALL="1",
                   OFERTAS_MEDIA=os.path.join(self.pasta, "media"), OFERTAS_SHARE=os.path.join(self.pasta, "share"), OFERTAS_HA_API="http://127.0.0.1:9/api",
                   OFERTAS_HA_WS="ws://127.0.0.1:9/websocket", SUPERVISOR_TOKEN="", OFERTAS_ESPERA_COTA="0", OFERTAS_SYNC_SEG="3600")
        env.update(self.lojas.env_servicos() if self.servicos else self.lojas.env())
        if self.ha:
            env.update(self.ha.env())
        env.update(self.env_extra)
        self.saida = open(os.path.join(TMP, f"servidor-{self.porta}.log"), "w")
        self.proc = subprocess.Popen([sys.executable, os.path.join(APP, "server.py")], env=env, stdout=self.saida, stderr=subprocess.STDOUT)
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", self.porta), 0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        self.url = f"http://127.0.0.1:{self.porta}/"
        return self

    def __exit__(self, *a):
        self.proc.terminate()
        self.proc.wait(10)
        self.saida.close()
        if self.ha:
            self.ha.__exit__()
        self.lojas.__exit__()

    def _salvo(self, nome):
        for _ in range(20):  # no Windows, abrir o arquivo bem na hora em que o servidor o troca dá «acesso negado»: lê de novo
            try:
                return self.S.ler_json(os.path.join(self.pasta, nome), {})
            except PermissionError:
                time.sleep(0.05)
        return self.S.ler_json(os.path.join(self.pasta, nome), {})

    def config_salva(self):
        return self._salvo("config.json")

    def ofertas_salvas(self):
        return self._salvo("ofertas.json")

    def api(self, metodo, caminho, corpo=None):
        """Um pedido direto à API do servidor (para preparar o cenário ou conferir)."""
        import json
        import urllib.request
        req = urllib.request.Request(self.url + caminho.lstrip("/"), method=metodo, data=json.dumps(corpo).encode() if corpo is not None else None,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read() or b"null")


async def espera(pg, js, ms=8000):
    """Espera uma condição na página (sem sleep fixo), até 8 s; quem espera a busca nas lojas passa um tempo maior."""
    await pg.wait_for_function(js, timeout=ms)


CONFIG_ABAS = ("integracoes", "casa", "dados", "aparencia", "opcoes")  # 1.98.0: a Casa é uma aba das Configurações


async def salvo(app, cond, s=8):
    """Espera o servidor gravar: a tela muda na hora, e o arquivo, um pouco depois (mais ainda com o computador ocupado)."""
    for _ in range(int(s * 10)):
        try:
            if cond(app.config_salva()):
                return True
        except Exception:  # noqa: BLE001 (o que se espera ainda não está lá)
            pass
        await asyncio.sleep(0.1)
    return False


async def abrir_mais(pg, onde, computador=False):
    """Mais é um menu (1.3.0): abre Mais pela barra de baixo (no computador, pela lateral) e a linha da tela (casa, lojas,
    config ou sobre). Uma aba de Configurações (integracoes, dados, aparencia, opcoes) abre Configurações nessa aba.
    1.134.0: no computador, a Reposição abre pela barra lateral (ela sai do Mais); 1.135.0: os Gráficos e o Relatório também."""
    if computador and onde in ("reposicao", "graficos", "relatorio"):
        await pg.click(f'#lado [data-lado="{onde}"]')
        return
    await pg.click('#lado [data-lado="mais"]' if computador else '.tabbar [data-view="mais"]')
    # vindo de outra tela de Mais, a entrada dela no histórico é desfeita (history.back): espera antes de abrir a nova
    await espera(pg, "() => !(history.state && history.state.tela) && !document.getElementById('maisMenu').hidden")
    tela = "config" if onde in CONFIG_ABAS else onde
    await pg.click(f'#maisMenu [data-mais="{tela}"]')
    if tela == "config":
        await pg.click("#aba-" + onde)


async def abrir_fontes(pg, *quais):
    """1.153.0: em Integrações, abre o Mais fontes de preço, que nasce fechado, e as linhas pedidas ("shopee", "ali", "serp",
    "google", "brave", "ml" e "insta"); sem nenhuma, todas as que estão à vista."""
    if await pg.get_attribute("#h-fontes", "aria-expanded") == "false":
        await pg.click("#h-fontes")
    for f in quais or ("shopee", "ali", "serp", "google", "brave", "ml", "insta"):
        b = pg.locator(f'#fontes [data-fonte="{f}"] > .agrupar-l')
        if await b.is_visible() and await b.get_attribute("aria-expanded") == "false":
            await b.click()


NOVO_ABERTO = "() => { const i = document.querySelector('#jnCorpo #novoItem'); return !!(i && i.getClientRects().length); }"


async def novo_item(pg):
    """1.108.0: o Adicionar é a janela Novo item: o + de baixo (no computador, o Adicionar do alto). Aberta, fica."""
    if await pg.evaluate(NOVO_ABERTO):
        return
    await pg.locator('#tabAdd:visible, [data-acao="adicionar"]:visible').first.click()
    await espera(pg, NOVO_ABERTO)


async def adicionar(pg, nome, onde=None, outro=False):
    """Abre o Novo item (se fechado), escreve o nome e toca no Adicionar (outro: no Adicionar e abrir outro)."""
    await novo_item(pg)
    if onde is not None:
        await pg.click(f'#novoSetorEsc [data-v="{onde}"]')  # 1.109.0: o Onde comprar em botões
    await pg.fill("#novoItem", nome)
    await pg.click("#addOutro" if outro else "#addOk")


# as abas (1.144.0): o papel, a altura, quantas têm ícone e se todas cabem inteiras na barra
ABAS = """(sel) => { const t = document.querySelector(sel), bs = [...t.querySelectorAll('button')], r = t.getBoundingClientRect();
  return {papel: [t.getAttribute('role'), bs[0].getAttribute('role')], marcadas: bs.filter((b) => b.getAttribute('aria-selected') === 'true').length,
    alto: Math.round(r.height), icones: bs.filter((b) => b.querySelector('svg') && b.querySelector('svg').getBoundingClientRect().width > 0).length, letra: getComputedStyle(bs[0]).fontSize,
    cabe: t.scrollWidth <= t.clientWidth + 1 && bs.every((b) => b.scrollWidth <= b.clientWidth + 1 && b.getBoundingClientRect().right <= r.right + 1)}; }"""


# os recolhidos (1.144.0): a seta cinza de 18 px no fim da linha (aberto, para baixo; fechado, para o lado), sem o triângulo no começo,
# com pelo menos 40 px de altura e a letra de 15 px
DOBRAS = """(sel) => [...document.querySelectorAll(sel)].filter((d) => d.getClientRects().length).map((d) => { const s = d.querySelector(':scope > summary'), a = getComputedStyle(s, '::after'), b = getComputedStyle(s, '::before').content,
    gira = a.transform === 'none' || a.transform === 'matrix(1, 0, 0, 1, 0, 0)' ? 0 : -90, r = s.getBoundingClientRect(), c = getComputedStyle(s);
  return [s.textContent.trim().slice(0, 30), (b === 'none' || b === 'normal') && !/[\\u25b8\\u25be]/.test(s.textContent) && a.width === '18px' && a.content !== 'none' && gira === (d.open ? 0 : -90)
    && r.height >= 40 && c.fontSize === '15px' && c.fontWeight === '500']; })"""


async def abre_acoes(raiz):
    """1.144.0: as Ações de uma oferta ou de uma loja (o botão que mostra os outros embaixo): `raiz` é a página ou a linha; vale
    a primeira. Aberta, fica."""
    b = raiz.locator(".abre-acoes").first
    if await b.get_attribute("aria-expanded") == "false":
        await b.click()


# todos os avisos desde o ouve_avisos: um que chega sozinho («Ofertas atualizadas») pode passar por cima do que o teste espera
OUVE_AVISOS = """() => { const t = document.getElementById('toast'), diz = () => (t.querySelector('.toast-m') || t).textContent.replace(/\\s+/g, ' ').trim();
  if (window._olhoAvisos) window._olhoAvisos.disconnect(); window._avisos = [];
  window._olhoAvisos = new MutationObserver(() => window._avisos.push(diz())); window._olhoAvisos.observe(t, {childList: true, characterData: true, subtree: true}); }"""


async def ouve_avisos(pg):
    """Antes do toque: guarda daqui em diante a frase de cada aviso."""
    await pg.evaluate(OUVE_AVISOS)


async def avisou(pg, frase, s=8):
    """Espera a frase entre os avisos desde o ouve_avisos. Devolve ela, ou a lista do que apareceu (para o FAIL dizer)."""
    vistos = []
    for _ in range(int(s * 10)):
        vistos = await pg.evaluate("() => window._avisos || []")
        if frase in vistos:
            return frase
        await asyncio.sleep(0.1)
    return vistos


async def fecha_janela(pg):
    """O X da janela aberta; o «Salvar as mudanças?», se vier, descarta. Espera a entrada dela sair do histórico."""
    if await pg.locator("#janela").is_hidden():
        return
    await pg.click("#jnX")
    if await pg.locator("#sairJn").is_visible():
        await pg.click("#sairDescartar")
    await espera(pg, "() => document.getElementById('janela').hidden && !(history.state && history.state.janela)")


# 1.79.2: o mesmo toque antes do fill de um Locator (o pg.fill, no pagina)
from playwright.async_api import Locator as _Locator  # noqa: E402

_loc_fill = _Locator.fill


async def _fill_com_toque(self, valor, **kw):
    try:
        await self.dispatch_event("pointerdown", {"pointerType": "touch"}, timeout=kw.get("timeout"))
    except Exception:
        pass
    return await _loc_fill(self, valor, **kw)


_Locator.fill = _fill_com_toque


async def pagina(p, largura=390, altura=844, escuro=True, args=None, permissoes=None, toque=True, agrupar="nenhum", sem_csp=False, abertos=False, alto=True):
    """sem_csp: a página sem a CSP do app (o bypass_csp do Playwright), só para os testes da cobertura (o por_dentro): o
    window.ECO_T lê o escopo da página com o eval, que o script-src da 1.94.13 recusa. Os outros visuais abrem com a CSP.
    abertos: as Ações (1.130.1) e as Outras opções (1.131.1) de cada item da lista já abertas, como a pessoa que tocou nelas
    (o app lembra até sair), para os testes de outras partes do cartão.
    alto: o Agrupar por, o Ver como e o Filtros das Lojas já abertos, como a pessoa que tocou neles (1.144.0: na primeira vez
    nascem fechados no celular); alto=False é a primeira vez (o primeira_vez do ec_agrupar)."""
    b = await p.chromium.launch(args=args or [])
    ctx = await b.new_context(viewport={"width": largura, "height": altura}, device_scale_factor=2,
                              color_scheme="dark" if escuro else "light", has_touch=toque, permissions=permissoes or [],
                              accept_downloads=True, bypass_csp=sem_csp)
    ctx.set_default_timeout(8000)  # um clique ou uma leitura que não acha o que procura desiste em 8 s, não nos 30 s do Playwright
    # 1.57.0: a Minha lista começa agrupada (Onde comprar ou Loja); os testes de outras partes olham a lista de sempre
    # (Agrupar por Nenhum), a menos que escolham outra coisa (o ec_agrupar passa agrupar=None)
    if agrupar is not None:
        await ctx.add_init_script("try{var k='ofertas-bairro:ui',u=JSON.parse(localStorage.getItem(k))||{};if(!('agrupar' in u)){u.agrupar=%s;localStorage.setItem(k,JSON.stringify(u));}}catch(e){}" % json.dumps(agrupar))
    if alto:
        await ctx.add_init_script("try{var k='ofertas-bairro:ui',u=JSON.parse(localStorage.getItem(k))||{};['agruparFechado','verFechado','repAgruparFechado','lojasFiltrosFechado','relFiltrosFechado']"
                                  ".forEach(function(x){if(!(x in u))u[x]=false;});localStorage.setItem(k,JSON.stringify(u));}catch(e){}")
    if abertos:
        await ctx.add_init_script("new MutationObserver(function(){document.querySelectorAll('#wish details.i-acoes-det:not([open]),#wish details.i-outras:not([open])')"
                                  ".forEach(function(d){d.open=true;});}).observe(document,{childList:true,subtree:true});")
    pg = await ctx.new_page()
    # 1.79.2: no celular, o tecladoCalmo só deixa o app pôr o foco num campo depois do toque nele (nada abre o teclado
    # sozinho); o pg.fill dos testes põe o foco sem tocar, então ele toca antes, como a pessoa faz
    _fill = pg.fill

    async def fill(seletor, valor, **kw):
        try:
            await pg.dispatch_event(seletor, "pointerdown", {"pointerType": "touch"}, timeout=kw.get("timeout"))
        except Exception:
            pass  # o campo que não está na tela: o fill de sempre diz por quê
        return await _fill(seletor, valor, **kw)
    pg.fill = fill
    pg.erros = []
    pg.on("pageerror", lambda e: pg.erros.append(str(e)))
    return b, pg


# ---------- código de barras em PNG (cinza, 8 bits), sem PIL ----------
_L = ["0001101", "0011001", "0010011", "0111101", "0100011", "0110001", "0101111", "0111011", "0110111", "0001011"]
_G = ["".join("1" if c == "0" else "0" for c in x)[::-1] for x in _L]
_R = ["".join("1" if c == "0" else "0" for c in x) for x in _L]
_P = ["LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG", "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL"]


def bits_ean(c):
    if len(c) == 8:
        return "101" + "".join(_L[int(x)] for x in c[:4]) + "01010" + "".join(_R[int(x)] for x in c[4:]) + "101"
    b = "101" + "".join((_L if _P[int(c[0])][i] == "L" else _G)[int(x)] for i, x in enumerate(c[1:7])) + "01010"
    return b + "".join(_R[int(x)] for x in c[7:]) + "101"


def png_codigo(codigo, modulo=4, altura=160, girar=0, borrar=0, ruido=0.0, luz=True, fundo=(900, 640), semente=1):
    """PNG com o código no meio de um fundo maior. girar: 0, 90 ou 180; borrar: raio da média; ruido: fração de pontos."""
    rnd = random.Random(semente)
    bits = bits_ean(codigo)
    w_cod = (len(bits) + 22) * modulo
    W, H = fundo
    img = [[150 + (60 * x // W if luz else 0) for x in range(W)] for _ in range(H)]
    x0, y0 = (W - w_cod) // 2, (H - altura - 20) // 2
    for y in range(y0 - 10, y0 + altura + 20):
        for x in range(x0, x0 + w_cod):
            img[y][x] = 250
    for i, b in enumerate(bits):
        if b == "1":
            for y in range(y0, y0 + altura):
                for x in range(x0 + (11 + i) * modulo, x0 + (12 + i) * modulo):
                    img[y][x] = 20
    if borrar:
        r = borrar
        for y in range(H):
            linha, acc = img[y], []
            s = sum(linha[:r])
            for x in range(W):
                if x + r < W:
                    s += linha[x + r]
                if x - r - 1 >= 0:
                    s -= linha[x - r - 1]
                n = min(W - 1, x + r) - max(0, x - r) + 1
                acc.append(s // n)
            img[y] = acc
    if ruido:
        for _ in range(int(W * H * ruido)):
            img[rnd.randrange(H)][rnd.randrange(W)] = rnd.randint(0, 255)
    if girar == 180:
        img = [linha[::-1] for linha in img[::-1]]
    elif girar == 90:
        img = [list(c) for c in zip(*img[::-1])]
    H, W = len(img), len(img[0])
    cru = b"".join(b"\x00" + bytes(linha) for linha in img)

    def bloco(tipo, dados):
        return struct.pack(">I", len(dados)) + tipo + dados + struct.pack(">I", zlib.crc32(tipo + dados) & 0xFFFFFFFF)
    return b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 0, 0, 0, 0)) + bloco(b"IDAT", zlib.compress(cru, 6)) + bloco(b"IEND", b"")
