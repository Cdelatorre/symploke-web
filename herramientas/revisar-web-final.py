# -*- coding: utf-8 -*-
"""
Revisa la web FINAL (traslado/web-final) tal como quedará en el servidor, ANTES de subirla.

    python herramientas/revisar-web-final.py

Por qué existe (2026-12-18): el 15-12 se subió la web y las tarjetas de terapias de /terapia/ llevaban a
«https://ansiedad/» en vez de a /ansiedad/. preparar-traslado.py había metido una barra dentro del
código JavaScript que crea las tarjetas, y ningún revisor lo vio: revisar-enlaces.py abre las páginas
de trabajo (no la web final) y la comprobación de preparar-traslado.py solo lee el HTML escrito.

Qué hace:
  1. Sirve web-final en http://127.0.0.1 igual que el servidor real con el portero
     (carpeta → su index.html, lo que no existe → 404.html con código 404).
  2. Abre en Chrome sin ventana cada página que no sea una página-nota ni del blog antiguo
     (y cada terapia de motivo/?m=…), espera a que los scripts monten todo y recoge CADA enlace
     ya resuelto por el navegador (la dirección completa, como cuando se pincha).
  3. Errores: enlaces internos a archivos que no existen, enlaces que salen a «sitios» sin punto
     (https://ansiedad/), a la web de pruebas (github.io) o a 127.0.0.1, anclas (#) que no existen,
     errores de JavaScript, y páginas que no se pudieron abrir.
  4. Todas las demás páginas (notas y blog antiguo, ≈700) se revisan leyendo su HTML: cada href/src
     resuelto desde su propia dirección tiene que existir; cada nota tiene que llevar a una página que exista.
  5. Autocomprobación: una página trampa con un enlace roto y uno a //ansiedad/ creado por script;
     si el revisor no detecta los dos, avisa de que la herramienta falla.

Escribe el informe en traslado/revision-web-final.txt. Tiene que acabar en «TODO BIEN» antes de subir.
"""
import glob, html, http.server, io, json, os, re, socketserver, subprocess, sys, threading, urllib.parse
from concurrent.futures import ThreadPoolExecutor
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(RAIZ, 'traslado', 'web-final')
DOMINIO = 'tupsicologoenmadrid.es'
TRAMPA = '__trampa-revisor__'
CHROMES = [r'C:\Program Files\Google\Chrome\Application\chrome.exe',
           r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
           os.path.expandvars(r'%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe')]
CHROME = next((c for c in CHROMES if os.path.exists(c)), None)

ERRORES_JS = "<script>window.__err=[];addEventListener('error',function(e){__err.push((e.message||'recurso que no carga')+' '+((e.target&&(e.target.src||(e.target.href&&(e.target.href.baseVal||e.target.href))))||e.filename||''))},true);</script>"
RECOGER = r"""<script>
addEventListener('load',function(){setTimeout(function(){
  var r={links:[],ids:[],err:window.__err||[],final:location.pathname};
  function abs(v){try{return new URL(v,location.href).href}catch(e){return 'MAL:'+v}}
  [].forEach.call(document.querySelectorAll('[href],[src],[srcset]'),function(e){
    ['href','src'].forEach(function(a){var v=e.getAttribute(a);if(v)r.links.push([e.tagName,a,v,abs(v),(e.textContent||'').trim().slice(0,40)])});
    var s=e.getAttribute('srcset');if(s)s.split(',').forEach(function(p){p=p.trim().split(' ')[0];if(p)r.links.push([e.tagName,'srcset',p,abs(p),''])});
  });
  [].forEach.call(document.querySelectorAll('[id],a[name]'),function(e){r.ids.push(e.id||e.getAttribute('name'))});
  var t=document.createElement('textarea');t.id='revision-out';t.textContent=JSON.stringify(r);document.body.appendChild(t);
},3000)});
</script>"""


def leer(p):
    with io.open(p, encoding='utf-8', errors='replace') as f:
        return f.read()


def destino_local(ruta):
    """Ruta de la web (/ansiedad/) → archivo de web-final, como lo serviría el servidor con el portero."""
    ruta = urllib.parse.unquote(ruta.split('#')[0].split('?')[0])
    if ruta in ('', '/', '/index.php'):
        return os.path.join(WEB, 'index.html')
    d = os.path.join(WEB, ruta.lstrip('/').replace('/', os.sep))
    if os.path.isdir(d):
        d = os.path.join(d, 'index.html')
    return d if os.path.isfile(d) else None


