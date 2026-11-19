"""HU-02 — Registro de usuario.

Criterios de aceptación que se comprueban aquí:
  1. El formulario de registro valida los campos obligatorios.
  2. El sistema rechaza correos electrónicos ya registrados.
  3. La contraseña se almacena cifrada en la base de datos.
"""
import pytest
from werkzeug.security import check_password_hash

from app.db import get_db
from tests.helpers import contar_usuarios, crear_usuario, enviar_formulario, obtener_csrf, obtener_usuario

DATOS_VALIDOS = {
    "nombre": "María Fernanda Pérez",
    "correo": "maria@example.com",
    "password": "Segura2026",
    "confirmacion": "Segura2026",
}


def registrar(client, **cambios):
    return enviar_formulario(client, "/registro", {**DATOS_VALIDOS, **cambios})


# ------------------------------------------------------------- formulario
def test_el_formulario_de_registro_se_muestra(client):
    respuesta = client.get("/registro")
    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200
    for campo in ('name="nombre"', 'name="correo"', 'name="password"', 'name="confirmacion"', 'name="csrf_token"'):
        assert campo in html


def test_la_pagina_de_inicio_lleva_al_login_si_no_hay_sesion(client):
    respuesta = client.get("/")
    assert respuesta.status_code == 302
    assert respuesta.headers["Location"].endswith("/login")


# ---------------------------------------------------------- registro exitoso
def test_registro_exitoso_crea_el_usuario_y_redirige_al_login(app, client):
    respuesta = registrar(client)
    assert respuesta.status_code == 302
    assert respuesta.headers["Location"].endswith("/login")

    usuario = obtener_usuario(app, "maria@example.com")
    assert usuario is not None
    assert usuario["nombre"] == "María Fernanda Pérez"


def test_tras_registrarse_el_login_muestra_mensaje_de_exito(client):
    respuesta = registrar(client)
    pagina = client.get(respuesta.headers["Location"]).get_data(as_text=True)
    assert "Tu cuenta fue creada correctamente" in pagina


def test_registro_no_inicia_sesion_automaticamente(client):
    registrar(client)
    assert client.get("/panel").status_code == 302  # sigue sin acceso al panel


# -------------------------------------------- contraseña cifrada (criterio 3)
def test_la_contrasena_se_guarda_cifrada(app, client):
    registrar(client)
    guardado = obtener_usuario(app, "maria@example.com")["password_hash"]

    assert guardado != DATOS_VALIDOS["password"]
    assert DATOS_VALIDOS["password"] not in guardado
    assert guardado.startswith(("scrypt:", "pbkdf2:"))
    assert check_password_hash(guardado, DATOS_VALIDOS["password"])


def test_dos_usuarios_con_la_misma_contrasena_tienen_hashes_distintos(app, client):
    registrar(client)
    registrar(client, correo="otra@example.com", nombre="Otra Persona")
    hash_uno = obtener_usuario(app, "maria@example.com")["password_hash"]
    hash_dos = obtener_usuario(app, "otra@example.com")["password_hash"]
    assert hash_uno != hash_dos  # cada hash lleva su propia sal


# ------------------------------------------ campos obligatorios (criterio 1)
@pytest.mark.parametrize(
    "campo, mensaje",
    [
        ("nombre", "Ingresa tu nombre completo"),
        ("correo", "Ingresa tu correo electrónico"),
        ("password", "Ingresa una contraseña"),
    ],
)
def test_campos_obligatorios_vacios_son_rechazados(app, client, campo, mensaje):
    respuesta = registrar(client, **{campo: ""})
    assert respuesta.status_code == 400
    assert mensaje in respuesta.get_data(as_text=True)
    assert contar_usuarios(app) == 0


def test_todos_los_campos_vacios_muestran_todos_los_errores(app, client):
    respuesta = enviar_formulario(client, "/registro", {"nombre": "", "correo": "", "password": "", "confirmacion": ""})
    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 400
    assert "Ingresa tu nombre completo" in html
    assert "Ingresa tu correo electrónico" in html
    assert "Ingresa una contraseña" in html
    assert contar_usuarios(app) == 0


def test_nombre_solo_con_espacios_es_rechazado(app, client):
    respuesta = registrar(client, nombre="     ")
    assert respuesta.status_code == 400
    assert contar_usuarios(app) == 0


