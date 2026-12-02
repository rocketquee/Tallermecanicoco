#!/usr/bin/env python3
import os
import importlib.util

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
cur = conn.cursor()
cur.execute("SELECT id, correo, rol, activo, created_at FROM usuarios ORDER BY id")
rows = cur.fetchall()
print("Usuarios en la base de datos:")
for row in rows:
    user_id, correo, rol, activo, created_at = row
    print(f"  ID: {user_id}, Correo: {correo}, Rol: {rol}, Activo: {activo}, Created_at: {created_at}")
    # Get password hash prefix
    cur2 = conn.cursor()
    cur2.execute("SELECT password_hash FROM usuarios WHERE id = %s", (user_id,))
    hash_row = cur2.fetchone()
    if hash_row:
        hash_full = str(hash_row[0])
        hash_prefix = hash_full[:12] if len(hash_full) >= 12 else hash_full
        print(f"    Hash (prefijo 12 chars): {hash_prefix}")
    cur2.close()
cur.close()
conn.close()
print("\nDone.")
