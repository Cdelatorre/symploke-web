# -*- coding: utf-8 -*-
"""
Busca enlaces rotos en la web definitiva (no en las copias -movil ni en pruebas/).

    python herramientas/revisar-enlaces.py

Abre cada página en Chrome sin ventana (así también ve los enlaces que crean los scripts:
terapias, blog, artículos…) y comprueba que cada enlace interno, imagen, hoja de estilo,
script y fuente exista en la carpeta, y que los anclas (#algo) existan en su página.
Los enlaces externos solo se listan (no se visitan).
Escribe el informe en traslado/revision-enlaces.txt y lo resume en pantalla.
"""
import glob, html, io, json, os, re, subprocess, sys, urllib.parse
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROMES = [r'C:\Program Files\Google\Chrome\Application\chrome.exe',
           r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
           os.path.expandvars(r'%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe')]
CHROME = next((c for c in CHROMES if os.path.exists(c)), None)

# páginas definitivas (las que se subirán)
PAGINAS = sorted(p for p in glob.glob(os.path.join(RAIZ, '*.html'))
                 if not p.endswith('-movil.html') and not os.path.basename(p).startswith('google'))
# además, unas cuantas variantes que montan contenido distinto con ?a= / ?m=
EXTRA = []

RECOGER = r"""
<script>
addEventListener('load',function(){setTimeout(function(){
  var r={links:[],ids:[]};
  [].forEach.call(document.querySelectorAll('[href],[src],[srcset],[data-src]'),function(e){
    ['href','src','data-src'].forEach(function(a){var v=e.getAttribute(a);if(v)r.links.push([e.tagName,a,v,(e.textContent||'').trim().slice(0,40)])});
    var s=e.getAttribute('srcset');if(s)s.split(',').forEach(function(p){p=p.trim().split(' ')[0];if(p)r.links.push([e.tagName,'srcset',p,''])});
  });
  [].forEach.call(document.querySelectorAll('[style]'),function(e){(e.getAttribute('style').match(/url\(([^)]+)\)/g)||[]).forEach(function(u){r.links.push([e.tagName,'style',u.slice(4,-1).replace(/["']/g,''),''])})});
  [].forEach.call(document.querySelectorAll('[id],a[name]'),function(e){r.ids.push(e.id||e.getAttribute('name'))});
  var t=document.createElement('textarea');t.id='enlaces-out';t.textContent=JSON.stringify(r);document.body.appendChild(t);
},2500)});
</script>
"""


def abrir(pagina, query=''):
    """Copia temporal de la página con el recogedor inyectado, abierta en Chrome."""
    with io.open(pagina, encoding='utf-8') as f:
        src = f.read()
    tmp = pagina[:-5] + '.__revision__.html'
    with io.open(tmp, 'w', encoding='utf-8', newline='') as f:
        f.write(src.replace('</body>', RECOGER + '</body>', 1) if '</body>' in src else src + RECOGER)
    try:
        url = 'file:///' + tmp.replace('\\', '/') + query
        r = subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--allow-file-access-from-files',
                            '--virtual-time-budget=8000', '--dump-dom', url], capture_output=True, timeout=120)
    finally:
        os.remove(tmp)
    dom = r.stdout.decode('utf-8', 'replace')
    m = re.search(r'<textarea id="enlaces-out">(.*?)</textarea>', dom, re.S)
    return json.loads(html.unescape(m.group(1))) if m else None


def css_urls(ruta):
    with io.open(ruta, encoding='utf-8', errors='replace') as f:
        t = f.read()
    return [u.strip('\'" ') for u in re.findall(r'url\(([^)]+)\)', t)]


