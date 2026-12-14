<?php
/*
 * probar-smtp.php — SOLO PARA LA PRUEBA (2026-12-02). Borrar la carpeta entera al terminar.
 * Prueba con qué servidor de correo se puede entrar con la cuenta de config-correo.php.
 * NO envía ningún correo: solo se conecta, inicia sesión y se despide.
 * No muestra la contraseña.
 */
header('Content-Type: text/plain; charset=utf-8');
header('X-Robots-Tag: noindex');
header('Cache-Control: no-store');
$cfg = require __DIR__ . '/config-correo.php';
if ($cfg['contrasena'] === 'ESCRIBIR_AQUI_EN_EL_SERVIDOR') { echo "Falta escribir la contraseña en config-correo.php.\n"; exit; }

echo "Prueba de correo · " . date('d/m/Y H:i') . "\n\n";
$mx = @dns_get_record('tupsicologoenmadrid.es', DNS_MX);
echo "Correo del dominio (MX): " . ($mx ? implode(', ', array_map(function($r){return $r['target'];}, $mx)) : '(no se pudo leer)') . "\n\n";

$candidatos = array(
    array($cfg['servidor'], (int)$cfg['puerto'], $cfg['seguridad']),
    array('smtp.serviciodecorreo.es', 465, 'ssl'),
    array('smtp.serviciodecorreo.es', 587, 'starttls'),
    array('mail.tupsicologoenmadrid.es', 465, 'ssl'),
    array('mail.tupsicologoenmadrid.es', 587, 'starttls'),
    array('smtp.tupsicologoenmadrid.es', 465, 'ssl'),
    array('smtp.tupsicologoenmadrid.es', 587, 'starttls'),
);
$vistos = array();
foreach ($candidatos as $c) {
    list($host, $puerto, $seg) = $c;
    $k = "$host:$puerto:$seg"; if (isset($vistos[$k])) continue; $vistos[$k] = 1;
    echo str_pad("$host · $puerto · $seg", 48) . ' → ' . probar($host, $puerto, $seg, $cfg['usuario'], $cfg['contrasena']) . "\n";
}
echo "\nLa línea que diga «FUNCIONA» es la buena. Copia este resultado y pásaselo a Claude (aquí no aparece la contraseña).\n";

function probar($host, $puerto, $seg, $usuario, $clave) {
    if (gethostbyname($host) === $host) return 'no existe ese servidor';
    $ctx = stream_context_create(array('ssl' => array('verify_peer' => true, 'verify_peer_name' => true, 'peer_name' => $host)));
    $s = @stream_socket_client(($seg === 'ssl' ? 'ssl://' : 'tcp://') . "$host:$puerto", $errno, $errstr, 10, STREAM_CLIENT_CONNECT, $ctx);
    if (!$s) return "no conecta ($errno $errstr)";
    stream_set_timeout($s, 10);
    $leer = function () use ($s) { $t = ''; while (($l = fgets($s, 1024)) !== false) { $t .= $l; if (strlen($l) < 4 || $l[3] === ' ') break; } return trim($t); };
    $di = function ($cmd) use ($s, $leer) { fwrite($s, $cmd . "\r\n"); return $leer(); };
    $r = $leer(); if (strpos($r, '220') !== 0) { fclose($s); return "saludo raro: $r"; }
    $r = $di('EHLO tupsicologoenmadrid.es'); if (strpos($r, '250') !== 0) { fclose($s); return "EHLO: $r"; }
    if ($seg === 'starttls') {
        $r = $di('STARTTLS'); if (strpos($r, '220') !== 0) { fclose($s); return "STARTTLS: $r"; }
        if (!@stream_socket_enable_crypto($s, true, STREAM_CRYPTO_METHOD_TLS_CLIENT)) { fclose($s); return 'falla el cifrado'; }
        $di('EHLO tupsicologoenmadrid.es');
    }
    $r = $di('AUTH LOGIN'); if (strpos($r, '334') !== 0) { fclose($s); return "AUTH: $r"; }
    $di(base64_encode($usuario));
    $r = $di(base64_encode($clave));
    @fwrite($s, "QUIT\r\n"); fclose($s);
    if (strpos($r, '235') === 0) return 'FUNCIONA (entra con la cuenta)';
    return 'conecta, pero no acepta usuario/contraseña: ' . substr($r, 0, 80);
}
