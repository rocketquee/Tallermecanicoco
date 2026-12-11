"""Endpoints de inspecciones (Bloque 4 - Mecánico).

Inspección de recepción y multipunto:
- GET /ordenes/{id}/inspecciones: lista ambas inspecciones de la orden
- PUT /ordenes/{id}/inspecciones/{tipo}: crea o actualiza (tipo = Recepcion | Multipunto)

Los puntos salen de plantilla_inspeccion; cada punto se guarda con estado
Bueno/Atencion/Urgente/No_aplica y nota opcional.

Campos de recepción: kilometraje, nivel_combustible (0-100), testigos_tablero,
objetos_personales, observaciones, firma_cliente.

Permisos:
- Recepción: puede crear/editar inspección de Recepcion, ver Multipunto
- Mecánico: puede crear/editar inspección de Multipunto, ver Recepcion
- Administrador: todo

Los puntos en Urgente generan automáticamente una "recomendación" visible
para el Administrador en el detalle de la orden.
"""

from datetime import datetime
from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, and_, or_, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.db_errors import error_bd_a_http
from app.core.deps import UsuarioActual, get_current_user, requiere_roles
from app.models import (
    Bitacora,
    Inspeccion,
    InspeccionPunto,
    OrdenServicio,
    PlantillaInspeccion,
    Usuario,
)
from app.schemas.inspecciones import (
    InspeccionMultipuntoCreate,
    InspeccionOut,
    InspeccionPuntoCreate,
    InspeccionRecepcionCreate,
    PlantillaPuntoOut,
    RecomendacionUrgenteOut,
)

router = APIRouter(
    prefix="/ordenes",
    tags=["Inspecciones"],
    dependencies=[Depends(get_current_user)],
)

_TABLA_INSPECCION = "inspecciones"
_TABLA_PUNTOS = "inspeccion_puntos"


def _orden_o_404(db: Session, orden_id: int, usuario: UsuarioActual) -> OrdenServicio:
    """Obtiene la orden validando permisos del mecánico."""
    from app.core.privacidad import ROL_MECANICO
    from app.models import OrdenMecanico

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


def _validar_tipo_inspeccion(tipo: str) -> str:
    if tipo not in ("Recepcion", "Multipunto"):
        raise HTTPException(
            status_code=400,
            detail="Tipo de inspección inválido. Use 'Recepcion' o 'Multipunto'",
        )
    return tipo


def _obtener_plantilla(db: Session, tipo: str) -> List[PlantillaInspeccion]:
    """Obtiene la plantilla de puntos para un tipo de inspección."""
    return db.scalars(
        select(PlantillaInspeccion)
        .where(PlantillaInspeccion.tipo == tipo, PlantillaInspeccion.activo.is_(True))
        .order_by(PlantillaInspeccion.orden_visual, PlantillaInspeccion.categoria, PlantillaInspeccion.punto)
    ).all()


def _sincronizar_puntos(
    db: Session,
    inspeccion: Inspeccion,
    puntos_payload: List[InspeccionPuntoCreate],
    usuario_id: int,
) -> None:
    """
    Sincroniza los puntos de la inspección con el payload recibido.
    - Crea puntos nuevos
    - Actualiza existentes
    - Marca como inactivos los que no vienen en el payload (borrado lógico)
    """
    # Mapa de puntos existentes: (categoria, punto) -> InspeccionPunto
    existentes = {
        (p.categoria, p.punto): p
        for p in db.scalars(
            select(InspeccionPunto).where(
                InspeccionPunto.inspeccion_id == inspeccion.id,
                InspeccionPunto.activo.is_(True),
            )
        ).all()
    }

    # Mapa de puntos del payload
    payload_map = {(p.categoria, p.punto): p for p in puntos_payload}

    # 1. Actualizar o crear puntos que vienen en el payload
    for key, punto_in in payload_map.items():
        if key in existentes:
            # Actualizar existente
            punto_db = existentes[key]
            punto_db.estado = punto_in.estado
            punto_db.nota = punto_in.nota
            punto_db.updated_at = datetime.now()
        else:
            # Crear nuevo
            db.add(
                InspeccionPunto(
                    inspeccion_id=inspeccion.id,
                    categoria=punto_in.categoria,
                    punto=punto_in.punto,
                    estado=punto_in.estado,
                    nota=punto_in.nota,
                )
            )

    # 2. Marcar como inactivos los que ya no vienen (borrado lógico)
    for key, punto_db in existentes.items():
        if key not in payload_map:
            punto_db.activo = False
            punto_db.updated_at = datetime.now()


