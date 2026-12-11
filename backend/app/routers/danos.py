"""Endpoints de daños del vehículo (Bloque 4 - Mecánico).

GET/POST /ordenes/{id}/danos
- zona: frente, costado izq., costado der., atrás, techo, rines, interior
- tipo: rayón, golpe, abolladura, piedra, otro
- descripcion: opcional
- es_previo: true = al recibir, false = detectado en taller
- foto_id: opcional, referencia a fotos_vehiculo

Permisos:
- Recepción: puede registrar daños previos (es_previo=true) y ver todos
- Mecánico: puede registrar daños detectados en taller (es_previo=false) en SUS órdenes, ver todos de sus órdenes
- Administrador: todo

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
from app.models import Bitacora, DanoVehiculo, FotoVehiculo, OrdenServicio, OrdenMecanico
from app.schemas.danos import DanoVehiculoCreate, DanoVehiculoOut, DanoVehiculoUpdate

router = APIRouter(
    prefix="/ordenes",
    tags=["Daños"],
    dependencies=[Depends(get_current_user)],
)

_TABLA = "danos_vehiculo"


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


def _validar_zona_tipo(zona: str, tipo: str) -> None:
    zonas_validas = ["frente", "costado izq.", "costado der.", "atrás", "techo", "rines", "interior"]
    tipos_validos = ["rayón", "golpe", "abolladura", "piedra", "otro"]
    if zona not in zonas_validas:
        raise HTTPException(
            status_code=400,
            detail=f"Zona inválida. Use: {', '.join(zonas_validas)}",
        )
    if tipo not in tipos_validos:
        raise HTTPException(
            status_code=400,
            detail=f"Tipo inválido. Use: {', '.join(tipos_validos)}",
        )


def _construir_salida(db: Session, dano: DanoVehiculo) -> DanoVehiculoOut:
    foto_url = None
    if dano.foto_id:
        foto = db.get(FotoVehiculo, dano.foto_id)
        if foto and foto.activo:
            # En producción aquí iría una URL firmada; por ahora la ruta/URL guardada
            foto_url = foto.url_foto
    return DanoVehiculoOut(
        id=dano.id,
        orden_id=dano.orden_id,
        zona=dano.zona,
        tipo=dano.tipo,
        descripcion=dano.descripcion,
        es_previo=dano.es_previo,
        foto_id=dano.foto_id,
        registrado_por=dano.registrado_por,
        created_at=dano.created_at,
        updated_at=dano.updated_at,
        activo=dano.activo,
        foto_url=foto_url,
    )


@router.get(
    "/{orden_id}/danos",
    response_model=List[DanoVehiculoOut],
    summary="Listar daños de una orden",
    description="Devuelve todos los daños (previos y detectados en taller) de la orden.",
)
def listar_danos(
    orden_id: int,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
    solo_activos: Annotated[bool, Query(description="Solo daños activos")] = True,
) -> List[DanoVehiculoOut]:
    _orden_o_404(db, orden_id, usuario)

    stmt = select(DanoVehiculo).where(DanoVehiculo.orden_id == orden_id)
    if solo_activos:
        stmt = stmt.where(DanoVehiculo.activo.is_(True))
    stmt = stmt.order_by(DanoVehiculo.created_at.desc())

    danos = db.scalars(stmt).all()
    return [_construir_salida(db, d) for d in danos]


@router.post(
    "/{orden_id}/danos",
    response_model=DanoVehiculoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar daño",
    description=(
        "Registra un daño preexistente (es_previo=true) o detectado en taller (es_previo=false). "
        "Recepción registra previos; Mecánico registra detectados en sus órdenes. "
        "Opcionalmente vincula una foto como evidencia."
    ),
    dependencies=[Depends(requiere_roles("Administrador", "Recepcion", "Mecanico"))],
)
def crear_dano(
    orden_id: int,
    payload: DanoVehiculoCreate,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> DanoVehiculoOut:
    orden = _orden_o_404(db, orden_id, usuario)

    # Validar zona y tipo
    _validar_zona_tipo(payload.zona, payload.tipo)

    # Validar foto si se proporciona
    if payload.foto_id is not None:
        foto = db.get(FotoVehiculo, payload.foto_id)
        if foto is None or not foto.activo:
            raise HTTPException(status_code=404, detail=f"Foto {payload.foto_id} no encontrada")
        if foto.orden_id != orden_id:
            raise HTTPException(status_code=400, detail="La foto no pertenece a esta orden")

    # Validar permisos por rol y es_previo
    if usuario.rol == "Recepcion" and not payload.es_previo:
        raise HTTPException(
            status_code=403,
            detail="Recepción solo puede registrar daños previos (es_previo=true)",
        )
    if usuario.rol == "Mecanico" and payload.es_previo:
        raise HTTPException(
            status_code=403,
            detail="Mecánico solo puede registrar daños detectados en taller (es_previo=false)",
        )

    dano = DanoVehiculo(
        orden_id=orden_id,
        zona=payload.zona,
        tipo=payload.tipo,
        descripcion=payload.descripcion,
        es_previo=payload.es_previo,
        foto_id=payload.foto_id,
        registrado_por=usuario.id,
    )
    db.add(dano)

    try:
        db.flush()
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada=_TABLA,
                registro_id=dano.id,
                accion="Creacion",
                detalle=f"Daño registrado en orden {orden_id}: {dano.zona} / {dano.tipo} ({'previo' if dano.es_previo else 'en taller'})",
            )
        )
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise error_bd_a_http(exc, "No se pudo registrar el daño") from exc

    db.refresh(dano)
    return _construir_salida(db, dano)


@router.patch(
    "/{orden_id}/danos/{dano_id}",
    response_model=DanoVehiculoOut,
    summary="Actualizar daño (parcial)",
    description="Actualiza campos del daño. Solo Administrador puede cambiar es_previo.",
    dependencies=[Depends(requiere_roles("Administrador", "Recepcion", "Mecanico"))],
)
def actualizar_dano(
    orden_id: int,
    dano_id: int,
    payload: DanoVehiculoUpdate,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> DanoVehiculoOut:
    _orden_o_404(db, orden_id, usuario)

    dano = db.get(DanoVehiculo, dano_id)
    if dano is None or dano.orden_id != orden_id:
        raise HTTPException(status_code=404, detail=f"Daño {dano_id} no encontrado en esta orden")

    datos = payload.model_dump(exclude_unset=True)

    # Solo Admin puede cambiar es_previo
    if "es_previo" in datos and usuario.rol != "Administrador":
        raise HTTPException(status_code=403, detail="Solo Administrador puede cambiar si el daño es previo o de taller")

    # Validar zona/tipo si cambian
    if "zona" in datos or "tipo" in datos:
        _validar_zona_tipo(datos.get("zona", dano.zona), datos.get("tipo", dano.tipo))

    # Validar foto si cambia
    if "foto_id" in datos and datos["foto_id"] is not None:
        foto = db.get(FotoVehiculo, datos["foto_id"])
        if foto is None or not foto.activo:
            raise HTTPException(status_code=404, detail=f"Foto {datos['foto_id']} no encontrada")
        if foto.orden_id != orden_id:
            raise HTTPException(status_code=400, detail="La foto no pertenece a esta orden")

    for campo, valor in datos.items():
        setattr(dano, campo, valor)

    dano.updated_at = datetime.now()

    try:
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada=_TABLA,
                registro_id=dano.id,
                accion="Actualizacion",
                detalle=f"Daño {dano_id} actualizado: {', '.join(datos.keys())}",
            )
        )
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise error_bd_a_http(exc, "No se pudo actualizar el daño") from exc

    db.refresh(dano)
    return _construir_salida(db, dano)