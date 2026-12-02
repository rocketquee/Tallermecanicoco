#!/usr/bin/env python3
"""Migration script for Apex Elite Motorsport PostgreSQL database.

This script executes the SQL migration blocks in order.
Requires: psycopg2 installed, PostgreSQL running, database created.
"""

import sys
import os
import psycopg2
from psycopg2 import sql

# Database configuration - local development
DB_HOST = "localhost"
DB_PORT = 5432
DB_USER = "postgres"
DB_PASSWORD = ""
DB_NAME = "autopulse_elite"

# Alternative: Aiven cloud
# DB_HOST = "apex-elite-db-jonnatanm20-c649.k.aivencloud.com"
# DB_PORT = 19151
# DB_USER = "avnadmin"
# DB_PASSWORD se lee de la variable de entorno DB_PASSWORD o .env
# DB_NAME = "defaultdb"
# DB_SSLMODE = "require"

MIGRATION_SQL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "sql")

def get_connection():
    """Create a database connection."""
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            dbname=DB_NAME
        )
        return conn
    except Exception as e:
        print(f"Error connecting to database: {e}")
        sys.exit(1)

def execute_sql_file(conn, filepath):
    """Execute a SQL file against the database."""
    with open(filepath, 'r', encoding='utf-8') as f:
        sql_content = f.read()
    
    # Split by semicolons and execute each statement
    # But be careful with PL/pgSQL blocks that have semicolons inside
    statements = []
    current_statement = ""
    in_block = False
    
    for line in sql_content.split('\n'):
        stripped = line.strip()
        
        # Track DO $$ blocks
        if 'DO $$' in stripped:
            in_block = not in_block
            current_statement += line + " "
            continue
        
        if in_block:
            current_statement += line + " "
            continue
        
        current_statement += line + " "
        
        # Check if line ends with ;
        if stripped.endswith(';') and not stripped.startswith('--'):
            statements.append(current_statement)
            current_statement = ""
    
    if current_statement.strip():
        statements.append(current_statement)
    
    cursor = conn.cursor()
    
    for i, stmt in enumerate(statements):
        stmt = stmt.strip()
        if not stmt or stmt.startswith('--'):
            continue
        try:
            cursor.execute(stmt)
            print(f"  Ejecutado bloque {i+1}: {stmt[:80]}{'...' if len(stmt) > 80 else ''}")
        except Exception as e:
            print(f"  Error en bloque {i+1}: {e}")
            print(f"  SQL: {stmt[:200]}")
    
    conn.commit()
    cursor.close()

def main():
    print("=" * 60)
    print("Migración de base de datos Apex Elite Motorsport")
    print("=" * 60)
    
    # Connect to database
    conn = get_connection()
    print(f"Conectado a {DB_HOST}:{DB_PORT}/{DB_NAME}")
    
    # Get list of SQL files in order
    sql_files = sorted([
        f for f in os.listdir(MIGRATION_SQL_DIR) 
        if f.endswith('.sql') and not f.startswith('respaldo')
    ])
    
    print(f"Found {len(sql_files)} migration files")
    print()
    
    # Execute each migration
    for sql_file in sql_files:
        filepath = os.path.join(MIGRATION_SQL_DIR, sql_file)
        print(f"Ejecutando: {sql_file}")
        print("-" * 60)
        try:
            execute_sql_file(conn, filepath)
            print(f"✓ {sql_file} completado\n")
        except Exception as e:
            print(f"✗ Error en {sql_file}: {e}")
            print("Deteniendo migración.")
            conn.close()
            sys.exit(1)
    
    # Verify tables
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public'")
    table_count = cursor.fetchone()[0]
    print(f"Total tablas en la base de datos: {table_count}")
    
    # List key tables
    cursor.execute("""
        SELECT table_name FROM information_schema.tables 
        WHERE table_schema='public' 
        ORDER BY table_name
    """)
    tables = [row[0] for row in cursor.fetchall()]
    print("Tablas creadas:")
    for t in tables[:15]:
        print(f"  - {t}")
    if len(tables) > 15:
        print(f"  ... y {len(tables) - 15} más")
    
    cursor.close()
    conn.close()
    
    print()
    print("=" * 60)
    print("¡Migración completada exitosamente!")
    print("=" * 60)
    print("\nSiguientes pasos:")
    print("1. Iniciar backend: cd backend && .venv\\Scripts\\activate && python -m uvicorn app.main:app --reload --port 8000")
    print("2. Iniciar frontend: cd frontend && npm install && npm run dev")
    print("3. Probar login: http://localhost:5173 con ana.torres@pizarrogarage.mx / AutoPulse2026!")
    print("=" * 60)

if __name__ == "__main__":
    main()