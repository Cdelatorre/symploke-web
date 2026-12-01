/* PRUEBA (2026-12-01): flecha «Volver» en la cabecera, solo en el móvil (≤ 600 px, la oculta el CSS).
   Vuelve a la página anterior si se llegó desde esta web; si no (entrada directa desde Google), lleva a la portada.
   En la portada no aparece. La usan las páginas *-movil.html. */
(function(){
  var nav=document.querySelector('.nav'), brand=nav&&nav.querySelector('.brand');
  if(!brand) return;
  var portada=/(^|\/)(test1(-movil)?\.html|index\.html)?$/.test(location.pathname);
  if(portada) return;
  var a=document.createElement('a');
  a.className='atras';
  a.href=brand.getAttribute('href')||'test1.html';
  a.setAttribute('aria-label','Volver');
  a.innerHTML='<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>';
  a.addEventListener('click',function(e){
    var mismaWeb=document.referrer&&document.referrer.indexOf(location.origin)===0;
    if(mismaWeb&&history.length>1){e.preventDefault();history.back();}
  });
  nav.insertBefore(a,brand);
})();

/* Mantener la navegación dentro de la prueba: los enlaces que crean los scripts (tarjetas, etiquetas…)
   a X.html se cambian a X-movil.html al pulsarlos. */
(function(){
  var P=['adicciones','alimentacion','ansiedad','articulo','autoestima','aviso-legal','blog','contacto-grupos','contacto','depresion','duelo','grupos','infancia','insomnio','motivo','online','pareja','personalidad','presencial','privacidad','quienes-somos','sexual','tdah','terapia','test1'];
  document.addEventListener('click',function(e){
    var a=e.target.closest&&e.target.closest('a[href]'); if(!a) return;
    var h=a.getAttribute('href'), m=h.match(/^([a-z0-9-]+)\.html(.*)$/);
    if(m&&P.indexOf(m[1])>=0){ a.setAttribute('href',m[1]+'-movil.html'+m[2]); }
  },true);
})();

/* 3A (2026-12-01): en el móvil, «Dónde», «Contacto» y «La web» del pie se pliegan; se abren al tocar el título.
   Aquí solo se marcan y se hacen pulsables; lo que se oculta lo decide el CSS (solo hasta 600 px). */
(function(){
  document.querySelectorAll('.pie-grid > *').forEach(function(col){
    var t=col.querySelector(':scope > .pie-tit'); if(!t) return;
    col.classList.add('plegable');
    t.setAttribute('role','button'); t.setAttribute('tabindex','0'); t.setAttribute('aria-expanded','false');
    function alternar(){ var ab=col.classList.toggle('abierto'); t.setAttribute('aria-expanded',ab?'true':'false'); }
    t.addEventListener('click',alternar);
    t.addEventListener('keydown',function(e){ if(e.key==='Enter'||e.key===' '){e.preventDefault();alternar();} });
  });
})();

/* 13A (2026-12-01): barra fija abajo con «Pedir cita» y WhatsApp; aparece al bajar un poco.
   No sale en las páginas de contacto (ya tienen el formulario). Solo se ve hasta 600 px (CSS). */
(function(){
  if(/contacto(-grupos)?(-movil)?\.html$/.test(location.pathname)) return;
  var b=document.createElement('div');
  b.className='barra-cita';
  b.innerHTML='<a class="bc-cita" href="contacto-movil.html">Pedir cita <span aria-hidden="true">→</span></a>'+
    '<a class="bc-wa" href="https://wa.me/34696519162" target="_blank" rel="noopener"><svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path fill="#25D366" d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38a9.9 9.9 0 0 0 4.74 1.21h.01c5.46 0 9.91-4.45 9.91-9.91C21.96 6.45 17.5 2 12.04 2zm5.8 14.02c-.24.68-1.43 1.33-1.98 1.39-.5.06-1.14.09-1.84-.12-.42-.13-.97-.31-1.67-.61-2.94-1.27-4.86-4.23-5-4.43-.15-.2-1.2-1.6-1.2-3.05 0-1.45.76-2.17 1.03-2.46.27-.3.59-.37.79-.37h.57c.18 0 .43-.07.67.51.24.59.84 2.04.91 2.19.07.15.12.32.02.52-.1.2-.15.32-.29.49-.15.17-.31.38-.44.51-.15.15-.3.31-.13.6.17.3.77 1.27 1.65 2.06 1.13 1.01 2.09 1.32 2.38 1.47.3.15.47.12.64-.07.17-.2.74-.86.94-1.16.2-.3.39-.25.66-.15.27.1 1.72.81 2.01.96.3.15.49.22.57.34.07.12.07.71-.17 1.39z"/></svg>WhatsApp</a>';
  document.body.appendChild(b);
  document.body.classList.add('con-barra');
  var vis=false;
  function mirar(){ var v=(window.pageYOffset||document.documentElement.scrollTop)>380; if(v!==vis){vis=v;b.classList.toggle('ver',v);} }
  window.addEventListener('scroll',mirar,{passive:true}); mirar();
})();