def _construir_salida(db: Session, inspeccion: Inspeccion) -> InspeccionOut:
    """Construye InspeccionOut con puntos cargados."""
    puntos = db.scalars(
        select(InspeccionPunto)
        .where(InspeccionPunto.inspeccion_id == inspeccion.id, InspeccionPunto.activo.is_(True))
        .order_by(InspeccionPunto.categoria, InspeccionPunto.punto)
    ).all()

    return InspeccionOut(
        id=inspeccion.id,
        orden_id=inspeccion.orden_id,
        tipo=inspeccion.tipo,
        kilometraje=inspeccion.kilometraje,
        nivel_combustible=inspeccion.nivel_combustible,
        testigos_tablero=inspeccion.testigos_tablero,
        objetos_personales=inspeccion.objetos_personales,
        observaciones=inspeccion.observaciones,
        firma_cliente=inspeccion.firma_cliente,
        realizada_por=inspeccion.realizada_por,
        created_at=inspeccion.created_at,
        updated_at=inspeccion.updated_at,
        activo=inspeccion.activo,
        puntos=[
            {
                "id": p.id,
                "inspeccion_id": p.inspeccion_id,
                "categoria": p.categoria,
                "punto": p.punto,
                "estado": p.estado,
                "nota": p.nota,
                "created_at": p.created_at,
                "updated_at": p.updated_at,
                "activo": p.activo,
            }
            for p in puntos
        ],
    )


@router.get(
    "/{orden_id}/inspecciones",
    response_model=List[InspeccionOut],
    summary="Listar inspecciones de una orden",
    description="Devuelve la inspección de Recepción y la Multipunto (si existen).",
)
def listar_inspecciones(
    orden_id: int,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> List[InspeccionOut]:
    _orden_o_404(db, orden_id, usuario)

    inspecciones = db.scalars(
        select(Inspeccion)
        .where(Inspeccion.orden_id == orden_id, Inspeccion.activo.is_(True))
        .order_by(Inspeccion.tipo)
    ).all()

    return [_construir_salida(db, i) for i in inspecciones]


@router.put(
    "/{orden_id}/inspecciones/{tipo}",
    response_model=InspeccionOut,
    summary="Crear o actualizar inspección",
    description=(
        "Crea o actualiza la inspección de Recepción o Multipunto. "
        "Recepción: kilometraje, combustible, testigos, objetos, observaciones, firma, puntos. "
        "Multipunto: solo puntos. "
        "Permisos: Recepción escribe Recepcion; Mecánico escribe Multipunto; Admin todo."
    ),
    dependencies=[Depends(requiere_roles("Administrador", "Recepcion", "Mecanico"))],
)
def upsert_inspeccion(
    orden_id: int,
    tipo: str,
    payload: InspeccionRecepcionCreate | InspeccionMultipuntoCreate,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> InspeccionOut:
    _validar_tipo_inspeccion(tipo)
    orden = _orden_o_404(db, orden_id, usuario)

    # Validar permisos por rol
    if usuario.rol == "Recepcion" and tipo != "Recepcion":
        raise HTTPException(status_code=403, detail="Recepción solo puede editar la inspección de Recepción")
    if usuario.rol == "Mecanico" and tipo != "Multipunto":
        raise HTTPException(status_code=403, detail="Mecánico solo puede editar la inspección Multipunto")

    # Buscar o crear la inspección
    inspeccion = db.scalars(
        select(Inspeccion).where(
            Inspeccion.orden_id == orden_id,
            Inspeccion.tipo == tipo,
            Inspeccion.activo.is_(True),
        )
    ).first()

    es_nueva = False
    if inspeccion is None:
        es_nueva = True
        inspeccion = Inspeccion(
            orden_id=orden_id,
            tipo=tipo,
            realizada_por=usuario.id,
        )
        db.add(inspeccion)
        db.flush()

    # Actualizar campos según tipo
    if tipo == "Recepcion" and isinstance(payload, InspeccionRecepcionCreate):
        inspeccion.kilometraje = payload.kilometraje
        inspeccion.nivel_combustible = payload.nivel_combustible
        inspeccion.testigos_tablero = payload.testigos_tablero
        inspeccion.objetos_personales = payload.objetos_personales
        inspeccion.observaciones = payload.observaciones
        inspeccion.firma_cliente = payload.firma_cliente
    elif tipo == "Multipunto" and isinstance(payload, InspeccionMultipuntoCreate):
        # Solo puntos para multipunto
        pass

    inspeccion.realizada_por = usuario.id
    inspeccion.updated_at = datetime.now()

    # Sincronizar puntos
    puntos_payload = payload.puntos if hasattr(payload, "puntos") else []
    _sincronizar_puntos(db, inspeccion, puntos_payload, usuario.id)

    try:
        accion = "Creacion" if es_nueva else "Actualizacion"
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada=_TABLA_INSPECCION,
                registro_id=inspeccion.id,
                accion=accion,
                detalle=f"Inspección {tipo} de orden {orden_id} {'creada' if es_nueva else 'actualizada'}",
            )
        )
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise error_bd_a_http(exc, "No se pudo guardar la inspección") from exc

    db.refresh(inspeccion)
    return _construir_salida(db, inspeccion)


