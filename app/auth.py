"""Registro, inicio y cierre de sesión (HU-02 y HU-03)."""
import functools

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from . import intentos, usuarios
from .validaciones import normalizar_correo, validar_registro

bp = Blueprint("auth", __name__)

# Hash de una contraseña inexistente. Se compara cuando el correo no está
# registrado para que la respuesta tarde lo mismo y no se pueda descubrir qué
# correos existen midiendo tiempos.
_HASH_FICTICIO = generate_password_hash("contraseña-ficticia-que-nadie-usa-1")

MENSAJE_BLOQUEO = "Demasiados intentos fallidos. Por seguridad, espera unos minutos antes de volver a intentarlo."


@bp.before_app_request
def cargar_usuario():
    """Deja en ``g.usuario`` a la persona autenticada (o None)."""
    g.usuario = None
    if request.endpoint == "static":
        return
    usuario_id = session.get("usuario_id")
    if usuario_id:
        g.usuario = usuarios.obtener_por_id(usuario_id)
        if g.usuario is None:  # la cuenta ya no existe
            session.clear()


def login_required(vista):
    """Protege una vista: si no hay sesión, redirige al inicio de sesión."""

    @functools.wraps(vista)
    def vista_protegida(**kwargs):
        if g.usuario is None:
            flash("Inicia sesión para acceder a tu panel.", "aviso")
            return redirect(url_for("auth.login"))
        return vista(**kwargs)

    return vista_protegida


@bp.route("/registro", methods=("GET", "POST"))
def registro():
    if g.usuario:
        return redirect(url_for("main.panel"))
    if request.method == "GET":
        return render_template("registro.html", errores={}, valores={})

    errores, datos = validar_registro(
        request.form.get("nombre"),
        request.form.get("correo"),
        request.form.get("password"),
        request.form.get("confirmacion"),
    )
    if errores:
        return render_template("registro.html", errores=errores, valores=datos), 400

    try:
        usuarios.crear_usuario(
            datos["nombre"], datos["correo"], generate_password_hash(request.form["password"])
        )
    except usuarios.CorreoDuplicado:
        errores["correo"] = "Este correo ya está registrado. Inicia sesión o usa otro correo."
        return render_template("registro.html", errores=errores, valores=datos), 409

    flash("Tu cuenta fue creada correctamente. Ahora puedes iniciar sesión.", "exito")
    return redirect(url_for("auth.login"))


@bp.route("/login", methods=("GET", "POST"))
def login():
    if g.usuario:
        return redirect(url_for("main.panel"))
    if request.method == "GET":
        return render_template("login.html", errores={}, valores={}, error_general=None)

    correo = normalizar_correo(request.form.get("correo"))
    password = request.form.get("password") or ""

    errores = {}
    if not correo:
        errores["correo"] = "Ingresa tu correo electrónico."
    if not password:
        errores["password"] = "Ingresa tu contraseña."
    if errores:
        return render_template("login.html", errores=errores, valores={"correo": correo}, error_general=None), 400

    # HU-09: el mismo mensaje se muestra exista o no el correo, y no se revisa la contraseña.
    if intentos.esta_bloqueado(correo):
        return (
            render_template(
                "login.html",
                errores={},
                valores={"correo": correo},
                error_general=MENSAJE_BLOQUEO,
            ),
            429,
        )

    usuario = usuarios.obtener_por_correo(correo)
    hash_guardado = usuario["password_hash"] if usuario else _HASH_FICTICIO
    contrasena_correcta = check_password_hash(hash_guardado, password)

    if usuario is None or not contrasena_correcta:
        intentos.registrar_fallo(correo)
        # Mensaje genérico: no revela si el correo existe o no.
        return (
            render_template(
                "login.html",
                errores={},
                valores={"correo": correo},
                error_general="Correo o contraseña incorrectos.",
            ),
            401,
        )

    intentos.reiniciar(correo)
    session.clear()  # descarta cualquier sesión previa antes de iniciar la nueva
    session["usuario_id"] = usuario["id"]
    session.permanent = True
    return redirect(url_for("main.panel"))


@bp.route("/logout", methods=("POST",))
def logout():
    session.clear()
    flash("Cerraste sesión correctamente.", "exito")
    return redirect(url_for("auth.login"))
