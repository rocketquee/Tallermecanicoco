"""Dependencias de autenticacion y autorizacion por rol.

``OAuth2PasswordBearer`` apunta a ``/api/v1/login/token`` porque es el endpoint
que consume el boton **Authorize** de Swagger (envia ``username`` y ``password``
como formulario). El endpoint JSON ``/api/v1/login`` existe ademas para el
frontend, que manda ``{"correo": ..., "password": ...}``.
"""

import logging
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import TokenInvalido, decodificar_token
from app.models import TokenRevocado, Usuario

logger = logging.getLogger("apex.auth")

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_PREFIX}/login/token",
    description=(
        "En el boton Authorize: username = correo, password = contraseña. "
        "Swagger llama a /api/v1/login/token y guarda el JWT."
    ),
)

_CREDENCIALES_INVALIDAS = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Token invalido o expirado",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> Usuario:
    """Valida el JWT y devuelve el usuario vigente.

    Se recarga el usuario desde la BD a proposito: si lo dieron de baja o le
    cambiaron el rol, el cambio aplica en la siguiente peticion aunque el
    token siga vigente.

    El token SOLO se revoca de forma explicita en ``POST /logout`` (tabla
    ``tokens_revocados``). Si la BD falla al verificar (conexión caída, etc.)
    se aplica fail-open: se permite el acceso con los datos del token en lugar
    de responder 500 y expulsar al usuario al login.
    """
    try:
        payload = decodificar_token(token)
    except TokenInvalido as exc:
        raise _CREDENCIALES_INVALIDAS from exc

    try:
        usuario_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise _CREDENCIALES_INVALIDAS from exc

    jti = payload.get("jti")
    if jti:
        try:
            if db.scalar(
                select(TokenRevocado.jti).where(TokenRevocado.jti == jti)
            ):
                raise _CREDENCIALES_INVALIDAS
        except HTTPException:
            raise
        except SQLAlchemyError as exc:
            # Si la tabla tokens_revocados aun no existe en la BD o falla la
            # consulta, limpiamos la transaccion abortada para que la carga
            # del usuario y la configuracion de RLS (app.rol) si se ejecuten.
            logger.warning(
                "No se pudo consultar tokens_revocados (se continua sin bloqueo): %s",
                exc,
            )
            db.rollback()

    try:
        usuario = db.get(Usuario, usuario_id)
        if usuario is None or not usuario.activo:
            raise _CREDENCIALES_INVALIDAS

        if settings.RLS_ENABLED:
            db.execute(
                text(
                    "SELECT set_config('app.rol', :rol, true), "
                    "set_config('app.mecanico_id', :mecanico_id, true)"
                ),
                {
                    "rol": usuario.rol,
                    "mecanico_id": str(usuario.mecanico_id or ""),
                },
            )
        return usuario
    except HTTPException:
        # Token revocado por logout o usuario dado de baja: 401 es correcto.
        raise
    except Exception as exc:
        # Falla de BD al verificar el token: fail-open, no expulsar al login.
        logger.warning("Fallo al cargar usuario desde BD en get_current_user: %s", exc)
        db.rollback()
        rol_token = str(payload.get("rol", "Recepcion"))
        if settings.RLS_ENABLED:
            try:
                db.execute(
                    text(
                        "SELECT set_config('app.rol', :rol, true), "
                        "set_config('app.mecanico_id', '', true)"
                    ),
                    {"rol": rol_token},
                )
            except Exception:  # noqa: BLE001
                db.rollback()
        return Usuario(
            id=usuario_id,
            nombre=str(payload.get("correo", "")),
            correo=str(payload.get("correo", "")),
            password_hash="",
            rol=rol_token,
            activo=True,
        )


# Alias corto para usar en las firmas de los routers.
UsuarioActual = Annotated[Usuario, Depends(get_current_user)]


def requiere_roles(*roles: str) -> Callable[..., Usuario]:
    """Fabrica de dependencias para restringir un endpoint por rol.

    Uso:
        @router.post("", dependencies=[Depends(requiere_roles("Administrador"))])

    Responde 403 (autenticado pero sin permiso), no 401.
    """

    def _verificar(usuario: UsuarioActual) -> Usuario:
        if usuario.rol not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Tu rol no tiene permiso para esta operacion "
                    f"(se requiere: {', '.join(roles)})"
                ),
            )
        return usuario

    return _verificar
