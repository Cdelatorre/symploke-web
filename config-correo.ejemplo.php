<?php
/*
 * MODELO de config-correo.php (el formulario de contacto lo usa a través de enviar.php).
 *
 * En el servidor: copiar este archivo como «config-correo.php», junto a enviar.php,
 * y escribir la contraseña de info@tupsicologoenmadrid.es. Esa contraseña la escribe
 * solo Daniel, directamente en el servidor: nunca en el chat ni en git.
 * config-correo.php está en .gitignore porque el repositorio es público.
 *
 * Al ser .php, si alguien abre la dirección en el navegador ve una página en blanco,
 * no la contraseña.
 */
return array(
    // Cuenta con la que se envía (la del dominio).
    'servidor'   => 'smtp.serviciodecorreo.es',   // COMPROBAR con el proveedor del correo (MX = mx.serviciodecorreo.es)
    'puerto'     => 465,                          // 465 con 'ssl'  ·  587 con 'starttls'
    'seguridad'  => 'ssl',
    'usuario'    => 'info@tupsicologoenmadrid.es',
    'contrasena' => 'ESCRIBIR_AQUI_EN_EL_SERVIDOR',
    'remitente'  => 'info@tupsicologoenmadrid.es',

    // Adónde llegan los mensajes (decidido 2026-11-30: a info@, que ya está asociado a su Gmail).
    'para'       => 'info@tupsicologoenmadrid.es',

    // Texto al azar cualquiera; solo sirve para no guardar las IP tal cual en el límite de envíos.
    'clave_limite' => 'cambiar-por-un-texto-largo-al-azar',
);
