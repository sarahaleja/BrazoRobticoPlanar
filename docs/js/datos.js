// Carga los datos que el flujo de Pages copia al sitio (data/). Ningún valor numérico se escribe a mano en el HTML:
// parámetros (config/robot_params.json), caracterización, pruebas físicas, Q-Learning local y simulación.
window.fmt = (x, d = 1) => (x == null || Number.isNaN(+x) || x === '') ? '—' :
  Number(x).toLocaleString('es-CO', { minimumFractionDigits: d, maximumFractionDigits: d });

window.leerCSV = (texto) => {
  const [cab, ...filas] = texto.trim().split(/\r?\n/);
  const cols = cab.split(',');
  return filas.map(f => {
    const v = f.split(','), o = {};
    cols.forEach((c, i) => { const n = Number(v[i]); o[c] = v[i] === '' || v[i] == null || Number.isNaN(n) ? v[i] : n; });
    return o;
  });
};

const _cache = {};
window.leerJSON = (r) => (_cache[r] ||= fetch(r).then(x => x.ok ? x.json() : null).catch(() => null));
window.leerTabla = (r) => (_cache[r] ||= fetch(r).then(async x => x.ok ? leerCSV(await x.text()) : null).catch(() => null));
window.valorP = (x) => (x && typeof x === 'object' && 'valor' in x ? x.valor : x);
window.REPO = 'https://github.com/sarahaleja/BrazoRobticoPlanar';
window.COLOR = { P1: 'var(--c1)', P2: 'var(--c2)', P3: 'var(--c3)', P4: 'var(--c4)' };

// Cinemática directa del montaje experimental (04_modelado/cinematica_experimental.md):
// θ1 = 180° − β1, θ2 = 90° − β2, origen en el eje del hombro. Solo se usa para dibujar y estimar posición.
window.fkExp = (b1, b2, L1 = 100, L2 = 100) => {
  const t1 = (180 - b1) * Math.PI / 180, t2 = (90 - b2) * Math.PI / 180;
  const codo = [L1 * Math.cos(t1), L1 * Math.sin(t1)];
  return [codo, [codo[0] + L2 * Math.cos(t1 + t2), codo[1] + L2 * Math.sin(t1 + t2)]];
};

window.cargarDatos = (async () => {
  const [params, alc, meta, resumen, episodios, barrido, tray] = await Promise.all([
    leerJSON('data/robot_params.json'), leerJSON('data/alcanzabilidad_resultado.json'),
    leerJSON('data/sim/meta.json'), leerTabla('data/sim/resumen.csv'), leerTabla('data/sim/episodios.csv'),
    leerTabla('data/sim/barrido.csv'), leerJSON('data/sim/trayectorias.json')]);

  // Valores en el texto: <span data-p="seccion.clave"> toma el campo "valor" de robot_params.json
  const valor = (ruta) => ruta.split('.').reduce((o, k) => (o == null ? o : o[k]), params);
  document.querySelectorAll('[data-p]').forEach(e => {
    let v = valor(e.dataset.p);
    if (v && typeof v === 'object' && 'valor' in v) v = v.valor;
    if (Array.isArray(v)) v = `(${v.join(e.dataset.u ?? '°, ')}${e.dataset.u ?? '°'})`;
    e.textContent = v == null ? '—' : (typeof v === 'number' ? fmt(v, Number.isInteger(v) ? 0 : 1) : v);
  });
  document.querySelectorAll('[data-m]').forEach(e => {
    const v = e.dataset.m.split('.').reduce((o, k) => (o == null ? o : o[k]), meta);
    e.textContent = Array.isArray(v) ? v.length : (v ?? '—');
  });
  return { params, alc, meta, resumen, episodios, barrido, tray, valor };
})();

// Recuadro de lectura debajo de una gráfica: qué muestra, qué se observa y qué se concluye.
// Se reemplaza cada vez que la gráfica cambia (selector de objetivo, episodio, etc.).
window.explicar = (cont, partes) => {
  const c = typeof cont === 'string' ? document.getElementById(cont) : cont;
  if (!c) return;
  // En una fila de dos gráficas, las explicaciones van debajo de la fila, en el mismo orden
  const fila = c.parentElement.classList.contains('dos') ? c.parentElement : null, ancla = fila || c, id = c.id;
  let d = null, ultimo = ancla;
  for (let n = ancla.nextElementSibling; n && n.classList.contains('lectura'); n = n.nextElementSibling) { if (n.dataset.de === id) d = n; ultimo = n; }
  if (!d) { d = document.createElement('div'); d.className = 'lectura'; d.dataset.de = id;
    if (fila) { const t = c.querySelector('h4'); d.dataset.titulo = t ? t.textContent : ''; }
    ultimo.after(d); }
  if (fila) { const t = c.querySelector('h4'); if (t) partes = { ...partes, titulo: t.textContent }; }
  // Forma de cuatro partes (pestaña Pruebas): qué se evalúa, qué se observa, interpretación y conclusión
  const r = [['Qué se evalúa', partes.evalua], ['Qué muestra', partes.muestra], ['Qué se observa', partes.observa], ['Interpretación', partes.interpreta], ['Conclusión', partes.conclusion]].filter(([, t]) => t);
  d.innerHTML = (partes.titulo ? `<p class="lectura-tit">${partes.titulo}</p>` : '') + r.map(([k, t]) => `<p><b>${k}:</b> ${t}</p>`).join('');
  if (window.MathJax && MathJax.typesetPromise) MathJax.typesetPromise([d]).catch(() => {});
};
