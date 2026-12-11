"""Endpoints de cronómetro de trabajo (Bloque 4 - Mecánico).

- POST /ordenes/{id}/tiempo/iniciar: inicia cronómetro (tarea)
- POST /tiempo/detener: detiene el cronómetro abierto del mecánico actual
- GET /ordenes/{id}/tiempos: lista todos los registros de tiempo de la orden
- GET /tiempo/abierto: obtiene el cronómetro abierto del mecánico actual

Regla: un mecánico solo puede tener UN cronómetro abierto a la vez
(índice único parcial en BD: uq_tiempo_abierto ON tiempos_trabajo (mecanico_id) WHERE fin IS NULL AND activo = TRUE).

Permisos:
- Mecánico: inicia/detiene en SUS órdenes; ve sus tiempos
- Administrador: ve todos, puede iniciar/detener en cualquier orden
"""

from datetime import datetime, timezone
from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, and_, or_, func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.db_errors import error_bd_a_http
from app.core.deps import UsuarioActual, get_current_user, requiere_roles
from app.models import Bitacora, Mecanico, OrdenServicio, OrdenMecanico, TiempoTrabajo
from app.schemas.tiempos import (
    TiempoAbiertoOut,
    TiempoTrabajoDetener,
    TiempoTrabajoIniciar,
    TiempoTrabajoOut,
)

router = APIRouter(
    prefix="/ordenes",
    tags=["Tiempos"],
    dependencies=[Depends(get_current_user)],
)

_TABLA = "tiempos_trabajo"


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


def _mecanico_del_usuario(db: Session, usuario: UsuarioActual) -> Mecanico:
    """Obtiene el mecánico vinculado al usuario autenticado."""
    from app.core.privacidad import ROL_MECANICO

    if usuario.rol != ROL_MECANICO and usuario.rol != "Administrador":
        raise HTTPException(status_code=403, detail="Solo mecánicos y administradores pueden usar el cronómetro")

    if usuario.mecanico_id is None:
        raise HTTPException(status_code=400, detail="Usuario no tiene mecánico vinculado")

    mecanico = db.get(Mecanico, usuario.mecanico_id)
    if mecanico is None or not mecanico.activo:
        raise HTTPException(status_code=404, detail="Mecánico no encontrado o inactivo")
    return mecanico


