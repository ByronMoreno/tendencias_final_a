import os
import time
from datetime import date

import psycopg2
from psycopg2 import sql
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template_string, request, url_for

# Cargar variables de entorno desde el archivo .env
load_dotenv()


def get_env_or_secret(var_name: str, default: str = "") -> str:
    """Lee un valor desde un archivo de Docker Secret (<VAR>_FILE) o desde variable de entorno."""
    file_path = os.getenv(f"{var_name}_FILE")
    if file_path and os.path.isfile(file_path):
        with open(file_path, "r", encoding="utf-8") as secret_file:
            return secret_file.read().strip()
    return os.getenv(var_name, default)


DB_HOST = get_env_or_secret("DB_HOST", "localhost")
DB_PORT = get_env_or_secret("DB_PORT", "5432")
DB_NAME = get_env_or_secret("DB_NAME", "ghcr")
DB_USER = get_env_or_secret("DB_USER", "postgres")
DB_PASSWORD = get_env_or_secret("DB_PASSWORD", "postgres")

app = Flask(__name__)
app.secret_key = get_env_or_secret("SECRET_KEY", "clave-secreta-dev-ghcr")


def get_connection(dbname: str = DB_NAME):
    """Crea y retorna una conexión a PostgreSQL."""
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=dbname,
        user=DB_USER,
        password=DB_PASSWORD,
    )


