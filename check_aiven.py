#!/usr/bin/env python3
import os
import psycopg2

env_path = r"C:\Users\jonnatan\Desktop\clonaciones\taller\Tallermecanicoco\backend\.env"
env = {}
with open(env_path) as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            env[key.strip()] = value.strip()

conn = psycopg2.connect(
    host=env["DB_HOST"],
    port=int(env.get("DB_PORT", "5432")),
    user=env["DB_USER"],
    password=env["DB_PASSWORD"],
    dbname=env["DB_NAME"],
    sslmode="require"
)
cur = conn.cursor()
cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name")
tables = cur.fetchall()
print("=== TABLAS EN AIVEN ===")
for t in tables:
    print(t[0])
cur.execute("SELECT view_name FROM information_schema.views WHERE view_schema='public' ORDER BY view_name")
views = cur.fetchall()
print("\n=== Vistas EN AIVEN ===")
for v in views:
    print(v[0])
cur.execute("SELECT column_name, table_name FROM information_schema.columns WHERE table_schema='public' ORDER BY table_name, ordinal_position")
cols = cur.fetchall()
print("\n=== COLUMNAS EN AIVEN ===")
for c in cols:
    print(f"{c[1]}.{c[0]}")
cur.close()
conn.close()
