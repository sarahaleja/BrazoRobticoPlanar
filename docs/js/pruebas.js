// Pestaña «Pruebas», secciones 3 y 4 (SIMULADO CON DATOS EXPERIMENTALES):
// Q-Learning sobre los mapas 5 × 5 medidos de la LDR (data/qlocal, data/ldr) y estudios de hiperparámetros
// (data/sensibilidad_hiperparametros, data/analisis_convergencia). Las secciones del robot físico están en fisico.js.
(async () => {
  const $ = (id) => document.getElementById(id);
  const tabla = (id, cab, filas) => { const t = $(id); if (t) t.innerHTML = `<thead><tr>${cab.map(c => `<th>${c}</th>`).join('')}</tr></thead><tbody>` + filas.map(f => `<tr>${f.map(c => `<td>${c}</td>`).join('')}</tr>`).join('') + '</tbody>'; };
  const objs = ['P1', 'P2', 'P3'];
  const FLECHA4 = ['↑', '↓', '→', '←'], NOMBRE4 = ['β₁ +5°', 'β₁ −5°', 'β₂ +5°', 'β₂ −5°'];
  const enlace = (ruta, txt) => `<a href="#codigo=${ruta}"><code>${txt}</code></a>`;

  // Constantes leídas de los archivos fuente copiados al sitio (no se escriben a mano)
  const fuente = async (r) => { try { const x = await fetch('data/codigo/' + r); return x.ok ? x.text() : null; } catch { return null; } };
  const [srcEnt, srcEnv] = await Promise.all([fuente('05_simulacion/entrenamiento_local.py'), fuente('05_simulacion/entorno_experimental.py')]);
  const cte = (src, n) => { const m = src && new RegExp('^' + n + '\\s*=\\s*([^\\n#]+)', 'm').exec(src); return m ? m[1].trim() : null; };
  const umbralesLocales = (() => { const m = srcEnv && /UMBRALES\s*=\s*\{([^}]*)\}/.exec(srcEnv); if (!m) return null;
    return Object.fromEntries([...m[1].matchAll(/"(P\d)"\s*:\s*([\d.]+)/g)].map(x => [x[1], +x[2]])); })();
  const U = umbralesLocales || {};

  const [res, val, conj, ...resto] = await Promise.all([leerTabla('data/qlocal/resumen_general.csv'), leerTabla('data/qlocal/validacion_politica/resumen_validacion.csv'),
    leerTabla('data/ldr/caracterizacion_conjunta.csv'),
    ...objs.map(o => leerTabla(`data/qlocal/${o}_entrenamiento.csv`)), ...objs.map(o => leerTabla(`data/qlocal/${o}_tabla_Q.csv`))]);
  const ent = Object.fromEntries(objs.map((o, i) => [o, resto[i]])), tq = Object.fromEntries(objs.map((o, i) => [o, resto[3 + i]]));
  const mapa = (o) => { const t = conj.filter(r => r.objetivo === o), a1 = [...new Set(t.map(r => r.servo1_deg))].sort((a, b) => a - b), a2 = [...new Set(t.map(r => r.servo2_deg))].sort((a, b) => a - b);
    return { a1, a2, z: a1.map(x => a2.map(y => t.find(r => r.servo1_deg === x && r.servo2_deg === y).adc)) }; };

  // ---------- 3.1 Mapas medidos con el umbral ----------
  if (conj && umbralesLocales) {
    const info = {};
    objs.forEach(o => {
      const { a1, a2, z } = mapa(o), plano = z.flat(); info[o] = { term: plano.filter(v => v >= U[o]).length, max: Math.max(...plano), min: Math.min(...plano), sat: plano.filter(v => v >= 4095).length };
      G.calor($('g-map-' + o), { titulo: `${o}: ADC medido (★ ≥ ${U[o]})`, ex: 'β₂ [°]', ey: 'β₁ [°]', unidad: 'ADC', filas: a1.map(x => fmt(x, 2)), cols: a2.map(x => fmt(x, 2)), z, vmin: 1400, vmax: 4095, ancho: 300,
        resalta: (i, j) => z[i][j] >= U[o], texto: (i, j, v) => v >= U[o] ? '★' : fmt(v / 1000, 1),
        info: (i, j, v) => `β = (${fmt(a1[i], 2)}°, ${fmt(a2[j], 2)}°)<br>ADC <b>${fmt(v, 1)}</b>${v >= U[o] ? '<br>estado terminal' : ''}` });
    });
    explicar('lect-mapas', {
      evalua: 'si cada mapa medido tiene una zona iluminada que el agente pueda identificar solo con la lectura de la LDR. Cada celda es una consigna (β₁, β₂) de la malla de 5° alrededor del objetivo; el número es el ADC en miles y la estrella, una lectura igual o superior al umbral Uₖ que el entorno local usa como condición terminal.',
      observa: objs.map(o => `${o}: ADC entre ${fmt(info[o].min, 0)} y ${fmt(info[o].max, 0)}, ${info[o].term} celda${info[o].term === 1 ? '' : 's'} terminal${info[o].term === 1 ? '' : 'es'} y ${info[o].sat} saturada${info[o].sat === 1 ? '' : 's'} (4095)`).join('; ') + '.',
      interpreta: 'la lectura crece de forma aproximadamente monótona hacia la zona iluminada, lo que da un gradiente que la recompensa puede aprovechar. La saturación en 4095 elimina ese gradiente justo en la zona de llegada: varias celdas vecinas pueden dar la misma lectura máxima.',
      conclusion: 'los tres mapas tienen al menos un estado terminal alcanzable desde todas las celdas, condición necesaria para que el entrenamiento local tenga sentido. Son 25 lecturas por objetivo medidas una vez; no representan la variabilidad entre repeticiones.' });
  } else $('g-mapas').innerHTML = '<p class="pend">Los mapas medidos no están disponibles en esta vista.</p>';

  // ---------- 3.2 Configuración del entrenamiento local ----------
  if (srcEnt && srcEnv) {
    tabla('tabla-ql-conf', ['Parámetro', 'Valor', 'Archivo'], [
      ['Episodios por objetivo', cte(srcEnt, 'EPISODIOS'), enlace('05_simulacion/entrenamiento_local.py', 'entrenamiento_local.py')],
      ['Tasa de aprendizaje α', cte(srcEnt, 'ALPHA'), enlace('05_simulacion/entrenamiento_local.py', 'entrenamiento_local.py')],
      ['Factor de descuento γ', cte(srcEnt, 'GAMMA'), enlace('05_simulacion/entrenamiento_local.py', 'entrenamiento_local.py')],
      ['Exploración ε (constante)', cte(srcEnt, 'EPSILON'), enlace('05_simulacion/entrenamiento_local.py', 'entrenamiento_local.py')],
      ['Semilla', cte(srcEnt, 'SEMILLA'), enlace('05_simulacion/entrenamiento_local.py', 'entrenamiento_local.py')],
      ['Estados / acciones', `25 celdas / ${(srcEnv.match(/^\s+\d+:\s*\(/gm) || []).length} acciones (±5° por servo)`, enlace('05_simulacion/entorno_experimental.py', 'entorno_experimental.py')],
      ['Umbral terminal Uₖ', objs.map(o => `${o}: ${U[o]}`).join(' · '), enlace('05_simulacion/entorno_experimental.py', 'entorno_experimental.py')],
      ['Costo por paso / recompensa terminal', `${cte(srcEnv, 'COSTO_ACCION')} / ${cte(srcEnv, 'RECOMPENSA_TERMINAL')}`, enlace('05_simulacion/entorno_experimental.py', 'entorno_experimental.py')],
      ['Penalización por salir del mapa', `−${cte(srcEnv, 'PENALIZACION_LIMITE')}`, enlace('05_simulacion/entorno_experimental.py', 'entorno_experimental.py')],
      ['Máximo de pasos por episodio', cte(srcEnv, 'MAX_PASOS'), enlace('05_simulacion/entorno_experimental.py', 'entorno_experimental.py')],
      ['Estado inicial', 'aleatorio entre las celdas no terminales', enlace('05_simulacion/entorno_experimental.py', 'entorno_experimental.py')]]);
  }

  // ---------- 3.3 Resultados y curvas ----------
  if (!res) { $('ql-contenido').innerHTML = '<p class="pend">Los resultados del Q-Learning local no están disponibles en esta vista.</p>'; }
  else {
    tabla('tabla-ql', ['Objetivo', 'Episodios', 'Éxito en entrenamiento', 'Éxito en los últimos 100', 'Pasos medios (primeros 100 → últimos 100)', 'Estados iniciales evaluados', 'Éxito greedy', 'Pasos greedy medios', 'Trayectorias mínimas'],
      res.map(r => [r.objetivo, r.episodios, fmt(r.exito_entrenamiento_pct, 1) + ' %', fmt(r.exito_ultimos_100_pct, 0) + ' %', `${fmt(r.pasos_primeros_100, 2)} → ${fmt(r.pasos_ultimos_100, 2)}`, r.estados_evaluados, fmt(r.exito_greedy_pct, 0) + ' %', fmt(r.pasos_greedy_promedio, 2), fmt(r.trayectorias_minimas_pct, 1) + ' %']));
    if (val) tabla('tabla-ql-val', ['Objetivo', 'Estados terminales', 'Estados evaluados', 'Éxitos', 'Ciclos', 'Pasos medios / mínimos', 'Eficiencia media', 'Trayectorias óptimas'],
      val.map(r => [r.objetivo, r.estados_terminales, r.estados_evaluados, `${r.exitos} (${fmt(r.tasa_exito_pct, 0)} %)`, r.ciclos, `${fmt(r.pasos_promedio, 2)} / ${fmt(r.pasos_minimos_promedio, 2)}`, fmt(r.eficiencia_promedio_pct, 1) + ' %', `${r.trayectorias_optimas} (${fmt(r.trayectorias_optimas_pct, 1)} %)`]));
    const VENT = 20, movil = (t, k) => t.map((r, i) => { const w = t.slice(Math.max(0, i - VENT + 1), i + 1); return { x: r.episodio, y: media(w.map(q => q[k])) }; });
    const METR = { 'Recompensa por episodio': ['recompensa_total', 3], 'Pasos por episodio': ['pasos', 2], 'Acciones inválidas por episodio': ['acciones_invalidas', 2] };
    selector($('sel-ql-met'), Object.keys(METR), (m) => {
      const [k, d] = METR[m];
      G.lineas($('g-ql-curvas'), { titulo: `${m} (media móvil de ${VENT} episodios)`, ex: 'Episodio', ey: m.split(' ')[0], alto: 260, dy: d,
        series: objs.filter(o => ent[o]).map(o => ({ nombre: o, color: COLOR[o], pts: movil(ent[o], k) })) });
      const ini = (o) => media(ent[o].slice(0, 100).map(r => r[k])), fin = (o) => media(ent[o].slice(-100).map(r => r[k]));
      explicar('g-ql-curvas', {
        evalua: `cómo cambia ${m.toLowerCase()} a lo largo de los episodios de entrenamiento sobre el mapa medido. Cada punto es la media de los últimos ${VENT} episodios, para que la tendencia no quede oculta por la variación entre episodios (cada uno empieza en una celda aleatoria).`,
        observa: `media en los primeros 100 episodios → últimos 100: ${objs.filter(o => ent[o]).map(o => `${o}: ${fmt(ini(o), d)} → ${fmt(fin(o), d)}`).join('; ')}.`,
        interpreta: k === 'recompensa_total' ? 'la recompensa sube en las primeras decenas de episodios y luego se estabiliza: con 25 estados y 4 acciones, la tabla Q se llena muy pronto. Las fluctuaciones posteriores provienen de la exploración (ε constante) y del estado inicial aleatorio, no de un olvido.'
          : k === 'pasos' ? 'el agente aprende caminos más cortos hasta la zona iluminada; no llega al mínimo teórico porque sigue explorando durante el entrenamiento. La política sin exploración se evalúa en §3.4.'
          : 'las salidas del mapa se vuelven raras: la penalización enseña al agente a no mover los servos fuera de la región medida.',
        conclusion: 'en el entorno local el aprendizaje es rápido y estable. Es evidencia de que la recompensa basada en la LDR está bien planteada, pero no de que el robot aprenda igual de rápido: allí el espacio de estados es 46 veces mayor y cada episodio dura minutos.' });
    });

    // ---------- 3.4 Política local ----------
    if (conj) selector($('sel-ql-pol'), objs, (o) => {
      const { a1, a2, z } = mapa(o), Q = tq[o];
      const accion = (i, j) => { const f = Q[i * 5 + j], q = [f['S1 +5'], f['S1 -5'], f['S2 +5'], f['S2 -5']]; return q.indexOf(Math.max(...q)); };
      G.calor($('g-ql-pol'), { titulo: `Política greedy sobre el mapa medido de ${o} (borde y ★: ADC ≥ ${U[o]})`, ex: 'Servo 2, β₂ [°]', ey: 'Servo 1, β₁ [°]', unidad: 'ADC',
        filas: a1.map(x => fmt(x, 2)), cols: a2.map(x => fmt(x, 2)), z, vmin: 1400, vmax: 4095,
        resalta: (i, j) => z[i][j] >= U[o], texto: (i, j, v) => v >= U[o] ? '★' : FLECHA4[accion(i, j)],
        info: (i, j, v) => `β = (${fmt(a1[i], 2)}°, ${fmt(a2[j], 2)}°) · ADC ${fmt(v, 0)}<br>${v >= U[o] ? '<b>estado terminal</b>' : `acción greedy: <b>${NOMBRE4[accion(i, j)]}</b>`}` });
      const vr = (val || []).find(r => r.objetivo === o);
      explicar('g-ql-pol', {
        evalua: `la política aprendida sobre el mapa de ${o}: el fondo es la lectura medida y la flecha, la acción con mayor Q (↑/↓ cambian β₁, →/← cambian β₂).`,
        observa: vr ? `siguiendo las flechas desde cualquier celda se llega a una estrella. En la validación sin exploración la política llegó desde ${vr.exitos} de ${vr.estados_evaluados} estados iniciales, con ${vr.ciclos} ciclos, eficiencia media de ${fmt(vr.eficiencia_promedio_pct, 1)} % y el camino más corto en el ${fmt(vr.trayectorias_optimas_pct, 0)} % de los casos.` : '',
        interpreta: 'las flechas apuntan hacia la zona más iluminada sin que el agente conozca la posición del objetivo ni use cinemática inversa: la dirección se aprende solo de la recompensa.',
        conclusion: 'el nivel 2 de la estrategia se cumple: con lecturas reales, Q-Learning tabular encuentra una política que llega desde todos los estados. Esa política no se usa en el robot; lo que se traslada es el diseño de la recompensa.' });
    });
  }

  // ---------- 4. Hiperparámetros ----------
  const [ms, porConf, conv, idxC] = await Promise.all([leerJSON('data/sensibilidad_hiperparametros/metadatos_experimento.json'),
    leerTabla('data/sensibilidad_hiperparametros/estadisticas_por_configuracion.csv'), leerTabla('data/analisis_convergencia/estadisticas_convergencia.csv'), leerJSON('data/analisis_convergencia/indice.json')]);
  if (ms && porConf) {
    const b = ms.configuracion_base;
    $('hiper-meta').innerHTML = `<b>Sensibilidad (${ms.metodo}).</b> Base α = ${b.alpha}, γ = ${b.gamma}, ε = ${b.epsilon}, ${b.episodios} episodios; se cambia un factor a la vez: ${ms.configuraciones.length} configuraciones × ${ms.semillas.length} semillas × ${ms.objetivos.length} objetivos (corrida <code>${ms.experimento}</code>). ` +
      (conv ? `<b>Estabilización de Q.</b> Se comparan las tablas obtenidas con distinto número de episodios (${[...new Set(conv.map(r => r.comparacion))].join(', ')}) para cada objetivo (corrida <code>${idxC ? idxC.corrida : '—'}</code>).` : '');
    const rango = (o, k) => { const v = porConf.filter(r => r.objetivo === o).map(r => r[k]); return [Math.min(...v), Math.max(...v)]; };
    const fr = (a, d, u = '') => a[0] === a[1] ? fmt(a[0], d) + u : `${fmt(a[0], d)}–${fmt(a[1], d)}${u}`;
    const cv = (o) => conv && conv.filter(r => r.objetivo === o).map(r => r.coincidencia_politica_pct_mean);
    tabla('tabla-hiper-rango', ['Objetivo', 'Configuraciones', 'Éxito greedy (rango entre configuraciones)', 'Eficiencia greedy', 'Trayectorias mínimas', 'Coincidencia de la política greedy entre tablas de distinto nº de episodios'],
      objs.map(o => [o, porConf.filter(r => r.objetivo === o).length, fr(rango(o, 'exito_greedy_pct_mean'), 0, ' %'), fr(rango(o, 'eficiencia_pct_mean'), 1, ' %'), fr(rango(o, 'trayectorias_minimas_pct_mean'), 1, ' %'),
        cv(o) && cv(o).length ? fr([Math.min(...cv(o)), Math.max(...cv(o))], 1, ' %') : '—']));
    const ex = objs.map(o => rango(o, 'exito_greedy_pct_mean')), ef = objs.map(o => rango(o, 'eficiencia_pct_mean'));
    explicar('lect-hiper', {
      evalua: 'cuánto cambian los indicadores de la política greedy al variar α, γ, ε y el número de episodios. Los valores son medias sobre las semillas; la tabla muestra el rango entre todas las configuraciones probadas.',
      observa: `${Math.min(...ex.map(r => r[0])) === Math.max(...ex.map(r => r[1])) ? `el éxito greedy es ${fmt(ex[0][0], 0)} % en todas las configuraciones y objetivos` : `el éxito greedy varía entre ${fmt(Math.min(...ex.map(r => r[0])), 0)} % y ${fmt(Math.max(...ex.map(r => r[1])), 0)} %`}; lo que cambia es la eficiencia, entre ${fmt(Math.min(...ef.map(r => r[0])), 1)} % y ${fmt(Math.max(...ef.map(r => r[1])), 1)} %.`,
      interpreta: 'el éxito greedy no discrimina entre configuraciones: en un entorno de 25 estados todas aprenden a llegar. Las diferencias aparecen en la calidad del camino (eficiencia y trayectorias mínimas), pero con pocas semillas por configuración y un diseño de un factor a la vez, que no explora interacciones, no permiten declarar una configuración óptima.',
      conclusion: 'los hiperparámetros del robot se eligieron por criterios del problema físico (tabla siguiente) y no como resultado de una optimización. Esta es una limitación declarada.' });
  } else $('tabla-hiper-rango').outerHTML = '<p class="pend">Los estudios de hiperparámetros no están disponibles en esta vista.</p>';
  // Tabla de la configuración seleccionada: los valores del robot salen del firmware (fisico.js publica window.FIRMWARE)
  const fw = await (window.firmwareGlobal || Promise.resolve(null));
  const vf = (n) => fw && fw.cte[n] ? `<a href="${fw.url(fw.cte[n].linea)}" target="_blank" rel="noopener">${fw.cte[n].valor}</a>` : '—';
  tabla('tabla-hiper-sel', ['Parámetro', 'Robot (firmware)', 'Entorno local', 'Evidencia que respalda la elección', 'Limitación'], [
    ['α (tasa de aprendizaje)', vf('ALPHA'), cte(srcEnt, 'ALPHA') ?? '—', 'Valor base del estudio de sensibilidad; en el entorno local, α = 0,3 y 0,5 no mejoran el éxito greedy (tabla anterior). Un α pequeño amortigua la variación de la lectura de la LDR entre visitas a la misma transición.', 'Con pocas visitas por par (s, a), un α pequeño propaga el valor lentamente.'],
    ['γ (factor de descuento)', vf('GAMMA'), cte(srcEnt, 'GAMMA') ?? '—', 'Episodios de hasta 100 pasos: γ cercano a 1 mantiene visible la recompensa terminal desde lejos (γ⁹⁹ ≈ 0,37).', 'No se estudió en el robot.'],
    ['ε (exploración, constante)', vf('EPSILON'), cte(srcEnt, 'EPSILON') ?? '—', 'La configuración con ε = 0,2 está entre las evaluadas en el estudio OFAT. En el robot se usó un valor mayor que en el entorno local porque el espacio es 46 veces más grande.', 'ε constante: no hay decaimiento, así que el entrenamiento nunca deja de explorar.'],
    ['Máximo de pasos', vf('MAX_PASOS'), cte(srcEnv, 'MAX_PASOS') ?? '—', 'Acota la duración de cada episodio físico (cada paso incluye la espera de estabilización).', 'Un episodio truncado no aporta la recompensa terminal.'],
    ['Episodios', 'bloques TRAIN de 5 y 10 (§5.4)', cte(srcEnt, 'EPISODIOS') ?? '—', 'Limitado por el tiempo de robot disponible.', 'Muy pocos episodios para estabilizar Q (§6).']]);
})();
