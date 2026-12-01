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
