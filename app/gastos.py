"""Registro y consulta de gastos mensuales (HU-05). Sigue el mismo patrón que ingresos."""
from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from . import fechas
from .auth import login_required
from .db import get_db
from .validaciones import CATEGORIAS_GASTO, validar_gasto

bp = Blueprint("gastos", __name__, url_prefix="/gastos")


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
            categorias=CATEGORIAS_GASTO,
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
    errores, datos = validar_gasto(valores["monto"], valores["fecha"], valores["categoria"], valores["descripcion"])
    if errores:
        return _mostrar(errores, valores, 400)

    # El dueño del gasto SIEMPRE es la persona de la sesión; el formulario no puede cambiarlo.
    crear_gasto(g.usuario["id"], datos["monto"], datos["fecha"], datos["categoria"], datos["descripcion"])
    hoy = fechas.hoy()
    if (datos["fecha"].year, datos["fecha"].month) == (hoy.year, hoy.month):
        flash("Gasto registrado correctamente.", "exito")
    else:
        flash(
            "Gasto registrado correctamente. No aparece en la lista porque su fecha es de otro mes; "
            "el listado muestra solo el mes actual.",
            "aviso",
        )
    return redirect(url_for("gastos.index"))
