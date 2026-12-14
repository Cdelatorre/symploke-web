# -*- coding: utf-8 -*-
"""Genera «El pensamiento de los jueves»: el archivo y los 455 textos (465 menos 10 de relleno) del blog antiguo, como páginas estáticas.

Decidido con Daniel (2026-11-30): los textos se vuelcan TAL CUAL, sin fotos, sin etiquetas ni temas,
cada uno en su MISMA dirección antigua (/titulo/categoria/), y un archivo en una sola página,
agrupado por años con un menú para saltar de año (opción B). Cambio del mismo día: de 2014 en adelante,
6 textos por año con «Cargar más» y un botón «Ver todos».

Origen:  blog-antiguo/articulos/*.html  (copia del WordPress; carpeta fuera de git)
Plantilla: privacidad.html  (se copian de ahí la cabecera, el pie y los estilos comunes)

Uso:
  python herramientas/jueves.py             -> versión de pruebas para GitHub Pages:
        todo dentro de el-pensamiento-de-los-jueves/ (archivo en index.html y cada texto en su
        subcarpeta /titulo/categoria/), con noindex.
  python herramientas/jueves.py --traslado  -> versión para tupsicologoenmadrid.es, en la carpeta
        traslado/jueves-servidor/: el archivo en el-pensamiento-de-los-jueves/ y cada texto en
        /titulo/categoria/ desde la raíz, sin noindex y con canonical al dominio. Se sube tal cual a la raíz.

Limpieza del HTML (solo presentación, el texto no se toca): se quitan estilos, colores, tamaños,
<span>/<div> de WordPress, enlaces vacíos (href="#") y párrafos vacíos; el título repetido al
principio del texto se quita porque ya va como título de la página.
"""
import html, os, re, shutil, sys
from html.parser import HTMLParser

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGEN = os.path.join(RAIZ, 'blog-antiguo', 'articulos')
PLANTILLA = os.path.join(RAIZ, 'privacidad.html')
DOMINIO = 'https://tupsicologoenmadrid.es'
ARCHIVO = 'el-pensamiento-de-los-jueves'   # carpeta (y dirección) del archivo

TRASLADO = '--traslado' in sys.argv
SALIDA = os.path.join(RAIZ, 'traslado', 'jueves-servidor') if TRASLADO else os.path.join(RAIZ, ARCHIVO)

MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
         'septiembre', 'octubre', 'noviembre', 'diciembre']
MESES_C = ['ene.', 'feb.', 'mar.', 'abr.', 'may.', 'jun.', 'jul.', 'ago.', 'sept.', 'oct.', 'nov.', 'dic.']


# ---------------------------------------------------------------- limpieza del HTML de WordPress
PERMITIDAS = {'p', 'br', 'em', 'strong', 'u', 'h3', 'blockquote', 'ul', 'ol', 'li', 'a'}
CAMBIO = {'i': 'em', 'b': 'strong', 'h2': 'h3', 'h4': 'h3', 'h5': 'h3', 'h6': 'h3'}
VACIAS = {'br'}