def init_db(max_retries: int = 10, delay_seconds: int = 2):
    """Crea la base de datos y la tabla alumnos si no existen (con reintentos al iniciar)."""
    # 1. Verificar/crear la base de datos conectándose a la BD por defecto 'postgres'
    conn_admin = None
    for intento in range(1, max_retries + 1):
        try:
            conn_admin = get_connection(dbname="postgres")
            break
        except psycopg2.OperationalError as err:
            if intento == max_retries:
                raise
            print(f"[DB] Esperando a PostgreSQL ({intento}/{max_retries}): {err}")
            time.sleep(delay_seconds)

    conn_admin.autocommit = True
    try:
        with conn_admin.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
            if cur.fetchone() is None:
                cur.execute(
                    sql.SQL("CREATE DATABASE {}").format(sql.Identifier(DB_NAME))
                )
                print(f"[DB] Base de datos '{DB_NAME}' creada correctamente.")
    finally:
        conn_admin.close()

    # 2. Verificar/crear la tabla alumnos dentro de la base de datos
    conn = get_connection(dbname=DB_NAME)
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS alumnos (
                        id SERIAL PRIMARY KEY,
                        nombre VARCHAR(150) NOT NULL,
                        fechaNacimiento DATE NOT NULL
                    );
                    """
                )
        print("[DB] Tabla 'alumnos' verificada/creada correctamente.")
    finally:
        conn.close()


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Gestión de Alumnos - {{ db_name }}</title>
    <style>
        :root {
            --bg: #f4f6fb;
            --card: #ffffff;
            --text: #1f2937;
            --muted: #6b7280;
            --primary: #2563eb;
            --primary-hover: #1d4ed8;
            --danger: #dc2626;
            --danger-hover: #b91c1c;
            --border: #e5e7eb;
            --success-bg: #dcfce7;
            --success-text: #166534;
            --error-bg: #fee2e2;
            --error-text: #991b1b;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
        }

        body {
            background: var(--bg);
            color: var(--text);
            padding: 2rem 1rem;
            line-height: 1.5;
        }

        .container {
            max-width: 900px;
            margin: 0 auto;
        }

        header {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 1rem;
            margin-bottom: 1.5rem;
        }

        h1 {
            font-size: 1.75rem;
            font-weight: 700;
        }

        .badge {
            background: #dbeafe;
            color: #1e40af;
            padding: 0.35rem 0.75rem;
            border-radius: 999px;
            font-size: 0.85rem;
            font-weight: 600;
        }

        .alert {
            padding: 0.85rem 1rem;
            border-radius: 0.5rem;
            margin-bottom: 1rem;
            font-weight: 500;
        }

        .alert-success {
            background: var(--success-bg);
            color: var(--success-text);
        }

        .alert-error {
            background: var(--error-bg);
            color: var(--error-text);
        }

        .card {
            background: var(--card);
            border: 1px solid var(--border);
            border-radius: 0.75rem;
            padding: 1.5rem;
            margin-bottom: 1.5rem;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
        }

        .card h2 {
            font-size: 1.15rem;
            margin-bottom: 1rem;
        }

        form.grid-form {
            display: grid;
            grid-template-columns: 1fr 220px auto;
            gap: 0.75rem;
            align-items: end;
        }

        @media (max-width: 680px) {
            form.grid-form {
                grid-template-columns: 1fr;
            }
        }

        .field label {
            display: block;
            font-size: 0.85rem;
            font-weight: 600;
            color: var(--muted);
            margin-bottom: 0.3rem;
        }

        .field input {
            width: 100%;
            padding: 0.6rem 0.75rem;
            border: 1px solid var(--border);
            border-radius: 0.5rem;
            font-size: 0.95rem;
        }

        .field input:focus {
            outline: 2px solid #93c5fd;
            border-color: var(--primary);
        }

        .actions {
            display: flex;
            gap: 0.5rem;
        }

        .btn {
            display: inline-block;
            border: none;
            border-radius: 0.5rem;
            padding: 0.62rem 1rem;
            font-size: 0.9rem;
            font-weight: 600;
            cursor: pointer;
            text-decoration: none;
            text-align: center;
        }

        .btn-primary {
            background: var(--primary);
            color: #fff;
        }

        .btn-primary:hover {
            background: var(--primary-hover);
        }

        .btn-secondary {
            background: #e5e7eb;
            color: var(--text);
        }

        .btn-secondary:hover {
            background: #d1d5db;
        }

        .btn-danger {
            background: var(--danger);
            color: #fff;
            padding: 0.4rem 0.7rem;
            font-size: 0.82rem;
        }

        .btn-danger:hover {
            background: var(--danger-hover);
        }

        .btn-edit {
            background: #f59e0b;
            color: #fff;
            padding: 0.4rem 0.7rem;
            font-size: 0.82rem;
        }

        .btn-edit:hover {
            background: #d97706;
        }

        table {
            width: 100%;
            border-collapse: collapse;
        }

        th, td {
            text-align: left;
            padding: 0.75rem;
            border-bottom: 1px solid var(--border);
        }

        th {
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 0.03em;
            color: var(--muted);
        }

        tbody tr:hover {
            background: #f9fafb;
        }

        .empty {
            text-align: center;
            color: var(--muted);
            padding: 2rem 0;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>Registro de Alumnos</h1>
            <span class="badge">PostgreSQL: {{ db_host }} / {{ db_name }}</span>
        </header>

        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ category }}">{{ message }}</div>
                {% endfor %}
            {% endif %}
        {% endwith %}

        <section class="card">
            <h2>{% if alumno_editar %}Editar Alumno #{{ alumno_editar.id }}{% else %}Nuevo Alumno{% endif %}</h2>
            <form
                class="grid-form"
                method="POST"
                action="{% if alumno_editar %}{{ url_for('actualizar_alumno', alumno_id=alumno_editar.id) }}{% else %}{{ url_for('crear_alumno') }}{% endif %}"
            >
                <div class="field">
                    <label for="nombre">Nombre completo</label>
                    <input
                        type="text"
                        id="nombre"
                        name="nombre"
                        required
                        maxlength="150"
                        placeholder="Ej. Ana María Pérez"
                        value="{{ alumno_editar.nombre if alumno_editar else '' }}"
                    >
                </div>

                <div class="field">
                    <label for="fechaNacimiento">Fecha de nacimiento</label>
                    <input
                        type="date"
                        id="fechaNacimiento"
                        name="fechaNacimiento"
                        required
                        value="{{ alumno_editar.fechaNacimiento if alumno_editar else '' }}"
                    >
                </div>

                <div class="actions">
                    <button type="submit" class="btn btn-primary">
                        {% if alumno_editar %}Actualizar{% else %}Guardar{% endif %}
                    </button>
                    {% if alumno_editar %}
                        <a href="{{ url_for('index') }}" class="btn btn-secondary">Cancelar</a>
                    {% endif %}
                </div>
            </form>
        </section>

        <section class="card">
            <h2>Listado de Alumnos ({{ alumnos|length }})</h2>
            {% if alumnos %}
                <table>
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Nombre</th>
                            <th>Fecha de Nacimiento</th>
                            <th>Acciones</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for alumno in alumnos %}
                            <tr>
                                <td>{{ alumno.id }}</td>
                                <td>{{ alumno.nombre }}</td>
                                <td>{{ alumno.fechaNacimiento }}</td>
                                <td class="actions">
                                    <a href="{{ url_for('index', editar=alumno.id) }}" class="btn btn-edit">Editar</a>
                                    <form
                                        method="POST"
                                        action="{{ url_for('eliminar_alumno', alumno_id=alumno.id) }}"
                                        data-nombre="{{ alumno.nombre }}"
                                        onsubmit="return confirm('¿Deseas eliminar a ' + this.dataset.nombre + '?');"
                                    >
                                        <button type="submit" class="btn btn-danger">Eliminar</button>
                                    </form>
                                </td>
                            </tr>
                        {% endfor %}
                    </tbody>
                </table>
            {% else %}
                <p class="empty">No hay alumnos registrados todavía. Agrega el primero arriba.</p>
            {% endif %}
        </section>
    </div>
</body>
</html>
"""


