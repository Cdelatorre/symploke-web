/* Versión de móvil (probada el 1-12-2026 en las copias -movil; pasada a la web el 2-12-2026). Va con movil.css.
   (La flecha «Volver» de la cabecera se quitó el 5-12-2026.) */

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

/* 2026-12-02: en las terapias, «Tipos de…» en desplegable en el móvil; cada tipo se abre al tocar su nombre.
   Aquí solo se hacen pulsables; lo que se oculta lo decide el CSS (solo hasta 600 px). */
(function(){
  if(!window.matchMedia||!matchMedia('(max-width:600px)').matches) return;   // en el ordenador la lista sigue abierta
  document.querySelectorAll('.tipos-lista').forEach(function(ul){ ul.classList.add('plegada'); });   // el CSS solo pliega las listas marcadas
  document.querySelectorAll('.tipos-lista > li').forEach(function(li){
    var t=li.querySelector(':scope > strong'); if(!t||!li.querySelector('.tx')) return;
    t.setAttribute('role','button'); t.setAttribute('tabindex','0'); t.setAttribute('aria-expanded','false');
    function alternar(){ var ab=li.classList.toggle('abierto'); t.setAttribute('aria-expanded',ab?'true':'false'); }
    t.addEventListener('click',alternar);
    t.addEventListener('keydown',function(e){ if(e.key==='Enter'||e.key===' '){e.preventDefault();alternar();} });
  });
})();

/* 19 (2026-12-05): puntos debajo de cada carrusel; el activo (más largo y verde) es la tarjeta que se ve.
   Al tocar un punto, el carrusel va a esa tarjeta. Solo se ven hasta 600 px (CSS); si todo cabe, se esconden.
   Algunos carruseles se rellenan con script (blog, «Sigue leyendo», formatos): se vuelve a mirar al cargar la página. */
(function(){
  var SEL='#como .cols,#blog .cols,.bgrid,.gal2,.gal,#formatos,.pasos,.tres,.related .grid';
  function montar(c){
    var items=[].slice.call(c.children).filter(function(x){ return x.nodeType===1; });
    var p=c.nextElementSibling;
    if(!p||!p.classList.contains('puntos')){ p=document.createElement('div'); p.className='puntos'; p.setAttribute('aria-hidden','true'); c.parentNode.insertBefore(p,c.nextSibling); }
    if(p.children.length!==items.length){
      p.innerHTML='';
      items.forEach(function(it,i){
        var b=document.createElement('button'); b.type='button'; b.tabIndex=-1;
        b.addEventListener('click',function(){
          var pad=parseFloat(getComputedStyle(c).scrollPaddingLeft)||0;
          c.scrollTo({left:c.scrollLeft+it.getBoundingClientRect().left-c.getBoundingClientRect().left-pad,behavior:'smooth'});
        });
        p.appendChild(b);
      });
    }
    function marcar(){
      var bs=p.children; if(!bs.length) return;
      p.classList.toggle('sin-desliz',c.scrollWidth<=c.clientWidth+2||bs.length<2);
      var cl=c.getBoundingClientRect().left+(parseFloat(getComputedStyle(c).scrollPaddingLeft)||0), act=0, min=1e9;
      if(c.scrollLeft+c.clientWidth>=c.scrollWidth-4) act=bs.length-1;   // al final del todo, el último
      else items.forEach(function(it,i){ var d=Math.abs(it.getBoundingClientRect().left-cl); if(d<min){min=d;act=i;} });
      for(var i=0;i<bs.length;i++) bs[i].classList.toggle('activo',i===act);
    }
    if(!c.__puntos){
      c.__puntos=true; var r=0;
      c.addEventListener('scroll',function(){ if(!r) r=requestAnimationFrame(function(){ r=0; c.__marcar(); }); },{passive:true});
    }
    c.__marcar=marcar; marcar();
  }
  function todos(){ document.querySelectorAll(SEL).forEach(montar); }
  todos();
  window.addEventListener('load',todos);
  window.addEventListener('resize',function(){ document.querySelectorAll(SEL).forEach(function(c){ if(c.__marcar) c.__marcar(); }); });
})();

/* 13A (2026-12-01): barra fija abajo con «Pedir cita» y WhatsApp; aparece al bajar un poco.
   No sale en las páginas de contacto (ya tienen el formulario). Solo se ve hasta 600 px (CSS). */
(function(){
  if(/contacto(-grupos)?(\.html|\/)?$/.test(location.pathname)) return;   // contacto.html aquí, /contacto/ en la web final
  var b=document.createElement('div');
  b.className='barra-cita';
  b.innerHTML='<a class="bc-cita" href="contacto.html">Pedir cita <span aria-hidden="true">→</span></a>'+
    '<a class="bc-wa" href="https://wa.me/34696519162" target="_blank" rel="noopener"><svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path fill="#25D366" d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38a9.9 9.9 0 0 0 4.74 1.21h.01c5.46 0 9.91-4.45 9.91-9.91C21.96 6.45 17.5 2 12.04 2zm5.8 14.02c-.24.68-1.43 1.33-1.98 1.39-.5.06-1.14.09-1.84-.12-.42-.13-.97-.31-1.67-.61-2.94-1.27-4.86-4.23-5-4.43-.15-.2-1.2-1.6-1.2-3.05 0-1.45.76-2.17 1.03-2.46.27-.3.59-.37.79-.37h.57c.18 0 .43-.07.67.51.24.59.84 2.04.91 2.19.07.15.12.32.02.52-.1.2-.15.32-.29.49-.15.17-.31.38-.44.51-.15.15-.3.31-.13.6.17.3.77 1.27 1.65 2.06 1.13 1.01 2.09 1.32 2.38 1.47.3.15.47.12.64-.07.17-.2.74-.86.94-1.16.2-.3.39-.25.66-.15.27.1 1.72.81 2.01.96.3.15.49.22.57.34.07.12.07.71-.17 1.39z"/></svg>WhatsApp</a>';
  document.body.appendChild(b);
  document.body.classList.add('con-barra');
  var vis=false;
  function mirar(){ var v=(window.pageYOffset||document.documentElement.scrollTop)>380; if(v!==vis){vis=v;b.classList.toggle('ver',v);} }
  window.addEventListener('scroll',mirar,{passive:true}); mirar();
})();
