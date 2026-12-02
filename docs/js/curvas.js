// Curvas de aprendizaje SIMULADAS en múltiplos pequeños (un panel por objetivo), a partir de data/sim/episodios.csv.
// Línea: mediana de las semillas. Banda: mínimo–máximo. Una sola escala vertical para todos los paneles.
(async () => {
  const D = await window.cargarDatos;
  const cont = document.getElementById('curvas');
  if (!D.episodios) { cont.outerHTML = '<p class="pend">datos de episodios no disponibles en esta vista</p>'; return; }
  const METRICAS = [
    { k: 'recompensa_acumulada', t: 'Recompensa acumulada por episodio', u: '', d: 1, banda: true },
    { k: 'pasos', t: 'Movimientos por episodio', u: '', d: 0, banda: true },
    { k: 'distancia_final_mm', t: 'Distancia final al objetivo', u: ' mm', d: 1, banda: true },
    { k: 'greedy_exito', t: 'Semillas cuya política sin exploración llega', u: ' %', d: 0, banda: false, pct: true }];
  const RANGOS = [{ t: 'Episodios 1–100', n: 100 }, { t: 'Todos los episodios', n: Infinity }];
  let met = METRICAS[0], rango = RANGOS[0];

  // Agregar por objetivo y episodio
  const grupos = {};
  D.episodios.forEach(r => { ((grupos[r.objetivo] ||= {})[r.episodio] ||= []).push(r); });
  const serie = (obj, m) => Object.entries(grupos[obj]).map(([e, rs]) => {
    const vals = rs.map(r => r[m.k]);
    if (m.pct) { const p = 100 * vals.reduce((s, x) => s + x, 0) / vals.length; return { e: +e, med: p, lo: p, hi: p, n: vals.length }; }
    return { e: +e, med: mediana(vals), lo: Math.min(...vals), hi: Math.max(...vals), n: vals.length };
  }).sort((a, b) => a.e - b.e);
  const ticks = (a, b, n = 4) => { const paso0 = (b - a) / n, mag = 10 ** Math.floor(Math.log10(paso0)), f = paso0 / mag;
    const paso = (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * mag, out = [];
    for (let x = Math.ceil(a / paso) * paso; x <= b + 1e-9; x += paso) out.push(+x.toFixed(10)); return out; };

  function render() {
    const objs = Object.keys(grupos).sort();
    const datos = Object.fromEntries(objs.map(o => [o, serie(o, met).filter(p => p.e <= rango.n)]));
    const todos = Object.values(datos).flat();
    let y0 = Math.min(...todos.map(p => p.lo)), y1 = Math.max(...todos.map(p => p.hi));
    if (met.pct) { y0 = 0; y1 = 100; } else if (y0 > 0) y0 = 0;
    const yt = ticks(y0, y1); y0 = Math.min(y0, yt[0]); y1 = Math.max(y1, yt[yt.length - 1]);
    const xN = Math.max(...todos.map(p => p.e));
    const W = 340, H = 210, m = { l: 44, r: 10, t: 8, b: 26 };
    const X = (e) => m.l + (e - 1) / Math.max(1, xN - 1) * (W - m.l - m.r), Y = (y) => H - m.b - (y - y0) / (y1 - y0) * (H - m.t - m.b);
    const xt = ticks(1, xN, 4).filter(x => x >= 1);
    cont.innerHTML = objs.map(o => {
      const s = datos[o];
      const banda = met.banda ? `<path d="M${s.map(p => `${X(p.e)},${Y(p.hi)}`).join('L')}L${[...s].reverse().map(p => `${X(p.e)},${Y(p.lo)}`).join('L')}Z" fill="var(--banda)"/>` : '';
      const linea = `<path d="M${s.map(p => `${X(p.e)},${Y(p.med)}`).join('L')}" fill="none" stroke="var(--serie)" stroke-width="2" stroke-linejoin="round"/>`;
      const rej = yt.map(t => `<line class="rej" x1="${m.l}" x2="${W - m.r}" y1="${Y(t)}" y2="${Y(t)}"/><text class="eje" x="${m.l - 6}" y="${Y(t) + 4}" text-anchor="end">${fmt(t, 0)}</text>`).join('') +
        xt.map(t => `<text class="eje" x="${X(t)}" y="${H - 8}" text-anchor="middle">${t}</text>`).join('');
      return `<div class="panel" data-o="${o}"><h4>${o}</h4><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${met.t}, ${o}">${rej}${banda}${linea}
        <line class="cruz" y1="${m.t}" y2="${H - m.b}" stroke="var(--tenue)" stroke-width="1" visibility="hidden"/><circle class="pto" r="4" fill="var(--serie)" stroke="var(--superficie)" stroke-width="2" visibility="hidden"/>
        <rect x="${m.l}" y="${m.t}" width="${W - m.l - m.r}" height="${H - m.t - m.b}" fill="transparent"/></svg><div class="tip" hidden></div></div>`;
    }).join('');
    cont.querySelectorAll('.panel').forEach(panel => {
      const s = datos[panel.dataset.o], svg = panel.querySelector('svg'), tip = panel.querySelector('.tip');
      const cruz = svg.querySelector('.cruz'), pto = svg.querySelector('.pto');
      svg.onmousemove = (ev) => {
        const r = svg.getBoundingClientRect(), xs = (ev.clientX - r.left) * W / r.width;
        const e = Math.round(1 + (xs - m.l) / (W - m.l - m.r) * (xN - 1)), p = s.find(q => q.e === Math.min(Math.max(e, 1), xN));
        if (!p) return;
        cruz.setAttribute('x1', X(p.e)); cruz.setAttribute('x2', X(p.e)); cruz.setAttribute('visibility', 'visible');
        pto.setAttribute('cx', X(p.e)); pto.setAttribute('cy', Y(p.med)); pto.setAttribute('visibility', 'visible');
        tip.hidden = false;
        tip.innerHTML = `Episodio ${p.e}<br>${met.pct ? 'Llega' : 'Mediana'}: ${fmt(p.med, met.d)}${met.u}` + (met.banda ? `<br>Rango: ${fmt(p.lo, met.d)} a ${fmt(p.hi, met.d)}${met.u}` : '') + `<br>${p.n} semillas`;
        const px = X(p.e) * r.width / W; tip.style.left = Math.min(px + 12, r.width - tip.offsetWidth) + 'px'; tip.style.top = '30px';
      };
      svg.onmouseleave = () => { tip.hidden = true; cruz.setAttribute('visibility', 'hidden'); pto.setAttribute('visibility', 'hidden'); };
    });
    // Vista en tabla
    const marcas = [1, 10, 20, 50, 100, 200, 400].filter(e => e <= xN);
    document.getElementById('curvas-tabla').innerHTML = `<p class="nota">${met.t}${met.pct ? ' (porcentaje de semillas)' : ' (mediana de las semillas)'}${met.u ? ', en' + met.u : ''}.</p><table class="datos"><tr><th>Objetivo</th>${marcas.map(e => `<th>Ep. ${e}</th>`).join('')}</tr>` +
      objs.map(o => `<tr><td>${o}</td>${marcas.map(e => { const p = datos[o].find(q => q.e === e); return `<td>${p ? fmt(p.med, met.d) : '—'}</td>`; }).join('')}</tr>`).join('') + '</table>';
  }
  const botones = (id, items, alElegir) => {
    const c = document.getElementById(id);
    c.innerHTML = items.map((x, i) => `<button type="button" data-i="${i}" aria-pressed="${i === 0}">${x.t}</button>`).join('');
    c.onclick = (ev) => { const b = ev.target.closest('button'); if (!b) return;
      c.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b)); alElegir(items[+b.dataset.i]); render(); };
  };
  botones('cv-metricas', METRICAS, (x) => { met = x; });
  botones('cv-rango', RANGOS, (x) => { rango = x; });
  render();
})();
