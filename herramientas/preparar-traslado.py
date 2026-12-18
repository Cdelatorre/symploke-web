# -*- coding: utf-8 -*-
"""
Prepara la web DEFINITIVA lista para subir a tupsicologoenmadrid.es (el día del traslado).

    python herramientas/preparar-traslado.py              (todo)
    python herramientas/preparar-traslado.py --rapido     (sin volver a ejecutar prerender.py ni jueves.py)

Resultado: la carpeta traslado/web-final/, que se sube TAL CUAL a la raíz del servidor
(junto a las carpetas del WordPress, que se quedan escondidas solo para el formulario).
Se puede ejecutar cuantas veces haga falta: borra web-final/ y la vuelve a hacer desde los
archivos de la web. No toca nada de la web salvo lo que ya hacen prerender.py y jueves.py.

Qué hace:
  1. Ejecuta herramientas/prerender.py (texto de las terapias para Google) y
     herramientas/jueves.py --traslado (los 455 textos del blog antiguo en sus direcciones de siempre).
  2. Copia solo lo que la web usa: páginas definitivas (NO las copias -movil ni pruebas/, herramientas/,
     traslado/, blog-antiguo/…), estilos, scripts, fuentes, imágenes y los dibujos de maqueta/img/.
  3. Cada página va en su dirección limpia: ansiedad.html → /ansiedad/, contacto.html → /contacto/…
     y test1.html pasa a ser la portada (/). Las direcciones se pueden cambiar en traslado/direcciones.csv.
     Todos los enlaces (también los que escriben los scripts) se cambian a las direcciones nuevas.
  4. Quita el «noindex» de las páginas de pruebas y cambia cdelatorre.github.io/symploke-web por el dominio
     (dirección oficial para Google, la de compartir en WhatsApp/redes y la imagen al compartir).
  5. Crea las páginas-nota de redirección desde traslado/redirecciones.csv (dirección antigua → nueva).
  6. Crea robots.txt, sitemap.xml y el «portero» index.php (portada nueva + formulario por el WordPress).
  7. Comprueba que ningún enlace de la carpeta final apunte a algo que no existe, y escribe
     traslado/web-final-LEEME.txt con el resumen y los pasos de subida.
"""
import csv, glob, html, io, os, re, shutil, subprocess, sys
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRAS = os.path.join(RAIZ, 'traslado')
OUT = os.path.join(TRAS, 'web-final')
DOMINIO = 'https://tupsicologoenmadrid.es'
PRUEBAS_URL = 'https://cdelatorre.github.io/symploke-web/'
RAPIDO = '--rapido' in sys.argv

# archivos y carpetas que usa la web (lo demás no se sube)
ARCHIVOS = ['comun.css', 'comun.js', 'motivo.css', 'motivo.js', 'movil.css', 'movil.js', 'favicon.svg', 'favicon.ico', 'apple-touch-icon.png']
CARPETAS = ['fuentes', 'vendor', 'img']
MAQUETA = ['ilustraciones.js', 'dibujar.js', 'motivos-data.js']   # blog-data.js fuera: blog nuevo aparcado (2026-12-14, etiqueta git con-blog)   # maqueta/img/*.webp se copian aparte
NO_PAGINAS = {'index.html', 'blog.html', 'articulo.html'}   # index.html de pruebas solo redirige a test1.html; blog y artículo aparcados (2026-12-14)
TAL_CUAL = {'google908865174344a771.html'}   # sello de Search Console: en la raíz, sin tocar


def leer(p):
    with io.open(p, encoding='utf-8') as f:
        return f.read()


