// Pestaña «Caracterización»: servos (calibración PWM) y sistema óptico LED–LDR. Todo EXPERIMENTAL,
// leído de 07_validacion/datos_crudos/caracterizacion_ldr/*.csv y de robot_params.json (montaje_experimental).
window.selector = (cont, opciones, alCambiar, inicial) => {
  cont.innerHTML = opciones.map(o => `<button type="button" data-v="${o}" aria-pressed="${o === (inicial ?? opciones[0])}">${o}</button>`).join('');
  cont.onclick = (e) => { const b = e.target.closest('button'); if (!b) return;
    cont.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b)); alCambiar(b.dataset.v); };
  alCambiar(inicial ?? opciones[0]);
};
window.media = (a) => a.reduce((s, x) => s + x, 0) / a.length;
window.desv = (a) => { const m = media(a); return Math.sqrt(a.reduce((s, x) => s + (x - m) ** 2, 0) / (a.length - 1)); };

(async () => {
  const $ = (id) => document.getElementById(id);
  const D = await window.cargarDatos, p = D.params;
  const nombres = ['iluminacion_ambiental', 'led_encendido', 'barrido_servo1', 'barrido_servo2', 'caracterizacion_conjunta', 'reproducibilidad'];
  const [amb, led, s1, s2, conj, rep] = await Promise.all(nombres.map(n => leerTabla(`data/ldr/${n}.csv`)));
  const ADCMAX = p ? p.montaje_experimental.ldr.adc_max : 4095;

  // 1. Calibración PWM de los servos
  if (p) {
    const cal = p.montaje_experimental.servos.calibracion_pwm;
    G.lineas($('g-pwm'), { titulo: 'Pulso PWM en función de la consigna', ex: 'Consigna β [°]', ey: 'Pulso [µs]', dy: 0, alto: 250,
      series: cal.map((c, i) => ({ nombre: `Servo ${i + 1} (GPIO ${p.montaje_experimental.servos.gpio[i]})`, color: `var(--c${i + 1})`, puntos: true,
        pts: c.beta_deg.map((b, k) => ({ x: b, y: c.pulso_us[k], etq: `${c.pulso_us[k]} µs` })) })) });
    $('tabla-pwm').innerHTML = '<tr><th>Servo</th><th>Consignas β [°]</th><th>Pulsos [µs]</th><th>Nota</th></tr>' +
      cal.map((c, i) => `<tr><td>${i + 1}</td><td>${c.beta_deg.join(' / ')}</td><td>${c.pulso_us.join(' / ')}</td><td>${c.nota || '—'}</td></tr>`).join('');
    const pend = cal.map(c => c.beta_deg.slice(1).map((b, k) => (c.pulso_us[k + 1] - c.pulso_us[k]) / (b - c.beta_deg[k])));
    explicar('g-pwm', {
      muestra: 'el ancho del pulso PWM (eje vertical, en microsegundos) que hay que enviar a cada servo para que gire a la consigna β (eje horizontal, en grados). Los puntos son las mediciones de calibración; las rectas, la interpolación por tramos que usa el firmware.',
      observa: `las dos rectas bajan: ambos servos están montados invertidos (a mayor ángulo, menor pulso). Las pendientes son ${pend.map((q, i) => `servo ${i + 1}: ${q.map(x => fmt(x, 2)).join(' y ')} µs/°`).join('; ')}. Que cada servo tenga dos pendientes distintas indica que su respuesta no es perfectamente lineal; por eso se calibró por tramos en lugar de usar una sola recta.`,
      conclusion: 'con esta calibración la consigna β que manda el agente corresponde a un ángulo físico repetible. Es la base para que los estados de la tabla Q (pares β₁, β₂) signifiquen siempre la misma pose del brazo.' });
  }
  if (![amb, led, s1, s2, conj, rep].every(Boolean)) { $('ldr-datos').innerHTML = '<p class="pend">Los datos de la LDR no están disponibles en esta vista.</p>'; return; }
  const objs = [...new Set(conj.map(r => r.objetivo))];
  const de = (t, o) => t.filter(r => r.objetivo === o);

  // 2. Fondo (LED apagado) vs. LED encendido
  G.puntos($('g-fondo'), { titulo: 'Lectura en la consigna del objetivo: LED apagado y encendido', ey: 'ADC (0–4095)', ymin: 0, ymax: 4200, alto: 270,
    grupos: objs, refs: [{ y: ADCMAX, etq: 'saturación 4095' }],
    series: [{ nombre: 'LED apagado (luz ambiente)', color: 'var(--c7)', vals: objs.map(o => de(amb, o).map(r => r.adc)) },
             { nombre: 'LED encendido', color: 'var(--c2)', vals: objs.map(o => de(led, o).map(r => r.adc)) }] });
  {
    const fm = objs.map(o => de(amb, o).map(r => r.adc)), lm = objs.map(o => de(led, o).map(r => r.adc));
    const rango = fm.map(a => [Math.min(...a), Math.max(...a)]);
    explicar('g-fondo', {
      muestra: 'la lectura del ADC (0–4095) de la LDR con el brazo exactamente en la consigna de cada objetivo: en gris, con el LED apagado (solo luz del cuarto); en naranja, con el LED encendido. Cada punto es una medición y la raya negra, su media.',
      observa: `con el LED encendido las ${lm.flat().length} lecturas dan ${lm.flat().every(x => x === ADCMAX) ? 'exactamente 4095 (saturación del ADC)' : 'valores altos'}. Con el LED apagado la lectura media es ${objs.map((o, i) => `${o}: ${fmt(media(fm[i]), 0)}`).join(', ')}, y varía mucho entre mediciones (por ejemplo, ${objs[0]} va de ${fmt(rango[0][0], 0)} a ${fmt(rango[0][1], 0)}), porque la luz ambiente no estaba controlada.`,
      conclusion: `la diferencia entre «LED encendido» y «fondo» es de unas ${fmt(Math.min(...objs.map((o, i) => media(lm[i]) - Math.max(...fm[i]))), 0)} cuentas o más en todos los objetivos: el LED se distingue con claridad de la luz ambiente. Por eso una lectura alta de la LDR es una buena señal de llegada. La saturación también es una limitación: por encima de 4095 el sensor ya no distingue «muy cerca» de «encima».` });
  }

  // 3. Barridos de un servo con el otro fijo
  const cont = $('g-barridos'); cont.innerHTML = '';
  objs.forEach(o => {
    const d = document.createElement('div'); d.className = 'panel'; cont.appendChild(d);
    const fondo = media(de(amb, o).map(r => r.adc));
    G.lineas(d, { titulo: o, ex: 'Desviación respecto a la consigna [°]', ey: 'ADC', ymin: 0, ymax: 4200, alto: 240, dy: 0, fx: (x) => (x > 0 ? '+' : '') + x,
      refs: [{ y: ADCMAX, etq: 'saturación' }, { y: fondo, etq: 'fondo medio' }],
      series: [s1, s2].map((t, i) => ({ nombre: `Servo ${i + 1}`, color: `var(--c${i + 1})`, puntos: true,
        pts: de(t, o).sort((a, b) => a.desviacion_deg - b.desviacion_deg).map(r => ({ x: r.desviacion_deg, y: r.adc })) })) });
  });
  {
    const sens = (t, o) => { const v = Object.fromEntries(de(t, o).map(q => [q.desviacion_deg, q.adc])); return (Math.abs(v[-5] - v[0]) + Math.abs(v[5] - v[0])) / 10; };
    const caida = (t, o) => { const v = Object.fromEntries(de(t, o).map(q => [q.desviacion_deg, q.adc])); return [v[0], v[-15], v[15]]; };
    const me = p && p.montaje_experimental, L2 = me ? me.geometria.L2_mm : 100;
    const brazo = objs.map(o => { const c = me && me.consignas_deg[o]; if (!c) return null; const [, t] = fkExp(c[0], c[1]); return Math.hypot(t[0], t[1]); });
    explicar('g-barridos', {
      muestra: 'un panel por objetivo. Se dejó un servo fijo en la consigna y se movió el otro entre −15° y +15° (eje horizontal); el eje vertical es la lectura de la LDR con el LED encendido. Azul: se movió el servo 1 (hombro); naranja: se movió el servo 2 (codo). Las líneas punteadas marcan la saturación y el fondo medio.',
      observa: `las curvas tienen forma de campana: la lectura es máxima en la consigna (desviación 0) y cae a ambos lados. Al mover el hombro ±15°, la lectura baja ${objs.map(o => { const [c0, a, b] = caida(s1, o); return `en ${o} de ${fmt(c0, 0)} a ${fmt(Math.min(a, b), 0)}–${fmt(Math.max(a, b), 0)}`; }).join('; ')}. El hombro es más sensible que el codo en los tres objetivos (${objs.map(o => `${o}: ${fmt(sens(s1, o), 0)} frente a ${fmt(sens(s2, o), 0)} ADC/°`).join('; ')}).`,
      conclusion: `la explicación física es el brazo de palanca: girar el hombro 1° desplaza la punta unos ${brazo[0] ? fmt(brazo[0] * Math.PI / 180, 1) : '—'} mm (distancia hombro–punta × 1° en radianes), mientras que girar el codo 1° la desplaza solo L₂ × 1° ≈ ${fmt(L2 * Math.PI / 180, 2)} mm. La relación medida no es exactamente proporcional, porque influyen el haz del LED y la orientación, pero el sentido coincide. Para el agente esto significa que la lectura de la LDR cambia de forma clara al acercarse o alejarse, y por eso sirve como recompensa.` });
  }

  // 4. Mapa conjunto 5 × 5 y 5. Repetibilidad, por objetivo
  selector($('sel-mapa'), objs, (o) => {
    const t = de(conj, o), a1 = [...new Set(t.map(r => r.servo1_deg))].sort((a, b) => a - b), a2 = [...new Set(t.map(r => r.servo2_deg))].sort((a, b) => a - b);
    const z = a1.map(x => a2.map(y => (t.find(r => r.servo1_deg === x && r.servo2_deg === y) || {}).adc));
    const max = Math.max(...z.flat()), c = p ? p.montaje_experimental.consignas_deg[o] : null;
    G.calor($('g-mapa'), { titulo: `Mapa de la LDR alrededor de ${o} (LED encendido)`, ex: 'Servo 2, β₂ [°]', ey: 'Servo 1, β₁ [°]', unidad: 'ADC',
      filas: a1.map(x => fmt(x, 2)), cols: a2.map(x => fmt(x, 2)), z, vmin: 1400, vmax: ADCMAX,
      resalta: (i, j) => c && Math.abs(a1[i] - c[0]) < .01 && Math.abs(a2[j] - c[1]) < .01,
      info: (i, j, v) => { const r = t.find(q => q.servo1_deg === a1[i] && q.servo2_deg === a2[j]);
        return `β₁ = ${fmt(a1[i], 2)}°, β₂ = ${fmt(a2[j], 2)}°<br><b>ADC ${fmt(v, 2)}</b>${v === max ? ' (máximo)' : ''}<br><span class="nota">${r ? r.procedencia.replace(/_/g, ' ') : ''}</span>`; } });
    const r = de(rep, o);
    G.barras($('g-rep'), { titulo: `Repetibilidad en ${o}: alejarse y volver a la consigna`, ey: 'ADC', ymax: 4200, alto: 240, dy: 2,
      categorias: r.map(x => 'Ciclo ' + x.ciclo), refs: [{ y: ADCMAX, etq: 'saturación' }],
      series: [{ nombre: 'Pose alejada', color: 'var(--c7)', vals: r.map(x => x.adc_alejado) }, { nombre: 'De vuelta en la consigna', color: 'var(--c2)', vals: r.map(x => x.adc_retorno) }] });
    const umb = { P1: 4000, P2: 3700, P3: 4000 }[o], sobre = z.flat().filter(x => x >= umb).length;
    let imax = 0, jmax = 0; z.forEach((f, i) => f.forEach((x, j) => { if (x > z[imax][jmax]) { imax = i; jmax = j; } }));
    const enC = c && Math.abs(a1[imax] - c[0]) < .01 && Math.abs(a2[jmax] - c[1]) < .01;
    explicar('g-mapa', {
      muestra: `la lectura de la LDR en una malla de 5 × 5 consignas separadas 5° alrededor de ${o}. Filas: ángulo del servo 1 (β₁); columnas: ángulo del servo 2 (β₂). El color va de claro (poca luz) a oscuro (mucha luz) y cada celda indica su valor. La celda con borde es la consigna del objetivo.`,
      observa: `la luz se concentra en una zona pequeña: el máximo (${fmt(z[imax][jmax], 0)}) está en β = (${fmt(a1[imax], 2)}°, ${fmt(a2[jmax], 2)}°), ${enC ? 'que es justamente la consigna' : 'que no es la consigna sino una celda vecina'}, y la lectura baja hasta ${fmt(Math.min(...z.flat()), 0)} en los bordes. Solo ${sobre} de las 25 celdas superan el umbral de llegada usado en ${o} (${umb}).`,
      conclusion: `el mapa es la «función de recompensa real» que ve el agente: no hay que conocer la posición del objetivo, basta con subir la luz. Esta misma malla se usó como entorno para entrenar el Q-Learning antes de usar el robot (pestaña Pruebas, parte B). ${enC ? '' : 'Que el máximo no coincida con la consigna muestra que el agente puede terminar en una pose distinta de la consigna nominal, y que eso es correcto: lo que importa es la luz detectada.'}` });
    const ret = r.map(x => x.adc_retorno), ale = r.map(x => x.adc_alejado);
    explicar('g-rep', {
      muestra: `${r.length} ciclos en ${o}: en cada uno el brazo se alejó a otra pose (gris) y volvió a la consigna (naranja). Si el sistema es repetible, las barras naranjas deben tener todas la misma altura.`,
      observa: `al volver, la lectura media fue ${fmt(media(ret), 0)} con desviación estándar ${fmt(desv(ret), 0)}; ${ret.filter(x => x === ADCMAX).length} de ${ret.length} retornos saturaron en 4095. En la pose alejada la media fue ${fmt(media(ale), 0)}.`,
      conclusion: desv(ret) < 1 ? `en ${o} el brazo vuelve siempre a una lectura saturada: la combinación servo + LED + LDR es repetible en la consigna. Como el ADC satura, esto no prueba precisión mecánica fina, solo que el brazo vuelve a la zona iluminada.` : `en ${o} la lectura al volver no siempre es la misma: con el mismo comando angular el brazo no queda exactamente igual (holgura del servo, iluminación)${o === 'P2' ? ', lo que es coherente con el umbral más bajo (3700) que se usó en P2' : ''}. Esta variabilidad puede contribuir a que, en el robot real, la política oscile cerca del objetivo.` });
  });

  // 6. Estadísticas por objetivo (mismo cálculo que 07_validacion/analizar_caracterizacion_ldr.py)
  const filas = objs.map(o => {
    const f = de(amb, o).map(r => r.adc), l = de(led, o).map(r => r.adc), z = de(conj, o).map(r => r.adc), r = de(rep, o);
    const sens = (t) => { const v = Object.fromEntries(de(t, o).map(q => [q.desviacion_deg, q.adc])); return (Math.abs(v[-5] - v[0]) + Math.abs(v[5] - v[0])) / 10; };
    return [o, `${fmt(media(f), 0)} ± ${fmt(desv(f), 0)}`, fmt(media(l), 0), `${fmt(Math.min(...z), 0)}–${fmt(Math.max(...z), 0)}`,
      z.filter(x => x === ADCMAX).length + ' de ' + z.length, fmt(sens(s1), 1), fmt(sens(s2), 1),
      `${fmt(media(r.map(x => x.adc_retorno)), 0)} ± ${fmt(desv(r.map(x => x.adc_retorno)), 0)}`];
  });
  $('tabla-ldr').innerHTML = '<tr><th>Objetivo</th><th>Fondo, media ± s</th><th>LED encendido, media</th><th>Rango del mapa 5×5</th><th>Celdas saturadas</th><th>Sensibilidad servo 1 [ADC/°]</th><th>Sensibilidad servo 2 [ADC/°]</th><th>Retorno, media ± s</th></tr>' +
    filas.map(f => `<tr>${f.map(c => `<td>${c}</td>`).join('')}</tr>`).join('');
})();

