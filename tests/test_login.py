"""HU-03 — Inicio de sesión.

Criterios de aceptación que se comprueban aquí:
  1. El sistema valida las credenciales ingresadas contra la base de datos.
  2. Se muestra un mensaje de error claro cuando las credenciales son incorrectas.
  3. Al iniciar sesión correctamente, el usuario accede a su panel principal.
"""
import pytest

from app.db import get_db
from tests.helpers import crear_usuario, enviar_formulario, obtener_csrf

CORREO = "estudiante@example.com"
PASSWORD = "Clave12345"
MENSAJE_ERROR = "Correo o contraseña incorrectos."


@pytest.fixture
def usuario(app):
    crear_usuario(app, nombre="Laura Gómez Ríos", correo=CORREO, password=PASSWORD)


def iniciar_sesion(client, correo=CORREO, password=PASSWORD):
    return enviar_formulario(client, "/login", {"correo": correo, "password": password})


# ------------------------------------------------------------- formulario
def test_el_formulario_de_login_se_muestra(client):
    respuesta = client.get("/login")
    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200
    for campo in ('name="correo"', 'name="password"', 'name="csrf_token"'):
        assert campo in html


# ---------------------------------------- credenciales válidas (criterios 1 y 3)
def test_login_correcto_redirige_al_panel(client, usuario):
    respuesta = iniciar_sesion(client)
    assert respuesta.status_code == 302
    assert respuesta.headers["Location"].endswith("/panel")


def test_el_panel_muestra_los_datos_de_la_persona_autenticada(client, usuario):
    iniciar_sesion(client)
    respuesta = client.get("/panel")
    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200
    assert "¡Hola, Laura!" in html
    assert "Laura Gómez Ríos" in html
    assert CORREO in html


def test_login_acepta_el_correo_con_mayusculas_y_espacios(client, usuario):
    respuesta = iniciar_sesion(client, correo="  ESTUDIANTE@Example.COM ")
    assert respuesta.status_code == 302
    assert client.get("/panel").status_code == 200


def test_un_usuario_ya_autenticado_que_abre_el_login_va_al_panel(client, usuario):
    iniciar_sesion(client)
    respuesta = client.get("/login")
    assert respuesta.status_code == 302
    assert respuesta.headers["Location"].endswith("/panel")


def test_la_raiz_lleva_al_panel_si_hay_sesion(client, usuario):
    iniciar_sesion(client)
    assert client.get("/").headers["Location"].endswith("/panel")


# ------------------------------- credenciales inválidas (criterios 1 y 2)
def test_contrasena_incorrecta_muestra_mensaje_claro(client, usuario):
    respuesta = iniciar_sesion(client, password="ClaveEquivocada9")
    assert respuesta.status_code == 401
    assert MENSAJE_ERROR in respuesta.get_data(as_text=True)


def test_correo_inexistente_muestra_el_mismo_mensaje(client, usuario):
    respuesta = iniciar_sesion(client, correo="nadie@example.com")
    assert respuesta.status_code == 401
    assert MENSAJE_ERROR in respuesta.get_data(as_text=True)


def test_el_mensaje_no_revela_si_el_correo_existe(client, usuario):
    """Contraseña mala con correo real y correo falso deben ser indistinguibles."""
    con_correo_real = iniciar_sesion(client, password="mala-clave-1").get_data(as_text=True)
    con_correo_falso = iniciar_sesion(client, correo="falso@example.com", password="mala-clave-1").get_data(as_text=True)
    assert MENSAJE_ERROR in con_correo_real and MENSAJE_ERROR in con_correo_falso
    assert "no está registrado" not in con_correo_falso and "no existe" not in con_correo_falso


def test_login_fallido_no_crea_sesion(client, usuario):
    iniciar_sesion(client, password="ClaveEquivocada9")
    assert client.get("/panel").status_code == 302


def test_login_fallido_conserva_el_correo_pero_no_la_contrasena(client, usuario):
    respuesta = iniciar_sesion(client, password="ClaveEquivocada9")
    html = respuesta.get_data(as_text=True)
    assert f'value="{CORREO}"' in html
    assert "ClaveEquivocada9" not in html


@pytest.mark.parametrize(
    "datos, mensaje",
    [
        ({"correo": "", "password": PASSWORD}, "Ingresa tu correo electrónico"),
        ({"correo": CORREO, "password": ""}, "Ingresa tu contraseña"),
    ],
)
def test_campos_vacios_son_rechazados(client, usuario, datos, mensaje):
    respuesta = enviar_formulario(client, "/login", datos)
    assert respuesta.status_code == 400
    assert mensaje in respuesta.get_data(as_text=True)


