#!/usr/bin/env python3
import psycopg2
try:
    conn = psycopg2.connect(user="postgres", dbname="autopulse_elite")
    cur = conn.cursor()
    cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name")
    tables = cur.fetchall()
    print(f"Total tablas: {len(tables)}")
    for t in tables[:20]:
        print(f"  - {t[0]}")
    if len(tables) > 20:
        print(f"  ... y {len(tables) - 20} más")
    conn.close()
except Exception as e:
    print(f"Error: {e}")