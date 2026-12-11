"""Endpoints de citas (Bloque 12 - Módulo Premium).

Agenda de recepción para Administrador y Recepción.
- CRUD de citas
- Convertir cita en orden de servicio (transacción + bitácora)
- Validaciones: fecha futura, vehículo del cliente, aviso de saturación
- VIP: sugerir recogida y auto de cortesía
"""

from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select, func, and_, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.core.database import get_db
from app.core.db_errors import confirmar_transaccion, error_bd_a_http
from app.core.deps import UsuarioActual, get_current_user, requiere_roles
from app.models import Cita, Cliente, Vehiculo, OrdenServicio, Mecanico, Servicio, Usuario, Bitacora
from app.schemas.citas import (
    CitaCancelar,
    CitaCreate,
    CitaOut,
    CitaUpdate,
    CitasConteoPorHora,
)

router = APIRouter(
    prefix="/citas",
    tags=["Citas"],
    dependencies=[Depends(get_current_user), Depends(requiere_roles("Administrador", "Recepcion"))],
)


_TABLA = "citas"


def _cliente_activo(db: Session, cliente_id: int) -> Cliente:
    cliente = db.get(Cliente, cliente_id)
    if cliente is None:
        raise HTTPException(status_code=404, detail=f"Cliente {cliente_id} no encontrado")
    if not cliente.activo:
        raise HTTPException(status_code=400, detail=f"El cliente {cliente_id} está dado de baja")
    return cliente


def _vehiculo_activo(db: Session, vehiculo_id: int) -> Vehiculo:
    vehiculo = db.get(Vehiculo, vehiculo_id)
    if vehiculo is None:
        raise HTTPException(status_code=404, detail=f"Vehículo {vehiculo_id} no encontrado")
    if not vehiculo.activo:
        raise HTTPException(status_code=400, detail=f"El vehículo {vehiculo_id} está dado de baja")
    return vehiculo


def _cita_o_404(db: Session, cita_id: int) -> Cita:
    cita = db.get(Cita, cita_id)
    if cita is None:
        raise HTTPException(status_code=404, detail=f"Cita {cita_id} no encontrada")
    return cita


def _mensaje_exc(exc: Exception) -> str:
    """Primera línea del error real (p. ej. el mensaje exacto de PostgreSQL)."""
    texto = str(exc).strip()
    return texto.splitlines()[0] if texto else type(exc).__name__


def _guardar(db: Session) -> None:
    confirmar_transaccion(db, "No se pudo guardar la cita en la base de datos")


def _fecha_en_pasado(fecha: datetime) -> bool:
    """Compara una fecha naive o aware contra el momento actual sin TypeError."""
    if fecha.tzinfo is not None:
        from datetime import timezone
        return fecha.astimezone(timezone.utc) < datetime.now(timezone.utc)
    return fecha < datetime.now()


def _contar_citas_en_franja(db: Session, fecha_hora: datetime, duracion_min: int, excluir_id: int | None = None) -> int:
    """Cuenta citas que se solapan con la franja horaria dada."""
    inicio = fecha_hora
    fin = fecha_hora + timedelta(minutes=duracion_min)
    # Solapamiento: cita_inicio < fin_nueva AND cita_fin > inicio_nueva
    # cita_fin = cita.fecha_hora + interval 'duracion_min minutes'
    # Usamos text() para el interval en PostgreSQL
    stmt = select(func.count(Cita.id)).where(
        Cita.activo.is_(True),
        Cita.estado.in_(["Agendada", "Confirmada"]),
        Cita.fecha_hora < fin,
        # cita.fecha_hora + (cita.duracion_min || ' minutes')::interval > inicio
        text("(fecha_hora + (duracion_min || ' minutes')::interval) > :inicio"),
    ).params(inicio=inicio)
    if excluir_id is not None:
        stmt = stmt.where(Cita.id != excluir_id)
    return db.scalar(stmt) or 0


