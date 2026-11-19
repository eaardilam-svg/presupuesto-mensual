"""Registro y consulta de gastos mensuales (HU-05). Sigue el mismo patrón que ingresos."""
from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from . import fechas
from .auth import login_required
from .db import get_db
from .validaciones import validar_fecha, validar_monto

bp = Blueprint("gastos", __name__, url_prefix="/gastos")

CATEGORIAS = ["Alimentación", "Transporte", "Educación", "Vivienda", "Salud", "Ocio", "Otros"]


def crear_gasto(usuario_id, monto, fecha, categoria, descripcion):
    db = get_db()
    with db.cursor() as cursor:
        cursor.execute(
            "INSERT INTO gastos (usuario_id, monto, fecha, categoria, descripcion) VALUES (%s, %s, %s, %s, %s)",
            (usuario_id, monto, fecha, categoria, descripcion),
        )
    db.commit()


def listar_del_mes(usuario_id, anio, mes):
    """Gastos de una persona en un mes, del más reciente al más antiguo, y su total."""
    inicio, fin = fechas.rango_del_mes(anio, mes)
    with get_db().cursor() as cursor:
        cursor.execute(
            "SELECT id, monto, fecha, categoria, descripcion FROM gastos "
            "WHERE usuario_id = %s AND fecha >= %s AND fecha < %s "
            "ORDER BY fecha DESC, id DESC",
            (usuario_id, inicio, fin),
        )
        filas = cursor.fetchall()
        cursor.execute(
            "SELECT COALESCE(SUM(monto), 0) AS total FROM gastos "
            "WHERE usuario_id = %s AND fecha >= %s AND fecha < %s",
            (usuario_id, inicio, fin),
        )
        total = cursor.fetchone()["total"]
    return filas, total


def _mostrar(errores, valores, estado=200):
    hoy = fechas.hoy()
    filas, total = listar_del_mes(g.usuario["id"], hoy.year, hoy.month)
    return (
        render_template(
            "gastos.html",
            errores=errores,
            valores=valores,
            gastos=filas,
            total=total,
            categorias=CATEGORIAS,
            mes_nombre=fechas.nombre_mes(hoy.month),
            anio=hoy.year,
            hoy_iso=hoy.isoformat(),
        ),
        estado,
    )


@bp.route("", methods=("GET", "POST"))
@login_required
def index():
    if request.method == "GET":
        return _mostrar({}, {})

    valores = {k: request.form.get(k, "") for k in ("monto", "fecha", "categoria", "descripcion")}
    errores = {}
    monto, error = validar_monto(valores["monto"])
    if error:
        errores["monto"] = error
    fecha, error = validar_fecha(valores["fecha"])
    if error:
        errores["fecha"] = error
    if not valores["categoria"].strip():
        errores["categoria"] = "Selecciona una categoría."
    if errores:
        return _mostrar(errores, valores, 400)

    crear_gasto(g.usuario["id"], monto, fecha, valores["categoria"].strip(), valores["descripcion"].strip() or None)
    flash("Gasto registrado correctamente.", "exito")
    return redirect(url_for("gastos.index"))
