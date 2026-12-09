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
  }
  if (![amb, led, s1, s2, conj, rep].every(Boolean)) { $('ldr-datos').innerHTML = '<p class="pend">Los datos de la LDR no están disponibles en esta vista.</p>'; return; }
  const objs = [...new Set(conj.map(r => r.objetivo))];
  const de = (t, o) => t.filter(r => r.objetivo === o);

  // 2. Fondo (LED apagado) vs. LED encendido
  G.puntos($('g-fondo'), { titulo: 'Lectura en la consigna del objetivo: LED apagado y encendido', ey: 'ADC (0–4095)', ymin: 0, ymax: 4200, alto: 270,
    grupos: objs, refs: [{ y: ADCMAX, etq: 'saturación 4095' }],
    series: [{ nombre: 'LED apagado (luz ambiente)', color: 'var(--c7)', vals: objs.map(o => de(amb, o).map(r => r.adc)) },
             { nombre: 'LED encendido', color: 'var(--c2)', vals: objs.map(o => de(led, o).map(r => r.adc)) }] });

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
