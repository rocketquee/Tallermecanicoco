"""Endpoints de fotos del vehículo (Bloque 5 - Fotos).

Reglas de negocio:
- Hasta 30 fotos por orden (trigger en BD: fn_limitar_fotos_orden)
- Máximo 10 MB por archivo (check constraint: ck_fotos_tamano)
- Clasificación: Ingreso / Proceso / Entrega
- Fecha/hora automáticas + usuario que subió (VEH-03)
- Metadatos: sha256, mime_type, tamano_bytes, subida_por, origen
- No se pueden modificar ni borrar (solo baja lógica por Admin con motivo)
- Origen: Camara_Celular / WhatsApp / App

IMPORTANTE: Las fotos NO se guardan en disco de Render ni en PostgreSQL.
Se usa almacenamiento S3-compatible (Cloudflare R2 en prod, local en dev).
"""

import hashlib
import io
import mimetypes
import os
from datetime import datetime
from typing import Annotated, List, Optional

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from sqlalchemy import select, func, or_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.db_errors import error_bd_a_http
from app.core.deps import UsuarioActual, get_current_user, requiere_roles
from app.core.storage import get_storage_backend, generate_photo_key, UploadResult
from app.models import Bitacora, FotoVehiculo, OrdenServicio, OrdenMecanico
from app.schemas.fotos import (
    FotoVehiculoCreate,
    FotoVehiculoOut,
    FotoVehiculoUpdate,
    FotosBatchUploadOut,
    EtapaFoto,
    OrigenFoto,
)

router = APIRouter(
    prefix="/ordenes",
    tags=["Fotos"],
    dependencies=[Depends(get_current_user)],
)

_TABLA = "fotos_vehiculo"

# Tipos MIME permitidos
ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/heic",
    "image/heif",
}
MAX_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_FOTOS_POR_ORDEN = 30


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


def _validar_archivo(file: UploadFile) -> tuple[bytes, str, int]:
    """Valida el archivo y devuelve (contenido, mime_type, size)."""
    # Leer contenido
    content = file.file.read()
    size = len(content)

    # Validar tamaño
    if size > MAX_SIZE_BYTES:
        raise HTTPException(
            status_code=422,
            detail=f"Archivo '{file.filename}' excede 10 MB ({size / 1024 / 1024:.1f} MB)",
        )

    # Detectar MIME type
    mime_type = file.content_type
    if not mime_type or mime_type not in ALLOWED_MIME_TYPES:
        # Intentar adivinar por extensión
        guessed, _ = mimetypes.guess_type(file.filename or "")
        if guessed and guessed in ALLOWED_MIME_TYPES:
            mime_type = guessed
        else:
            raise HTTPException(
                status_code=422,
                detail=f"Tipo de archivo no permitido: {mime_type or 'desconocido'}. Use JPEG, PNG, WebP o HEIC.",
            )

    return content, mime_type, size


def _calcular_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _construir_salida(db: Session, foto: FotoVehiculo, storage) -> FotoVehiculoOut:
    """Construye respuesta con URL firmada de corta duración."""
    # Generar URL firmada (1 hora)
    signed = storage.generate_signed_url(foto.url_foto, expires_in=3600)

    return FotoVehiculoOut(
        id=foto.id,
        orden_id=foto.orden_id,
        url_foto=signed.url,  # URL firmada, nunca pública directa
        etapa=foto.etapa,
        firma_conformidad=foto.firma_conformidad,
        descripcion=foto.descripcion,
        zona=foto.zona,
        origen=foto.origen,
        subida_por=foto.subida_por,
        mime_type=foto.mime_type,
        tamano_bytes=foto.tamano_bytes,
        sha256=foto.sha256,
        whatsapp_message_id=foto.whatsapp_message_id,
        tomada_en=foto.tomada_en,
        created_at=foto.created_at,
        updated_at=foto.updated_at,
        activo=foto.activo,
    )


