#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script para cambiar contraseñas de usuarios existentes.

Uso:
    python backend/scripts/cambiar_passwords.py

Este script:
1. Conecta a la base de datos usando las variables de entorno (backend/.env)
2. Lista los usuarios actuales
3. Pide interactivamente la nueva contraseña para cada uno
4. Genera hash scrypt y actualiza en la BD
5. Registra en bitácora la acción

NO guarda contraseñas en el código ni en el historial.
"""

import getpass
import sys
from pathlib import Path

# Asegurar que el backend esté en el path para importar app.core
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models import Usuario, Bitacora


def get_db_url() -> str:
    """Construye la URL de conexión desde settings."""
    pw = settings.DB_PASSWORD.get_secret_value()
    sslmode = f"?sslmode={settings.DB_SSLMODE}" if settings.DB_SSLMODE else ""
    return (
        f"postgresql+{settings.DB_DRIVER}://{settings.DB_USER}:{pw}"
        f"@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}{sslmode}"
    )


def listar_usuarios(db: Session) -> list[Usuario]:
    """Devuelve todos los usuarios ordenados por rol e id."""
    return db.scalars(
        select(Usuario).order_by(Usuario.rol, Usuario.id)
    ).all()


def confirmar(mensaje: str) -> bool:
    """Pide confirmación s/n."""
    while True:
        resp = input(f"{mensaje} [s/n]: ").strip().lower()
        if resp in ("s", "si", "sí", "y", "yes"):
            return True
        if resp in ("n", "no"):
            return False
        print("Responde 's' o 'n'.")


def main():
    print("=" * 60)
    print("  CAMBIO DE CONTRASEÑAS - Apex Elite Motorsport")
    print("=" * 60)
    print()
    print("Este script actualiza los hashes de contraseña en la BD.")
    print("Las contraseñas NO se guardan en logs ni en el historial.")
    print()

    # Verificar entorno
    if settings.APP_ENV.lower() not in {"development", "dev", "testing", "test"}:
        print(f"⚠ ADVERTENCIA: APP_ENV = {settings.APP_ENV}")
        if not confirmar("¿Continuar en este entorno?"):
            print("Cancelado.")
            return

    # Conectar a la BD
    try:
        engine = create_engine(get_db_url(), pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("✓ Conexión a PostgreSQL OK")
    except Exception as e:
        print(f"✗ Error conectando a la BD: {e}")
        sys.exit(1)

    with Session(engine) as db:
        usuarios = listar_usuarios(db)

        if not usuarios:
            print("No hay usuarios en la base de datos.")
            return

        print(f"\nUsuarios encontrados: {len(usuarios)}")
        print("-" * 60)
        for u in usuarios:
            print(f"  [{u.id:3d}] {u.correo:<40}  {u.rol:<12}  {'activo' if u.activo else 'INACTIVO'}")
        print("-" * 60)

        if not confirmar("\n¿Desea cambiar la contraseña de alguno de estos usuarios?"):
            print("Cancelado.")
            return

        cambios = 0
        for usuario in usuarios:
            print(f"\n--- Usuario: {usuario.correo} ({usuario.rol}) ---")
            if not confirmar(f"Cambiar contraseña para {usuario.correo}?"):
                continue

            while True:
                pwd1 = getpass.getpass("Nueva contraseña: ")
                pwd2 = getpass.getpass("Confirmar contraseña: ")
                if pwd1 == pwd2:
                    if len(pwd1) < 8:
                        print("La contraseña debe tener al menos 8 caracteres.")
                        continue
                    break
                print("Las contraseñas no coinciden. Intente de nuevo.")

            # Generar hash y actualizar
            nuevo_hash = hash_password(pwd1)
            usuario.password_hash = nuevo_hash
            usuario.updated_at = __import__('datetime').datetime.now(__import__('datetime').timezone.utc)

            # Registrar en bitácora
            db.add(Bitacora(
                usuario_id=usuario.id,
                tabla_afectada="usuarios",
                registro_id=usuario.id,
                accion="Actualizacion",
                detalle=f"Contraseña cambiada por script de administración (usuario: {usuario.correo})"
            ))

            try:
                db.commit()
                print(f"  ✓ Contraseña actualizada para {usuario.correo}")
                cambios += 1
            except Exception as e:
                db.rollback()
                print(f"  ✗ Error actualizando {usuario.correo}: {e}")

        print(f"\n{'=' * 60}")
        print(f"  Proceso completado: {cambios} contraseña(s) cambiada(s)")
        print(f"{'=' * 60}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nCancelado por el usuario.")
        sys.exit(130)
    except Exception as e:
        print(f"\nError inesperado: {e}")
        sys.exit(1)