@app.route("/", methods=["GET"])
def index():
    editar_id = request.args.get("editar", type=int)
    alumnos = []
    alumno_editar = None

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, nombre, fechaNacimiento FROM alumnos ORDER BY id ASC;"
            )
            for row in cur.fetchall():
                item = {
                    "id": row[0],
                    "nombre": row[1],
                    "fechaNacimiento": row[2].isoformat() if row[2] else "",
                }
                alumnos.append(item)
                if editar_id is not None and item["id"] == editar_id:
                    alumno_editar = item
    finally:
        conn.close()

    return render_template_string(
        HTML_TEMPLATE,
        alumnos=alumnos,
        alumno_editar=alumno_editar,
        db_name=DB_NAME,
        db_host=DB_HOST,
    )


@app.route("/alumnos", methods=["POST"])
def crear_alumno():
    nombre = (request.form.get("nombre") or "").strip()
    fecha_str = (request.form.get("fechaNacimiento") or "").strip()

    if not nombre or not fecha_str:
        flash("Todos los campos son obligatorios.", "error")
        return redirect(url_for("index"))

    try:
        fecha_nac = date.fromisoformat(fecha_str)
    except ValueError:
        flash("Formato de fecha inválido.", "error")
        return redirect(url_for("index"))

    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO alumnos (nombre, fechaNacimiento) VALUES (%s, %s);",
                    (nombre, fecha_nac),
                )
        flash("Alumno registrado correctamente.", "success")
    finally:
        conn.close()

    return redirect(url_for("index"))


@app.route("/alumnos/<int:alumno_id>/actualizar", methods=["POST"])
def actualizar_alumno(alumno_id: int):
    nombre = (request.form.get("nombre") or "").strip()
    fecha_str = (request.form.get("fechaNacimiento") or "").strip()

    if not nombre or not fecha_str:
        flash("Todos los campos son obligatorios.", "error")
        return redirect(url_for("index", editar=alumno_id))

    try:
        fecha_nac = date.fromisoformat(fecha_str)
    except ValueError:
        flash("Formato de fecha inválido.", "error")
        return redirect(url_for("index", editar=alumno_id))

    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE alumnos SET nombre = %s, fechaNacimiento = %s WHERE id = %s;",
                    (nombre, fecha_nac, alumno_id),
                )
        flash("Alumno actualizado correctamente.", "success")
    finally:
        conn.close()

    return redirect(url_for("index"))


@app.route("/alumnos/<int:alumno_id>/eliminar", methods=["POST"])
def eliminar_alumno(alumno_id: int):
    conn = get_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM alumnos WHERE id = %s;", (alumno_id,))
        flash("Alumno eliminado correctamente.", "success")
    finally:
        conn.close()

    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    port = int(os.getenv("FLASK_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "True").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
