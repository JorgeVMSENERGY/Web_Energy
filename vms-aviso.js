(function (w, d) {
  'use strict';

  var FIN = '2027-03-08T23:59:59-06:00';
  var CLAVE = 'vmsAvisoFraude2026';
  var PAGINA = 'prevencion-fraude-laboral.html';

  if (Date.now() > Date.parse(FIN)) return;
  if (/prevencion-fraude-laboral(\.html)?\/?$/i.test(w.location.pathname)) return;
  try { if (w.sessionStorage.getItem(CLAVE) === '1') return; } catch (e) {}

  var en = /^en\b/i.test(d.documentElement.getAttribute('lang') || '');
  var t = en ? {
    region: 'Integrity notice',
    etiqueta: 'Integrity notice',
    texto: 'VMS Energy never charges candidates or asks for deposits during hiring. Verify any job offer before sharing your information.',
    enlace: 'Learn more',
    cerrar: 'Close notice'
  } : {
    region: 'Aviso de integridad',
    etiqueta: 'Aviso de integridad',
    texto: 'VMS Energy no cobra por contratar ni solicita depósitos en sus procesos de selección. Verifique cualquier oferta de empleo antes de enviar sus datos.',
    enlace: 'Conocer más',
    cerrar: 'Cerrar aviso'
  };

  var css = '.vms-aviso{background:#0f3d6e;color:#e6eef8;font:400 .9rem/1.4 var(--font-body,system-ui,sans-serif);position:relative;z-index:50}' +
    '.vms-aviso__in{max-width:1200px;margin:0 auto;padding:9px 52px 9px 20px;display:flex;align-items:flex-start;gap:10px}' +
    '.vms-aviso svg{flex:0 0 18px;width:18px;height:18px;margin-top:1px}' +
    '.vms-aviso strong{color:#fff;font-weight:700}' +
    '.vms-aviso a{color:#fff;font-weight:700;text-decoration:underline;text-underline-offset:2px}' +
    '.vms-aviso a:hover,.vms-aviso a:focus-visible{color:#cfe4ff}' +
    '.vms-aviso button{position:absolute;top:50%;right:12px;transform:translateY(-50%);width:32px;height:32px;border:0;border-radius:999px;background:transparent;color:#fff;font-size:20px;line-height:1;cursor:pointer}' +
    '.vms-aviso button:hover,.vms-aviso button:focus-visible{background:rgba(255,255,255,.14)}' +
    '@media (max-width:700px){.vms-aviso{font-size:.84rem}.vms-aviso__in{padding:8px 46px 8px 14px}}';

  function montar() {
    if (d.querySelector('.vms-aviso')) return;
    var estilo = d.createElement('style');
    estilo.textContent = css;
    d.head.appendChild(estilo);

    var aviso = d.createElement('div');
    aviso.className = 'vms-aviso';
    aviso.setAttribute('role', 'region');
    aviso.setAttribute('aria-label', t.region);

    var dentro = d.createElement('div');
    dentro.className = 'vms-aviso__in';
    dentro.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22s8-4 8-12V5l-8-3-8 3v5c0 8 8 12 8 12z"/><path d="M9 12l2 2 4-4"/></svg>';

    var texto = d.createElement('span');
    var etiqueta = d.createElement('strong');
    etiqueta.textContent = t.etiqueta + ':';
    texto.appendChild(etiqueta);
    texto.appendChild(d.createTextNode(' ' + t.texto + ' '));
    var enlace = d.createElement('a');
    enlace.href = PAGINA;
    enlace.setAttribute('data-cta', 'aviso-fraude-laboral');
    enlace.textContent = t.enlace;
    texto.appendChild(enlace);
    dentro.appendChild(texto);

    var cerrar = d.createElement('button');
    cerrar.type = 'button';
    cerrar.setAttribute('aria-label', t.cerrar);
    cerrar.innerHTML = '<span aria-hidden="true">&times;</span>';
    cerrar.addEventListener('click', function () {
      aviso.remove();
      try { w.sessionStorage.setItem(CLAVE, '1'); } catch (e) {}
    });

    aviso.appendChild(dentro);
    aviso.appendChild(cerrar);

    var salto = d.querySelector('.skip-link');
    if (salto && salto.parentNode === d.body) {
      salto.insertAdjacentElement('afterend', aviso);
    } else {
      d.body.insertBefore(aviso, d.body.firstChild);
    }
  }

  if (d.readyState === 'loading') {
    d.addEventListener('DOMContentLoaded', montar);
  } else {
    montar();
  }
})(window, document);
