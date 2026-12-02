// Reproductor de trayectorias SIMULADAS (data/sim/trayectorias.json, generado por 05_simulacion/animacion.py --json).
// El brazo se dibuja con cinemática directa; aquí no se entrena ni se decide nada.
(async () => {
  const D = await window.cargarDatos;
  const c = document.getElementById('tr-lienzo');
  if (!D.tray || !D.params) { c.outerHTML = '<p class="pend">trayectorias no disponibles en esta vista</p>'; return; }
  const v = (x) => (x && typeof x === 'object' && 'valor' in x ? x.valor : x);
  const L1 = v(D.params.geometria.L1_mm), L2 = v(D.params.geometria.L2_mm), tol = v(D.params.entorno.tolerancia_exito_mm);
  const objetivos = Object.fromEntries(Object.entries(D.params.objetivos_mm).filter(([k]) => k.startsWith('P')));
  const g = c.getContext('2d'), css = getComputedStyle(document.documentElement), col = (n) => css.getPropertyValue(n).trim();
  const dpr = window.devicePixelRatio || 1, W = c.width, H = c.height;
  c.width = W * dpr; c.height = H * dpr; c.style.width = W + 'px'; g.scale(dpr, dpr);
  const xmin = -215, xmax = 215, ymin = -110, ymax = 215, esc = Math.min(W / (xmax - xmin), H / (ymax - ymin));
  const P = (x, y) => [(x - xmin) * esc + (W - (xmax - xmin) * esc) / 2, H - (y - ymin) * esc];
  const fk = ([q1, q2]) => { const a = q1 * Math.PI / 180, b = q2 * Math.PI / 180;
    const xe = L1 * Math.cos(a), ye = L1 * Math.sin(a); return [[xe, ye], [xe + L2 * Math.cos(a + b), ye + L2 * Math.sin(a + b)]]; };

  let obj = 'P1', ep = 0, paso = 0, timer = null;
  const slider = document.getElementById('tr-paso'), info = document.getElementById('tr-info'), play = document.getElementById('tr-play');
  const etiqueta = (t) => t.startsWith('Política') ? 'Política aprendida (ε = 0)' : t.replace(/ \(entrenamiento.*/, '');
  const botones = (id, items, activo, alElegir) => {
    const cont = document.getElementById(id);
    cont.innerHTML = items.map((t, i) => `<button type="button" data-i="${i}" aria-pressed="${i === activo}">${t}</button>`).join('');
    cont.onclick = (ev) => { const b = ev.target.closest('button'); if (!b) return;
      cont.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b)); alElegir(+b.dataset.i); };
  };
  const episodio = () => D.tray.objetivos[obj][ep];

  function dibujar() {
    const e = episodio(), tray = e.tray, k = Math.min(paso, tray.length - 1);
    g.clearRect(0, 0, W, H);
    g.strokeStyle = col('--rejilla'); g.lineWidth = 1; g.setLineDash([4, 4]);
    const [ox, oy] = P(0, 0); g.beginPath(); g.arc(ox, oy, (L1 + L2) * esc, 0, 2 * Math.PI); g.stroke(); g.setLineDash([]);
    g.beginPath(); g.moveTo(...P(xmin, 0)); g.lineTo(...P(xmax, 0)); g.stroke();
    g.font = '12px system-ui,sans-serif';
    Object.entries(objetivos).forEach(([n, [x, y]]) => {
      const [u, w] = P(x, y), activo = n === obj;
      g.fillStyle = activo ? col('--meta') : col('--tenue');
      g.beginPath(); g.arc(u, w, activo ? 6 : 4, 0, 2 * Math.PI); g.fill();
      if (activo) { g.strokeStyle = col('--meta'); g.beginPath(); g.arc(u, w, Math.max(tol * esc, 8), 0, 2 * Math.PI); g.stroke(); }
      g.fillStyle = col('--texto'); g.fillText(n, u + 9, w - 8);
    });
    // estela de la punta
    g.strokeStyle = col('--serie'); g.globalAlpha = .55; g.lineWidth = 1.5; g.beginPath();
    tray.slice(0, k + 1).forEach((q, i) => { const [, t] = fk(q); const [u, w] = P(...t); i ? g.lineTo(u, w) : g.moveTo(u, w); });
    g.stroke(); g.globalAlpha = 1;
    // pose inicial (tenue) y pose actual
    const brazo = (q, color, ancho) => { const [m, t] = fk(q); g.strokeStyle = color; g.lineWidth = ancho; g.lineCap = 'round';
      g.beginPath(); g.moveTo(...P(0, 0)); g.lineTo(...P(...m)); g.lineTo(...P(...t)); g.stroke();
      g.fillStyle = color; [[0, 0], m, t].forEach(pt => { const [u, w] = P(...pt); g.beginPath(); g.arc(u, w, ancho * .7, 0, 2 * Math.PI); g.fill(); }); };
    brazo(tray[0], col('--borde'), 3);
    brazo(tray[k], col('--acento'), 6);
    const final = k === tray.length - 1;
    info.textContent = `Movimiento ${k} de ${tray.length - 1} · q = (${tray[k][0]}°, ${tray[k][1]}°)` +
      (final ? (e.llego ? ` · llegó · recompensa acumulada ${fmt(e.G, 1)}` : ` · no llegó (truncado) · recompensa acumulada ${fmt(e.G, 1)}`) : '');
    slider.value = k;
  }
  function reiniciar() { parar(); paso = 0; slider.max = episodio().tray.length - 1; dibujar(); }
  function parar() { clearInterval(timer); timer = null; play.textContent = 'Reproducir'; }
  play.onclick = () => {
    if (timer) return parar();
    if (paso >= episodio().tray.length - 1) paso = 0;
    play.textContent = 'Pausa';
    timer = setInterval(() => { paso++; dibujar(); if (paso >= episodio().tray.length - 1) parar(); }, 90);
  };
  slider.oninput = () => { parar(); paso = +slider.value; dibujar(); };
  const nombres = Object.keys(D.tray.objetivos);
  botones('tr-objetivos', nombres, 0, (i) => { obj = nombres[i]; reiniciar(); });
  botones('tr-episodios', D.tray.objetivos[obj].map(e => etiqueta(e.titulo)), 0, (i) => { ep = i; reiniciar(); });
  reiniciar();
})();
