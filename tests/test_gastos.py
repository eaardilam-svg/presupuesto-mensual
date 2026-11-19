"""Pruebas funcionales de HU-05: registro de gastos mensuales.

Cada grupo de pruebas corresponde a un criterio de aceptación (CA) de la historia.
"""
from datetime import date
from decimal import Decimal

import pytest

from app import fechas
from app.db import get_db
from app.validaciones import CATEGORIAS_GASTO
from tests.helpers import crear_usuario, enviar_formulario, obtener_csrf

HOY = date(2026, 11, 18)


@pytest.fixture(autouse=True)
def fijar_hoy(monkeypatch):
    monkeypatch.setattr(fechas, "hoy", lambda: HOY)


def iniciar_sesion(client, app, correo="estudiante@example.com"):
    crear_usuario(app, correo=correo)
    enviar_formulario(client, "/login", {"correo": correo, "password": "Clave12345"})


def registrar(client, monto="25000", fecha="2026-11-10", categoria="Alimentación", descripcion="Almuerzo", **extra):
    return enviar_formulario(
        client, "/gastos", {"monto": monto, "fecha": fecha, "categoria": categoria, "descripcion": descripcion, **extra}
    )


def gastos_en_bd(app):
    with app.app_context():
        with get_db().cursor() as cursor:
            cursor.execute("SELECT * FROM gastos ORDER BY id")
            return list(cursor.fetchall())


# ---------- CA1: guarda con categoría de la lista y redirige al listado ----------
def test_ca1_registro_valido_redirige_al_listado(client, app):
    iniciar_sesion(client, app)
    respuesta = registrar(client)
    assert respuesta.status_code == 302
    assert respuesta.headers["Location"].endswith("/gastos")
    assert "Gasto registrado correctamente." in client.get("/gastos").get_data(as_text=True)


def test_ca1_el_gasto_queda_guardado_con_sus_datos(client, app):
    iniciar_sesion(client, app)
    registrar(client, monto="18500,50", fecha="2026-11-03", categoria="Transporte", descripcion="  Pasaje   y recarga ")
    fila = gastos_en_bd(app)[0]
    assert fila["monto"] == Decimal("18500.50")
    assert fila["fecha"] == date(2026, 11, 3)
    assert fila["categoria"] == "Transporte"
    assert fila["descripcion"] == "Pasaje y recarga"


def test_ca1_descripcion_es_opcional(client, app):
    iniciar_sesion(client, app)
    assert registrar(client, descripcion="").status_code == 302
    assert gastos_en_bd(app)[0]["descripcion"] is None


@pytest.mark.parametrize("categoria", CATEGORIAS_GASTO)
def test_ca1_acepta_cada_categoria_de_la_lista(client, app, categoria):
    iniciar_sesion(client, app)
    assert registrar(client, categoria=categoria).status_code == 302
    assert gastos_en_bd(app)[0]["categoria"] == categoria


def test_ca1_el_formulario_ofrece_las_siete_categorias(client, app):
    iniciar_sesion(client, app)
    pagina = client.get("/gastos").get_data(as_text=True)
    for categoria in CATEGORIAS_GASTO:
        assert f'<option value="{categoria}">' in pagina
    assert len(CATEGORIAS_GASTO) == 7


# ---------- CA2: datos inválidos no se guardan ----------
@pytest.mark.parametrize("monto", ["", "0", "-5", "abc", "1.500.000", "$500", "500000,123", "99999999999"])
def test_ca2_monto_invalido_no_se_guarda(client, app, monto):
    iniciar_sesion(client, app)
    assert registrar(client, monto=monto).status_code == 400
    assert gastos_en_bd(app) == []


@pytest.mark.parametrize("fecha", ["", "2026-13-01", "2026-02-30", "10/11/2026", "1999-12-31", "2101-01-01"])
def test_ca2_fecha_invalida_no_se_guarda(client, app, fecha):
    iniciar_sesion(client, app)
    assert registrar(client, fecha=fecha).status_code == 400
    assert gastos_en_bd(app) == []


