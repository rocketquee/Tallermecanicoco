#!/usr/bin/env python3
import psycopg2
try:
    conn = psycopg2.connect(user="postgres", dbname="autopulse_elite")
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("CREATE TABLE test_table (id INT)")
    print("Table created successfully")
    cur.execute("SELECT * FROM test_table")
    print("Query result:", cur.fetchone())
    cur.execute("DROP TABLE test_table")
    print("Table dropped")
    conn.close()
except Exception as e:
    print(f"Error: {e}")