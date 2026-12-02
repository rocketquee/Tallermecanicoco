#!/usr/bin/env python3
import psycopg2
try:
    conn = psycopg2.connect(user="postgres", dbname="postgres")
    print("Connected successfully!")
    cur = conn.cursor()
    cur.execute("SELECT 1 as test")
    print("Query result:", cur.fetchone())
    conn.close()
except Exception as e:
    print(f"Error: {e}")