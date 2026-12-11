"""Consulta y edición de parámetros de negocio, solo Administrador."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.db_errors import error_bd_a_http
from app.core.deps import UsuarioActual, requiere_roles
from app.models import Bitacora, Parametro
from app.schemas.parametros import ParametroOut, ParametroUpdateIn

router = APIRouter(
    prefix="/parametros",
    tags=["Parámetros"],
    dependencies=[Depends(requiere_roles("Administrador"))],
)


@router.get("", response_model=list[ParametroOut])
def listar_parametros(db: Session = Depends(get_db)) -> list[Parametro]:
    return list(
        db.scalars(
            select(Parametro)
            .where(Parametro.activo.is_(True))
            .order_by(Parametro.clave, Parametro.id)
        ).all()
    )


@router.put("/{parametro_id}", response_model=ParametroOut)
def actualizar_parametro(
    parametro_id: int,
    payload: ParametroUpdateIn,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> Parametro:
    parametro = db.get(Parametro, parametro_id)
    if parametro is None:
        raise HTTPException(status_code=404, detail="Parámetro no encontrado")

    if parametro.clave == "tolerancia_reautorizacion":
        try:
            valor = float(payload.valor)
            if valor < 0 or valor > 100:
                raise ValueError
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="La tolerancia debe ser un porcentaje entre 0 y 100") from exc
    elif parametro.clave == "umbral_piezas_caras":
        try:
            valor = float(payload.valor)
            if valor < 0:
                raise ValueError
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="El umbral debe ser un importe mayor o igual a 0") from exc

    parametro.valor = payload.valor.strip()
    parametro.descripcion = payload.descripcion
    db.add(
        Bitacora(
            usuario_id=usuario.id,
            tabla_afectada="parametros",
            registro_id=parametro.id,
            accion="Actualizacion",
            detalle=f"Parámetro {parametro.clave} actualizado a {parametro.valor}",
        )
    )
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise error_bd_a_http(exc, "No se pudo actualizar el parámetro") from exc

    db.refresh(parametro)
    return parametro
