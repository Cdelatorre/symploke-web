<?php
/*
 * PRUEBA DEL PORTERO (2-12-2026). Es el index.php de siempre del WordPress + UNA dirección de prueba.
 * Todo lo demás va al WordPress exactamente igual que antes.
 * Al terminar la prueba se vuelve a poner el index.php original.
 */
$ruta = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
if (strpos((string) $ruta, '/prueba-portero-404/') === 0) {
    header('Content-Type: text/html; charset=utf-8');
    header('X-Robots-Tag: noindex');
    http_response_code(404);
    readfile(__DIR__ . '/prueba-portero/404.html');
    exit;
}

/** Tells WordPress to load the WordPress theme and output it. */
define( 'WP_USE_THEMES', true );

/** Loads the WordPress Environment and Template */
require __DIR__ . '/wp-blog-header.php';
