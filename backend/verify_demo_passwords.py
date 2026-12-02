#!/usr/bin/env python3
import os
import importlib.util

# Cargar variables del .env
env_path = r"C:\Users\jonnatan\Desktop\clonaciones\taller\Tallermecanicoco\backend\.env"
env = {}
with open(env_path) as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            env[key.strip()] = value.strip()

db_host = env['DB_HOST']
db_port = env.get('DB_PORT', '5432')
db_user = env['DB_USER']
db_password = env['DB_PASSWORD']
db_name = env['DB_NAME']

import psycopg2
conn = psycopg2.connect(
    host=db_host,
    port=int(db_port),
    user=db_user,
    password=db_password,
    dbname=db_name,
    sslmode='require'
)

from app.core.security import verify_password

# Queries
cur = conn.cursor()
cur.execute("SELECT id, correo, password_hash, activo, rol FROM usuarios ORDER BY id")
rows = cur.fetchall()

print("Verificación de contraseñas en memoria (usando verify_password del proyecto):\n")
demo_password = "AutoPulse2026!"

for row in rows:
    user_id, correo, password_hash, activo, rol = row
    result = verify_password(demo_password, password_hash)
    print(f"ID {user_id}: {correo}")
    print(f"  Rol: {rol}, Activo: {activo}")
    print(f"  Hash empieza con: {str(password_hash)[:20]}...")
    print(f"  verify_password('{demo_password}', hash) = {result}")
    print()

cur.close()
conn.close()
print("Verificación completada.")
