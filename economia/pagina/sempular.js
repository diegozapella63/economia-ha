/* O título do cartão que fecha ou abre fica no mesmo lugar da tela (o dono: "se eu clico em expandir, o scroll sobe e some o
   uso da ia, tendo que ir no scroll de novo, pq? parece um bug geral nos apps"). O modelo é o _semPular da CronologIA 1.209.5.

   Arquivo igual no ResolvIA, no MemorIA e no EconomIA. Sem exportar nada: num app com módulos, `import "./sempular.js"`; numa
   página comum, <script src="sempular.js">. Os dois põem window.semPular, e o app chama no toque do título:

     semPular.segurar(titulo)   antes de fechar ou abrir o cartão (guarda onde o título está na tela)
     semPular.acertar()         depois (e o arquivo acerta de novo nos dois quadros seguintes e a cada rolagem)

   No meio da página, o que muda fica abaixo do título e nada se mexe. No fim da página, fechar um cartão encurta a página, e
   o navegador corta a rolagem: o título desce. Aí entra a folga embaixo da caixa que rola (o padding de baixo), só o que
   falta para o título voltar ao lugar. O título fica preso por 1 s (o que chega depois, como os dados ou um desenho do app,
   também é acertado); depois, a folga que ficou abaixo da tela sai, e sai também quando a pessoa rola para cima. A roda, o
   dedo na tela e um toque em outro lugar soltam o título na hora. No Abrir tudo e no Fechar tudo, que tocam em todos os
   títulos de uma vez, vale o primeiro: o botão fica no lugar. */
(() => {
  if (window.semPular) return;
  const PRESO_MS = 1000;
  let s = null; // o título preso: {el, y0, ate, p}
  let folga = null; // {p, c, alvo, base, px}: a caixa que rola, quem leva o padding, quem avisa a rolagem
  let lote = false;
  let soltaT = 0;

  const ehPagina = (p) => p === document.scrollingElement || p === document.documentElement || p === document.body;
  /** A caixa que rola em volta do título, atravessando o Shadow DOM dos apps em Lit; sem nenhuma, a página. */
  function caixaDe(el) {
    for (let n = el; n; ) {
      n = n.parentElement || (n.parentNode && n.parentNode.host) || null;
      if (!n || ehPagina(n)) break;
      const o = getComputedStyle(n).overflowY;
      if ((o === "auto" || o === "scroll") && n.scrollHeight > n.clientHeight) return n;
    }
    return document.scrollingElement || document.documentElement;
  }
  const alvoDe = (p) => (ehPagina(p) ? window : p);
  const preso = () => !!s && s.el.isConnected && performance.now() <= s.ate;

  function poeFolga(p, px) {
    if (folga && folga.p !== p) tiraFolga();
    if (!folga) {
      const c = ehPagina(p) ? document.body : p;
      folga = { p, c, alvo: alvoDe(p), base: parseFloat(getComputedStyle(c).paddingBottom) || 0, px: 0 };
      folga.alvo.addEventListener("scroll", aoRolar, { passive: true });
    }
    folga.px = Math.max(0, Math.round(px));
    if (folga.px) folga.c.style.paddingBottom = `${folga.base + folga.px}px`;
    else tiraFolga();
  }
  function tiraFolga() {
    if (!folga) return;
    folga.c.style.removeProperty("padding-bottom");
    if (!(s && s.alvo === folga.alvo)) folga.alvo.removeEventListener("scroll", aoRolar);
    folga = null;
  }
  /** A parte da folga que ficou abaixo da tela sai (o que está à vista não se mexe); com o título preso, fica. */
  function apara() {
    if (!folga || preso()) return;
    const p = folga.p;
    const abaixo = Math.floor(p.scrollHeight - p.clientHeight - p.scrollTop);
    if (abaixo > 0) poeFolga(p, folga.px - abaixo);
  }
  function solta() {
    if (!s) return;
    if (s.alvo !== (folga && folga.alvo)) s.alvo.removeEventListener("scroll", aoRolar);
    s = null;
    clearTimeout(soltaT);
    apara();
  }
  /** Rola a caixa para o título voltar ao lugar de quando foi tocado; no fim da página, com a folga que falta. */
  function acertar() {
    if (!s) return;
    if (!preso()) return solta();
    const d = Math.round(s.el.getBoundingClientRect().top - s.y0);
    if (Math.abs(d) < 2) return;
    const p = s.p;
    const falta = p.scrollTop + d - (p.scrollHeight - p.clientHeight);
    if (falta > 0) poeFolga(p, (folga && folga.p === p ? folga.px : 0) + falta);
    p.scrollTop += d;
  }
  function aoRolar() {
    acertar();
    apara();
  }
  function segurar(el) {
    if (!el || !el.getBoundingClientRect || lote) return;
    lote = true;
    queueMicrotask(() => (lote = false));
    if (s) solta();
    const p = caixaDe(el);
    s = { el, y0: el.getBoundingClientRect().top, ate: performance.now() + PRESO_MS, p, alvo: alvoDe(p) };
    s.alvo.addEventListener("scroll", aoRolar, { passive: true });
    clearTimeout(soltaT);
    soltaT = setTimeout(solta, PRESO_MS + 50);
    requestAnimationFrame(() => {
      acertar();
      requestAnimationFrame(acertar);
    });
  }
  for (const ev of ["wheel", "touchmove", "pointerdown"]) window.addEventListener(ev, () => s && solta(), { capture: true, passive: true });
  window.semPular = { segurar, acertar, solta, _estado: () => ({ s, folga }) };
})();
