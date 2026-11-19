"""Medidas de seguridad transversales: protección CSRF y cabeceras HTTP."""
import hmac
import secrets

from flask import abort, request, session


def token_csrf():
    """Devuelve el token CSRF de la sesión actual (lo crea si no existe)."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def verificar_csrf():
    """Rechaza (400) cualquier POST que no traiga el token CSRF correcto."""
    if request.method != "POST":
        return
    esperado = session.get("csrf_token", "")
    recibido = request.form.get("csrf_token", "")
    # compare_digest exige bytes cuando hay caracteres no ASCII
    if not esperado or not hmac.compare_digest(esperado.encode(), recibido.encode()):
        abort(400)


def agregar_cabeceras(respuesta):
    respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
    respuesta.headers.setdefault("X-Frame-Options", "DENY")
    respuesta.headers.setdefault("Referrer-Policy", "same-origin")
    respuesta.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; form-action 'self'",
    )
    return respuesta


def init_app(app):
    app.before_request(verificar_csrf)
    app.after_request(agregar_cabeceras)
    app.jinja_env.globals["csrf_token"] = token_csrf
