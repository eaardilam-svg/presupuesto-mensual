"""Pruebas de HU-09: límite de intentos de inicio de sesión.

Criterios de aceptación (CA) que se comprueban aquí:
  CA1. Tras 5 intentos fallidos consecutivos para un mismo correo, el siguiente se rechaza
       10 minutos aunque la contraseña sea correcta.
  CA2. El mensaje de bloqueo es el mismo exista o no el correo.
  CA3. Un inicio de sesión correcto antes del límite reinicia el contador.
  CA4. Pasado el tiempo de bloqueo, el usuario puede iniciar sesión de nuevo.
  CA5. Cada regla tiene su prueba y la suite completa sigue aprobada.
"""
import pytest

from app import intentos
from app.auth import MENSAJE_BLOQUEO
from app.db import get_db
from tests.helpers import crear_usuario, enviar_formulario

CORREO = "estudiante@example.com"
CLAVE = "Clave12345"
MENSAJE_ERROR = "Correo o contraseña incorrectos."


@pytest.fixture
def usuario(app):
    return crear_usuario(app, correo=CORREO, password=CLAVE)


def intentar(client, correo=CORREO, password=CLAVE):
    return enviar_formulario(client, "/login", {"correo": correo, "password": password})


def fallar(client, veces, correo=CORREO):
    return [intentar(client, correo, "ClaveEquivocada1") for _ in range(veces)]


def fila_intentos(app, correo=CORREO):
    with app.app_context():
        with get_db().cursor() as cursor:
            cursor.execute("SELECT * FROM intentos_login WHERE correo = %s", (correo,))
            return cursor.fetchone()


def vencer_bloqueo(app, correo=CORREO):
    """Simula el paso de 11 minutos moviendo el bloqueo al pasado (sin esperar de verdad)."""
    with app.app_context():
        db = get_db()
        with db.cursor() as cursor:
            cursor.execute(
                "UPDATE intentos_login SET bloqueado_hasta = NOW() - INTERVAL 1 MINUTE WHERE correo = %s", (correo,)
            )
        db.commit()


# ---------- CA1: bloqueo al quinto fallo, aunque la contraseña sea correcta ----------
def test_ca1_los_primeros_cuatro_fallos_no_bloquean(client, usuario):
    for respuesta in fallar(client, 4):
        assert respuesta.status_code == 401
        assert MENSAJE_ERROR in respuesta.get_data(as_text=True)


def test_ca1_el_quinto_fallo_activa_el_bloqueo(client, usuario, app):
    respuestas = fallar(client, 5)
    assert respuestas[-1].status_code == 401  # el quinto intento aún se evalúa
    assert fila_intentos(app)["bloqueado_hasta"] is not None


def test_ca1_sexto_intento_con_clave_correcta_se_rechaza(client, usuario):
    fallar(client, 5)
    respuesta = intentar(client)  # contraseña correcta
    assert respuesta.status_code == 429
    assert MENSAJE_BLOQUEO in respuesta.get_data(as_text=True)


def test_ca1_bloqueado_no_se_crea_sesion(client, usuario):
    fallar(client, 5)
    intentar(client)
    assert client.get("/panel").status_code == 302  # sigue sin acceso al panel


def test_ca1_el_bloqueo_dura_diez_minutos(client, usuario, app):
    fallar(client, 5)
    with app.app_context():
        with get_db().cursor() as cursor:
            cursor.execute(
                "SELECT TIMESTAMPDIFF(SECOND, NOW(), bloqueado_hasta) AS segundos FROM intentos_login WHERE correo = %s",
                (CORREO,),
            )
            segundos = cursor.fetchone()["segundos"]
    assert intentos.MINUTOS_BLOQUEO == 10
    assert 590 <= segundos <= 600


def test_ca1_intentos_bloqueados_no_extienden_el_bloqueo(client, usuario, app):
    fallar(client, 5)
    antes = fila_intentos(app)["bloqueado_hasta"]
    intentar(client)
    intentar(client, password="otra")
    assert fila_intentos(app)["bloqueado_hasta"] == antes
    assert fila_intentos(app)["fallos"] == 5


def test_ca1_el_bloqueo_es_por_correo_no_global(client, app, usuario):
    crear_usuario(app, correo="otra@example.com", password=CLAVE)
    fallar(client, 5)
    assert intentar(client, correo="otra@example.com").status_code == 302  # otra persona entra normal


