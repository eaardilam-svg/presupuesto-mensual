"""Páginas principales: inicio y panel de la persona autenticada."""
from flask import Blueprint, g, make_response, redirect, render_template, url_for

from .auth import login_required

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    return redirect(url_for("main.panel" if g.usuario else "auth.login"))


@bp.route("/panel")
@login_required
def panel():
    respuesta = make_response(render_template("panel.html"))
    # Evita que el navegador muestre el panel desde caché tras cerrar sesión.
    respuesta.headers["Cache-Control"] = "no-store"
    return respuesta
