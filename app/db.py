"""Acceso a la base de datos MySQL (PyMySQL) y utilidades para ejecutar scripts SQL."""
import re
from pathlib import Path

import click
import pymysql
import pymysql.cursors
from flask import current_app, g
from flask.cli import with_appcontext

RAIZ = Path(__file__).resolve().parent.parent
RUTA_SCHEMA = RAIZ / "database" / "schema.sql"
RUTA_SEED = RAIZ / "database" / "seed.sql"

# Nombre de la base que aparece escrito en los scripts .sql
NOMBRE_BD_POR_DEFECTO = "presupuesto_mensual"


def conectar(sin_base=False, config=None):
    """Abre una conexión nueva.

    ``sin_base=True`` conecta sin seleccionar una base de datos (útil para
    crearla). ``config`` permite pasar un diccionario con las claves DB_*
    cuando no hay contexto de aplicación (por ejemplo, en las pruebas).
    """
    cfg = config if config is not None else current_app.config
    return pymysql.connect(
        host=cfg["DB_HOST"],
        port=cfg["DB_PORT"],
        user=cfg["DB_USER"],
        password=cfg["DB_PASSWORD"],
        database=None if sin_base else cfg["DB_NAME"],
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
    )


def get_db():
    """Devuelve la conexión de la petición actual (se crea una sola vez por petición)."""
    if "db" not in g:
        g.db = conectar()
    return g.db


def close_db(_error=None):
    conexion = g.pop("db", None)
    if conexion is not None:
        conexion.close()


def dividir_sentencias(texto):
    """Divide un script SQL en sentencias individuales.

    Elimina las líneas de comentario (``-- ...``) y separa por ``;``. Es
    suficiente para los scripts de este proyecto, que no usan procedimientos
    almacenados ni punto y coma dentro de cadenas de texto.
    """
    lineas = [linea for linea in texto.splitlines() if not linea.strip().startswith("--")]
    return [s.strip() for s in "\n".join(lineas).split(";") if s.strip()]


def ejecutar_script(conexion, ruta, nombre_bd=None):
    """Ejecuta un archivo .sql sentencia por sentencia.

    Si se indica ``nombre_bd``, reemplaza el nombre de base de datos por
    defecto del script (útil para crear una base aparte para las pruebas).
    """
    texto = Path(ruta).read_text(encoding="utf-8")
    if nombre_bd:
        if not re.fullmatch(r"[A-Za-z0-9_]+", nombre_bd):
            raise ValueError(f"Nombre de base de datos no válido: {nombre_bd!r}")
        texto = texto.replace(NOMBRE_BD_POR_DEFECTO, nombre_bd)
    with conexion.cursor() as cursor:
        for sentencia in dividir_sentencias(texto):
            cursor.execute(sentencia)
    conexion.commit()


@click.command("init-db")
@click.option("--seed", is_flag=True, help="Carga además los datos de ejemplo.")
@with_appcontext
def init_db_command(seed):
    """Crea la base de datos y las tablas (y opcionalmente los datos de ejemplo)."""
    nombre = current_app.config["DB_NAME"]
    conexion = conectar(sin_base=True)
    try:
        ejecutar_script(conexion, RUTA_SCHEMA, nombre_bd=nombre)
        click.echo(f"Base de datos '{nombre}' creada con sus 5 tablas.")
        if seed:
            ejecutar_script(conexion, RUTA_SEED, nombre_bd=nombre)
            click.echo("Datos de ejemplo cargados (demo@example.com / Demo12345).")
    finally:
        conexion.close()


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
