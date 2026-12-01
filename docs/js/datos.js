// Carga la fuente única de parámetros copiada al sitio por el flujo de Pages (data/).
window.cargarDatos = (async () => {
  const leer = async (r) => { try { const x = await fetch(r); return x.ok ? x.json() : null; } catch { return null; } };
  const params = await leer('data/robot_params.json');
  const alc = await leer('data/alcanzabilidad_resultado.json');
  document.getElementById('indice').innerHTML = [...document.querySelectorAll('main section')]
    .map(s => `<a href="#${s.id}">${s.querySelector('h2').textContent}</a>`).join('');
  const t = document.getElementById('tabla-alc');
  if (alc) {
    t.innerHTML = '<tr><th>Objetivo</th><th>r [mm]</th><th>d_min malla [mm]</th><th>q más cercano [°]</th></tr>' +
      Object.entries(alc.objetivos).map(([k, o]) =>
        `<tr><td>${k}</td><td>${o.r_mm}</td><td>${o.dmin_discreto_mm}</td><td>(${o.q_mas_cercano_deg.join(', ')})</td></tr>`).join('');
  } else t.outerHTML = '<p class="pend">datos no disponibles en esta vista local</p>';
  return params;
})();
