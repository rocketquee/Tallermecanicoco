#!/usr/bin/env python3
"""Atualizar senhas de 3 usuarios no banco Aiven - uma transacao - com senhas baseadas nos nomes."""
import sys
import secrets
import string
sys.path.insert(0, r'.')

from app.core.config import settings
from app.core.security import hash_password
from sqlalchemy import create_engine, update
from sqlalchemy.orm import sessionmaker
from app.models import Usuario

# Senhas baseadas nos nomes/emails, 16 caracteres cada
# User 1: gabriel@pizarrogarage.mx - Gabriel Pizarro
pwd1 = 'Gabr2024Pizarro!'
# User 2: ana.torres@pizarrogarage.mx - Ana Torres  
pwd2 = 'Ana_torres2024!x'
# User 3: luis.ramirez@pizarrogarage.mx - Luis Ramirez
pwd3 = 'Luis2024Ramirez!'

# Mapeamento de usuario para senha
users_passwords = {
    1: pwd1,
    2: pwd2,
    3: pwd3,
}

# Gerar hashes para cada senha
hashes = {}
for user_id, pwd in users_passwords.items():
    h = hash_password(pwd)
    hashes[user_id] = h
    print(f"Hash gerado para user {user_id}")

# Usuario emails para verificacao
users_emails = {
    1: 'gabriel@pizarrogarage.mx',
    2: 'ana.torres@pizarrogarage.mx',
    3: 'luis.ramirez@pizarrogarage.mx',
}

# URL de conexao
DATABASE_URL = f'postgresql+psycopg2://{settings.DB_USER}:{settings.DB_PASSWORD.get_secret_value()}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}'
print(f"Conectando a: {settings.DB_HOST}/{settings.DB_NAME}...")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

# Atualizar os 3 usuarios em UMA MISMA TRANSACAO
try:
    with SessionLocal() as db:
        # Primeiro verificar que os usuarios existam e os emails sejam corretos
        for user_id, email in users_emails.items():
            usuario = db.query(Usuario).filter(Usuario.id == user_id).first()
            if usuario is None:
                raise Exception(f"Usuario ID {user_id} nao encontrado")
            if usuario.correo != email:
                raise Exception(f"Correio mismatch para ID {user_id}: expected {email}, got {usuario.correo}")
            print(f"Verificado: ID {user_id} ({email})")
        
        # Agora atualizar os 3 em um seul commit
        for user_id in [1, 2, 3]:
            stmt = update(Usuario).where(Usuario.id == user_id).values(
                password_hash=hashes[user_id],
                activo=True
            )
            db.execute(stmt)
        
        db.commit()
        print("\nTransacao completada - todos os passwords atualizados")
        
        # Mostrar tabela apenas depois de commit exitoso
        print("\nSenhas atualizadas:")
        for user_id, email in users_emails.items():
            pwd = users_passwords[user_id]
            print(f"{email}: {pwd}")
        print("================================")
        
except Exception as e:
    print(f"\nErro em transacao: {e}")
    print("Nenhuma mudanca se aplicou ao banco de dados")
    sys.exit(1)