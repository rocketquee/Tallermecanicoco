"""Endpoints de administracion de usuarios (SEG-01, SEG-02, SEG-15).

* Listar usuarios: solo Administrador.
* Restablecer contraseña: solo Administrador; el cambio queda en bitacora.
* El hash de la contraseña nunca se devuelve ni se registra en texto plano.

Convenciones del resto de la API:
* Prefijo ``/api/v1`` aplicado en ``main.py``; aqui solo va ``/usuarios``.
* Los errores de permisos responden 403; los recursos inexistentes, 404.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import UsuarioActual, get_current_user, requiere_roles
from app.core.security import hash_password
from app.models import Bitacora, Mecanico, Usuario
from app.schemas.usuarios import (
    RestablecerPasswordIn,
    UsuarioAdminOut,
    UsuarioCreateIn,
    UsuarioUpdateIn,
)

router = APIRouter(
    prefix="/usuarios",
    tags=["Usuarios"],
    dependencies=[Depends(get_current_user)],
)

_TABLA = "usuarios"


@router.get(
    "",
    response_model=list[UsuarioAdminOut],
    summary="Listar usuarios",
    description=(
        "Devuelve los usuarios del sistema para la pantalla de Configuracion. "
        "Solo Administrador."
    ),
    dependencies=[Depends(requiere_roles("Administrador"))],
)
def listar_usuarios(db: Session = Depends(get_db)) -> list[Usuario]:
    return list(db.scalars(select(Usuario).order_by(Usuario.id)))


def _validar_vinculo_mecanico(db: Session, rol: str, mecanico_id: int | None) -> None:
    if rol != "Mecanico" or mecanico_id is None:
        return
    mecanico = db.get(Mecanico, mecanico_id)
    if mecanico is None or not mecanico.activo:
        raise HTTPException(status_code=400, detail="El mecánico vinculado no está vigente")


@router.post(
    "",
    response_model=UsuarioAdminOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(requiere_roles("Administrador"))],
)
def crear_usuario(
    payload: UsuarioCreateIn,
    admin: UsuarioActual,
    db: Session = Depends(get_db),
) -> Usuario:
    _validar_vinculo_mecanico(db, payload.rol, payload.mecanico_id)
    usuario = Usuario(
        nombre=payload.nombre.strip(),
        correo=payload.correo.strip().lower(),
        password_hash=hash_password(payload.password),
        rol=payload.rol,
        mecanico_id=payload.mecanico_id if payload.rol == "Mecanico" else None,
    )
    db.add(usuario)
    try:
        db.flush()
        db.add(
            Bitacora(
                usuario_id=admin.id,
                tabla_afectada=_TABLA,
                registro_id=usuario.id,
                accion="Creacion",
                detalle=f"Usuario {usuario.correo} creado con rol {usuario.rol}",
            )
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="El correo ya está registrado") from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="No se pudo crear el usuario") from exc

    db.refresh(usuario)
    return usuario


@router.put(
    "/{usuario_id}",
    response_model=UsuarioAdminOut,
    dependencies=[Depends(requiere_roles("Administrador"))],
)
def actualizar_usuario(
    usuario_id: int,
    payload: UsuarioUpdateIn,
    admin: UsuarioActual,
    db: Session = Depends(get_db),
) -> Usuario:
    datos = payload.model_dump(exclude_unset=True)
    if not datos:
        raise HTTPException(status_code=400, detail="Envia al menos un campo")
    usuario = db.get(Usuario, usuario_id)
    if usuario is None:
        raise HTTPException(status_code=404, detail=f"Usuario {usuario_id} no encontrado")
    if usuario.id == admin.id and (
        datos.get("activo") is False
        or ("rol" in datos and datos["rol"] != "Administrador")
    ):
        raise HTTPException(status_code=400, detail="No puedes quitarte el acceso de Administrador")

    rol = datos.get("rol", usuario.rol)
    mecanico_id = datos.get("mecanico_id", usuario.mecanico_id)
    _validar_vinculo_mecanico(db, rol, mecanico_id)
    if rol != "Mecanico":
        datos["mecanico_id"] = None
    if "correo" in datos:
        datos["correo"] = datos["correo"].strip().lower()
    if "nombre" in datos:
        datos["nombre"] = datos["nombre"].strip()
    for campo, valor in datos.items():
        setattr(usuario, campo, valor)

    db.add(
        Bitacora(
            usuario_id=admin.id,
            tabla_afectada=_TABLA,
            registro_id=usuario.id,
            accion="Actualizacion",
            detalle=f"Usuario {usuario.correo} actualizado: {', '.join(sorted(datos))}",
        )
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="El correo ya está registrado") from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="No se pudo actualizar el usuario") from exc

    db.refresh(usuario)
    return usuario


@router.post(
    "/{usuario_id}/restablecer-password",
    response_model=UsuarioAdminOut,
    summary="Restablecer contraseña",
    description=(
        "Define una contraseña nueva para el usuario indicado. "
        "Solo Administrador; el evento queda registrado en la bitacora."
    ),
    dependencies=[Depends(requiere_roles("Administrador"))],
)
def restablecer_password(
    usuario_id: int,
    payload: RestablecerPasswordIn,
    admin: UsuarioActual,
    db: Session = Depends(get_db),
) -> Usuario:
    usuario = db.get(Usuario, usuario_id)
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuario {usuario_id} no encontrado",
        )

    usuario.password_hash = hash_password(payload.password)
    db.add(
        Bitacora(
            usuario_id=admin.id,
            tabla_afectada=_TABLA,
            registro_id=usuario.id,
            accion="Actualizacion",
            detalle=(
                f"Contraseña restablecida para {usuario.correo} "
                f"por el administrador {admin.correo}"
            ),
        )
    )

    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se pudo restablecer la contraseña en la base de datos",
        ) from exc

    db.refresh(usuario)
    return usuario
