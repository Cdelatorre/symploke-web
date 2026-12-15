# -*- coding: utf-8 -*-
"""
Prepara la SUBIDA de traslado/web-final/ al servidor en pocos archivos (2026-12-15).

    python herramientas/empaquetar-subida.py

Por qué: web-final tiene ~750 archivos en ~1.100 carpetas (539 cosas solo en la raíz). Subirlas
una a una con WP File Manager es inviable, y el servidor no descomprime .zip por sí mismo. En cambio
sí ejecuta .php → se suben unos pocos .zip y un .php que los descomprime allí.

Crea traslado/paquete-subida/:
  · web-final-1.zip … web-final-5.zip  (todo web-final MENOS index.php; repartidos por tamaño)
  · desempaquetar-<clave>.php   (se usa con ?clave=<clave>&paso=info | extraer | borrar)
  · portero/index.php           (= web-final/index.php; sustituye al index.php del WordPress AL FINAL)
  · CLAVE.txt                   (la clave y las direcciones exactas que hay que abrir)
Ejecutarlo SIEMPRE después de preparar-traslado.py (cada vez genera una clave nueva).
"""
import os, secrets, shutil, sys, zipfile
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = os.path.join(RAIZ, 'traslado', 'web-final')
OUT = os.path.join(RAIZ, 'traslado', 'paquete-subida')
PARTES = 5   # cada zip < 2 MB, por si el servidor tiene el límite de subida típico de 2 MB
DOMINIO = 'https://tupsicologoenmadrid.es'

if not os.path.isfile(os.path.join(WF, 'index.html')):
    sys.exit('No existe traslado/web-final: ejecuta antes herramientas/preparar-traslado.py')

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(os.path.join(OUT, 'portero'))

archivos = []
for d, _, fs in os.walk(WF):
    for f in fs:
        p = os.path.join(d, f)
        rel = os.path.relpath(p, WF).replace(os.sep, '/')
        if rel == 'index.php':
            continue
        if rel.lower().endswith('.php'):
            sys.exit('Hay un .php inesperado en web-final: ' + rel)
        archivos.append((os.path.getsize(p), rel, p))

# reparto por tamaño (el más grande al paquete con menos peso)
archivos.sort(reverse=True)
grupos = [[] for _ in range(PARTES)]
pesos = [0] * PARTES
for tam, rel, p in archivos:
    i = pesos.index(min(pesos))
    grupos[i].append((rel, p))
    pesos[i] += tam
for i, g in enumerate(grupos, 1):
    with zipfile.ZipFile(os.path.join(OUT, f'web-final-{i}.zip'), 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for rel, p in sorted(g):
            z.write(p, rel)

shutil.copy2(os.path.join(WF, 'index.php'), os.path.join(OUT, 'portero', 'index.php'))

clave = secrets.token_hex(12)
php = open(os.path.join(RAIZ, 'herramientas', 'desempaquetar.php.plantilla'), encoding='utf-8').read()
php = php.replace('__CLAVE__', clave).replace('__TOTAL__', str(len(archivos)))
nombre_php = f'desempaquetar-{clave[:8]}.php'
with open(os.path.join(OUT, nombre_php), 'w', encoding='utf-8', newline='\n') as f:
    f.write(php)

base = f'{DOMINIO}/{nombre_php}?clave={clave}'
with open(os.path.join(OUT, 'CLAVE.txt'), 'w', encoding='utf-8') as f:
    f.write(f'Clave: {clave}\nArchivos en los zip: {len(archivos)}\n\n'
            f'1) Información del servidor:  {base}&paso=info\n'
            f'2) Descomprimir:              {base}&paso=extraer\n'
            f'3) Borrar zips y este .php:   {base}&paso=borrar\n')

print(f'{len(archivos)} archivos en {PARTES} zip:')
for i in range(PARTES):
    print(f'  web-final-{i + 1}.zip  {os.path.getsize(os.path.join(OUT, f"web-final-{i + 1}.zip")) / 1e6:.1f} MB')
print('Programa:', nombre_php)
print('Direcciones en traslado/paquete-subida/CLAVE.txt')
