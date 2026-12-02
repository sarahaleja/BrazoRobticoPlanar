// Visualización interactiva de la cinemática directa (sin cinemática inversa).
(async () => {
  const p = (await window.cargarDatos).params;
  const L1 = p ? p.geometria.L1_mm.valor : 100, L2 = p ? p.geometria.L2_mm.valor : 100;
  const obj = p ? Object.entries(p.objetivos_mm).filter(([k]) => k.startsWith('P')) : [];
  const q0 = p ? p.articulaciones.q_inicial_deg.valor : [90, 150];
  const c = document.getElementById('lienzo'), g = c.getContext('2d');
  const s1 = document.getElementById('q1'), s2 = document.getElementById('q2');
  s1.value = q0[0]; s2.value = q0[1];
  const esc = 1.4, ox = c.width / 2, oy = c.height - 30, P = (x, y) => [ox + x * esc, oy - y * esc];
  const col = getComputedStyle(document.documentElement);
  function dibujar() {
    const a = s1.value * Math.PI / 180, b = s2.value * Math.PI / 180;
    const xe = L1 * Math.cos(a), ye = L1 * Math.sin(a);
    const x = xe + L2 * Math.cos(a + b), y = ye + L2 * Math.sin(a + b);
    g.clearRect(0, 0, c.width, c.height);
    g.strokeStyle = col.getPropertyValue('--borde'); g.beginPath(); g.arc(ox, oy, (L1 + L2) * esc, Math.PI, 2 * Math.PI); g.stroke();
    g.fillStyle = col.getPropertyValue('--pend');
    obj.forEach(([k, [tx, ty]]) => { const [u, v] = P(tx, ty); g.fillRect(u - 4, v - 4, 8, 8); g.fillText(k, u + 6, v - 6); });
    g.strokeStyle = col.getPropertyValue('--acento'); g.lineWidth = 4; g.beginPath();
    g.moveTo(...P(0, 0)); g.lineTo(...P(xe, ye)); g.lineTo(...P(x, y)); g.stroke();
    document.getElementById('q1v').textContent = s1.value; document.getElementById('q2v').textContent = s2.value;
    const d = obj.map(([k, [tx, ty]]) => `${k}: ${Math.hypot(x - tx, y - ty).toFixed(1)}`).join(' · ');
    document.getElementById('fkout').textContent = `p = (${x.toFixed(1)}, ${y.toFixed(1)}) mm   d → ${d} mm`;
  }
  s1.oninput = s2.oninput = dibujar; dibujar();
})();
