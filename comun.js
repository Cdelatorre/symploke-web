/* Symploké · piezas comunes: scroll suave con Lenis, aparición de los elementos al hacer scroll
   y variante del acento en los dibujos de las tarjetas. Se carga al final del <body>, después de lenis.min.js. */
(function(){
'use strict';
var REDUCED=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
var NAV=72;   // alto de la cabecera ya compactada (más un margen), para que los enlaces internos no queden tapados

/* ---------- cabecera: se compacta en cuanto se empieza a bajar ---------- */
var root=document.documentElement, compact=false;
function navSize(){
  var y=window.pageYOffset||root.scrollTop||0;
  if(!compact&&y>24){compact=true;root.classList.add('scrolled');}
  else if(compact&&y<8){compact=false;root.classList.remove('scrolled');}   // dos umbrales para que no parpadee
}
window.addEventListener('scroll',navSize,{passive:true});
navSize();

/* ---------- modo noche: interruptor en la cabecera. Sin elección guardada sigue al tema del sistema;
   al pulsarlo se guarda en localStorage y una línea en el <head> de cada página la aplica antes de pintar ---------- */
var DARK=window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)');
function isDark(){var t=root.getAttribute('data-theme'); return t?t==='dark':!!(DARK&&DARK.matches);}
var nav=document.querySelector('.nav');
if(nav){
  var sw=document.createElement('button');
  sw.type='button'; sw.className='theme-sw'; sw.setAttribute('role','switch'); sw.setAttribute('aria-label','Modo noche');
  sw.innerHTML='<svg class="ico sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
    +'<svg class="ico moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11z"/></svg>'
    +'<span class="knob" aria-hidden="true"></span>';
  var syncSw=function(){sw.setAttribute('aria-checked',String(isDark()));};
  sw.addEventListener('click',function(){
    var t=isDark()?'light':'dark';
    root.setAttribute('data-theme',t); syncSw();
    try{localStorage.setItem('symploke-tema',t);}catch(e){}
  });
  if(DARK&&DARK.addEventListener)DARK.addEventListener('change',syncSw);   // cambia el tema del sistema y no hay elección guardada
  nav.appendChild(sw);   // en la esquina superior derecha, después de «Pedir primera cita»
  syncSw();

  /* menú desplegable en móvil y tablet (≤860 px): botón de tres rayas + panel con los enlaces de la página y el interruptor de noche (fable 3) */
  var links=nav.querySelector('.links');
  if(links){
    var mb=document.createElement('button');
    mb.type='button'; mb.className='menu-btn'; mb.setAttribute('aria-label','Menú'); mb.setAttribute('aria-expanded','false');
    mb.innerHTML='<svg class="rayas" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>'
      +'<svg class="x" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>';
    var panel=document.createElement('div');
    panel.className='menu-panel'; panel.id='menu-movil'; panel.setAttribute('data-lenis-prevent','');   // si el panel tiene que desplazarse (móvil en horizontal), que lo haga él y no la página
    mb.setAttribute('aria-controls','menu-movil');
    [].forEach.call(links.querySelectorAll('a'),function(a){
      var c=a.cloneNode(true); c.removeAttribute('data-spy'); c.classList.remove('on');
      c.insertAdjacentHTML('beforeend','<span class="fl" aria-hidden="true">→</span>');
      panel.appendChild(c);
    });
    var modo=document.createElement('div');
    modo.className='menu-modo'; modo.innerHTML='<span>Modo noche</span>';
    panel.appendChild(modo);
    nav.appendChild(mb); nav.appendChild(panel);
    var MQ=window.matchMedia('(max-width:920px)');   // 920 px, igual que el menú de comun.css (2026-11-16)
    var velo=document.createElement('div'); velo.className='menu-velo'; velo.setAttribute('aria-hidden','true'); document.body.appendChild(velo);   // 2026-12-05: capa oscura sobre el contenido con el menú abierto (al tocarla se cierra: lo hace el clic fuera de la cabecera)
    var abre=function(o){panel.classList.toggle('open',o); mb.setAttribute('aria-expanded',String(o)); document.documentElement.classList.toggle('menu-abierto',o);};
    var coloca=function(){   // el interruptor vive en el panel en móvil y tablet, y en la cabecera en ordenador
      if(MQ.matches){modo.appendChild(sw);} else {nav.insertBefore(sw,mb); abre(false);}
    };
    mb.addEventListener('click',function(){abre(!panel.classList.contains('open'));});
    panel.addEventListener('click',function(e){if(e.target.closest&&e.target.closest('a'))abre(false);});
    document.addEventListener('keydown',function(e){if(e.key==='Escape'&&panel.classList.contains('open')){abre(false);mb.focus();}});
    document.addEventListener('click',function(e){if(panel.classList.contains('open')&&!nav.contains(e.target))abre(false);});
    // la página en la que estás queda marcada en el panel (la página actual, o la sección visible en la portada)
    var marca=function(){
      var vivos=links.querySelectorAll('a'), ps=panel.querySelectorAll('a');
      [].forEach.call(vivos,function(a,i){if(ps[i])ps[i].classList.toggle('on',a.classList.contains('on'));});
    };
    window.addEventListener('scroll',marca,{passive:true}); marca();
    if(MQ.addEventListener)MQ.addEventListener('change',coloca); else if(MQ.addListener)MQ.addListener(coloca);
    coloca();
  }
}

/* ---------- menú: en la portada, el enlace de la sección que estás viendo queda marcado (.on);
   data-spy marca con otra sección un enlace que lleva a otra página («Terapias» con «¿Qué hacemos?») ---------- */
var spy=[].slice.call(document.querySelectorAll('.nav .links a[href^="#"],.nav .links a[data-spy]')).map(function(a){return {a:a,el:document.getElementById(a.getAttribute('data-spy')||a.getAttribute('href').slice(1))};}).filter(function(s){return s.el;});
function navSpy(){
  var line=NAV+80, cur=null;
  spy.forEach(function(s){var r=s.el.getBoundingClientRect(); if(r.top<=line&&r.bottom>line)cur=s;});
  spy.forEach(function(s){s.a.classList.toggle('on',s===cur);});
}
if(spy.length){window.addEventListener('scroll',navSpy,{passive:true});window.addEventListener('load',navSpy);navSpy();}

/* ---------- scroll suave ---------- */
var lenis=null;
if(!REDUCED&&window.Lenis){
  lenis=new Lenis({duration:1.35,easing:function(t){return Math.min(1,1.001-Math.pow(2,-10*t));},smoothWheel:true,wheelMultiplier:0.9});
  (function raf(time){lenis.raf(time);requestAnimationFrame(raf);})(performance.now());
  window.__lenis=lenis;
}
/* si el destino es una sección (p. ej. #como), se baja hasta su título, para que no asome lo de arriba (2026-11-11) */
function destino(el){return el.tagName==='SECTION'?(el.querySelector('h2')||el):el;}
if(location.hash){var h0=document.getElementById(decodeURIComponent(location.hash.slice(1)));
  if(h0&&h0.tagName==='SECTION')addEventListener('load',function(){setTimeout(function(){var t=destino(h0);
    if(lenis)lenis.scrollTo(t,{offset:-NAV-30,immediate:true});else{t.scrollIntoView();scrollBy(0,-NAV-30);}},60);});}
document.addEventListener('click',function(e){
  var a=e.target.closest&&e.target.closest('a[href*="#"]');
  if(!a||a.origin!==location.origin||a.pathname!==location.pathname)return;
  var id=decodeURIComponent(a.hash.slice(1)), el=id?document.getElementById(id):null;
  if(!el)return;
  el=destino(el);
  e.preventDefault();
  if(lenis)lenis.scrollTo(el,{offset:-NAV-30,duration:1.6});
  else el.scrollIntoView({behavior:REDUCED?'auto':'smooth'});
  history.replaceState(null,'',a.hash);
});

/* ---------- aparición al hacer scroll ---------- */
var SEL='main h1, main h2, main .eyebrow, main .lead, main .cta, main .where, .card, .qwin, .band, .bmore, .ct-form > *, .ct-art';
var els=[].slice.call(document.querySelectorAll(SEL));
if(!REDUCED&&'IntersectionObserver' in window){
  var io=new IntersectionObserver(function(entries){
    var batch=entries.filter(function(en){return en.isIntersecting;});
    batch.forEach(function(en,i){
      en.target.style.setProperty('--d',Math.min(i*0.09,0.45).toFixed(2)+'s');   // los que entran a la vez, uno detrás de otro
      en.target.classList.add('in'); io.unobserve(en.target);
    });
  },{rootMargin:'0px 0px -8% 0px',threshold:0.08});
  els.forEach(function(el){el.classList.add('rv');io.observe(el);});
  /* raya de «Pensarlo juntos»: se dibuja de arriba abajo, una vez, en cuanto asoma el párrafo */
  var rio=new IntersectionObserver(function(entries){
    entries.forEach(function(en){if(en.isIntersecting){en.target.classList.add('dibujada');rio.unobserve(en.target);}});
  },{threshold:0});
  [].slice.call(document.querySelectorAll('.beyond')).forEach(function(el){el.classList.add('raya');rio.observe(el);});
}

/* ---------- acento en los dibujos de las tarjetas ---------- */
/* 2026-11-11: fijado en «mancha» (la mancha de fondo se enciende al verde del logo); el usuario probó los selectores y los quitó */
document.documentElement.setAttribute('data-hover','mancha');
})();

