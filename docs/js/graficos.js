// Gráficas SVG mínimas y sin dependencias: líneas, barras agrupadas, puntos por categoría y mapa de calor.
// Todas tienen capa de información al pasar el cursor. Los colores salen de variables CSS (--c1, --c2, --c3...).
(() => {
  const NS = 'http://www.w3.org/2000/svg';
  const el = (t, a = {}, padre) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); if (padre) padre.appendChild(e); return e; };
  const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const ticks = (a, b, n = 5) => {
    if (a === b) { a -= 1; b += 1; }
    const p0 = (b - a) / n, m = 10 ** Math.floor(Math.log10(p0)), f = p0 / m;
    const p = (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * m, out = [];
    for (let x = Math.ceil(a / p - 1e-9) * p; x <= b + 1e-9; x += p) out.push(+x.toFixed(10));
    return out;
  };
  // Las variables CSS no funcionan en atributos SVG: se resuelven a su valor actual
  const rc = (c) => { const m = /^var\((--[\w-]+)\)$/.exec(c || ''); return m ? css(m[1]) : c; };
  const resolver = (opc) => { (opc.series || []).forEach(s => { s.color = rc(s.color); }); return opc; };
  const num = (x, d) => window.fmt ? fmt(x, d) : (+x).toFixed(d);
  const dec = (x) => Math.abs(x) >= 100 ? 0 : Math.abs(x) >= 10 ? 1 : 2;

  function marco(cont, opc) {
    cont.innerHTML = ''; cont.classList.add('grafica');
    if (opc.titulo) { const h = document.createElement('h4'); h.textContent = opc.titulo; cont.appendChild(h); }
    if (opc.leyenda && (opc.leyenda.length > 1 || opc.leyendaSiempre)) {
      const l = document.createElement('div'); l.className = 'leyenda';
      const ic = (s) => s.forma || s.puntos || s.trazo ? `<svg width="22" height="12" viewBox="0 0 22 12" aria-hidden="true">${s.linea !== false && !s.soloPuntos ? `<line x1="1" x2="21" y1="6" y2="6" stroke="${rc(s.color)}" stroke-width="2"${s.trazo ? ` stroke-dasharray="${s.trazo}"` : ''}/>` : ''}${s.puntos ? (s.forma === 'rombo' ? `<path d="M11,1L16,6L11,11L6,6Z"` : s.forma === 'cuadro' ? `<rect x="7" y="2" width="8" height="8"` : s.forma === 'cruz' ? `<path d="M7,2L15,10M7,10L15,2"` : `<circle cx="11" cy="6" r="4"`) + ` fill="${s.hueco ? 'none' : rc(s.color)}" stroke="${rc(s.color)}" stroke-width="2"/>` : ''}</svg>` : `<i style="background:${s.color}"${s.hueco ? ' class="hueco"' : ''}></i>`;
      l.innerHTML = opc.leyenda.filter(s => !s.sinLeyenda).map(s => `<span>${ic(s)}${s.nombre}</span>`).join('');
      cont.appendChild(l);
    }
    const W = opc.ancho || (cont.closest('.dos, .multiples') ? 440 : 720), H = opc.alto || 260, m = { t: 12, r: 16, b: 42, l: 58, ...(opc.margen || {}) };
    const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': opc.titulo || 'gráfica' }, cont);
    const tip = document.createElement('div'); tip.className = 'tip'; tip.hidden = true; cont.appendChild(tip);
    return { svg, tip, W, H, m, iw: W - m.l - m.r, ih: H - m.t - m.b };
  }
  function ejes(f, sx, sy, xt, yt, opc) {
    const g = el('g', {}, f.svg);
    yt.forEach(v => { const y = sy(v);
      el('line', { x1: f.m.l, x2: f.W - f.m.r, y1: y, y2: y, class: 'rej' }, g);
      el('text', { x: f.m.l - 6, y: y + 4, 'text-anchor': 'end', class: 'eje' }, g).textContent = (opc.fy || ((x) => num(x, dec(yt[1] - yt[0]) ? 1 : 0)))(v); });
    xt.forEach(v => { const x = sx(v);
      el('text', { x, y: f.H - f.m.b + 16, 'text-anchor': 'middle', class: 'eje' }, g).textContent = (opc.fx || String)(v); });
    el('line', { x1: f.m.l, x2: f.W - f.m.r, y1: f.H - f.m.b, y2: f.H - f.m.b, class: 'base' }, g);
    if (opc.ex) el('text', { x: f.m.l + f.iw / 2, y: f.H - 6, 'text-anchor': 'middle', class: 'eje' }, g).textContent = opc.ex;
    if (opc.ey) el('text', { x: 14, y: f.m.t + f.ih / 2, 'text-anchor': 'middle', class: 'eje', transform: `rotate(-90 14 ${f.m.t + f.ih / 2})` }, g).textContent = opc.ey;
  }
  function mostrar(f, html, px, py) {
    f.tip.innerHTML = html; f.tip.hidden = false;
    const r = f.svg.getBoundingClientRect(), k = r.width / f.W, cw = f.tip.offsetWidth;
    let x = px * k + 12; if (x + cw > r.width) x = px * k - cw - 12;
    f.tip.style.left = Math.max(0, x) + 'px'; f.tip.style.top = (py * k + (f.svg.offsetTop || 0)) + 'px';
  }

  // Marcadores: círculo (por omisión), rombo, cuadro o cruz
  function marca(svg, forma, x, y, relleno, borde) {
    if (forma === 'rombo') return el('path', { d: `M${x},${y - 6}L${x + 6},${y}L${x},${y + 6}L${x - 6},${y}Z`, fill: relleno, stroke: borde, 'stroke-width': 2 }, svg);
    if (forma === 'cuadro') return el('rect', { x: x - 4.5, y: y - 4.5, width: 9, height: 9, fill: relleno, stroke: borde, 'stroke-width': 2 }, svg);
    if (forma === 'cruz') return el('path', { d: `M${x - 5},${y - 5}L${x + 5},${y + 5}M${x - 5},${y + 5}L${x + 5},${y - 5}`, stroke: borde, 'stroke-width': 2.4 }, svg);
    return el('circle', { cx: x, cy: y, r: 4.5, fill: relleno, stroke: borde, 'stroke-width': 2 }, svg);
  }
  // series: [{nombre, color, pts:[{x,y,...}], puntos:bool, ancho, forma, trazo, linea:false}]; refs: [{y, etq}]
  function lineas(cont, opc) {
    resolver(opc);
    const f = marco(cont, { ...opc, leyenda: opc.series });
    const todos = opc.series.flatMap(s => s.pts);
    if (!todos.length) { cont.insertAdjacentHTML('beforeend', '<p class="pend">sin datos</p>'); return; }
    const xs = todos.map(p => p.x), ys = todos.map(p => p.y).concat((opc.refs || []).map(r => r.y));
    const x0 = opc.xmin ?? Math.min(...xs), x1 = opc.xmax ?? Math.max(...xs);
    const yt = ticks(opc.ymin ?? Math.min(...ys), opc.ymax ?? Math.max(...ys));
    const y0 = opc.ymin ?? Math.min(yt[0], ...ys), y1 = opc.ymax ?? Math.max(yt[yt.length - 1], ...ys);
    const sx = (v) => f.m.l + (x1 === x0 ? f.iw / 2 : (v - x0) / (x1 - x0) * f.iw), sy = (v) => f.m.t + f.ih - (v - y0) / (y1 - y0 || 1) * f.ih;
    ejes(f, sx, sy, ticks(x0, x1, 6).filter(v => v >= x0 && v <= x1), yt.filter(v => v >= y0 && v <= y1), opc);
    (opc.refs || []).forEach(r => {
      el('line', { x1: f.m.l, x2: f.W - f.m.r, y1: sy(r.y), y2: sy(r.y), class: 'ref', ...(r.color ? { stroke: rc(r.color) } : {}) }, f.svg);
      el('text', { x: r.izq ? f.m.l + 4 : f.W - f.m.r - 4, y: sy(r.y) + (r.abajo ? 13 : -5), 'text-anchor': r.izq ? 'start' : 'end', class: 'eje' }, f.svg).textContent = r.etq;
    });
    (opc.vrefs || []).forEach(r => {
      el('line', { x1: sx(r.x), x2: sx(r.x), y1: f.m.t, y2: f.H - f.m.b, class: 'ref' }, f.svg);
      el('text', { x: sx(r.x) + 4, y: f.m.t + 10, class: 'eje' }, f.svg).textContent = r.etq;
    });
    opc.series.forEach(s => {
      if (s.pts.length > 1 && s.linea !== false)
        el('polyline', { points: s.pts.map(p => `${sx(p.x)},${sy(p.y)}`).join(' '), fill: 'none', stroke: s.color, 'stroke-width': s.ancho || 2, 'stroke-linejoin': 'round', opacity: s.opacidad ?? 1, ...(s.trazo ? { 'stroke-dasharray': s.trazo } : {}) }, f.svg);
      if (s.puntos) s.pts.forEach(p => marca(f.svg, s.forma, sx(p.x), sy(p.y), (p.hueco ?? s.hueco) ? css('--superficie') : s.color, s.color));
    });
    const guia = el('line', { y1: f.m.t, y2: f.H - f.m.b, class: 'guia', visibility: 'hidden' }, f.svg);
    const zona = el('rect', { x: f.m.l, y: f.m.t, width: f.iw, height: f.ih, fill: 'transparent' }, f.svg);
    zona.addEventListener('pointermove', (ev) => {
      const r = f.svg.getBoundingClientRect(), px = (ev.clientX - r.left) * f.W / r.width;
      const xv = x0 + (px - f.m.l) / f.iw * (x1 - x0);
      const filas = opc.series.map(s => { let b = null; s.pts.forEach(p => { if (!b || Math.abs(p.x - xv) < Math.abs(b.x - xv)) b = p; }); return [s, b]; }).filter(([, b]) => b);
      if (!filas.length) return;
      const xb = filas[0][1].x; guia.setAttribute('x1', sx(xb)); guia.setAttribute('x2', sx(xb)); guia.setAttribute('visibility', 'visible');
      mostrar(f, `<b>${opc.ex || 'x'}: ${(opc.fx || String)(xb)}</b>` + filas.map(([s, b]) =>
        `<div><i style="background:${s.color}"></i>${s.nombre}: ${b.etq ?? num(b.y, opc.dy ?? 2)}</div>`).join(''), sx(xb), f.m.t);
    });
    zona.addEventListener('pointerleave', () => { f.tip.hidden = true; guia.setAttribute('visibility', 'hidden'); });
  }

  // categorias: [..]; series: [{nombre, color, vals:[..]}]
  function barras(cont, opc) {
    resolver(opc);
    const f = marco(cont, { ...opc, leyenda: opc.series });
    const vals = opc.series.flatMap(s => s.vals);
    const yt = ticks(Math.min(0, ...vals), opc.ymax ?? Math.max(...vals));
    const y0 = yt[0], y1 = opc.ymax ?? yt[yt.length - 1];
    const n = opc.categorias.length, bw = f.iw / n, gap = 2, w = Math.min(28, (bw * 0.7 - gap * (opc.series.length - 1)) / opc.series.length);
    const sy = (v) => f.m.t + f.ih - (v - y0) / (y1 - y0) * f.ih, cx = (i) => f.m.l + bw * (i + 0.5);
    ejes(f, (i) => cx(i), sy, [], yt.filter(v => v <= y1), opc);
    opc.categorias.forEach((c, i) => el('text', { x: cx(i), y: f.H - f.m.b + 16, 'text-anchor': 'middle', class: 'eje' }, f.svg).textContent = c);
    (opc.refs || []).forEach(r => { el('line', { x1: f.m.l, x2: f.W - f.m.r, y1: sy(r.y), y2: sy(r.y), class: 'ref' }, f.svg);
      el('text', { x: f.W - f.m.r - 4, y: sy(r.y) - 5, 'text-anchor': 'end', class: 'eje' }, f.svg).textContent = r.etq; });
    const tot = opc.series.length * w + gap * (opc.series.length - 1);
    opc.series.forEach((s, k) => s.vals.forEach((v, i) => {
      if (opc.ocultarCero && !v) return;
      const x = cx(i) - tot / 2 + k * (w + gap), y = sy(Math.max(0, v)), h = Math.abs(sy(v) - sy(0));
      const b = el('path', { d: `M${x},${y + h}V${y + Math.min(3, h)}q0,-3 3,-3h${w - 6}q3,0 3,3V${y + h}Z`, fill: s.color }, f.svg);
      const hit = el('rect', { x: x - 2, y: f.m.t, width: w + 4, height: f.ih, fill: 'transparent' }, f.svg);
      hit.addEventListener('pointermove', () => { b.setAttribute('opacity', .75); mostrar(f, `<b>${opc.categorias[i]}</b><div><i style="background:${s.color}"></i>${s.nombre}: ${num(v, opc.dy ?? 1)}</div>`, x + w, y); });
      hit.addEventListener('pointerleave', () => { b.setAttribute('opacity', 1); f.tip.hidden = true; });
    }));
  }

  // Puntos por categoría (todas las mediciones visibles). grupos: [..]; series: [{nombre,color, vals:[[..], [..]]}]
  function puntos(cont, opc) {
    resolver(opc);
    const f = marco(cont, { ...opc, leyenda: opc.series });
    const vals = opc.series.flatMap(s => s.vals.flat());
    const yt = ticks(opc.ymin ?? Math.min(...vals), opc.ymax ?? Math.max(...vals));
    const y0 = opc.ymin ?? yt[0], y1 = opc.ymax ?? yt[yt.length - 1];
    const n = opc.grupos.length, bw = f.iw / n, sy = (v) => f.m.t + f.ih - (v - y0) / (y1 - y0) * f.ih, cx = (i) => f.m.l + bw * (i + 0.5);
    ejes(f, cx, sy, [], yt.filter(v => v >= y0 && v <= y1), opc);
    opc.grupos.forEach((c, i) => el('text', { x: cx(i), y: f.H - f.m.b + 16, 'text-anchor': 'middle', class: 'eje' }, f.svg).textContent = c);
    (opc.refs || []).forEach(r => { el('line', { x1: f.m.l, x2: f.W - f.m.r, y1: sy(r.y), y2: sy(r.y), class: 'ref' }, f.svg);
      el('text', { x: f.W - f.m.r - 4, y: sy(r.y) - 5, 'text-anchor': 'end', class: 'eje' }, f.svg).textContent = r.etq; });
    const k = opc.series.length;
    opc.series.forEach((s, j) => s.vals.forEach((arr, i) => {
      if (!arr || !arr.length) return;
      const xc = cx(i) + (opc.sinDesplazar ? 0 : (j - (k - 1) / 2) * Math.min(60, bw / (k + 1)));
      const media = arr.reduce((a, b) => a + b, 0) / arr.length;
      el('line', { x1: xc - 16, x2: xc + 16, y1: sy(media), y2: sy(media), stroke: css('--texto'), 'stroke-width': 2 }, f.svg);
      arr.forEach((v, q) => {
        const x = xc + (q - (arr.length - 1) / 2) * 4;
        const c = el('circle', { cx: x, cy: sy(v), r: 4.5, fill: s.color, stroke: css('--superficie'), 'stroke-width': 1.5 }, f.svg);
        c.addEventListener('pointermove', () => mostrar(f, `<b>${opc.grupos[i]} · ${s.nombre}</b><div>medición ${q + 1}: ${num(v, 2)}</div><div>media: ${num(media, 2)}</div>`, x, sy(v)));
        c.addEventListener('pointerleave', () => { f.tip.hidden = true; });
      });
    }));
  }

  // Rampa secuencial de un solo tono (azul), de claro a oscuro.
  const RAMPA = ['#cce3fd', '#9dc8f7', '#6aabf1', '#338ced', '#2370cd', '#1757ac', '#0e3d7e'];
  const hex = (h) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  function colorSec(t) {
    t = Math.max(0, Math.min(1, t)); const p = t * (RAMPA.length - 1), i = Math.min(RAMPA.length - 2, Math.floor(p)), u = p - i;
    const a = hex(RAMPA[i]), b = hex(RAMPA[i + 1]); return `rgb(${a.map((v, k) => Math.round(v + (b[k] - v) * u)).join(',')})`;
  }
  // filas/cols: etiquetas; z[i][j]; marca(i,j) -> texto extra en la celda (p. ej. flecha de política)
  function calor(cont, opc) {
    const nf = opc.filas.length, nc = opc.cols.length;
    const f = marco(cont, { ...opc, alto: opc.alto || (opc.celda ? 54 + nf * opc.celda : Math.min(420, 60 + nf * 52)), margen: { l: 70, b: 46, r: 16, t: 8 } });
    const cw = f.iw / nc, ch = f.ih / nf, vmin = opc.vmin, vmax = opc.vmax;
    const g = el('g', {}, f.svg);
    for (let i = 0; i < nf; i++) for (let j = 0; j < nc; j++) {
      const v = opc.z[i][j], x = f.m.l + j * cw, y = f.m.t + (nf - 1 - i) * ch;
      const vacio = v == null || Number.isNaN(v);
      const r = el('rect', { x: x + 1, y: y + 1, width: cw - 2, height: ch - 2, rx: 3, fill: vacio ? css('--fondo') : colorSec((v - vmin) / (vmax - vmin)), stroke: opc.resalta && opc.resalta(i, j) ? css('--texto') : 'none', 'stroke-width': 2 }, g);
      if (opc.punto && opc.punto(i, j)) el('circle', { cx: x + cw - 3.6, cy: y + 3.6, r: Math.max(1.6, Math.min(cw, ch) * .11), fill: css('--texto'), opacity: .75 }, g);
      const oscuro = !vacio && (v - vmin) / (vmax - vmin) > 0.45;
      const txt = opc.texto ? opc.texto(i, j, v) : (vacio ? '' : num(v, 0));
      if (txt && cw > (opc.minTexto || 26)) el('text', { x: x + cw / 2, y: y + ch / 2 + (cw < 26 ? 3.5 : 4), 'text-anchor': 'middle', class: 'celda', 'font-size': cw < 26 ? 10 : 12, fill: oscuro ? '#fff' : '#1d2329' }, g).textContent = txt;
      r.addEventListener('pointermove', () => mostrar(f, opc.info ? opc.info(i, j, v) : `${opc.ey}: ${opc.filas[i]} · ${opc.ex}: ${opc.cols[j]}<br><b>${vacio ? '—' : num(v, 2)}</b>`, x + cw, y));
      r.addEventListener('pointerleave', () => { f.tip.hidden = true; });
    }
    const paso = Math.ceil(nc / 12), pasoF = Math.ceil(nf / 12);
    opc.cols.forEach((c, j) => { if (j % paso === 0) el('text', { x: f.m.l + (j + .5) * cw, y: f.H - f.m.b + 16, 'text-anchor': 'middle', class: 'eje' }, f.svg).textContent = c; });
    opc.filas.forEach((c, i) => { if (i % pasoF === 0) el('text', { x: f.m.l - 6, y: f.m.t + (nf - 1 - i + .5) * ch + 4, 'text-anchor': 'end', class: 'eje' }, f.svg).textContent = c; });
    if (opc.ex) el('text', { x: f.m.l + f.iw / 2, y: f.H - 6, 'text-anchor': 'middle', class: 'eje' }, f.svg).textContent = opc.ex;
    if (opc.ey) el('text', { x: 14, y: f.m.t + f.ih / 2, 'text-anchor': 'middle', class: 'eje', transform: `rotate(-90 14 ${f.m.t + f.ih / 2})` }, f.svg).textContent = opc.ey;
    const esc = document.createElement('div'); esc.className = 'escala';
    const de = Math.abs(vmax - vmin) < 10 ? 2 : 0;
    esc.innerHTML = `<span>${num(vmin, de)}</span><i style="background:linear-gradient(90deg,${RAMPA.join(',')})"></i><span>${num(vmax, de)}</span> <span class="nota">${opc.unidad || ''}</span>`;
    cont.appendChild(esc);
  }

  window.G = { lineas, barras, puntos, calor, colorSec, css, ticks };
})();
