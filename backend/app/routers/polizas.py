"""CRUD de pólizas por vehículo (VEH-04, VEH-05)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.db_errors import confirmar_transaccion, error_bd_a_http
from app.core.deps import UsuarioActual, requiere_roles
from app.models import Bitacora, PolizaSeguro, Vehiculo
from app.schemas.polizas import PolizaCreateIn, PolizaOut, PolizaUpdateIn

router = APIRouter(
    prefix="/polizas",
    tags=["Pólizas"],
    dependencies=[Depends(requiere_roles("Administrador", "Recepcion"))],
)


def _salida(poliza: PolizaSeguro) -> PolizaOut:
    return PolizaOut(
        id=poliza.id,
        vehiculo_id=poliza.vehiculo_id,
        vehiculo_placas=poliza.vehiculo.placas,
        aseguradora=poliza.aseguradora,
        numero_poliza=poliza.numero_poliza,
        vigencia_inicio=poliza.vigencia_inicio,
        vigencia_fin=poliza.vigencia_fin,
        cobertura=poliza.cobertura,
        activo=poliza.activo,
        created_at=poliza.created_at,
    )


def _vehiculo_activo(db: Session, vehiculo_id: int) -> Vehiculo:
    vehiculo = db.get(Vehiculo, vehiculo_id)
    if vehiculo is None or not vehiculo.activo:
        raise HTTPException(status_code=400, detail="El vehículo no existe o está dado de baja")
    return vehiculo


def _guardar(db: Session, mensaje: str) -> None:
    confirmar_transaccion(db, mensaje)


@router.get("", response_model=list[PolizaOut])
def listar_polizas(
    db: Session = Depends(get_db),
    vehiculo_id: Annotated[int | None, Query(gt=0)] = None,
) -> list[PolizaOut]:
    stmt = select(PolizaSeguro).options(selectinload(PolizaSeguro.vehiculo))
    if vehiculo_id is not None:
        stmt = stmt.where(PolizaSeguro.vehiculo_id == vehiculo_id)
    polizas = db.scalars(stmt.order_by(PolizaSeguro.vigencia_fin.desc(), PolizaSeguro.id.desc())).all()
    return [_salida(poliza) for poliza in polizas]


@router.post("", response_model=PolizaOut, status_code=status.HTTP_201_CREATED)
def crear_poliza(
    payload: PolizaCreateIn,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> PolizaOut:
    _vehiculo_activo(db, payload.vehiculo_id)
    poliza = PolizaSeguro(**payload.model_dump())
    db.add(poliza)
    try:
        db.flush()
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada="polizas_seguro",
                registro_id=poliza.id,
                accion="Creacion",
                detalle=f"Póliza {poliza.numero_poliza} creada para vehículo {poliza.vehiculo_id}",
            )
        )
        _guardar(db, "No se pudo crear la póliza")
    except SQLAlchemyError as exc:
        db.rollback()
        raise error_bd_a_http(exc, "No se pudo crear la póliza") from exc
    db.refresh(poliza)
    return _salida(poliza)


@router.put("/{poliza_id}", response_model=PolizaOut)
def actualizar_poliza(
    poliza_id: int,
    payload: PolizaUpdateIn,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> PolizaOut:
    datos = payload.model_dump(exclude_unset=True)
    if not datos:
        raise HTTPException(status_code=400, detail="Envia al menos un campo")
    poliza = db.get(PolizaSeguro, poliza_id)
    if poliza is None:
        raise HTTPException(status_code=404, detail="Póliza no encontrada")
    if "vehiculo_id" in datos:
        _vehiculo_activo(db, datos["vehiculo_id"])

    inicio = datos.get("vigencia_inicio", poliza.vigencia_inicio)
    fin = datos.get("vigencia_fin", poliza.vigencia_fin)
    if fin < inicio:
        raise HTTPException(status_code=400, detail="vigencia_fin no puede ser anterior a vigencia_inicio")
    for campo, valor in datos.items():
        setattr(poliza, campo, valor)

    db.add(
        Bitacora(
            usuario_id=usuario.id,
            tabla_afectada="polizas_seguro",
            registro_id=poliza.id,
            accion="Actualizacion",
            detalle=f"Póliza {poliza.numero_poliza} actualizada: {', '.join(sorted(datos))}",
        )
    )
    _guardar(db, "No se pudo actualizar la póliza")
    db.refresh(poliza)
    return _salida(poliza)
