// Pestaña «Pruebas», secciones 5 a 10: entrenamiento y validación en el robot (EXPERIMENTAL) y métricas derivadas
// (CALCULADO A PARTIR DE DATOS EXPERIMENTALES). Fuentes: data/fisico.json (registros seriales extraídos por
// docs/construir_datos.py, con la verificación de las tablas Q) y el firmware BrazoQLearningGlobal.ino, del que se leen
// las constantes. Ningún resultado se escribe a mano: todo se calcula aquí.
(() => {
  const INO = '06_firmware/BrazoQLearningGlobal/BrazoQLearningGlobal.ino';
  // Constantes y funciones del firmware que se ejecutó en el robot (también las usa pruebas.js)
  window.firmwareGlobal = (async () => {
    const txt = await fetch('data/codigo/' + INO).then(r => r.ok ? r.text() : null).catch(() => null);
    if (!txt) return null;
    const L = txt.split('\n'), cte = {}, obj = {};
    L.forEach((l, i) => {
      let m = /constexpr\s+\w+\s+(\w+)\s*=\s*([^;]+);/.exec(l);
      if (m) cte[m[1]] = { valor: m[2].trim().replace(/(\d)f$/, '$1'), linea: i + 1 };
      m = /\{"(P\d)",\s*([-\d.]+)f,\s*([-\d.]+)f,\s*([\d.]+)f\}/.exec(l);
      if (m) obj[m[1]] = { x: +m[2], y: +m[3], umbral: +m[4], linea: i + 1 };
      m = /Serial\.begin\((\d+)\)/.exec(l);
      if (m) cte.BAUD = { valor: m[1], linea: i + 1 };
    });
    const rango = (nombre) => {
      const a = L.findIndex(l => new RegExp(`^[A-Za-z_][\\w\\s\\*]*\\b${nombre}\\s*\\(`).test(l) && !/;\s*$/.test(l));
      if (a < 0) return null;
      let n = 0, ab = false;
      for (let k = a; k < L.length; k++) { for (const ch of L[k]) { if (ch === '{') { n++; ab = true; } else if (ch === '}') n--; } if (ab && n === 0) return [a + 1, k + 1]; }
      return null;
    };
    return { L, cte, obj, rango, ruta: INO, url: (a, b) => `${REPO}/blob/main/${INO}#L${a}${b ? '-L' + b : ''}` };
  })();
})();

