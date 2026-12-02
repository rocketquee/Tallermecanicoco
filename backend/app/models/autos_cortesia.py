"""Modelo de la tabla autos_cortesia (Bloque 12 - Módulo Premium).

Flota de autos de cortesía del taller (activo del taller, no de clientes).
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.prestamos_cortesia import PrestamoCortesia


class AutoCortesia(Base):
    """Auto de cortesía propiedad del taller."""

    __tablename__ = "autos_cortesia"
    __table_args__ = (
        Index("uq_autos_cortesia_placas", "placas", unique=True),
        {
            "comment": "Flota de autos de cortesía del taller (activo del taller, no de clientes)",
        },
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    placas: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    marca: Mapped[str] = mapped_column(String(50), nullable=False)
    modelo: Mapped[str] = mapped_column(String(50), nullable=False)
    anio: Mapped[int | None] = mapped_column(Integer)
    color: Mapped[str | None] = mapped_column(String(30))
    kilometraje_actual: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    disponible: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    notas: Mapped[str | None] = mapped_column(Text)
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

    # 1 auto -> N préstamos. Sin delete-orphan: las bajas son lógicas.
    prestamos: Mapped[list["PrestamoCortesia"]] = relationship(back_populates="auto")

    def __repr__(self) -> str:
        return (
            f"<AutoCortesia id={self.id} placas={self.placas!r} "
            f"{self.marca} {self.modelo} disponible={self.disponible}>"
        )