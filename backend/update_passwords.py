#!/usr/bin/env python3
"""Script para actualizar contraseñas de los 3 usuarios principales."""
import sys
sys.path.insert(0, r'.')

from app.core.config import settings
from app.core.security import hash_password
from sqlalchemy import create_engine, update
from sqlalchemy.orm import sessionmaker
from app.models import Usuario

# Generar nuevos hashes con contraseñas temporales
print("Generando hashes de contraseña temporal...")
new_hashes = {}
users = [
    (1, 'gabriel@pizarrogarage.mx', 'Gabriel Pizarro'),
    (2, 'ana.torres@pizarrogarage.mx', 'Ana Torres'),
    (3, 'luis.ramirez@pizarrogarage.mx', 'Luis Ramírez'),
]

for user_id, email, nombre in users:
    pwd = 'TempPass123'  # Contraseña temporal mínima 12 caracteres
    new_hash = hash_password(pwd)
    new_hashes[user_id] = new_hash
    print(f"  {nombre} ({email}): hash generado")

# Actualizar en la base de datos local
DATABASE_URL = f'postgresql+psycopg2://{settings.DB_USER}:{settings.DB_PASSWORD.get_secret_value()}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}'
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

print("\nActualizando base de datos...")
with SessionLocal() as db:
    for user_id, new_hash in new_hashes.items():
        stmt = update(Usuario).where(Usuario.id == user_id).values(password_hash=new_hash, activo=True)
        db.execute(stmt)
        db.commit()
        print(f"  ✓ Actualizado: ID {user_id}")

print("\n¡Contraseñas actualizadas exitosamente!")
print("Los usuarios ahora tienen la contraseña: TempPass123")
print("⚠️ RECORDAR: Antes de desplegar a producción, ejecutar el script oficial:")
print("  cd backend && python scripts/cambiar_passwords.py")