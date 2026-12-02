#!/usr/bin/env python3
import psycopg2
try:
    conn = psycopg2.connect(user="postgres", dbname="autopulse_elite")
    cur = conn.cursor()
    
    # Check all schemas for user tables
    cur.execute("""SELECT table_schema, COUNT(table_name) as cnt 
                   FROM information_schema.tables 
                   WHERE table_type = 'BASE TABLE' 
                   AND table_schema NOT IN ('information_schema', 'pg_catalog')
                   GROUP BY table_schema 
                   ORDER BY cnt DESC""")
    schemas = cur.fetchall()
    print("Schemas con tablas de usuario:")
    for s in schemas:
        print(f"  - {s[0]}: {s[1]} tablas")
    
    # Show all tables by schema
    cur.execute("""SELECT table_schema, table_name FROM information_schema.tables 
                   WHERE table_type = 'BASE TABLE' 
                   AND table_schema NOT IN ('information_schema', 'pg_catalog')
                   ORDER BY table_schema, table_name""")
    all_tables = cur.fetchall()
    print(f"\nTotal tablas de usuario: {len(all_tables)}")
    for t in all_tables[:50]:
        print(f"  - {t[0]}.{t[1]}")
    
    conn.close()
except Exception as e:
    print(f"Error: {e}")