@pytest.mark.parametrize("correo", ["sin-arroba.com", "dos@@example.com", "usuario@sinpunto", "con espacio@example.com", "@example.com"])
def test_correos_con_formato_invalido_son_rechazados(app, client, correo):
    respuesta = registrar(client, correo=correo)
    assert respuesta.status_code == 400
    assert "correo electrónico válido" in respuesta.get_data(as_text=True)
    assert contar_usuarios(app) == 0


@pytest.mark.parametrize(
    "password, mensaje",
    [
        ("Ab1", "al menos 8 caracteres"),
        ("soloLetrasAqui", "al menos una letra y un número"),
        ("123456789012", "al menos una letra y un número"),
    ],
)
def test_contrasenas_debiles_son_rechazadas(app, client, password, mensaje):
    respuesta = registrar(client, password=password, confirmacion=password)
    assert respuesta.status_code == 400
    assert mensaje in respuesta.get_data(as_text=True)
    assert contar_usuarios(app) == 0


def test_contrasenas_que_no_coinciden_son_rechazadas(app, client):
    respuesta = registrar(client, confirmacion="OtraDistinta1")
    assert respuesta.status_code == 400
    assert "Las contraseñas no coinciden" in respuesta.get_data(as_text=True)
    assert contar_usuarios(app) == 0


def test_nombre_demasiado_largo_es_rechazado(app, client):
    respuesta = registrar(client, nombre="A" * 101)
    assert respuesta.status_code == 400
    assert contar_usuarios(app) == 0


def test_al_fallar_se_conservan_nombre_y_correo_pero_no_la_contrasena(client):
    respuesta = registrar(client, password="corta", confirmacion="corta")
    html = respuesta.get_data(as_text=True)
    assert 'value="María Fernanda Pérez"' in html
    assert 'value="maria@example.com"' in html
    assert "corta" not in html.replace("al menos 8 caracteres", "")  # la contraseña no vuelve al HTML


# ---------------------------------------- correo duplicado (criterio 2)
def test_correo_ya_registrado_es_rechazado(app, client):
    crear_usuario(app, correo="maria@example.com")
    respuesta = registrar(client)
    assert respuesta.status_code == 409
    assert "Este correo ya está registrado" in respuesta.get_data(as_text=True)
    assert contar_usuarios(app) == 1


def test_correo_duplicado_se_detecta_sin_importar_mayusculas_ni_espacios(app, client):
    crear_usuario(app, correo="maria@example.com")
    respuesta = registrar(client, correo="  MARIA@Example.COM ")
    assert respuesta.status_code == 409
    assert contar_usuarios(app) == 1


def test_el_correo_se_guarda_en_minusculas_y_sin_espacios(app, client):
    registrar(client, correo="  Maria.Perez@Example.COM  ")
    assert obtener_usuario(app, "maria.perez@example.com") is not None


# ------------------------------------------------------------- seguridad
def test_registro_sin_token_csrf_es_rechazado(app, client):
    respuesta = enviar_formulario(client, "/registro", DATOS_VALIDOS, csrf=False)
    assert respuesta.status_code == 400
    assert contar_usuarios(app) == 0


def test_registro_con_token_csrf_falso_es_rechazado(app, client):
    obtener_csrf(client, "/registro")  # crea la sesión con su token real
    respuesta = client.post("/registro", data={**DATOS_VALIDOS, "csrf_token": "token-inventado"})
    assert respuesta.status_code == 400
    assert contar_usuarios(app) == 0


def test_inyeccion_sql_en_el_nombre_se_guarda_como_texto_y_no_se_ejecuta(app, client):
    intento = "x'); DROP TABLE usuarios;--"
    respuesta = registrar(client, nombre=intento)
    assert respuesta.status_code == 302  # es un texto válido: se guarda tal cual
    with app.app_context():
        with get_db().cursor() as cursor:
            cursor.execute("SELECT nombre FROM usuarios")
            assert cursor.fetchone()["nombre"] == intento  # la tabla sigue existiendo


def test_inyeccion_sql_en_el_correo_es_rechazada_por_formato(app, client):
    respuesta = registrar(client, correo="' OR '1'='1")
    assert respuesta.status_code == 400
    assert contar_usuarios(app) == 0


def test_las_respuestas_incluyen_cabeceras_de_seguridad(client):
    cabeceras = client.get("/registro").headers
    assert cabeceras["X-Content-Type-Options"] == "nosniff"
    assert cabeceras["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in cabeceras["Content-Security-Policy"]
