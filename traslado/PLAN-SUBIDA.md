# Plan de subida de la web nueva a tupsicologoenmadrid.es

Preparado el 2026-12-15. Sustituye a «subir por carpetas» (539 elementos solo en la raíz: inviable a mano).
Método: se suben **6 archivos** con WP File Manager y un programa PHP los descomprime en el servidor.

## Antes de empezar (en el ordenador)

```
python herramientas/preparar-traslado.py     # web final (≈ 3 min)
python herramientas/revisar-enlaces.py       # tiene que dar 0 rotos (páginas de trabajo)
python herramientas/revisar-web-final.py     # OBLIGATORIO: tiene que acabar en «TODO BIEN» (la web FINAL, en Chrome)
python herramientas/empaquetar-subida.py     # 5 zip < 2 MB + desempaquetar-XXXX.php + portero/index.php + CLAVE.txt
```

Todo sale en `traslado/paquete-subida/` (fuera de git: lleva la clave). Las direcciones exactas con la clave están en `CLAVE.txt`.

> **Lección del 15-12:** se subió con las tarjetas de /terapia/ rotas (llevaban a «https://ansiedad/»).
> preparar-traslado.py metía una barra dentro del código JavaScript, y ningún revisor miraba la web FINAL
> abierta en un navegador. Arreglado el 18-12 y creado `revisar-web-final.py`, que abre cada página de
> traslado/web-final en Chrome, sigue los enlaces ya resueltos y tiene una página trampa para probarse a sí mismo.

## Lo que hace Daniel

- Chrome abierto, en grande, con el **WordPress** ya con la sesión iniciada (`tupsicologoenmadrid.es/wp-admin`). Las contraseñas y códigos los escribe él.
- El área de cliente de QDQ **no hace falta** salvo que algo falle.
- No tocar el ratón ni el teclado mientras manejo la pantalla.

## Pasos en el servidor

1. **Copia de seguridad**: UpdraftPlus → «Respaldar ahora» (base de datos + archivos). Esperar a que termine.
2. **Instalar WP File Manager**: Plugins → Añadir nuevo → «WP File Manager» → Instalar (puede salir «Gateway Timeout»: se instala igual) → Plugins → Activar. QDQ lo borra solo en 6-15 min: hacer los pasos 3-8 seguidos.
3. **Subir los 6 archivos** a la raíz (`/var/www/html`, donde están wp-admin, wp-content…): `web-final-1.zip` … `web-final-5.zip` y `desempaquetar-XXXX.php`. En el diálogo «Abrir» de Windows se pega la ruta de la carpeta `paquete-subida` y se seleccionan los 6.
4. **Info** (solo lee): abrir la dirección 1 de CLAVE.txt. Tiene que decir ZipArchive o PharData «sí», «Raíz escribible: sí» y los 5 zips.
5. **Simular** (solo lee): misma dirección con `&paso=simular` → qué archivos del servidor se sustituirían (se copian antes a `/copia-antes-traslado-XXXX/`).
6. **Extraer**: dirección 2 → tiene que acabar en «TODO OK» (747 de 747).
7. Comprobar desde aquí: `python herramientas/comprobar-subida.py extraida`.
8. **Portero**: subir `paquete-subida/portero/index.php` a la raíz, SUSTITUYENDO al index.php del WordPress (el original está guardado en `traslado/index-original-wordpress/index.php`). OPcache tarda hasta 5 min en notarlo.
9. Comprobar: `python herramientas/comprobar-subida.py final` (portada nueva, 404, /wp-json/, formulario con envío vacío)
   y `python herramientas/comprobar-subida.py identica` (lo del servidor = lo revisado, byte a byte; ≈ 2 min).
10. Una prueba REAL del formulario desde /contacto/ (con el sí de Daniel): tiene que llegar a tupsicologoenmadrid@gmail.com.
11. **Recoger**: dirección 3 de CLAVE.txt (borra zips y el .php) → desactivar y BORRAR WP File Manager.
12. **Search Console**: Sitemaps → enviar `sitemap.xml`. Inspeccionar la portada y pedir indexación.
13. Repaso a ojo en el ordenador y en el móvil: portada, 2-3 terapias, quiénes somos, contacto, una dirección antigua (p. ej. /las-adicciones/).

## Si algo sale mal

- Antes del portero: `&paso=deshacer` borra lo descomprimido y devuelve lo sustituido. La web vieja sigue funcionando.
- Después del portero: subir `traslado/index-original-wordpress/index.php` a la raíz (vuelve el WordPress en la portada) y luego `&paso=deshacer`.
- `&paso=deshacer` solo funciona mientras los zips sigan en el servidor: no hacer el paso 11 hasta que todo esté bien.

## Subir un arreglo suelto (pocos archivos, después del traslado)

1. Arreglar en web-coine → `preparar-traslado.py` → `revisar-web-final.py` («TODO BIEN»).
2. `comprobar-subida.py identica`: dice exactamente qué archivos del servidor son distintos → esos son los que se suben.
3. WordPress → instalar y activar WP File Manager → entrar en la carpeta (p. ej. `terapia/`) → subir el archivo
   SUSTITUYENDO → desactivar y BORRAR el plugin en la misma sesión (QDQ lo borra solo a los 6-15 min).
4. `comprobar-subida.py identica` otra vez: todo OK. Y repaso a ojo de esa página, en el móvil también.

## Después

- Search Console a los pocos días (cobertura, 404, sitemap).
- Comentar a Optimiza Clic que el servidor tiene PHP 7.3.33 (sin soporte).
- La carpeta `/copia-antes-traslado-XXXX/` del servidor se puede borrar pasado un tiempo.
