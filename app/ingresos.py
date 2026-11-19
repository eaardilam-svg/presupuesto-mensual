"""Registro y consulta de ingresos mensuales (HU-04)."""
from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from . import fechas
from .auth import login_required
from .db import get_db
from .validaciones import validar_ingreso

bp = Blueprint("ingresos", __name__, url_prefix="/ingresos")


def crear_ingreso(usuario_id, monto, fecha, concepto):
    db = get_db()
    with db.cursor() as cursor:
        cursor.execute(
            "INSERT INTO ingresos (usuario_id, monto, fecha, concepto) VALUES (%s, %s, %s, %s)",
            (usuario_id, monto, fecha, concepto),
        )
    db.commit()


def listar_del_mes(usuario_id, anio, mes):
    """Ingresos de una persona en un mes, del más reciente al más antiguo, y su total."""
    inicio, fin = fechas.rango_del_mes(anio, mes)
    with get_db().cursor() as cursor:
        cursor.execute(
            "SELECT id, monto, fecha, concepto FROM ingresos "
            "WHERE usuario_id = %s AND fecha >= %s AND fecha < %s "
            "ORDER BY fecha DESC, id DESC",
            (usuario_id, inicio, fin),
        )
        filas = cursor.fetchall()
        cursor.execute(
            "SELECT COALESCE(SUM(monto), 0) AS total FROM ingresos "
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
            "ingresos.html",
            errores=errores,
            valores=valores,
            ingresos=filas,
            total=total,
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

    valores = {k: request.form.get(k, "") for k in ("monto", "fecha", "concepto")}
    errores, datos = validar_ingreso(valores["monto"], valores["fecha"], valores["concepto"])
    if errores:
        return _mostrar(errores, valores, 400)

    # El dueño del ingreso SIEMPRE es la persona de la sesión; el formulario no puede cambiarlo.
    crear_ingreso(g.usuario["id"], datos["monto"], datos["fecha"], datos["concepto"])
    hoy = fechas.hoy()
    if (datos["fecha"].year, datos["fecha"].month) == (hoy.year, hoy.month):
        flash("Ingreso registrado correctamente.", "exito")
    else:
        flash(
            "Ingreso registrado correctamente. No aparece en la lista porque su fecha es de otro mes; "
            "el listado muestra solo el mes actual.",
            "aviso",
        )
    return redirect(url_for("ingresos.index"))
