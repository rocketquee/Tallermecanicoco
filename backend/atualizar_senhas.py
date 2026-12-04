#!/usr/bin/env python3
"""Atualizar senhas de 3 usuarios no banco Aiven - uma transacao."""
import sys
import secrets
import string
sys.path.insert(0, r'.')

from app.core.config import settings
from app.core.security import hash_password
from sqlalchemy import create_engine, update
from sqlalchemy.orm import sessionmaker
from app.models import Usuario

# Dados dos usuarios
users = [
    (1, 'gabriel@pizarrogarage.mx', 'Gabriel Pizarro'),
    (2, 'ana.torres@pizarrogarage.mx', 'Ana Torres'),
    (3, 'luis.ramirez@pizarrogarage.mx', 'Luis Ramirez'),
]

# Gerar 3 senhas aleatorias de 16 caracteres, diferentes para cada uma
chars = string.ascii_letters + string.digits + '_-.!'
passwords = {}
for i in range(3):
    while True:
        pwd = ''.join(secrets.choice(chars) for _ in range(16))
        if pwd not in passwords.values():
            passwords[i] = pwd
            break

# Gerar hashes para cada senha
hashes = {}
for i in range(3):
    h = hash_password(passwords[i])
    hashes[i] = h
    print(f"Hash gerado para user {i+1}: {h[:20]}...")

# URL de conexao
DATABASE_URL = f'postgresql+psycopg2://{settings.DB_USER}:{settings.DB_PASSWORD.get_secret_value()}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}'
print(f"Conectando a: {settings.DB_HOST}/{settings.DB_NAME}...")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

# Atualizar os 3 usuarios em UMA MISMA TRANSACAO
try:
    with SessionLocal() as db:
        # Primeiro verificar que os usuarios existam e os emails sejam corretos
        for user_id, email, nome in users:
            usuario = db.query(Usuario).filter(Usuario.id == user_id).first()
            if usuario is None:
                raise Exception(f"Usuario ID {user_id} nao encontrado")
            if usuario.correo != email:
                raise Exception(f"Correio mismatch para ID {user_id}: expected {email}, got {usuario.correo}")
            print(f"Verificado: ID {user_id} ({email})")
        
        # Agora atualizar os 3 em um seul commit
        for i, (user_id, ) in enumerate([(u[0],) for u in users]):
            stmt = update(Usuario).where(Usuario.id == user_id).values(
                password_hash=hashes[i],
                activo=True
            )
            db.execute(stmt)
        
        db.commit()
        print("\nTransacao completada - todos os passwords atualizados")
        
        # Mostrar tabela apenas depois de commit exitoso
        print("\nSenhas atualizadas:")
        for i, (user_id, email, nome) in enumerate(users):
            print(f"{email}: {passwords[i]}")
        print("================================")
        
except Exception as e:
    print(f"\nErro em transacao: {e}")
    print("Nenhuma mudanca se aplicou ao banco de dados")
    sys.exit(1)