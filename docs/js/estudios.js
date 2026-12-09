// Simulación: estudios de sensibilidad de hiperparámetros y de estabilización numérica de la tabla Q
// (SIMULADO sobre el mapa medido). Lee la corrida más reciente que copia docs/construir_datos.py.
(async () => {
  const $ = (id) => document.getElementById(id);
  const fila = (f) => `<tr>${f.map(c => `<td>${c}</td>`).join('')}</tr>`;
  const galeria = (cont, base, archivos, nombres, alCambiar) => {
    const sel = document.createElement('select'); sel.setAttribute('aria-label', 'Elegir gráfica');
    sel.innerHTML = archivos.map(a => `<option value="${a}">${nombres(a)}</option>`).join('');
    const fig = document.createElement('figure'); fig.className = 'fig';
    const ver = () => { fig.innerHTML = `<img src="${base}/${sel.value}" alt="${nombres(sel.value)}" loading="lazy"><figcaption>${nombres(sel.value)} · <a href="${base}/${sel.value}" target="_blank" rel="noopener">abrir en tamaño completo</a></figcaption>`; };
    const ver2 = () => { ver(); if (alCambiar) alCambiar(sel.value, fig); };
    sel.onchange = ver2; cont.innerHTML = ''; cont.append(sel, fig); ver2();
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
  const porConf = await leerTabla('data/sensibilidad_hiperparametros/estadisticas_por_configuracion.csv');
  const MET = {
    eficiencia_pct: ['la eficiencia de la política greedy (pasos mínimos posibles ÷ pasos que usa el agente × 100; 100 % = siempre el camino más corto)', 1, ' %'],
    exito_greedy_pct: ['el porcentaje de estados iniciales desde los que la política greedy llega al objetivo', 0, ' %'],
    pasos_greedy_exitosos: ['los pasos medios que usa la política greedy cuando llega', 2, ''],
    recompensa_ultimos_100: ['la recompensa media de los últimos 100 episodios de entrenamiento', 3, ''],
    trayectorias_minimas_pct: ['el porcentaje de estados iniciales desde los que la política sigue exactamente el camino más corto', 1, ' %'] };
  const FAC = { alpha: ['α (tasa de aprendizaje)', 'alpha'], gamma: ['γ (factor de descuento)', 'gamma'], epsilon: ['ε (probabilidad de explorar)', 'epsilon'], episodios: ['el número de episodios', 'episodios'] };
  const explicarSens = (f, fig) => {
    const m = f.replace('.png', ''), fac = m.split('_')[0], met = m.slice(fac.length + 1), d = MET[met];
    if (!d || !porConf) { explicar(fig, { muestra: legible(f) }); return; }
    const objs = [...new Set(porConf.map(r => r.objetivo))];
    if (fac === 'mapa') {
      explicar(fig, { muestra: `un mapa de calor con ${d[0]} para cada configuración (columnas o filas) y cada objetivo. Permite comparar todas las configuraciones de un vistazo.`,
        observa: `mejor configuración por objetivo según la tabla de arriba: ${(mejores || []).map(r => `${r.objetivo}: ${r.configuracion}`).join('; ')}.`,
        conclusion: 'no hay una configuración que gane en los tres objetivos a la vez; las diferencias son de pocos puntos. La configuración base (α = 0,1, γ = 0,99, ε = 0,1) es una elección razonable y es la que se usó.' });
      return;
    }
    const [, col] = FAC[fac];
    const filas = (o) => porConf.filter(r => r.objetivo === o && (r.factor === fac || r.configuracion === 'BASE')).sort((u, w) => u[col] - w[col]);
    const val = (r) => r[met + '_mean'], sd = (r) => r[met + '_std'];
    const rango = (o) => { const v = filas(o).map(val); return Math.max(...v) - Math.min(...v); };
    const sdm = media(objs.flatMap(o => filas(o).map(sd)));
    const planos = objs.filter(o => rango(o) < 1e-9);
    explicar(fig, {
      muestra: `cómo cambia ${d[0]} al variar ${FAC[fac][0]}, dejando los demás hiperparámetros en la base. Cada punto es la media de 5 semillas; las barras verticales, su dispersión. La línea gris discontinua marca el valor base.`,
      observa: objs.map(o => `${o}: ${filas(o).map(r => `${fmt(r[col], col === 'episodios' ? 0 : 2)} → ${fmt(val(r), d[1])}${d[2]}`).join('; ')}`).join('. ') + `. La desviación típica entre semillas es de unos ${fmt(sdm, d[1])}${d[2]}.`,
      conclusion: planos.length === objs.length ? `cambiar ${FAC[fac][0]} no modifica esta métrica en ningún objetivo: ${fac === 'episodios' ? 'la política greedy ya es la misma con 500 episodios que con 2000, es decir, ya se había estabilizado.' : 'el resultado es insensible a este hiperparámetro en el rango probado.'}`
        : `las diferencias entre valores son ${Math.max(...objs.map(rango)) < 2 * sdm ? 'menores o del orden de la variación entre semillas, así que no son concluyentes: ningún valor es claramente mejor.' : 'mayores que la variación entre semillas en algún objetivo, pero no siempre en la misma dirección: el mejor valor depende del objetivo.'} ${met === 'exito_greedy_pct' ? '' : 'En todas las configuraciones la política greedy llegó al objetivo desde todos los estados iniciales; lo que cambia es la eficiencia del camino.'}` });
  };
  if (idxS) galeria($('sens-graf'), 'data/sensibilidad_hiperparametros/graficas', idxS.graficas, legible, explicarSens);

  // Estabilización numérica
  const [conv, idxC] = await Promise.all([leerTabla('data/analisis_convergencia/estadisticas_convergencia.csv'), leerJSON('data/analisis_convergencia/indice.json')]);
  if (conv) {
    $('tabla-conv').innerHTML = '<tr><th>Objetivo</th><th>Comparación de episodios</th><th>RMSE de Q</th><th>Error relativo</th><th>Valores Q que cambian</th><th>Acciones greedy que cambian</th><th>Coincidencia de política</th></tr>' +
      conv.map(r => fila([r.objetivo, r.comparacion.replace('-', ' vs. '), `${fmt(r.rmse_mean, 3)} ± ${fmt(r.rmse_std, 3)}`, `${fmt(r.error_relativo_pct_mean, 1)} %`,
        fmt(r.valores_Q_modificados_mean, 1), fmt(r.acciones_greedy_modificadas_mean, 1), fmt(r.coincidencia_politica_pct_mean, 0) + ' %'])).join('');
  } else $('conv').innerHTML = '<p class="pend">El análisis de estabilización no está disponible en esta vista.</p>';
  const DEF = { rmse: 'la raíz del error cuadrático medio entre las dos tablas Q', error_maximo: 'la mayor diferencia absoluta entre un valor Q de una tabla y el de la otra',
    error_maximo_V: 'la mayor diferencia en el valor de estado V(s) = máx Q(s,a)', error_relativo_pct: 'el cambio de la tabla Q relativo a su tamaño (norma de la diferencia ÷ norma de la tabla)',
    coincidencia_politica_pct: 'el porcentaje de estados en los que las dos tablas eligen la misma acción greedy' };
  const explicarConv = (f, fig) => {
    if (!conv) return;
    const m = /^(P\d)_(\d+)_(\d+)_(\d+)\.png$/.exec(f);
    if (m) {
      const r = conv.find(q => q.objetivo === m[1] && q.comparacion === `${m[3]}-${m[4]}`);
      explicar(fig, { muestra: `para ${m[1]} (semilla ${m[2]}), cuánto cambió cada estado del mapa 5 × 5 entre la tabla Q a los ${m[3]} episodios y la tabla a los ${m[4]}: el color y el número de cada celda son el mayor |ΔQ| de ese estado entre sus cuatro acciones. Las celdas en 0 son estados terminales, cuyo Q no se actualiza.`,
        observa: r ? `los valores siguen cambiando (RMSE medio de ${fmt(r.rmse_mean, 3)} en las 5 semillas, error relativo del ${fmt(r.error_relativo_pct_mean, 0)} %), pero la acción greedy cambió en ${fmt(r.acciones_greedy_modificadas_mean, 0)} estados: la política coincide al ${fmt(r.coincidencia_politica_pct_mean, 0)} %.` : '',
        conclusion: 'con ε constante, Q-Learning sigue ajustando los valores indefinidamente, porque cada actualización con α = 0,1 mueve Q un poco hacia la última recompensa observada. Lo que importa para el control es el orden de las acciones en cada estado, y ese ya no cambia: la política está estabilizada aunque los valores numéricos no hayan convergido del todo.' });
    } else {
      const k = f.replace('.png', ''), col = k + '_mean';
      explicar(fig, { muestra: `${DEF[k] || legible(f)}, para cada objetivo y cada par de momentos del entrenamiento (500 vs. 1000, 1000 vs. 2000 y 500 vs. 2000 episodios), con la media y la dispersión de 5 semillas.`,
        observa: conv.map(r => `${r.objetivo} ${r.comparacion.replace('-', '→')}: ${fmt(r[col], k.endsWith('pct') ? 1 : 3)}${k.endsWith('pct') ? ' %' : ''}`).join('; ') + '.',
        conclusion: k === 'coincidencia_politica_pct' ? 'la política greedy es idéntica en todos los casos (100 %): a partir de 500 episodios el agente ya no cambia de decisión en ningún estado.' : 'las diferencias entre tablas no desaparecen con más episodios: los valores Q fluctúan por la exploración y la tasa de aprendizaje constante. Aun así, la política resultante es la misma (ver la gráfica de coincidencia de política).' });
    }
  };
  if (idxC) galeria($('conv-graf'), 'data/analisis_convergencia/graficas', idxC.graficas,
    (a) => /^P\d_/.test(a) ? a.replace('.png', '').replace(/^(P\d)_(\d+)_(\d+)_(\d+)$/, '$1, semilla $2: episodio $3 vs. $4') : legible(a), explicarConv);
})();
