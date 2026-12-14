<?php
/*
 * PRUEBA DEL PORTERO (2-12-2026) · carpeta /prueba-portero/ · SE BORRA AL TERMINAR.
 * Es el mismo código que el portero de verdad (herramientas/preparar-traslado.py), pero dentro de esta carpeta.
 * En una carpeta, nginx no le pasa al portero las direcciones que no existen, así que ?ruta=/lo-que-sea/ las simula.
 */
$base = '/prueba-portero';
$ruta = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
if (strpos($ruta, $base) === 0) {
    $ruta = substr($ruta, strlen($base));
}
if ($ruta === '' || $ruta === false) {
    $ruta = '/';
}
if (isset($_GET['ruta'])) {
    $ruta = $_GET['ruta'];
}
if (strpos($ruta, '/wp-json/') === 0 || isset($_GET['rest_route'])) {
    define('WP_USE_THEMES', true);
    require __DIR__ . '/../wp-blog-header.php';
    exit;
}
header('Content-Type: text/html; charset=utf-8');
header('X-Robots-Tag: noindex');
if ($ruta === '/' || $ruta === '/index.php') {
    readfile(__DIR__ . '/index.html');
    exit;
}
http_response_code(404);
readfile(__DIR__ . '/404.html');
