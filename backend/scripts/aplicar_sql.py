#!/usr/bin/env python3
r"""Aplica UN archivo SQL completo contra PostgreSQL usando psycopg2.

El editor web de Aiven limita cada ejecucion a 10 sentencias. Este script evita
ese limite conectandose por conexion directa y enviando el archivo COMPLETO en
una sola llamada ``cursor.execute()``. No se divide por ``;`` porque los bloques
``DO $$ ... $$`` contienen funciones y cuerpos con punto y coma en su interior.

Uso (PowerShell, desde la raiz del repositorio)::

    backend\.venv\Scripts\python.exe backend\scripts\aplicar_sql.py sql\15_cierre_modulo_premium.sql

Lee las credenciales de ``backend/.env`` (DB_HOST, DB_PORT, DB_USER,
DB_PASSWORD, DB_NAME y DB_SSLMODE). Nunca imprime la contrasena.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import psycopg2
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent  # carpeta backend/
ENV_FILE = BASE_DIR / ".env"


def _es_host_local(host: str) -> bool:
    """Indica si el host es local (no requiere SSL)."""
    return host.lower() in {"localhost", "127.0.0.1", "::1", "host.docker.internal"}


def cargar_configuracion() -> dict[str, Any]:
    """Lee backend/.env y arma los parametros de conexion para psycopg2."""
    if not ENV_FILE.is_file():
        raise SystemExit(
            f"No se encontro el archivo {ENV_FILE}.\n"
            "Crea una copia de backend/.env.example llamada backend/.env y "
            "completa los datos de conexion de Aiven."
        )

    load_dotenv(dotenv_path=ENV_FILE, override=False)

    obligatorias = ("DB_HOST", "DB_PORT", "DB_USER", "DB_NAME")
    faltantes = [nombre for nombre in obligatorias if not os.getenv(nombre, "").strip()]
    if faltantes:
        raise SystemExit(
            f"Faltan variables obligatorias en {ENV_FILE}: {', '.join(faltantes)}."
        )

    host = os.environ["DB_HOST"].strip()
    # Las migraciones usan credenciales administrativas si estan definidas.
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
        "application_name": "aplicar_sql",
    }

    password = os.getenv("DB_ADMIN_PASSWORD", os.getenv("DB_PASSWORD", ""))
    if password:
        parametros["password"] = password
    if sslmode:
        parametros["sslmode"] = sslmode

    return parametros


def resolver_ruta(argumento: str) -> Path:
    """Resuelve la ruta del SQL desde el cwd o desde la raiz del repositorio."""
    ruta = Path(argumento).expanduser()
    if ruta.is_absolute():
        return ruta

    candidatos = [Path.cwd() / ruta, BASE_DIR.parent / ruta]
    for candidato in candidatos:
        if candidato.is_file():
            return candidato.resolve()
    return candidatos[0].resolve()


def _describir_error(exc: psycopg2.Error, sql: str) -> str:
    """Arma un mensaje con todo el detalle que reporta PostgreSQL."""
    diag = exc.diag
    partes: list[str] = [str(exc).strip()]

    if diag.message_primary:
        partes.append(f"Mensaje: {diag.message_primary.strip()}")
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

    return "\n".join(partes)


def confirmar(host: str, base: str, archivo: Path) -> bool:
    """Pide al usuario que escriba exactamente 'si' para continuar."""
    print("=" * 70)
    print("Aplicar archivo SQL - Apex Elite Motorsport")
    print("=" * 70)
    print(f"Host   : {host}")
    print(f"Base   : {base}")
    print(f"Archivo: {archivo}")
    print("-" * 70)
    respuesta = input("Escribe 'si' para continuar: ").strip().lower()
    return respuesta == "si"


def main() -> int:
    if len(sys.argv) != 2:
        print(
            "Uso: aplicar_sql.py <ruta_al_archivo.sql>\n"
            "Ejemplo: backend\\scripts\\aplicar_sql.py "
            "sql\\15_cierre_modulo_premium.sql"
        )
        return 2

    archivo = resolver_ruta(sys.argv[1])
    if not archivo.is_file():
        print(f"ERROR: no existe el archivo SQL: {archivo}")
        return 2

    parametros = cargar_configuracion()

    if not confirmar(parametros["host"], parametros["dbname"], archivo):
        print("Cancelado. No se ejecuto nada.")
        return 1

    try:
        sql = archivo.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        print(f"ERROR: no se pudo leer {archivo}:\n{exc}")
        return 1

    if not sql.strip():
        print(f"ERROR: el archivo esta vacio: {archivo}")
        return 1

    conexion = None
    try:
        conexion = psycopg2.connect(**parametros)
        # Los archivos traen su propio BEGIN/COMMIT; con autocommit el script
        # controla la transaccion y no se anidan transacciones.
        conexion.autocommit = True
        with conexion.cursor() as cursor:
            # Se envia el archivo COMPLETO en una sola llamada.
            cursor.execute(sql)
    except psycopg2.Error as exc:
        print("ERROR al aplicar el archivo SQL:")
        print(_describir_error(exc, sql))
        if conexion is not None:
            try:
                conexion.rollback()
            except psycopg2.Error:
                pass
        return 1
    except Exception as exc:  # noqa: BLE001 - se reporta el error completo
        print("ERROR inesperado al aplicar el archivo SQL:")
        print(f"{type(exc).__name__}: {exc}")
        return 1
    finally:
        if conexion is not None:
            conexion.close()

    print("Aplicado correctamente")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nCancelado por el usuario.")
        sys.exit(130)
