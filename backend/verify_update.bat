cd /d "%~dp0"
.\.venv\Scripts\python.exe -c "
from app.core.config import settings
from app.core.security import verify_password
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models import Usuario

DATABASE_URL = f'postgresql+psycopg2://{settings.DB_USER}:{settings.DB_PASSWORD.get_secret_value()}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}'
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

with SessionLocal() as db:
    users = db.query(Usuario).filter(Usuario.id.in_([1,2,3])).all()
    for u in users:
        print(f'ID {u.id}: correo={u.correo}, activo={u.activo}, password_hash length={len(u.password_hash)}')
"