"""Formato de cifras para mostrar en pantalla."""
from decimal import Decimal


def moneda(valor):
    """Pesos colombianos: ``$ 1.500.000`` o ``$ 1.500.000,50`` (punto de miles, coma decimal)."""
    valor = Decimal(valor or 0)
    texto = f"{abs(valor):,.2f}"  # 1,500,000.50
    entero, decimales = texto.split(".")
    entero = entero.replace(",", ".")
    if decimales != "00":
        entero = f"{entero},{decimales}"
    return f"{'-' if valor < 0 else ''}$ {entero}"