class Limpia(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.out = []
        self.pila = []        # etiquetas abiertas que sí se escriben (o None si se omitió)
        self.en_h1 = 0

    def handle_starttag(self, tag, attrs):
        tag = CAMBIO.get(tag, tag)
        if tag == 'h1':
            self.en_h1 += 1
            self.pila.append(None)
            return
        if tag not in PERMITIDAS:
            if tag not in VACIAS:
                self.pila.append(None)
            return
        if tag == 'a':
            href = dict(attrs).get('href') or ''
            if not href.startswith(('http://', 'https://')):
                self.pila.append(None)
                return
            self.out.append('<a href="%s" target="_blank" rel="noopener">' % html.escape(href, quote=True))
            self.pila.append('a')
            return
        if tag in VACIAS:
            self.out.append('<br>')
            return
        self.out.append('<%s>' % tag)
        self.pila.append(tag)

    def handle_startendtag(self, tag, attrs):
        if CAMBIO.get(tag, tag) == 'br':
            self.out.append('<br>')

    def handle_endtag(self, tag):
        tag = CAMBIO.get(tag, tag)
        if tag in VACIAS or not self.pila:
            return
        t = self.pila.pop()
        if tag == 'h1' and t is None and self.en_h1:
            self.en_h1 -= 1
        if t:
            self.out.append('</%s>' % t)

    def handle_data(self, d):
        if not self.en_h1:
            self.out.append(d)

    def handle_entityref(self, n):
        if not self.en_h1:
            self.out.append('&%s;' % n)

    def handle_charref(self, n):
        if not self.en_h1:
            self.out.append('&#%s;' % n)

    def handle_comment(self, d):
        pass


def texto_plano(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).strip()


def normal(s):
    return re.sub(r'[^\w]+', '', s.casefold())


def limpiar(cuerpo, titulo):
    p = Limpia()
    p.feed(cuerpo)
    p.close()
    h = ''.join(p.out)
    # marcas vacías y párrafos vacíos
    vacio = r'(?:\s|&nbsp;|&#160;|<br>)*'
    for _ in range(4):
        h = re.sub(r'<(em|strong|u)>' + vacio + r'</\1>', ' ', h)
        h = re.sub(r'<(p|h3|li|blockquote)>' + vacio + r'</\1>', '', h)
    h = re.sub(r'(<p>)(?:\s|&nbsp;|<br>)+', r'\1', h)
    h = re.sub(r'(?:\s|&nbsp;|<br>)+(</p>)', r'\1', h)
    # texto suelto fuera de párrafos (WordPress a veces lo deja así): se envuelve en <p>
    trozos = re.split(r'(<(?:p|h3|blockquote|ul|ol)>.*?</(?:p|h3|blockquote|ul|ol)>)', h, flags=re.S)
    res = []
    for t in trozos:
        if re.match(r'<(?:p|h3|blockquote|ul|ol)>', t):
            res.append(t)
        else:
            for par in re.split(r'(?:\s*<br>\s*){2,}|\n\s*\n', t):
                if texto_plano(par):
                    res.append('<p>%s</p>' % par.strip())
    # el título repetido como primer bloque
    if res and normal(texto_plano(res[0])) == normal(titulo):
        res = res[1:]
    return '\n'.join(res)


# ---------------------------------------------------------------- lectura de los textos
# Artículos de relleno de la plantilla del WordPress (en inglés, sin contenido): NO se publican
# (decidido 2026-11-30, igual que las demás páginas de ejemplo: desaparecen). Quedan 455 textos.
EXCLUIR = {
    '2016-01-06_opinion-mobile-camera-apps-have-reached-saturation-point-10.html',
    '2016-05-12_advice-for-stirring-your-online-community-and-fostering-engagement.html',
    '2016-05-12_doing-more-with-less-living-a-life-downsized.html',
    '2016-05-12_bathing-in-a-pool-for-30-minutes-increases-wetness.html',
    '2016-05-12_exploring-new-yorks-most-popular-coffee-shops.html',
    '2016-05-17_opinion-mobile-camera-apps-have-reached-saturation-point.html',
    '2016-06-06_audio-single.html',
    '2016-06-06_image-header-single.html',
    '2016-06-06_classic-single.html',
    '2016-06-06_video-single.html',
}


def leer():
    textos = []
    for nombre in sorted(os.listdir(ORIGEN)):
        if not nombre.endswith('.html') or nombre in EXCLUIR:
            continue
        t = open(os.path.join(ORIGEN, nombre), encoding='utf-8').read()
        url = re.search(r'Dirección original: (\S+)', t).group(1)
        pub = re.search(r'Publicado: (\S+)', t).group(1)
        titulo = html.unescape(re.search(r'<h1>(.*?)</h1>', t, re.S).group(1)).strip()
        titulo = re.sub(r'\s+', ' ', texto_plano(titulo))
        cuerpo = t.split('<body>', 1)[1].rsplit('</body>', 1)[0]
        ruta = url.replace(DOMINIO, '').strip('/')          # «el-tiempo/sin-categoria»
        textos.append({'url': url, 'ruta': ruta, 'pub': pub, 'titulo': titulo,
                       'cuerpo': limpiar(cuerpo, titulo)})
    textos.sort(key=lambda x: x['pub'], reverse=True)     # de los más recientes a los más antiguos
    return textos


def adelanto(cuerpo, n=140):
    """Las primeras palabras del texto, cortadas en una palabra entera."""
    s = texto_plano(cuerpo)
    if len(s) <= n:
        return s
    return s[:n].rsplit(' ', 1)[0].rstrip(' ,;:.–-') + '…'


def fecha_larga(pub):
    a, m, d = pub[:10].split('-')
    return '%d de %s de %s' % (int(d), MESES[int(m) - 1], a)


def fecha_corta(pub):
    a, m, d = pub[:10].split('-')
    return '%d %s' % (int(d), MESES_C[int(m) - 1])


# ---------------------------------------------------------------- plantilla común (de privacidad.html)
PL = open(PLANTILLA, encoding='utf-8').read()
CSS_BASE = PL.split('<style>', 1)[1].split('/* política de privacidad', 1)[0]
CSS_MOVIL = re.search(r'@media \(max-width:860px\)\{.*?\n\}', PL, re.S).group(0)
CABECERA = re.search(r'<header class="nav">.*?</header>', PL, re.S).group(0)
PIE = re.search(r'<footer class="pie">.*?</footer>', PL, re.S).group(0)


def con_prefijo(fragmento, pre):
    """Antepone pre a las direcciones relativas (href/src) y, en el traslado, test1.html pasa a ser la portada."""
    def f(m):
        attr, v = m.group(1), m.group(2)
        if re.match(r'(https?:|mailto:|tel:|#|data:)', v):
            return m.group(0)
        if TRASLADO and v.startswith('test1.html'):
            v = v.replace('test1.html', '', 1) or ''
            v = v if v else './'
            if v == './':
                return '%s="%s"' % (attr, pre or './')
        return '%s="%s%s"' % (attr, pre, v)
    return re.sub(r'\b(href|src)="([^"]*)"', f, fragmento)


CSS_PROPIO = r'''
/* «El pensamiento de los jueves» (herramientas/jueves.py, 2026-11-30): archivo por años y textos del blog antiguo */
.pj{max-width:760px;margin:0 auto;padding:clamp(40px,7vw,88px) clamp(20px,4.5vw,64px) clamp(64px,8vw,100px)}
.pj .k{display:inline-block;margin:0 0 14px;font-size:13px;font-weight:600;letter-spacing:.6px;text-transform:uppercase;color:var(--brandink);text-decoration:none}
.pj a.k:hover{text-decoration:underline;text-underline-offset:4px}
.pj h1{font-size:clamp(38px,3.6vw,52px);line-height:1;letter-spacing:-.5px;margin:0 0 14px}
.pj .meta{margin:0 0 32px;color:var(--ink2);font-size:15px}
/* archivo */
.anios{position:sticky;top:96px;z-index:5;display:flex;flex-wrap:wrap;gap:8px;margin:0 0 8px;padding:12px 0;background:var(--bg)}
.anios a{font-size:14px;font-weight:600;color:var(--brandink);text-decoration:none;border:1.5px solid var(--line);border-radius:999px;padding:7px 13px}
.anios a:hover{border-color:var(--brand);background:var(--soft)}
.anios button{font:600 14px/1 'DM Sans',sans-serif;color:var(--btntext);background:var(--btnbg,var(--brand));border:1.5px solid var(--brand);border-radius:999px;padding:8px 14px;cursor:pointer}
.anios button[aria-pressed="true"]{background:transparent;color:var(--brandink)}
.lista li.oc{display:none}
.mas{display:block;margin:14px 0 0;font:600 15px/1 'DM Sans',sans-serif;color:var(--brandink);background:transparent;border:2px solid var(--brand);border-radius:999px;padding:11px 20px;cursor:pointer}
.mas:hover{background:var(--soft)}
.anio h2{font-size:clamp(28px,2.6vw,36px);margin:36px 0 6px;display:flex;align-items:baseline;gap:12px}
.anio h2 small{font:500 14px/1 'DM Sans',sans-serif;color:var(--ink2)}
.lista{list-style:none;margin:0;padding:0}
.lista li{display:grid;grid-template-columns:5.2em 1fr;gap:14px;padding:14px 0;border-bottom:1px solid var(--line);font-size:17px;line-height:1.35}
.lista time{color:var(--ink2);font-size:14px;padding-top:2px;white-space:nowrap}
.lista a{color:var(--ink);text-decoration:none}
.lista a:hover{color:var(--brandink);text-decoration:underline;text-underline-offset:3px}
.lista .ade{margin:4px 0 0;font-size:15px;line-height:1.45;color:var(--ink2)}   /* adelanto: las primeras palabras del texto (decidido 2026-12-01) */
.volver{display:inline-block;margin-top:40px;font-weight:600;color:var(--brandink)}
/* texto */
.texto{font-size:clamp(17px,1.25vw,19px);line-height:1.65;color:var(--ink)}
.texto p{margin:0 0 1em}
.texto h3{font-size:clamp(22px,2vw,27px);margin:1.4em 0 .5em}
.texto blockquote{margin:1.2em 0;padding:0 0 0 18px;border-left:3px solid var(--hero,#5FE3A8);color:var(--ink2)}
.texto ul,.texto ol{margin:0 0 1em;padding-left:1.3em}
.texto a{color:var(--brandink)}
.sigue{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:48px 0 0;padding:24px 0 0;border-top:1px solid var(--line)}
.sigue a{display:block;text-decoration:none;color:var(--ink);font-size:16px;line-height:1.35}
.sigue a span{display:block;font-size:13px;font-weight:600;letter-spacing:.4px;text-transform:uppercase;color:var(--brandink);margin-bottom:4px}
.sigue a:hover strong{text-decoration:underline;text-underline-offset:3px}
.sigue strong{font-weight:500}
.sigue .sig{text-align:right;grid-column:2}
html.scrolled .anios{top:64px;transition:top .35s ease}   /* pegada a la cabecera cuando se encoge al bajar */
.anio{scroll-margin-top:150px}
@media (max-width:860px){ .anios{top:76px} html.scrolled .anios{top:58px} .anio{scroll-margin-top:130px} }
@media (max-width:560px){ .sigue{grid-template-columns:1fr} .sigue .sig{grid-column:1;text-align:left} .lista li{grid-template-columns:4.6em 1fr;font-size:16px} }
'''


def pagina(pre, titulo, descripcion, canonical, cuerpo):
    robots = ('' if TRASLADO else
              '<meta name="robots" content="noindex"><!-- versión de pruebas (GitHub Pages): '
              'la versión del traslado se genera con herramientas/jueves.py --traslado -->\n')
    canon = '<link rel="canonical" href="%s">\n' % canonical if TRASLADO else ''
    return ('<!doctype html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n'
            + con_prefijo('<link rel="icon" href="favicon.svg" type="image/svg+xml">\n'
                          '<link rel="icon" href="favicon.ico" sizes="any">\n'
                          '<link rel="apple-touch-icon" href="apple-touch-icon.png">\n', pre)
            + '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + robots
            + '<title>%s</title>\n' % html.escape(titulo)
            + '<meta name="description" content="%s">\n' % html.escape(descripcion, quote=True)
            + canon
            + con_prefijo('<link rel="stylesheet" href="fuentes/fuentes.css">\n<link rel="stylesheet" href="comun.css">\n', pre)
            + "<script>try{var t=localStorage.getItem('symploke-tema');if(t)document.documentElement.setAttribute('data-theme',t)}catch(e){}</script>\n"
            + '<style>' + CSS_BASE + CSS_PROPIO + CSS_MOVIL + '\n</style>\n</head>\n<body>\n'
            + con_prefijo(CABECERA, pre) + '\n\n' + cuerpo + '\n'
            + con_prefijo(PIE, pre) + '\n'
            + '<script>/* año final automático en el pie; la web tupsicologoenmadrid.es es de 2013 */'
              'document.querySelectorAll("[data-anio]").forEach(function(e){e.textContent=new Date().getFullYear()})</script>\n\n'
            + con_prefijo('<script src="vendor/lenis.min.js"></script>\n<script src="comun.js"></script>\n', pre)
            + '</body>\n</html>\n')


POR_ANIO = 6   # textos que se ven de cada año antes de pulsar «Cargar más» (y cuántos más carga cada vez)

# Sin JavaScript se ven todos (y Google los ve todos): el recorte lo hace el script.
JS_ARCHIVO = """<script>
(function(){
  var N=%d, secs=[].slice.call(document.querySelectorAll('.anio')), todos=document.getElementById('todos');
  function poner(sec,n){
    var li=sec.querySelectorAll('.lista li'), b=sec.querySelector('.mas');
    for(var i=0;i<li.length;i++) li[i].classList.toggle('oc', i>=n);
    sec.dataset.n=n;
    if(b) b.hidden = n>=li.length;
  }
  secs.forEach(function(sec){
    poner(sec,N);
    var b=sec.querySelector('.mas');
    if(b) b.addEventListener('click',function(){poner(sec,+sec.dataset.n+N);});
  });
  todos.addEventListener('click',function(){
    var ver=todos.getAttribute('aria-pressed')!=='true';
    secs.forEach(function(sec){poner(sec, ver?1e4:N);});
    todos.setAttribute('aria-pressed', ver?'true':'false');
    todos.textContent = ver?'Ver menos':'Ver todos';
  });
})();
</script>""" % POR_ANIO


# ---------------------------------------------------------------- generar
def main():
    textos = leer()
    if os.path.isdir(SALIDA):
        shutil.rmtree(SALIDA)
    os.makedirs(SALIDA)

    # dónde va cada cosa, relativo a SALIDA, y el prefijo para volver a la raíz de la web
    if TRASLADO:
        dir_archivo = ARCHIVO                          # /el-pensamiento-de-los-jueves/
        pre_archivo = '../'
        dir_texto = lambda r: r                         # /titulo/categoria/
        pre_texto = '../../'
    else:
        dir_archivo = ''                               # el-pensamiento-de-los-jueves/index.html
        pre_archivo = '../'
        dir_texto = lambda r: r                         # el-pensamiento-de-los-jueves/titulo/categoria/
        pre_texto = '../../../'
    # del texto al archivo
    a_archivo = '../../' + (ARCHIVO + '/' if TRASLADO else '')
    # del archivo a un texto
    a_texto = (lambda r: '../' + r + '/') if TRASLADO else (lambda r: r + '/')

    anios = []
    for t in reversed(textos):          # el archivo va de 2014 en adelante (decidido 2026-11-30)
        a = t['pub'][:4]
        if not anios or anios[-1][0] != a:
            anios.append((a, []))
        anios[-1][1].append(t)
    primero, ultimo = textos[-1]['pub'][:4], textos[0]['pub'][:4]
    primero, ultimo = min(primero, ultimo), max(primero, ultimo)

    # --- archivo
    c = ['<main class="pj">',
         '  <h1>El pensamiento de los jueves</h1>',
         '  <p class="meta">%d textos · %s–%s</p>' % (len(textos), primero, ultimo),
         '  <nav class="anios" aria-label="Ir a un año">%s<button type="button" id="todos" aria-pressed="false">Ver todos</button></nav>' % ''.join(
             '<a href="#a%s">%s</a>' % (a, a) for a, _ in anios)]
    for a, lista in anios:
        c.append('  <section class="anio" id="a%s" aria-labelledby="h%s"><h2 id="h%s">%s <small>%d %s</small></h2><ul class="lista">' % (
            a, a, a, a, len(lista), 'texto' if len(lista) == 1 else 'textos'))
        for t in lista:
            c.append('    <li><time datetime="%s">%s</time><div><a href="%s">%s</a><p class="ade">%s</p></div></li>' % (
                t['pub'][:10], fecha_corta(t['pub']), a_texto(t['ruta']), html.escape(t['titulo']),
                html.escape(adelanto(t['cuerpo']))))
        c.append('  </ul>%s</section>' % ('<button type="button" class="mas">Cargar más</button>' if len(lista) > POR_ANIO else ''))
    c.append('  <a class="volver" href="%stest1.html">← Volver al inicio</a>' % pre_archivo)   # 2026-12-14: blog nuevo aparcado (etiqueta git con-blog)
    c.append(JS_ARCHIVO)
    c.append('</main>')
    destino = os.path.join(SALIDA, dir_archivo)
    os.makedirs(destino, exist_ok=True)
    open(os.path.join(destino, 'index.html'), 'w', encoding='utf-8', newline='\n').write(pagina(
        pre_archivo, 'El pensamiento de los jueves · Symploké',
        'Archivo del blog «El pensamiento de los jueves» (%s–%s): %d textos ordenados por fecha.' % (primero, ultimo, len(textos)),
        '%s/%s/' % (DOMINIO, ARCHIVO), '\n'.join(c)))

    # --- textos
    for i, t in enumerate(textos):
        nuevo = textos[i - 1] if i > 0 else None              # más reciente
        viejo = textos[i + 1] if i + 1 < len(textos) else None  # más antiguo
        sig = ['<nav class="sigue" aria-label="Más textos">']
        if viejo:
            sig.append('<a href="../../%s/"><span>← Anterior</span><strong>%s</strong></a>' % (viejo['ruta'], html.escape(viejo['titulo'])))
        if nuevo:
            sig.append('<a class="sig" href="../../%s/"><span>Siguiente →</span><strong>%s</strong></a>' % (nuevo['ruta'], html.escape(nuevo['titulo'])))
        sig.append('</nav>')
        cuerpo = ('<main class="pj">\n'
                  '  <a class="k" href="%s">El pensamiento de los jueves</a>\n'
                  '  <h1>%s</h1>\n'
                  '  <p class="meta"><time datetime="%s">%s</time></p>\n'
                  '  <div class="texto">\n%s\n  </div>\n  %s\n'
                  '  <a class="volver" href="%s">Ver todos los textos</a>\n</main>') % (
            a_archivo, html.escape(t['titulo']), t['pub'][:10], fecha_larga(t['pub']),
            t['cuerpo'], ''.join(sig), a_archivo)
        desc = texto_plano(t['cuerpo'])
        desc = (desc[:155].rsplit(' ', 1)[0] + '…') if len(desc) > 158 else desc
        destino = os.path.join(SALIDA, dir_texto(t['ruta']))
        os.makedirs(destino, exist_ok=True)
        open(os.path.join(destino, 'index.html'), 'w', encoding='utf-8', newline='\n').write(pagina(
            pre_texto, '%s · El pensamiento de los jueves' % t['titulo'], desc, t['url'], cuerpo))

    print('%d textos (%s–%s) generados en %s' % (len(textos), primero, ultimo, os.path.relpath(SALIDA, RAIZ)))


if __name__ == '__main__':
    main()