class Servidor(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=WEB, **k)

    def log_message(self, *a):
        pass

    def handle(self):
        try:
            super().handle()
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass   # Chrome cierra la conexión al terminar: no es un error de la web

    def do_GET(self):
        ruta = urllib.parse.urlparse(self.path).path
        if ruta.startswith('/' + TRAMPA):
            return self.enviar(200, PAGINA_TRAMPA)
        d = os.path.join(WEB, urllib.parse.unquote(ruta).lstrip('/').replace('/', os.sep))
        if os.path.isdir(d) and not ruta.endswith('/'):
            self.send_response(301)
            self.send_header('Location', ruta + '/')
            self.end_headers()
            return
        archivo = destino_local(ruta)
        if archivo is None:
            return self.enviar(404, leer(os.path.join(WEB, '404.html')))
        if archivo.endswith('.html'):
            return self.enviar(200, leer(archivo))
        return super().do_GET()

    def enviar(self, codigo, t):
        if True:   # en todas las páginas (también a las que salta /motivo/?m=…); solo en este servidor local
            t = re.sub(r'(<head[^>]*>)', lambda m: m.group(1) + ERRORES_JS, t, count=1)
            t = t.replace('</body>', RECOGER + '</body>', 1) if '</body>' in t else t + RECOGER
        b = t.encode('utf-8')
        self.send_response(codigo)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)


PAGINA_TRAMPA = ('<!doctype html><html><head><title>t</title></head><body><a href="/no-existe-esta-pagina/">roto</a>'
                 '<a id="x">x</a><script>document.getElementById("x").setAttribute("href","/"+"/ansiedad/")</script></body></html>')


def abrir(base, ruta):
    sep = '&' if '?' in ruta else '?'
    url = base + ruta + sep + 'revisar=1'
    try:
        r = subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-first-run', '--virtual-time-budget=10000',
                            '--dump-dom', url], capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        return None
    m = re.search(r'<textarea id="revision-out">(.*?)</textarea>', r.stdout.decode('utf-8', 'replace'), re.S)
    return json.loads(html.unescape(m.group(1))) if m else None


def es_nota(t):
    return 'http-equiv="refresh"' in t