def main():
    if not CHROME:
        sys.exit('No encuentro Google Chrome.')
    ids_de = {}
    rotos, anclas, externos = [], [], {}
    vistos = 0
    # páginas de artículo: una por cada artículo del blog
    blog = io.open(os.path.join(RAIZ, 'maqueta', 'blog-data.js'), encoding='utf-8').read()
    for slug in sorted(set(re.findall(r"""["']?slug["']?\s*:\s*["']([^"']+)["']""", blog))):
        EXTRA.append(('articulo.html', '?a=' + slug))
    # sin index.html (solo redirige a test1.html) ni motivo.html (plantilla: las terapias se revisan una a una)
    trabajos = [(p, '') for p in PAGINAS if os.path.basename(p) not in ('index.html', 'motivo.html')] \
             + [(os.path.join(RAIZ, p), q) for p, q in EXTRA]
    # PRUEBA del propio revisor: una página con un enlace roto a propósito debe salir en el informe
    prueba = os.path.join(RAIZ, '__prueba-revisor__.html')
    with io.open(prueba, 'w', encoding='utf-8') as f:
        f.write('<!doctype html><html><body><a href="no-existe-esta-pagina.html">x</a><img src="img/no-existe.webp"></body></html>')
    trabajos.append((prueba, ''))
    for pagina, q in trabajos:
        nombre = os.path.basename(pagina) + q
        datos = abrir(pagina, q)
        if datos is None:
            rotos.append((nombre, '(no se pudo abrir la página)', ''))
            continue
        vistos += 1
        ids_de[os.path.basename(pagina) + q] = set(datos['ids'])
        for tag, attr, v, texto in datos['links']:
            v = v.strip()
            if not v or v.startswith(('mailto:', 'tel:', 'javascript:', 'data:', 'blob:', 'about:')):
                continue
            if re.match(r'https?://', v) or v.startswith('//'):
                dom = urllib.parse.urlparse(v if not v.startswith('//') else 'https:' + v).netloc
                if 'cdelatorre.github.io' in dom:
                    # enlace absoluto a la propia web de pruebas: se cambiará al dominio; se comprueba como interno
                    ruta = urllib.parse.urlparse(v).path.replace('/symploke-web/', '', 1)
                    v = ruta or 'index.html'
                else:
                    externos.setdefault(dom, set()).add(nombre)
                    continue
            if v.startswith('file:'):
                v = urllib.parse.unquote(urllib.parse.urlparse(v).path).lstrip('/')
                v = os.path.relpath(v.replace('/', os.sep), RAIZ) if os.path.isabs(v) else v
            base, _, frag = v.partition('#')
            base = base.split('?')[0]
            if base.startswith('/'):
                destino = os.path.join(RAIZ, base.lstrip('/'))
            else:
                destino = os.path.normpath(os.path.join(os.path.dirname(pagina), urllib.parse.unquote(base))) if base else pagina
            if base.endswith('/') or os.path.isdir(destino):
                destino = os.path.join(destino, 'index.html')
            if '.__revision__' in destino:
                destino = destino.replace('.__revision__', '')
            if not os.path.exists(destino):
                rotos.append((nombre, v, texto))
            elif frag and tag == 'A' and destino.endswith('.html'):
                anclas.append((nombre, os.path.relpath(destino, RAIZ), frag, v))
        print('.', end='', flush=True)
    print()
    os.remove(prueba)
    prueba_ok = sum(1 for r in rotos if r[0] == '__prueba-revisor__.html') == 2
    rotos = [r for r in rotos if r[0] != '__prueba-revisor__.html']
    # anclas: comprobar que el id exista en la página de destino (sin query)
    malas = []
    for origen, dest, frag, v in anclas:
        ids = ids_de.get(dest)
        if ids is not None and frag not in ids:
            malas.append((origen, v))
    # hojas de estilo: url(...) a fuentes e imágenes
    for css in glob.glob(os.path.join(RAIZ, '*.css')) + glob.glob(os.path.join(RAIZ, 'fuentes', '*.css')):
        for u in css_urls(css):
            if u.startswith(('data:', 'http', '#')):
                continue
            d = os.path.normpath(os.path.join(os.path.dirname(css), u.split('?')[0].split('#')[0]))
            if not os.path.exists(d):
                rotos.append((os.path.relpath(css, RAIZ), u, '(en la hoja de estilo)'))

    rotos = sorted(set(rotos))
    out = ['REVISIÓN DE ENLACES · %d páginas abiertas' % (vistos - 1),
           'Autocomprobación (enlace roto puesto a propósito): ' + ('detectado, el revisor funciona' if prueba_ok else '¡NO DETECTADO! revisar la herramienta'), '']
    out.append('== ENLACES O ARCHIVOS QUE NO EXISTEN: %d ==' % len(rotos))
    out += ['  %-38s → %s   %s' % r for r in rotos]
    out += ['', '== ANCLAS (#) QUE NO EXISTEN EN SU PÁGINA: %d ==' % len(set(malas))]
    out += ['  %-38s → %s' % m for m in sorted(set(malas))]
    out += ['', '== ENLACES EXTERNOS (no se visitan; solo para repasar) ==']
    for d in sorted(externos):
        out.append('  %-40s en %d páginas' % (d, len(externos[d])))
    informe = os.path.join(RAIZ, 'traslado', 'revision-enlaces.txt')
    with io.open(informe, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')
    print('\n'.join(out))


if __name__ == '__main__':
    main()
