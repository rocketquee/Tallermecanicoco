"""Modelo de la tabla catalogo_modelos (Bloque 12 - Módulo Premium).

Catálogo de modelos por marca; anio_inicio es referencia aproximada de lanzamiento.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.catalogo_marcas import CatalogoMarca
    from app.models.vehiculos import Vehiculo


class CatalogoModelo(Base):
    """Modelo de vehículo (ej. 488 GTB, 911, DB11)."""

    __tablename__ = "catalogo_modelos"
    __table_args__ = (
        Index("idx_catalogo_modelos_marca", "marca_id"),
        Index("uq_catalogo_modelos", "marca_id", "nombre", unique=True),
        {
            "comment": "Catálogo de modelos por marca; anio_inicio es referencia aproximada de lanzamiento",
        },
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    marca_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "catalogo_marcas.id",
            name="fk_catalogo_modelos_marca",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    nombre: Mapped[str] = mapped_column(String(80), nullable=False)
    tipo_carroceria: Mapped[str | None] = mapped_column(
        Enum(
            "Sedan",
            "Coupe",
            "Convertible",
            "SUV",
            "Hatchback",
            "Deportivo",
            "Hipercar",
            "Pickup",
            "Otro",
            name="tipo_carroceria",
        )
    )
    anio_inicio: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )
    activo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )

    # N modelos -> 1 marca
    marca: Mapped["CatalogoMarca"] = relationship(back_populates="modelos")

    # 1 modelo -> N vehículos (referencia opcional)
    vehiculos: Mapped[list["Vehiculo"]] = relationship(back_populates="modelo_catalogo")

    def __repr__(self) -> str:
        return f"<CatalogoModelo id={self.id} nombre={self.nombre!r} marca_id={self.marca_id}>"