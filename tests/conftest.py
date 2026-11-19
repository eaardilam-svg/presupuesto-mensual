"""Configuración común de las pruebas.

Las pruebas usan una base de datos APARTE (``presupuesto_mensual_test`` por
defecto) que se crea con el mismo ``schema.sql`` real y se elimina al terminar,
de modo que nunca tocan los datos de la base principal.
"""
import os

import pytest

from app import create_app
from app.db import RUTA_SCHEMA, conectar, ejecutar_script
from config import Config

NOMBRE_BD_PRUEBAS = os.environ.get("TEST_DB_NAME", "presupuesto_mensual_test")

CONFIG_CONEXION = {
    "DB_HOST": Config.DB_HOST,
    "DB_PORT": Config.DB_PORT,
    "DB_USER": Config.DB_USER,
    "DB_PASSWORD": Config.DB_PASSWORD,
}


def _limpiar_tablas(nombre_bd):
    conexion = conectar(config={**CONFIG_CONEXION, "DB_NAME": nombre_bd})
    try:
        with conexion.cursor() as cursor:
            cursor.execute("DELETE FROM intentos_login")
            cursor.execute("DELETE FROM usuarios")  # ingresos, gastos y presupuestos caen en cascada
        conexion.commit()
    finally:
        conexion.close()


@pytest.fixture(scope="session")
def bd_pruebas():
    """Crea la base de datos de pruebas con el schema real y la elimina al final."""
    if NOMBRE_BD_PRUEBAS == Config.DB_NAME:
        raise RuntimeError(
            "TEST_DB_NAME no puede ser igual a DB_NAME: las pruebas borrarían la base principal."
        )
    conexion = conectar(sin_base=True, config=CONFIG_CONEXION)
    try:
        with conexion.cursor() as cursor:
            cursor.execute(f"DROP DATABASE IF EXISTS `{NOMBRE_BD_PRUEBAS}`")
        conexion.commit()
        ejecutar_script(conexion, RUTA_SCHEMA, nombre_bd=NOMBRE_BD_PRUEBAS)
        yield NOMBRE_BD_PRUEBAS
        with conexion.cursor() as cursor:
            cursor.execute(f"DROP DATABASE IF EXISTS `{NOMBRE_BD_PRUEBAS}`")
        conexion.commit()
    finally:
        conexion.close()


@pytest.fixture
def conexion_bd(bd_pruebas):
    """Conexión directa a la base de pruebas (vacía al empezar cada prueba)."""
    _limpiar_tablas(bd_pruebas)
    conexion = conectar(config={**CONFIG_CONEXION, "DB_NAME": bd_pruebas})
    yield conexion
    conexion.close()


@pytest.fixture
def app(bd_pruebas):
    """Aplicación Flask apuntando a la base de pruebas (vacía al empezar cada prueba)."""
    _limpiar_tablas(bd_pruebas)
    return create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "clave-solo-para-pruebas",
            **CONFIG_CONEXION,
            "DB_NAME": bd_pruebas,
        }
    )


@pytest.fixture
def client(app):
    return app.test_client()
