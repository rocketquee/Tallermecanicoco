#!/usr/bin/env python3
"""
Script: cambiar_passwords.py
Propósito: Cambiar la contraseña de los 3 usuarios (Gabriel, Ana, Luis)
- Pide por consola una contraseña NUEVA (oculta con getpass, mínimo 12 caracteres)
- Genera el hash con la misma función que usa la aplicación (hash_password)
- Activa la cuenta (activo = True)
- Actualiza solo password_hash y activo en la BD
- Si un usuario no existe, lo reporta sin crearlo
- No imprime ninguna contraseña en pantalla
"""

import getpass
import sys
import os

# Añadir el directorio del proyecto al path para importar la app
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.security import hash_password
from app.models import Usuario
from app.core.database import get_db, engine
from sqlalchemy.orm import Session
from sqlalchemy import select, update

# Credenciales fijas de los usuarios (IDs conocidos del bloque 7)
USUARIOS = [
    {"id": 1, "correo": "gabriel@pizarrogarage.mx", "nombre": "Gabriel Pizarro"},
    {"id": 2, "correo": "ana.torres@pizarrogarage.mx", "nombre": "Ana Torres"},
    {"id": 3, "correo": "luis.ramirez@pizarrogarage.mx", "nombre": "Luis Ramírez"},
]


def usuario_existe(db: Session, user_id: int) -> bool:
    """Verifica si un usuario existe en la BD."""
    resultado = db.scalar(select(Usuario).where(Usuario.id == user_id))
    return resultado is not None


def main():
    print("Script para cambiar contraseñas de usuarios Apex Elite Motorsport")
    print("=" * 60)
    print("Se actualizarán las contraseñas de los 3 usuarios principales.\n")

    cambios = 0

    for usuario_info in USUARIOS:
        user_id = usuario_info["id"]
        correo = usuario_info["correo"]
        nombre = usuario_info["nombre"]

        # Verificar si el usuario existe
        # Usamos el patrón del proyecto: importar get_db y crear sesión
        from app.core.database import SessionLocal
        db = SessionLocal()

        try:
            if not usuario_existe(db, user_id):
                print(f"  ✗ Usuario ID {user_id} ({correo}): NO existe en la base de datos. Se omite.")
                continue

            # Pedir nueva contraseña por consola (oculta)
            while True:
                pwd = getpass.getpass(f"Nueva contraseña para {nombre} (mínimo 12 caracteres): ")
                if len(pwd) < 12:
                    print("  ⚠ La contraseña debe tener al menos 12 caracteres. Intente de nuevo.")
                else:
                    break

            pwd_confirm = getpass.getpass("Confirmar contraseña: ")
            if pwd != pwd_confirm:
                print("  ❌ Las contraseñas no coinciden. Intente de nuevo.")
                continue

            # Generar hash con la misma función que usa la aplicación
            nuevo_hash = hash_password(pwd)

            # Actualizar: generar nuevo hash y asegurar activo=True
            stmt = (
                update(Usuario)
                .where(Usuario.id == user_id)
                .values(password_hash=nuevo_hash, activo=True)
            )
            db.execute(stmt)
            db.commit()

            print(f"  ✓ Usuario ID {user_id} ({correo}): contraseña actualizada y cuenta activada.")
            cambios += 1

        except Exception as e:
            db.rollback()
            print(f"  ❌ Error al actualizar usuario ID {user_id}: {e}")
        finally:
            db.close()

    print("\n" + "=" * 60)
    print(f"Proceso completado: {cambios} de {len(USUARIOS)} usuarios actualizados.")
    if cambios == len(USUARIOS):
        print("Todas las contraseñas han sido cambiadas exitosamente.")
    else:
        print("Algunos usuarios no pudieron ser actualizados. Revisa los errores arriba.")


if __name__ == "__main__":
    main()
