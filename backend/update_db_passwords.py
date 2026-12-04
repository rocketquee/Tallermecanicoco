#!/usr/bin/env python3
"""Script para actualizar contraseñas de los 3 usuarios principales en Aiven."""
import sys
import secrets
import string
sys.path.insert(0, r'.')

from app.core.config import settings
from app.core.security import hash_password
from sqlalchemy import create_engine, update
from sqlalchemy.orm import sessionmaker
from app.models import Usuario

# Correos de los usuarios a actualizar
users = [
    (1, 'gabriel@pizarrogarage.mx', 'Gabriel Pizarro'),
    (2, 'ana.torres@pizarrogarage.mx', 'Ana Torres'),
    (3, 'luis.ramirez@pizarrogarage.mx', 'Luis Ramirez'),
]

# Character set: uppercase, lowercase, numbers, and some of - _ . !
chars = string.ascii_letters + string.digits + '_-.!'

# Generar 3 contraseñas aleatorias de 16 caracteres, distintas para cada una
passwords = {}
hashes = {}
for user_id, email, nombre in users:
    while True:
        pwd = ''.join(secrets.choice(chars) for _ in range(16))
        # Asegurarnos de que cada contraseña sea distinta
        if pwd not in passwords.values():
            passwords[user_id] = pwd
            break
    
    h = hash_password(pwd)
    hashes[user_id] = h
    print(f"Generado hash para {nombre} ({email})")

# Construir URL de conexion DATABASE_URL desde .env
DATABASE_URL = f'postgresql+psycopg2://{settings.DB_USER}:{settings.DB_PASSWORD.get_secret_value()}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}'
print(f"Conectando a: {settings.DB_HOST}/{settings.DB_NAME}...")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

# Actualizar en la base de datos - TODO EN UNA MISMA TRANSACCION
try:
    with SessionLocal() as db:
        for user_id, email, nombre in users:
            # Verificar que el usuario existe y el correo coincide
            usuario = db.query(Usuario).filter(Usuario.id == user_id).first()
            if usuario is None:
                raise Exception(f"Usuario ID {user_id} no encontrado")
            if usuario.correo != email:
                raise Exception(f"Correo mismatch para ID {user_id}: expected {email}, got {usuario.correo}")
            
            # Actualizar password_hash y activo=True
            stmt = update(Usuario).where(Usuario.id == user_id).values(
                password_hash=hashes[user_id],
                activo=True
            )
            db.execute(stmt)
            print(f"Preparado: ID {user_id} ({email})")
        
        # Commit unico - si falla, ninguno se guarda
        db.commit()
        print("\nTransaccion completada exitosamente - todas las contraseñas actualizadas")
        
        # Mostrar tabla de correos y contraseñas nuevas (solo despues de commit exitoso)
        print("\nContraseñas actualizadas:")
        for user_id, email, nombre in users:
            pwd = passwords[user_id]
            print(f"{email}: {pwd}")
        print("================================")
        
except Exception as e:
    print(f"\nError en la transaccion: {e}")
    print("Ningun cambio se ha aplicado a la base de datos")
    sys.exit(1)