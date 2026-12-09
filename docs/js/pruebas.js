// Pestaña «Pruebas»: (A) entrenamiento y validación en el robot (EXPERIMENTAL, data/fisico.json extraído de los
// registros seriales) y (B) Q-Learning sobre el mapa de la LDR medido (SIMULADO con datos medidos, data/qlocal/).
(async () => {
  const $ = (id) => document.getElementById(id);
  const D = await window.cargarDatos, p = D.params;
  const tabla = (id, cab, filas) => { $(id).innerHTML = `<tr>${cab.map(c => `<th>${c}</th>`).join('')}</tr>` + filas.map(f => `<tr>${f.map(c => `<td>${c}</td>`).join('')}</tr>`).join(''); };
  // Umbral óptico de llegada usado en cada sesión (informes de entrenamiento_fisico/P1, P2 y P3; entorno_experimental.py)
  const UMBRAL = { P1: 4000, P2: 3700, P3: 4000 }, DIST_MAX = 30;
  // Advertencias de cada sesión, tomadas de los informes de 07_validacion/resultados/entrenamiento_fisico/
  const NOTAS = {
    P1: 'Los bloques TRAIN 5 y TRAIN 10 se ejecutaron seguidos sin borrar la tabla Q.',
    P2: 'Los bloques se ejecutaron sin borrar la tabla Q; el registro 2 repetía la validación inicial del registro 1 y se cuenta una sola vez. La primera validación greedy no llegó; la final sí.',
    P3: 'El registro 2 (TRAIN 10 interrumpido) se hizo con el servo 1 desconectado: se conserva, pero <b>no es entrenamiento físico válido</b>. Antes de los registros 3 y 4 se borró la tabla (CLEAR), así que esos bloques no son acumulativos. La política final sale solo del registro 4.'
  };
  const FLECHA = ['↑', '↓', '→', '←', '⇑', '⇓', '⇒', '⇐'];
  const NOMBRE_ACC = ['β₁ +5°', 'β₁ −5°', 'β₂ +5°', 'β₂ −5°', 'β₁ +15°', 'β₁ −15°', 'β₂ +15°', 'β₂ −15°'];

  // ---------- (A) Robot físico ----------
  let animar = null;
  window.rehacerLienzo = (id) => { const v = $(id), n = v.cloneNode(false); n.width = +(v.dataset.w || v.width); n.height = +(v.dataset.h || v.height); delete n.dataset.w; delete n.dataset.h; n.removeAttribute('style'); v.replaceWith(n); return n; };
  const fis = await leerJSON('data/fisico.json');
  if (!fis) $('fis-contenido').innerHTML = '<p class="pend">Los registros del entrenamiento físico no están disponibles en esta vista.</p>';
  else selector($('sel-fis'), Object.keys(fis), (o) => mostrarFisico(o, fis[o]));

  function mostrarFisico(o, v) {
    const tr = v.episodios.filter(e => e.entrenar), val = v.episodios.filter(e => !e.entrenar);
    tr.forEach((e, i) => { e.n = i + 1; });
    const ult = val[val.length - 1], horas = tr.reduce((s, e) => s + e.duracion_s, 0) / 3600;
    $('fis-tarjetas').innerHTML = [
      [`${tr.length}`, 'episodios de entrenamiento'], [`${tr.filter(e => e.exito).length} (${fmt(100 * tr.filter(e => e.exito).length / tr.length, 0)} %)`, 'episodios que llegaron'],
      [`${tr.reduce((s, e) => s + e.pasos, 0)}`, 'movimientos del robot'], [`${fmt(horas, 2)} h`, 'de entrenamiento cronometrado'],
      [ult ? (ult.exito ? `llegó en ${ult.pasos} pasos` : `no llegó (${ult.pasos} pasos)`) : '—', 'validación greedy final (ε = 0)']]
      .map(([a, b]) => `<div class="tarjeta"><b>${a}</b><span>${b}</span></div>`).join('');
    $('fis-nota').innerHTML = NOTAS[o] ? '<b>Cómo leer esta sesión:</b> ' + NOTAS[o] : '';
    const bloques = [...new Set(tr.map(e => e.registro))];
    const vrefs = bloques.slice(1).map(r => { const e0 = tr.find(e => e.registro === r); return { x: e0.n - .5, etq: 'reg. ' + r }; });
    tabla('tabla-fis-bloques', ['Registro', 'Episodios de entrenamiento', 'Llegaron', 'Pasos medios', 'Retorno medio', 'Validaciones greedy'],
      [...new Set(v.episodios.map(e => e.registro))].map(r => { const t = tr.filter(e => e.registro === r), g = val.filter(e => e.registro === r);
        return [r, t.length || '—', t.length ? `${t.filter(e => e.exito).length} (${fmt(100 * t.filter(e => e.exito).length / t.length, 0)} %)` : '—',
          t.length ? fmt(media(t.map(e => e.pasos)), 1) : '—', t.length ? fmt(media(t.map(e => e.retorno)), 3) : '—',
          g.length ? g.map(e => e.exito ? `llegó en ${e.pasos} pasos` : `no llegó (${e.pasos})`).join('; ') : '—']; }));
    const pts = (k, d) => tr.map(e => ({ x: e.n, y: e[k], hueco: !e.exito, etq: `${fmt(e[k], d)} ${e.exito ? '(llegó)' : '(no llegó)'}` }));
    G.lineas($('g-fis-pasos'), { titulo: `Movimientos por episodio — ${o}`, ex: 'Episodio de entrenamiento', ey: 'Movimientos', ymin: 0, alto: 230, vrefs,
      series: [{ nombre: 'Movimientos', color: COLOR[o], puntos: true, pts: pts('pasos', 0) }], refs: [{ y: 100, etq: 'máximo de pasos (truncamiento)' }] });
    G.lineas($('g-fis-ret'), { titulo: `Recompensa acumulada (retorno) por episodio — ${o}`, ex: 'Episodio de entrenamiento', ey: 'Retorno', alto: 230, vrefs,
      series: [{ nombre: 'Retorno', color: COLOR[o], puntos: true, pts: pts('retorno', 3) }], refs: [{ y: 0, etq: '0' }] });
    {
      const blq = bloques.map(r => tr.filter(e => e.registro === r)), pri = blq[0], ult = blq[blq.length - 1];
      const ok = tr.filter(e => e.exito), no = tr.filter(e => !e.exito);
      const tasa = (b) => `${b.filter(e => e.exito).length} de ${b.length}`;
      explicar('g-fis-pasos', {
        muestra: `cuántos movimientos necesitó el robot en cada episodio de entrenamiento de ${o}, en orden cronológico. Si el episodio llegó, el punto está relleno; si se agotaron los 100 pasos sin llegar (truncamiento), está hueco. Las líneas verticales separan las sesiones de captura (registros).`,
        observa: `en el primer registro llegaron ${tasa(pri)} episodios y en el último, ${tasa(ult)}. Los episodios exitosos usaron en promedio ${fmt(media(ok.map(e => e.pasos)), 1)} movimientos${ok.length ? ` (el más corto, ${Math.min(...ok.map(e => e.pasos))})` : ''}. Los que no llegaron se cortaron siempre a los 100.`,
        conclusion: `la bajada de los puntos por debajo de 100 a medida que avanza el entrenamiento es la evidencia de aprendizaje: la tabla Q acumula experiencia y el agente encuentra el objetivo con menos movimientos. Como ε = 0,2 durante el entrenamiento, uno de cada cinco movimientos es aleatorio, así que la curva no baja de forma monótona: hay episodios malos incluso al final. Son pocos episodios dependientes entre sí, así que es una tendencia, no una convergencia demostrada.${o === 'P3' ? ' En P3 los registros 3 y 4 empezaron con la tabla borrada, por lo que el aprendizaje no se acumula entre ellos.' : ''}` });
      explicar('g-fis-ret', {
        muestra: 'la recompensa total (retorno) de cada episodio: la suma de todas las recompensas recibidas, sin descuento. Cada paso suma lo que se acercó, lo que subió la luz y un costo de −0,01; llegar suma +1 y una acción fuera de rango, −1.',
        observa: `los episodios que llegaron tienen retorno medio ${fmt(media(ok.map(e => e.retorno)), 2)}, y los que no llegaron, ${no.length ? fmt(media(no.map(e => e.retorno)), 2) : '—'}. Los valores más negativos coinciden con episodios con varias acciones inválidas (${fmt(Math.max(...tr.map(e => e.invalidas)), 0)} como máximo), porque cada una resta 1.`,
        conclusion: 'el retorno separa con claridad los episodios buenos de los malos y sube cuando el agente aprende a evitar los límites y a llegar. Es la curva de «recompensa acumulada contra episodios» que pide el enunciado, medida en el robot real.' });
    }
    tabla('tabla-fis', ['Registro', 'Episodio', 'Tipo', 'Pasos', 'Retorno', '¿Llegó?', 'Inválidas', 'ADC final', 'Duración [s]'],
      v.episodios.map(e => [e.registro, e.entrenar ? e.n : '—', e.entrenar ? 'entrenamiento' : 'validación (greedy)', e.pasos, fmt(e.retorno, 3), e.exito ? 'sí' : 'no', e.invalidas, fmt(e.adc_final, 2), fmt(e.duracion_s, 1)]));

    // Reproductor de episodios
    const con = v.episodios.filter(e => e.trayectoria.length);
    const sel = $('fis-episodio');
    sel.innerHTML = con.map((e, i) => `<option value="${i}">${e.entrenar ? `Entrenamiento ${e.n}` : 'Validación greedy (registro ' + e.registro + ')'} — ${e.pasos} pasos, ${e.exito ? 'llegó' : 'no llegó'}</option>`).join('');
    sel.value = con.length - 1;
    const T = crearTablero(rehacerLienzo('fis-lienzo'), p), slider = $('fis-paso'), info = $('fis-info');
    let e = null, timer = null;
    const parar = () => { clearInterval(timer); timer = null; $('fis-play').textContent = 'Reproducir'; };
    function cuadro(k) {
      const t = e.trayectoria, color = T.col('--c-' + o);
      T.base(o); T.trazo(t.slice(0, k + 1).map(q => fkExp(q.b1, q.b2)[1]), color); T.brazo(t[k].b1, t[k].b2, color);
      const q = t[k];
      info.innerHTML = `Paso <b>${q.paso}</b>/${t.length} · acción ${q.accion} (${NOMBRE_ACC[q.accion]})${q.invalida ? ' <span class="pend">inválida</span>' : ''} · β = (${q.b1}°, ${q.b2}°) · ADC <b>${fmt(q.adc, 0)}</b> · d = ${fmt(q.dist, 1)} mm · r = ${fmt(q.r, 3)}${q.terminal ? ' · <b>llegó</b>' : ''}`;
    }
    function cargar() {
      parar(); e = con[+sel.value]; slider.max = e.trayectoria.length - 1; slider.value = 0; cuadro(0);
      const t = e.trayectoria;
      G.lineas($('g-fis-adc'), { titulo: 'Lectura de la LDR en cada paso', ex: 'Paso', ey: 'ADC', ymin: 0, ymax: 4200, alto: 200, dy: 0,
        series: [{ nombre: 'ADC', color: COLOR[o], pts: t.map(q => ({ x: q.paso, y: q.adc })) }], refs: [{ y: UMBRAL[o], etq: `umbral de llegada ${UMBRAL[o]}` }] });
      G.lineas($('g-fis-dist'), { titulo: 'Distancia nominal al objetivo (cinemática directa)', ex: 'Paso', ey: 'Distancia [mm]', ymin: 0, alto: 200, dy: 1,
        series: [{ nombre: 'Distancia', color: COLOR[o], pts: t.map(q => ({ x: q.paso, y: q.dist })) }], refs: [{ y: DIST_MAX, etq: `${DIST_MAX} mm` }] });
      const iC = t.findIndex(q => q.dist <= DIST_MAX), iU = t.findIndex(q => q.adc >= UMBRAL[o]);
      let osc = 0; for (let k = 2; k < t.length; k++) if (t[k].b1 === t[k - 2].b1 && t[k].b2 === t[k - 2].b2 && (t[k].b1 !== t[k - 1].b1 || t[k].b2 !== t[k - 1].b2)) osc++;
      const amax = Math.max(...t.map(q => q.adc)), dmin = Math.min(...t.map(q => q.dist)), fin = t[t.length - 1];
      const tipo = e.entrenar ? `el episodio de entrenamiento ${e.n}` : 'la validación greedy (sin exploración ni aprendizaje)';
      explicar('g-fis-adc', {
        muestra: `la lectura de la LDR después de cada movimiento en ${tipo} de ${o}. La línea discontinua es el umbral de llegada (${UMBRAL[o]}).`,
        observa: `la lectura empieza en ${fmt(t[0].adc, 0)}, llega a un máximo de ${fmt(amax, 0)} y ${iU >= 0 ? `supera el umbral por primera vez en el paso ${t[iU].paso}` : 'nunca supera el umbral'}. ${osc ? `Hay ${osc} pasos en los que el brazo vuelve a la pose de dos pasos antes: oscila entre poses vecinas mientras la lectura sube y baja.` : 'El recorrido no tiene idas y vueltas entre poses vecinas.'}`,
        conclusion: fin.terminal ? `el episodio termina en el paso ${fin.paso} porque se cumplen las dos condiciones: lectura ≥ ${UMBRAL[o]} y distancia ≤ ${DIST_MAX} mm. ${osc ? 'La oscilación muestra la limitación del sistema: con la misma consigna la LDR no siempre da la misma lectura, así que el agente repite movimientos hasta que una lectura supera el umbral.' : ''}` : `el episodio se cortó a los ${t.length} pasos sin cumplir la condición de llegada.` });
      explicar('g-fis-dist', {
        muestra: 'la distancia entre la punta y el objetivo después de cada movimiento, calculada con la cinemática directa a partir de las consignas (no es una medición con regla). La línea discontinua marca 30 mm, la condición geométrica de llegada.',
        observa: `la distancia baja de ${fmt(t[0].dist, 0)} mm a un mínimo de ${fmt(dmin, 1)} mm. ${iC >= 0 ? `La punta entra a menos de 30 mm en el paso ${t[iC].paso}` : 'Nunca entra a menos de 30 mm'}${iC >= 0 && iU >= 0 && t[iU].paso > t[iC].paso ? `, pero la luz no supera el umbral hasta el paso ${t[iU].paso}` : ''}.`,
        conclusion: 'al comparar las dos gráficas se ve por qué la llegada se confirma con la luz y no solo con la geometría: estar cerca según la cinemática directa no garantiza que el LED ilumine la LDR. La distancia sí ayuda en la recompensa a orientar al agente en las primeras etapas, cuando la LDR todavía no ve el LED.' });
    }
    sel.onchange = cargar; slider.oninput = () => { parar(); cuadro(+slider.value); };
    $('fis-play').onclick = () => {
      if (timer) return parar();
      if (+slider.value >= +slider.max) slider.value = 0;
      $('fis-play').textContent = 'Pausa';
      timer = setInterval(() => { if (+slider.value >= +slider.max) return parar(); slider.value = +slider.value + 1; cuadro(+slider.value); }, 180);
    };
    animar = parar; cargar();

    // Mapa de la política aprendida (última exportación de la tabla Q)
    if (!v.q_final) { $('g-fis-pol').innerHTML = `<p class="pend">No hay una exportación de la tabla Q de ${o} en el repositorio; el mapa de la política queda pendiente.</p>`; return; }
    const filas = v.q_final.filas, b1s = [...new Set(filas.map(r => r[0]))].sort((a, b) => a - b), b2s = [...new Set(filas.map(r => r[1]))].sort((a, b) => a - b);
    const idx = new Map(filas.map(r => [r[0] + ',' + r[1], r.slice(2)]));
    const z = b1s.map(a => b2s.map(b => { const q = idx.get(a + ',' + b); return q && q.some(x => x !== 0) ? Math.max(...q) : null; }));
    const vals = z.flat().filter(x => x != null), visit = vals.length;
    const c = p.montaje_experimental.consignas_deg, ini = c.inicio;
    G.calor($('g-fis-pol'), { titulo: `Política greedy aprendida en ${o} (estados con Q ≠ 0: ${visit} de ${filas.length})${v.q_final.origen ? ' — tabla ' + v.q_final.origen : ''}`, ex: 'β₂ [°]', ey: 'β₁ [°]',
      unidad: 'máx. Q del estado', filas: b1s, cols: b2s, z, vmin: Math.min(...vals), vmax: Math.max(...vals), ancho: 760, celda: 15, minTexto: 10,
      resalta: (i, j) => (b1s[i] === ini[0] && b2s[j] === ini[1]) || (c[o] && Math.abs(b1s[i] - c[o][0]) <= 2.5 && Math.abs(b2s[j] - c[o][1]) <= 2.5),
      texto: (i, j, x) => { if (x == null) return ''; const q = idx.get(b1s[i] + ',' + b2s[j]); return FLECHA[q.indexOf(Math.max(...q))]; },
      info: (i, j, x) => { const q = idx.get(b1s[i] + ',' + b2s[j]); if (!q || x == null) return `β = (${b1s[i]}°, ${b2s[j]}°)<br>sin visitar (Q = 0)`;
        const a = q.indexOf(Math.max(...q)); return `β = (${b1s[i]}°, ${b2s[j]}°)<br>acción greedy: <b>${a} (${NOMBRE_ACC[a]})</b><br>máx. Q = ${fmt(x, 3)}`; } });
    const top10 = filas.filter(r => r.slice(2).some(x => x !== 0)).sort((u, w) => Math.max(...w.slice(2)) - Math.max(...u.slice(2))).slice(0, 10);
    explicar('g-fis-pol', {
      muestra: `${v.q_final.origen ? `la tabla Q de ${o} ${v.q_final.origen}: se obtuvo repitiendo, con la misma regla de Q-Learning, las ${tr.reduce((q, e) => q + e.pasos, 0)} transiciones del entrenamiento registradas por el puerto serie (en P1 no se guardó una exportación EXPORT). Se comprobó que coincide exactamente con la que carga el firmware de validación final.` : `la tabla Q que exportó el ESP32 al terminar el entrenamiento de ${o}.`} Se muestra como mapa de estados. Cada celda es una pose (β₁ en filas, β₂ en columnas); la flecha es la acción que el agente elegiría sin explorar (la de mayor Q) y el color, ese valor máximo de Q. Las celdas vacías son estados que el agente nunca visitó (Q sigue en 0). Las celdas con borde son la pose inicial y la consigna del objetivo.`,
      observa: `el agente visitó ${visit} de ${filas.length} estados (${fmt(100 * visit / filas.length, 0)} %); el resto del espacio de trabajo quedó sin explorar. ${c[o] ? (() => { const n = top10.filter(r => Math.hypot(r[0] - c[o][0], r[1] - c[o][1]) <= 15).length, r0 = top10[0];
        return `El estado con mayor Q es (${r0[0]}°, ${r0[1]}°). De los 10 estados con mayor Q, ${n} están a menos de 15° de la consigna (${c[o].join('°, ')}°)${n >= 6 ? ': el valor se concentra cerca del objetivo, desde donde se propaga hacia atrás con cada actualización.' : '; el resto está en zonas que el agente recorrió al explorar, porque con tan pocos episodios los valores todavía no se han propagado de forma ordenada desde el objetivo.'}`; })() : ''}`,
      conclusion: 'con pocos episodios el agente no necesita explorar todo el espacio: aprende caminos desde la pose inicial. La contrapartida es que en los estados no visitados la política no está definida, y si el brazo empezara desde otra pose no sabría qué hacer. Por eso la validación se hace desde la misma pose inicial del entrenamiento.' });
  }
  document.addEventListener('pestana', (e) => { if (e.detail !== 'pruebas' && animar) animar(); });

  // ---------- (B) Q-Learning sobre el mapa medido ----------
  const objs = ['P1', 'P2', 'P3'];
  const [res, val, conj, ...resto] = await Promise.all([leerTabla('data/qlocal/resumen_general.csv'), leerTabla('data/qlocal/validacion_politica/resumen_validacion.csv'),
    leerTabla('data/ldr/caracterizacion_conjunta.csv'),
    ...objs.map(o => leerTabla(`data/qlocal/${o}_entrenamiento.csv`)), ...objs.map(o => leerTabla(`data/qlocal/${o}_tabla_Q.csv`))]);
  const ent = Object.fromEntries(objs.map((o, i) => [o, resto[i]])), tq = Object.fromEntries(objs.map((o, i) => [o, resto[3 + i]]));
  if (!res) { $('ql-contenido').innerHTML = '<p class="pend">Los resultados del Q-Learning local no están disponibles en esta vista.</p>'; return; }
  tabla('tabla-ql', ['Objetivo', 'Episodios', 'Éxito en los últimos 100', 'Pasos medios (primeros 100 → últimos 100)', 'Estados iniciales evaluados', 'Éxito greedy', 'Pasos greedy medios', 'Trayectorias mínimas'],
    res.map(r => [r.objetivo, r.episodios, fmt(r.exito_ultimos_100_pct, 0) + ' %', `${fmt(r.pasos_primeros_100, 2)} → ${fmt(r.pasos_ultimos_100, 2)}`, r.estados_evaluados, fmt(r.exito_greedy_pct, 0) + ' %', fmt(r.pasos_greedy_promedio, 2), fmt(r.trayectorias_minimas_pct, 1) + ' %']));
  if (val) tabla('tabla-ql-val', ['Objetivo', 'Estados terminales', 'Estados evaluados', 'Éxitos', 'Ciclos', 'Pasos medios / mínimos', 'Eficiencia media', 'Trayectorias óptimas'],
    val.map(r => [r.objetivo, r.estados_terminales, r.estados_evaluados, `${r.exitos} (${fmt(r.tasa_exito_pct, 0)} %)`, r.ciclos, `${fmt(r.pasos_promedio, 2)} / ${fmt(r.pasos_minimos_promedio, 2)}`, fmt(r.eficiencia_promedio_pct, 1) + ' %', `${r.trayectorias_optimas} (${fmt(r.trayectorias_optimas_pct, 1)} %)`]));
  const VENT = 20, movil = (t, k) => t.map((r, i) => { const w = t.slice(Math.max(0, i - VENT + 1), i + 1); return { x: r.episodio, y: media(w.map(q => q[k])) }; });
  const METR = { 'Recompensa por episodio': ['recompensa_total', 3], 'Pasos por episodio': ['pasos', 2] };
  selector($('sel-ql-met'), Object.keys(METR), (m) => {
    const [k, d] = METR[m];
    G.lineas($('g-ql-curvas'), { titulo: `${m} (media móvil de ${VENT} episodios)`, ex: 'Episodio', ey: m.split(' ')[0], alto: 260, dy: d,
      series: objs.filter(o => ent[o]).map(o => ({ nombre: o, color: COLOR[o], pts: movil(ent[o], k) })) });
    const ini = (o) => media(ent[o].slice(0, 100).map(r => r[k])), fin = (o) => media(ent[o].slice(-100).map(r => r[k]));
    explicar('g-ql-curvas', {
      muestra: `${m.toLowerCase()} durante los 1000 episodios de entrenamiento sobre el mapa medido, una curva por objetivo. Para que la tendencia se lea mejor, cada punto es el promedio de los últimos ${VENT} episodios (media móvil).`,
      observa: `promedio en los primeros 100 episodios frente a los últimos 100: ${objs.filter(o => ent[o]).map(o => `${o}: ${fmt(ini(o), d)} → ${fmt(fin(o), d)}`).join('; ')}. ${k === 'pasos' ? 'El número de pasos baja y se estabiliza.' : 'La recompensa sube muy rápido en los primeros episodios y luego se mantiene con pequeñas fluctuaciones.'}`,
      conclusion: k === 'pasos' ? 'el agente aprende caminos más cortos hasta la celda iluminada. Los pasos no llegan al mínimo teórico porque se sigue explorando con ε = 0,1 y los estados iniciales son aleatorios; la política sin exploración se evalúa en la tabla de validación.' : 'como el mapa es pequeño (25 estados) el aprendizaje es casi inmediato: en pocas decenas de episodios la recompensa alcanza su nivel final. Las fluctuaciones posteriores se deben a la exploración (ε = 0,1) y a que cada episodio empieza en un estado distinto, no a que el agente olvide.' });
  });
  if (conj) selector($('sel-ql-pol'), objs, (o) => {
    const t = conj.filter(r => r.objetivo === o), a1 = [...new Set(t.map(r => r.servo1_deg))].sort((a, b) => a - b), a2 = [...new Set(t.map(r => r.servo2_deg))].sort((a, b) => a - b);
    const z = a1.map(x => a2.map(y => t.find(r => r.servo1_deg === x && r.servo2_deg === y).adc)), Q = tq[o];
    const accion = (i, j) => { const f = Q[i * 5 + j], q = [f['S1 +5'], f['S1 -5'], f['S2 +5'], f['S2 -5']]; return q.indexOf(Math.max(...q)); };
    G.calor($('g-ql-pol'), { titulo: `Política greedy sobre el mapa medido de ${o} (borde = estado terminal, ADC ≥ ${UMBRAL[o]})`, ex: 'Servo 2, β₂ [°]', ey: 'Servo 1, β₁ [°]', unidad: 'ADC',
      filas: a1.map(x => fmt(x, 2)), cols: a2.map(x => fmt(x, 2)), z, vmin: 1400, vmax: 4095,
      resalta: (i, j) => z[i][j] >= UMBRAL[o],
      texto: (i, j, v) => v >= UMBRAL[o] ? '★' : FLECHA[accion(i, j)],
      info: (i, j, v) => `β = (${fmt(a1[i], 2)}°, ${fmt(a2[j], 2)}°) · ADC ${fmt(v, 0)}<br>${v >= UMBRAL[o] ? '<b>estado terminal</b>' : `acción greedy: <b>${NOMBRE_ACC[accion(i, j)]}</b>`}` });
    const term = z.flat().filter(v => v >= UMBRAL[o]).length, vr = (val || []).find(r => r.objetivo === o);
    explicar('g-ql-pol', {
      muestra: `la política aprendida sobre el mapa medido de ${o}: el color de fondo es la lectura real de la LDR en cada celda y la flecha, la acción de mayor Q en ese estado. La estrella marca los estados terminales (lectura ≥ ${UMBRAL[o]}).`,
      observa: `hay ${term} estado${term === 1 ? '' : 's'} terminal${term === 1 ? '' : 'es'}. Siguiendo las flechas desde cualquier celda se llega a una estrella: las flechas «apuntan» hacia la zona más iluminada.${vr ? ` En la validación, la política llegó desde ${vr.exitos} de ${vr.estados_evaluados} estados iniciales, sin ciclos, y en el ${fmt(vr.trayectorias_optimas_pct, 0)} % de los casos por el camino más corto.` : ''}`,
      conclusion: 'el agente aprendió a llegar sin conocer dónde está el objetivo ni usar cinemática inversa: solo con la recompensa basada en la luz. Esta prueba, con datos reales pero sin mover el robot, sirvió para comprobar que la recompensa estaba bien diseñada antes de gastar tiempo de robot.' });
  });
})();
