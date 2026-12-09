// Consola del robot: conecta la página al ESP32 por USB con Web Serial (Chrome o Edge, en HTTPS o localhost)
// y envía los comandos del firmware 06_firmware/BrazoQLearningFinal. Muestra lo que responde la placa,
// dibuja el brazo con cinemática directa a partir de las líneas PASO/ESTADO y resume cada EPISODIO.
(() => {
  const $ = (id) => document.getElementById(id);
  const raiz = $('consola'); if (!raiz) return;
  const log = $('con-log'), estado = $('con-estado'), soporte = 'serial' in navigator;
  let puerto = null, escritor = null, lector = null, lineas = [], tray = [], T = null, objetivo = 'P1', adcs = [];
  const UMBRAL = { P1: 4000, P2: 3700, P3: 4000 };

  if (!soporte) {
    $('con-aviso').innerHTML = '<b>Este navegador no permite conectar la página al puerto USB.</b> Abre esta página en <b>Google Chrome</b> o <b>Microsoft Edge</b> en un computador (no funciona en Firefox, Safari ni en el celular). Mientras tanto, puedes copiar los comandos de la tabla y enviarlos desde el Monitor Serie de Arduino IDE (115200 baudios, «Nueva línea»).';
    raiz.querySelectorAll('button').forEach(b => { if (!b.classList.contains('copiar')) b.disabled = true; });
  }

  const habilitar = (on) => {
    raiz.querySelectorAll('[data-cmd], #con-enviar, #con-texto, #con-desconectar').forEach(b => { b.disabled = !on; });
    $('con-conectar').disabled = on || !soporte; $('con-parar').disabled = !on;
  };
  habilitar(false);

  function agregar(texto, clase) {
    const t = new Date().toLocaleTimeString('es-CO', { hour12: false });
    lineas.push(`[${t}] ${clase === 'tx' ? '> ' : ''}${texto}`);
    const d = document.createElement('div'); d.textContent = (clase === 'tx' ? '> ' : '') + texto; if (clase) d.className = clase;
    log.appendChild(d); while (log.childElementCount > 1500) log.firstChild.remove();
    log.scrollTop = log.scrollHeight;
  }

  async function lienzo() {
    if (!T) { const p = (await window.cargarDatos).params; T = crearTablero($('con-lienzo'), p); }
    return T;
  }
  // Tablero en vivo: trayectoria de la punta (cinemática directa de cada pose reportada), un punto por paso
  // coloreado según el ADC (más oscuro = más luz del LED en la LDR) y el valor del ADC junto a la punta.
  async function dibujar(b1, b2, adc) {
    const t = await lienzo(), c = t.col('--c-' + objetivo) || t.col('--acento'), g = t.g;
    t.base(objetivo); t.trazo(tray.map(q => fkExp(q[0], q[1], t.L1, t.L2)[1]), c);
    tray.forEach(q => { if (q[2] == null) return; const [u, v] = t.P(...fkExp(q[0], q[1], t.L1, t.L2)[1]);
      g.beginPath(); g.arc(u, v, 4, 0, 2 * Math.PI); g.fillStyle = G.colorSec(q[2] / 4095); g.fill();
      g.strokeStyle = t.col('--superficie'); g.lineWidth = 1; g.stroke(); });
    const punta = t.brazo(b1, b2, c);
    if (adc != null) { const [u, v] = t.P(...punta); g.font = '600 13px system-ui,sans-serif';
      const txt = 'ADC ' + fmt(adc, 0), w = g.measureText(txt).width + 10;
      g.fillStyle = t.col('--superficie'); g.globalAlpha = .9; g.fillRect(u + 8, v - 26, w, 20); g.globalAlpha = 1;
      g.strokeStyle = c; g.lineWidth = 1; g.strokeRect(u + 8, v - 26, w, 20); g.fillStyle = t.col('--texto'); g.fillText(txt, u + 13, v - 11); }
  }
  // Medidor de cercanía: el ADC sube cuando la LDR recibe más luz del LED, es decir, cuando la punta se acerca al objetivo
  let adcPrevio = null;
  function medidor(adc, dist, llego) {
    const U = UMBRAL[objetivo] || 4000, f = Math.max(0, Math.min(1, adc / 4095));
    $('con-medidor').hidden = false;
    $('med-adc').textContent = fmt(adc, 0);
    $('med-barra').style.width = (100 * f).toFixed(1) + '%'; $('med-barra').style.background = G.colorSec(f);
    $('med-umbral').style.left = (100 * U / 4095).toFixed(1) + '%';
    $('med-pct').textContent = `${fmt(100 * adc / U, 0)} % del umbral (${fmt(U, 0)})`;
    const d = adcPrevio == null ? '' : adc > adcPrevio ? `▲ +${fmt(adc - adcPrevio, 0)} (más luz: se acerca)` : adc < adcPrevio ? `▼ ${fmt(adc - adcPrevio, 0)} (menos luz: se aleja)` : '= sin cambio';
    $('med-delta').textContent = d; adcPrevio = adc;
    $('med-dist').textContent = dist == null ? '' : `Distancia de la punta al objetivo (cinemática directa): ${fmt(dist, 1)} mm · tolerancia 30 mm`;
    $('med-estado').textContent = llego ? 'OBJETIVO ALCANZADO (ADC ≥ umbral y d ≤ 30 mm)' : '';
  }
  let pendiente = null;
  const graficarADC = () => { if (pendiente) return; pendiente = setTimeout(() => { pendiente = null;
    G.lineas($('con-adc'), { titulo: 'Lectura de la LDR en el episodio en curso', ex: 'Paso', ey: 'ADC', ymin: 0, ymax: 4200, alto: 200, dy: 0,
      series: [{ nombre: 'ADC', color: COLOR[objetivo] || 'var(--acento)', pts: adcs.map((y, i) => ({ x: i + 1, y })) }], refs: [{ y: UMBRAL[objetivo] || 4000, etq: 'umbral' }] }); }, 150); };

  // Interpreta las líneas del firmware (mismo formato que los registros de los informes)
  function interpretar(l) {
    const c = l.split(',');
    if (c[0] === 'ESTADO' && c.length >= 9) {
      objetivo = c[1]; dibujar(+c[2], +c[3], +c[4]); medidor(+c[4], +c[7], c[8] === '1');
      $('con-pose').textContent = `${c[1]} · β = (${c[2]}°, ${c[3]}°) · ADC ${fmt(+c[4], 0)} · punta (${fmt(+c[5], 1)}, ${fmt(+c[6], 1)}) mm · d = ${fmt(+c[7], 1)} mm${c[8] === '1' ? ' · <b>objetivo alcanzado</b>' : ''}`;
    } else if (c[0] === 'PASO' && c.length === 12) {
      objetivo = c[1]; if (+c[3] === 1) { tray = [[90, 90, null]]; adcs = []; adcPrevio = null; }
      tray.push([+c[5], +c[6], +c[7]]); adcs.push(+c[7]); dibujar(+c[5], +c[6], +c[7]); medidor(+c[7], +c[8], c[10] === '1'); graficarADC();
      $('con-pose').innerHTML = `${c[1]} · paso <b>${c[3]}</b> · acción ${c[4]} · β = (${c[5]}°, ${c[6]}°) · ADC <b>${fmt(+c[7], 0)}</b> · d = ${fmt(+c[8], 1)} mm${c[10] === '1' ? ' · <b>llegó</b>' : ''}${c[11] === '1' ? ' · inválida' : ''}`;
    } else if (c[0] === 'EPISODIO' && c.length === 11) {
      const tr = document.createElement('tr');
      tr.innerHTML = [new Date().toLocaleTimeString('es-CO', { hour12: false }), c[1], c[3] === '1' ? 'entrenamiento' : 'validación (greedy)', c[4], c[6] === '1' ? '<b>sí</b>' : 'no', fmt(+c[5], 3), c[7], fmt(+c[8], 0), fmt(+c[9] / 1000, 1), c[10] === '1' ? 'sí' : 'no'].map(x => `<td>${x}</td>`).join('');
      $('con-resultados').appendChild(tr); $('con-resultados-caja').hidden = false;
    } else if (l === 'ARMED') estado.textContent = 'Conectado · movimiento habilitado (ARM)';
    else if (l === 'STOP') estado.textContent = 'Conectado · DETENIDO: envía ARM para volver a habilitar';
    else if (l === 'SISTEMA_LISTO') estado.textContent = 'Conectado · la placa se reinició y el brazo fue a (90°, 90°)';
  }

  async function leer() {
    const dec = new TextDecoderStream(); const cerrado = puerto.readable.pipeTo(dec.writable).catch(() => {});
    lector = dec.readable.getReader(); let resto = '';
    try {
      while (true) {
        const { value, done } = await lector.read(); if (done) break;
        resto += value; const partes = resto.split(/\r?\n/); resto = partes.pop();
        partes.forEach(l => { if (l.trim()) { agregar(l); interpretar(l.trim()); } });
      }
    } catch (e) { agregar('Lectura interrumpida: ' + e.message, 'err'); }
    finally { lector.releaseLock(); await cerrado; }
  }

  async function enviar(cmd) {
    if (!escritor) return;
    await escritor.write(new TextEncoder().encode(cmd === '!' ? '!' : cmd + '\n'));
    agregar(cmd, 'tx');
  }

  $('con-conectar').onclick = async () => {
    try {
      puerto = await navigator.serial.requestPort();
      await puerto.open({ baudRate: 115200 });
      escritor = puerto.writable.getWriter();
      estado.textContent = 'Conectado'; habilitar(true); agregar('Puerto abierto a 115200 baudios', 'info');
      leer().then(() => { estado.textContent = 'Desconectado'; habilitar(false); });
    } catch (e) { if (e.name !== 'NotFoundError') agregar('No se pudo abrir el puerto: ' + e.message + ' (¿está abierto el Monitor Serie de Arduino IDE?)', 'err'); }
  };
  $('con-desconectar').onclick = async () => {
    try { if (lector) await lector.cancel(); if (escritor) { escritor.releaseLock(); escritor = null; } if (puerto) await puerto.close(); } catch (e) { agregar(e.message, 'err'); }
    puerto = null; estado.textContent = 'Desconectado'; habilitar(false);
  };
  $('con-parar').onclick = () => enviar('!');
  raiz.querySelectorAll('[data-cmd]').forEach(b => { b.onclick = () => {
    if (b.dataset.cmd.startsWith('RUN') || b.dataset.cmd.startsWith('TRAIN')) { tray = []; adcs = []; adcPrevio = null; }
    enviar(b.dataset.cmd); }; });
  const mandarTexto = () => { const t = $('con-texto'); if (t.value.trim()) { enviar(t.value.trim()); t.value = ''; } };
  $('con-enviar').onclick = mandarTexto;
  $('con-texto').addEventListener('keydown', (e) => { if (e.key === 'Enter') mandarTexto(); });
  $('con-descargar').onclick = () => {
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([lineas.join('\n') + '\n'], { type: 'text/plain' }));
    a.download = `registro_validacion_${new Date().toISOString().slice(0, 16).replace(/[:T]/g, '-')}.txt`; a.click();
  };
  $('con-limpiar').onclick = () => { log.innerHTML = ''; };
  document.querySelectorAll('button.copiar').forEach(b => { b.onclick = async () => {
    try { await navigator.clipboard.writeText(b.dataset.texto); b.textContent = 'Copiado'; } catch { b.textContent = '—'; }
    setTimeout(() => { b.textContent = 'Copiar'; }, 1500); }; });
  document.addEventListener('pestana', (e) => { if (e.detail === 'pruebas' && !T) lienzo().then(t => t.base()); });

  // Para probar la interpretación sin placa: window.simularLineaConsola('PASO,P1,0,1,5,75,90,2145.65,100.06,0.100671,0,0')
  window.simularLineaConsola = (l) => { agregar(l); interpretar(l); };
})();
