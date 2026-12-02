"""Endpoints del catálogo de marcas y modelos (Bloque 12 - Módulo Premium).

GET públicos (cualquier rol autenticado): listar marcas y modelos para selectores.
POST/PUT solo Administrador: gestión del catálogo.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import UsuarioActual, get_current_user, requiere_roles
from app.models import CatalogoMarca, CatalogoModelo
from app.schemas.catalogo import (
    CatalogoMarcaCreate,
    CatalogoMarcaOut,
    CatalogoMarcaUpdate,
    CatalogoModeloCreate,
    CatalogoModeloOut,
    CatalogoModeloUpdate,
)

router = APIRouter(
    prefix="/catalogo",
    tags=["Catalogo"],
    dependencies=[Depends(get_current_user)],
)


# ------------------------------
# Marcas
# ------------------------------
@router.get(
    "/marcas",
    response_model=list[CatalogoMarcaOut],
    summary="Listar marcas del catálogo",
    description="Selector para el alta/edición de vehículos. Solo lectura, todos los roles.",
)
def listar_marcas(
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
    solo_activas: Annotated[bool, Query(description="Solo marcas activas")] = True,
    solo_lujo: Annotated[bool, Query(description="Solo marcas de lujo")] = False,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> list[CatalogoMarcaOut]:
    stmt = select(CatalogoMarca).order_by(CatalogoMarca.nombre)
    if solo_activas:
        stmt = stmt.where(CatalogoMarca.activo.is_(True))
    if solo_lujo:
        stmt = stmt.where(CatalogoMarca.es_lujo.is_(True))
    stmt = stmt.offset(skip).limit(limit)
    return db.scalars(stmt).all()


@router.get(
    "/marcas/{marca_id}",
    response_model=CatalogoMarcaOut,
    summary="Obtener una marca",
    description="Detalle de una marca del catálogo.",
)
def obtener_marca(
    marca_id: int,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> CatalogoMarcaOut:
    marca = db.get(CatalogoMarca, marca_id)
    if marca is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Marca {marca_id} no encontrada",
        )
    return marca


@router.post(
    "/marcas",
    response_model=CatalogoMarcaOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear marca",
    description="Solo Administrador.",
    dependencies=[Depends(requiere_roles("Administrador"))],
)
def crear_marca(
    payload: CatalogoMarcaCreate,
    response: Response,
    db: Session = Depends(get_db),
) -> CatalogoMarca:
    # Validar nombre único
    existe = db.scalar(
        select(CatalogoMarca).where(CatalogoMarca.nombre == payload.nombre.strip())
    )
    if existe:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"La marca '{payload.nombre}' ya existe",
        )

    marca = CatalogoMarca(
        nombre=payload.nombre.strip(),
        pais_origen=payload.pais_origen.strip() if payload.pais_origen else None,
        es_lujo=payload.es_lujo,
    )
    db.add(marca)
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo crear la marca",
        ) from exc
    db.refresh(marca)
    response.headers["Location"] = f"{settings.API_V1_PREFIX}/catalogo/marcas/{marca.id}"
    return marca


@router.put(
    "/marcas/{marca_id}",
    response_model=CatalogoMarcaOut,
    summary="Actualizar marca",
    description="Actualización parcial. Solo Administrador.",
    dependencies=[Depends(requiere_roles("Administrador"))],
)
def actualizar_marca(
    marca_id: int,
    payload: CatalogoMarcaUpdate,
    db: Session = Depends(get_db),
) -> CatalogoMarca:
    marca = db.get(CatalogoMarca, marca_id)
    if marca is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Marca {marca_id} no encontrada",
        )

    datos = payload.model_dump(exclude_unset=True)
    if not datos:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Envíe al menos un campo para actualizar",
        )

    if "nombre" in datos:
        nuevo_nombre = datos["nombre"].strip()
        existe = db.scalar(
            select(CatalogoMarca).where(
                CatalogoMarca.nombre == nuevo_nombre, CatalogoMarca.id != marca_id
            )
        )
        if existe:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"La marca '{nuevo_nombre}' ya existe",
            )
        datos["nombre"] = nuevo_nombre

    for campo, valor in datos.items():
        setattr(marca, campo, valor)

    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo actualizar la marca",
        ) from exc
    db.refresh(marca)
    return marca


# ------------------------------
# Modelos
# ------------------------------
@router.get(
    "/modelos",
    response_model=list[CatalogoModeloOut],
    summary="Listar modelos del catálogo",
    description="Selector dependiente filtrado por marca_id. Solo lectura, todos los roles.",
)
def listar_modelos(
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
    marca_id: Annotated[
        int | None, Query(gt=0, description="Filtrar por marca (requerido para selector)")
    ] = None,
    solo_activos: Annotated[bool, Query(description="Solo modelos activos")] = True,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 200,
) -> list[CatalogoModeloOut]:
    stmt = select(CatalogoModelo).order_by(CatalogoModelo.nombre)
    if marca_id is not None:
        stmt = stmt.where(CatalogoModelo.marca_id == marca_id)
    if solo_activos:
        stmt = stmt.where(CatalogoModelo.activo.is_(True))
    stmt = stmt.offset(skip).limit(limit)
    return db.scalars(stmt).all()


@router.get(
    "/modelos/{modelo_id}",
    response_model=CatalogoModeloOut,
    summary="Obtener un modelo",
    description="Detalle de un modelo del catálogo.",
)
def obtener_modelo(
    modelo_id: int,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> CatalogoModeloOut:
    modelo = db.get(CatalogoModelo, modelo_id)
    if modelo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Modelo {modelo_id} no encontrado",
        )
    return modelo


@router.post(
    "/modelos",
    response_model=CatalogoModeloOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear modelo",
    description="Solo Administrador.",
    dependencies=[Depends(requiere_roles("Administrador"))],
)
def crear_modelo(
    payload: CatalogoModeloCreate,
    response: Response,
    db: Session = Depends(get_db),
) -> CatalogoModelo:
    # Validar que la marca existe y está activa
    marca = db.get(CatalogoMarca, payload.marca_id)
    if marca is None or not marca.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Marca {payload.marca_id} no encontrada o inactiva",
        )

    # Validar nombre único por marca
    existe = db.scalar(
        select(CatalogoModelo).where(
            CatalogoModelo.marca_id == payload.marca_id,
            CatalogoModelo.nombre == payload.nombre.strip(),
        )
    )
    if existe:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"El modelo '{payload.nombre}' ya existe para esta marca",
        )

    modelo = CatalogoModelo(
        marca_id=payload.marca_id,
        nombre=payload.nombre.strip(),
        tipo_carroceria=payload.tipo_carroceria,
        anio_inicio=payload.anio_inicio,
    )
    db.add(modelo)
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo crear el modelo",
        ) from exc
    db.refresh(modelo)
    response.headers["Location"] = (
        f"{settings.API_V1_PREFIX}/catalogo/modelos/{modelo.id}"
    )
    return modelo


@router.put(
    "/modelos/{modelo_id}",
    response_model=CatalogoModeloOut,
    summary="Actualizar modelo",
    description="Actualización parcial. Solo Administrador.",
    dependencies=[Depends(requiere_roles("Administrador"))],
)
def actualizar_modelo(
    modelo_id: int,
    payload: CatalogoModeloUpdate,
    db: Session = Depends(get_db),
) -> CatalogoModelo:
    modelo = db.get(CatalogoModelo, modelo_id)
    if modelo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Modelo {modelo_id} no encontrado",
        )

    datos = payload.model_dump(exclude_unset=True)
    if not datos:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Envíe al menos un campo para actualizar",
        )

    if "nombre" in datos:
        nuevo_nombre = datos["nombre"].strip()
        existe = db.scalar(
            select(CatalogoModelo).where(
                CatalogoModelo.marca_id == modelo.marca_id,
                CatalogoModelo.nombre == nuevo_nombre,
                CatalogoModelo.id != modelo_id,
            )
        )
        if existe:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"El modelo '{nuevo_nombre}' ya existe para esta marca",
            )
        datos["nombre"] = nuevo_nombre

    for campo, valor in datos.items():
        setattr(modelo, campo, valor)

    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo actualizar el modelo",
        ) from exc
    db.refresh(modelo)
    return modelo