"""Punto de entrada de la API de Apex Elite Motorsport."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import engine, get_db
from app.core.db_errors import sincronizar_secuencias_postgresql
from app.core.rate_limit import RateLimitMiddleware, login_limiter
from app.routers import (
    auth,
    auditoria,
    autorizaciones,
    catalogo,
    citas,
    clientes,
    compras,
    dashboard,
    dashboard_premium,
    danos,
    facturacion,
    fotos,
    inspecciones,
    mecanicos,
    notas,
    ordenes,
    pagos,
    parametros,
    polizas,
    proveedores,
    refacciones,
    reportes,
    servicios,
    tiempos,
    usuarios,
    vehiculos,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Avisa al arrancar si PostgreSQL no responde (no impide levantar la API)."""
    print(f"[startup] CORS origenes exactos: {settings.cors_origins}")
    if settings.cors_origin_regex:
        print(f"[startup] CORS regex de comodines: {settings.cors_origin_regex}")
    if "*" in settings.cors_origins:
        print(
            "[startup] ADVERTENCIA: CORS_ORIGINS permite cualquier origen. "
            "En produccion define el dominio exacto de Vercel."
        )
    elif not settings.cors_origins and not settings.cors_origin_regex:
        print(
            "[startup] ADVERTENCIA: no hay origenes CORS validos; "
            "el navegador bloqueara al frontend."
        )
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print(f"[startup] Conexion a PostgreSQL OK -> {settings.DB_NAME}")
        ajustadas = sincronizar_secuencias_postgresql(engine)
        if ajustadas:
            print(f"[startup] Secuencias sincronizadas automaticamente: {', '.join(ajustadas)}")
    except Exception as exc:
        print(f"[startup] ADVERTENCIA: sin conexion a PostgreSQL -> {exc}")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description="API de gestion para Apex Elite Motorsport.",
    lifespan=lifespan,
)

# Rate limiting para login (5 intentos / 15 min por IP+email)
# Se aplica ANTES que CORS para bloquear temprano
app.add_middleware(
    RateLimitMiddleware,
    limiter=login_limiter,
    rutas=["/api/v1/login", "/api/v1/login/token"],
)

# El frontend (Vercel) llama a esta API desde otro origen. CORS_ORIGINS define
# los origenes exactos permitidos y CORS_ORIGIN_REGEX cubre los comodines
# (por ejemplo https://*.vercel.app para previews). Se declaran metodos y
# encabezados concretos: el login usa POST con Content-Type JSON y, ya
# autenticado, el header Authorization. allow_credentials queda en False
# porque el JWT viaja en Authorization (no en cookies) y porque "*" no es
# compatible con credenciales.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
    max_age=600,
)

# Modulos de la API. Cada router define su prefijo corto (/clientes) y aqui
# se le antepone /api/v1.
app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(auditoria.router, prefix=settings.API_V1_PREFIX)
app.include_router(dashboard.router, prefix=settings.API_V1_PREFIX)
app.include_router(dashboard_premium.router, prefix=settings.API_V1_PREFIX)
app.include_router(clientes.router, prefix=settings.API_V1_PREFIX)
app.include_router(vehiculos.router, prefix=settings.API_V1_PREFIX)
app.include_router(ordenes.router, prefix=settings.API_V1_PREFIX)
app.include_router(inspecciones.router, prefix=settings.API_V1_PREFIX)
app.include_router(fotos.router, prefix=settings.API_V1_PREFIX)
app.include_router(danos.router, prefix=settings.API_V1_PREFIX)
app.include_router(tiempos.router, prefix=settings.API_V1_PREFIX)
app.include_router(notas.router, prefix=settings.API_V1_PREFIX)
app.include_router(refacciones.router, prefix=settings.API_V1_PREFIX)
app.include_router(servicios.router, prefix=settings.API_V1_PREFIX)
app.include_router(mecanicos.router, prefix=settings.API_V1_PREFIX)
app.include_router(usuarios.router, prefix=settings.API_V1_PREFIX)
app.include_router(proveedores.router, prefix=settings.API_V1_PREFIX)
app.include_router(compras.router, prefix=settings.API_V1_PREFIX)
app.include_router(pagos.router, prefix=settings.API_V1_PREFIX)
app.include_router(parametros.router, prefix=settings.API_V1_PREFIX)
app.include_router(polizas.router, prefix=settings.API_V1_PREFIX)
app.include_router(facturacion.router, prefix=settings.API_V1_PREFIX)
app.include_router(autorizaciones.router, prefix=settings.API_V1_PREFIX)
app.include_router(reportes.router, prefix=settings.API_V1_PREFIX)
app.include_router(catalogo.router, prefix=settings.API_V1_PREFIX)
app.include_router(citas.router, prefix=settings.API_V1_PREFIX)


@app.get("/", tags=["inicio"])
def raiz() -> dict[str, str]:
    """Datos basicos de la API y atajos utiles."""
    return {
        "app": settings.APP_NAME,
        "ambiente": settings.APP_ENV,
        "docs": "/docs",
        "salud": f"{settings.API_V1_PREFIX}/salud",
        "login": f"{settings.API_V1_PREFIX}/login",
        "dashboard_valor_custodia": (
            f"{settings.API_V1_PREFIX}/dashboard/valor-custodia"
        ),
        "clientes": f"{settings.API_V1_PREFIX}/clientes",
        "vehiculos": f"{settings.API_V1_PREFIX}/vehiculos",
        "ordenes": f"{settings.API_V1_PREFIX}/ordenes",
        "refacciones": f"{settings.API_V1_PREFIX}/refacciones",
        "servicios": f"{settings.API_V1_PREFIX}/servicios",
        "usuarios": f"{settings.API_V1_PREFIX}/usuarios",
        "proveedores": f"{settings.API_V1_PREFIX}/proveedores",
        "compras": f"{settings.API_V1_PREFIX}/compras",
    }


@app.get(f"{settings.API_V1_PREFIX}/salud", tags=["inicio"])
def salud(db: Session = Depends(get_db)) -> dict[str, object]:
    """Comprueba API y base de datos en una sola llamada."""
    version_postgresql = db.execute(text("SHOW server_version")).scalar_one()
    tablas = db.execute(
        text(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema = current_schema()"
        )
    ).scalar_one()
    return {
        "estado": "ok",
        "postgresql": version_postgresql,
        "base_de_datos": settings.DB_NAME,
        "tablas": tablas,
    }