// Salidas de 07_validacion/analizar_caracterizacion_ldr.py (copiadas por docs/construir_datos.py)
(async () => {
  const $ = (id) => document.getElementById(id), base = 'data/ldr_analisis/';
  const boton = $('copiar-cmd');
  if (boton) boton.onclick = async () => {
    const txt = boton.parentElement.querySelector('code').textContent;
    try { await navigator.clipboard.writeText(txt); boton.textContent = 'Copiado'; } catch { boton.textContent = 'Selecciona y copia'; }
    setTimeout(() => { boton.textContent = 'Copiar'; }, 1800);
  };
  const [ind, maxs, est] = await Promise.all([leerJSON(base + 'indice.json'), leerTabla(base + 'maximos_locales.csv'), leerTabla(base + 'estadisticas_objetivos.csv')]);
  if (!ind || !ind.graficas.length) {
    $('an-galeria').innerHTML = '<p class="pend">Las gráficas se generan al publicar el sitio; en esta vista no están disponibles. Ejecuta el script para obtenerlas.</p>';
  } else {
    const TIPOS = { 'Mapas de calor': 'mapa', 'Superficies 3D': 'superficie', 'Barridos angulares': 'barridos', 'Repetibilidad': 'repetibilidad' };
    selector($('sel-an-tipo'), Object.keys(TIPOS), (t) => {
      const fs = ind.graficas.filter(g => g.startsWith(TIPOS[t] + '_'));
      $('an-galeria').innerHTML = fs.map(f => `<figure class="fig"><a href="${base}${f}" target="_blank" rel="noopener"><img src="${base}${f}" alt="${t}, ${f.replace(/.*_(P\d)\.png/, '$1')}" loading="lazy"></a>
        <figcaption>${f.replace(/.*_(P\d)\.png/, '$1')} · <code>${f}</code></figcaption></figure>`).join('');
      const st = est || [], v = (o, k) => (st.find(r => r.objetivo === o) || {})[k];
      const lista = (k, d, suf = '') => st.map(r => `${r.objetivo}: ${fmt(r[k], d)}${suf}`).join('; ');
      const TXT = {
        'Mapas de calor': {
          muestra: 'la matriz de lecturas 5 × 5 de cada objetivo, generada por el script con Matplotlib (<code>imshow</code>). Ejes: consignas del servo 2 (horizontal) y del servo 1 (vertical); el color y el número de cada celda son la lectura del ADC, con la misma escala de 1400 a 4095 para los tres objetivos.',
          observa: `rango de lecturas en cada mapa: ${st.map(r => `${r.objetivo}: ${fmt(r.matriz_min, 0)}–${fmt(r.matriz_max, 0)}`).join('; ')}. Celdas saturadas (4095): ${lista('matriz_saturados', 0)}. Al usar la misma escala de color, se ve que P3 tiene un mapa más «plano» (menor rango) que P1 y P2.`,
          conclusion: 'cada objetivo tiene una zona iluminada bien localizada. Estas mismas matrices se guardan como <code>matriz_P*.csv</code> y son el entorno de entrenamiento del Q-Learning local.' },
        'Superficies 3D': {
          muestra: 'los mismos datos del mapa de calor dibujados como superficie de respuesta: la altura y el color son la lectura del ADC y los puntos azules son las 25 mediciones reales. La superficie entre puntos es solo una interpolación visual.',
          observa: 'en cada objetivo aparece un «pico» de luz que sobresale del resto. La pendiente alrededor del pico indica qué tan rápido cae la lectura al alejarse: más empinada en la dirección del servo 1 que en la del servo 2.',
          conclusion: 'el problema que resuelve el agente es, en esencia, subir a la cima de esta superficie sin conocerla de antemano y sin cinemática inversa, solo probando movimientos y observando la recompensa. Que haya un único pico principal facilita el aprendizaje; los máximos locales secundarios (tabla de abajo) son posibles trampas.' },
        'Barridos angulares': {
          muestra: 'para cada objetivo, la lectura de la LDR al mover un solo servo de −15° a +15° alrededor de la consigna, con el otro fijo. La línea discontinua horizontal es la saturación (4095) y la punteada, el fondo medio con el LED apagado.',
          observa: `la lectura forma un pico en la consigna y baja a ambos lados. Sensibilidad (cambio medio por grado entre la consigna y ±5°): servo 1: ${lista('sensibilidad_s1_adc_deg', 0, ' ADC/°')}; servo 2: ${lista('sensibilidad_s2_adc_deg', 0, ' ADC/°')}.`,
          conclusion: 'el servo 1 (hombro) es entre 2 y 4,5 veces más sensible que el servo 2 (codo), porque mueve la punta con un brazo de palanca mayor. Un error de un solo grado en el hombro ya cambia mucho la lectura: esto justifica la malla de 5° y que el agente tenga acciones finas (±5°) además de las gruesas (±15°).' },
        'Repetibilidad': {
          muestra: 'cinco ciclos por objetivo: en cada uno el brazo se alejó (barra izquierda) y volvió a la consigna (barra derecha).',
          observa: `media al volver: ${st.map(r => `${r.objetivo}: ${fmt(r.retorno_media, 0)} ± ${fmt(r.retorno_sd, 0)}`).join('; ')}. Retornos saturados: ${lista('retornos_saturados', 0)} de 5. Aumento medio entre la pose alejada y el retorno: ${lista('incremento_media', 0, ' cuentas')}.`,
          conclusion: 'P1 y P3 son totalmente repetibles a nivel de lectura (siempre vuelven a 4095). P2 muestra variabilidad: con el mismo comando, la lectura al volver cambia, lo que indica holgura mecánica o sensibilidad a la posición exacta. Esa variabilidad puede contribuir a las oscilaciones cerca del objetivo que se vieron en el entrenamiento físico.' } };
      explicar('an-galeria', TXT[t]);
    });
  }
  if (maxs) {
    $('tabla-maximos').innerHTML = '<tr><th>Objetivo</th><th>β₁ [°]</th><th>β₂ [°]</th><th>ADC</th><th>¿Global?</th></tr>' +
      maxs.map(r => `<tr><td>${r.objetivo}</td><td>${fmt(r.servo1_deg, 2)}</td><td>${fmt(r.servo2_deg, 2)}</td><td>${fmt(r.adc, 2)}</td><td>${r.global_matriz === 'True' ? 'sí' : 'no'}</td></tr>`).join('');
    // ¿El máximo global coincide con la consigna del objetivo?
    const p = (await window.cargarDatos).params, c = p && p.montaje_experimental.consignas_deg;
    if (c) $('an-max-nota').innerHTML = maxs.filter(r => r.global_matriz === 'True').map(r => {
      const k = c[r.objetivo], igual = k && Math.abs(k[0] - r.servo1_deg) < .01 && Math.abs(k[1] - r.servo2_deg) < .01;
      return `<b>${r.objetivo}:</b> el máximo global ${igual ? 'coincide con la consigna' : `está en (${fmt(r.servo1_deg, 2)}°, ${fmt(r.servo2_deg, 2)}°), no en la consigna (${fmt(k[0], 2)}°, ${fmt(k[1], 2)}°)`}.`;
    }).join(' ');
    const nl = (o) => maxs.filter(r => r.objetivo === o && r.global_matriz !== 'True').length;
    explicar('tabla-maximos', {
      muestra: 'las celdas del mapa 5 × 5 cuya lectura es mayor que la de sus cuatro vecinas (arriba, abajo, izquierda y derecha). Un máximo «global» es el mayor de todo el mapa; los demás son máximos locales.',
      observa: `además del máximo global hay máximos secundarios: ${['P1', 'P2', 'P3'].map(o => `${o}: ${nl(o)}`).join(', ')}.`,
      conclusion: 'un agente que solo «sube la luz» de forma codiciosa podría quedarse atrapado en un máximo local. Q-Learning lo evita porque aprende el valor de largo plazo de cada acción (término \\(\\gamma \\max_{a\'} Q(s\',a\')\\)) y explora con ε-greedy. En la validación sobre el mapa medido, la política llegó al objetivo desde todos los estados iniciales.' });
  } else $('tabla-maximos').outerHTML = '<p class="pend">La tabla de máximos locales se genera al publicar el sitio.</p>';
  if (ind && ind.csv.length) $('an-csv').innerHTML = ind.csv.map(f => `<a class="boton" href="${base}${f}" download>${f}</a>`).join('');
  else $('an-csv').innerHTML = '<p class="pend">Los CSV se generan al publicar el sitio.</p>';
})();
