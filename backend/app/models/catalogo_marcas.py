"""Modelo de la tabla catalogo_marcas (Bloque 12 - Módulo Premium).

Catálogo de marcas para el selector al registrar vehículos.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.catalogo_modelos import CatalogoModelo


class CatalogoMarca(Base):
    """Marca de vehículos (ej. Ferrari, Porsche, BMW)."""

    __tablename__ = "catalogo_marcas"
    __table_args__ = (
        Index("idx_catalogo_marcas_nombre", "nombre", unique=True),
        {
            "comment": "Catálogo de marcas para el selector al registrar vehículos",
        },
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    nombre: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)
    pais_origen: Mapped[str | None] = mapped_column(String(40))
    es_lujo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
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

    # 1 marca -> N modelos. Sin delete-orphan: las bajas son lógicas.
    modelos: Mapped[list["CatalogoModelo"]] = relationship(back_populates="marca")

    def __repr__(self) -> str:
        return f"<CatalogoMarca id={self.id} nombre={self.nombre!r} es_lujo={self.es_lujo}>"