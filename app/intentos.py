"""Límite de intentos de inicio de sesión (HU-09).

Regla: tras ``MAX_FALLOS`` intentos fallidos consecutivos para un mismo correo,
ese correo queda bloqueado ``MINUTOS_BLOQUEO`` minutos, aunque la contraseña sea
correcta. Un inicio de sesión correcto reinicia el contador. Se usa el reloj de
la base de datos (NOW()) para no depender de la hora del servidor web.
"""
from .db import get_db

MAX_FALLOS = 5
MINUTOS_BLOQUEO = 10


def esta_bloqueado(correo):
    """True si el correo está bloqueado ahora. Si el bloqueo ya venció, reinicia el contador."""
    db = get_db()
    with db.cursor() as cursor:
        cursor.execute(
            "SELECT bloqueado_hasta > NOW() AS bloqueado, bloqueado_hasta IS NOT NULL AS tuvo_bloqueo "
            "FROM intentos_login WHERE correo = %s",
            (correo,),
        )
        fila = cursor.fetchone()
        if fila is None:
            return False
        if fila["bloqueado"]:
            return True
        if fila["tuvo_bloqueo"]:  # el bloqueo venció: empieza de nuevo con 5 intentos
            cursor.execute("DELETE FROM intentos_login WHERE correo = %s", (correo,))
            db.commit()
    return False


def registrar_fallo(correo):
    """Suma un intento fallido y, al llegar al límite, activa el bloqueo (operación atómica)."""
    db = get_db()
    with db.cursor() as cursor:
        cursor.execute(
            "INSERT INTO intentos_login (correo, fallos, ultimo_fallo) VALUES (%s, 1, NOW()) "
            "ON DUPLICATE KEY UPDATE fallos = fallos + 1, ultimo_fallo = NOW(), "
            "bloqueado_hasta = IF(fallos >= %s, NOW() + INTERVAL %s MINUTE, NULL)",
            (correo, MAX_FALLOS, MINUTOS_BLOQUEO),
        )
    db.commit()


def reiniciar(correo):
    """Borra el contador tras un inicio de sesión correcto."""
    db = get_db()
    with db.cursor() as cursor:
        cursor.execute("DELETE FROM intentos_login WHERE correo = %s", (correo,))
    db.commit()
