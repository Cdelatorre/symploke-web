<?php
/*
Plugin Name: Symploké · Formulario de contacto
Description: Envía por correo el formulario de contacto de la web nueva (sustituye a enviar.php, porque el servidor no deja subir archivos .php sueltos). Ajustes → Formulario Symploké: servidor de correo, contraseña y botones de prueba.
Version: 1.0
Author: Symploké
Requires PHP: 7.0
*/

/*
 * Cómo se usa (2026-12-02):
 *  - El formulario envía por POST a  https://tupsicologoenmadrid.es/wp-admin/admin-ajax.php  con  action=symploke_enviar
 *    y los mismos campos que enviar.php: nombre, contacto, mensaje, privacidad, web (trampa), t (momento de abrir la página), tipo.
 *  - Responde {"ok":true|false}. No guarda nada: solo manda el correo.
 *  - La contraseña del correo la escribe Daniel en Ajustes → Formulario Symploké (se guarda en la base de datos del WordPress,
 *    nunca en este archivo ni en git).
 */

if (!defined('ABSPATH')) exit;

define('SYMPLOKE_FORM_OPCION', 'symploke_formulario');

function symploke_form_cfg() {
    $def = array(
        'servidor'  => 'smtp.serviciodecorreo.es',
        'puerto'    => 465,
        'seguridad' => 'ssl',
        'usuario'   => 'info@tupsicologoenmadrid.es',
        'contrasena'=> '',
        'remitente' => 'info@tupsicologoenmadrid.es',
        'para'      => 'info@tupsicologoenmadrid.es',
    );
    $g = get_option(SYMPLOKE_FORM_OPCION, array());
    return array_merge($def, is_array($g) ? $g : array());
}

/* =========================  1. Envío del formulario (público)  ========================= */
add_action('wp_ajax_nopriv_symploke_enviar', 'symploke_form_enviar');
add_action('wp_ajax_symploke_enviar', 'symploke_form_enviar');

function symploke_form_responder($ok, $codigo = 200) {
    status_header($codigo);
    header('Content-Type: application/json; charset=utf-8');
    header('X-Robots-Tag: noindex');
    header('Cache-Control: no-store');
    echo json_encode(array('ok' => (bool)$ok));
    exit;
}

function symploke_form_campo($nombre, $max) {
    $v = isset($_POST[$nombre]) ? wp_unslash((string)$_POST[$nombre]) : '';
    $v = str_replace("\0", '', trim($v));
    return function_exists('mb_substr') ? mb_substr($v, 0, $max, 'UTF-8') : substr($v, 0, $max);
}

function symploke_form_enviar() {
    // La web de pruebas (GitHub Pages) y la definitiva pueden llamar desde el navegador.
    $origen = isset($_SERVER['HTTP_ORIGIN']) ? $_SERVER['HTTP_ORIGIN'] : '';
    if (in_array($origen, array('https://tupsicologoenmadrid.es', 'https://www.tupsicologoenmadrid.es', 'https://cdelatorre.github.io'), true)) {
        header('Access-Control-Allow-Origin: ' . $origen);
        header('Vary: Origin');
    }
    if ($_SERVER['REQUEST_METHOD'] !== 'POST') symploke_form_responder(false, 405);

    $nombre     = symploke_form_campo('nombre', 120);
    $contacto   = symploke_form_campo('contacto', 200);
    $mensaje    = symploke_form_campo('mensaje', 5000);
    $privacidad = isset($_POST['privacidad']);
    $trampa     = symploke_form_campo('web', 200);
    $inicio     = (int)symploke_form_campo('t', 20);
    $tipo       = symploke_form_campo('tipo', 20);

    // Robot: se responde «ok» para que no insista, pero no se envía nada.
    if ($trampa !== '') symploke_form_responder(true);
    if ($inicio > 0 && (microtime(true) * 1000 - $inicio) < 3000) symploke_form_responder(true);

    if ($nombre === '' || $contacto === '' || !$privacidad) symploke_form_responder(false, 422);
    $nombre   = preg_replace('/[\r\n\t]+/', ' ', $nombre);
    $contacto = preg_replace('/[\r\n\t]+/', ' ', $contacto);

    // Límite: como mucho 5 envíos por hora desde la misma conexión.
    $ip  = isset($_SERVER['REMOTE_ADDR']) ? $_SERVER['REMOTE_ADDR'] : '';
    $clave = 'symploke_lim_' . substr(hash('sha256', $ip . '|' . wp_salt()), 0, 32);
    $n = (int)get_transient($clave);
    if ($n >= 5) symploke_form_responder(false, 429);
    set_transient($clave, $n + 1, HOUR_IN_SECONDS);

    $cfg = symploke_form_cfg();
    if ($cfg['contrasena'] === '') symploke_form_responder(false, 500);

    $esCorreo = filter_var($contacto, FILTER_VALIDATE_EMAIL) !== false;
    $asunto = ($tipo === 'grupos' ? 'Grupos, talleres o charlas: ' : 'Nueva solicitud de cita: ') . $nombre;
    $cuerpo = "Nombre: $nombre\r\n"
            . "Teléfono o correo: $contacto\r\n\r\n"
            . "Mensaje:\r\n" . ($mensaje !== '' ? $mensaje : '(sin mensaje)') . "\r\n\r\n"
            . "--\r\nEnviado desde el formulario de contacto de tupsicologoenmadrid.es el "
            . date_i18n('d/m/Y \a \l\a\s H:i') . ".\r\n";

    $ok = symploke_form_smtp($cfg, $cfg['para'], $asunto, $cuerpo, $esCorreo ? $contacto : null, $error);
    symploke_form_responder($ok, $ok ? 200 : 502);
}

