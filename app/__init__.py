"""Sistema web para la gestión y control de presupuesto mensual de estudiantes universitarios."""
from flask import Flask, render_template

from config import Config

from . import auth, db, formato, gastos, ingresos, main, seguridad


def create_app(test_config=None):
    """Fábrica de la aplicación. ``test_config`` permite sobrescribir la configuración en pruebas."""
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    seguridad.init_app(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(main.bp)
    app.register_blueprint(ingresos.bp)
    app.register_blueprint(gastos.bp)
    app.add_template_filter(formato.moneda, "moneda")

    @app.errorhandler(400)
    def solicitud_invalida(_error):
        return (
            render_template(
                "error.html",
                codigo=400,
                titulo="Solicitud no válida",
                mensaje="La solicitud no es válida o la sesión del formulario expiró. Vuelve atrás y inténtalo de nuevo.",
            ),
            400,
        )

    @app.errorhandler(404)
    def no_encontrado(_error):
        return (
            render_template(
                "error.html",
                codigo=404,
                titulo="Página no encontrada",
                mensaje="La página que buscas no existe.",
            ),
            404,
        )

    @app.errorhandler(405)
    def metodo_no_permitido(_error):
        return (
            render_template(
                "error.html",
                codigo=405,
                titulo="Acción no permitida",
                mensaje="Esta dirección no admite esa acción.",
            ),
            405,
        )

    return app