@router.post(
    "/{orden_id}/fotos",
    response_model=FotosBatchUploadOut,
    status_code=status.HTTP_201_CREATED,
    summary="Subir fotos (múltiples)",
    description=(
        "Sube una o varias fotos a la orden. "
        "Valida: tipo (jpeg, png, webp, heic), tamaño (≤10 MB), límite 30 por orden. "
        "Calcula SHA-256, guarda en almacenamiento S3-compatible y registra en BD. "
        "Origen por defecto: Camara_Celular. "
        "Devuelve 422 legible si se excede el límite (trigger BD)."
    ),
)
async def subir_fotos(
    orden_id: int,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
    etapa: Annotated[EtapaFoto, Form(description="Etapa: Ingreso, Proceso o Entrega")] = "Ingreso",
    descripcion: Annotated[Optional[str], Form(max_length=255)] = None,
    zona: Annotated[Optional[str], Form(max_length=60)] = None,
    origen: Annotated[OrigenFoto, Form(description="Origen de la foto")] = "Camara_Celular",
    firma_conformidad: Annotated[bool, Form(description="Solo para etapa Entrega")] = False,
    fotos: Annotated[List[UploadFile], File(description="Archivos de imagen (máx 10 MB c/u)")] = [],
) -> FotosBatchUploadOut:
    _orden_o_404(db, orden_id, usuario)

    if not fotos:
        raise HTTPException(status_code=400, detail="No se enviaron archivos")

    # Validar etapa Entrega requiere firma_conformidad
    if etapa == "Entrega" and not firma_conformidad:
        raise HTTPException(
            status_code=400,
            detail="Las fotos de Entrega requieren firma_conformidad=true",
        )

    storage = get_storage_backend()
    subidas: List[FotoVehiculoOut] = []
    errores: List[str] = []

    for idx, file in enumerate(fotos):
        try:
            # Validar archivo
            content, mime_type, size = _validar_archivo(file)

            # Calcular SHA-256
            sha256_hex = _calcular_sha256(content)

            # Generar key única
            key = generate_photo_key(orden_id, etapa, file.filename or f"foto_{idx}.jpg")

            # Subir a almacenamiento
            file_obj = io.BytesIO(content)
            upload_result = storage.upload(
                file_obj,
                key,
                mime_type,
                metadata={
                    "orden_id": str(orden_id),
                    "etapa": etapa,
                    "origen": origen,
                    "subida_por": str(usuario.id),
                    "sha256": sha256_hex,
                    "filename_original": file.filename or "",
                },
            )

            # Registrar en BD
            foto = FotoVehiculo(
                orden_id=orden_id,
                url_foto=key,  # Guardamos la key, no la URL
                etapa=etapa,
                firma_conformidad=firma_conformidad,
                descripcion=descripcion,
                zona=zona,
                origen=origen,
                subida_por=usuario.id,
                mime_type=mime_type,
                tamano_bytes=size,
                sha256=sha256_hex,
                tomada_en=datetime.utcnow(),
            )
            db.add(foto)

            try:
                db.flush()
                db.add(
                    Bitacora(
                        usuario_id=usuario.id,
                        tabla_afectada=_TABLA,
                        registro_id=foto.id,
                        accion="Creacion",
                        detalle=f"Foto {foto.id} subida a orden {orden_id} (etapa {etapa}, {size} bytes, {origen})",
                    )
                )
                db.commit()
            except IntegrityError as exc:
                db.rollback()
                # Trigger fn_limitar_fotos_orden lanza P0001
                if hasattr(exc.orig, "pgcode") and exc.orig.pgcode == "P0001":
                    raise HTTPException(
                        status_code=422,
                        detail=f"La orden {orden_id} ya tiene 30 fotos (máximo permitido). Elimine alguna para agregar más.",
                    ) from exc
                raise HTTPException(status_code=500, detail="Error de integridad al guardar foto") from exc
            except SQLAlchemyError as exc:
                db.rollback()
                # Intentar limpiar archivo subido
                try:
                    storage.delete(key)
                except Exception:
                    pass
                raise error_bd_a_http(
                    exc, "No se pudo guardar la foto en la base de datos"
                ) from exc

            db.refresh(foto)
            subidas.append(_construir_salida(db, foto, storage))

        except HTTPException:
            raise
        except Exception as exc:
            errores.append(f"Archivo '{file.filename}': {str(exc)}")

    if not subidas and errores:
        raise HTTPException(status_code=422, detail="; ".join(errores))

    return FotosBatchUploadOut(
        subidas=subidas,
        errores=errores,
        total_subidas=len(subidas),
        total_errores=len(errores),
    )


@router.get(
    "/{orden_id}/fotos",
    response_model=List[FotoVehiculoOut],
    summary="Listar fotos de una orden",
    description="Devuelve fotos con URLs firmadas de 1 hora. Filtrable por etapa.",
)
def listar_fotos(
    orden_id: int,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
    etapa: Annotated[Optional[EtapaFoto], Query(description="Filtrar por etapa")] = None,
    solo_activas: Annotated[bool, Query(description="Solo fotos activas")] = True,
) -> List[FotoVehiculoOut]:
    _orden_o_404(db, orden_id, usuario)

    stmt = select(FotoVehiculo).where(FotoVehiculo.orden_id == orden_id)
    if solo_activas:
        stmt = stmt.where(FotoVehiculo.activo.is_(True))
    if etapa:
        stmt = stmt.where(FotoVehiculo.etapa == etapa)
    stmt = stmt.order_by(FotoVehiculo.created_at.asc())

    fotos = db.scalars(stmt).all()
    storage = get_storage_backend()
    return [_construir_salida(db, f, storage) for f in fotos]


