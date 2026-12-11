#!/usr/bin/env python3
r"""Carga los scripts SQL del proyecto en PostgreSQL (Aiven) usando psycopg2.

Uso (PowerShell, desde la carpeta ``backend``)::

    .\.venv\Scripts\python.exe cargar_aiven.py

El script lee las credenciales de ``backend/.env`` (DB_HOST, DB_PORT, DB_USER,
DB_PASSWORD, DB_NAME y DB_SSLMODE), ejecuta en orden los archivos
``01_*.sql`` ... ``15_*.sql`` de la carpeta ``sql/`` y se detiene en el primer
error. Cada archivo maneja su propia transaccion (BEGIN/COMMIT) y se envia
completo en una sola llamada ``cursor.execute()``.

Bloques 01-11: nucleo operativo (clientes, vehiculos, ordenes, inventario,
usuarios, proveedores/compras, finanzas, seguridad).
Bloque 12: modulo premium (catalogo marcas/modelos, citas, inspecciones,
danos, fotos con metadatos, autos de cortesia, cronometro, notas, recordatorios,
encuestas).
Bloque 13: datos de demo del modulo premium.
Bloque 14: refresco de fechas de datos demo (idempotente, re-ejecutable).
Bloque 15: cierre del modulo premium (combustible al devolver cortesias).

Con ULTIMO_BLOQUE = 15 los bloques 16 en adelante no se cargan, aunque existan
en sql/; se aplican por separado cuando corresponda.
"""

from __future__ import annotations

import os
import re
import sys
import time
from pathlib import Path
from typing import Any

import psycopg2
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"
SQL_DIR = BASE_DIR.parent / "sql"

# Archivos numerados: 01_catalogos.sql, 02_vehiculos.sql, ...
PATRON_SCRIPT = re.compile(r"^(\d{2})_.*\.sql$", re.IGNORECASE)
PRIMER_BLOQUE = 1
ULTIMO_BLOQUE = 19


def _es_host_local(host: str) -> bool:
    """Indica si el host es local (no requiere SSL)."""
    return host.lower() in {"localhost", "127.0.0.1", "::1", "host.docker.internal"}


def cargar_configuracion() -> dict[str, Any]:
    """Lee el .env y devuelve los parametros de conexion para psycopg2."""
    if not ENV_FILE.is_file():
        raise SystemExit(
            f"No se encontro el archivo {ENV_FILE}.\n"
            "Crea una copia de .env.example llamada .env y completa los datos "
            "de conexion de Aiven."
        )

    load_dotenv(dotenv_path=ENV_FILE, override=False)

    obligatorias = ("DB_HOST", "DB_PORT", "DB_USER", "DB_NAME")
    faltantes = [nombre for nombre in obligatorias if not os.getenv(nombre, "").strip()]
    if faltantes:
        raise SystemExit(
            f"Faltan variables obligatorias en {ENV_FILE}: {', '.join(faltantes)}."
        )

    host = os.environ["DB_HOST"].strip()
    # La aplicación usa un rol limitado para RLS; las migraciones conservan
    # credenciales administrativas separadas si están definidas.
    usuario = os.getenv("DB_ADMIN_USER", os.environ["DB_USER"]).strip()
    base = os.environ["DB_NAME"].strip()

    try:
        puerto = int(os.environ["DB_PORT"].strip())
    except ValueError as exc:
        raise SystemExit(
            f"DB_PORT debe ser un numero entero (valor actual: "
            f"{os.environ['DB_PORT']!r})."
        ) from exc

    # Aiven exige SSL. Si no se definio DB_SSLMODE y el host no es local,
    # se usa "require" para evitar el error de conexion mas comun.
    sslmode = os.getenv("DB_SSLMODE", "").strip()
    if not sslmode and not _es_host_local(host):
        sslmode = "require"
        print("Aviso: DB_SSLMODE vacio para un host remoto; se usara 'require'.")

    parametros: dict[str, Any] = {
        "host": host,
        "port": puerto,
        "user": usuario,
        "dbname": base,
        "connect_timeout": 30,
        "application_name": "cargar_aiven",
    }

    password = os.getenv("DB_ADMIN_PASSWORD", os.getenv("DB_PASSWORD", ""))
    if password:
        parametros["password"] = password
    if sslmode:
        parametros["sslmode"] = sslmode

    return parametros


