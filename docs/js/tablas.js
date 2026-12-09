// Tablas y cifras de la página, calculadas a partir de los archivos de datos (nada se copia a mano).
window.mediana = (a) => { const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };

(async () => {
  const D = await window.cargarDatos;
  const { params: p, alc, meta, resumen, barrido } = D;
  const $ = (id) => document.getElementById(id);
  const set = (id, t) => { const e = $(id); if (e) e.textContent = t; };
  const tabla = (id, cab, filas) => { const t = $(id); if (!t) return;
    t.innerHTML = `<tr>${cab.map(c => `<th>${c}</th>`).join('')}</tr>` + filas.map(f => `<tr>${f.map(c => `<td>${c}</td>`).join('')}</tr>`).join(''); };
  const falta = (id) => { const t = $(id); if (t) t.outerHTML = '<p class="pend">datos no disponibles en esta vista</p>'; };
  if (!p) { document.querySelectorAll('table.datos[id]').forEach(t => falta(t.id)); return; }

  const v = (x) => (x && typeof x === 'object' && 'valor' in x ? x.valor : x);
  const [q1a, q1b] = v(p.articulaciones.q1_rango_deg), [q2a, q2b] = v(p.articulaciones.q2_rango_deg);
  const dq = v(p.mdp_preliminar.delta_q_deg), q0 = v(p.articulaciones.q_inicial_deg);
  const N1 = (q1b - q1a) / dq + 1, N2 = (q2b - q2a) / dq + 1, nS = N1 * N2, nA = v(p.entorno.acciones).length;
  set('n-estados', `${N1} × ${N2} = ${nS.toLocaleString('es-CO')}`);
  const bytes = nS * nA * 4;
  set('bytes-tabla', `${nS.toLocaleString('es-CO')} estados × ${nA} acciones × 4 bytes = ${bytes.toLocaleString('es-CO')} bytes`);

  // Alcanzabilidad
  const objs = Object.entries(p.objetivos_mm).filter(([k]) => k.startsWith('P'));
  if (alc) tabla('tabla-alc', ['Objetivo', 'Posición [mm]', 'Distancia a la base [mm]', 'Estado de malla más cercano', 'Error de malla [mm]'],
    Object.entries(alc.objetivos).map(([k, o]) => [k, `(${p.objetivos_mm[k].join(', ')})`, fmt(o.r_mm), `(${o.q_mas_cercano_deg.map(x => fmt(x, 0)).join('°, ')}°)`, fmt(o.dmin_discreto_mm, 2)]));
  else falta('tabla-alc');

  // Recompensa
  const e = p.entorno;
  tabla('tabla-recompensa', ['Término', 'Valor', 'Para qué sirve', 'Estado'], [
    ['\\(r_{\\text{paso}}\\)', fmt(v(e.recompensa_paso), 0), 'Cada movimiento cuesta: el mejor retorno es el del camino más corto', e.recompensa_paso.estado],
    ['\\(r_{\\text{límite}}\\)', fmt(v(e.penalizacion_limite), 0), 'Castiga intentar pasar el tope del servo', e.penalizacion_limite.estado],
    ['\\(r_{\\text{meta}}\\)', '+' + fmt(v(e.recompensa_meta), 0), 'Llegar vale más que cualquier trayectoria fallida', e.recompensa_meta.estado],
    ['\\(\\lambda\\) (escala de \\(\\Phi\\))', fmt(v(e.escala_potencial_mm), 0) + ' mm', 'Intensidad del término de acercamiento', e.escala_potencial_mm.estado],
    ['\\(\\gamma\\)', fmt(v(p.mdp_preliminar.gamma), 2), 'Descuento: horizonte efectivo \\(1/(1-\\gamma)\\) = ' + fmt(1 / (1 - v(p.mdp_preliminar.gamma)), 0) + ' pasos', p.mdp_preliminar.estado]]);

  // Metas y pasos mínimos
  if (alc) {
    const pmin = {}; (resumen || []).forEach(r => { pmin[r.objetivo] = r.pasos_minimos; });
    const tol = String(fmt(v(e.tolerancia_exito_mm), 1)).replace(',', '.');
    tabla('tabla-metas', ['Objetivo', 'Estado meta \\((q_1, q_2)\\)', 'Estados dentro de la tolerancia', 'Pasos mínimos desde \\(q_0\\)'],
      Object.entries(alc.objetivos).map(([k, o]) => {
        const pasos = pmin[k] ?? (Math.abs(o.q_mas_cercano_deg[0] - q0[0]) + Math.abs(o.q_mas_cercano_deg[1] - q0[1])) / dq;
        return [k, `(${o.q_mas_cercano_deg.map(x => fmt(x, 0)).join('°, ')}°)`, o.estados_dentro_tol[tol] ?? '—', pasos];
      }));
  } else falta('tabla-metas');

  // Hiperparámetros
  if (meta) {
    const c = meta.config;
    tabla('tabla-hiper', ['Parámetro', 'Símbolo', 'Valor'], [
      ['Tasa de aprendizaje', '\\(\\alpha\\)', fmt(c.alpha, 2)], ['Descuento', '\\(\\gamma\\)', fmt(meta.parametros_entorno.gamma, 2)],
      ['Exploración inicial', '\\(\\varepsilon_0\\)', fmt(c.eps0, 2)], ['Exploración mínima', '\\(\\varepsilon_{\\min}\\)', fmt(c.eps_min, 2)],
      ['Decaimiento por episodio', '\\(\\delta\\)', fmt(c.eps_decaimiento, 2)], ['Episodios por semilla', '—', c.episodios],
      ['Semillas por objetivo', '—', c.semillas.length]]);
    set('exp-id', meta.exp_id); set('exp-commit', meta.commit);
  } else falta('tabla-hiper');

  // Resultados simulados por objetivo
  if (resumen) {
    const por = {}; resumen.forEach(r => (por[r.objetivo] ||= []).push(r));
    const filas = Object.entries(por).map(([k, rs]) => {
      const conv = rs.map(r => r.episodio_converge), greedy = rs.map(r => r.pasos_greedy_final);
      return [k, `${fmt(mediana(conv), 1)} / ${Math.max(...conv)}`, `${fmt(mediana(greedy), 0)} / ${rs[0].pasos_minimos}`,
        fmt(100 * rs.reduce((s, r) => s + r.exito_ultimos50, 0) / rs.length, 0) + ' %',
        rs.filter(r => r.pasos_greedy_final === r.pasos_minimos).length + ' de ' + rs.length];
    });
    tabla('tabla-resultados', ['Objetivo', 'Episodio de convergencia (mediana / peor)', 'Movimientos de la política aprendida / mínimo', 'Éxito en los últimos 50 episodios', 'Semillas con camino mínimo'], filas);
    const nSem = resumen.filter(r => r.objetivo === Object.keys(por)[0]).length;
    const optimos = Object.entries(por).map(([k, rs]) => [k, rs.filter(r => r.pasos_greedy_final === r.pasos_minimos).length]);
    explicar('curvas', {
      muestra: 'las curvas de aprendizaje del modelo de diseño, una por objetivo. La métrica se elige con los botones de arriba; la línea es la mediana de las semillas y la banda sombreada va de la peor a la mejor semilla. Pasa el cursor para ver los valores de un episodio.',
      observa: `al principio la recompensa es muy negativa y los movimientos son muchos (el agente explora casi al azar); en pocas decenas de episodios la recompensa sube, los movimientos bajan y la banda se estrecha. Semillas cuya política final sigue el camino más corto: ${optimos.map(([k, n]) => `${k}: ${n} de ${nSem}`).join('; ')}.`,
      conclusion: 'el agente aprende los cuatro objetivos en el modelo. P1 y P4 llegan al camino mínimo en casi todas las semillas; P2 y P3 quedan unos movimientos por encima, por el término de acercamiento de la recompensa, que acelera el aprendizaje a cambio de caminos algo más largos. Este modelo se usó para diseñar el agente antes de tener el robot; los resultados reales están en la pestaña Pruebas.' });
  } else falta('tabla-resultados');

  // Barrido
  if (barrido) {
    const cols = [['aproximacion', 'Acercamiento'], ['escala_mm', 'λ [mm]'], ['eps_min', 'ε mín.'], ['eps_decaimiento', 'δ'],
      ['episodios_hasta_llegar_med', 'Episodios hasta llegar (mediana)'], ['movimientos_hasta_llegar_med', 'Movimientos hasta llegar (mediana)'],
      ['exceso_medio_pasos', 'Exceso medio sobre el óptimo [mov.]'], ['corridas_optimas', 'Corridas óptimas']];
    if ($('tabla-barrido')) $('tabla-barrido').innerHTML = `<table class="datos"><tr>${cols.map(c => `<th>${c[1]}</th>`).join('')}</tr>` +
      barrido.map(r => `<tr>${cols.map(([k]) => `<td>${k === 'aproximacion' ? (r[k] === 'True' ? 'sí' : 'no')
        : k === 'corridas_optimas' ? `${r[k]} de ${r.corridas}` : typeof r[k] === 'number' ? fmt(r[k], Number.isInteger(r[k]) ? 0 : 2) : r[k]}</td>`).join('')}</tr>`).join('') + '</table>';
  }
  if (window.MathJax && MathJax.typesetPromise) MathJax.typesetPromise();
})();
