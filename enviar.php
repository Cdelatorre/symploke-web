<?php
/*
 * enviar.php — envía por correo el formulario de contacto.html (opción B, decidida 2026-11-30).
 *
 * Funciona en el servidor de tupsicologoenmadrid.es (PHP 7.3), NO en GitHub Pages.
 * No guarda nada: ni base de datos ni copias. Solo manda el correo y responde {"ok":true|false}.
 * Los datos de la cuenta de correo están en config-correo.php (al lado de este archivo, en el servidor).
 * Ese archivo NO va a git (el repositorio es público): ver config-correo.ejemplo.php.
 */

date_default_timezone_set('Europe/Madrid');
header('Content-Type: application/json; charset=utf-8');
header('X-Robots-Tag: noindex');
header('Cache-Control: no-store');

function responder($ok, $codigo = 200) {
    http_response_code($codigo);
    echo json_encode(array('ok' => $ok));
    exit;
}

if ($_SERVER['REQUEST_METHOD'] !== 'POST') responder(false, 405);

$cfgArchivo = __DIR__ . '/config-correo.php';
if (!is_file($cfgArchivo)) responder(false, 500);
$cfg = require $cfgArchivo;

/* --- Campos --- */
function campo($nombre, $max) {
    $v = isset($_POST[$nombre]) ? (string)$_POST[$nombre] : '';
    $v = str_replace("\0", '', trim($v));
    if (function_exists('mb_substr')) return mb_substr($v, 0, $max, 'UTF-8');
    return substr($v, 0, $max);
}
$nombre     = campo('nombre', 120);
$contacto   = campo('contacto', 200);
$mensaje    = campo('mensaje', 5000);
$privacidad = isset($_POST['privacidad']);
$trampa     = campo('web', 200);        // campo oculto: las personas lo dejan vacío, los robots lo rellenan
$inicio     = (int)campo('t', 20);      // momento en que se abrió la página (milisegundos)

// Robot: se responde «ok» para que no insista, pero no se envía nada.
if ($trampa !== '') responder(true);
if ($inicio > 0 && (microtime(true) * 1000 - $inicio) < 3000) responder(true);

if ($nombre === '' || $contacto === '' || !$privacidad) responder(false, 422);
// Nombre y contacto en una sola línea (evita que alguien meta cabeceras de correo).
$nombre   = preg_replace('/[\r\n\t]+/', ' ', $nombre);
$contacto = preg_replace('/[\r\n\t]+/', ' ', $contacto);

/* --- Límite: como mucho 5 envíos por hora desde la misma conexión --- */
$dirLim = rtrim(sys_get_temp_dir(), '/\\') . '/symploke-form';
if (!is_dir($dirLim)) @mkdir($dirLim, 0700, true);
$ip = isset($_SERVER['REMOTE_ADDR']) ? $_SERVER['REMOTE_ADDR'] : '';
$archLim = $dirLim . '/' . hash('sha256', $ip . '|' . $cfg['clave_limite']);
$ahora = time();
$marcas = array();
if (is_file($archLim)) {
    foreach (explode("\n", (string)@file_get_contents($archLim)) as $m) {
        if ($m !== '' && $ahora - (int)$m < 3600) $marcas[] = (int)$m;
    }
}
if (count($marcas) >= 5) responder(false, 429);
$marcas[] = $ahora;
@file_put_contents($archLim, implode("\n", $marcas), LOCK_EX);

/* --- Correo que te llega --- */
$esCorreo = filter_var($contacto, FILTER_VALIDATE_EMAIL) !== false;
$tipo   = campo('tipo', 20);             // «grupos» desde contacto-grupos.html (2026-12-01)
$asunto = ($tipo === 'grupos' ? 'Grupos, talleres o charlas: ' : 'Nueva solicitud de cita: ') . $nombre;
$cuerpo = "Nombre: $nombre\r\n"
        . "Teléfono o correo: $contacto\r\n"
        . "\r\n"
        . "Mensaje:\r\n" . ($mensaje !== '' ? $mensaje : '(sin mensaje)') . "\r\n"
        . "\r\n"
        . "--\r\nEnviado desde el formulario de contacto de tupsicologoenmadrid.es el "
        . date('d/m/Y \a \l\a\s H:i') . ".\r\n";