def _construir_salida(db: Session, cita: Cita) -> CitaOut:
    """Construye CitaOut con relaciones cargadas."""
    # Cargar relaciones si no vienen
    if cita.cliente is None:
        db.refresh(cita, ["cliente", "vehiculo", "servicio", "mecanico", "creador"])

    return CitaOut(
        id=cita.id,
        cliente_id=cita.cliente_id,
        vehiculo_id=cita.vehiculo_id,
        fecha_hora=cita.fecha_hora,
        duracion_min=cita.duracion_min,
        motivo=cita.motivo,
        servicio_id=cita.servicio_id,
        mecanico_id=cita.mecanico_id,
        estado=cita.estado,
        recogida_domicilio=cita.recogida_domicilio,
        direccion_recogida=cita.direccion_recogida,
        requiere_auto_cortesia=cita.requiere_auto_cortesia,
        notas=cita.notas,
        creada_por=cita.creada_por,
        orden_id=cita.orden_id,
        created_at=cita.created_at,
        updated_at=cita.updated_at,
        activo=cita.activo,
        cliente_nombre=cita.cliente.nombre if cita.cliente else None,
        cliente_categoria=str(cita.cliente.categoria) if cita.cliente else None,
        vehiculo_placas=cita.vehiculo.placas if cita.vehiculo else None,
        vehiculo_marca=cita.vehiculo.marca if cita.vehiculo else None,
        vehiculo_modelo=cita.vehiculo.modelo if cita.vehiculo else None,
        servicio_nombre=cita.servicio.nombre if cita.servicio else None,
        mecanico_nombre=cita.mecanico.nombre if cita.mecanico else None,
        creador_nombre=cita.creador.nombre if cita.creador else None,
    )


