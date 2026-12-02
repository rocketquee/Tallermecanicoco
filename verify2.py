#!/usr/bin/env python3
import psycopg2
try:
    conn = psycopg2.connect(user="postgres", dbname="autopulse_elite")
    cur = conn.cursor()
    
    # Check information_schema
    cur.execute("SELECT schema_name FROM information_schema.schemata WHERE schema_name NOT IN ('pg_catalog', 'information_schema')")
    schemas = cur.fetchall()
    print(f"Schemas: {schemas}")
    
    # Check tables in public schema
    cur.execute("""SELECT table_name, table_type FROM information_schema.tables 
                   WHERE table_schema='public' 
                   ORDER BY table_name""")
    tables = cur.fetchall()
    print(f"Tablas en public: {len(tables)}")
    for t in tables[:20]:
        print(f"  - {t[0]} ({t[1]})")
    
    # Check if tables exist under another schema
    cur.execute("""SELECT table_schema, table_name FROM information_schema.tables 
                   WHERE table_type = 'BASE TABLE' 
                   ORDER BY table_schema, table_name""")
    all_tables = cur.fetchall()
    print(f"Todas las tablas: {len(all_tables)}")
    for t in all_tables[:30]:
        print(f"  - Schema: {t[0]}, Table: {t[1]}")
    
    conn.close()
except Exception as e:
    print(f"Error: {e}")