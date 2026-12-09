// Dibujo del tablero y del brazo con la convención experimental (origen en el eje del hombro, mm).
// Dimensiones y objetivos leídos de robot_params.json (montaje_experimental y objetivos_mm).
window.crearTablero = (canvas, params) => {
  const g = canvas.getContext('2d'), dpr = window.devicePixelRatio || 1;
  const W = +(canvas.dataset.w ||= canvas.width), H = +(canvas.dataset.h ||= canvas.height);
  canvas.width = W * dpr; canvas.height = H * dpr; canvas.style.aspectRatio = `${W} / ${H}`; g.scale(dpr, dpr);
  const me = params && params.montaje_experimental, geo = me ? me.geometria : null;
  const [TW, TH] = geo ? geo.tablero_mm : [320, 270], [OX, OY] = geo ? geo.origen_tablero_mm : [160, 50];
  const L1 = geo ? geo.L1_mm : 100, L2 = geo ? geo.L2_mm : 100;
  const xmin = -OX - 10, xmax = TW - OX + 10, ymin = -OY - 10, ymax = TH - OY + 10;
  const esc = Math.min(W / (xmax - xmin), H / (ymax - ymin)), dx = (W - (xmax - xmin) * esc) / 2;
  const P = (x, y) => [dx + (x - xmin) * esc, H - (y - ymin) * esc];
  const col = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const huecos = Object.entries(me ? me.objetivos_nominales_mm : {}).filter(([k]) => /^P[123]$/.test(k));
  const nominales = me ? me.objetivos_nominales_mm : {};

  function base(activo) {
    g.clearRect(0, 0, W, H);
    const [a, b] = P(-OX, TH - OY), [c, d] = P(TW - OX, -OY);
    g.fillStyle = col('--tablero'); g.strokeStyle = col('--borde'); g.lineWidth = 1;
    g.fillRect(a, b, c - a, d - b); g.strokeRect(a, b, c - a, d - b);
    // alcance máximo
    g.setLineDash([4, 4]); g.strokeStyle = col('--tenue'); g.beginPath();
    const [ox, oy] = P(0, 0); g.arc(ox, oy, (L1 + L2) * esc, Math.PI, 2 * Math.PI); g.stroke(); g.setLineDash([]);
    g.font = '12px system-ui,sans-serif';
    huecos.forEach(([k, [x, y]]) => {
      const [u, v] = P(x, y), usado = k in nominales;
      g.beginPath(); g.arc(u, v, 5.1 * esc, 0, 2 * Math.PI);
      g.fillStyle = k === activo ? col('--c-' + k) || col('--acento') : 'transparent';
      g.globalAlpha = k === activo ? .35 : 1; g.fill(); g.globalAlpha = 1;
      g.strokeStyle = usado ? col('--texto') : col('--tenue'); g.lineWidth = k === activo ? 2.5 : 1.2; g.stroke();
      g.fillStyle = usado ? col('--texto') : col('--tenue');
      g.fillText(k + (usado ? '' : ' (sin usar)'), u + 7 * esc, v - 6 * esc);
    });
    // base del robot
    g.fillStyle = col('--tenue'); g.fillRect(ox - 9, oy - 4, 18, 14);
  }
  function brazo(b1, b2, color, alfa = 1) {
    const [e, t] = fkExp(b1, b2, L1, L2);
    g.globalAlpha = alfa; g.strokeStyle = color; g.lineWidth = 6; g.lineCap = 'round'; g.beginPath();
    g.moveTo(...P(0, 0)); g.lineTo(...P(...e)); g.lineTo(...P(...t)); g.stroke();
    g.fillStyle = col('--superficie'); g.strokeStyle = color; g.lineWidth = 2;
    [[0, 0], e].forEach(q => { g.beginPath(); g.arc(...P(...q), 4.5, 0, 2 * Math.PI); g.fill(); g.stroke(); });
    g.fillStyle = color; g.beginPath(); g.arc(...P(...t), 4.5, 0, 2 * Math.PI); g.fill();
    g.globalAlpha = 1; return t;
  }
  function trazo(pts, color) {
    if (pts.length < 2) return;
    g.strokeStyle = color; g.lineWidth = 1.5; g.globalAlpha = .6; g.beginPath(); g.moveTo(...P(...pts[0]));
    pts.slice(1).forEach(p => g.lineTo(...P(...p))); g.stroke(); g.globalAlpha = 1;
  }
  return { g, P, base, brazo, trazo, L1, L2, col, nominales };
};
