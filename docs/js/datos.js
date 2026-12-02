// Carga los datos que el flujo de Pages copia al sitio (data/): parámetros (fuente única),
// alcanzabilidad, resultados simulados y trayectorias. Ningún valor numérico se escribe a mano en el HTML.
window.fmt = (x, d = 1) => (x == null || Number.isNaN(x)) ? '—' :
  Number(x).toLocaleString('es-CO', { minimumFractionDigits: d, maximumFractionDigits: d });

window.leerCSV = (texto) => {
  const [cab, ...filas] = texto.trim().split(/\r?\n/);
  const cols = cab.split(',');
  return filas.map(f => {
    const v = f.split(','), o = {};
    cols.forEach((c, i) => { const n = Number(v[i]); o[c] = v[i] === '' || Number.isNaN(n) ? v[i] : n; });
    return o;
  });
};

window.cargarDatos = (async () => {
  const json = async (r) => { try { const x = await fetch(r); return x.ok ? x.json() : null; } catch { return null; } };
  const csv = async (r) => { try { const x = await fetch(r); return x.ok ? leerCSV(await x.text()) : null; } catch { return null; } };
  const [params, alc, meta, resumen, episodios, barrido, tray] = await Promise.all([
    json('data/robot_params.json'), json('data/alcanzabilidad_resultado.json'),
    json('data/sim/meta.json'), csv('data/sim/resumen.csv'), csv('data/sim/episodios.csv'),
    csv('data/sim/barrido.csv'), json('data/sim/trayectorias.json')]);

  // Índice
  document.getElementById('indice').innerHTML = [...document.querySelectorAll('main section')]
    .map(s => `<a href="#${s.id}">${s.querySelector('h2').textContent}</a>`).join('');

  // Valores en el texto: <span data-p="seccion.clave"> toma el campo "valor" de robot_params.json
  const valor = (ruta) => ruta.split('.').reduce((o, k) => (o == null ? o : o[k]), params);
  document.querySelectorAll('[data-p]').forEach(e => {
    let v = valor(e.dataset.p);
    if (v && typeof v === 'object' && 'valor' in v) v = v.valor;
    if (Array.isArray(v)) v = `(${v.join('°, ')}°)`;
    e.textContent = v == null ? '—' : (typeof v === 'number' ? fmt(v, Number.isInteger(v) ? 0 : 1) : v);
  });
  document.querySelectorAll('[data-m]').forEach(e => {
    const v = e.dataset.m.split('.').reduce((o, k) => (o == null ? o : o[k]), meta);
    e.textContent = Array.isArray(v) ? v.length : (v ?? '—');
  });
  return { params, alc, meta, resumen, episodios, barrido, tray, valor };
})();