$ok = enviar_smtp($cfg, $cfg['para'], $asunto, $cuerpo, $esCorreo ? $contacto : null);
responder($ok, $ok ? 200 : 502);


/* =====================================================================
 * Envío SMTP mínimo (SSL en 465 o STARTTLS en 587), sin librerías.
 * ===================================================================== */
function cabecera_utf8($texto) {
    return '=?UTF-8?B?' . base64_encode($texto) . '?=';
}

function enviar_smtp($cfg, $para, $asunto, $cuerpo, $responderA) {
    $seguro = ($cfg['seguridad'] === 'ssl');
    $destino = ($seguro ? 'ssl://' : 'tcp://') . $cfg['servidor'] . ':' . (int)$cfg['puerto'];
    $ctx = stream_context_create(array('ssl' => array(
        'verify_peer' => true, 'verify_peer_name' => true, 'peer_name' => $cfg['servidor'],
    )));
    $s = @stream_socket_client($destino, $errno, $errstr, 15, STREAM_CLIENT_CONNECT, $ctx);
    if (!$s) { error_log("enviar.php: sin conexión ($errno $errstr)"); return false; }
    stream_set_timeout($s, 15);

    $leer = function () use ($s) {
        $todo = '';
        while (($l = fgets($s, 1024)) !== false) {
            $todo .= $l;
            if (strlen($l) < 4 || $l[3] === ' ') break;   // última línea de la respuesta
        }
        return $todo;
    };
    $orden = function ($cmd, $espera) use ($s, $leer) {
        if ($cmd !== null) fwrite($s, $cmd . "\r\n");
        $r = $leer();
        if (strpos($r, (string)$espera) !== 0) {
            $visible = (stripos((string)$cmd, 'AUTH') === 0 || strlen((string)$cmd) > 60) ? '[oculto]' : $cmd;
            error_log('enviar.php: SMTP respondió «' . trim($r) . '» a «' . $visible . '»');
            return false;
        }
        return true;
    };

    $host = 'tupsicologoenmadrid.es';
    $ok = $orden(null, 220) && $orden("EHLO $host", 250);
    if ($ok && !$seguro) {
        $ok = $orden('STARTTLS', 220)
            && stream_socket_enable_crypto($s, true, STREAM_CRYPTO_METHOD_TLS_CLIENT)
            && $orden("EHLO $host", 250);
    }
    $ok = $ok
        && $orden('AUTH LOGIN', 334)
        && $orden(base64_encode($cfg['usuario']), 334)
        && $orden(base64_encode($cfg['contrasena']), 235)
        && $orden('MAIL FROM:<' . $cfg['remitente'] . '>', 250)
        && $orden('RCPT TO:<' . $para . '>', 250)
        && $orden('DATA', 354);

    if ($ok) {
        $id = bin2hex(random_bytes(12)) . '@' . $host;
        $cab = 'Date: ' . date('r') . "\r\n"
             . 'From: ' . cabecera_utf8('Web Symploké') . ' <' . $cfg['remitente'] . ">\r\n"
             . 'To: <' . $para . ">\r\n"
             . ($responderA ? 'Reply-To: <' . $responderA . ">\r\n" : '')
             . 'Subject: ' . cabecera_utf8($asunto) . "\r\n"
             . "Message-ID: <$id>\r\n"
             . "MIME-Version: 1.0\r\n"
             . "Content-Type: text/plain; charset=UTF-8\r\n"
             . "Content-Transfer-Encoding: base64\r\n";
        $datos = $cab . "\r\n" . chunk_split(base64_encode($cuerpo), 76, "\r\n");
        // base64 no contiene puntos al inicio de línea, así que no hace falta duplicarlos.
        $ok = $orden($datos . '.', 250);
    }
    @fwrite($s, "QUIT\r\n");
    fclose($s);
    return $ok;
}