def test_ca1_el_correo_se_normaliza_para_contar(client, usuario, app):
    for variante in ["ESTUDIANTE@example.com", " estudiante@example.com ", "Estudiante@Example.com", "estudiante@example.com", "ESTUDIANTE@EXAMPLE.COM"]:
        enviar_formulario(client, "/login", {"correo": variante, "password": "ClaveEquivocada1"})
    assert intentar(client).status_code == 429


# ---------- CA2: mismo mensaje exista o no el correo ----------
def test_ca2_correo_inexistente_tambien_se_bloquea_con_el_mismo_mensaje(client, usuario):
    inexistente = "nadie@example.com"
    fallar(client, 5, correo=inexistente)
    bloqueado_inexistente = intentar(client, correo=inexistente)
    fallar(client, 5)
    bloqueado_existente = intentar(client, correo=CORREO)
    assert bloqueado_inexistente.status_code == bloqueado_existente.status_code == 429
    assert MENSAJE_BLOQUEO in bloqueado_inexistente.get_data(as_text=True)
    assert MENSAJE_BLOQUEO in bloqueado_existente.get_data(as_text=True)


def test_ca2_los_fallos_con_correo_inexistente_responden_igual_que_con_correo_existente(client, usuario):
    existente = intentar(client, password="ClaveEquivocada1")
    inexistente = intentar(client, correo="nadie@example.com", password="ClaveEquivocada1")
    assert existente.status_code == inexistente.status_code == 401
    assert MENSAJE_ERROR in inexistente.get_data(as_text=True)


def test_ca2_el_mensaje_de_bloqueo_no_revela_si_el_correo_existe(client, usuario):
    fallar(client, 5)
    texto = intentar(client).get_data(as_text=True)
    assert "no existe" not in texto and "no está registrado" not in texto and "bloqueada" not in texto


# ---------- CA3: un acceso correcto reinicia el contador ----------
def test_ca3_acceso_correcto_antes_del_limite_reinicia_el_contador(client, usuario, app):
    fallar(client, 4)
    assert fila_intentos(app)["fallos"] == 4
    assert intentar(client).status_code == 302
    assert fila_intentos(app) is None


def test_ca3_tras_reiniciar_se_vuelven_a_permitir_cinco_intentos(client, usuario):
    fallar(client, 4)
    intentar(client)  # acceso correcto
    client.post("/logout", data={"csrf_token": "x"})
    otro = client.application.test_client()
    for respuesta in fallar(otro, 4):
        assert respuesta.status_code == 401
    assert intentar(otro).status_code == 302  # no quedó bloqueado


def test_ca3_los_fallos_no_consecutivos_no_suman_tras_un_acceso(client, usuario, app):
    fallar(client, 3)
    intentar(client)
    fallar(client.application.test_client(), 3)
    assert fila_intentos(app)["fallos"] == 3  # empezó de cero tras el acceso correcto


# ---------- CA4: pasado el tiempo, puede entrar de nuevo ----------
def test_ca4_vencido_el_bloqueo_puede_iniciar_sesion(client, usuario, app):
    fallar(client, 5)
    assert intentar(client).status_code == 429
    vencer_bloqueo(app)
    assert intentar(client).status_code == 302


def test_ca4_vencido_el_bloqueo_se_reinicia_el_contador(client, usuario, app):
    fallar(client, 5)
    vencer_bloqueo(app)
    respuestas = fallar(client, 4)  # otra vez cuatro intentos permitidos
    assert all(r.status_code == 401 for r in respuestas)
    assert fila_intentos(app)["fallos"] == 4


def test_ca4_vencido_el_bloqueo_cinco_fallos_vuelven_a_bloquear(client, usuario, app):
    fallar(client, 5)
    vencer_bloqueo(app)
    fallar(client, 5)
    assert intentar(client).status_code == 429


# ---------- Seguridad adicional ----------
def test_el_correo_no_se_guarda_en_texto_peligroso(client, app):
    fallar(client, 1, correo="x'); DROP TABLE usuarios; --@a.co")
    with app.app_context():
        with get_db().cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS n FROM usuarios")
            assert cursor.fetchone()["n"] == 0  # la tabla sigue existiendo


def test_campos_vacios_no_cuentan_como_intento(client, usuario, app):
    enviar_formulario(client, "/login", {"correo": CORREO, "password": ""})
    assert fila_intentos(app) is None


def test_sin_token_csrf_no_cuenta_como_intento(client, usuario, app):
    enviar_formulario(client, "/login", {"correo": CORREO, "password": "mala"}, csrf=False)
    assert fila_intentos(app) is None
