"""HU-01 — Diseño del modelo de base de datos.

Criterios de aceptación que se comprueban aquí:
  1. El modelo contempla las tablas usuarios, ingresos, gastos y presupuestos.
  2. Las relaciones y llaves foráneas están correctamente definidas.
  3. El script de creación se ejecuta sin errores.
"""
from decimal import Decimal

import pymysql
import pytest
from werkzeug.security import check_password_hash

from app.db import RUTA_SCHEMA, RUTA_SEED, ejecutar_script
from tests.conftest import NOMBRE_BD_PRUEBAS

# Errores de restricciones CHECK: 4025 (MariaDB) y 3819 (MySQL 8)
CODIGOS_CHECK = (4025, 3819)


def _consultar(conexion, sql, parametros=None):
    with conexion.cursor() as cursor:
        cursor.execute(sql, parametros)
        return cursor.fetchall()


def _insertar_usuario(conexion, correo="a@example.com", nombre="Usuaria A"):
    with conexion.cursor() as cursor:
        cursor.execute(
            "INSERT INTO usuarios (nombre, correo, password_hash) VALUES (%s, %s, %s)",
            (nombre, correo, "hash-de-prueba"),
        )
        nuevo_id = cursor.lastrowid
    conexion.commit()
    return nuevo_id


# ---------------------------------------------------------------- criterio 1
def test_existen_las_cuatro_tablas(conexion_bd):
    filas = _consultar(conexion_bd, "SHOW TABLES")
    tablas = {list(fila.values())[0] for fila in filas}
    # Desde el Sprint 2 se agrega intentos_login (HU-09); las 4 tablas de HU-01 siguen presentes.
    assert {"usuarios", "ingresos", "gastos", "presupuestos"} <= tablas
    assert tablas == {"usuarios", "ingresos", "gastos", "presupuestos", "intentos_login"}


def test_columnas_de_usuarios(conexion_bd):
    filas = _consultar(
        conexion_bd,
        "SELECT column_name AS c FROM information_schema.columns "
        "WHERE table_schema = %s AND table_name = 'usuarios'",
        (NOMBRE_BD_PRUEBAS,),
    )
    assert {f["c"] for f in filas} == {"id", "nombre", "correo", "password_hash", "fecha_registro"}


def test_no_existe_columna_de_contrasena_en_texto_plano(conexion_bd):
    filas = _consultar(
        conexion_bd,
        "SELECT column_name AS c FROM information_schema.columns "
        "WHERE table_schema = %s AND column_name IN ('password', 'contrasena', 'clave')",
        (NOMBRE_BD_PRUEBAS,),
    )
    assert filas == ()


def test_tablas_usan_innodb_y_utf8mb4(conexion_bd):
    filas = _consultar(
        conexion_bd,
        "SELECT table_name AS t, engine AS e, table_collation AS c "
        "FROM information_schema.tables WHERE table_schema = %s",
        (NOMBRE_BD_PRUEBAS,),
    )
    assert len(filas) == 5  # 4 de HU-01 + intentos_login (HU-09)
    for fila in filas:
        assert fila["e"] == "InnoDB", fila["t"]
        assert fila["c"].startswith("utf8mb4"), fila["t"]


# ---------------------------------------------------------------- criterio 2
def test_correo_es_unico(conexion_bd):
    _insertar_usuario(conexion_bd, "repetido@example.com")
    with pytest.raises(pymysql.err.IntegrityError) as error:
        _insertar_usuario(conexion_bd, "repetido@example.com")
    assert error.value.args[0] == 1062


def test_correo_unico_ignora_mayusculas(conexion_bd):
    _insertar_usuario(conexion_bd, "Mixto@Example.com")
    with pytest.raises(pymysql.err.IntegrityError):
        _insertar_usuario(conexion_bd, "mixto@example.com")


def test_usuario_no_acepta_nulos(conexion_bd):
    with pytest.raises(pymysql.err.IntegrityError):
        with conexion_bd.cursor() as cursor:
            cursor.execute("INSERT INTO usuarios (nombre, correo, password_hash) VALUES (NULL, 'x@y.co', 'h')")


@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO ingresos (usuario_id, monto, fecha, concepto) VALUES (999999, 100, '2026-10-01', 'x')",
        "INSERT INTO gastos (usuario_id, monto, fecha, categoria) VALUES (999999, 100, '2026-10-01', 'x')",
        "INSERT INTO presupuestos (usuario_id, anio, mes, monto) VALUES (999999, 2026, 10, 100)",
    ],
    ids=["ingresos", "gastos", "presupuestos"],
)
def test_llave_foranea_rechaza_usuario_inexistente(conexion_bd, sql):
    with pytest.raises(pymysql.err.IntegrityError) as error:
        with conexion_bd.cursor() as cursor:
            cursor.execute(sql)
    assert error.value.args[0] == 1452  # no se puede agregar: falla la llave foránea


def test_eliminar_usuario_elimina_sus_registros(conexion_bd):
    usuario_id = _insertar_usuario(conexion_bd)
    with conexion_bd.cursor() as cursor:
        cursor.execute(
            "INSERT INTO ingresos (usuario_id, monto, fecha, concepto) VALUES (%s, 500, '2026-10-01', 'Mesada')",
            (usuario_id,),
        )
        cursor.execute(
            "INSERT INTO gastos (usuario_id, monto, fecha, categoria) VALUES (%s, 50, '2026-10-02', 'Transporte')",
            (usuario_id,),
        )
        cursor.execute(
            "INSERT INTO presupuestos (usuario_id, anio, mes, monto) VALUES (%s, 2026, 10, 400)",
            (usuario_id,),
        )
        cursor.execute("DELETE FROM usuarios WHERE id = %s", (usuario_id,))
    conexion_bd.commit()

    for tabla in ("ingresos", "gastos", "presupuestos"):
        assert _consultar(conexion_bd, f"SELECT COUNT(*) AS n FROM {tabla}")[0]["n"] == 0, tabla