/* =========================  2. SMTP mínimo (SSL 465 o STARTTLS 587)  ========================= */
function symploke_form_cabecera($texto) { return '=?UTF-8?B?' . base64_encode($texto) . '?='; }

/* Si $para es null solo prueba a entrar (no envía nada). $error devuelve qué ha fallado (sin contraseña). */
function symploke_form_smtp($cfg, $para, $asunto, $cuerpo, $responderA, &$error) {
    $error = '';
    $host = $cfg['servidor'];
    $seguro = ($cfg['seguridad'] === 'ssl');
    if (gethostbyname($host) === $host) { $error = 'no existe ese servidor'; return false; }
    $ctx = stream_context_create(array('ssl' => array('verify_peer' => true, 'verify_peer_name' => true, 'peer_name' => $host)));
    $s = @stream_socket_client(($seguro ? 'ssl://' : 'tcp://') . $host . ':' . (int)$cfg['puerto'], $errno, $errstr, 12, STREAM_CLIENT_CONNECT, $ctx);
    if (!$s) { $error = "no conecta ($errno $errstr)"; return false; }
    stream_set_timeout($s, 12);

    $leer = function () use ($s) {
        $t = '';
        while (($l = fgets($s, 1024)) !== false) { $t .= $l; if (strlen($l) < 4 || $l[3] === ' ') break; }
        return $t;
    };
    $orden = function ($cmd, $espera, $etiqueta) use ($s, $leer, &$error) {
        if ($cmd !== null) fwrite($s, $cmd . "\r\n");
        $r = $leer();
        if (strpos($r, (string)$espera) !== 0) { $error = $etiqueta . ': ' . substr(trim($r), 0, 120); return false; }
        return true;
    };

    $yo = 'tupsicologoenmadrid.es';
    $ok = $orden(null, 220, 'saludo') && $orden("EHLO $yo", 250, 'EHLO');
    if ($ok && !$seguro) {
        $ok = $orden('STARTTLS', 220, 'STARTTLS');
        if ($ok && !@stream_socket_enable_crypto($s, true, STREAM_CRYPTO_METHOD_TLS_CLIENT)) { $error = 'falla el cifrado'; $ok = false; }
        $ok = $ok && $orden("EHLO $yo", 250, 'EHLO');
    }
    $ok = $ok && $orden('AUTH LOGIN', 334, 'AUTH')
              && $orden(base64_encode($cfg['usuario']), 334, 'usuario')
              && $orden(base64_encode($cfg['contrasena']), 235, 'usuario o contraseña');

    if ($ok && $para !== null) {
        $ok = $orden('MAIL FROM:<' . $cfg['remitente'] . '>', 250, 'MAIL FROM')
           && $orden('RCPT TO:<' . $para . '>', 250, 'RCPT TO')
           && $orden('DATA', 354, 'DATA');
        if ($ok) {
            $id = bin2hex(random_bytes(12)) . '@' . $yo;
            $cab = 'Date: ' . date('r') . "\r\n"
                 . 'From: ' . symploke_form_cabecera('Web Symploké') . ' <' . $cfg['remitente'] . ">\r\n"
                 . 'To: <' . $para . ">\r\n"
                 . ($responderA ? 'Reply-To: <' . $responderA . ">\r\n" : '')
                 . 'Subject: ' . symploke_form_cabecera($asunto) . "\r\n"
                 . "Message-ID: <$id>\r\nMIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n";
            $ok = $orden($cab . "\r\n" . chunk_split(base64_encode($cuerpo), 76, "\r\n") . '.', 250, 'envío');
        }
    }
    @fwrite($s, "QUIT\r\n");
    fclose($s);
    return $ok;
}

/* =========================  3. Página de ajustes (solo administradores)  ========================= */
add_action('admin_menu', function () {
    add_options_page('Formulario Symploké', 'Formulario Symploké', 'manage_options', 'symploke-formulario', 'symploke_form_pagina');
});

