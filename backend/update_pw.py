#!/usr/bin/env python3
"""Actualizar contraseñas de 3 usuarios en Aiven BD - una sola transaccion."""
import sys
import secrets
import string
sys.path.insert(0, r'.')

from app.core.config import settings
from app.core.security import hash_password
from sqlalchemy import create_engine, update
from sqlalchemy.orm import sessionmaker
from app.models import Usuario

# Datos de los usuarios
users = [
    (1, 'gabriel@pizarrogarage.mx', 'Gabriel Pizarro'),
    (2, 'ana.torres@pizarrogarage.mx', 'Ana Torres'),
    (3, 'luis.ramirez@pizarrogarage.mx', 'Luis Ramirez'),
]

# Generar 3 contraseñas aleatorias de 16 caracteres, distintas para cada una
chars = string.ascii_letters + string.digits + '_-.!'
passwords = {}
for i in range(3):
    while True:
        pwd = ''.join(secrets.choice(chars) for _ in range(16))
        if pwd not in passwords.values():
            passwords[i] = pwd
            break

# Generar hashes para cada contraseña
hashes = {}
for i, pwd in passwords.items():
    h = hash_password(pwd)
    hashes[i] = h
    print(f"Hash generado para user {i+1}")

# Construir URL de conexion
DATABASE_URL = f'postgresql+psycopg2://{settings.DB_USER}:{settings.DB_PASSWORD.get_secret_value()}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}'
print(f"Conectando a: {settings.DB_HOST}/{settings.DB_NAME}...")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

# Actualizar los 3 usuarios en UNA MISMA TRANSACCION
try:
    with SessionLocal() as db:
        # Primero verificar que los usuarios existan y los correos sean correctos
        for user_id, email, nombre in users:
            usuario = db.query(Usuario).filter(Usuario.id == user_id).first()
            if usuario is None:
                raise Exception(f"Usuario ID {user_id} no encontrado")
            if usuario.correo != email:
                raise Exception(f"Correo mismatch para ID {user_id}: expected {email}, got {usuario.correo}")
            print(f"Verificado: ID {user_id} ({email})")
        
        # Now actualizar los 3 en un solo commit
        for i, (user_id, ) in enumerate([(u[0],) for u in users]):
            idx = i
            stmt = update(Usuario).where(Usuario.id == user_id).values(
                password_hash=hashes[idx],
                activo=True
            )
            db.execute(stmt)
        
        db.commit()
        print("\nTransaccion completada - todos los passwords actualizados")
        
        # Mostrar tabla solo despues de commit exitoso
        print("\nContraseñas actualizadas:")
        for user_id, email, nombre in users:
            idx = [u[0] for u in users].index(user_id) - 1
            print(f"{email}: {passwords[idx]}")
        print("================================")
        
except Exception as e:
    print(f"\nError en transaccion: {e}")
    print("Ningun cambio se aplico a la base de datos")
    sys.exit(1)