# --------------------------------------------------- reglas de integridad
@pytest.mark.parametrize("monto", [0, -1, -250.50])
@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO ingresos (usuario_id, monto, fecha, concepto) VALUES (%s, {monto}, '2026-10-01', 'x')",
        "INSERT INTO gastos (usuario_id, monto, fecha, categoria) VALUES (%s, {monto}, '2026-10-01', 'x')",
        "INSERT INTO presupuestos (usuario_id, anio, mes, monto) VALUES (%s, 2026, 10, {monto})",
    ],
    ids=["ingresos", "gastos", "presupuestos"],
)
def test_monto_debe_ser_positivo(conexion_bd, sql, monto):
    usuario_id = _insertar_usuario(conexion_bd)
    with pytest.raises(pymysql.MySQLError) as error:
        with conexion_bd.cursor() as cursor:
            cursor.execute(sql.format(monto=monto), (usuario_id,))
    assert error.value.args[0] in CODIGOS_CHECK


@pytest.mark.parametrize("mes", [0, 13])
def test_mes_fuera_de_rango_es_rechazado(conexion_bd, mes):
    usuario_id = _insertar_usuario(conexion_bd)
    with pytest.raises(pymysql.MySQLError) as error:
        with conexion_bd.cursor() as cursor:
            cursor.execute(
                "INSERT INTO presupuestos (usuario_id, anio, mes, monto) VALUES (%s, 2026, %s, 100)",
                (usuario_id, mes),
            )
    assert error.value.args[0] in CODIGOS_CHECK


def test_un_solo_presupuesto_por_usuario_y_mes(conexion_bd):
    usuario_id = _insertar_usuario(conexion_bd)
    sql = "INSERT INTO presupuestos (usuario_id, anio, mes, monto) VALUES (%s, 2026, 10, 100)"
    with conexion_bd.cursor() as cursor:
        cursor.execute(sql, (usuario_id,))
    conexion_bd.commit()
    with pytest.raises(pymysql.err.IntegrityError) as error:
        with conexion_bd.cursor() as cursor:
            cursor.execute(sql, (usuario_id,))
    assert error.value.args[0] == 1062


def test_otro_usuario_puede_tener_presupuesto_del_mismo_mes(conexion_bd):
    uno = _insertar_usuario(conexion_bd, "uno@example.com")
    dos = _insertar_usuario(conexion_bd, "dos@example.com")
    with conexion_bd.cursor() as cursor:
        for usuario_id in (uno, dos):
            cursor.execute(
                "INSERT INTO presupuestos (usuario_id, anio, mes, monto) VALUES (%s, 2026, 10, 100)",
                (usuario_id,),
            )
    conexion_bd.commit()
    assert _consultar(conexion_bd, "SELECT COUNT(*) AS n FROM presupuestos")[0]["n"] == 2


def test_montos_guardan_dos_decimales_exactos(conexion_bd):
    usuario_id = _insertar_usuario(conexion_bd)
    with conexion_bd.cursor() as cursor:
        cursor.execute(
            "INSERT INTO ingresos (usuario_id, monto, fecha, concepto) VALUES (%s, 1500000.55, '2026-10-01', 'x')",
            (usuario_id,),
        )
    conexion_bd.commit()
    assert _consultar(conexion_bd, "SELECT monto FROM ingresos")[0]["monto"] == Decimal("1500000.55")


# ---------------------------------------------------------------- criterio 3
def test_el_script_es_idempotente(conexion_bd):
    """Ejecutar schema.sql otra vez no falla ni borra datos."""
    _insertar_usuario(conexion_bd, "persistente@example.com")
    ejecutar_script(conexion_bd, RUTA_SCHEMA, nombre_bd=NOMBRE_BD_PRUEBAS)
    ejecutar_script(conexion_bd, RUTA_SCHEMA, nombre_bd=NOMBRE_BD_PRUEBAS)
    assert _consultar(conexion_bd, "SELECT COUNT(*) AS n FROM usuarios")[0]["n"] == 1


def test_nombre_de_base_invalido_es_rechazado(conexion_bd):
    with pytest.raises(ValueError):
        ejecutar_script(conexion_bd, RUTA_SCHEMA, nombre_bd="x; DROP DATABASE mysql")


# ------------------------------------------------------ datos de ejemplo
def test_datos_de_ejemplo_se_cargan_y_son_idempotentes(conexion_bd):
    for _ in range(2):  # dos veces: no debe duplicar nada
        ejecutar_script(conexion_bd, RUTA_SEED, nombre_bd=NOMBRE_BD_PRUEBAS)

    conteos = {
        tabla: _consultar(conexion_bd, f"SELECT COUNT(*) AS n FROM {tabla}")[0]["n"]
        for tabla in ("usuarios", "ingresos", "gastos", "presupuestos")
    }
    assert conteos == {"usuarios": 2, "ingresos": 3, "gastos": 5, "presupuestos": 2}


def test_usuarios_de_ejemplo_tienen_contrasena_cifrada_valida(conexion_bd):
    ejecutar_script(conexion_bd, RUTA_SEED, nombre_bd=NOMBRE_BD_PRUEBAS)
    demo = _consultar(conexion_bd, "SELECT password_hash FROM usuarios WHERE correo = 'demo@example.com'")[0]
    assert demo["password_hash"] != "Demo12345"
    assert check_password_hash(demo["password_hash"], "Demo12345")
