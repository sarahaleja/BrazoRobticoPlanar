// Pestaña Teoría: muestra, dentro de cada <details class="fn">, el código real del firmware de entrenamiento.
// El texto se extrae del archivo publicado (data/codigo/…), no de copias manuales, para que siempre coincida
// con el repositorio. data-fn="nombre [nombre2]" extrae funciones completas; data-desde/data-hasta, un bloque.
(() => {
  const RUTA = '06_firmware/BrazoQLearningGlobal/BrazoQLearningGlobal.ino';
  let fuente = null;
  const cargar = () => fuente || (fuente = fetch('data/codigo/' + RUTA).then(r => r.ok ? r.text() : Promise.reject(new Error('HTTP ' + r.status))));

  // Devuelve [inicio, fin] (índices de línea) de la definición de una función; ignora prototipos terminados en «;»
  function funcion(lineas, nombre) {
    const re = new RegExp('^[A-Za-z_][\\w\\s*&<>]*\\b' + nombre + '\\s*\\(');
    for (let k = 0; k < lineas.length; k++) {
      if (!re.test(lineas[k])) continue;
      let prof = 0, abierto = false;
      for (let m = k; m < lineas.length; m++) {
        const l = lineas[m].replace(/\/\/.*$/, '').replace(/"(?:\\.|[^"\\])*"/g, '""').replace(/'(?:\\.|[^'\\])'/g, "''");
        for (const ch of l) { if (ch === '{') { prof++; abierto = true; } else if (ch === '}') prof--; }
        if (!abierto && /;\s*$/.test(l)) break;
        if (abierto && prof === 0) return [k, m];
      }
    }
    return null;
  }
  function bloque(lineas, desde, hasta) {
    const a = lineas.findIndex(l => l.includes(desde)); if (a < 0) return null;
    let b = lineas.findIndex((l, k) => k > a && l.includes(hasta)); if (b < 0) return null;
    b--; while (b > a && /^\s*(\/\/\s*=+)?\s*$/.test(lineas[b])) b--;
    return [a, b];
  }
  const esc = (t) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

  async function llenar(det) {
    const caja = det.querySelector('.fn-codigo'); if (!caja || caja.dataset.listo) return;
    caja.dataset.listo = '1';
    try {
      const lineas = (await cargar()).split(/\r?\n/);
      const rangos = det.dataset.fn ? det.dataset.fn.split(/\s+/).map(n => funcion(lineas, n)) : [bloque(lineas, det.dataset.desde, det.dataset.hasta)];
      if (rangos.some(r => !r)) throw new Error('no se encontró el fragmento en el archivo');
      caja.innerHTML = rangos.map(([a, b]) => {
        const url = `${REPO}/blob/main/${RUTA}#L${a + 1}-L${b + 1}`;
        return `<p class="fn-fuente">${RUTA.split('/').pop()}, líneas ${a + 1}–${b + 1} · <a href="${url}" target="_blank" rel="noopener">Ver en GitHub</a> · <a href="#codigo=${RUTA}">Abrir en la pestaña Código</a></p>` +
          `<pre class="fn-pre"><code class="language-arduino">${esc(lineas.slice(a, b + 1).join('\n'))}</code></pre>`;
      }).join('');
      if (window.hljs) caja.querySelectorAll('code').forEach(c => hljs.highlightElement(c));
    } catch (e) {
      caja.innerHTML = `<p class="nota">No se pudo cargar el código (${e.message}). Consúltalo en <a href="${REPO}/blob/main/${RUTA}" target="_blank" rel="noopener">GitHub</a>.</p>`;
    }
  }
  document.querySelectorAll('#teoria details.fn').forEach(d => d.addEventListener('toggle', () => { if (d.open) llenar(d); }));
  // Un enlace #fn-… abre el desplegable correspondiente (pestanas.js ya hace el desplazamiento)
  const abrirDesdeHash = () => {
    const d = location.hash.startsWith('#fn-') && document.getElementById(location.hash.slice(1));
    if (d && d.tagName === 'DETAILS') { d.open = true; llenar(d); setTimeout(() => d.scrollIntoView({ block: 'start' }), 30); }
  };
  window.addEventListener('hashchange', abrirDesdeHash); abrirDesdeHash();

  // Magnitud típica de la recompensa de un paso válido, calculada con los registros del entrenamiento físico
  const spans = document.querySelectorAll('#teoria [data-rstat]');
  if (spans.length) leerJSON('data/fisico.json').then(d => {
    const r = [];
    Object.values(d).forEach(o => (o && o.episodios || []).forEach(e => (e.trayectoria || []).forEach(p => { if (!p.invalida && !p.terminal) r.push(Math.abs(p.r)); })));
    if (!r.length) return;
    r.sort((a, b) => a - b); const q = (f) => r[Math.floor(f * (r.length - 1))];
    const v = { n: fmt(r.length, 0), mediana: fmt(q(0.5), 3), p90: fmt(q(0.9), 2) };
    spans.forEach(s => { s.textContent = v[s.dataset.rstat]; });
  }).catch(() => {});
})();