def main():
    if not CHROME:
        sys.exit('No encuentro Google Chrome.')
    if not os.path.isdir(WEB):
        sys.exit('No existe traslado/web-final: ejecuta antes python herramientas/preparar-traslado.py')
    class Hilos(http.server.ThreadingHTTPServer):
        request_queue_size = 256      # con la cola por defecto (5) Chrome se queda sin archivos al azar
        daemon_threads = True
    srv = Hilos(('127.0.0.1', 0), Servidor)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d' % srv.server_address[1]
    internos = ('127.0.0.1:%d' % srv.server_address[1], DOMINIO, 'www.' + DOMINIO)

    todas = sorted(glob.glob(os.path.join(WEB, '**', '*.html'), recursive=True))
    def ruta_de(p):
        rel = os.path.relpath(p, WEB).replace(os.sep, '/')
        return '/' if rel == 'index.html' else ('/' + rel[:-len('index.html')] if rel.endswith('/index.html') else '/' + rel)
    abrir_chrome, leer_solo, jueves = [], [], []
    for p in todas:
        t = leer(p)
        if es_nota(t):
            leer_solo.append(p)
        elif 'El pensamiento de los jueves</title>' in t or '/el-pensamiento-de-los-jueves/' in p.replace(os.sep, '/'):
            leer_solo.append(p)      # blog antiguo (≈460): se leen todos…
            jueves.append(ruta_de(p))
        else:
            abrir_chrome.append(ruta_de(p))
    abrir_chrome += jueves[::60]    # …y unos pocos se abren también en Chrome, de muestra
    # cada terapia montada por la plantilla motivo/?m=…
    datos = os.path.join(WEB, 'maqueta', 'motivos-data.js')
    if os.path.exists(datos) and os.path.exists(os.path.join(WEB, 'motivo', 'index.html')):
        for slug in sorted(set(re.findall(r"slug:'([^']+)'", leer(datos)))):
            abrir_chrome.append('/motivo/?m=' + slug)
    abrir_chrome.append('/' + TRAMPA + '/')

    errores, externos, ids_de, anclas = [], {}, {}, []

    def revisar_enlace(origen, tag, attr, crudo, resuelto, texto):
        if crudo.startswith(('mailto:', 'tel:', 'javascript:', 'data:', 'blob:', 'about:')) or resuelto.startswith(('mailto:', 'tel:', 'data:', 'blob:')):
            return
        if resuelto.startswith('MAL:'):
            errores.append((origen, 'dirección imposible', crudo, texto)); return
        u = urllib.parse.urlparse(resuelto)
        host = u.netloc.lower()
        if host in internos:
            if destino_local(u.path) is None:
                errores.append((origen, 'NO EXISTE', crudo + ('  (= ' + u.path + ')' if crudo != u.path else ''), texto))
            elif u.fragment and tag == 'A':
                anclas.append((origen, u.path or '/', u.fragment, crudo))
            return
        if '.' not in host or 'github.io' in host or 'localhost' in host:
            errores.append((origen, 'SALE A UN SITIO QUE NO EXISTE', crudo + '  (el navegador va a ' + resuelto + ')', texto)); return
        externos.setdefault(host, set()).add(origen)

    print('Abriendo %d páginas en Chrome…' % len(abrir_chrome))
    with ThreadPoolExecutor(4) as ex:
        resultados = list(ex.map(lambda r: (r, abrir(base, r)), abrir_chrome))
    trampa = []
    for ruta, d in resultados:
        if d is None:
            errores.append((ruta, 'NO SE PUDO ABRIR', '', '')); continue
        n0 = len(errores)
        if ruta.startswith('/motivo/'):
            q = re.search(r'm=([a-z]+)', ruta)
            esperado = '/%s/' % (q.group(1) if q else 'ansiedad')
            if d.get('final') != esperado:
                errores.append((ruta, 'NO LLEVA A SU TERAPIA', 'acaba en %s (tenía que ser %s)' % (d.get('final'), esperado), ''))
            continue   # sus enlaces ya se revisan en la propia página de la terapia
        ids_de[ruta.split('?')[0]] = set(d['ids'])
        for tag, attr, crudo, resuelto, texto in d['links']:
            revisar_enlace(ruta, tag, attr, crudo.strip(), resuelto, texto)
        for e in d['err']:
            errores.append((ruta, 'ERROR DE JAVASCRIPT', e, ''))
        if ruta.startswith('/' + TRAMPA):
            trampa = errores[n0:]
            del errores[n0:]
    trampa_ok = any(e[1] == 'NO EXISTE' for e in trampa) and any(e[1].startswith('SALE A UN SITIO') for e in trampa)

    print('Leyendo %d páginas-nota y del blog antiguo…' % len(leer_solo))
    ATTR = re.compile(r"""\s(href|src)=["']([^"']+)["']""")
    for p in leer_solo:
        t = leer(p)
        ruta = ruta_de(p)
        pag = 'https://%s%s' % (DOMINIO, ruta)
        for attr, v in ATTR.findall(t):
            v = html.unescape(v)
            revisar_enlace(ruta, 'A' if attr == 'href' else 'IMG', attr, v, urllib.parse.urljoin(pag, v), '')
        m = re.search(r'http-equiv="refresh" content="0; url=([^"]+)"', t)
        if m:
            revisar_enlace(ruta, 'META', 'refresh', html.unescape(m.group(1)), urllib.parse.urljoin(pag, html.unescape(m.group(1))), '(nota)')

    for origen, dest, frag, crudo in anclas:
        ids = ids_de.get(dest)
        if ids is not None and frag not in ids:
            errores.append((origen, 'ANCLA QUE NO EXISTE', crudo, ''))
    srv.shutdown()

    errores = sorted(set(errores))
    out = ['REVISIÓN DE LA WEB FINAL (traslado/web-final) · %d páginas abiertas en Chrome + %d leídas'
           % (len(abrir_chrome) - 1, len(leer_solo)),
           'Autocomprobación (página trampa con enlace roto y //ansiedad/): ' +
           ('detectados los dos, el revisor funciona' if trampa_ok else '¡NO DETECTADOS! la herramienta falla, no fiarse'), '',
           '== ERRORES: %d ==' % len(errores)]
    out += ['  %-34s %-30s %s %s' % (o, k, v, ('«%s»' % t) if t else '') for o, k, v, t in errores]
    out += ['', '== SITIOS EXTERNOS ENLAZADOS (no se visitan; repasar que sean los esperados) ==']
    out += ['  %-40s en %d páginas' % (h, len(externos[h])) for h in sorted(externos)]
    out += ['', 'TODO BIEN' if not errores and trampa_ok else 'HAY QUE ARREGLAR LO DE ARRIBA ANTES DE SUBIR']
    informe = os.path.join(RAIZ, 'traslado', 'revision-web-final.txt')
    with io.open(informe, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')
    print('\n'.join(out[:60]) + ('\n…(sigue en traslado/revision-web-final.txt)' if len(out) > 60 else ''))
    sys.exit(0 if not errores and trampa_ok else 1)


if __name__ == '__main__':
    main()