def test_inyeccion_sql_en_el_login_no_permite_entrar(client, usuario):
    respuesta = iniciar_sesion(client, correo="' OR '1'='1' --", password="' OR '1'='1")
    assert respuesta.status_code == 401
    assert client.get("/panel").status_code == 302


# --------------------------------------------- manejo de sesión y panel
def test_el_panel_sin_sesion_redirige_al_login_con_aviso(client):
    respuesta = client.get("/panel")
    assert respuesta.status_code == 302
    assert respuesta.headers["Location"].endswith("/login")
    pagina = client.get("/login").get_data(as_text=True)
    assert "Inicia sesión para acceder a tu panel" in pagina


def test_cerrar_sesion_bloquea_de_nuevo_el_panel(client, usuario):
    iniciar_sesion(client)
    assert client.get("/panel").status_code == 200

    token = obtener_csrf(client, "/panel")
    respuesta = client.post("/logout", data={"csrf_token": token})
    assert respuesta.status_code == 302
    assert respuesta.headers["Location"].endswith("/login")
    assert client.get("/panel").status_code == 302


def test_cerrar_sesion_solo_funciona_por_post(client, usuario):
    iniciar_sesion(client)
    assert client.get("/logout").status_code == 405
    assert client.get("/panel").status_code == 200  # la sesión sigue viva


def test_cerrar_sesion_sin_token_csrf_es_rechazado(client, usuario):
    iniciar_sesion(client)
    respuesta = client.post("/logout", data={})
    assert respuesta.status_code == 400
    assert client.get("/panel").status_code == 200


def test_si_la_cuenta_se_elimina_la_sesion_deja_de_ser_valida(app, client, usuario):
    iniciar_sesion(client)
    with app.app_context():
        db = get_db()
        with db.cursor() as cursor:
            cursor.execute("DELETE FROM usuarios WHERE correo = %s", (CORREO,))
        db.commit()
    assert client.get("/panel").status_code == 302


def test_el_login_renueva_la_sesion_y_el_token_csrf(client, usuario):
    """Al iniciar sesión se descarta la sesión anterior (evita fijación de sesión)."""
    token_antes = obtener_csrf(client, "/login")
    client.post("/login", data={"correo": CORREO, "password": PASSWORD, "csrf_token": token_antes})
    token_despues = obtener_csrf(client, "/panel")
    assert token_antes != token_despues


def test_la_cookie_de_sesion_es_httponly_y_samesite(client, usuario):
    respuesta = iniciar_sesion(client)
    cookie = respuesta.headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie


def test_el_panel_no_se_guarda_en_cache_del_navegador(client, usuario):
    iniciar_sesion(client)
    assert client.get("/panel").headers["Cache-Control"] == "no-store"


# ------------------------------------------------------------- seguridad
def test_login_sin_token_csrf_es_rechazado(client, usuario):
    respuesta = enviar_formulario(client, "/login", {"correo": CORREO, "password": PASSWORD}, csrf=False)
    assert respuesta.status_code == 400
    assert client.get("/panel").status_code == 302


def test_el_hash_de_la_contrasena_nunca_se_muestra(client, usuario):
    iniciar_sesion(client)
    html = client.get("/panel").get_data(as_text=True)
    assert "scrypt:" not in html and "pbkdf2:" not in html and "password_hash" not in html


def test_el_nombre_del_usuario_se_escapa_en_el_panel(app, client):
    """Un nombre con HTML malicioso se muestra como texto, no se ejecuta (XSS)."""
    crear_usuario(app, nombre="<script>alert(1)</script> Ana", correo="xss@example.com", password=PASSWORD)
    iniciar_sesion(client, correo="xss@example.com")
    html = client.get("/panel").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


def test_flujo_completo_registro_login_panel_logout(client):
    """Recorre la demostración del sprint de principio a fin."""
    registro = enviar_formulario(
        client,
        "/registro",
        {"nombre": "Carlos Ruiz", "correo": "carlos@example.com", "password": "Flujo2026ok", "confirmacion": "Flujo2026ok"},
    )
    assert registro.status_code == 302 and registro.headers["Location"].endswith("/login")

    login = enviar_formulario(client, "/login", {"correo": "carlos@example.com", "password": "Flujo2026ok"})
    assert login.status_code == 302 and login.headers["Location"].endswith("/panel")
    assert "¡Hola, Carlos!" in client.get("/panel").get_data(as_text=True)

    salida = client.post("/logout", data={"csrf_token": obtener_csrf(client, "/panel")})
    assert salida.status_code == 302
    assert client.get("/panel").status_code == 302
