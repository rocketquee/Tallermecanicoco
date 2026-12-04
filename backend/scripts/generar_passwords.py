#!/usr/bin/env python3
"""
Script: generar_passwords.py
Genera contraseñas ALEATORIAS para Gabriel, Ana y Luis, las guarda hasheadas
con hash_password de la app y las muestra UNA sola vez en la terminal.
Todo se actualiza en UNA transacción.
"""

import os
import secrets
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import update  # noqa: E402

from app.core.database import SessionLocal, engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models import Usuario  # noqa: E402

USUARIOS = [
    {"id": 1, "correo": "gabriel@pizarrogarage.mx", "nombre": "Gabriel Pizarro"},
    {"id": 2, "correo": "ana.torres@pizarrogarage.mx", "nombre": "Ana Torres"},
    {"id": 3, "correo": "luis.ramirez@pizarrogarage.mx", "nombre": "Luis Ramírez"},
]

MINUSCULAS = "abcdefghijkmnpqrstuvwxyz"
MAYUSCULAS = "ABCDEFGHJKLMNPQRSTUVWXYZ"
DIGITOS = "23456789"
SIMBOLOS = "-_.!"
ALFABETO = MINUSCULAS + MAYUSCULAS + DIGITOS + SIMBOLOS
LONGITUD = 16


def generar_password() -> str:
    while True:
        pwd = "".join(secrets.choice(ALFABETO) for _ in range(LONGITUD))
        if (
            any(c in MINUSCULAS for c in pwd)
            and any(c in MAYUSCULAS for c in pwd)
            and any(c in DIGITOS for c in pwd)
        ):
            return pwd


def main() -> None:
    destino = engine.url
    print("Generar contraseñas nuevas - Apex Elite Motorsport")
    print("=" * 60)
    print(f"Servidor: {destino.host}")
    print(f"Base de datos: {destino.database}")
    print("Se cambiará la contraseña de Gabriel, Ana y Luis.\n")

    if input("Escribe SI para continuar: ").strip().upper() != "SI":
        print("Cancelado. No se cambió nada.")
        return

    nuevas = {u["id"]: generar_password() for u in USUARIOS}
    hashes = {uid: hash_password(pwd) for uid, pwd in nuevas.items()}

    db = SessionLocal()
    try:
        for u in USUARIOS:
            resultado = db.execute(
                update(Usuario)
                .where(Usuario.id == u["id"], Usuario.correo == u["correo"])
                .values(password_hash=hashes[u["id"]], activo=True)
            )
            if resultado.rowcount != 1:
                raise RuntimeError(
                    f"No se encontró al usuario ID {u['id']} con el correo {u['correo']}. "
                    "No se cambió ninguna contraseña."
                )
        db.commit()
    except Exception as error:
        db.rollback()
        print(f"\nERROR: {error}")
        print("No se cambió ninguna contraseña.")
        sys.exit(1)
    finally:
        db.close()

    print("\n" + "=" * 60)
    print("LISTO. Contraseñas nuevas (se muestra UNA sola vez):\n")
    for u in USUARIOS:
        print(f"  {u['nombre']:<18} {u['correo']:<32} {nuevas[u['id']]}")


if __name__ == "__main__":
    main()