@router.get(
    "",
    response_model=list[CitaOut],
    summary="Listar citas",
    description="Listado con filtros por rango de fechas, estado y paginación. Incluye relaciones para la UI.",
)
def listar_citas(
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
    desde: Annotated[datetime | None, Query(description="Fecha/hora inicio (ISO 8601)")] = None,
    hasta: Annotated[datetime | None, Query(description="Fecha/hora fin (ISO 8601)")] = None,
    estado: Annotated[str | None, Query(pattern="^(Agendada|Confirmada|Cumplida|No_asistio|Cancelada)$")] = None,
    cliente_id: Annotated[int | None, Query(gt=0)] = None,
    vehiculo_id: Annotated[int | None, Query(gt=0)] = None,
    incluir_inactivos: Annotated[bool, Query(description="Incluir citas con activo=false")] = False,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> list[CitaOut]:
    stmt = (
        select(Cita)
        .options(
            selectinload(Cita.cliente),
            selectinload(Cita.vehiculo),
            selectinload(Cita.servicio),
            selectinload(Cita.mecanico),
            selectinload(Cita.creador),
        )
        .order_by(Cita.fecha_hora.asc())
    )
    if not incluir_inactivos:
        stmt = stmt.where(Cita.activo.is_(True))
    if desde is not None:
        stmt = stmt.where(Cita.fecha_hora >= desde)
    if hasta is not None:
        stmt = stmt.where(Cita.fecha_hora <= hasta)
    if estado is not None:
        stmt = stmt.where(Cita.estado == estado)
    if cliente_id is not None:
        stmt = stmt.where(Cita.cliente_id == cliente_id)
    if vehiculo_id is not None:
        stmt = stmt.where(Cita.vehiculo_id == vehiculo_id)

    stmt = stmt.offset(skip).limit(limit)
    citas = db.scalars(stmt).all()
    return [_construir_salida(db, c) for c in citas]


@router.get(
    "/conteo-por-franja",
    response_model=list[CitasConteoPorHora],
    summary="Conteo de citas por franja horaria",
    description="Devuelve el número de citas activas por franja de 30 min en el rango dado. Para avisar de saturación (≥3).",
)
def conteo_por_franja(
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
    desde: Annotated[datetime, Query(description="Fecha/hora inicio")] = None,
    hasta: Annotated[datetime, Query(description="Fecha/hora fin")] = None,
) -> list[CitasConteoPorHora]:
    if desde is None:
        desde = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    if hasta is None:
        hasta = desde + timedelta(days=7)

    # Traer todas las citas activas en el rango
    citas = db.scalars(
        select(Cita)
        .where(
            Cita.activo.is_(True),
            Cita.estado.in_(["Agendada", "Confirmada"]),
            Cita.fecha_hora >= desde,
            Cita.fecha_hora <= hasta,
        )
        .order_by(Cita.fecha_hora)
    ).all()

    # Agrupar por franjas de 30 min
    from collections import defaultdict
    franjas: dict[datetime, int] = defaultdict(int)

    for cita in citas:
        # Redondear hacia abajo a la franja de 30 min más cercana
        minuto = cita.fecha_hora.minute
        inicio_franja = cita.fecha_hora.replace(
            minute=(minuto // 30) * 30, second=0, microsecond=0
        )
        # Contar cuántas franjas de 30 min ocupa la cita
        franjas_ocupadas = max(1, (cita.duracion_min + 29) // 30)
        for i in range(franjas_ocupadas):
            franja = inicio_franja + timedelta(minutes=30 * i)
            franjas[franja] += 1

    resultado = []
    for franja, total in sorted(franjas.items()):
        resultado.append(
            CitasConteoPorHora(
                fecha_hora=franja,
                total=total,
                aviso_saturacion=total >= 3,
            )
        )
    return resultado


@router.get(
    "/{cita_id}",
    response_model=CitaOut,
    summary="Obtener una cita",
    description="Detalle de la cita con relaciones cargadas.",
)
def obtener_cita(
    cita_id: int,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> CitaOut:
    cita = _cita_o_404(db, cita_id)
    return _construir_salida(db, cita)


@router.post(
    "",
    response_model=CitaOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear cita",
    description=(
        "Agenda una cita. Valida: fecha en el futuro, vehículo del cliente. "
        "Si el cliente es VIP, sugiere recogida_domicilio y auto de cortesía. "
        "Avisa (no bloquea) si hay ≥3 citas en la misma franja horaria."
    ),
)
def crear_cita(
    payload: CitaCreate,
    response: Response,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> CitaOut:
    cliente = _cliente_activo(db, payload.cliente_id)
    vehiculo = _vehiculo_activo(db, payload.vehiculo_id)

    # Validar que el vehículo pertenezca al cliente
    if vehiculo.cliente_id != cliente.id:
        raise HTTPException(
            status_code=400,
            detail=f"El vehículo {vehiculo.id} pertenece al cliente {vehiculo.cliente_id}, no al {cliente.id}",
        )

    # Validar fecha no en el pasado (ya lo hace el validador del schema)
    if _fecha_en_pasado(payload.fecha_hora):
        raise HTTPException(status_code=400, detail="La fecha/hora de la cita no puede estar en el pasado")

    # Aviso de saturación (no bloquea)
    total_en_franja = _contar_citas_en_franja(db, payload.fecha_hora, payload.duracion_min)
    aviso_saturacion = total_en_franja >= 3

    # VIP: sugerir recogida y auto de cortesía por defecto
    recogida = payload.recogida_domicilio
    auto_cortesia = payload.requiere_auto_cortesia
    if str(cliente.categoria) == "VIP":
        if not recogida:
            recogida = True
        if not auto_cortesia:
            auto_cortesia = True

    cita = Cita(
        cliente_id=cliente.id,
        vehiculo_id=vehiculo.id,
        fecha_hora=payload.fecha_hora,
        duracion_min=payload.duracion_min,
        motivo=payload.motivo,
        servicio_id=payload.servicio_id,
        mecanico_id=payload.mecanico_id,
        estado=payload.estado,
        recogida_domicilio=recogida,
        direccion_recogida=payload.direccion_recogida,
        requiere_auto_cortesia=auto_cortesia,
        notas=payload.notas,
        creada_por=usuario.id,
    )
    db.add(cita)
    try:
        db.flush()  # para obtener ID
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada=_TABLA,
                registro_id=cita.id,
                accion="Creacion",
                detalle=f"Cita {cita.id} creada para {cita.fecha_hora} (cliente {cliente.nombre}, vehículo {vehiculo.placas})",
            )
        )
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise error_bd_a_http(exc, "No se pudo crear la cita") from exc

    db.refresh(cita)
    response.headers["Location"] = f"{settings.API_V1_PREFIX}/citas/{cita.id}"

    salida = _construir_salida(db, cita)
    # Agregar header de aviso si hay saturación
    if aviso_saturacion:
        response.headers["X-Aviso-Saturacion"] = "true"
        response.headers["X-Aviso-Mensaje"] = (
            f"Hay {total_en_franja + 1} citas en esa franja horaria. Considere reprogramar."
        )

    return salida


@router.put(
    "/{cita_id}",
    response_model=CitaOut,
    summary="Actualizar cita",
    description="Actualización parcial. Validaciones de fecha, vehículo y cliente. Solo Admin/Recepción.",
)
def actualizar_cita(
    cita_id: int,
    payload: CitaUpdate,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> CitaOut:
    cita = _cita_o_404(db, cita_id)
    datos = payload.model_dump(exclude_unset=True)

    if "cliente_id" in datos:
        _cliente_activo(db, datos["cliente_id"])
    if "vehiculo_id" in datos:
        vehiculo = _vehiculo_activo(db, datos["vehiculo_id"])
        # Si también se cambia cliente_id, validar pertenencia con el nuevo
        cliente_id_validar = datos.get("cliente_id", cita.cliente_id)
        if vehiculo.cliente_id != cliente_id_validar:
            raise HTTPException(
                status_code=400,
                detail=f"El vehículo {vehiculo.id} pertenece al cliente {vehiculo.cliente_id}, no al {cliente_id_validar}",
            )

    if "fecha_hora" in datos and _fecha_en_pasado(datos["fecha_hora"]):
        raise HTTPException(status_code=400, detail="La fecha/hora no puede estar en el pasado")

    # Aviso de saturación si cambia fecha/hora
    if "fecha_hora" in datos or "duracion_min" in datos:
        nueva_fecha = datos.get("fecha_hora", cita.fecha_hora)
        nueva_duracion = datos.get("duracion_min", cita.duracion_min)
        total = _contar_citas_en_franja(db, nueva_fecha, nueva_duracion, excluir_id=cita_id)
        if total >= 3:
            # Solo avisamos, no bloqueamos
            pass

    for campo, valor in datos.items():
        setattr(cita, campo, valor)

    db.add(
        Bitacora(
            usuario_id=usuario.id,
            tabla_afectada=_TABLA,
            registro_id=cita.id,
            accion="Actualizacion",
            detalle=f"Cita {cita.id} actualizada: {', '.join(datos.keys())}",
        )
    )
    _guardar(db)
    db.refresh(cita)
    return _construir_salida(db, cita)


@router.post(
    "/{cita_id}/cancelar",
    response_model=CitaOut,
    summary="Cancelar cita",
    description="Marca la cita como Cancelada con motivo obligatorio. Borrado lógico, no se elimina.",
)
def cancelar_cita(
    cita_id: int,
    payload: CitaCancelar,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> CitaOut:
    cita = _cita_o_404(db, cita_id)
    if not cita.activo:
        raise HTTPException(status_code=400, detail="La cita ya está cancelada")

    if cita.estado == "Cumplida":
        raise HTTPException(status_code=400, detail="No se puede cancelar una cita ya cumplida (convertida en orden)")

    if cita.orden_id is not None:
        raise HTTPException(status_code=400, detail="Esta cita ya se convirtió en orden; cancele la orden en su lugar")

    cita.estado = "Cancelada"
    cita.activo = False
    if cita.notas:
        cita.notas += f"\n[Cancelada por {usuario.nombre}: {payload.motivo}]"
    else:
        cita.notas = f"[Cancelada por {usuario.nombre}: {payload.motivo}]"

    db.add(
        Bitacora(
            usuario_id=usuario.id,
            tabla_afectada=_TABLA,
            registro_id=cita.id,
            accion="Cancelacion",
            detalle=f"Cita {cita.id} cancelada: {payload.motivo}",
        )
    )
    _guardar(db)
    db.refresh(cita)
    return _construir_salida(db, cita)


@router.post(
    "/{cita_id}/convertir-en-orden",
    response_model=CitaOut,
    summary="Convertir cita en orden de servicio",
    description=(
        "Crea una orden en estado Recibido con cliente, vehículo y motivo de la cita. "
        "Guarda orden_id en la cita y la marca Cumplida. Todo en una transacción con bitácora. "
        "Solo Admin/Recepción."
    ),
)
def convertir_en_orden(
    cita_id: int,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> CitaOut:
    cita = _cita_o_404(db, cita_id)

    if not cita.activo:
        raise HTTPException(status_code=400, detail="La cita está cancelada")

    if cita.estado == "Cumplida" and cita.orden_id:
        raise HTTPException(status_code=400, detail=f"Esta cita ya se convirtió en la orden {cita.orden_id}")

    if cita.orden_id is not None:
        raise HTTPException(status_code=400, detail="Esta cita ya tiene una orden asociada")

    # La orden requiere cliente_id y vehiculo_id NOT NULL: validar antes de insertar
    if not cita.cliente_id or not cita.vehiculo_id:
        raise HTTPException(
            status_code=400,
            detail="La cita no tiene cliente o vehículo asignado; asígnalos antes de convertirla en orden",
        )

    # Validar cliente y vehículo activos
    cliente = _cliente_activo(db, cita.cliente_id)
    vehiculo = _vehiculo_activo(db, cita.vehiculo_id)

    try:
        # 1. Crear la orden
        orden = OrdenServicio(
            cliente_id=cliente.id,
            vehiculo_id=vehiculo.id,
            estado="Recibido",
            falla_reportada=cita.motivo or "Cita programada",
        )
        db.add(orden)
        db.flush()  # obtener orden.id

        # 2. Historial de etapa inicial
        from app.models import HistorialEtapa
        db.add(
            HistorialEtapa(
                orden_id=orden.id,
                etapa_anterior=None,
                etapa_nueva="Recibido",
                usuario_id=usuario.id,
            )
        )

        # 3. Bitácora de la orden
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada="ordenes_servicio",
                registro_id=orden.id,
                accion="Creacion",
                detalle=f"Orden {orden.id} creada desde cita {cita.id} (cliente {cliente.nombre}, vehículo {vehiculo.placas})",
            )
        )

        # 4. Actualizar la cita
        cita.estado = "Cumplida"
        cita.orden_id = orden.id
        if cita.notas:
            cita.notas += f"\n[Convertida en orden {orden.id} por {usuario.nombre}]"
        else:
            cita.notas = f"[Convertida en orden {orden.id} por {usuario.nombre}]"

        # 5. Bitácora de la cita. OJO: accion_bitacora solo admite
        # Creacion/Actualizacion/Cancelacion/Autorizacion/Consulta_Confidencial;
        # "Conversion" rompía el insert con invalid input value for enum.
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada=_TABLA,
                registro_id=cita.id,
                accion="Actualizacion",
                detalle=f"Cita {cita.id} convertida en orden {orden.id}",
            )
        )

        db.commit()
    except HTTPException:
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo convertir la cita en orden: {_mensaje_exc(exc)}",
        ) from exc

    db.refresh(cita)
    return _construir_salida(db, cita)