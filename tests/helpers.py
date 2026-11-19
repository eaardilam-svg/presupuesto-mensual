"""Funciones de apoyo compartidas por las pruebas."""
import re

from werkzeug.security import generate_password_hash

from app import usuarios


def obtener_csrf(client, url):
    """Pide un formulario y devuelve el token CSRF que trae."""
    html = client.get(url).get_data(as_text=True)
    coincidencia = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert coincidencia, f"No se encontró el token CSRF en {url}"
    return coincidencia.group(1)


def enviar_formulario(client, url, datos, csrf=True):
    """Envía un formulario por POST, agregando el token CSRF salvo que se pida lo contrario."""
    datos = dict(datos)
    if csrf:
        datos["csrf_token"] = obtener_csrf(client, url)
    return client.post(url, data=datos)


def crear_usuario(app, nombre="Estudiante Prueba", correo="estudiante@example.com", password="Clave12345"):
    """Crea un usuario directamente en la base de datos de pruebas y devuelve su id."""
    with app.app_context():
        return usuarios.crear_usuario(nombre, correo, generate_password_hash(password))


def contar_usuarios(app):
    with app.app_context():
        from app.db import get_db

        with get_db().cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM usuarios")
            return cursor.fetchone()["total"]


def obtener_usuario(app, correo):
    with app.app_context():
        return usuarios.obtener_por_correo(correo)
