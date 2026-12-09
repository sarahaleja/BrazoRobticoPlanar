// Teoría: cinemática directa del montaje experimental (sin cinemática inversa), consignas de los objetivos
// y tarjetas de resumen. Todo se calcula desde robot_params.json y los archivos de resultados.
(async () => {
  const D = await window.cargarDatos, p = D.params, $ = (id) => document.getElementById(id);
  if (!p || !p.montaje_experimental) { $('fk-exp').outerHTML = '<p class="pend">parámetros no disponibles en esta vista</p>'; return; }
  const me = p.montaje_experimental, [r1, r2] = me.servos.rangos_operativos_deg, ini = me.consignas_deg.inicio;
  const dq = me.caracterizacion.paso_matriz_deg;
  const N1 = (r1[1] - r1[0]) / dq + 1, N2 = (r2[1] - r2[0]) / dq + 1;
  document.querySelectorAll('[data-calc="estados"]').forEach(e => { e.textContent = `${N1} × ${N2} = ${(N1 * N2).toLocaleString('es-CO')}`; });
  document.querySelectorAll('[data-calc="bytesQ"]').forEach(e => { e.textContent = `${(N1 * N2 * 8 * 4).toLocaleString('es-CO')} bytes`; });

  // Control interactivo
  const s1 = $('b1'), s2 = $('b2');
  [[s1, r1], [s2, r2]].forEach(([s, r]) => { s.min = r[0]; s.max = r[1]; s.step = dq; });
  s1.value = ini[0]; s2.value = ini[1];
  const T = crearTablero($('fk-lienzo'), p);
  const objetivos = Object.entries(me.objetivos_nominales_mm);
  function dibujar() {
    const b1 = +s1.value, b2 = +s2.value;
    T.base();
    objetivos.forEach(([k]) => { const c = me.consignas_deg[k]; if (c) T.brazo(c[0], c[1], T.col('--c-' + k), .25); });
    const [x, y] = T.brazo(b1, b2, T.col('--acento'));
    $('b1v').textContent = b1; $('b2v').textContent = b2;
    $('fk-th').textContent = `θ₁ = ${180 - b1}°, θ₂ = ${90 - b2}°`;
    $('fk-xy').textContent = `(${fmt(x, 1)}, ${fmt(y, 1)}) mm`;
    $('fk-d').innerHTML = objetivos.map(([k, [tx, ty]]) => `${k}: <b>${fmt(Math.hypot(x - tx, y - ty), 1)}</b> mm`).join(' · ');
  }
  s1.oninput = s2.oninput = dibujar; dibujar();
  document.addEventListener('pestana', (e) => { if (e.detail === 'teoria') dibujar(); });

  // Consignas vs. objetivos de diseño (FK nominal)
  $('tabla-consignas').innerHTML = '<tr><th>Objetivo</th><th>Consigna (β₁, β₂)</th><th>Punta por FK nominal [mm]</th><th>Objetivo de diseño [mm]</th><th>Diferencia [mm]</th></tr>' +
    objetivos.map(([k, [tx, ty]]) => { const c = me.consignas_deg[k], [, [x, y]] = fkExp(c[0], c[1]);
      return `<tr><td>${k}</td><td>(${fmt(c[0], 2)}°, ${fmt(c[1], 2)}°)</td><td>(${fmt(x, 2)}, ${fmt(y, 2)})</td><td>(${tx}, ${ty})</td><td>${fmt(Math.hypot(x - tx, y - ty), 2)}</td></tr>`; }).join('');

  // Tarjetas de resumen
  const [fis, ldr, ql] = await Promise.all([leerJSON('data/fisico.json'),
    Promise.all(['iluminacion_ambiental', 'led_encendido', 'barrido_servo1', 'barrido_servo2', 'caracterizacion_conjunta', 'reproducibilidad']
      .map(n => leerTabla(`data/ldr/${n}.csv`))), leerTabla('data/qlocal/resumen_general.csv')]);
  const tarjetas = [[`${N1 * N2}`, 'estados del MDP en el robot (malla de ' + dq + '°)'], ['8', 'acciones: ±5° y ±15° por servo']];
  if (ldr.every(Boolean)) {
    const conj = ldr[4], nuevas = conj.filter(r => r.procedencia === 'medicion_conjunta').length;
    const n = ldr[0].length + ldr[1].length + ldr[2].length + ldr[3].length + nuevas + 2 * ldr[5].length;
    tarjetas.push([`${n}`, 'lecturas ADC de caracterización (EXPERIMENTAL)']);
  }
  if (fis) Object.entries(fis).forEach(([k, v]) => {
    const tr = v.episodios.filter(e => e.entrenar), val = v.episodios.filter(e => !e.entrenar), ult = val[val.length - 1];
    tarjetas.push([`${tr.filter(e => e.exito).length}/${tr.length}`, `episodios exitosos al entrenar ${k} en el robot (EXPERIMENTAL)`]);
    if (ult) tarjetas.push([ult.exito ? `${ult.pasos} pasos` : 'no llegó', `validación greedy final de ${k} (EXPERIMENTAL)`]);
  });
  if (ql) tarjetas.push([`${ql.filter(r => r.exito_greedy_pct === 100).length}/${ql.length}`, 'objetivos con política 100 % exitosa sobre el mapa medido (SIMULADO con datos medidos)']);
  $('tarjetas').innerHTML = tarjetas.map(([a, b]) => `<div class="tarjeta"><b>${a}</b><span>${b}</span></div>`).join('');

  // Convención de acciones comprobada en los registros seriales
  if (fis) {
    const acc = {}; Object.values(fis).forEach(v => Object.entries(v.deltas_por_accion).forEach(([a, ds]) => Object.entries(ds).forEach(([d, n]) => { ((acc[a] ||= {})[d] = (acc[a][d] || 0) + n); })));
    $('tabla-acciones').innerHTML = '<tr><th>Acción</th><th>Cambio de consigna (Δβ₁, Δβ₂)</th><th>Transiciones observadas</th></tr>' +
      Object.entries(acc).map(([a, ds]) => `<tr><td>${a}</td><td>${Object.keys(ds).map(d => `(${d.replace(',', '°, ')}°)`).join(' / ')}</td><td>${Object.values(ds).reduce((s, n) => s + n, 0)}</td></tr>`).join('');
  }
})();