@pytest.mark.parametrize("categoria", ["", "   ", "Comida", "alimentación", "Otros; DROP TABLE gastos", "Alimentacion"])
def test_ca2_categoria_fuera_de_la_lista_no_se_guarda(client, app, categoria):
    iniciar_sesion(client, app)
    respuesta = registrar(client, categoria=categoria)
    assert respuesta.status_code == 400
    assert 'class="error"' in respuesta.get_data(as_text=True)
    assert gastos_en_bd(app) == []


def test_ca2_descripcion_demasiado_larga_no_se_guarda(client, app):
    iniciar_sesion(client, app)
    assert registrar(client, descripcion="x" * 151).status_code == 400
    assert gastos_en_bd(app) == []


def test_ca2_error_conserva_lo_escrito_y_la_categoria(client, app):
    iniciar_sesion(client, app)
    pagina = registrar(client, monto="0", categoria="Salud", descripcion="Droguería").get_data(as_text=True)
    assert 'value="Droguería"' in pagina
    assert '<option value="Salud" selected>' in pagina


def test_ca2_descripcion_con_html_se_escapa(client, app):
    iniciar_sesion(client, app)
    registrar(client, descripcion="<img src=x onerror=alert(1)>")
    pagina = client.get("/gastos").get_data(as_text=True)
    assert "<img src=x" not in pagina
    assert "&lt;img src=x" in pagina


def test_ca2_inyeccion_sql_en_descripcion_se_guarda_como_texto(client, app):
    iniciar_sesion(client, app)
    texto = "x'); DROP TABLE gastos; --"
    assert registrar(client, descripcion=texto).status_code == 302
    assert gastos_en_bd(app)[0]["descripcion"] == texto


# ---------- CA3: asociado al usuario de la sesión; otro usuario no lo ve ----------
def test_ca3_gasto_queda_asociado_al_usuario_de_la_sesion(client, app):
    uid = crear_usuario(app, correo="a@example.com")
    enviar_formulario(client, "/login", {"correo": "a@example.com", "password": "Clave12345"})
    registrar(client)
    assert gastos_en_bd(app)[0]["usuario_id"] == uid


def test_ca3_no_se_puede_registrar_a_nombre_de_otro_usuario(client, app):
    uid_a = crear_usuario(app, correo="a@example.com")
    uid_b = crear_usuario(app, correo="b@example.com")
    enviar_formulario(client, "/login", {"correo": "a@example.com", "password": "Clave12345"})
    registrar(client, usuario_id=str(uid_b))
    assert gastos_en_bd(app)[0]["usuario_id"] == uid_a


def test_ca3_otro_usuario_no_ve_el_gasto(app):
    crear_usuario(app, correo="a@example.com")
    crear_usuario(app, correo="b@example.com")
    cliente_a, cliente_b = app.test_client(), app.test_client()
    enviar_formulario(cliente_a, "/login", {"correo": "a@example.com", "password": "Clave12345"})
    enviar_formulario(cliente_b, "/login", {"correo": "b@example.com", "password": "Clave12345"})
    registrar(cliente_a, descripcion="Gasto privado de A", monto="333000")
    pagina_b = cliente_b.get("/gastos").get_data(as_text=True)
    assert "Gasto privado de A" not in pagina_b
    assert "333.000" not in pagina_b
    assert "Gasto privado de A" in cliente_a.get("/gastos").get_data(as_text=True)


def test_ca3_ingresos_y_gastos_no_se_mezclan(client, app):
    iniciar_sesion(client, app)
    registrar(client, descripcion="Solo gasto", monto="40000")
    enviar_formulario(client, "/ingresos", {"monto": "900000", "fecha": "2026-11-05", "concepto": "Solo ingreso"})
    gastos = client.get("/gastos").get_data(as_text=True)
    ingresos = client.get("/ingresos").get_data(as_text=True)
    assert "Solo gasto" in gastos and "Solo ingreso" not in gastos
    assert "Solo ingreso" in ingresos and "Solo gasto" not in ingresos