/* ---------- logo de la cabecera: «se teje en el telar». En la portada (data-tejer-al-cargar) se teje al cargar;
   en todas las páginas vuelve a tejerse desde cero cada vez que se pasa el cursor por encima (2026-11-14) ---------- */
(function(){
'use strict';
if(window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches)return;
var svg=document.querySelector('.nav .brand svg'); if(!svg)return;
var FINAL=svg.innerHTML;   // el logo estático, para dejarlo exacto al terminar
var W=28, HALO=2.5, R=W/2+HALO+2, LOGO=[58,100,142];
var SPEED=1.6, T_END=4.0;   // 4 s de la propuesta, a 1,6× → unos 2,5 s
function cl(x){return Math.max(0,Math.min(1,x));}
function e(t){return t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2;}
function vp(x,a,b){return 'M'+x+','+a.toFixed(1)+'V'+b.toFixed(1);}
function hp(y,a,b){return 'M'+a.toFixed(1)+','+y+'H'+b.toFixed(1);}

function weave(t){
  var V=[],H=[],out='',i,j;
  for(i=0;i<3;i++){
    V.push(32+136*e(cl((t-0.1-0.28*i)/0.85)));    // urdimbre: cae de arriba abajo
    H.push(32+136*e(cl((t-1.15-0.35*i)/0.95)));   // trama: entra de izquierda a derecha
  }
  for(j=0;j<3;j++)if(V[j]>32.5)out+='<path d="'+vp(LOGO[j],32,V[j])+'" class="cv" stroke-width="'+W+'"/>';
  for(i=0;i<3;i++)if(H[i]>32.5)out+='<path d="'+hp(LOGO[i],32,H[i])+'" class="halo" stroke-width="'+(W+2*HALO)+'"/><path d="'+hp(LOGO[i],32,H[i])+'" class="ch" stroke-width="'+W+'"/>';
  for(i=0;i<3;i++)for(j=0;j<3;j++){
    if((i+j)%2!==0||V[j]<LOGO[i]||H[i]<LOGO[j]-W/2-HALO)continue;   // aquí la vertical pasa por encima
    var y=LOGO[i];
    out+='<path d="'+vp(LOGO[j],y-R,Math.min(V[j],y+R))+'" class="halo" stroke-width="'+(W+2*HALO)+'"/><path d="'+vp(LOGO[j],y-R-3,Math.min(V[j],y+R+3))+'" class="cv" stroke-width="'+W+'"/>';
  }
  var r=e(cl((t-2.95)/1.05)), k=1.08-0.08*r;
  svg.innerHTML='<g transform="rotate('+(45*r).toFixed(2)+' 100 100) translate(100 100) scale('+k.toFixed(3)+') translate(-100 -100)">'+out+'</g>';
}

var t0=0, tejiendo=false;
function tick(now){
  if(!t0)t0=now;
  var t=(now-t0)/1000*SPEED;
  if(t>=T_END){svg.innerHTML=FINAL;tejiendo=false;return;}
  weave(t);
  requestAnimationFrame(tick);
}
function tejer(){   // empieza el tejido siempre desde cero, también si ya se estaba tejiendo
  t0=0;
  weave(0);
  if(tejiendo)return;   // la animación en marcha sigue, pero vuelve a contar desde el principio
  tejiendo=true;
  requestAnimationFrame(tick);
}
var HT=/[#&]logo=([\d.]+)/.exec(location.hash);   // #logo=2 congela el logo en ese segundo de la animación (para revisar)
if(HT){ var ft=parseFloat(HT[1]); if(ft<T_END)weave(ft); return; }
var BRAND=svg.closest('.brand');
if(BRAND.hasAttribute('data-tejer-al-cargar'))tejer();
BRAND.addEventListener('mouseenter',tejer);   // al pasar el cursor por el logo, se vuelve a tejer (2026-11-14, petición del usuario)
})();
