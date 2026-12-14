<?php
/* Diagnóstico de la prueba del portero (2-12-2026). Se borra al terminar. */
header('Content-Type: text/plain; charset=utf-8');
header('X-Robots-Tag: noindex');
echo 'php ', PHP_VERSION, "\n";
foreach (array('opcache.enable', 'opcache.validate_timestamps', 'opcache.revalidate_freq', 'opcache.restrict_api', 'auto_prepend_file') as $k) {
    echo $k, ' = ', var_export(ini_get($k), true), "\n";
}
$f = realpath(__DIR__ . '/../index.php');
clearstatcache();
echo 'index.php: ', $f, ' · ', filesize($f), ' bytes · modificado ', date('c', filemtime($f)), "\n";
echo 'index.php en caché: ', function_exists('opcache_is_script_cached') ? var_export(opcache_is_script_cached($f), true) : 'n/a', "\n";
if (isset($_GET['invalidar']) && function_exists('opcache_invalidate')) {
    echo 'invalidar: ', var_export(opcache_invalidate($f, true), true), "\n";
}
