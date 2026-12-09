// Visor de código: lista los archivos que copia docs/construir_datos.py (data/codigo.json) y los muestra con
// resaltado de sintaxis. Los Markdown se muestran formateados. Cada archivo enlaza a su versión en GitHub.
(() => {
  const lista = document.getElementById('cod-lista'), visor = document.getElementById('cod-visor');
  const titulo = document.getElementById('cod-titulo'), acciones = document.getElementById('cod-acciones');
  const LENG = { py: 'python', ino: 'cpp', cpp: 'cpp', h: 'cpp', json: 'json', ini: 'ini', yml: 'yaml', md: 'markdown' };
  let indice = null, actual = null;

  const listo = leerJSON('data/codigo.json').then(g => {
    indice = g;
    if (!g) { lista.innerHTML = '<p class="pend">El índice de archivos no está disponible en esta vista.</p>'; return; }
    lista.innerHTML = g.map(gr => `<details open><summary>${gr.grupo} <span class="nota">(${gr.archivos.length})</span></summary><ul>` +
      gr.archivos.map(a => `<li><a href="#codigo=${encodeURIComponent(a.ruta)}" data-ruta="${a.ruta}" title="${a.ruta}">${a.ruta.split('/').pop()}</a> <span class="nota">${a.lineas} lín.</span></li>`).join('') +
      '</ul></details>').join('');
  });

  window.abrirCodigo = async (ruta) => {
    await listo;
    if (ruta === actual) return; actual = ruta;
    lista.querySelectorAll('a').forEach(a => a.classList.toggle('activo', a.dataset.ruta === ruta));
    const ext = ruta.split('.').pop().toLowerCase();
    titulo.textContent = ruta;
    acciones.innerHTML = `<a class="boton" href="${REPO}/blob/main/${ruta}" target="_blank" rel="noopener">Ver en GitHub</a>
      <a class="boton" href="data/codigo/${ruta}" download>Descargar</a>`;
    visor.innerHTML = '<p class="nota">Cargando…</p>';
    let texto;
    try { const r = await fetch('data/codigo/' + ruta); if (!r.ok) throw 0; texto = await r.text(); }
    catch { visor.innerHTML = `<p class="pend">No se pudo cargar el archivo en esta vista. <a href="${REPO}/blob/main/${ruta}">Ábrelo en GitHub</a>.</p>`; return; }
    if (ext === 'md' && window.marked) {
      visor.innerHTML = `<article class="md">${marked.parse(texto)}</article>`;
      visor.querySelectorAll('pre code').forEach(c => { if (window.hljs && c.textContent.length < 60000) hljs.highlightElement(c); });
      if (window.MathJax && MathJax.typesetPromise) MathJax.typesetPromise([visor]);
    } else {
      const pre = document.createElement('pre'), code = document.createElement('code');
      code.className = 'language-' + (LENG[ext] || 'plaintext'); code.textContent = texto;
      pre.appendChild(code); visor.innerHTML = ''; visor.appendChild(pre);
      if (window.hljs && texto.length < 150000) hljs.highlightElement(code);
      else if (texto.length >= 150000) visor.insertAdjacentHTML('afterbegin', '<p class="nota" style="padding:0 1em">Archivo grande: se muestra sin resaltado de sintaxis.</p>');
    }
    visor.scrollTop = 0;
  };
  document.addEventListener('pestana', (e) => {
    if (e.detail === 'codigo' && !actual && !location.hash.startsWith('#codigo=')) window.abrirCodigo('config/robot_params.json');
  });
})();
