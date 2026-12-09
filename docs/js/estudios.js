// Simulación: estudios de sensibilidad de hiperparámetros y de estabilización numérica de la tabla Q
// (SIMULADO sobre el mapa medido). Lee la corrida más reciente que copia docs/construir_datos.py.
(async () => {
  const $ = (id) => document.getElementById(id);
  const fila = (f) => `<tr>${f.map(c => `<td>${c}</td>`).join('')}</tr>`;
  const galeria = (cont, base, archivos, nombres) => {
    const sel = document.createElement('select'); sel.setAttribute('aria-label', 'Elegir gráfica');
    sel.innerHTML = archivos.map(a => `<option value="${a}">${nombres(a)}</option>`).join('');
    const fig = document.createElement('figure'); fig.className = 'fig';
    const ver = () => { fig.innerHTML = `<img src="${base}/${sel.value}" alt="${nombres(sel.value)}" loading="lazy"><figcaption>${nombres(sel.value)} · <a href="${base}/${sel.value}" target="_blank" rel="noopener">abrir en tamaño completo</a></figcaption>`; };
    sel.onchange = ver; cont.innerHTML = ''; cont.append(sel, fig); ver();
  };
  const legible = (a) => a.replace('.png', '').replace(/_pct$/, ' (%)').replace(/_/g, ' ').replace(/^(alpha|gamma|epsilon|episodios) /, (m, k) => ({ alpha: 'α', gamma: 'γ', epsilon: 'ε', episodios: 'episodios' })[k] + ' vs. ');

  // Sensibilidad (OFAT)
  const [ms, mejores, idxS] = await Promise.all([leerJSON('data/sensibilidad_hiperparametros/metadatos_experimento.json'),
    leerTabla('data/sensibilidad_hiperparametros/mejores_configuraciones.csv'), leerJSON('data/sensibilidad_hiperparametros/indice.json')]);
  if (ms && mejores) {
    const b = ms.configuracion_base;
    $('sens-meta').innerHTML = `Método ${ms.metodo}: se cambia un hiperparámetro a la vez respecto a la base (α = ${b.alpha}, γ = ${b.gamma}, ε = ${b.epsilon}, ${b.episodios} episodios); ${ms.configuraciones.length} configuraciones × ${ms.semillas.length} semillas × ${ms.objetivos.length} objetivos. Corrida <code>${ms.experimento}</code>.`;
    $('tabla-sens').innerHTML = '<tr><th>Objetivo</th><th>Mejor configuración</th><th>Factor</th><th>α</th><th>γ</th><th>ε</th><th>Éxito greedy</th><th>Eficiencia</th><th>Trayectorias mínimas</th><th>Pasos greedy</th></tr>' +
      mejores.map(r => fila([r.objetivo, r.configuracion, r.factor, r.alpha, r.gamma, r.epsilon, fmt(r.exito_greedy_pct_mean, 0) + ' %',
        `${fmt(r.eficiencia_pct_mean, 1)} ± ${fmt(r.eficiencia_pct_std, 1)} %`, `${fmt(r.trayectorias_minimas_pct_mean, 1)} %`, fmt(r.pasos_greedy_exitosos_mean, 2)])).join('');
    $('tabla-sens-conf').innerHTML = '<tr><th>Configuración</th><th>Factor</th><th>α</th><th>γ</th><th>ε</th><th>Episodios</th></tr>' +
      ms.configuraciones.map(c => fila([c.configuracion, c.factor, c.alpha, c.gamma, c.epsilon, c.episodios])).join('');
  } else $('sens').innerHTML = '<p class="pend">El estudio de sensibilidad no está disponible en esta vista.</p>';
  if (idxS) galeria($('sens-graf'), 'data/sensibilidad_hiperparametros/graficas', idxS.graficas, legible);

  // Estabilización numérica
  const [conv, idxC] = await Promise.all([leerTabla('data/analisis_convergencia/estadisticas_convergencia.csv'), leerJSON('data/analisis_convergencia/indice.json')]);
  if (conv) {
    $('tabla-conv').innerHTML = '<tr><th>Objetivo</th><th>Comparación de episodios</th><th>RMSE de Q</th><th>Error relativo</th><th>Valores Q que cambian</th><th>Acciones greedy que cambian</th><th>Coincidencia de política</th></tr>' +
      conv.map(r => fila([r.objetivo, r.comparacion.replace('-', ' vs. '), `${fmt(r.rmse_mean, 3)} ± ${fmt(r.rmse_std, 3)}`, `${fmt(r.error_relativo_pct_mean, 1)} %`,
        fmt(r.valores_Q_modificados_mean, 1), fmt(r.acciones_greedy_modificadas_mean, 1), fmt(r.coincidencia_politica_pct_mean, 0) + ' %'])).join('');
  } else $('conv').innerHTML = '<p class="pend">El análisis de estabilización no está disponible en esta vista.</p>';
  if (idxC) galeria($('conv-graf'), 'data/analisis_convergencia/graficas', idxC.graficas,
    (a) => /^P\d_/.test(a) ? a.replace('.png', '').replace(/^(P\d)_(\d+)_(\d+)_(\d+)$/, '$1, semilla $2: episodio $3 vs. $4') : legible(a));
})();
