"""Endpoints de notas internas de la orden (Bloque 4 - Mecánico).

GET/POST /ordenes/{id}/notas
- visibilidad: Taller (mecánico + recepción) o Administracion (solo admin)
- texto: contenido de la nota

Permisos:
- Mecánico: crea notas con visibilidad Taller; ve notas Taller de sus órdenes
- Recepción: crea/ve notas Taller
- Administrador: crea/ve todas (Taller y Administracion)

El Mecánico solo opera sobre SUS órdenes.
"""

from datetime import datetime
from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, and_, or_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.db_errors import error_bd_a_http
from app.core.deps import UsuarioActual, get_current_user, requiere_roles
from app.models import Bitacora, NotaOrden, OrdenServicio, OrdenMecanico, Usuario
from app.schemas.notas import NotaOrdenCreate, NotaOrdenOut

router = APIRouter(
    prefix="/ordenes",
    tags=["Notas"],
    dependencies=[Depends(get_current_user)],
)

_TABLA = "notas_orden"


def _orden_o_404(db: Session, orden_id: int, usuario: UsuarioActual) -> OrdenServicio:
    """Obtiene la orden validando permisos del mecánico."""
    from app.core.privacidad import ROL_MECANICO

    stmt = select(OrdenServicio).where(OrdenServicio.id == orden_id)
    if usuario.rol == ROL_MECANICO:
        if usuario.mecanico_id is None:
            raise HTTPException(status_code=403, detail="Mecánico sin ficha vinculada")
        asignadas = select(OrdenMecanico.orden_id).where(
            OrdenMecanico.mecanico_id == usuario.mecanico_id,
            OrdenMecanico.activo.is_(True),
        )
        stmt = stmt.where(
            or_(
                OrdenServicio.mecanico_id == usuario.mecanico_id,
                OrdenServicio.id.in_(asignadas),
            )
        )
    orden = db.scalars(stmt).first()
    if orden is None:
        raise HTTPException(status_code=404, detail=f"Orden {orden_id} no encontrada")
    if not orden.activo:
        raise HTTPException(status_code=400, detail=f"La orden {orden_id} está dada de baja")
    return orden


def _puede_ver_nota(usuario: UsuarioActual, nota: NotaOrden) -> bool:
    """Determina si el usuario puede ver la nota según su visibilidad."""
    if usuario.rol == "Administrador":
        return True
    if nota.visibilidad == "Taller":
        return usuario.rol in ("Mecanico", "Recepcion")
    return False  # Administracion solo para Admin


def _construir_salida(db: Session, nota: NotaOrden) -> NotaOrdenOut:
    usuario_nombre = None
    if nota.usuario_id:
        u = db.get(Usuario, nota.usuario_id)
        if u:
            usuario_nombre = u.nombre
    return NotaOrdenOut(
        id=nota.id,
        orden_id=nota.orden_id,
        usuario_id=nota.usuario_id,
        visibilidad=nota.visibilidad,
        texto=nota.texto,
        created_at=nota.created_at,
        updated_at=nota.updated_at,
        activo=nota.activo,
        usuario_nombre=usuario_nombre,
    )


@router.get(
    "/{orden_id}/notas",
    response_model=List[NotaOrdenOut],
    summary="Listar notas de una orden",
    description="Devuelve las notas visibles según el rol: Mecánico/Recepción ven 'Taller'; Admin ve todas.",
)
def listar_notas(
    orden_id: int,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
    solo_activas: Annotated[bool, Query(description="Solo notas activas")] = True,
) -> List[NotaOrdenOut]:
    _orden_o_404(db, orden_id, usuario)

    stmt = select(NotaOrden).where(NotaOrden.orden_id == orden_id)
    if solo_activas:
        stmt = stmt.where(NotaOrden.activo.is_(True))
    stmt = stmt.order_by(NotaOrden.created_at.desc())

    notas = db.scalars(stmt).all()

    # Filtrar por visibilidad según rol
    visibles = [n for n in notas if _puede_ver_nota(usuario, n)]
    return [_construir_salida(db, n) for n in visibles]


@router.post(
    "/{orden_id}/notas",
    response_model=NotaOrdenOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear nota interna",
    description=(
        "Crea una nota vinculada a la orden. "
        "Mecánico/Recepción: solo visibilidad 'Taller'. "
        "Administrador: 'Taller' o 'Administracion'."
    ),
    dependencies=[Depends(requiere_roles("Administrador", "Recepcion", "Mecanico"))],
)
def crear_nota(
    orden_id: int,
    payload: NotaOrdenCreate,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> NotaOrdenOut:
    _orden_o_404(db, orden_id, usuario)

    # Validar visibilidad según rol
    if usuario.rol != "Administrador" and payload.visibilidad != "Taller":
        raise HTTPException(
            status_code=403,
            detail="Solo Administrador puede crear notas con visibilidad 'Administracion'",
        )

    nota = NotaOrden(
        orden_id=orden_id,
        usuario_id=usuario.id,
        visibilidad=payload.visibilidad,
        texto=payload.texto,
    )
    db.add(nota)

    try:
        db.flush()
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada=_TABLA,
                registro_id=nota.id,
                accion="Creacion",
                detalle=f"Nota {payload.visibilidad} creada en orden {orden_id}",
            )
        )
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise error_bd_a_http(exc, "No se pudo crear la nota") from exc

    db.refresh(nota)
    return _construir_salida(db, nota)