def listar_scripts() -> list[Path]:
    """Devuelve los scripts numerados de sql/ en orden, del 01 al ULTIMO_BLOQUE."""
    if not SQL_DIR.is_dir():
        raise SystemExit(f"No existe la carpeta de scripts: {SQL_DIR}")

    encontrados: dict[int, Path] = {}
    for ruta in SQL_DIR.iterdir():
        if not ruta.is_file():
            continue
        coincidencia = PATRON_SCRIPT.match(ruta.name)
        if coincidencia:
            encontrados[int(coincidencia.group(1))] = ruta

    if not encontrados:
        raise SystemExit(f"No se encontraron archivos NN_*.sql en {SQL_DIR}")

    faltantes = [
        numero
        for numero in range(PRIMER_BLOQUE, ULTIMO_BLOQUE + 1)
        if numero not in encontrados
    ]
    if faltantes:
        lista = ", ".join(f"{numero:02d}" for numero in faltantes)
        raise SystemExit(f"Faltan scripts obligatorios en {SQL_DIR}: {lista}")

    # Se incluyen solo los bloques hasta ULTIMO_BLOQUE; los posteriores
    # (16, 17, ...) se aplican aparte cuando corresponda.
    return [
        encontrados[numero]
        for numero in sorted(encontrados)
        if numero <= ULTIMO_BLOQUE
    ]


def _describir_error(exc: psycopg2.Error, sql: str) -> str:
    """Arma un mensaje legible con el detalle que reporta PostgreSQL."""
    diag = exc.diag
    partes: list[str] = []

    mensaje = (diag.message_primary or str(exc)).strip()
    partes.append(f"Mensaje: {mensaje}")

    if diag.message_detail:
        partes.append(f"Detalle: {diag.message_detail.strip()}")
    if diag.hint:
        partes.append(f"Sugerencia: {diag.hint.strip()}")
    if diag.sqlstate:
        partes.append(f"Codigo SQLSTATE: {diag.sqlstate}")

    posicion = diag.statement_position or diag.internal_position
    if posicion and sql:
        try:
            linea = sql.count("\n", 0, int(posicion)) + 1
            partes.append(f"Linea aproximada: {linea}")
        except (TypeError, ValueError):
            pass

    return "\n  ".join(partes)


def ejecutar_scripts(conexion: Any, scripts: list[Path]) -> bool:
    """Ejecuta cada script en orden. Devuelve True si todos terminan bien."""
    total = len(scripts)

    for indice, ruta in enumerate(scripts, start=1):
        print(f"[{indice}/{total}] Ejecutando {ruta.name} ... ", end="", flush=True)
        inicio = time.perf_counter()

        try:
            sql = ruta.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as exc:
            print("ERROR")
            print(f"  No se pudo leer el archivo: {exc}")
            return False

        if not sql.strip():
            print("OMITIDO (archivo vacio)")
            continue

        try:
            with conexion.cursor() as cursor:
                cursor.execute(sql)
        except psycopg2.Error as exc:
            print("ERROR")
            print(f"  Archivo: {ruta}")
            print(f"  {_describir_error(exc, sql)}")
            return False

        duracion = time.perf_counter() - inicio
        print(f"OK ({duracion:.2f} s)")

    return True


def main() -> int:
    print("=" * 70)
    print("Carga de scripts SQL en PostgreSQL - Apex Elite Motorsport")
    print("=" * 70)

    parametros = cargar_configuracion()
    scripts = listar_scripts()

    destino = f"{parametros['host']}:{parametros['port']}/{parametros['dbname']}"
    print(f"Destino : {destino}")
    print(f"Usuario : {parametros['user']}")
    print(f"SSL     : {parametros.get('sslmode', 'deshabilitado')}")
    print(f"Carpeta : {SQL_DIR}")
    print(f"Scripts : {len(scripts)}")
    print("-" * 70)

    try:
        conexion = psycopg2.connect(**parametros)
    except psycopg2.Error as exc:
        print("ERROR: no se pudo conectar a la base de datos.")
        print(f"  {_describir_error(exc, '')}")
        print(
            "  Revisa DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME y "
            "DB_SSLMODE en .env."
        )
        return 1

    try:
        # Cada archivo trae su propio BEGIN/COMMIT, por eso se usa autocommit:
        # asi el script controla la transaccion y no se anidan transacciones.
        conexion.autocommit = True
        exito = ejecutar_scripts(conexion, scripts)
    finally:
        conexion.close()

    print("-" * 70)
    if exito:
        print("Todos los scripts se ejecutaron correctamente.")
        return 0

    print("Proceso detenido por un error. Los scripts anteriores ya quedaron confirmados.")
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nCancelado por el usuario.")
        sys.exit(130)
