"""Modelo de la tabla inspeccion_puntos (Bloque 12 - Módulo Premium).

Resultado de cada punto: Bueno / Atención / Urgente / No aplica.

La referencia a la plantilla se hace vía la inspección padre (inspeccion.tipo)
y coincidencia de (categoria, punto). No hay FK directo en la BD.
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
    from app.models.inspecciones import Inspeccion


class InspeccionPunto(Base):
    """Resultado de un punto de inspección para una inspección concreta."""

    __tablename__ = "inspeccion_puntos"
    __table_args__ = (
        Index("idx_inspeccion_puntos_estado", "estado"),
        Index("uq_inspeccion_puntos", "inspeccion_id", "categoria", "punto", unique=True),
        {
            "comment": "Resultado de cada punto: Bueno / Atención / Urgente / No aplica",
        },
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    inspeccion_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "inspecciones.id",
            name="fk_inspeccion_puntos_inspeccion",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    categoria: Mapped[str] = mapped_column(String(50), nullable=False)
    punto: Mapped[str] = mapped_column(String(100), nullable=False)
    estado: Mapped[str] = mapped_column(
        Enum(
            "Bueno",
            "Atencion",
            "Urgente",
            "No_aplica",
            name="estado_punto_inspeccion",
        ),
        nullable=False,
    )
    nota: Mapped[str | None] = mapped_column(String(255))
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

    # N puntos -> 1 inspección
    inspeccion: Mapped["Inspeccion"] = relationship(back_populates="puntos")

    def __repr__(self) -> str:
        return (
            f"<InspeccionPunto id={self.id} inspeccion_id={self.inspeccion_id} "
            f"{self.categoria}/{self.punto}={self.estado!r}>"
        )