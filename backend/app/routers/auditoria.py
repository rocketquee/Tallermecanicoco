"""Consulta de bitácora, movimientos e historial de etapas (SEG-06, ORD-06)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.deps import UsuarioActual, get_current_user, requiere_roles
from app.models import (
    Bitacora,
    HistorialEtapa,
    MovimientoInventario,
    OrdenMecanico,
    OrdenServicio,
    Refaccion,
)
from app.schemas.auditoria import (
    BitacoraOut,
    HistorialEtapaOut,
    MovimientoInventarioOut,
)

router = APIRouter(
    prefix="/auditoria",
    tags=["Auditoría"],
    dependencies=[Depends(get_current_user)],
)


@router.get(
    "/bitacora",
    response_model=list[BitacoraOut],
    dependencies=[Depends(requiere_roles("Administrador"))],
)
def consultar_bitacora(
    db: Session = Depends(get_db),
    tabla: Annotated[str | None, Query(max_length=100)] = None,
    usuario_id: Annotated[int | None, Query(gt=0)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> list[BitacoraOut]:
    stmt = select(Bitacora).options(selectinload(Bitacora.usuario))
    if tabla:
        stmt = stmt.where(Bitacora.tabla_afectada == tabla)
    if usuario_id is not None:
        stmt = stmt.where(Bitacora.usuario_id == usuario_id)
    asientos = db.scalars(stmt.order_by(Bitacora.id.desc()).limit(limit)).all()
    return [
        BitacoraOut(
            id=asiento.id,
            usuario_id=asiento.usuario_id,
            usuario_nombre=asiento.usuario.nombre,
            tabla_afectada=asiento.tabla_afectada,
            registro_id=asiento.registro_id,
            accion=asiento.accion,
            detalle=asiento.detalle,
            created_at=asiento.created_at,
        )
        for asiento in asientos
    ]


@router.get(
    "/movimientos-inventario",
    response_model=list[MovimientoInventarioOut],
    dependencies=[Depends(requiere_roles("Administrador", "Recepcion"))],
)
def consultar_movimientos(
    db: Session = Depends(get_db),
    refaccion_id: Annotated[int | None, Query(gt=0)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> list[MovimientoInventarioOut]:
    stmt = (
        select(MovimientoInventario, Refaccion.nombre)
        .join(Refaccion, Refaccion.id == MovimientoInventario.refaccion_id)
    )
    if refaccion_id is not None:
        stmt = stmt.where(MovimientoInventario.refaccion_id == refaccion_id)
    filas = db.execute(stmt.order_by(MovimientoInventario.id.desc()).limit(limit)).all()
    return [
        MovimientoInventarioOut(
            id=movimiento.id,
            refaccion_id=movimiento.refaccion_id,
            refaccion_nombre=nombre,
            tipo=movimiento.tipo,
            cantidad=movimiento.cantidad,
            motivo=movimiento.motivo,
            usuario=movimiento.usuario,
            created_at=movimiento.created_at,
        )
        for movimiento, nombre in filas
    ]


@router.get("/ordenes/{orden_id}/historial", response_model=list[HistorialEtapaOut])
def consultar_historial_orden(
    orden_id: int,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> list[HistorialEtapaOut]:
    stmt = select(OrdenServicio).where(OrdenServicio.id == orden_id)
    if usuario.rol == "Mecanico":
        if usuario.mecanico_id is None:
            raise HTTPException(status_code=404, detail="Orden no encontrada")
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
    if db.scalars(stmt).first() is None:
        raise HTTPException(status_code=404, detail="Orden no encontrada")

    historial = db.scalars(
        select(HistorialEtapa)
        .options(selectinload(HistorialEtapa.usuario))
        .where(HistorialEtapa.orden_id == orden_id)
        .order_by(HistorialEtapa.id)
    ).all()
    return [
        HistorialEtapaOut(
            id=etapa.id,
            etapa_anterior=etapa.etapa_anterior,
            etapa_nueva=etapa.etapa_nueva,
            usuario_id=etapa.usuario_id,
            usuario_nombre=etapa.usuario.nombre,
            created_at=etapa.created_at,
        )
        for etapa in historial
    ]