@router.get(
    "/{orden_id}/fotos/{foto_id}",
    response_model=FotoVehiculoOut,
    summary="Obtener una foto individual",
    description="Devuelve la foto con URL firmada de 1 hora.",
)
def obtener_foto(
    orden_id: int,
    foto_id: int,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> FotoVehiculoOut:
    _orden_o_404(db, orden_id, usuario)

    foto = db.get(FotoVehiculo, foto_id)
    if not foto or foto.orden_id != orden_id:
        raise HTTPException(status_code=404, detail=f"Foto {foto_id} no encontrada en esta orden")

    storage = get_storage_backend()
    return _construir_salida(db, foto, storage)


@router.patch(
    "/{orden_id}/fotos/{foto_id}",
    response_model=FotoVehiculoOut,
    summary="Actualizar metadatos de foto (solo Admin)",
    description="Permite cambiar descripcion, zona, firma_conformidad. No modifica el archivo.",
    dependencies=[Depends(requiere_roles("Administrador"))],
)
def actualizar_foto(
    orden_id: int,
    foto_id: int,
    payload: FotoVehiculoUpdate,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> FotoVehiculoOut:
    _orden_o_404(db, orden_id, usuario)

    foto = db.get(FotoVehiculo, foto_id)
    if not foto or foto.orden_id != orden_id:
        raise HTTPException(status_code=404, detail=f"Foto {foto_id} no encontrada")

    datos = payload.model_dump(exclude_unset=True)
    for campo, valor in datos.items():
        setattr(foto, campo, valor)

    foto.updated_at = datetime.utcnow()

    try:
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada=_TABLA,
                registro_id=foto.id,
                accion="Actualizacion",
                detalle=f"Foto {foto_id} actualizada: {', '.join(datos.keys())}",
            )
        )
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise error_bd_a_http(exc, "No se pudo actualizar la foto") from exc

    db.refresh(foto)
    storage = get_storage_backend()
    return _construir_salida(db, foto, storage)


@router.delete(
    "/{orden_id}/fotos/{foto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Baja lógica de foto (solo Admin con motivo)",
    description="Marca la foto como inactiva. Requiere motivo. No borra el archivo del almacenamiento.",
    dependencies=[Depends(requiere_roles("Administrador"))],
)
def eliminar_foto(
    orden_id: int,
    foto_id: int,
    motivo: Annotated[str, Query(min_length=1, max_length=500, description="Motivo obligatorio")],
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> None:
    _orden_o_404(db, orden_id, usuario)

    foto = db.get(FotoVehiculo, foto_id)
    if not foto or foto.orden_id != orden_id:
        raise HTTPException(status_code=404, detail=f"Foto {foto_id} no encontrada")

    if not foto.activo:
        raise HTTPException(status_code=400, detail="La foto ya está inactiva")

    foto.activo = False
    foto.updated_at = datetime.utcnow()

    try:
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada=_TABLA,
                registro_id=foto.id,
                accion="Cancelacion",
                detalle=f"Foto {foto_id} dada de baja: {motivo}",
            )
        )
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise error_bd_a_http(exc, "No se pudo dar de baja la foto") from exc


# Endpoint local para servir archivos en desarrollo (LocalStorage)
@router.get(
    "/storage/local/{key:path}",
    summary="Servir archivo local (solo desarrollo)",
    description="Endpoint interno para LocalStorage. Valida token firmado.",
    include_in_schema=False,
)
def servir_local(
    key: str,
    token: Annotated[str, Query()],
    exp: Annotated[int, Query()],
    db: Session = Depends(get_db),
):
    from app.core.config import settings
    from fastapi.responses import FileResponse

    if settings.APP_ENV == "production":
        raise HTTPException(status_code=404, detail="No disponible en producción")

    storage = get_storage_backend()
    if not isinstance(storage, LocalStorage):
        raise HTTPException(status_code=404, detail="Backend no es LocalStorage")

    if not storage.validate_signed_token(key, token, exp):
        raise HTTPException(status_code=403, detail="Token inválido o expirado")

    full_path = storage._full_path(key)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="Archivo no encontrado")

    # Obtener MIME type de metadatos
    meta = storage.get_metadata(key)
    media_type = meta.get("mime_type", "application/octet-stream") if meta else "application/octet-stream"

    return FileResponse(full_path, media_type=media_type, filename=os.path.basename(key))