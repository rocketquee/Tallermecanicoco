"""Utilidades centralizadas para manejo de errores y secuencias en PostgreSQL.

Evita que los routers oculten el motivo real de un fallo de base de datos bajo
un 500 generico y traduce los codigos SQLSTATE mas comunes de PostgreSQL a
respuestas HTTP claras y accionables.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError, IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

logger = logging.getLogger("apex.database")


def _extraer_diagnostico_pg(exc: SQLAlchemyError) -> tuple[str | None, str, str | None, str | None]:
    """Devuelve ``(pgcode, mensaje_primario, detalle, constraint)``."""
    original: Any = getattr(exc, "orig", None)
    pgcode: str | None = getattr(original, "pgcode", None) or getattr(
        original, "sqlstate", None
    )
    diag: Any = getattr(original, "diag", None)
    mensaje_primario: str = (
        getattr(diag, "message_primary", None)
        or (str(original).strip().splitlines()[0] if original else "")
        or str(exc).strip().splitlines()[0]
        or type(exc).__name__
    )
    detalle: str | None = getattr(diag, "message_detail", None)
    constraint: str | None = getattr(diag, "constraint_name", None)
    return pgcode, mensaje_primario, detalle, constraint


def error_bd_a_http(
    exc: SQLAlchemyError,
    mensaje_base: str,
    *,
    detalle_unico: str | None = None,
) -> HTTPException:
    """Convierte un ``SQLAlchemyError`` en un ``HTTPException`` claro y lo registra."""
    pgcode, mensaje_pg, detalle_pg, constraint = _extraer_diagnostico_pg(exc)
    logger.exception(
        "%s [pgcode=%s constraint=%s]: %s | %s",
        mensaje_base,
        pgcode,
        constraint,
        mensaje_pg,
        detalle_pg or "",
    )

    # Trigger de negocio (RAISE EXCEPTION ... ERRCODE = 'P0001')
    if pgcode == "P0001":
        return HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=mensaje_pg,
        )

    # Violacion de unicidad (PK o indice UNIQUE)
    if pgcode == "23505" or isinstance(exc, IntegrityError):
        if pgcode == "23505":
            if constraint and constraint.endswith("_pkey"):
                return HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"{mensaje_base}: la secuencia autoincremental de la tabla "
                        f"esta desincronizada ({constraint}). Ejecuta el script "
                        "sql/19_reparar_secuencias_y_permisos.sql o reinicia el servicio."
                    ),
                )
            if detalle_unico:
                return HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=detalle_unico,
                )
            return HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"{mensaje_base}: ya existe un registro duplicado ({detalle_pg or mensaje_pg})",
            )

    # Violacion de llave foranea
    if pgcode == "23503":
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{mensaje_base}: referencia invalida ({detalle_pg or mensaje_pg})",
        )

    # Violacion de NOT NULL (incluye id sin IDENTITY/secuencia en BD)
    if pgcode == "23502":
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{mensaje_base}: falta un valor obligatorio ({mensaje_pg})",
        )

    # Violacion de CHECK constraint
    if pgcode == "23514":
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{mensaje_base}: valor fuera de las reglas permitidas ({constraint or mensaje_pg})",
        )

    # Tipo de dato o valor ENUM/booleano invalido
    if pgcode in ("22P02", "22003", "22001"):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{mensaje_base}: formato o tipo de dato invalido ({mensaje_pg})",
        )

    # Permisos insuficientes o politica RLS bloqueando la escritura
    if pgcode == "42501":
        return HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"{mensaje_base}: permiso denegado en PostgreSQL ({mensaje_pg}). "
                "Verifica los permisos del usuario de BD o las politicas RLS."
            ),
        )

    # Esquema incompleto en la BD remota (faltan migraciones)
    if pgcode in ("42703", "42P01"):
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                f"{mensaje_base}: esquema de base de datos desactualizado "
                f"({mensaje_pg}). Aplica los scripts SQL pendientes en Aiven."
            ),
        )

    # Error generico de BD: conserva el detalle real para diagnostico.
    if isinstance(exc, DBAPIError) or mensaje_pg:
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"{mensaje_base}: {mensaje_pg}",
        )

    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=mensaje_base,
    )


def confirmar_transaccion(
    db: Session,
    mensaje_base: str,
    *,
    detalle_unico: str | None = None,
) -> None:
    """Ejecuta ``db.commit()`` haciendo rollback y traduciendo errores de BD."""
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise error_bd_a_http(
            exc, mensaje_base, detalle_unico=detalle_unico
        ) from exc


def sincronizar_secuencias_postgresql(engine: Engine) -> list[str]:
    """Sincroniza todas las secuencias ``id`` que esten detras de ``MAX(id)``.

    Es idempotente y segura en arranque: si el usuario de la aplicacion no
    tiene permisos para ejecutar ``setval`` sobre alguna secuencia, registra
    una advertencia y continua sin impedir que la API arranque.
    """
    ajustadas: list[str] = []
    try:
        with engine.connect() as conn:
            filas = conn.execute(
                text(
                    """
                    SELECT
                        c.table_name,
                        pg_get_serial_sequence(
                            format('%I.%I', c.table_schema, c.table_name),
                            c.column_name
                        ) AS seq_name
                    FROM information_schema.columns c
                    JOIN information_schema.tables t
                      ON t.table_schema = c.table_schema
                     AND t.table_name = c.table_name
                    WHERE c.table_schema = 'public'
                      AND t.table_type = 'BASE TABLE'
                      AND c.column_name = 'id'
                    ORDER BY c.table_name
                    """
                )
            ).fetchall()

            for tabla, seq_name in filas:
                if not seq_name:
                    logger.warning(
                        "[startup] La tabla public.%s tiene columna 'id' sin secuencia/IDENTITY.",
                        tabla,
                    )
                    continue
                try:
                    max_id = conn.execute(
                        text(f'SELECT COALESCE(MAX(id), 0) FROM "public"."{tabla}"')
                    ).scalar_one()
                    if max_id and max_id > 0:
                        seq_row = conn.execute(
                            text(f"SELECT last_value, is_called FROM {seq_name}")
                        ).fetchone()
                        if seq_row and (
                            seq_row[0] < max_id
                            or (seq_row[0] == max_id and not seq_row[1])
                        ):
                            conn.execute(
                                text("SELECT setval(:seq, :val, true)"),
                                {"seq": seq_name, "val": int(max_id)},
                            )
                            conn.commit()
                            ajustadas.append(f"{tabla}->{max_id}")
                except Exception as exc:  # noqa: BLE001
                    conn.rollback()
                    logger.warning(
                        "[startup] No se pudo verificar/ajustar secuencia de %s: %s",
                        tabla,
                        exc,
                    )
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "[startup] No se pudo ejecutar la sincronizacion de secuencias: %s",
            exc,
        )
    return ajustadas
