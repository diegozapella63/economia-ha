"""O window.ECO_T dos testes da cobertura da tela (ec_cob_*.py): qualquer função ou variável de dentro do script da página
pelo nome (ECO_T.estado, ECO_T.pintaLista(), ECO_T.MODO = ...), sem mexer na página. O depurador do Chromium para na linha
do `var ctrl` (antes do fetch do api/estado, com todas as funções já declaradas), e o Proxy é criado ali dentro: o eval
enxerga o escopo da página. É o Run.por_dentro do InventarIA. Só nos testes."""
import asyncio
import re
import urllib.request

MARCA = "var ctrl = window.AbortController ? new AbortController() : null;"

ECO_T = """window.ECO_T = new Proxy({}, {
  get: (_, k) => { if (typeof k !== 'string' || !/^[A-Za-z_$][\\w$]*$/.test(k) || k === 'then') return undefined;
    try { return eval(k); } catch (e) { return undefined; } },
  set: (_, k, v) => { if (/^[A-Za-z_$][\\w$]*$/.test(k)) eval(k + ' = v'); return true; },
}), true"""

# pequenas ajudas na página: dorme(ms), quieto(), clica(sel, ms) e txt(sel). O quieto espera a página acabar de gravar: o aviso de um
# salvar() vem com a resposta do servidor, que numa máquina lenta chegava na medida da ação seguinte. Quem limpa e lê o #toast chama
# antes de limpar e outra vez antes de ler
AJUDAS = """() => {
  window.dorme = (ms) => new Promise((r) => setTimeout(r, ms));
  window.quieto = async () => { for (let i = 0; i < 500 && window.ECO_T && (ECO_T.GRAVANDO || (ECO_T.FILA || []).length); i++) await dorme(20); };
  window.clica = async (sel, ms = 150) => { const e = typeof sel === 'string' ? document.querySelector(sel) : sel; if (!e) return false; e.click(); await dorme(ms); return true; };
  window.txt = (sel) => { const e = document.querySelector(sel); return e ? e.textContent.replace(/\\s+/g, ' ').trim() : null; };
  return true;
}"""


async def por_dentro(pg, url, espera_js="() => !!document.querySelector('.tabbar')"):
    """Abre a página em `url` com o window.ECO_T e as ajudas (a página vem do pagina(p, sem_csp=True): o eval do ECO_T)."""
    with urllib.request.urlopen(url, timeout=20) as r:
        html = r.read().decode("utf-8")
    linha = next(i for i, l in enumerate(html.split("\n")) if l.strip() == MARCA)
    cdp = await pg.context.new_cdp_session(pg)
    parou = asyncio.Event()
    quadro = {}

    def pausa(ev):
        quadro["id"] = ev["callFrames"][0]["callFrameId"]
        parou.set()
    cdp.on("Debugger.paused", pausa)
    await cdp.send("Debugger.enable")
    base = re.escape(url.split("?")[0].split("#")[0])
    bp = await cdp.send("Debugger.setBreakpointByUrl", {"urlRegex": "^" + base + r"(\?.*)?(#.*)?$", "lineNumber": linha})
    ida = asyncio.ensure_future(pg.goto(url))
    await asyncio.wait_for(parou.wait(), 15)
    res = await cdp.send("Debugger.evaluateOnCallFrame", {"callFrameId": quadro["id"], "expression": ECO_T})
    if res.get("exceptionDetails"):
        raise RuntimeError(f"ECO_T: {res['exceptionDetails']}")
    await cdp.send("Debugger.removeBreakpoint", {"breakpointId": bp["breakpointId"]})
    await cdp.send("Debugger.resume")
    await ida
    await cdp.send("Debugger.disable")
    await cdp.detach()
    await pg.wait_for_function(espera_js, timeout=15000)
    await pg.wait_for_timeout(600)
    await pg.evaluate(AJUDAS)
