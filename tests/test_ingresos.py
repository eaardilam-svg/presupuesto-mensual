"""Pruebas funcionales de HU-04: registro de ingresos mensuales.

Cada grupo de pruebas corresponde a un criterio de aceptación (CA) de la historia.
"""
from datetime import date
from decimal import Decimal

import pytest

from app import fechas
from app.db import get_db
from tests.helpers import crear_usuario, enviar_formulario, obtener_csrf

HOY = date(2026, 11, 18)  # fecha fija para que "el mes actual" no dependa del reloj


@pytest.fixture(autouse=True)
def fijar_hoy(monkeypatch):
    monkeypatch.setattr(fechas, "hoy", lambda: HOY)


def iniciar_sesion(client, app, correo="estudiante@example.com", nombre="Estudiante Prueba"):
    crear_usuario(app, nombre=nombre, correo=correo)
    enviar_formulario(client, "/login", {"correo": correo, "password": "Clave12345"})


def registrar(client, monto="500000", fecha="2026-11-10", concepto="Mesada", **extra):
    return enviar_formulario(client, "/ingresos", {"monto": monto, "fecha": fecha, "concepto": concepto, **extra})


def ingresos_en_bd(app):
    with app.app_context():
        with get_db().cursor() as cursor:
            cursor.execute("SELECT * FROM ingresos ORDER BY id")
            return list(cursor.fetchall())


# ---------- CA1: guarda y redirige al listado con mensaje de éxito ----------
def test_ca1_registro_valido_redirige_al_listado(client, app):
    iniciar_sesion(client, app)
    respuesta = registrar(client)
    assert respuesta.status_code == 302
    assert respuesta.headers["Location"].endswith("/ingresos")
    pagina = client.get("/ingresos").get_data(as_text=True)
    assert "Ingreso registrado correctamente." in pagina


def test_ca1_el_ingreso_queda_guardado_con_sus_datos(client, app):
    iniciar_sesion(client, app)
    registrar(client, monto="1500000,50", fecha="2026-11-02", concepto="  Trabajo   de medio tiempo ")
    filas = ingresos_en_bd(app)
    assert len(filas) == 1
    assert filas[0]["monto"] == Decimal("1500000.50")
    assert filas[0]["fecha"] == date(2026, 11, 2)
    assert filas[0]["concepto"] == "Trabajo de medio tiempo"  # espacios sobrantes limpiados


def test_ca1_formulario_se_muestra_con_fecha_de_hoy(client, app):
    iniciar_sesion(client, app)
    pagina = client.get("/ingresos").get_data(as_text=True)
    assert 'value="2026-11-18"' in pagina
    assert "Ingresos de noviembre 2026" in pagina


# ---------- CA2: datos inválidos no se guardan ----------
@pytest.mark.parametrize(
    "monto",
    ["", "0", "-5", "abc", "1.500.000", "$500", "500000,123", "1e6", "99999999999", "٣٠٠"],
)
def test_ca2_monto_invalido_no_se_guarda(client, app, monto):
    iniciar_sesion(client, app)
    respuesta = registrar(client, monto=monto)
    assert respuesta.status_code == 400
    assert 'class="error"' in respuesta.get_data(as_text=True)
    assert ingresos_en_bd(app) == []


def test_ca2_monto_cero_dice_que_debe_ser_mayor_que_cero(client, app):
    iniciar_sesion(client, app)
    assert "El monto debe ser mayor que 0." in registrar(client, monto="0").get_data(as_text=True)


@pytest.mark.parametrize("fecha", ["", "2026-13-01", "2026-02-30", "10/11/2026", "20261110", "1999-12-31", "2101-01-01", "hoy"])
def test_ca2_fecha_invalida_no_se_guarda(client, app, fecha):
    iniciar_sesion(client, app)
    respuesta = registrar(client, fecha=fecha)
    assert respuesta.status_code == 400
    assert ingresos_en_bd(app) == []


@pytest.mark.parametrize("concepto", ["", "   ", "x" * 151])
def test_ca2_concepto_invalido_no_se_guarda(client, app, concepto):
    iniciar_sesion(client, app)
    respuesta = registrar(client, concepto=concepto)
    assert respuesta.status_code == 400
    assert ingresos_en_bd(app) == []


def test_ca2_error_conserva_lo_escrito_en_el_formulario(client, app):
    iniciar_sesion(client, app)
    pagina = registrar(client, monto="0", concepto="Beca de transporte").get_data(as_text=True)
    assert 'value="Beca de transporte"' in pagina


def test_ca2_concepto_con_html_se_escapa(client, app):
    iniciar_sesion(client, app)
    registrar(client, concepto="<script>alert(1)</script>")
    pagina = client.get("/ingresos").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in pagina
    assert "&lt;script&gt;" in pagina


def test_ca2_inyeccion_sql_en_concepto_se_guarda_como_texto(client, app):
    iniciar_sesion(client, app)
    texto = "x'); DROP TABLE ingresos; --"
    assert registrar(client, concepto=texto).status_code == 302
    assert ingresos_en_bd(app)[0]["concepto"] == texto


# ---------- CA3: asociado al usuario de la sesión; otro usuario no lo ve ----------
def test_ca3_ingreso_queda_asociado_al_usuario_de_la_sesion(client, app):
    uid = crear_usuario(app, correo="a@example.com")
    enviar_formulario(client, "/login", {"correo": "a@example.com", "password": "Clave12345"})
    registrar(client)
    assert ingresos_en_bd(app)[0]["usuario_id"] == uid


