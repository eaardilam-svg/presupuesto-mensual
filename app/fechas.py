"""Utilidades de fecha. El "mes actual" se calcula con la hora de Colombia (UTC-5)."""
from datetime import date, datetime, timedelta, timezone

# Colombia no usa horario de verano, así que un desfase fijo de -5 horas es exacto.
ZONA_COLOMBIA = timezone(timedelta(hours=-5))

MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]


def hoy():
    """Fecha de hoy en Colombia (las pruebas la sustituyen para fijar el mes)."""
    return datetime.now(ZONA_COLOMBIA).date()


def rango_del_mes(anio, mes):
    """Devuelve (primer día del mes, primer día del mes siguiente)."""
    inicio = date(anio, mes, 1)
    fin = date(anio + 1, 1, 1) if mes == 12 else date(anio, mes + 1, 1)
    return inicio, fin


def nombre_mes(mes):
    return MESES[mes - 1]