(async () => {
  const $ = (id) => document.getElementById(id);
  const tabla = (el, cab, filas, clase) => { const t = typeof el === 'string' ? $(el) : el; if (!t) return; if (clase) t.className = clase;
    t.innerHTML = `<thead><tr>${cab.map(c => `<th>${c}</th>`).join('')}</tr></thead><tbody>` + filas.map(f => `<tr>${f.map(c => `<td>${c}</td>`).join('')}</tr>`).join('') + '</tbody>'; };
  const nodo = (tag, attrs = {}, html = '') => { const e = document.createElement(tag); Object.entries(attrs).forEach(([k, v]) => e.setAttribute(k, v)); e.innerHTML = html; return e; };
  const pct = (a, b, d = 0) => b ? `${fmt(100 * a / b, d)} %` : '—';
  const sd = (a) => { const m = media(a); return Math.sqrt(a.reduce((s, x) => s + (x - m) ** 2, 0) / (a.length - 1)); };
  const objs = ['P1', 'P2', 'P3'];
  const ACC = [[5, 0], [-5, 0], [0, 5], [0, -5], [15, 0], [-15, 0], [0, 15], [0, -15]];
  const NOMBRE_ACC = ['β₁ +5°', 'β₁ −5°', 'β₂ +5°', 'β₂ −5°', 'β₁ +15°', 'β₁ −15°', 'β₂ +15°', 'β₂ −15°'];
  const FLECHA = ['↑', '↓', '→', '←', '⇑', '⇓', '⇒', '⇐'];
  // Registros que no constituyen entrenamiento físico válido, documentados en los informes de 07_validacion/resultados/entrenamiento_fisico/
  const EXCLUIR = { P3: { 2: 'TRAIN 10 ejecutado con el servo 1 desconectado; se conserva, pero no es entrenamiento físico válido' } };
  const INO = '06_firmware/BrazoQLearningGlobal/BrazoQLearningGlobal.ino';
  const INFORME = (o) => `07_validacion/resultados/entrenamiento_fisico/${o}/README.md`;

  const D = await window.cargarDatos, p = D.params, me = p && p.montaje_experimental;
  const [fw, fis] = await Promise.all([window.firmwareGlobal, leerJSON('data/fisico.json')]);
  const GAMMA = fw ? +fw.cte.GAMMA.valor : 0.99, MAXP = fw ? +fw.cte.MAX_PASOS.valor : 100, TOL = fw ? +fw.cte.TOLERANCIA_MM.valor : 30;
  const ADCMAX = fw ? +fw.cte.ADC_MAX.valor : 4095, N_S1 = fw ? +fw.cte.N_S1.valor : 33, N_S2 = fw ? +fw.cte.N_S2.valor : 35, NA = fw ? +fw.cte.N_ACCIONES.valor : 8;
  const B1MIN = fw ? +fw.cte.MIN_S1.valor : 5, B2MIN = fw ? +fw.cte.MIN_S2.valor : 5, DEL = fw ? +fw.cte.DELTA.valor : 5;
  const INI = fw ? [+fw.cte.INICIO_S1.valor, +fw.cte.INICIO_S2.valor] : [90, 90];
  const UMB = (o) => fw && fw.obj[o] ? fw.obj[o].umbral : { P1: 4000, P2: 3700, P3: 4000 }[o];
  const NS = N_S1 * N_S2, NSA = NS * NA;
  const idx = (b1, b2) => [Math.round((b1 - B1MIN) / DEL), Math.round((b2 - B2MIN) / DEL)];
  const L1 = me ? me.geometria.L1_mm : 100, L2 = me ? me.geometria.L2_mm : 100;
  const tip = (b1, b2) => fkExp(b1, b2, L1, L2)[1];

  // Enlaces a funciones del firmware (data-fn) con su rango de líneas
  document.querySelectorAll('[data-fn]').forEach(a => { const r = fw && fw.rango(a.dataset.fn);
    if (r) { a.href = fw.url(r[0], r[1]); a.target = '_blank'; a.rel = 'noopener'; a.title = `${fw.ruta}, líneas ${r[0]}–${r[1]}`; } });

  if (!fis) {
    $('fis-error').innerHTML = '<p class="pend">Los registros del entrenamiento físico no están disponibles en esta vista.</p>';
    document.querySelectorAll('.an-obj').forEach(d => { d.innerHTML = '<p class="pend">Sin datos.</p>'; });
    return;
  }

  // =============================================================== cálculo
  const A = {};
  for (const o of objs) {
    const v = fis[o]; if (!v) continue;
    const eps = v.episodios.map((e, i) => ({ ...e, i })).sort((a, b) => a.registro - b.registro || a.i - b.i);
    let blq = 0, rPrev = null, ePrev = Infinity;
    eps.forEach((e, k) => {
      e.k = k + 1; e.valido = !(EXCLUIR[o] && EXCLUIR[o][e.registro]); e.politica = v.registros_politica.includes(e.registro);
      if (e.entrenar) { if (e.registro !== rPrev || e.episodio <= ePrev) blq++; e.bloque = blq; rPrev = e.registro; ePrev = e.episodio; }
      const t = e.trayectoria;
      e.truncado = !e.exito && !e.interrumpido && e.pasos >= MAXP;
      if (t.length) {
        e.sumR = t.reduce((s, q) => s + q.r, 0); e.G = t.reduce((s, q, n) => s + GAMMA ** n * q.r, 0);
        e.dfin = t[t.length - 1].dist; e.dmin = Math.min(...t.map(q => q.dist)); e.amax = Math.max(...t.map(q => q.adc));
        const S = [INI.join(','), ...t.map(q => q.b1 + ',' + q.b2)];
        e.distintos = new Set(S).size; e.aba = 0; let run = 0; e.abaMax = 0;
        for (let n = 2; n < S.length; n++) { if (S[n] === S[n - 2] && S[n] !== S[n - 1]) { e.aba++; run++; e.abaMax = Math.max(e.abaMax, run); } else run = 0; }
        e.iU = t.findIndex(q => q.adc >= UMB(o)); e.iD = t.findIndex(q => q.dist <= TOL);
      }
    });
    const tr = eps.filter(e => e.entrenar && e.valido), trTodos = eps.filter(e => e.entrenar), val = eps.filter(e => !e.entrenar);
    const bloques = [...new Set(tr.map(e => e.bloque))].map(b => tr.filter(e => e.bloque === b));
    // Cobertura: episodios de entrenamiento que alimentan la tabla Q final
    const pol = eps.filter(e => e.entrenar && e.politica && e.valido), sinTray = pol.filter(e => !e.trayectoria.length).length;
    const N = Array.from({ length: N_S1 }, () => new Array(N_S2).fill(0)), pares = new Set();
    let fueraMalla = 0, invMueve = 0, invTot = 0;
    pol.forEach(e => { let [b1, b2] = INI; let [i, j] = idx(b1, b2); N[i][j]++;
      e.trayectoria.forEach(q => { pares.add(`${i},${j},${q.accion}`);
        if (q.invalida) { invTot++; if (q.b1 !== b1 || q.b2 !== b2) invMueve++; }
        b1 = q.b1; b2 = q.b2; [i, j] = idx(b1, b2); if (i < 0 || j < 0 || i >= N_S1 || j >= N_S2) fueraMalla++; else N[i][j]++; }); });
    // Comprobación de la convención de las acciones con todas las transiciones válidas registradas
    let accOk = 0, accTot = 0;
    eps.forEach(e => { let [b1, b2] = INI; e.trayectoria.forEach(q => { if (!q.invalida) { accTot++; if (q.b1 - b1 === ACC[q.accion][0] && q.b2 - b2 === ACC[q.accion][1]) accOk++; } b1 = q.b1; b2 = q.b2; }); });
    const visitados = N.flat().filter(x => x > 0).length;
    const Q = v.q_final ? new Map(v.q_final.filas.map(r => [r[0] + ',' + r[1], r.slice(2)])) : null;
    const qNoCero = Q ? [...Q.values()].filter(q => q.some(x => x !== 0)).length : null, paresQ = Q ? [...Q.values()].reduce((s, q) => s + q.filter(x => x !== 0).length, 0) : null;
    let empates = 0; if (Q) Q.forEach(q => { if (q.some(x => x !== 0)) { const m = Math.max(...q); if (q.filter(x => x === m).length > 1) empates++; } });
    const consR = Math.max(0, ...eps.filter(e => e.trayectoria.length).map(e => Math.abs(e.retorno - e.sumR)));
    const exitoOk = eps.filter(e => e.exito && e.trayectoria.length).every(e => { const f = e.trayectoria[e.trayectoria.length - 1]; return f.adc >= UMB(o) && f.dist <= TOL && f.terminal; });
    const elegir = () => {
      const conT = (l) => l.filter(e => e.trayectoria.length);
      const primero = conT(tr)[0];
      const ok = conT(tr.filter(e => e.exito && e.politica)), exitoso = ok.length ? ok.reduce((a, b) => b.pasos < a.pasos ? b : a) : null;
      return { primero, exitoso, validacion: conT(val).slice(-1)[0] || null };
    };
    A[o] = { v, eps, tr, trTodos, val, bloques, pol, sinTray, N, pares, visitados, Q, qNoCero, paresQ, empates, consR, exitoOk, fueraMalla, invMueve, invTot, accOk, accTot, sel: elegir(),
      ok: tr.filter(e => e.exito), vf: val[val.length - 1] };
  }

  // =============================================================== 5.2 Condiciones (firmware)
  if (fw) {
    const c = fw.cte, L = (n, txt) => c[n] ? `<a href="${fw.url(c[n].linea)}" target="_blank" rel="noopener">${txt ?? c[n].valor}</a>` : '—';
    const chk = (a, b) => b == null ? '—' : (String(a) === String(b) ? '<span class="estado ok">coincide</span>' : `<span class="estado pendiente">difiere (${b})</span>`);
    const g = me ? me.geometria : {}, ldr = me ? me.ldr : {};
    tabla('tabla-cond', ['Magnitud', 'Valor en el firmware (enlace a la línea)', 'robot_params.json'], [
      ['Objetivos (x, y) [mm] y umbral óptico Uₖ [ADC]', objs.map(o => fw.obj[o] ? `<a href="${fw.url(fw.obj[o].linea)}" target="_blank" rel="noopener">${o}: (${fw.obj[o].x}, ${fw.obj[o].y}), U = ${fw.obj[o].umbral}</a>` : '').join('<br>'),
        me ? objs.map(o => chk(`${fw.obj[o].x},${fw.obj[o].y}`, (me.objetivos_nominales_mm[o] || []).join(','))).join('<br>') : '—'],
      ['Tolerancia geométrica de llegada', L('TOLERANCIA_MM', c.TOLERANCIA_MM.valor + ' mm'), '—'],
      ['Pose inicial (β₁, β₂)', `${L('INICIO_S1')}°, ${L('INICIO_S2')}°`, me ? chk(INI.join(','), me.consignas_deg.inicio.join(',')) : '—'],
      ['Malla de estados', `β₁ ∈ [${L('MIN_S1')}, ${L('MAX_S1')}]°, β₂ ∈ [${L('MIN_S2')}, ${L('MAX_S2')}]°, paso ${L('DELTA')}° → ${L('N_S1')} × ${L('N_S2')} = ${NS} estados`,
        me ? chk(`${c.MIN_S1.valor},${c.MAX_S1.valor},${c.MIN_S2.valor},${c.MAX_S2.valor}`, me.servos.rangos_operativos_deg.flat().join(',')) : '—'],
      ['Acciones', `${L('N_ACCIONES')}: β₁ ±5°, β₂ ±5°, β₁ ±15°, β₂ ±15° → ${NSA} pares (s, a)`, '—'],
      ['Tasa de aprendizaje α / descuento γ', `${L('ALPHA')} / ${L('GAMMA')}`, '—'],
      ['Exploración ε', `${L('EPSILON')} en TRAIN (constante); 0 en RUN`, '—'],
      ['Máximo de pasos por episodio', L('MAX_PASOS'), '—'],
      ['Recompensa: costo por paso / terminal / acción inválida', `${L('COSTO_ACCION')} / +${L('RECOMPENSA_META')} / ${L('PENALIZACION_LIMITE')}`, '—'],
      ['Lectura de la LDR', `${L('MUESTRAS_ADC')} muestras cada ${L('INTERVALO_ADC_MS')} ms, tras ${L('ESTABILIZACION_MS')} ms de estabilización; ADC de 12 bits (máx. ${L('ADC_MAX')})`,
        me ? chk(`${c.MUESTRAS_ADC.valor},${c.INTERVALO_ADC_MS.valor},${c.ESTABILIZACION_MS.valor}`, `${ldr.muestras},${ldr.intervalo_ms},${ldr.asentamiento_ms}`) : '—'],
      ['Pines (servo 1, servo 2, LDR)', `GPIO ${L('PIN_SERVO1')}, ${L('PIN_SERVO2')}, ${L('PIN_LDR')}`, me ? chk(`${c.PIN_SERVO1.valor},${c.PIN_SERVO2.valor},${c.PIN_LDR.valor}`, `${me.servos.gpio.join(',')},${ldr.gpio}`) : '—'],
      ['Eslabones L₁, L₂ (cinemática directa)', `${L('L1')} mm, ${L('L2')} mm`, me ? chk(`${+c.L1.valor},${+c.L2.valor}`, `${g.L1_mm},${g.L2_mm}`) : '—'],
      ['Puerto serie', L('BAUD', c.BAUD ? c.BAUD.valor + ' baud' : '—'), me ? chk(c.BAUD && c.BAUD.valor, me.serial_baud) : '—']]);
  } else $('tabla-cond').outerHTML = '<p class="pend">No se pudo leer el firmware en esta vista.</p>';

  // =============================================================== 5.3 Fragmento real del registro
  {
    const txt = await fetch('data/codigo/' + INFORME('P3')).then(r => r.ok ? r.text() : null).catch(() => null);
    const pre = $('log-ejemplo');
    if (txt && pre) {
      const ls = txt.split('\n').map(l => l.trim()), fin = ls.map((l, i) => l.startsWith('EPISODIO,P3,0,0,') ? i : -1).filter(i => i >= 0).pop();
      let a = fin; while (a > 0 && ls[a - 1].startsWith('PASO,P3,0,')) a--;
      if (fin > 0 && a < fin) {
        const pasos = ls.slice(a, fin), om = pasos.length - 5;
        pre.textContent = [...pasos.slice(0, 3), `… (${om} líneas PASO omitidas en esta vista; completas en el informe)`, ...pasos.slice(-2), ls[fin]].join('\n');
      } else pre.textContent = 'No se encontró el bloque de la validación en el informe.';
      pre.insertAdjacentHTML('afterend', `<p class="traza"><a class="boton-t" href="#codigo=${INFORME('P3')}"><span>Datos</span>Registro completo (informe de P3)</a></p>`);
    }
  }

  // =============================================================== 5.4 Sesiones y verificación de la tabla Q
  {
    const filas = [];
    objs.filter(o => A[o]).forEach(o => {
      const R = A[o];
      [...new Set(R.eps.map(e => e.registro))].forEach(r => {
        const es = R.eps.filter(e => e.registro === r), t = es.filter(e => e.entrenar), vv = es.filter(e => !e.entrenar);
        const bl = [...new Set(t.map(e => e.bloque))].map(b => t.filter(e => e.bloque === b).length);
        filas.push([o, r, bl.length ? bl.map(n => `TRAIN ${n}`).join(' + ') : '—', `${t.filter(e => e.exito).length}/${t.length || '—'}`,
          vv.length ? vv.map(e => e.exito ? `RUN: llegó (${e.pasos})` : `RUN: no llegó (${e.pasos})`).join('; ') : '—',
          `${es.filter(e => e.trayectoria.length).length}/${es.length}`,
          EXCLUIR[o] && EXCLUIR[o][r] ? '<span class="estado pendiente">excluido</span>' : t.length ? (R.v.registros_politica.includes(r) ? '<span class="estado ok">sí</span>' : 'no (tabla borrada después)') : '—']);
      });
    });
    tabla('tabla-sesiones', ['Objetivo', 'Registro', 'Bloques de entrenamiento', 'Éxitos', 'Validación greedy', 'Episodios con trayectoria', '¿Alimenta la tabla Q final?'], filas);
    const fv = [];
    objs.filter(o => A[o]).forEach(o => { (A[o].v.verificacion_q || []).filter(c => c.coincide).forEach(c => fv.push([o, c.referencia, c.reconstruccion, c.max_dif.toExponential(1), '<span class="estado ok">coincide</span>'])); });
    tabla('tabla-verif-q', ['Objetivo', 'Tabla de referencia', 'Reconstrucción a partir de los registros', 'máx |ΔQ|', 'Resultado'], fv);
    const R2 = A.P2, R3 = A.P3;
    explicar('lect-verif-q', {
      evalua: 'si cada tabla Q exportada por el ESP32 se explica exactamente por las transiciones registradas, aplicando la regla de actualización del firmware. Si coincide, se sabe con certeza de qué episodios sale cada política y se verifica, de paso, la implementación de Q-Learning en el robot.',
      observa: `las coincidencias tienen diferencias máximas del orden de 10⁻⁷, el redondeo de la impresión con 6 decimales. ${R2 ? `En P2 la cadena «exportación del registro 1 → entrenamiento → exportación siguiente» se cumple, así que la tabla no se borró entre sesiones (registros ${R2.v.registros_politica.join(', ')}). ` : ''}${R3 ? `En P3 la tabla final solo se reproduce partiendo de cero con el registro ${R3.v.registros_politica.join(', ')}: confirma el CLEAR anotado en el informe. ` : ''}`,
      interpreta: 'que la reproducción sea exacta con cada una de las miles de actualizaciones significa que el firmware implementa la regla TD tal como se formuló en la teoría (incluidos el estado terminal sin término futuro y la auto-transición de las acciones inválidas) y que los registros están completos para esas sesiones.',
      conclusion: `es una verificación independiente para P2 y P3. En P1 no hubo exportación: su tabla se reconstruyó con este mismo procedimiento, así que la coincidencia con tablas_q.h es una comprobación de consistencia, no una prueba independiente.${A.P2 && A.P2.v.tablas_q_h_max_dif === 0 && A.P3 && A.P3.v.tablas_q_h_max_dif === 0 ? ' Las tablas de P2 y P3 que guarda el firmware final son idénticas a las últimas exportaciones.' : ''}` });
  }

  // =============================================================== utilidades de dibujo
  const colO = (o) => COLOR[o];
  function trayectoriaSVG(o, e, titulo, color) {
    const geo = me.geometria, [TW, TH] = geo.tablero_mm, [OX, OY] = geo.origen_tablero_mm, m = 8;
    const X = (x) => x + OX + m, Y = (y) => TH - OY + m - y, W = TW + 2 * m, H = TH + 2 * m;
    const c = (n) => G.css(n), col = color.startsWith('var(') ? c(color.slice(4, -1)) : color;
    const pts = [tip(...INI), ...e.trayectoria.map(q => tip(q.b1, q.b2))];
    let s = `<rect x="${m}" y="${m}" width="${TW}" height="${TH}" class="tablero"/>`;
    s += `<path d="M${X(-(L1 + L2))},${Y(0)} A${L1 + L2},${L1 + L2} 0 0 1 ${X(L1 + L2)},${Y(0)}" fill="none" stroke="${c('--tenue')}" stroke-dasharray="4 4" stroke-width="1"/>`;
    Object.entries(me.objetivos_nominales_mm).forEach(([k, [x, y]]) => {
      const cc = c('--c-' + k) || c('--c1');
      s += `<circle cx="${X(x)}" cy="${Y(y)}" r="${TOL}" fill="none" stroke="${cc}" stroke-dasharray="${k === o ? 'none' : '3 3'}" stroke-width="${k === o ? 1.4 : .8}" opacity="${k === o ? .9 : .5}"/>`;
      s += `<circle cx="${X(x)}" cy="${Y(y)}" r="9" fill="${cc}" fill-opacity="${k === o ? .45 : .15}" stroke="${cc}" stroke-width="${k === o ? 2 : 1}"/>`;
      s += `<text x="${X(x)}" y="${Y(y) - 13}" text-anchor="middle" font-weight="${k === o ? 700 : 400}">${k}</text>`;
    });
    s += `<rect x="${X(0) - 8}" y="${Y(0) - 4}" width="16" height="12" fill="${c('--tenue')}"/>`;
    s += `<polyline points="${pts.map(([x, y]) => `${X(x).toFixed(1)},${Y(y).toFixed(1)}`).join(' ')}" fill="none" stroke="${col}" stroke-width="1.8" stroke-linejoin="round" opacity=".85"/>`;
    // puntas de flecha para indicar el sentido, repartidas a lo largo del recorrido
    const nf = Math.min(6, pts.length - 1);
    for (let f = 1; f <= nf; f++) {
      const n = Math.max(1, Math.round(f * (pts.length - 1) / (nf + 1))), [x0, y0] = pts[n - 1], [x1, y1] = pts[n];
      if (Math.hypot(x1 - x0, y1 - y0) < 1) continue;
      const ang = Math.atan2(-(y1 - y0), x1 - x0) * 180 / Math.PI, xm = (X(x0) + X(x1)) / 2, ym = (Y(y0) + Y(y1)) / 2;
      s += `<path d="M-5,-4 L5,0 L-5,4 Z" fill="${col}" transform="translate(${xm.toFixed(1)},${ym.toFixed(1)}) rotate(${ang.toFixed(1)})"/>`;
    }
    const [xs, ys] = pts[0], [xe, ye] = pts[pts.length - 1];
    s += `<circle cx="${X(xs)}" cy="${Y(ys)}" r="5" fill="${c('--superficie')}" stroke="${c('--texto')}" stroke-width="2"/><text x="${X(xs) + 8}" y="${Y(ys) + 14}" class="t">inicio</text>`;
    s += `<rect x="${X(xe) - 5}" y="${Y(ye) - 5}" width="10" height="10" fill="${e.exito ? col : c('--superficie')}" stroke="${c('--texto')}" stroke-width="1.6"/>`;
    s += `<text x="${m + 4}" y="${H - m - 6}" class="t">${e.pasos} pasos · ${e.exito ? 'llegó' : e.interrumpido ? 'interrumpido' : 'truncado'} · d final ${fmt(e.dfin, 1)} mm</text>`;
    return `<figure class="tray-fig"><svg class="tray" viewBox="0 0 ${W} ${H}" role="img" aria-label="${titulo}">${s}</svg><figcaption>${titulo}</figcaption></figure>`;
  }

  // =============================================================== 6. Análisis por objetivo
  document.querySelectorAll('.an-obj').forEach(cont => {
    const o = cont.dataset.o, R = A[o];
    if (!R) { cont.innerHTML = '<p class="pend">Sin datos para este objetivo.</p>'; return; }
    const U = UMB(o), cons = me && me.consignas_deg[o], f = fw && fw.obj[o];
    const add = (html) => { cont.insertAdjacentHTML('beforeend', html); return cont.lastElementChild; };
    const div = (id) => add(`<div id="${id}"></div>`);
    const vf = R.vf, trOk = R.ok, sel = R.sel;
    const excl = EXCLUIR[o] ? Object.entries(EXCLUIR[o]).map(([r, t]) => `registro ${r}: ${t}`).join('; ') : '';

    // a) condiciones
    add(`<h5>a) Condiciones del ensayo</h5>`);
    const tc = add('<table class="datos izq"></table>');
    tabla(tc, ['Magnitud', 'Valor', 'Fuente'], [
      ['Objetivo nominal (x, y)', f ? `(${f.x}, ${f.y}) mm` : '—', f ? `<a href="${fw.url(f.linea)}" target="_blank" rel="noopener">firmware, línea ${f.linea}</a>` : '—'],
      ['Consigna de referencia (β₁, β₂)', cons ? `(${cons.join('°, ')}°)` : '—', 'robot_params.json (caracterización); el agente no la conoce'],
      ['Criterio de llegada', `ADC ≥ ${U} y d ≤ ${TOL} mm`, 'firmware: objetivoAlcanzado()'],
      ['Pose inicial', `(${INI.join('°, ')}°) → punta en (${tip(...INI).map(x => fmt(x, 0)).join(', ')}) mm, a ${fmt(Math.hypot(tip(...INI)[0] - f.x, tip(...INI)[1] - f.y), 1)} mm del objetivo`, 'cinemática directa'],
      ['Episodios de entrenamiento', `${R.tr.length} válidos${R.trTodos.length !== R.tr.length ? ` (de ${R.trTodos.length} registrados)` : ''} en ${R.bloques.length} bloques TRAIN`, 'registros EPISODIO con entrenar = 1'],
      ['Episodios de validación (greedy)', `${R.val.length}`, 'registros EPISODIO con entrenar = 0'],
      ['Tabla Q final', `${R.v.q_final && R.v.q_final.registro ? `exportación del registro ${R.v.q_final.registro}` : 'reconstruida (sin exportación)'}; sale ${R.v.registros_politica.length > 1 ? 'de los registros' : 'del registro'} ${R.v.registros_politica.join(', ')}`, '§5.4'],
      ...(excl ? [['Datos excluidos', excl, 'informe del objetivo']] : [])]);

    // b) indicadores
    add(`<h5>b) Indicadores ${'<span class="et exp">EXPERIMENTAL</span>'}</h5>`);
    const pasosOk = trOk.map(e => e.pasos), horas = R.tr.reduce((s, e) => s + e.duracion_s, 0) / 3600;
    const finv = R.tr.reduce((s, e) => s + e.invalidas, 0) / R.tr.reduce((s, e) => s + e.pasos, 0);
    const tj = (a, b) => `<div class="tarjeta"><b>${a}</b><span>${b}</span></div>`;
    add(`<div class="bloque-ind"><div><h6>Entrenamiento (ε = 0,2; la tabla cambia)</h6><div class="tarjetas">${[
      tj(R.tr.length, 'episodios válidos'), tj(`${trOk.length} (${pct(trOk.length, R.tr.length)})`, 'llegaron (P_éxito)'),
      tj(R.tr.filter(e => e.truncado).length, `truncados (${MAXP} pasos)`), tj(pasosOk.length ? fmt(media(pasosOk), 1) : '—', 'pasos medios de los que llegaron'),
      tj(pct(finv * R.tr.reduce((s, e) => s + e.pasos, 0), R.tr.reduce((s, e) => s + e.pasos, 0), 1), 'acciones inválidas (f_inv)'), tj(`${fmt(horas, 2)} h`, 'de robot cronometradas')].join('')}</div></div>` +
      `<div><h6>Validación greedy final (ε = 0; la tabla no cambia)</h6><div class="tarjetas">${vf ? [
      tj(vf.exito ? 'llegó' : 'no llegó', `registro ${vf.registro}${R.val.length > 1 ? ` (validación ${R.val.length} de ${R.val.length})` : ''}`), tj(vf.pasos, 'pasos'),
      tj(fmt(vf.retorno, 3), 'retorno R'), tj(fmt(vf.adc_final, 0), `ADC final (U = ${U})`), tj(vf.dfin != null ? fmt(vf.dfin, 1) + ' mm' : '—', 'distancia nominal final'),
      tj(vf.invalidas, 'acciones inválidas')].join('') : '<p class="pend">sin validación</p>'}</div></div></div>`);
    if (R.val.length > 1) add(`<p class="nota">Validaciones anteriores: ${R.val.slice(0, -1).map(e => `registro ${e.registro}, ${e.exito ? 'llegó' : 'no llegó'} en ${e.pasos} pasos`).join('; ')}.</p>`);

    // c) pasos por episodio
    add(`<h5>c) Pasos por episodio</h5>`);
    const gP = div(`g-${o}-pasos`);
    const regs = [...new Set(R.eps.map(e => e.registro))], vrefs = regs.slice(1).map(r => ({ x: R.eps.find(e => e.registro === r).k - .5, etq: 'r' + r }));
    const serie = (nombre, filtro, opc) => ({ nombre, color: colO(o), puntos: true, linea: false, soloPuntos: true, ...opc,
      pts: R.eps.filter(filtro).map(e => ({ x: e.k, y: e.pasos, etq: `${e.pasos} pasos (registro ${e.registro}, ep. ${e.episodio}${e.entrenar ? '' : ', RUN'})` })) });
    const sP = [serie('Entrenamiento: llegó', e => e.entrenar && e.valido && e.exito), serie('Entrenamiento: truncado', e => e.entrenar && e.valido && e.truncado, { hueco: true }),
      serie('Entrenamiento: interrumpido', e => e.entrenar && e.valido && e.interrumpido, { forma: 'cruz' }),
      serie('Excluido (no válido)', e => e.entrenar && !e.valido, { color: 'var(--c7)', forma: 'cuadro', hueco: true }),
      serie('Validación greedy (RUN)', e => !e.entrenar, { color: 'var(--texto)', forma: 'rombo' })].filter(s => s.pts.length);
    G.lineas(gP, { titulo: `${o}: pasos por episodio, en orden cronológico`, ex: 'Episodio (orden cronológico; rN = inicio del registro N)', ey: 'Pasos', ymin: 0, ymax: MAXP + 8, alto: 250, vrefs, series: sP, refs: [{ y: MAXP, etq: `límite de ${MAXP} pasos (truncamiento)`, izq: true, abajo: true }], leyendaSiempre: true, fy: (x) => fmt(x, 0) });
    const b0 = R.bloques[0], bN = R.bloques[R.bloques.length - 1];
    explicar(gP, {
      evalua: `si el número de pasos para llegar disminuye a medida que el agente acumula experiencia. Cada marcador es un episodio; los huecos son episodios truncados a los ${MAXP} pasos sin llegar; los rombos, validaciones greedy.`,
      observa: `primer bloque: ${b0.filter(e => e.exito).length} de ${b0.length} llegaron; último bloque: ${bN.filter(e => e.exito).length} de ${bN.length}. Los episodios exitosos de entrenamiento usaron entre ${pasosOk.length ? Math.min(...pasosOk) : '—'} y ${pasosOk.length ? Math.max(...pasosOk) : '—'} pasos. ${vf ? `La validación final ${vf.exito ? `llegó en ${vf.pasos} pasos` : 'no llegó'}.` : ''}`,
      interpreta: `la aparición de episodios por debajo de ${MAXP} indica que la tabla Q ya contiene un camino hacia la zona iluminada. Que sigan apareciendo truncamientos al final es esperable con ε = 0,2 constante: en promedio uno de cada cinco pasos es aleatorio${o === 'P3' ? ', y en P3 los registros 3 y 4 empezaron con la tabla en cero' : ''}.`,
      conclusion: `hay evidencia de aprendizaje en el robot, pero no de convergencia: los episodios son pocos, dependientes entre sí y con resultados alternos.` });

    // d) retorno R vs G
    add(`<h5>d) Retorno sin descontar R<sub>e</sub> (registrado) y retorno descontado G<sub>e</sub> (calculado) <span class="et calc">CALCULADO</span></h5>`);
    const gR = div(`g-${o}-ret`), conT = R.eps.filter(e => e.trayectoria.length);
    G.lineas(gR, { titulo: `${o}: retorno por episodio`, ex: 'Episodio (orden cronológico)', ey: 'Retorno', alto: 250, vrefs, leyendaSiempre: true, refs: [{ y: 0, etq: '' }],
      series: [{ nombre: 'R_e entrenamiento (registro)', color: colO(o), puntos: true, linea: false, soloPuntos: true, pts: R.eps.filter(e => e.entrenar && e.valido).map(e => ({ x: e.k, y: e.retorno, etq: `R = ${fmt(e.retorno, 3)}` })) },
        ...(R.eps.some(e => !e.valido) ? [{ nombre: 'R_e excluido (no válido)', color: 'var(--c7)', puntos: true, forma: 'cruz', linea: false, soloPuntos: true, pts: R.eps.filter(e => e.entrenar && !e.valido).map(e => ({ x: e.k, y: e.retorno, etq: `R = ${fmt(e.retorno, 3)} (excluido)` })) }] : []),
        { nombre: 'R_e validación', color: 'var(--texto)', puntos: true, forma: 'rombo', linea: false, soloPuntos: true, pts: R.eps.filter(e => !e.entrenar).map(e => ({ x: e.k, y: e.retorno, etq: `R = ${fmt(e.retorno, 3)}` })) },
        { nombre: `G_e = Σ γ^(t−1) r_t (γ = ${GAMMA})`, color: 'var(--c7)', puntos: true, forma: 'cuadro', hueco: true, linea: false, soloPuntos: true, pts: conT.map(e => ({ x: e.k, y: e.G, etq: `G = ${fmt(e.G, 3)}` })) }] });
    const okR = R.tr.filter(e => e.exito).map(e => e.retorno), noR = R.tr.filter(e => !e.exito).map(e => e.retorno);
    explicar(gR, {
      evalua: 'la recompensa acumulada de cada episodio. R<sub>e</sub> es la suma sin descontar que imprime el firmware; G<sub>e</sub> es la suma descontada, la magnitud que Q-Learning estima desde el estado inicial, calculada aquí con las recompensas de cada paso.',
      observa: `media de R<sub>e</sub>: ${okR.length ? fmt(media(okR), 2) : '—'} en los episodios que llegaron y ${noR.length ? fmt(media(noR), 2) : '—'} en los que no. Los valores más negativos coinciden con episodios con varias acciones inválidas (máximo ${Math.max(...R.tr.map(e => e.invalidas))} en un episodio). La suma de las recompensas de cada trayectoria coincide con R<sub>e</sub> registrado (diferencia máxima ${R.consR.toExponential(1)}).`,
      interpreta: 'R<sub>e</sub> separa los episodios exitosos (la recompensa terminal +1 domina) de los fallidos (acumulan el costo por paso y las penalizaciones). G<sub>e</sub> queda por debajo de R<sub>e</sub> en los episodios exitosos largos, porque la recompensa terminal llega tarde y se descuenta γ<sup>T−1</sup>.',
      conclusion: 'el retorno registrado es consistente con las recompensas paso a paso. Es la curva «recompensa acumulada contra episodios» medida en el robot; G<sub>e</sub> explica por qué el agente prefiere caminos cortos aunque R<sub>e</sub> sea similar.' });

    // e) acciones inválidas
    add(`<h5>e) Acciones inválidas por episodio</h5>`);
    const gI = div(`g-${o}-inv`);
    G.barras(gI, { titulo: `${o}: acciones que intentaron salir de la malla`, ex: 'Episodio (orden cronológico)', ey: 'Acciones inválidas', alto: 210, dy: 0, ocultarCero: true, fy: (x) => fmt(x, 0), categorias: R.eps.map(e => e.k),
      series: [{ nombre: 'Entrenamiento', color: colO(o), vals: R.eps.map(e => e.entrenar ? e.invalidas : 0) }, { nombre: 'Validación', color: 'var(--texto)', vals: R.eps.map(e => e.entrenar ? 0 : e.invalidas) }] });
    explicar(gI, {
      evalua: 'cuántas veces el agente eligió una acción que habría llevado una articulación fuera de la malla permitida. El firmware no mueve el brazo (s′ = s), cuenta el paso y da r = −1.',
      observa: `${R.tr.reduce((s, e) => s + e.invalidas, 0)} acciones inválidas en ${R.tr.reduce((s, e) => s + e.pasos, 0)} pasos de entrenamiento válidos (f_inv = ${fmt(100 * finv, 1)} %); ${vf ? `${vf.invalidas} en la validación final` : ''}. En las transiciones inválidas registradas que alimentan la tabla, el brazo no cambió de consigna en ${R.invTot - R.invMueve} de ${R.invTot}.`,
      interpreta: 'las acciones inválidas aparecen cuando el brazo explora cerca de los límites; con la penalización de −1 su valor Q baja y la política greedy deja de elegirlas en los estados ya visitados.',
      conclusion: `la protección de límites funciona como se diseñó (ninguna consigna registrada salió de la malla: ${R.fueraMalla} casos). La penalización también es la principal causa de los retornos muy negativos.` });

    // f) y g) ADC y distancia en tres episodios
    const tres = [[sel.primero, 'Primer episodio de entrenamiento', 'var(--c7)', '5 4'], [sel.exitoso, 'Episodio exitoso más corto (sesión de la tabla final)', colO(o), null], [sel.validacion, 'Validación greedy final', 'var(--texto)', null]].filter(x => x[0]);
    const nombre = (e) => e.entrenar ? `registro ${e.registro}, ep. ${e.episodio}` : `RUN, registro ${e.registro}`;
    add(`<h5>f) Evolución de la lectura óptica</h5>`);
    const gA = div(`g-${o}-adc`);
    G.lineas(gA, { titulo: `${o}: ADC después de cada paso`, ex: 'Paso', ey: 'ADC', ymin: 0, ymax: 4300, alto: 250, dy: 0, leyendaSiempre: true,
      series: tres.map(([e, n, c, t]) => ({ nombre: `${n} (${nombre(e)})`, color: c, trazo: t, ancho: e.entrenar ? 1.8 : 2.4, pts: e.trayectoria.map(q => ({ x: q.paso, y: q.adc })) })),
      refs: [{ y: ADCMAX, etq: `saturación del ADC (${ADCMAX})` }, { y: U, etq: `umbral U = ${U}`, abajo: true }] });
    const v0 = sel.validacion;
    explicar(gA, {
      evalua: `cómo cambia la lectura de la LDR a lo largo de tres episodios representativos: el primero (tabla vacía), el exitoso más corto de la sesión que produjo la tabla final y la validación greedy. La llegada exige superar U = ${U}.`,
      observa: tres.map(([e, n]) => `${n.toLowerCase()}: máximo ${fmt(e.amax, 0)}${e.iU >= 0 ? `, supera U en el paso ${e.trayectoria[e.iU].paso}` : ', nunca supera U'}`).join('; ') + '.',
      interpreta: `la lectura sube de forma irregular al acercarse; cerca del LED puede saturar en ${ADCMAX} y entonces deja de informar la distancia (${R.eps.filter(e => e.adc_final >= ADCMAX).length} de los ${R.eps.length} episodios de ${o} terminaron con el ADC saturado). ${v0 && v0.aba ? `En la validación hay ${v0.aba} pasos en los que el brazo vuelve a la pose de dos pasos antes: la lectura sube y baja entre dos poses vecinas hasta que una medición supera el umbral.` : ''}`,
      conclusion: 'la señal óptica tiene gradiente suficiente para guiar el aprendizaje, pero su variación entre visitas a la misma pose hace que la llegada dependa en parte de la lectura de ese instante.' });
    add(`<h5>g) Distancia nominal al objetivo</h5>`);
    const gD = div(`g-${o}-dist`);
    G.lineas(gD, { titulo: `${o}: distancia nominal punta–objetivo`, ex: 'Paso', ey: 'Distancia [mm]', ymin: 0, alto: 250, dy: 1, leyendaSiempre: true,
      series: tres.map(([e, n, c, t]) => ({ nombre: `${n} (${nombre(e)})`, color: c, trazo: t, ancho: e.entrenar ? 1.8 : 2.4, pts: e.trayectoria.map(q => ({ x: q.paso, y: q.dist })) })),
      refs: [{ y: TOL, etq: `tolerancia geométrica ${TOL} mm`, abajo: true }] });
    explicar(gD, {
      evalua: `la distancia entre la punta y el objetivo, calculada por cinemática directa a partir de las consignas (no es una medición). La línea marca la condición geométrica d ≤ ${TOL} mm.`,
      observa: tres.map(([e, n]) => `${n.toLowerCase()}: mínimo ${fmt(e.dmin, 1)} mm${e.iD >= 0 ? `, entra a la tolerancia en el paso ${e.trayectoria[e.iD].paso}` : ''}${e.iD >= 0 && e.iU > e.iD ? ` pero la luz supera U recién en el paso ${e.trayectoria[e.iU].paso}` : ''}`).join('; ') + '.',
      interpreta: 'al comparar con la gráfica anterior se ve por qué la llegada combina dos criterios: estar dentro de la tolerancia nominal no garantiza que el LED ilumine la LDR, y una lectura alta lejos del objetivo no se acepta.',
      conclusion: 'la distancia guía al agente cuando la LDR todavía no ve el LED; la confirmación final la da la lectura óptica.' });

    // h) trayectorias
    add(`<h5>h) Recorridos reconstruidos sobre el tablero <span class="et calc">CALCULADO</span></h5>`);
    const fig = add('<div class="tres"></div>');
    fig.innerHTML = tres.map(([e, n, c]) => trayectoriaSVG(o, e, `${n} — ${nombre(e)}`, c)).join('');
    add(`<p class="nota">Reconstrucción nominal por cinemática directa a partir de las consignas registradas: no es una trayectoria medida. Tablero ${me.geometria.tablero_mm.join(' × ')} mm a escala; círculo hueco = inicio, cuadrado = final (relleno si llegó); las puntas de flecha indican el sentido. Los círculos punteados alrededor de cada objetivo tienen el radio de la tolerancia (${TOL} mm).</p>`);
    const lt = div(`lect-${o}-tray`);
    explicar(lt, {
      evalua: 'cómo cambia la forma del recorrido entre el inicio del entrenamiento, un episodio exitoso y la política greedy.',
      observa: tres.map(([e, n]) => `${n.toLowerCase()}: ${e.pasos} pasos, ${e.distintos} poses distintas`).join('; ') + '.',
      interpreta: 'el primer episodio recorre el tablero casi al azar; los episodios exitosos se concentran en la región del objetivo. La política greedy no sigue una línea recta: avanza por incrementos articulares y puede detenerse en idas y vueltas entre poses vecinas.',
      conclusion: 'el aprendizaje se manifiesta como una reducción de la región explorada y de la longitud del recorrido, sin que el agente use cinemática inversa.' });

    // i) política aprendida y cobertura
    add(`<h5>i) Política aprendida y cobertura del espacio de estados <span class="et calc">CALCULADO</span></h5>`);
    const b1s = Array.from({ length: N_S1 }, (_, i) => B1MIN + DEL * i), b2s = Array.from({ length: N_S2 }, (_, j) => B2MIN + DEL * j);
    const CS = R.visitados / NS, CSA = R.pares.size / NSA;
    add(`<div class="tarjetas">${[tj(`${R.visitados} / ${NS}`, 'estados visitados'), tj(pct(R.visitados, NS, 1), 'C_S = visitados / 1155'), tj(`${R.pares.size} / ${NSA}`, 'pares (s, a) ejecutados'), tj(pct(R.pares.size, NSA, 2), 'C_SA = pares / 9240'),
      tj(R.qNoCero != null ? `${R.qNoCero} / ${R.paresQ}` : '—', 'estados / pares con Q ≠ 0 (comprobación)')].join('')}</div>`);
    if (R.sinTray) add(`<p class="aviso">${R.sinTray} episodio(s) de la sesión que produjo la tabla final no tienen trayectoria en el registro: C_S y C_SA son cotas inferiores.</p>`);
    add('<p class="nota">Mapa de la política: flechas simples = acciones de 5° (↑/↓ cambian β₁, →/← cambian β₂); flechas dobles = acciones de 15°. Sin flecha: todas las Q del estado valen 0. Punto en la esquina: estado visitado según los registros. Borde: pose inicial y consigna de referencia.</p>');
    const gQ = div(`g-${o}-pol`);
    if (R.Q) {
      const z = b1s.map(a => b2s.map(b => { const q = R.Q.get(a + ',' + b); return q && q.some(x => x !== 0) ? Math.max(...q) : null; })), vals = z.flat().filter(x => x != null);
      const greedy = (q) => q.indexOf(Math.max(...q));
      G.calor(gQ, { titulo: `${o}: acción greedy y máx. Q por estado (tabla final)`, ex: 'β₂ [°]', ey: 'β₁ [°]', unidad: 'máx. Q del estado', filas: b1s, cols: b2s, z, vmin: Math.min(...vals), vmax: Math.max(...vals), ancho: 760, celda: 15, minTexto: 10,
        resalta: (i, j) => (b1s[i] === INI[0] && b2s[j] === INI[1]) || (cons && Math.abs(b1s[i] - cons[0]) <= 2.5 && Math.abs(b2s[j] - cons[1]) <= 2.5),
        punto: (i, j) => R.N[i][j] > 0,
        texto: (i, j, x) => x == null ? '' : FLECHA[greedy(R.Q.get(b1s[i] + ',' + b2s[j]))],
        info: (i, j, x) => { const q = R.Q.get(b1s[i] + ',' + b2s[j]); const n = R.N[i][j];
          if (x == null) return `β = (${b1s[i]}°, ${b2s[j]}°)<br>todas las Q = 0 (sin acción definida)<br>visitas registradas: ${n}`;
          const a = greedy(q); return `β = (${b1s[i]}°, ${b2s[j]}°)<br>acción greedy: <b>${a} (${NOMBRE_ACC[a]})</b><br>máx. Q = ${fmt(x, 3)}<br>visitas registradas: ${n}`; } });
      const top = R.v.q_final.filas.filter(r => r.slice(2).some(x => x !== 0)).sort((u, w) => Math.max(...w.slice(2)) - Math.max(...u.slice(2))).slice(0, 10);
      const cerca = cons ? top.filter(r => Math.hypot(r[0] - cons[0], r[1] - cons[1]) <= 15).length : 0;
      const n15 = [...R.Q.values()].filter(q => q.some(x => x !== 0) && greedy(q) >= 4).length;
      explicar(gQ, {
        evalua: 'qué decidiría la política aprendida en cada estado y cuánta experiencia la respalda. El color es el mayor valor Q del estado; la flecha, la acción de ese valor.',
        observa: `${R.qNoCero} estados tienen alguna Q distinta de cero y en ${n15} de ellos la acción greedy es de 15°. ${cons ? `De los 10 estados con mayor Q, ${cerca} están a menos de 15° de la consigna de referencia.` : ''} ${R.empates ? `En ${R.empates} estados hay empate entre acciones con el mismo valor máximo; el firmware lo resuelve al azar.` : ''}`,
        interpreta: `${cerca >= 6 ? 'el valor se concentra cerca de la consigna de referencia' : 'el valor no se concentra en la consigna de referencia: los estados de mayor Q son los que precedieron a las llegadas registradas, y la llegada se acepta en cualquier pose con ADC ≥ U y d ≤ ' + TOL + ' mm, no solo en esa consigna'}. Desde allí el valor se propaga hacia atrás por los caminos recorridos, de modo que la política solo está definida en un corredor que une la pose inicial con la zona iluminada.`,
        conclusion: 'la política es local: es válida desde la pose inicial del entrenamiento y en su entorno, no en todo el espacio de trabajo.' });
    } else gQ.innerHTML = `<p class="pend">No hay tabla Q de ${o} en el repositorio.</p>`;
    const gV = div(`g-${o}-vis`), zv = R.N.map(f => f.map(n => n > 0 ? n : null)), nmax = Math.max(...R.N.flat());
    G.calor(gV, { titulo: `${o}: frecuencia de visita de cada estado (sesión de la tabla final)`, ex: 'β₂ [°]', ey: 'β₁ [°]', unidad: 'visitas', filas: b1s, cols: b2s, z: zv, vmin: 1, vmax: nmax, ancho: 760, celda: 15, minTexto: 10,
      resalta: (i, j) => (b1s[i] === INI[0] && b2s[j] === INI[1]) || (cons && Math.abs(b1s[i] - cons[0]) <= 2.5 && Math.abs(b2s[j] - cons[1]) <= 2.5),
      texto: () => '', info: (i, j, n) => `β = (${b1s[i]}°, ${b2s[j]}°)<br>visitas: <b>${n || 0}</b>` });
    const polT = R.pol.filter(e => e.trayectoria.length), totPasos = polT.reduce((s, e) => s + e.pasos, 0), totAba = polT.reduce((s, e) => s + e.aba, 0);
    const masV = (() => { let b = [0, 0, 0]; R.N.forEach((f, i) => f.forEach((n, j) => { if (n > b[0]) b = [n, i, j]; })); return b; })();
    explicar(gV, {
      evalua: 'dónde se concentró la experiencia del agente. Cuenta las veces que el brazo estuvo en cada estado, incluido el inicial de cada episodio, en los episodios de entrenamiento que alimentan la tabla final.',
      observa: `C_S = ${pct(R.visitados, NS, 1)} y C_SA = ${pct(R.pares.size, NSA, 2)}. El estado más visitado es (${b1s[masV[1]]}°, ${b2s[masV[2]]}°), con ${masV[0]} visitas. En esos episodios, ${totAba} de ${totPasos} pasos (${pct(totAba, totPasos, 1)}) regresan a la pose de dos pasos antes (oscilación A → B → A).`,
      interpreta: `con decenas de episodios el agente explora una fracción pequeña del espacio: la mayor parte de los ${NSA} pares estado-acción nunca se probó. La exploración se concentra alrededor de la pose inicial (todas las trayectorias empiezan allí) y en la zona del objetivo. ${R.qNoCero == null ? '' : R.qNoCero <= R.visitados ? `La cuenta de estados con Q ≠ 0 (${R.qNoCero}) no supera la de visitados (${R.visitados}): los estados terminales se visitan, pero desde ellos no se actualiza ninguna acción.` : `La tabla tiene más estados con Q ≠ 0 (${R.qNoCero}) que los visitados en las trayectorias disponibles (${R.visitados}) porque ${R.sinTray} episodio(s) de esa sesión no tienen trayectoria registrada; la cobertura calculada es una cota inferior.`}`,
      conclusion: 'la cobertura baja es coherente con una política local y con una tabla Q lejos de la convergencia; ampliar la validación a otras poses iniciales requeriría más episodios desde esas poses.' });

    // j) oscilaciones
    add(`<h5>j) Oscilaciones y ciclos</h5>`);
    const to = add('<table class="datos izq"></table>');
    const filasO = [...tres.map(([e, n]) => [n, nombre(e), e.pasos, e.distintos, e.aba, e.abaMax, e.exito ? 'sí' : 'no'])];
    tabla(to, ['Episodio', 'Registro', 'Pasos', 'Poses distintas', 'Pasos A → B → A', 'Racha más larga de A → B → A', '¿Llegó?'], filasO);
    explicar(div(`lect-${o}-osc`), {
      evalua: 'si el agente repite movimientos de ida y vuelta entre dos poses vecinas. Un paso A → B → A cuenta cuando la pose vuelve a la de dos pasos antes.',
      observa: v0 ? `en la validación greedy ${v0.aba} de ${v0.pasos} pasos son retornos A → B → A, con una racha máxima de ${v0.abaMax} seguidos; recorrió ${v0.distintos} poses distintas.` : 'no hay validación con trayectoria.',
      interpreta: 'con ε = 0 la política es determinista salvo empates, así que una oscilación significa que en la pose A la mejor acción lleva a B y en B la mejor acción vuelve a A. Ocurre cuando la tabla aprendió que el objetivo está entre ambas poses: la llegada se produce cuando una de las lecturas en esas poses supera el umbral.',
      conclusion: 'la oscilación es una consecuencia de la resolución de la malla y de la variación de la lectura óptica, no un fallo de implementación; es la principal limitación de la política greedy observada.' });

    add(traza(o));
  });
  function traza(o) {
    return `<p class="traza"><a class="boton-t" href="#codigo=${INFORME(o)}"><span>Datos</span>Informe y registros de ${o}</a><a class="boton-t" href="#codigo=docs/js/fisico.js"><span>Código</span>Cálculos (fisico.js)</a><a class="boton-t" href="#codigo=${INO}"><span>Firmware</span>BrazoQLearningGlobal.ino</a><a class="boton-t" href="#codigo=06_firmware/BrazoQLearningFinal/tablas_q.h"><span>Tabla Q</span>tablas_q.h</a><a class="boton-t" href="#verif-q"><span>Procedimiento</span>Origen de la tabla Q</a></p>`;
  }

  // =============================================================== 6.4 Reproductor
  let animar = null;
  window.rehacerLienzo = (id) => { const v = $(id), n = v.cloneNode(false); n.width = +(v.dataset.w || v.width); n.height = +(v.dataset.h || v.height); delete n.dataset.w; delete n.dataset.h; n.removeAttribute('style'); v.replaceWith(n); return n; };
  selector($('sel-fis'), objs.filter(o => A[o]), (o) => {
    const R = A[o], con = R.eps.filter(e => e.trayectoria.length), sel = $('fis-episodio');
    tabla('tabla-fis', ['Orden', 'Registro', 'Episodio', 'Tipo', 'Pasos', 'Retorno R', '¿Llegó?', 'Inválidas', 'ADC final', 'Duración [s]', 'Nota'],
      R.eps.map(e => [e.k, e.registro, e.episodio, e.entrenar ? 'entrenamiento' : 'validación (greedy)', e.pasos, fmt(e.retorno, 3), e.exito ? 'sí' : 'no', e.invalidas, fmt(e.adc_final, 2), fmt(e.duracion_s, 1),
        !e.valido ? 'excluido' : e.interrumpido ? 'interrumpido' : !e.trayectoria.length ? 'sin trayectoria' : '']));
    sel.innerHTML = con.map((e, i) => `<option value="${i}">${e.entrenar ? `Entrenamiento: registro ${e.registro}, ep. ${e.episodio}` : `Validación greedy (registro ${e.registro})`} — ${e.pasos} pasos, ${e.exito ? 'llegó' : 'no llegó'}${e.valido ? '' : ' (excluido)'}</option>`).join('');
    sel.value = con.length - 1;
    const T = crearTablero(rehacerLienzo('fis-lienzo'), p), slider = $('fis-paso'), info = $('fis-info');
    let e = null, timer = null;
    const parar = () => { clearInterval(timer); timer = null; $('fis-play').textContent = 'Reproducir'; };
    const cuadro = (k) => { const t = e.trayectoria, color = T.col('--c-' + o); T.base(o); T.trazo(t.slice(0, k + 1).map(q => tip(q.b1, q.b2)), color); T.brazo(t[k].b1, t[k].b2, color);
      const q = t[k]; info.innerHTML = `Paso <b>${q.paso}</b>/${t.length} · acción ${q.accion} (${NOMBRE_ACC[q.accion]})${q.invalida ? ' <span class="pend">inválida</span>' : ''} · β = (${q.b1}°, ${q.b2}°) · ADC <b>${fmt(q.adc, 0)}</b> · d = ${fmt(q.dist, 1)} mm · r = ${fmt(q.r, 3)}${q.terminal ? ' · <b>llegó</b>' : ''}`; };
    const cargar = () => { parar(); e = con[+sel.value]; slider.max = e.trayectoria.length - 1; slider.value = 0; cuadro(0); };
    sel.onchange = cargar; slider.oninput = () => { parar(); cuadro(+slider.value); };
    $('fis-play').onclick = () => { if (timer) return parar(); if (+slider.value >= +slider.max) slider.value = 0; $('fis-play').textContent = 'Pausa';
      timer = setInterval(() => { if (+slider.value >= +slider.max) return parar(); slider.value = +slider.value + 1; cuadro(+slider.value); }, 180); };
    animar = parar; cargar();
  });
  document.addEventListener('pestana', (ev) => { if (ev.detail !== 'pruebas' && animar) animar(); });

  // =============================================================== 7. Tabla de validación
  {
    const filas = [];
    objs.filter(o => A[o]).forEach(o => A[o].val.forEach((e, n) => filas.push([o, 'BrazoQLearningGlobal (entrenamiento)', e.registro, n === A[o].val.length - 1 ? 'final' : 'anterior', e.pasos, fmt(e.retorno, 3), fmt(e.adc_final, 1), e.dfin != null ? fmt(e.dfin, 1) + ' mm' : '—', e.invalidas,
      e.exito ? '<span class="estado ok">llegó</span>' : '<span class="estado pendiente">no llegó</span>'])));
    objs.forEach(o => filas.push([o, 'BrazoQLearningFinal (tablas en flash)', 'sin registro', '—', '—', '—', '—', '—', '—', '<span class="estado pendiente">ensayado sin registro: no verificable</span>']));
    tabla('tabla-val-comp', ['Objetivo', 'Firmware', 'Registro', 'Validación', 'Pasos', 'Retorno R', 'ADC final', 'd final', 'Inválidas', 'Resultado'], filas, 'datos izq');
    const fin = objs.filter(o => A[o] && A[o].vf), ok = fin.filter(o => A[o].vf.exito);
    explicar('lect-val-comp', {
      evalua: 'si la política greedy de cada objetivo alcanza el botón sin explorar ni aprender, con el criterio óptico y geométrico del firmware.',
      observa: `con el firmware de entrenamiento, la validación final llegó en ${ok.length} de ${fin.length} objetivos (${fin.map(o => `${o}: ${A[o].vf.pasos} pasos`).join('; ')}). ${A.P2 && A.P2.val.length > 1 ? `En P2 hubo una validación anterior que no llegó en ${A.P2.val[0].pasos} pasos; se repitió después de más entrenamiento.` : ''} Todas las validaciones exitosas terminaron con ADC ≥ U y d ≤ ${TOL} mm${objs.every(o => !A[o] || A[o].exitoOk) ? ', comprobado paso a paso en las trayectorias' : ''}.`,
      interpreta: 'cada fila es una única ejecución desde la pose inicial del entrenamiento. Demuestra que la política aprendida puede llevar el brazo al objetivo, pero no cuantifica con qué probabilidad lo hace.',
      conclusion: 'la validación física documentada existe para los tres objetivos con el firmware de entrenamiento. El firmware final se ensayó en el robot según el equipo, pero sin registro serial su resultado no es evidencia verificable; la repetibilidad no está demostrada en ninguno de los dos.' });
  }

  // =============================================================== 8. Comparación
  {
    const st = (a) => a.length >= 3 ? `${fmt(media(a), 1)} / ${fmt(mediana(a), 1)} / ${fmt(sd(a), 1)} / ${Math.min(...a)} / ${Math.max(...a)}` : a.length ? `n = ${a.length}: ${a.join(', ')}` : '—';
    const os = objs.filter(o => A[o]);
    tabla('tabla-comp', ['Objetivo', 'N (válidos)', 'N_éxito', 'P_éxito', 'P_éxito primer → último bloque', 'T de los exitosos: media / mediana / desv. / mín / máx', 'f_inv', 'R̄ (todos)', 'Validación final: pasos, R'],
      os.map(o => { const R = A[o], ok = R.ok.map(e => e.pasos), b0 = R.bloques[0], bN = R.bloques[R.bloques.length - 1], tp = R.tr.reduce((s, e) => s + e.pasos, 0);
        return [`<b style="color:${COLOR[o]}">${o}</b>`, R.tr.length, R.ok.length, pct(R.ok.length, R.tr.length), `${pct(b0.filter(e => e.exito).length, b0.length)} (${b0.length}) → ${pct(bN.filter(e => e.exito).length, bN.length)} (${bN.length})`, st(ok),
          pct(R.tr.reduce((s, e) => s + e.invalidas, 0), tp, 1), fmt(media(R.tr.map(e => e.retorno)), 3), R.vf ? `${R.vf.pasos}, ${fmt(R.vf.retorno, 3)}` : '—']; }));
    G.barras($('g-comp-bloques'), { titulo: 'P_éxito en el primer y en el último bloque TRAIN', ey: 'P_éxito [%]', ymax: 100, alto: 240, dy: 0, categorias: os, ocultarCero: true, fy: (x) => fmt(x, 0),
      series: [{ nombre: 'Primer bloque', color: 'var(--c7)', vals: os.map(o => 100 * A[o].bloques[0].filter(e => e.exito).length / A[o].bloques[0].length) },
        { nombre: 'Último bloque', color: 'var(--acento)', vals: os.map(o => { const b = A[o].bloques[A[o].bloques.length - 1]; return 100 * b.filter(e => e.exito).length / b.length; }) }] });
    G.puntos($('g-comp-pasos'), { titulo: 'Pasos de los episodios de entrenamiento exitosos', ey: 'Pasos', ymin: 0, ymax: MAXP, alto: 240, grupos: os, sinDesplazar: true,
      series: os.map(o => ({ nombre: o, color: COLOR[o], vals: os.map(x => x === o ? A[o].ok.map(e => e.pasos) : []) })),
      refs: os.filter(o => A[o].vf && A[o].vf.exito).length ? [] : [] });
    const b = os.map(o => { const R = A[o], b0 = R.bloques[0], bN = R.bloques[R.bloques.length - 1]; return [o, b0.filter(e => e.exito).length / b0.length, bN.filter(e => e.exito).length / bN.length]; });
    explicar('g-comp-bloques', {
      evalua: 'si los tres objetivos muestran la misma tendencia de aprendizaje y si alguno es más difícil. Se compara la proporción de episodios exitosos del primer y del último bloque TRAIN de cada objetivo, y la dispersión de los pasos de los episodios exitosos (cada punto es un episodio; la raya, la media).',
      observa: b.map(([o, a, z]) => `${o}: ${fmt(100 * a, 0)} % → ${fmt(100 * z, 0)} %`).join('; ') + `. Pasos de los exitosos: ${os.map(o => `${o} ${A[o].ok.length ? `${Math.min(...A[o].ok.map(e => e.pasos))}–${Math.max(...A[o].ok.map(e => e.pasos))}` : '—'}`).join(', ')}.`,
      interpreta: `el último bloque supera al primero en ${b.filter(([, a, z]) => z > a).length} de ${b.length} objetivos, pero los bloques tienen entre ${Math.min(...os.flatMap(o => A[o].bloques.map(x => x.length)))} y ${Math.max(...os.flatMap(o => A[o].bloques.map(x => x.length)))} episodios, el orden no se aleatorizó y las sesiones no partieron siempre de la misma tabla (en P3 el último bloque empezó en cero): las diferencias entre objetivos no pueden atribuirse con seguridad a la geometría o a la óptica. Por eso no se reportan pruebas de hipótesis.`,
      conclusion: 'la comparación es descriptiva: los tres objetivos se aprenden con el mismo agente y los mismos hiperparámetros, con un desempeño del mismo orden; una comparación inferencial requeriría repetir el entrenamiento varias veces por objetivo.' });
  }

  // =============================================================== 9. Matriz de requisitos
  {
    const os = objs.filter(o => A[o]);
    const okVal = os.filter(o => A[o].vf && A[o].vf.exito).length, unaVal = os.every(o => A[o].val.filter(e => e.exito).length <= 1);
    const verif = os.flatMap(o => (A[o].v.verificacion_q || []).filter(c => c.coincide));
    const indep = os.filter(o => A[o].v.q_final && A[o].v.q_final.registro);
    const mejora = os.filter(o => { const R = A[o], b0 = R.bloques[0], bN = R.bloques[R.bloques.length - 1]; return bN.filter(e => e.exito).length / bN.length > b0.filter(e => e.exito).length / b0.length; }).length;
    const accTot = os.reduce((s, o) => s + A[o].accTot, 0), accOk = os.reduce((s, o) => s + A[o].accOk, 0);
    const invTot = os.reduce((s, o) => s + A[o].invTot, 0), invMueve = os.reduce((s, o) => s + A[o].invMueve, 0), fuera = os.reduce((s, o) => s + A[o].fueraMalla, 0);
    const interr = os.flatMap(o => A[o].eps.filter(e => e.interrumpido).map(e => `${o}, registro ${e.registro}`));
    const exitosOk = os.every(o => A[o].exitoOk);
    const E = (k) => ({ ok: '<span class="estado ok">Verificado</span>', parcial: '<span class="estado parcial">Parcialmente verificado</span>', pend: '<span class="estado pendiente">Pendiente de validación</span>' })[k];
    tabla('tabla-req', ['Requisito', 'Método', 'Evidencia', 'Resultado', 'Estado'], [
      ['Manipulador planar de 2 GDL', 'Inspección del montaje; calibración PWM', '<a href="#caracterizacion">Caracterización §1</a>; firmware (L1, L2, pines)', `Brazo RR operado en ${os.reduce((s, o) => s + A[o].eps.length, 0)} episodios registrados`, E('ok')],
      ['Q-Learning tabular implementado en el ESP32', 'Reproducción de las tablas exportadas a partir de las transiciones', '<a href="#verif-q">§5.4</a>', `${verif.length} comparaciones coinciden (máx |ΔQ| ≤ ${Math.max(...verif.map(c => c.max_dif)).toExponential(1)}); independientes en ${indep.join(' y ')}`, E('ok')],
      ['Sin cinemática inversa', 'Inspección del firmware y de la convención de las acciones', `<a href="#fn-ejecutarAccion">ejecutarAccion()</a>; transiciones registradas`, `Las acciones suman incrementos fijos: ${accOk} de ${accTot} transiciones válidas cambian la consigna exactamente según la tabla de acciones`, E('ok')],
      ['Aprendizaje con la interacción', 'P_éxito del primer frente al último bloque; pasos por episodio', '<a href="#comparacion">§8</a>, <a href="#por-objetivo">§6</a>', `P_éxito aumenta en ${mejora} de ${os.length} objetivos; muestras pequeñas y dependientes`, mejora === os.length ? E('parcial') : E('pend')],
      ['Confirmación física de la llegada', 'Criterio conjunto ADC ≥ Uₖ y d ≤ 30 mm en el firmware; revisión de los pasos terminales', '<a href="#fn-objetivoAlcanzado">objetivoAlcanzado()</a>; trayectorias', `${exitosOk ? 'Todos' : 'No todos'} los episodios exitosos cumplen ambos criterios en el último paso; d es nominal y no hay confirmación visual documentada`, E('parcial')],
      ['Al menos dos objetivos reales alcanzados', 'Validación greedy (RUN) por objetivo', '<a href="#validacion-final">§7</a>', `${okVal} de ${os.length} objetivos alcanzados en la validación final${unaVal ? ', una ejecución exitosa por objetivo' : ''}`, okVal >= 2 ? E('ok') : E('pend')],
      ['Repetibilidad de la política greedy', 'Validaciones repetidas por objetivo', '—', 'No se repitieron las validaciones exitosas', E('pend')],
      ['Operación segura', 'Transiciones inválidas registradas; parada «!»', '<a href="#fn-revisarParada">revisarParada()</a>; registros', `${invTot - invMueve} de ${invTot} acciones inválidas sin movimiento; ${fuera} consignas fuera de la malla; ${interr.length} episodio(s) interrumpido(s) con «!»${interr.length ? ` (${interr.join('; ')})` : ''}`, invMueve === 0 && fuera === 0 ? (interr.length ? E('ok') : E('parcial')) : E('pend')],
      ['Implementación en ESP32 con Arduino', 'Compilación en CI y ejecución en la placa', '<a href="#fisico">§5</a>; flujo firmware', 'BrazoQLearningGlobal compilado y ejecutado en el robot', E('ok')],
      ['Validación con el firmware final', 'RUN P1/P2/P3 con BrazoQLearningFinal', '<a href="#validacion-final">§7</a>', `Compila en CI; tablas de P2 y P3 idénticas a las exportadas${A.P1 && !A.P1.v.q_final.registro ? ', P1 reconstruida' : ''}; ensayo físico informado por el equipo, sin registro serial ni resultado por objetivo documentados`, E('pend')]]);
  }

  // =============================================================== 10. Discusión y conclusiones
  {
    const os = objs.filter(o => A[o]);
    const cs = os.map(o => `${o} ${pct(A[o].visitados, NS, 1)}`).join(', '), csa = os.map(o => `${o} ${pct(A[o].pares.size, NSA, 2)}`).join(', ');
    const vf = os.filter(o => A[o].vf).map(o => `${o} en ${A[o].vf.pasos} pasos`).join(', ');
    const osc = os.filter(o => A[o].sel.validacion && A[o].sel.validacion.aba).map(o => `${o} (${A[o].sel.validacion.aba} de ${A[o].sel.validacion.pasos} pasos)`).join(', ');
    $('discusion').innerHTML = `
<p><b>Qué ocurrió.</b> En los ${os.length} objetivos el agente pasó de no llegar con la tabla vacía a llegar en parte de los episodios siguientes, y la política greedy final alcanzó el botón (${vf}) con el firmware de entrenamiento. La tabla Q de cada objetivo se explica exactamente por las transiciones registradas, lo que verifica la implementación de Q-Learning en el robot y fija de qué sesiones sale cada política.</p>
<p><b>Por qué ocurrió.</b> La recompensa combina dos señales con escalas comparables: el acercamiento nominal, que orienta al agente cuando la LDR todavía no ve el LED, y el aumento de la lectura óptica, que domina cerca del objetivo. La recompensa terminal se propaga hacia atrás por los caminos recorridos (γ = ${GAMMA}), y las acciones de 15° permiten cruzar el espacio en pocos pasos. Con ε = 0,2 el agente sigue explorando, por eso el entrenamiento alterna episodios buenos y malos hasta el final.</p>
<p><b>Cómo se evaluó.</b> Con cuatro niveles: verificación del modelo, entrenamiento sobre lecturas medidas, entrenamiento en el robot y validación greedy física. Las métricas se calculan con definiciones explícitas sobre los registros originales, separando entrenamiento y validación, y sin estadística inferencial, porque las muestras son pequeñas y dependientes.</p>
<p><b>Qué limita las conclusiones.</b> La cobertura del espacio es baja (C_S: ${cs}; C_SA: ${csa}): la política es local. Las validaciones greedy muestran oscilaciones entre poses vecinas${osc ? ` — ${osc} —` : ''}, de modo que la llegada depende en parte de una lectura óptica favorable. Hay una sola validación exitosa documentada por objetivo, y el ensayo del firmware final en el robot no dejó registro.</p>`;
    $('conclusiones-lista').innerHTML = `<ol>
<li>Se implementó Q-Learning tabular en un ESP32 que controla un brazo planar de 2 GDL, sin cinemática inversa; la reproducción exacta de las tablas exportadas a partir de los registros verifica la implementación.</li>
<li>El agente aprendió interactuando con el robot real: en ${os.filter(o => { const B = A[o].bloques, f = (x) => x.filter(e => e.exito).length / x.length; return f(B[B.length - 1]) > f(B[0]); }).length} de ${os.length} objetivos la proporción de episodios exitosos del último bloque supera a la del primero.</li>
<li>La política greedy aprendida alcanzó ${os.filter(o => A[o].vf && A[o].vf.exito).join(', ')} desde la pose inicial, con confirmación óptica (ADC ≥ Uₖ) y geométrica nominal (d ≤ ${TOL} mm), en una ejecución por objetivo.</li>
<li>La política es local y poco explorada (C_S ≤ ${fmt(100 * Math.max(...os.map(o => A[o].visitados / NS)), 1)} %), y su comportamiento cerca del objetivo está limitado por la resolución de la malla y la variabilidad de la lectura de la LDR.</li>
<li>El firmware final se ensayó en el robot sin conservar el registro serial; mientras no se repita con registro, ese requisito y la repetibilidad se reportan como pendientes de validación.</li></ol>`;
  }
})();