# ---------- CA4: listado del mes actual con su total ----------
def test_ca4_listado_muestra_solo_el_mes_actual_y_su_total(client, app):
    iniciar_sesion(client, app)
    registrar(client, monto="25000", fecha="2026-11-01", descripcion="Almuerzo")
    registrar(client, monto="12000,50", fecha="2026-11-15", categoria="Ocio", descripcion="Cine")
    registrar(client, monto="99000", fecha="2026-10-31", descripcion="Gasto de octubre")
    registrar(client, monto="88000", fecha="2026-12-01", descripcion="Gasto de diciembre")
    pagina = client.get("/gastos").get_data(as_text=True)
    assert "Almuerzo" in pagina and "Cine" in pagina
    assert "Gasto de octubre" not in pagina and "Gasto de diciembre" not in pagina
    assert '<td class="num total" id="total-mes">$ 37.000,50</td>' in pagina


def test_ca4_el_listado_muestra_la_categoria_de_cada_gasto(client, app):
    iniciar_sesion(client, app)
    registrar(client, categoria="Educación", descripcion="Fotocopias")
    pagina = client.get("/gastos").get_data(as_text=True)
    assert "<td>Educación</td>" in pagina


def test_ca4_listado_ordenado_del_mas_reciente_al_mas_antiguo(client, app):
    iniciar_sesion(client, app)
    registrar(client, fecha="2026-11-02", descripcion="Primero")
    registrar(client, fecha="2026-11-20", descripcion="Ultimo")
    pagina = client.get("/gastos").get_data(as_text=True)
    assert pagina.index("Ultimo") < pagina.index("Primero")


def test_ca4_sin_gastos_muestra_mensaje_vacio(client, app):
    iniciar_sesion(client, app)
    assert "Aún no registras gastos en noviembre" in client.get("/gastos").get_data(as_text=True)


def test_ca4_gasto_de_otro_mes_avisa_que_no_aparece_en_la_lista(client, app):
    iniciar_sesion(client, app)
    registrar(client, fecha="2026-09-05", descripcion="Gasto de septiembre")
    pagina = client.get("/gastos").get_data(as_text=True)
    assert "su fecha es de otro mes" in pagina
    assert "Gasto de septiembre" not in pagina


# ---------- CA5: protegido con sesión y CSRF ----------
def test_ca5_sin_sesion_redirige_al_login(client):
    respuesta = client.get("/gastos")
    assert respuesta.status_code == 302
    assert "/login" in respuesta.headers["Location"]


def test_ca5_post_sin_sesion_no_guarda_nada(client, app):
    respuesta = client.post("/gastos", data={"monto": "1000", "fecha": "2026-11-10", "categoria": "Otros", "csrf_token": "falso"})
    assert respuesta.status_code == 400
    assert gastos_en_bd(app) == []


def test_ca5_sin_token_csrf_responde_400(client, app):
    iniciar_sesion(client, app)
    respuesta = enviar_formulario(client, "/gastos", {"monto": "1000", "fecha": "2026-11-10", "categoria": "Otros"}, csrf=False)
    assert respuesta.status_code == 400
    assert gastos_en_bd(app) == []


def test_ca5_token_csrf_incorrecto_responde_400(client, app):
    iniciar_sesion(client, app)
    obtener_csrf(client, "/gastos")
    respuesta = client.post("/gastos", data={"monto": "1000", "fecha": "2026-11-10", "categoria": "Otros", "csrf_token": "otro"})
    assert respuesta.status_code == 400


# ---------- Navegación ----------
def test_panel_enlaza_a_ingresos_y_gastos(client, app):
    iniciar_sesion(client, app)
    pagina = client.get("/panel").get_data(as_text=True)
    assert 'href="/ingresos"' in pagina and 'href="/gastos"' in pagina