def escribir(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with io.open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(t)


def direcciones():
    """página.html → dirección final. Por defecto /nombre/; test1 es la portada; se puede cambiar en direcciones.csv."""
    mapa = {}
    for p in sorted(glob.glob(os.path.join(RAIZ, '*.html'))):
        n = os.path.basename(p)
        if n.endswith('-movil.html') or n in NO_PAGINAS or n in TAL_CUAL:
            continue
        mapa[n] = '/' if n == 'test1.html' else ('/404.html' if n == '404.html' else '/' + n[:-5] + '/')
    csvp = os.path.join(TRAS, 'direcciones.csv')
    if os.path.exists(csvp):
        with io.open(csvp, encoding='utf-8-sig') as f:
            for fila in csv.DictReader(f, delimiter=';'):
                pag, dire = (fila.get('pagina') or '').strip(), (fila.get('direccion') or '').strip()
                if pag in mapa and dire:
                    mapa[pag] = '/' + dire.strip('/') + '/' if dire not in ('/', '/404.html') else dire
    else:
        with io.open(csvp, 'w', encoding='utf-8-sig', newline='') as f:
            f.write('pagina;direccion\n' + ''.join('%s;%s\n' % kv for kv in sorted(mapa.items())))
    return mapa


def cambiar_paginas(t, mapa):
    """Cambia cada «nombre.html» (con o sin ../ delante, o con el dominio delante) por su dirección final."""
    for pag, dire in mapa.items():
        nom = re.escape(pag)
        t = re.sub(r'(https://tupsicologoenmadrid\.es)/' + nom + r'(?=[#?"\'\s)<\\]|$)', lambda m: m.group(1) + dire, t)
        t = re.sub(r'(?<![\w./-])(?:\.\./)*' + nom + r'(?=[#?"\'\s)<\\]|$)', dire, t)
    return t


ATTR = re.compile(r'(\s(?:href|src|poster|action)=")([^"]*)(")')


def absolutas(t):
    """Rutas relativas de una página (comun.css, img/…) → desde la raíz (/comun.css), porque la página vive en una carpeta."""
    def fija(v):
        if not v or re.match(r'(/|#|[a-z][a-z0-9+.-]*:)', v, re.I):
            return v
        # dentro de código JavaScript (href="'+href+'"): NO tocar. El 15-12 se le puso una barra delante
        # y las tarjetas de /terapia/ salieron como //ansiedad/ (= https://ansiedad/). Arreglado el 18-12.
        if v[0] in '\'"+$' or '+' in v or '{' in v:
            return v
        return '/' + v[2:] if v.startswith('./') else '/' + v
    t = ATTR.sub(lambda m: m.group(1) + fija(m.group(2)) + m.group(3), t)
    t = re.sub(r'(\ssrcset=")([^"]*)(")', lambda m: m.group(1) + ', '.join(
        ' '.join([fija(x.strip().split(' ')[0])] + x.strip().split(' ')[1:]) for x in m.group(2).split(',')) + m.group(3), t)
    t = re.sub(r'url\((["\']?)(?!data:|https?:|/|#)([^)"\']+)\1\)', lambda m: 'url(%s/%s%s)' % (m.group(1), m.group(2), m.group(1)), t)
    return t


def quitar_noindex(t):
    return re.sub(r'<meta name="robots" content="noindex">(<!--[^>]*QUITAR esta línea[^>]*-->)?\n?', '', t)


def nota(antigua, nueva):
    url = DOMINIO + nueva
    return ('<!doctype html>\n<html lang="es"><head><meta charset="utf-8">\n'
            '<title>Esta página se ha movido · Symploké</title>\n'
            '<link rel="canonical" href="%s">\n<meta http-equiv="refresh" content="0; url=%s">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n</head>\n'
            '<body style="font-family:system-ui,sans-serif;padding:40px 20px">\n'
            '<!-- página-nota de redirección (herramientas/preparar-traslado.py): antes %s -->\n'
            '<p>Esta página se ha movido. <a href="%s">Ir a la página nueva</a>.</p>\n</body></html>\n') % (url, nueva, antigua, nueva)


PORTERO = r"""<?php
/*
 * «Portero» de tupsicologoenmadrid.es (lo genera herramientas/preparar-traslado.py).
 * SUSTITUYE al index.php del WordPress en la raíz. El WordPress se queda instalado, escondido,
 * solo para que funcione el formulario (Contact Form 7, que se usa por /wp-json/).
 *   · /wp-json/… o ?rest_route=…  → WordPress (formulario)
 *   · /  (la portada)              → index.html de la web nueva
 *   · cualquier otra dirección que no exista como archivo o carpeta → 404.html con código 404
 * ¡PROBARLO ANTES DEL DÍA DEL TRASLADO en una carpeta de prueba! Guardar el index.php original del WordPress.
 */
$ruta = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
if (strpos($ruta, '/wp-json/') === 0 || isset($_GET['rest_route'])) {
    define('WP_USE_THEMES', true);
    require __DIR__ . '/wp-blog-header.php';
    exit;
}
header('Content-Type: text/html; charset=utf-8');
if ($ruta === '/' || $ruta === '/index.php') {
    readfile(__DIR__ . '/index.html');
    exit;
}
http_response_code(404);
readfile(__DIR__ . '/404.html');
"""


def comprobar(out):
    """Todo href/src de la carpeta final que apunte a la propia web debe existir."""
    malos = []
    for p in glob.glob(os.path.join(out, '**', '*.html'), recursive=True) + glob.glob(os.path.join(out, '**', '*.js'), recursive=True):
        t = leer(p)
        es_js = p.endswith('.js')
        refs = re.findall(r"""(?:href|src)=["']([^"']+)["']""", t) if not es_js else \
            re.findall(r"""['"](/[a-z0-9][a-z0-9/_.-]*/?)(?:[#?][^'"]*)?['"]""", t)
        for v in refs:
            v = v.replace(DOMINIO, '')
            if re.match(r'([a-z][a-z0-9+.-]*:|#|//)', v, re.I) or '{' in v or '+' in v or '…' in v:
                continue
            base = html.unescape(v).split('#')[0].split('?')[0]
            if not base:
                continue
            d = os.path.join(out, base.lstrip('/')) if base.startswith('/') else os.path.normpath(os.path.join(os.path.dirname(p), base))
            if es_js and os.path.isdir(d):
                continue   # trozo de ruta que el script completa (p. ej. '/img/' + nombre)
            if base.endswith('/') or os.path.isdir(d):
                d = os.path.join(d, 'index.html')
            if not os.path.exists(d):
                malos.append((os.path.relpath(p, out), v))
    return sorted(set(malos))


def main():
    if not RAPIDO:
        print('· Texto de las terapias para Google (prerender.py)…')
        subprocess.run([sys.executable, os.path.join(RAIZ, 'herramientas', 'prerender.py')], check=True)
        print('· Blog antiguo en sus direcciones (jueves.py --traslado)…')
        subprocess.run([sys.executable, os.path.join(RAIZ, 'herramientas', 'jueves.py'), '--traslado'], check=True,
                       stdout=subprocess.DEVNULL)
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    mapa = direcciones()
    avisos = []

    # 1 · archivos comunes
    for a in ARCHIVOS:
        dst = os.path.join(OUT, a)
        if a.endswith(('.js', '.css')):
            t = cambiar_paginas(leer(os.path.join(RAIZ, a)).replace(PRUEBAS_URL, DOMINIO + '/'), mapa)
            escribir(dst, t.replace('"img/', '"/img/').replace("'img/", "'/img/"))
        else:
            shutil.copy2(os.path.join(RAIZ, a), dst)
    for c in CARPETAS:
        shutil.copytree(os.path.join(RAIZ, c), os.path.join(OUT, c))
    for m in MAQUETA:
        t = cambiar_paginas(leer(os.path.join(RAIZ, 'maqueta', m)).replace(PRUEBAS_URL, DOMINIO + '/'), mapa)
        escribir(os.path.join(OUT, 'maqueta', m), t.replace('"img/', '"/img/'))
    os.makedirs(os.path.join(OUT, 'maqueta', 'img'))
    for w in glob.glob(os.path.join(RAIZ, 'maqueta', 'img', '*.webp')):
        shutil.copy2(w, os.path.join(OUT, 'maqueta', 'img'))
    for n in TAL_CUAL:
        shutil.copy2(os.path.join(RAIZ, n), os.path.join(OUT, n))

    # 2 · páginas en su dirección limpia
    for pag, dire in sorted(mapa.items()):
        t = leer(os.path.join(RAIZ, pag))
        t = quitar_noindex(t).replace(PRUEBAS_URL, DOMINIO + '/')
        t = cambiar_paginas(t, mapa)
        t = absolutas(t)
        dst = os.path.join(OUT, dire.lstrip('/')) if dire.endswith('.html') else os.path.join(OUT, dire.strip('/'), 'index.html')
        escribir(dst, t)
        if 'noindex' in t:
            avisos.append('%s sigue teniendo «noindex»' % pag)
        if 'cdelatorre.github.io' in t:
            avisos.append('%s sigue nombrando cdelatorre.github.io' % pag)

    # 3 · blog antiguo (los 455 textos y su archivo) en sus direcciones de siempre
    jv = os.path.join(TRAS, 'jueves-servidor')
    textos = 0
    if os.path.isdir(jv):
        for p in glob.glob(os.path.join(jv, '**', '*'), recursive=True):
            if os.path.isdir(p):
                continue
            rel = os.path.relpath(p, jv)
            dst = os.path.join(OUT, rel)
            if os.path.exists(dst):
                avisos.append('El blog antiguo pisaría %s: NO se copia' % rel)
                continue
            if p.endswith('.html'):
                escribir(dst, cambiar_paginas(leer(p).replace(PRUEBAS_URL, DOMINIO + '/'), mapa))
                textos += 1
            else:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(p, dst)
    else:
        avisos.append('No está traslado/jueves-servidor/: ejecuta sin --rapido')

    # 4 · páginas-nota de redirección
    notas = 0
    csvr = os.path.join(TRAS, 'redirecciones.csv')
    if os.path.exists(csvr):
        with io.open(csvr, encoding='utf-8-sig') as f:
            for fila in csv.DictReader(f, delimiter=';'):
                ant, nue = (fila.get('antigua') or '').strip(), (fila.get('nueva') or '').strip()
                if not ant or not nue or ant == nue:
                    continue
                nue = mapa.get(nue, nue)
                dst = os.path.join(OUT, ant.strip('/'), 'index.html')
                if os.path.exists(dst):
                    avisos.append('Nota %s → %s: ya hay una página en esa dirección, NO se crea' % (ant, nue))
                    continue
                escribir(dst, nota(ant, nue))
                notas += 1
    else:
        avisos.append('No hay traslado/redirecciones.csv: no se crean páginas-nota')

    # 5 · portero, robots.txt y sitemap.xml
    escribir(os.path.join(OUT, 'index.php'), PORTERO)
    escribir(os.path.join(OUT, 'robots.txt'),
             'User-agent: *\nDisallow: /wp-admin/\nAllow: /wp-admin/admin-ajax.php\n\nSitemap: %s/sitemap.xml\n' % DOMINIO)
    urls = [d for p, d in sorted(mapa.items(), key=lambda kv: (kv[1] != '/', kv[1]))
            if d not in ('/404.html',) and p not in ('motivo.html', 'articulo.html')]
    for p in sorted(glob.glob(os.path.join(jv, '**', 'index.html'), recursive=True)):
        urls.append('/' + os.path.relpath(os.path.dirname(p), jv).replace(os.sep, '/') + '/')
    escribir(os.path.join(OUT, 'sitemap.xml'), '<?xml version="1.0" encoding="UTF-8"?>\n'
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
             + ''.join('  <url><loc>%s%s</loc></url>\n' % (DOMINIO, html.escape(u)) for u in urls) + '</urlset>\n')

    # 6 · comprobación final
    malos = comprobar(OUT)
    n_arch = sum(len(fs) for _, _, fs in os.walk(OUT))
    peso = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(OUT) for f in fs)
    lineas = ['WEB FINAL PARA EL TRASLADO · traslado/web-final/', '',
              '%d archivos, %.1f MB' % (n_arch, peso / 1e6),
              '%d páginas de la web, %d del blog antiguo, %d páginas-nota, %d direcciones en sitemap.xml' % (len(mapa), textos, notas, len(urls)),
              '', 'DIRECCIONES DE LAS PÁGINAS:'] + ['  %-26s → %s' % kv for kv in sorted(mapa.items(), key=lambda kv: kv[1])]
    lineas += ['', 'ENLACES ROTOS EN LA CARPETA FINAL: %d' % len(malos)] + ['  %s → %s' % m for m in malos]
    lineas += ['', 'AVISOS: %d' % len(avisos)] + ['  ' + a for a in avisos]
    lineas += ['', 'PASOS EL DÍA DEL TRASLADO (resumen):',
               '  1. Copia de seguridad del WordPress (UpdraftPlus) y guardar el index.php original del WordPress.',
               '  2. Subir todo web-final/ a la raíz del servidor (por carpetas; el servidor no descomprime .zip).',
               '  3. Sustituir el index.php de la raíz por el «portero» (web-final/index.php) — probado antes.',
               '  4. Comprobar portada, varias terapias, el formulario (un mensaje de prueba) y alguna dirección antigua.',
               '  5. Borrar /prueba-symploke/ y avisar en Search Console (enviar sitemap.xml).']
    escribir(os.path.join(TRAS, 'web-final-LEEME.txt'), '\n'.join(lineas) + '\n')
    print('\n'.join(lineas))


if __name__ == '__main__':
    main()
