"""Endpoints de vehiculos (VEH-01 a VEH-08 + Bloque 12 ficha técnica).

Autenticacion y privacidad:

* Todo el router exige ``Authorization: Bearer <token>`` (``get_current_user``).
* Crear y actualizar (completa) estan limitados a Administrador y Recepcion;
  un Mecanico recibe 403 (SEG-02, SEG-03).
* El Mecanico puede consultar placas, VIN, marca, modelo, kilometraje y ficha
  técnica, pero ``valor_aproximado`` siempre sale ``null`` (SEG-18).
* El Mecanico puede editar SOLO campos técnicos (motor, transmision, traccion,
  combustible, color_interior, notas_tecnicas, kilometraje_entrada) de
  vehiculos en sus ordenes asignadas; no puede crear vehiculos ni cambiar
  dueño, placas, VIN ni valor.

Convenciones:

* Prefijo ``/api/v1`` aplicado en ``main.py``; aqui solo va ``/vehiculos``.
* Borrado logico: no hay DELETE. Se apaga con ``PUT {"activo": false}`` (SEG-07).
* No se puede registrar un vehiculo a nombre de un cliente dado de baja.
* Al proporcionar ``modelo_id`` (catálogo), se rellena ``tipo_carroceria`` si
  viene vacío.
* PostgreSQL distingue mayusculas en ``LIKE``; las busquedas usan ``ILIKE``
  para mantener el comportamiento insensible a mayusculas (los acentos si se
  distinguen).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.core.busqueda import columna_sin_acentos, sin_acentos
from app.core.config import settings
from app.core.database import get_db
from app.core.db_errors import confirmar_transaccion
from app.core.deps import UsuarioActual, get_current_user, requiere_roles
from app.core.privacidad import ROL_MECANICO, vehiculo_mecanico_editable, vehiculo_visible
from app.models import CatalogoModelo, Cliente, Mecanico, OrdenMecanico, OrdenServicio, PolizaSeguro, Vehiculo
from app.schemas.polizas import PolizaOut
from app.schemas.vehiculos import VehiculoCreate, VehiculoMecanicoUpdate, VehiculoOut, VehiculoUpdate

router = APIRouter(
    prefix="/vehiculos",
    tags=["Vehiculos"],
    dependencies=[Depends(get_current_user)],
)


def _cliente_activo(db: Session, cliente_id: int) -> Cliente:
    """Valida que el dueño exista y siga vigente."""
    cliente = db.get(Cliente, cliente_id)
    if cliente is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cliente {cliente_id} no encontrado",
        )
    if not cliente.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El cliente {cliente_id} esta dado de baja",
        )
    return cliente


def _vehiculo_o_404(db: Session, vehiculo_id: int) -> Vehiculo:
    """Busca un vehiculo por id o lanza 404."""
    vehiculo = db.get(Vehiculo, vehiculo_id)
    if vehiculo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vehiculo {vehiculo_id} no encontrado",
        )
    return vehiculo


def _vehiculo_con_relaciones(db: Session, vehiculo_id: int) -> Vehiculo:
    """Vehiculo con cliente y modelo_catalogo cargados para validaciones."""
    vehiculo = db.scalar(
        select(Vehiculo)
        .options(selectinload(Vehiculo.cliente), selectinload(Vehiculo.modelo_catalogo))
        .where(Vehiculo.id == vehiculo_id)
    )
    if vehiculo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Vehiculo {vehiculo_id} no encontrado",
        )
    return vehiculo


def _mecanico_actual(db: Session, usuario_id: int) -> Mecanico | None:
    """Obtiene el mecanico vinculado al usuario actual (si tiene)."""
    # Usuario tiene mecanico_id, no al reves
    from app.models import Usuario
    usuario = db.get(Usuario, usuario_id)
    if usuario and usuario.mecanico_id:
        return db.get(Mecanico, usuario.mecanico_id)
    return None


def _es_vehiculo_del_mecanico(db: Session, vehiculo_id: int, mecanico_id: int) -> bool:
    """
    Verifica si el vehiculo tiene una orden asignada a este mecanico
    (responsable principal o participante en orden_mecanicos activo).
    """
    # Como responsable principal
    if db.scalar(
        select(OrdenServicio.id).where(
            OrdenServicio.vehiculo_id == vehiculo_id,
            OrdenServicio.mecanico_id == mecanico_id,
            OrdenServicio.activo.is_(True),
        )
    ):
        return True
    # Como participante en orden_mecanicos
    if db.scalar(
        select(OrdenMecanico.id).where(
            OrdenMecanico.orden_id.in_(
                select(OrdenServicio.id).where(
                    OrdenServicio.vehiculo_id == vehiculo_id,
                    OrdenServicio.activo.is_(True),
                )
            ),
            OrdenMecanico.mecanico_id == mecanico_id,
            OrdenMecanico.activo.is_(True),
        )
    ):
        return True
    return False


def _guardar(db: Session) -> None:
    """Commit con rollback y traduccion de errores reales de PostgreSQL."""
    confirmar_transaccion(
        db, "No se pudo guardar el vehiculo en la base de datos"
    )


def _aplicar_catalogo_si_vacio(payload_dict: dict, db: Session) -> dict:
    """
    Si viene modelo_id y tipo_carroceria está vacío, lo rellena desde el catálogo.
    No pisa lo que el usuario envió explícitamente.
    """
    modelo_id = payload_dict.get("modelo_id")
    tipo_carroceria = payload_dict.get("tipo_carroceria")
    if modelo_id and tipo_carroceria is None:
        modelo = db.get(CatalogoModelo, modelo_id)
        if modelo and modelo.tipo_carroceria:
            payload_dict["tipo_carroceria"] = modelo.tipo_carroceria
    return payload_dict


@router.get(
    "",
    response_model=list[VehiculoOut],
    summary="Listar vehiculos",
    description=(
        "Listado paginado con filtro por cliente y busqueda por placas, VIN, "
        "marca o modelo. Si el usuario es Mecanico, `valor_aproximado` sale "
        "en `null`."
    ),
)
def listar_vehiculos(
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
    cliente_id: Annotated[
        int | None, Query(gt=0, description="Filtra los vehiculos de un cliente")
    ] = None,
    q: Annotated[
        str | None,
        Query(
            min_length=1,
            max_length=50,
            description="Busca en placas, VIN, marca y modelo",
        ),
    ] = None,
    incluir_inactivos: Annotated[
        bool, Query(description="Incluye vehiculos con activo = 0")
    ] = False,
    skip: Annotated[int, Query(ge=0, description="Registros a saltar")] = 0,
    limit: Annotated[
        int, Query(ge=1, le=200, description="Maximo de registros")
    ] = 50,
) -> list[VehiculoOut]:
    stmt = select(Vehiculo)
    if not incluir_inactivos:
        stmt = stmt.where(Vehiculo.activo.is_(True))
    if cliente_id is not None:
        stmt = stmt.where(Vehiculo.cliente_id == cliente_id)
    if q:
        # Busqueda en la BD sin distinguir mayusculas ni acentos.
        patron = f"%{sin_acentos(q.strip())}%"
        stmt = stmt.where(
            or_(
                columna_sin_acentos(Vehiculo.placas).like(patron),
                columna_sin_acentos(Vehiculo.vin).like(patron),
                columna_sin_acentos(Vehiculo.marca).like(patron),
                columna_sin_acentos(Vehiculo.modelo).like(patron),
            )
        )
    stmt = stmt.order_by(Vehiculo.placas, Vehiculo.id).offset(skip).limit(limit)
    return [vehiculo_visible(vehiculo, usuario) for vehiculo in db.scalars(stmt)]


@router.get(
    "/{vehiculo_id}",
    response_model=VehiculoOut,
    summary="Obtener un vehiculo",
    description=(
        "Ficha del vehiculo con ficha tecnica completa. "
        "Para el rol Mecanico el valor estimado sale en `null` (SEG-18)."
    ),
)
def obtener_vehiculo(
    vehiculo_id: int, usuario: UsuarioActual, db: Session = Depends(get_db)
) -> VehiculoOut:
    vehiculo = _vehiculo_con_relaciones(db, vehiculo_id)
    return vehiculo_visible(vehiculo, usuario)


@router.get(
    "/{vehiculo_id}/polizas",
    response_model=list[PolizaOut],
    summary="Pólizas de seguro de un vehículo",
    description=(
        "Historial de pólizas del vehículo (VEH-04) ordenado por "
        "`vigencia_fin` descendente; la vigente alimenta la alerta de "
        "vencimiento a 30 días (VEH-05). Cualquier usuario autenticado "
        "puede consultarlas; solo Administrador y Recepcion las modifican "
        "(via /polizas)."
    ),
)
def listar_polizas_de_vehiculo(
    vehiculo_id: int, db: Session = Depends(get_db)
) -> list[PolizaOut]:
    vehiculo = _vehiculo_o_404(db, vehiculo_id)
    polizas = db.scalars(
        select(PolizaSeguro)
        .where(PolizaSeguro.vehiculo_id == vehiculo.id)
        .order_by(PolizaSeguro.vigencia_fin.desc(), PolizaSeguro.id.desc())
    ).all()
    return [
        PolizaOut(
            id=p.id,
            vehiculo_id=p.vehiculo_id,
            vehiculo_placas=vehiculo.placas,
            aseguradora=p.aseguradora,
            numero_poliza=p.numero_poliza,
            vigencia_inicio=p.vigencia_inicio,
            vigencia_fin=p.vigencia_fin,
            cobertura=p.cobertura,
            activo=p.activo,
            created_at=p.created_at,
        )
        for p in polizas
    ]


@router.post(
    "",
    response_model=VehiculoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear vehiculo",
    description=(
        "Alta de vehiculo asociada a un cliente vigente. "
        "Si se envia ``modelo_id`` y ``tipo_carroceria`` viene vacio, "
        "se autocompleta desde el catalogo. "
        "Solo Administrador y Recepcion."
    ),
    dependencies=[Depends(requiere_roles("Administrador", "Recepcion"))],
)
def crear_vehiculo(
    payload: VehiculoCreate,
    response: Response,
    db: Session = Depends(get_db),
) -> Vehiculo:
    _cliente_activo(db, payload.cliente_id)
    datos = _aplicar_catalogo_si_vacio(payload.model_dump(), db)
    vehiculo = Vehiculo(**datos)
    db.add(vehiculo)
    _guardar(db)
    db.refresh(vehiculo)
    response.headers["Location"] = (
        f"{settings.API_V1_PREFIX}/vehiculos/{vehiculo.id}"
    )
    return vehiculo


@router.put(
    "/{vehiculo_id}",
    response_model=VehiculoOut,
    summary="Actualizar vehiculo (completa)",
    description=(
        "Actualizacion parcial: solo se aplican los campos enviados "
        "(`exclude_unset`). Enviar `null` limpia un campo opcional. "
        "Si se envia ``modelo_id`` y ``tipo_carroceria`` esta vacio, "
        "se autocompleta desde el catalogo. "
        "Cambiar ``cliente_id`` exige que el nuevo dueño este vigente. "
        "Solo Administrador y Recepcion."
    ),
    dependencies=[Depends(requiere_roles("Administrador", "Recepcion"))],
)
def actualizar_vehiculo(
    vehiculo_id: int,
    payload: VehiculoUpdate,
    db: Session = Depends(get_db),
) -> Vehiculo:
    datos = payload.model_dump(exclude_unset=True)
    if not datos:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Envia al menos un campo para actualizar",
        )

    vehiculo = _vehiculo_o_404(db, vehiculo_id)
    if "cliente_id" in datos:
        _cliente_activo(db, datos["cliente_id"])

    datos = _aplicar_catalogo_si_vacio(datos, db)

    for campo, valor in datos.items():
        setattr(vehiculo, campo, valor)

    _guardar(db)
    db.refresh(vehiculo)
    return vehiculo


@router.patch(
    "/{vehiculo_id}/tecnico",
    response_model=VehiculoOut,
    summary="Actualizar ficha técnica (Mecánico)",
    description=(
        "Permite al Mecánico editar SOLO los campos técnicos de un vehiculo "
        "que tenga asignado en sus ordenes: motor, transmision, traccion, "
        "combustible, color_interior, notas_tecnicas, kilometraje_entrada. "
        "No puede cambiar dueño, placas, VIN, marca, modelo, año, versión, "
        "valor_aproximado ni estado activo. "
        "Retorna 403 si el vehiculo no pertenece a sus ordenes."
    ),
    dependencies=[Depends(requiere_roles("Mecanico"))],
)
def actualizar_ficha_tecnica_mecanico(
    vehiculo_id: int,
    payload: VehiculoMecanicoUpdate,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> VehiculoOut:
    # Obtener el mecánico vinculado al usuario
    mecanico = _mecanico_actual(db, usuario.id)
    if mecanico is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tu usuario no tiene un mecánico vinculado",
        )

    # Verificar que el vehiculo está en sus ordenes
    if not _es_vehiculo_del_mecanico(db, vehiculo_id, mecanico.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permiso para editar este vehiculo (no esta en tus ordenes)",
        )

    vehiculo = _vehiculo_o_404(db, vehiculo_id)
    datos = payload.model_dump(exclude_unset=True)
    if not datos:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Envia al menos un campo técnico para actualizar",
        )

    # Validación cruzada: ultimo_servicio_km <= kilometraje_entrada
    nuevo_km = datos.get("kilometraje_entrada", vehiculo.kilometraje_entrada)
    # nota: ultimo_servicio_km no es editable por el mecanico en este endpoint,
    # pero validamos por si acaso
    if vehiculo.ultimo_servicio_km is not None and nuevo_km is not None:
        if vehiculo.ultimo_servicio_km > nuevo_km:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="ultimo_servicio_km no puede ser mayor que kilometraje_entrada",
            )

    for campo, valor in datos.items():
        setattr(vehiculo, campo, valor)

    _guardar(db)
    db.refresh(vehiculo)
    return vehiculo_visible(vehiculo, usuario)


@router.get(
    "/{vehiculo_id}/editable-mecanico",
    response_model=dict,
    summary="Campos editables por el Mecánico",
    description=(
        "Devuelve solo los campos que el Mecánico puede editar en este vehiculo "
        "(para poblar el formulario en la tableta). Retorna 403 si no tiene permiso."
    ),
    dependencies=[Depends(requiere_roles("Mecanico"))],
)
def obtener_campos_editables_mecanico(
    vehiculo_id: int,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> dict:
    mecanico = _mecanico_actual(db, usuario.id)
    if mecanico is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tu usuario no tiene un mecánico vinculado",
        )

    if not _es_vehiculo_del_mecanico(db, vehiculo_id, mecanico.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permiso para ver este vehiculo",
        )

    vehiculo = _vehiculo_o_404(db, vehiculo_id)
    return vehiculo_mecanico_editable(vehiculo)
