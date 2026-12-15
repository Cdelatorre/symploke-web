# -*- coding: utf-8 -*-
"""
Comprueba desde fuera cómo responde https://tupsicologoenmadrid.es durante el traslado (2026-12-15).

    python herramientas/comprobar-subida.py extraida   (tras descomprimir: carpetas nuevas servidas; portada aún WordPress)
    python herramientas/comprobar-subida.py final      (tras poner el portero: portada nueva, 404, formulario)

No cambia nada en el servidor. El formulario se prueba con un envío VACÍO (Contact Form 7 responde
«validation_failed» y no manda correo).
"""
import json, random, ssl, string, sys, urllib.error, urllib.request
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

D = 'https://tupsicologoenmadrid.es'
fase = sys.argv[1] if len(sys.argv) > 1 else 'final'
ctx = ssl.create_default_context()


def get(path, data=None):
    req = urllib.request.Request(D + path, data=data, headers={'User-Agent': 'comprobar-traslado', 'Cache-Control': 'no-cache'})
    try:
        r = urllib.request.urlopen(req, timeout=30, context=ctx)
        return r.status, r.read().decode('utf-8', 'replace'), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace'), path


bien = mal = 0


def check(nombre, ok, detalle=''):
    global bien, mal
    bien += ok
    mal += not ok
    print(('  OK    ' if ok else '  FALLO ') + nombre + (f'  ({detalle})' if detalle and not ok else ''))


NUESTRA = 'comun.css'          # todas las páginas nuevas cargan /comun.css; el WordPress no

print(f'== Comprobando {D} · fase «{fase}» ==')
for p in ['/ansiedad/', '/depresion/', '/pareja/', '/quienes-somos/', '/contacto/', '/privacidad/']:
    s, t, _ = get(p)
    check(f'{p} es la web nueva', s == 200 and NUESTRA in t, f'código {s}')
for p in ['/comun.css', '/comun.js', '/movil.css', '/sitemap.xml', '/robots.txt', '/img/equipo/persona-2.jpg', '/google908865174344a771.html']:
    s, _, _ = get(p)
    check(f'{p} existe', s == 200, f'código {s}')
s, t, _ = get('/las-adicciones/')
check('dirección antigua /las-adicciones/ lleva a /adicciones/', s == 200 and '/adicciones/' in t and 'refresh' in t.lower(), f'código {s}')
s, t, _ = get('/el-desasosiego/cuestiones-de-psicologia/')
check('blog antiguo /el-desasosiego/… sigue en su dirección', s == 200, f'código {s}')
s, t, _ = get('/robots.txt')
check('robots.txt no bloquea la web', 'Disallow: /\n' not in t + '\n' or 'Disallow: /wp-' in t, t[:80])

s, t, _ = get('/')
if fase == 'final':
    check('portada (/) es la web nueva', s == 200 and NUESTRA in t, f'código {s}')
    check('portada sin «noindex»', 'noindex' not in t.lower())
    raro = '/no-existe-' + ''.join(random.choices(string.ascii_lowercase, k=8)) + '/'
    s, t, _ = get(raro)
    check('dirección inventada da 404 con nuestra página', s == 404 and NUESTRA in t, f'código {s}')
    s, t, _ = get('/wp-json/')
    check('/wp-json/ (WordPress para el formulario) responde', s == 200 and t.lstrip().startswith('{'), f'código {s}')
    s, t, _ = get('/wp-json/contact-form-7/v1/contact-forms/7641/feedback', data=b'')
    try:
        estado = json.loads(t).get('status')
    except Exception:
        estado = None
    check('formulario 7641 responde (envío vacío → validation_failed, sin correo)', estado in ('validation_failed', 'spam'), f'código {s}, {t[:80]}')
else:
    check('portada (/) sigue siendo el WordPress hasta poner el portero', s == 200, f'código {s}')

print(f'\n{bien} bien, {mal} fallos')
sys.exit(1 if mal else 0)
