"""Consulta de mecánicos para asignación de órdenes (ORD-09)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import UsuarioActual, requiere_roles
from app.models import Bitacora, Mecanico
from app.schemas.mecanicos import MecanicoCreateIn, MecanicoOut, MecanicoUpdateIn

router = APIRouter(
    prefix="/mecanicos",
    tags=["Mecánicos"],
    dependencies=[Depends(requiere_roles("Administrador", "Recepcion"))],
)


@router.get("", response_model=list[MecanicoOut], summary="Listar mecánicos")
def listar_mecanicos(db: Session = Depends(get_db)) -> list[Mecanico]:
    return list(
        db.scalars(
            select(Mecanico)
            .where(Mecanico.activo.is_(True))
            .order_by(Mecanico.nombre, Mecanico.id)
        ).all()
    )


def _guardar(db: Session, mensaje: str) -> None:
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=mensaje) from exc


@router.post("", response_model=MecanicoOut, status_code=status.HTTP_201_CREATED)
def crear_mecanico(
    payload: MecanicoCreateIn,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> Mecanico:
    mecanico = Mecanico(**payload.model_dump())
    db.add(mecanico)
    try:
        db.flush()
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada="mecanicos",
                registro_id=mecanico.id,
                accion="Creacion",
                detalle=f"Mecánico {mecanico.nombre} creado",
            )
        )
        _guardar(db, "No se pudo crear el mecánico")
    except SQLAlchemyError:
        db.rollback()
        raise
    db.refresh(mecanico)
    return mecanico


@router.put("/{mecanico_id}", response_model=MecanicoOut)
def actualizar_mecanico(
    mecanico_id: int,
    payload: MecanicoUpdateIn,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> Mecanico:
    datos = payload.model_dump(exclude_unset=True)
    if not datos:
        raise HTTPException(status_code=400, detail="Envia al menos un campo")
    mecanico = db.get(Mecanico, mecanico_id)
    if mecanico is None:
        raise HTTPException(status_code=404, detail="Mecánico no encontrado")
    for campo, valor in datos.items():
        setattr(mecanico, campo, valor)
    db.add(
        Bitacora(
            usuario_id=usuario.id,
            tabla_afectada="mecanicos",
            registro_id=mecanico.id,
            accion="Actualizacion",
            detalle=f"Mecánico {mecanico.nombre} actualizado: {', '.join(sorted(datos))}",
        )
    )
    _guardar(db, "No se pudo actualizar el mecánico")
    db.refresh(mecanico)
    return mecanico
