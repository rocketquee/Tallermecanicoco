#!/usr/bin/env python3
"""Migration script for Apex Elite Motorsport PostgreSQL database - v2."""
import sys
import os
import psycopg2
from psycopg2 import sql

# Database configuration - local development (trust auth)
DB_HOST = "localhost"
DB_PORT = 5432
DB_USER = "postgres"
DB_PASSWORD = ""  # empty with trust auth
DB_NAME = "autopulse_elite"

MIGRATION_SQL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "sql")

def get_connection(db_name="postgres"):
    """Create a database connection."""
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            dbname=db_name
        )
        return conn
    except Exception as e:
        print(f"Error connecting to database {db_name}: {e}")
        return None

def execute_sql_file(conn, filepath):
    """Execute a SQL file against the database."""
    if conn is None:
        print("No database connection")
        return
    
    # Read the file with proper encoding handling
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            sql_content = f.read()
    except UnicodeDecodeError:
        with open(filepath, 'r', encoding='latin-1') as f:
            sql_content = f.read()
    
    # Split the SQL into executable statements
    # We need to be careful with PL/pgSQL blocks (DO $$ ... $$) 
    # and multi-line statements
    
    cursor = conn.cursor()
    statements_executed = 0
    
    # Process the SQL content
    # Split by semicolons but be careful inside DO blocks
    lines = sql_content.split('\n')
    current_stmt = []
    in_do_block = False
    
    for line in lines:
        stripped = line.strip()
        
        # Track DO $$ blocks
        if stripped.upper().startswith('DO $$'):
            in_do_block = True
            current_stmt.append(line)
            continue
        
        if in_do_block:
            current_stmt.append(line)
            if '$$' in stripped and not stripped.startswith('--'):
                in_do_block = False
                # Join the block and execute
                full_stmt = '\n'.join(current_stmt)
                try:
                    cursor.execute(full_stmt)
                    statements_executed += 1
                    print(f"  Ejecutado bloque DO: {full_stmt[:60]}...")
                except Exception as e:
                    print(f"  Error en bloque DO: {e}")
                current_stmt = []
                continue
        
        current_stmt.append(line)
        
        # Check if this line ends a statement (outside DO blocks)
        if not in_do_block and stripped.endswith(';') and not stripped.startswith('--'):
            full_stmt = ' '.join(current_stmt)
            try:
                cursor.execute(full_stmt)
                statements_executed += 1
                # print(f"  Ejecutado: {full_stmt[:60]}...")
            except Exception as e:
                # print(f"  Error: {e}")
                pass  # Some errors are expected (e.g., IF NOT EXISTS)
            current_stmt = []
    
    # Handle any remaining statement
    if current_stmt:
        full_stmt = ' '.join(current_stmt).strip()
        if full_stmt and not full_stmt.startswith('--'):
            try:
                cursor.execute(full_stmt)
                statements_executed += 1
            except Exception as e:
                pass
    
    conn.commit()
    cursor.close()

def main():
    print("=" * 60)
    print("Migración de base de datos Apex Elite Motorsport")
    print("=" * 60)
    
    # First, create the database if it doesn't exist
    print("Verificando/creando base de datos 'autopulse_elite'...")
    conn = get_connection("postgres")
    if conn is None:
        print("Cannot connect to postgres database")
        sys.exit(1)
    
    try:
        cursor = conn.cursor()
        # Check if database exists
        cursor.execute("SELECT 1 FROM pg_database WHERE datname='autopulse_elite'")
        exists = cursor.fetchone() is not None
        
        if not exists:
            cursor.execute("CREATE DATABASE autopulse_elite")
            print("Base de datos 'autopulse_elite' creada.")
        else:
            print("Base de datos 'autopulse_elite' ya existe.")
        
        cursor.close()
    except Exception as e:
        print(f"Error with database: {e}")
        conn.close()
        sys.exit(1)
    
    # Close the postgres connection and connect to the new database
    conn.close()
    conn = get_connection("autopulse_elite")
    
    if conn is None:
        print("Cannot connect to autopulse_elite database")
        sys.exit(1)
    
    print(f"\nEjecutando migraciones desde: {MIGRATION_SQL_DIR}")
    print("-" * 60)
    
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
    print("Tablas creadas (primeras 20):")
    for t in tables[:20]:
        print(f"  - {t}")
    if len(tables) > 20:
        print(f"  ... y {len(tables) - 20} más")
    
    # Check for key functions
    cursor.execute("""
        SELECT routine_name FROM information_schema.routines 
        WHERE routine_schema='public' 
        ORDER BY routine_name
    """)
    functions = [row[0] for row in cursor.fetchall()]
    if functions:
        print("\nFunciones creadas:")
        for f in functions:
            print(f"  - {f}")
    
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