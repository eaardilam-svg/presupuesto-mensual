"""Validación de los datos que llegan desde los formularios.

La validación del servidor es la que manda: el JavaScript del navegador solo
ayuda a la persona usuaria, pero nunca se confía en él.
"""
import re

LARGO_NOMBRE_MIN = 2
LARGO_NOMBRE_MAX = 100
LARGO_CORREO_MAX = 150
LARGO_PASSWORD_MIN = 8
LARGO_PASSWORD_MAX = 128

_PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalizar_correo(correo):
    """Quita espacios y pasa a minúsculas para comparar correos de forma consistente."""
    return (correo or "").strip().lower()


def validar_registro(nombre, correo, password, confirmacion):
    """Valida el formulario de registro.

    Devuelve ``(errores, datos)``: ``errores`` es un diccionario campo -> mensaje
    (vacío si todo está bien) y ``datos`` contiene nombre y correo ya normalizados.
    """
    nombre = " ".join((nombre or "").split())  # quita espacios sobrantes
    correo = normalizar_correo(correo)
    password = password or ""
    confirmacion = confirmacion or ""
    errores = {}

    if not nombre:
        errores["nombre"] = "Ingresa tu nombre completo."
    elif len(nombre) < LARGO_NOMBRE_MIN:
        errores["nombre"] = f"El nombre debe tener al menos {LARGO_NOMBRE_MIN} caracteres."
    elif len(nombre) > LARGO_NOMBRE_MAX:
        errores["nombre"] = f"El nombre no puede superar {LARGO_NOMBRE_MAX} caracteres."

    if not correo:
        errores["correo"] = "Ingresa tu correo electrónico."
    elif len(correo) > LARGO_CORREO_MAX:
        errores["correo"] = f"El correo no puede superar {LARGO_CORREO_MAX} caracteres."
    elif not _PATRON_CORREO.match(correo):
        errores["correo"] = "Ingresa un correo electrónico válido, por ejemplo nombre@dominio.com."

    if not password:
        errores["password"] = "Ingresa una contraseña."
    elif len(password) < LARGO_PASSWORD_MIN:
        errores["password"] = f"La contraseña debe tener al menos {LARGO_PASSWORD_MIN} caracteres."
    elif len(password) > LARGO_PASSWORD_MAX:
        errores["password"] = f"La contraseña no puede superar {LARGO_PASSWORD_MAX} caracteres."
    elif not any(c.isalpha() for c in password) or not any(c.isdecimal() for c in password):
        errores["password"] = "La contraseña debe combinar al menos una letra y un número."

    if "password" not in errores and password != confirmacion:
        errores["confirmacion"] = "Las contraseñas no coinciden."
    elif not confirmacion and "password" not in errores:
        errores["confirmacion"] = "Confirma tu contraseña."

    return errores, {"nombre": nombre, "correo": correo}