function symploke_form_pagina() {
    if (!current_user_can('manage_options')) return;
    $cfg = symploke_form_cfg();
    $aviso = '';
    $tabla = '';

    if ($_SERVER['REQUEST_METHOD'] === 'POST' && check_admin_referer('symploke_form')) {
        $accion = isset($_POST['accion']) ? sanitize_key($_POST['accion']) : '';
        // Guardar siempre lo escrito (la contraseña solo si se ha escrito algo).
        $cfg['servidor']  = sanitize_text_field(wp_unslash($_POST['servidor']));
        $cfg['puerto']    = (int)$_POST['puerto'];
        $cfg['seguridad'] = ($_POST['seguridad'] === 'starttls') ? 'starttls' : 'ssl';
        $cfg['usuario']   = sanitize_email(wp_unslash($_POST['usuario']));
        $cfg['remitente'] = $cfg['usuario'];
        $cfg['para']      = sanitize_email(wp_unslash($_POST['para']));
        $clave = isset($_POST['contrasena']) ? wp_unslash((string)$_POST['contrasena']) : '';
        if ($clave !== '') $cfg['contrasena'] = $clave;
        update_option(SYMPLOKE_FORM_OPCION, $cfg, false);
        $aviso = 'Guardado.';

        if ($accion === 'probar') {
            $cands = array(
                array($cfg['servidor'], $cfg['puerto'], $cfg['seguridad']),
                array('smtp.serviciodecorreo.es', 465, 'ssl'),
                array('smtp.serviciodecorreo.es', 587, 'starttls'),
                array('mail.tupsicologoenmadrid.es', 465, 'ssl'),
                array('mail.tupsicologoenmadrid.es', 587, 'starttls'),
                array('smtp.tupsicologoenmadrid.es', 465, 'ssl'),
                array('smtp.tupsicologoenmadrid.es', 587, 'starttls'),
            );
            $vistos = array();
            $filas = '';
            foreach ($cands as $c) {
                $k = implode('|', $c); if (isset($vistos[$k])) continue; $vistos[$k] = 1;
                $p = $cfg; $p['servidor'] = $c[0]; $p['puerto'] = $c[1]; $p['seguridad'] = $c[2];
                $err = '';
                $ok = symploke_form_smtp($p, null, '', '', null, $err);
                $filas .= '<tr><td>' . esc_html($c[0]) . '</td><td>' . (int)$c[1] . '</td><td>' . esc_html($c[2]) . '</td><td>'
                        . ($ok ? '<b style="color:#007A50">FUNCIONA</b>' : esc_html($err)) . '</td></tr>';
            }
            $tabla = '<h2>Resultado de la prueba (no se ha enviado nada)</h2><table class="widefat striped" style="max-width:900px"><thead><tr><th>Servidor</th><th>Puerto</th><th>Seguridad</th><th>Resultado</th></tr></thead><tbody>' . $filas . '</tbody></table>';
            $aviso = 'Prueba hecha. Si una línea dice FUNCIONA, pon ese servidor, puerto y seguridad arriba y guarda.';
        } elseif ($accion === 'enviar') {
            $err = '';
            $ok = symploke_form_smtp($cfg, $cfg['para'], 'Prueba del formulario de la web nueva', "Si lees esto, el formulario de la web nueva ya puede enviar correos.\r\n", null, $err);
            $aviso = $ok ? 'Correo de prueba enviado a ' . $cfg['para'] . '. Mira si ha llegado.' : 'No se ha podido enviar: ' . $err;
        }
    }

    echo '<div class="wrap"><h1>Formulario Symploké</h1>';
    echo '<p>Datos de la cuenta con la que la web envía los mensajes del formulario de contacto. La contraseña se guarda en este WordPress y no se muestra.</p>';
    if ($aviso) echo '<div class="notice notice-info"><p>' . esc_html($aviso) . '</p></div>';
    echo '<form method="post">';
    wp_nonce_field('symploke_form');
    echo '<table class="form-table">';
    echo '<tr><th>Servidor de correo (SMTP)</th><td><input name="servidor" class="regular-text" value="' . esc_attr($cfg['servidor']) . '"></td></tr>';
    echo '<tr><th>Puerto</th><td><input name="puerto" type="number" value="' . (int)$cfg['puerto'] . '"></td></tr>';
    echo '<tr><th>Seguridad</th><td><select name="seguridad"><option value="ssl"' . selected($cfg['seguridad'], 'ssl', false) . '>SSL (puerto 465)</option><option value="starttls"' . selected($cfg['seguridad'], 'starttls', false) . '>STARTTLS (puerto 587)</option></select></td></tr>';
    echo '<tr><th>Cuenta</th><td><input name="usuario" class="regular-text" value="' . esc_attr($cfg['usuario']) . '"></td></tr>';
    echo '<tr><th>Contraseña de la cuenta</th><td><input name="contrasena" type="password" class="regular-text" autocomplete="new-password" placeholder="' . ($cfg['contrasena'] !== '' ? '(guardada; escribe solo para cambiarla)' : 'escríbela aquí') . '"></td></tr>';
    echo '<tr><th>Adónde llegan los mensajes</th><td><input name="para" class="regular-text" value="' . esc_attr($cfg['para']) . '"></td></tr>';
    echo '</table><p>';
    echo '<button class="button button-primary" name="accion" value="guardar">Guardar</button> ';
    echo '<button class="button" name="accion" value="probar">Probar conexión (no envía nada)</button> ';
    echo '<button class="button" name="accion" value="enviar">Enviar un correo de prueba</button>';
    echo '</p></form>' . $tabla . '</div>';
}