@router.get(
    "/{orden_id}/inspecciones/plantilla/{tipo}",
    response_model=List[PlantillaPuntoOut],
    summary="Obtener plantilla de puntos para una inspección",
    description="Devuelve los puntos configurados en plantilla_inspeccion para Recepcion o Multipunto.",
)
def obtener_plantilla(
    orden_id: int,
    tipo: str,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> List[PlantillaPuntoOut]:
    _validar_tipo_inspeccion(tipo)
    _orden_o_404(db, orden_id, usuario)  # Valida acceso a la orden

    plantilla = _obtener_plantilla(db, tipo)
    return [
        PlantillaPuntoOut(
            id=p.id,
            tipo=p.tipo,
            categoria=p.categoria,
            punto=p.punto,
            orden_visual=p.orden_visual,
            activo=p.activo,
        )
        for p in plantilla
    ]


@router.get(
    "/{orden_id}/recomendaciones-urgentes",
    response_model=List[RecomendacionUrgenteOut],
    summary="Recomendaciones urgentes (puntos en estado Urgente)",
    description="Lista los puntos marcados como Urgente en la inspección Multipunto. Solo Administrador.",
    dependencies=[Depends(requiere_roles("Administrador"))],
)
def recomendaciones_urgentes(
    orden_id: int,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> List[RecomendacionUrgenteOut]:
    _orden_o_404(db, orden_id, usuario)

    # Buscar inspección Multipunto con puntos Urgente
    inspeccion = db.scalars(
        select(Inspeccion).where(
            Inspeccion.orden_id == orden_id,
            Inspeccion.tipo == "Multipunto",
            Inspeccion.activo.is_(True),
        )
    ).first()

    if not inspeccion:
        return []

    puntos_urgentes = db.scalars(
        select(InspeccionPunto).where(
            InspeccionPunto.inspeccion_id == inspeccion.id,
            InspeccionPunto.estado == "Urgente",
            InspeccionPunto.activo.is_(True),
        )
    ).all()

    return [
        RecomendacionUrgenteOut(
            inspeccion_id=inspeccion.id,
            categoria=p.categoria,
            punto=p.punto,
            nota=p.nota,
            orden_id=orden_id,
        )
        for p in puntos_urgentes
    ]