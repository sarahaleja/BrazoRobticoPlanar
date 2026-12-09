// Navegación por pestañas con dirección propia (#teoria, #caracterizacion, #pruebas, #simulacion, #codigo).
// Un enlace "#codigo=ruta/del/archivo" abre ese archivo en el visor de código.
(() => {
  const botones = [...document.querySelectorAll('#pestanas [role="tab"]')];
  const paneles = [...document.querySelectorAll('main > section.pestana')];
  function activar(id, enfocar) {
    if (!paneles.some(p => p.id === id)) id = paneles[0].id;
    paneles.forEach(p => { p.hidden = p.id !== id; });
    botones.forEach(b => { const on = b.dataset.tab === id; b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1; if (on && enfocar) b.focus(); });
    document.dispatchEvent(new CustomEvent('pestana', { detail: id }));
  }
  // La barra es fija (sticky): su offsetTop cambia al quedar pegada, así que se usa el final del encabezado
  const irArriba = () => { const h = document.querySelector('header'); window.scrollTo(0, h.offsetTop + h.offsetHeight); };
  function desdeHash() {
    const h = decodeURIComponent(location.hash.slice(1));
    if (h.startsWith('codigo=')) { activar('codigo'); window.abrirCodigo && window.abrirCodigo(h.slice(7)); irArriba(); return; }
    const destino = h && document.getElementById(h);
    const panel = destino && (destino.closest('section.pestana'));
    activar(panel ? panel.id : h);
    if (destino && destino !== panel) setTimeout(() => destino.scrollIntoView(), 0);
    else if (h) irArriba();
  }
  botones.forEach((b, i) => {
    b.addEventListener('click', () => { history.replaceState(null, '', '#' + b.dataset.tab); activar(b.dataset.tab); });
    b.addEventListener('keydown', (e) => {
      const d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0; if (!d) return;
      const n = botones[(i + d + botones.length) % botones.length]; history.replaceState(null, '', '#' + n.dataset.tab); activar(n.dataset.tab, true);
    });
  });
  window.addEventListener('hashchange', desdeHash);
  desdeHash();
})();
