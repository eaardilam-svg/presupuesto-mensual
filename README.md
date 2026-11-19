# Sistema web de presupuesto mensual para estudiantes universitarios

Proyecto de **Ingeniería de Software III** — Universidad INCCA de Colombia.
Autor: Esteban Andrés Ardila Morales.

Aplicación web para que los estudiantes registren ingresos y gastos y controlen su presupuesto mensual.

**Tecnologías:** MySQL · Python + Flask · HTML, CSS y JavaScript.

## Estado actual — Sprint 2 terminado

| Historia | Descripción | Puntos | Estado |
|---|---|---|---|
| HU-01 | Diseño del modelo de base de datos | 5 | Terminada (Sprint 1) |
| HU-02 | Registro de usuario | 3 | Terminada (Sprint 1) |
| HU-03 | Inicio de sesión y panel principal | 3 | Terminada (Sprint 1) |
| HU-04 | Registro de ingresos mensuales (`/ingresos`) | 5 | Aceptada (Sprint 2) |
| HU-05 | Registro de gastos mensuales (`/gastos`) | 5 | Aceptada (Sprint 2) |
| HU-09 | Límite de intentos de inicio de sesión | 2 | Aceptada con observaciones (Sprint 2) |

Pendiente: definición y resumen del presupuesto (HU-06, HU-07), edición y eliminación (HU-08), recuperación de contraseña (HU-10).

## Estructura

```
presupuesto-mensual/
├── app/
│   ├── __init__.py        Fábrica de la aplicación (create_app)
│   ├── auth.py            Registro, login, logout y protección de rutas
│   ├── main.py            Inicio y panel principal
│   ├── db.py              Conexión a MySQL y comando init-db
│   ├── usuarios.py        Consultas SQL de la tabla usuarios
│   ├── validaciones.py    Reglas de validación de formularios
│   ├── seguridad.py       Protección CSRF y cabeceras de seguridad
│   ├── templates/         Páginas HTML (Jinja2)
│   └── static/            CSS y JavaScript
├── database/
│   ├── schema.sql         Creación de la base de datos y las tablas
│   └── seed.sql           Datos de ejemplo simulados
├── docs/
│   ├── diagrama_er.png    Diagrama entidad-relación
│   ├── diagrama_er.mmd    Fuente editable del diagrama (Mermaid)
│   └── capturas/          Evidencia de la demostración
├── tests/                 86 pruebas automáticas (pytest)
├── config.py              Configuración (variables de entorno)
├── run.py                 Punto de entrada
└── requirements.txt
```

## Cómo ejecutarlo

### 1. Requisitos
- Python 3.10 o superior
- MySQL 8 (o MariaDB 10.5+) en ejecución

### 2. Instalar dependencias

**PowerShell (Windows):**
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
Si PowerShell bloquea el script de activación, ejecuta antes:
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`

**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Configurar la conexión
Copia `.env.example` como `.env` y escribe tus datos de MySQL (sobre todo `DB_PASSWORD`).

### 4. Crear la base de datos
```bash
flask --app run init-db --seed
```
Crea la base `presupuesto_mensual` con sus 4 tablas y carga datos de ejemplo.
Sin datos de ejemplo, omite `--seed`. También puede hacerse directamente con MySQL:
`mysql -u root -p < database/schema.sql`

### 5. Iniciar la aplicación
```bash
flask --app run run
```
Abre <http://127.0.0.1:5000>.

**Usuarios de ejemplo** (solo con `--seed`):

| Correo | Contraseña |
|---|---|
| demo@example.com | Demo12345 |
| ana@example.com | Prueba12345 |

### 6. Ejecutar las pruebas
```bash
pytest
```
Las pruebas crean y eliminan su propia base de datos (`presupuesto_mensual_test`), por lo que **no tocan** tus datos reales.

## Convención de commits y trazabilidad

- **Un commit por tarea del tablero.** El mensaje empieza con el identificador de la tarjeta entre corchetes, por ejemplo `[HU-04] Desarrollo de las rutas de ingresos en Flask`.
- El cuerpo del commit explica brevemente qué cambia y qué pruebas lo respaldan.
- Una tarea solo se da por terminada cuando sus pruebas pasan; la tarjeta se mueve a "Terminado" el mismo día del commit y se anota la evidencia en su descripción.
- Las fechas del historial de Git y de la actividad del tablero son las fechas reales de trabajo; no se modifican después.

## Decisiones de seguridad

- Límite de intentos de inicio de sesión: 5 fallos consecutivos por correo bloquean 10 minutos (mismo mensaje exista o no el correo).
- Las contraseñas se guardan como hash **scrypt** con sal propia (nunca en texto plano).
- Todas las consultas SQL están parametrizadas (sin inyección SQL).
- Formularios protegidos con token **CSRF**.
- Mensaje genérico en el login (no revela si un correo existe) y tiempo de respuesta equilibrado.
- Cookie de sesión `HttpOnly` y `SameSite=Lax`; la sesión se renueva al iniciar sesión.
- Cabeceras de seguridad (CSP, `X-Frame-Options`, `nosniff`).
- Las plantillas escapan el HTML (protección contra XSS).

## Limitaciones conocidas y deuda técnica

- El límite de intentos de login (HU-09) bloquea por **correo**, no por dirección IP: una tercera persona podría bloquear 10 minutos la cuenta de otra. La tabla `intentos_login` no se limpia sola.
- **Sin recuperación de contraseña** ni verificación del correo.
- Las pruebas se ejecutaron sobre MariaDB 10.11 (compatible con MySQL); conviene correrlas también en MySQL 8 antes de la entrega final.
- Para uso real se debe cambiar `SECRET_KEY`, activar `SESSION_COOKIE_SECURE=1` y servir por HTTPS con un servidor WSGI (no el servidor de desarrollo de Flask).