def _ahora_naive_utc() -> datetime:
    """PostgreSQL TIMESTAMP guarda fechas naive; evitamos mezclar naive/aware."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _calcular_duracion_segundos(inicio: datetime, fin: datetime | None) -> int | None:
    if fin is None:
        return None
    inicio_n = inicio.replace(tzinfo=None) if inicio.tzinfo else inicio
    fin_n = fin.replace(tzinfo=None) if fin.tzinfo else fin
    delta = fin_n - inicio_n
    return int(delta.total_seconds())


def _construir_salida(tiempo: TiempoTrabajo) -> TiempoTrabajoOut:
    return TiempoTrabajoOut(
        id=tiempo.id,
        orden_id=tiempo.orden_id,
        mecanico_id=tiempo.mecanico_id,
        tarea=tiempo.tarea,
        inicio=tiempo.inicio,
        fin=tiempo.fin,
        created_at=tiempo.created_at,
        updated_at=tiempo.updated_at,
        activo=tiempo.activo,
        duracion_segundos=_calcular_duracion_segundos(tiempo.inicio, tiempo.fin),
    )


@router.post(
    "/{orden_id}/tiempo/iniciar",
    response_model=TiempoTrabajoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Iniciar cronómetro",
    description=(
        "Inicia un nuevo cronómetro para el mecánico actual en la orden indicada. "
        "Falla con 409 si el mecánico ya tiene un cronómetro abierto. "
        "Solo Mecánico (en sus órdenes) y Administrador."
    ),
    dependencies=[Depends(requiere_roles("Administrador", "Mecanico"))],
)
def iniciar_tiempo(
    orden_id: int,
    payload: TiempoTrabajoIniciar,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> TiempoTrabajoOut:
    if payload.orden_id != orden_id:
        raise HTTPException(status_code=400, detail="El orden_id del body debe coincidir con la URL")

    orden = _orden_o_404(db, orden_id, usuario)
    mecanico = _mecanico_del_usuario(db, usuario)

    # Verificar si ya tiene uno abierto (la BD lo impide con índice único, pero damos mensaje claro)
    abierto = db.scalars(
        select(TiempoTrabajo).where(
            TiempoTrabajo.mecanico_id == mecanico.id,
            TiempoTrabajo.fin.is_(None),
            TiempoTrabajo.activo.is_(True),
        )
    ).first()

    if abierto:
        raise HTTPException(
            status_code=409,
            detail=f"Ya tienes un cronómetro abierto en la orden {abierto.orden_id} (tarea: {abierto.tarea}). Déténlo antes de iniciar otro.",
        )

    tiempo = TiempoTrabajo(
        orden_id=orden_id,
        mecanico_id=mecanico.id,
        tarea=payload.tarea,
        inicio=_ahora_naive_utc(),
    )
    db.add(tiempo)

    try:
        db.flush()
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada=_TABLA,
                registro_id=tiempo.id,
                accion="Creacion",
                detalle=f"Cronómetro iniciado en orden {orden_id} por {mecanico.nombre}: {payload.tarea}",
            )
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        # El índice único parcial en BD lanza error si ya hay uno abierto
        raise HTTPException(
            status_code=409,
            detail="Ya tienes un cronómetro abierto. Déténlo antes de iniciar otro.",
        ) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise error_bd_a_http(exc, "No se pudo iniciar el cronómetro") from exc

    db.refresh(tiempo)
    return _construir_salida(tiempo)


@router.post(
    "/tiempo/detener",
    response_model=TiempoTrabajoOut,
    summary="Detener cronómetro abierto",
    description="Detiene el único cronómetro abierto del mecánico autenticado. Devuelve 404 si no hay ninguno.",
    dependencies=[Depends(requiere_roles("Administrador", "Mecanico"))],
)
def detener_tiempo(
    payload: TiempoTrabajoDetener,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> TiempoTrabajoOut:
    mecanico = _mecanico_del_usuario(db, usuario)

    tiempo = db.scalars(
        select(TiempoTrabajo).where(
            TiempoTrabajo.mecanico_id == mecanico.id,
            TiempoTrabajo.fin.is_(None),
            TiempoTrabajo.activo.is_(True),
        )
    ).first()

    if tiempo is None:
        raise HTTPException(status_code=404, detail="No tienes ningún cronómetro abierto")

    ahora = _ahora_naive_utc()
    tiempo.fin = ahora
    tiempo.updated_at = ahora

    try:
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada=_TABLA,
                registro_id=tiempo.id,
                accion="Actualizacion",
                detalle=f"Cronómetro detenido en orden {tiempo.orden_id} (tarea: {tiempo.tarea})",
            )
        )
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise error_bd_a_http(exc, "No se pudo detener el cronómetro") from exc

    db.refresh(tiempo)
    return _construir_salida(tiempo)


@router.get(
    "/{orden_id}/tiempos",
    response_model=List[TiempoTrabajoOut],
    summary="Listar registros de tiempo de una orden",
    description="Devuelve todos los cronómetros (cerrados y abiertos) de la orden.",
)
def listar_tiempos(
    orden_id: int,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
    solo_activos: Annotated[bool, Query(description="Solo registros activos")] = True,
) -> List[TiempoTrabajoOut]:
    _orden_o_404(db, orden_id, usuario)

    stmt = select(TiempoTrabajo)
    stmt = stmt.where(TiempoTrabajo.orden_id == orden_id)
    if solo_activos:
        stmt = stmt.where(TiempoTrabajo.activo.is_(True))
    stmt = stmt.order_by(TiempoTrabajo.inicio.desc())

    tiempos = db.scalars(stmt).all()
    return [_construir_salida(t) for t in tiempos]


@router.get(
    "/tiempo/abierto",
    response_model=TiempoAbiertoOut,
    summary="Obtener cronómetro abierto del mecánico actual",
    description="Devuelve el cronómetro actualmente abierto con segundos transcurridos. 404 si no hay ninguno.",
    dependencies=[Depends(requiere_roles("Administrador", "Mecanico"))],
)
def obtener_abierto(
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> TiempoAbiertoOut:
    mecanico = _mecanico_del_usuario(db, usuario)

    tiempo = db.scalars(
        select(TiempoTrabajo).where(
            TiempoTrabajo.mecanico_id == mecanico.id,
            TiempoTrabajo.fin.is_(None),
            TiempoTrabajo.activo.is_(True),
        )
    ).first()

    if tiempo is None:
        raise HTTPException(status_code=404, detail="No hay cronómetro abierto")

    ahora = _ahora_naive_utc()
    inicio_n = tiempo.inicio.replace(tzinfo=None) if tiempo.inicio.tzinfo else tiempo.inicio
    segundos_transcurridos = max(0, int((ahora - inicio_n).total_seconds()))

    return TiempoAbiertoOut(
        id=tiempo.id,
        orden_id=tiempo.orden_id,
        tarea=tiempo.tarea,
        inicio=tiempo.inicio,
        segundos_transcurridos=segundos_transcurridos,
    )