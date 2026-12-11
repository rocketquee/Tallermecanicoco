"""Endpoints del catalogo de servicios de mano de obra (ORD-10).

* ``GET /servicios``: catalogo vigente para que el mecanico elija el trabajo
  realizado al registrar su avance. No devuelve precios (SEG-18); el backend
  toma ``precio_mano_obra`` al insertar la linea en ``detalle_orden``.

Convenciones:

* Prefijo ``/api/v1`` aplicado en ``main.py``; aqui solo va ``/servicios``.
* Cualquier rol autenticado puede consultar el catalogo.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.db_errors import confirmar_transaccion, error_bd_a_http
from app.core.deps import UsuarioActual, get_current_user, requiere_roles
from app.models import Bitacora, Servicio
from app.schemas.servicios import (
    ServicioAdminOut,
    ServicioCreateIn,
    ServicioDisponibleOut,
    ServicioUpdateIn,
)

router = APIRouter(
    prefix="/servicios",
    tags=["Servicios"],
    dependencies=[Depends(get_current_user)],
)


@router.get(
    "",
    response_model=list[ServicioDisponibleOut],
    summary="Listar servicios",
    description=(
        "Catalogo de mano de obra vigente, con busqueda por nombre o "
        "descripcion. No incluye precios (SEG-18)."
    ),
)
def listar_servicios(
    db: Session = Depends(get_db),
    busqueda: Annotated[
        str | None,
        Query(max_length=100, description="Filtra por nombre o descripcion"),
    ] = None,
    limit: Annotated[
        int, Query(ge=1, le=200, description="Maximo de registros")
    ] = 100,
) -> list[Servicio]:
    stmt = select(Servicio).where(Servicio.activo.is_(True))
    if busqueda:
        texto = f"%{busqueda.strip()}%"
        stmt = stmt.where(
            or_(Servicio.nombre.ilike(texto), Servicio.descripcion.ilike(texto))
        )
    stmt = stmt.order_by(Servicio.nombre.asc(), Servicio.id.asc()).limit(limit)
    return list(db.scalars(stmt))


def _guardar(db: Session, mensaje: str) -> None:
    confirmar_transaccion(db, mensaje)


@router.get(
    "/admin",
    response_model=list[ServicioAdminOut],
    dependencies=[Depends(requiere_roles("Administrador"))],
)
def listar_servicios_admin(db: Session = Depends(get_db)) -> list[Servicio]:
    return list(db.scalars(select(Servicio).order_by(Servicio.nombre, Servicio.id)).all())


@router.post(
    "",
    response_model=ServicioAdminOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(requiere_roles("Administrador"))],
)
def crear_servicio(
    payload: ServicioCreateIn,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> Servicio:
    servicio = Servicio(**payload.model_dump())
    db.add(servicio)
    try:
        db.flush()
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada="servicios",
                registro_id=servicio.id,
                accion="Creacion",
                detalle=f"Servicio {servicio.nombre} creado",
            )
        )
        _guardar(db, "No se pudo crear el servicio")
    except SQLAlchemyError as exc:
        db.rollback()
        raise error_bd_a_http(exc, "No se pudo crear el servicio") from exc
    db.refresh(servicio)
    return servicio


@router.put(
    "/{servicio_id}",
    response_model=ServicioAdminOut,
    dependencies=[Depends(requiere_roles("Administrador"))],
)
def actualizar_servicio(
    servicio_id: int,
    payload: ServicioUpdateIn,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> Servicio:
    datos = payload.model_dump(exclude_unset=True)
    if not datos:
        raise HTTPException(status_code=400, detail="Envia al menos un campo")
    servicio = db.get(Servicio, servicio_id)
    if servicio is None:
        raise HTTPException(status_code=404, detail="Servicio no encontrado")
    for campo, valor in datos.items():
        setattr(servicio, campo, valor)
    db.add(
        Bitacora(
            usuario_id=usuario.id,
            tabla_afectada="servicios",
            registro_id=servicio.id,
            accion="Actualizacion",
            detalle=f"Servicio {servicio.nombre} actualizado: {', '.join(sorted(datos))}",
        )
    )
    _guardar(db, "No se pudo actualizar el servicio")
    db.refresh(servicio)
    return servicio