def test_ca3_no_se_puede_registrar_a_nombre_de_otro_usuario(client, app):
    uid_a = crear_usuario(app, correo="a@example.com")
    uid_b = crear_usuario(app, correo="b@example.com")
    enviar_formulario(client, "/login", {"correo": "a@example.com", "password": "Clave12345"})
    registrar(client, usuario_id=str(uid_b))  # campo extra manipulado
    assert ingresos_en_bd(app)[0]["usuario_id"] == uid_a


def test_ca3_otro_usuario_no_ve_el_ingreso(app):
    crear_usuario(app, correo="a@example.com")
    crear_usuario(app, correo="b@example.com")
    cliente_a, cliente_b = app.test_client(), app.test_client()
    enviar_formulario(cliente_a, "/login", {"correo": "a@example.com", "password": "Clave12345"})
    enviar_formulario(cliente_b, "/login", {"correo": "b@example.com", "password": "Clave12345"})
    registrar(cliente_a, concepto="Ingreso privado de A", monto="777000")
    pagina_b = cliente_b.get("/ingresos").get_data(as_text=True)
    assert "Ingreso privado de A" not in pagina_b
    assert "777.000" not in pagina_b
    assert "Ingreso privado de A" in cliente_a.get("/ingresos").get_data(as_text=True)


# ---------- CA4: listado del mes actual con su total ----------
def test_ca4_listado_muestra_solo_el_mes_actual_y_su_total(client, app):
    iniciar_sesion(client, app)
    registrar(client, monto="500000", fecha="2026-11-01", concepto="Mesada de noviembre")
    registrar(client, monto="120000,50", fecha="2026-11-15", concepto="Monitoría")
    registrar(client, monto="999000", fecha="2026-10-31", concepto="Ingreso de octubre")
    registrar(client, monto="888000", fecha="2026-12-01", concepto="Ingreso de diciembre")
    pagina = client.get("/ingresos").get_data(as_text=True)
    assert "Mesada de noviembre" in pagina and "Monitoría" in pagina
    assert "Ingreso de octubre" not in pagina and "Ingreso de diciembre" not in pagina
    assert '<td class="num total" id="total-mes">$ 620.000,50</td>' in pagina


def test_ca4_listado_ordenado_del_mas_reciente_al_mas_antiguo(client, app):
    iniciar_sesion(client, app)
    registrar(client, fecha="2026-11-02", concepto="Primero")
    registrar(client, fecha="2026-11-20", concepto="Ultimo")
    pagina = client.get("/ingresos").get_data(as_text=True)
    assert pagina.index("Ultimo") < pagina.index("Primero")


def test_ca4_sin_ingresos_muestra_mensaje_vacio(client, app):
    iniciar_sesion(client, app)
    assert "Aún no registras ingresos en noviembre" in client.get("/ingresos").get_data(as_text=True)


def test_ca4_ingreso_de_otro_mes_avisa_que_no_aparece_en_la_lista(client, app):
    iniciar_sesion(client, app)
    registrar(client, fecha="2026-09-05", concepto="Ingreso de septiembre")
    pagina = client.get("/ingresos").get_data(as_text=True)
    assert "su fecha es de otro mes" in pagina
    assert "Ingreso de septiembre" not in pagina


def test_ca4_limites_del_mes_se_incluyen(client, app):
    iniciar_sesion(client, app)
    registrar(client, fecha="2026-11-01", concepto="Primer dia")
    registrar(client, fecha="2026-11-30", concepto="Ultimo dia")
    pagina = client.get("/ingresos").get_data(as_text=True)
    assert "Primer dia" in pagina and "Ultimo dia" in pagina


def test_ca4_en_diciembre_el_rango_cruza_de_anio(client, app, monkeypatch):
    monkeypatch.setattr(fechas, "hoy", lambda: date(2026, 12, 20))
    iniciar_sesion(client, app)
    registrar(client, fecha="2026-12-31", concepto="Fin de año")
    registrar(client, fecha="2027-01-01", concepto="Año nuevo")
    pagina = client.get("/ingresos").get_data(as_text=True)
    assert "Fin de año" in pagina and "Año nuevo" not in pagina


# ---------- CA5: protegido con sesión y CSRF ----------
def test_ca5_sin_sesion_redirige_al_login(client):
    respuesta = client.get("/ingresos")
    assert respuesta.status_code == 302
    assert "/login" in respuesta.headers["Location"]


def test_ca5_post_sin_sesion_no_guarda_nada(client, app):
    respuesta = client.post("/ingresos", data={"monto": "1000", "fecha": "2026-11-10", "concepto": "x", "csrf_token": "falso"})
    assert respuesta.status_code == 400
    assert ingresos_en_bd(app) == []


def test_ca5_sin_token_csrf_responde_400(client, app):
    iniciar_sesion(client, app)
    respuesta = enviar_formulario(client, "/ingresos", {"monto": "1000", "fecha": "2026-11-10", "concepto": "x"}, csrf=False)
    assert respuesta.status_code == 400
    assert ingresos_en_bd(app) == []


def test_ca5_token_csrf_incorrecto_responde_400(client, app):
    iniciar_sesion(client, app)
    obtener_csrf(client, "/ingresos")
    respuesta = client.post("/ingresos", data={"monto": "1000", "fecha": "2026-11-10", "concepto": "x", "csrf_token": "otro"})
    assert respuesta.status_code == 400


def test_ca5_la_ruta_responde_sin_redireccion_de_barra_final(client, app):
    iniciar_sesion(client, app)
    assert client.get("/ingresos").status_code == 200


# ---------- Formato ----------
@pytest.mark.parametrize(
    "valor, esperado",
    [(Decimal("0"), "$ 0"), (Decimal("1500000"), "$ 1.500.000"), (Decimal("1500000.50"), "$ 1.500.000,50"), (Decimal("999.99"), "$ 999,99")],
)
def test_formato_moneda(valor, esperado):
    from app.formato import moneda

    assert moneda(valor) == esperado
