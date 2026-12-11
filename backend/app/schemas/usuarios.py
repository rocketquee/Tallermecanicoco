"""Schemas de administracion de usuarios (SEG-01, SEG-02).

Solo el Administrador consume estos endpoints. ``password_hash`` nunca sale
de la base de datos; el restablecimiento recibe la contraseña en claro por
HTTPS y el backend la guarda ya cifrada con scrypt.
"""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


RolUsuario = Literal["Administrador", "Recepcion", "Mecanico"]


class UsuarioAdminOut(BaseModel):
    """Usuario visible en la pantalla de Configuracion."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    correo: str
    rol: RolUsuario
    mecanico_id: Optional[int] = None
    activo: bool


class UsuarioCreateIn(BaseModel):
    nombre: str = Field(..., min_length=3, max_length=150)
    correo: str = Field(..., min_length=3, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    rol: RolUsuario
    mecanico_id: Optional[int] = Field(None, gt=0)
    activo: bool = Field(True, description="Estado activo del usuario (por defecto True)")
    activo: bool = Field(True, description="Estado activo del usuario (por defecto True)")

    @field_validator("nombre", "correo", mode="before")
    @classmethod
    def _limpiar_texto(cls, valor: object) -> object:
        if isinstance(valor, str):
            return " ".join(valor.split())
        return valor


class UsuarioUpdateIn(BaseModel):
    nombre: Optional[str] = Field(None, min_length=3, max_length=150)
    correo: Optional[str] = Field(None, min_length=3, max_length=150)
    rol: Optional[RolUsuario] = None
    mecanico_id: Optional[int] = Field(None, gt=0)
    activo: Optional[bool] = None

    @field_validator("nombre", "correo", mode="before")
    @classmethod
    def _limpiar_texto(cls, valor: object) -> object:
        if isinstance(valor, str):
            valor = " ".join(valor.split())
            return valor or None
        return valor

    @field_validator("activo", mode="before")
    @classmethod
    def _booleano_estricto(cls, valor: object) -> object:
        if valor is None or isinstance(valor, bool):
            return valor
        raise ValueError("debe ser booleano (true o false), no entero (1/0)")


class RestablecerPasswordIn(BaseModel):
    """Nueva contraseña definida por el administrador."""

    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Contraseña nueva; se guarda cifrada con scrypt",
    )
