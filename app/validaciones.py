"""Validación de los datos que llegan desde los formularios.

La validación del servidor es la que manda: el JavaScript del navegador solo
ayuda a la persona usuaria, pero nunca se confía en él.
"""
import re
from datetime import date
from decimal import Decimal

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


# ---------------------------------------------------------------------------
# Ingresos y gastos (Sprint 2)
# ---------------------------------------------------------------------------
LARGO_CONCEPTO_MAX = 150
MONTO_MAXIMO = Decimal("9999999999.99")  # límite de DECIMAL(12,2)
ANIO_MIN, ANIO_MAX = 2000, 2100

_PATRON_MONTO = re.compile(r"^[0-9]+([.,][0-9]{1,2})?$")
_PATRON_FECHA = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")


def validar_monto(texto):
    """Devuelve ``(monto, error)``. El monto se escribe solo con números (ej. 500000 o 500000,50)."""
    texto = (texto or "").strip()
    if not texto:
        return None, "Ingresa el monto."
    if texto.startswith("-"):
        return None, "El monto debe ser mayor que 0."
    if not _PATRON_MONTO.match(texto):
        return None, "Escribe el monto solo con números, sin puntos de miles ni símbolos. Ejemplo: 500000 o 500000,50."
    monto = Decimal(texto.replace(",", "."))
    if monto <= 0:
        return None, "El monto debe ser mayor que 0."
    if monto > MONTO_MAXIMO:
        return None, "El monto es demasiado grande."
    return monto, None


def validar_fecha(texto):
    """Devuelve ``(fecha, error)``. Formato esperado: AAAA-MM-DD (el que envía el campo de fecha)."""
    texto = (texto or "").strip()
    if not texto:
        return None, "Selecciona la fecha."
    if not _PATRON_FECHA.match(texto):
        return None, "La fecha no es válida."
    try:
        fecha = date.fromisoformat(texto)
    except ValueError:
        return None, "La fecha no es válida."
    if not ANIO_MIN <= fecha.year <= ANIO_MAX:
        return None, f"La fecha debe estar entre los años {ANIO_MIN} y {ANIO_MAX}."
    return fecha, None


def validar_texto(texto, etiqueta, maximo=LARGO_CONCEPTO_MAX):
    """Devuelve ``(texto_limpio, error)`` para un campo de texto obligatorio."""
    limpio = " ".join((texto or "").split())
    if not limpio:
        return None, f"Ingresa {etiqueta}."
    if len(limpio) > maximo:
        return None, f"El texto no puede superar {maximo} caracteres."
    return limpio, None


def validar_ingreso(monto, fecha, concepto):
    """Valida el formulario de ingresos. Devuelve ``(errores, datos)``."""
    errores, datos = {}, {}
    datos["monto"], error = validar_monto(monto)
    if error:
        errores["monto"] = error
    datos["fecha"], error = validar_fecha(fecha)
    if error:
        errores["fecha"] = error
    datos["concepto"], error = validar_texto(concepto, "el concepto del ingreso")
    if error:
        errores["concepto"] = error
    return errores, datos


# Categorías de gasto permitidas (HU-05). Es la única fuente: el formulario y la validación la usan.
CATEGORIAS_GASTO = ["Alimentación", "Transporte", "Educación", "Vivienda", "Salud", "Ocio", "Otros"]
LARGO_DESCRIPCION_MAX = 150


def validar_gasto(monto, fecha, categoria, descripcion):
    """Valida el formulario de gastos. Devuelve ``(errores, datos)``.

    La categoría debe ser exactamente una de ``CATEGORIAS_GASTO``; la descripción es opcional.
    """
    errores, datos = {}, {}
    datos["monto"], error = validar_monto(monto)
    if error:
        errores["monto"] = error
    datos["fecha"], error = validar_fecha(fecha)
    if error:
        errores["fecha"] = error
    categoria = (categoria or "").strip()
    if not categoria:
        errores["categoria"] = "Selecciona una categoría."
    elif categoria not in CATEGORIAS_GASTO:
        errores["categoria"] = "Selecciona una de las categorías de la lista."
    datos["categoria"] = categoria
    descripcion = " ".join((descripcion or "").split())
    if len(descripcion) > LARGO_DESCRIPCION_MAX:
        errores["descripcion"] = f"La descripción no puede superar {LARGO_DESCRIPCION_MAX} caracteres."
    datos["descripcion"] = descripcion or None
    return errores, datos
