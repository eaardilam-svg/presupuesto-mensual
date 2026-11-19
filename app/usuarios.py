"""Acceso a datos de la tabla ``usuarios``. Todas las consultas están parametrizadas."""
import pymysql

from .db import get_db

ERROR_ENTRADA_DUPLICADA = 1062


class CorreoDuplicado(Exception):
    """Se intentó registrar un correo que ya existe."""


def crear_usuario(nombre, correo, password_hash):
    """Inserta un usuario y devuelve su id. Lanza CorreoDuplicado si el correo ya existe."""
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute(
                "INSERT INTO usuarios (nombre, correo, password_hash) VALUES (%s, %s, %s)",
                (nombre, correo, password_hash),
            )
            nuevo_id = cursor.lastrowid
        db.commit()
        return nuevo_id
    except pymysql.err.IntegrityError as error:
        db.rollback()
        if error.args and error.args[0] == ERROR_ENTRADA_DUPLICADA:
            raise CorreoDuplicado(correo) from error
        raise


def obtener_por_correo(correo):
    with get_db().cursor() as cursor:
        cursor.execute(
            "SELECT id, nombre, correo, password_hash, fecha_registro FROM usuarios WHERE correo = %s",
            (correo,),
        )
        return cursor.fetchone()


def obtener_por_id(usuario_id):
    with get_db().cursor() as cursor:
        cursor.execute(
            "SELECT id, nombre, correo, fecha_registro FROM usuarios WHERE id = %s",
            (usuario_id,),
        )
        return cursor.fetchone()
