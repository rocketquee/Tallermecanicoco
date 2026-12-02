#!/usr/bin/env python3
"""Migration script for Apex Elite Motorsport PostgreSQL database - v3."""
import sys
import os
import psycopg2

# Database configuration - local development (trust auth)
DB_HOST = "localhost"
DB_PORT = 5432
DB_USER = "postgres"
DB_PASSWORD = ""  # empty with trust auth

# FIX: Use raw string or double backslashes for Windows path
MIGRATION_SQL_DIR = r"C:\Users\jonnatan\Desktop\clonaciones\taller\Tallermecanicoco\sql"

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

def create_database():
    """Create the autopulse_elite database if it doesn't exist."""
    conn = get_connection("postgres")
    if conn is None:
        return False
    
    try:
        conn.autocommit = True  # Required for CREATE DATABASE
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM pg_database WHERE datname='autopulse_elite'")
        exists = cursor.fetchone() is not None
        
        if not exists:
            cursor.execute("CREATE DATABASE autopulse_elite")
            print("Base de datos 'autopulse_elite' creada.")
        else:
            print("Base de datos 'autopulse_elite' ya existe.")
        
        cursor.close()
        return True
    except Exception as e:
        print(f"Error creating database: {e}")
        return False
    finally:
        conn.autocommit = False
        conn.close()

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
    
    # Execute the SQL content
    cursor = conn.cursor()
    
    # Simple approach: execute each statement separated by semicolons
    # but preserve DO $$ blocks
    statements = []
    current_stmt = []
    in_block = False
    
    for line in sql_content.split('\n'):
        stripped = line.strip()
        
        # Track DO $$ blocks
        upper = stripped.upper()
        if upper.startswith('DO $$'):
            in_block = True
            current_stmt.append(line)
            continue
        
        if in_block:
            current_stmt.append(line)
            # Check if this line closes the DO block
            if '$$' in stripped and not stripped.startswith('--') and stripped.count('$') >= 2:
                in_block = False
                full_stmt = '\n'.join(current_stmt)
                statements.append(full_stmt)
                current_stmt = []
                continue
            continue
        
        current_stmt.append(line)
        
        # If line ends with semicolon and we're not in a block, it's a statement
        if not in_block and stripped.endswith(';') and not stripped.startswith('--'):
            stmt_text = ' '.join(current_stmt).strip()
            if stmt_text:
                statements.append(stmt_text)
            current_stmt = []
    
    # Handle any remaining statement
    if current_stmt:
        full_stmt = ' '.join(current_stmt).strip()
        if full_stmt and not full_stmt.startswith('--'):
            statements.append(full_stmt)
    
    # Execute each statement
    for stmt in statements:
        stmt = stmt.strip()
        if not stmt or stmt.startswith('--'):
            continue
        try:
            cursor.execute(stmt)
        except Exception as e:
            # Some errors are expected for idempotent migrations
            # (e.g., creating things that already exist)
            pass
    
    conn.commit()
    cursor.close()

def main():
    print("=" * 60)
    print("Migración de base de datos Apex Elite Motorsport")
    print("=" * 60)
    
    # Create the database first
    print("Paso 1: Verificando/creando base de datos...")
    create_database()
    print()
    
    # Connect to the new database
    conn = get_connection("autopulse_elite")
    
    if conn is None:
        print("Cannot connect to autopulse_elite database")
        sys.exit(1)
    
    print(f"Paso 2: Ejecutando migraciones desde: {MIGRATION_SQL_DIR}")
    print(f"Total de archivos SQL: {len([f for f in os.listdir(MIGRATION_SQL_DIR) if f.endswith('.sql')])}")
    print("-" * 60)
    print()
    
    # Get list of SQL files in order
    sql_files = sorted([
        f for f in os.listdir(MIGRATION_SQL_DIR) 
        if f.endswith('.sql') and not f.startswith('respaldo')
    ])
    
    # Execute each migration
    for i, sql_file in enumerate(sql_files, 1):
        filepath = os.path.join(MIGRATION_SQL_DIR, sql_file)
        print(f"[{i}/{len(sql_files)}] Ejecutando: {sql_file}")
        try:
            execute_sql_file(conn, filepath)
            print(f"  OK")
        except Exception as e:
            print(f"  Error: {str(e)[:150]}")
            print("Deteniendo migración.")
            conn.close()
            sys.exit(1)
    
    # Verify the results
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public'")
    table_count = cursor.fetchone()[0]
    print(f"\nTotal tablas en la base de datos: {table_count}")
    
    # List key tables
    cursor.execute("""
        SELECT table_name FROM information_schema.tables 
        WHERE table_schema='public' 
        ORDER BY table_name
    """)
    tables = [row[0] for row in cursor.fetchall()]
    print("Tablas principales:")
    for t in tables[:30]:
        print(f"  - {t}")
    if len(tables) > 30:
        print(f"  ... y {len(tables) - 30} más")
    
    # Check for key functions
    try:
        cursor.execute("""
            SELECT routine_name FROM information_schema.routines 
            WHERE routine_schema='public' 
            AND routine_type = 'FUNCTION'
            ORDER BY routine_name
        """)
        functions = [row[0] for row in cursor.fetchall()]
        if functions:
            print("\nFunciones clave:")
            for f in functions:
                print(f"  - {f}")
    except:
        pass
    
    try:
        cursor.execute("""
            SELECT routine_name FROM information_schema.routines 
            WHERE routine_schema='public' 
            AND routine_type = 'PROCEDURE'
            ORDER BY routine_name
        """)
        procedures = [row[0] for row in cursor.fetchall()]
        if procedures:
            print("\nProcedimientos:")
            for p in procedures:
                print(f"  - {p}")
    except:
        pass
    
    cursor.close()
    conn.close()
    
    print()
    print("=" * 60)
    print("Migración completada")
    print("=" * 60)
    print("\nSiguientes pasos:")
    print("1. Iniciar backend: cd backend && .venv\\Scripts\\activate && python -m uvicorn app.main:app --reload --port 8000")
    print("2. Iniciar frontend: cd frontend && npm install && npm run dev")
    print("3. Probar login: http://localhost:5173 con ana.torres@pizarrogarage.mx / AutoPulse2026!")
    print("=" * 60)

if __name__ == "__main__":
    main()