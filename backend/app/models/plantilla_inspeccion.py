"""Modelo de la tabla plantilla_inspeccion (Bloque 12 - Módulo Premium).

Lista de puntos que la tableta muestra al mecánico / recepción; editable sin tocar código.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.inspeccion_puntos import InspeccionPunto


class PlantillaInspeccion(Base):
    """Punto de la plantilla de inspección (recepción o multipunto)."""

    __tablename__ = "plantilla_inspeccion"
    __table_args__ = (
        Index("uq_plantilla_inspeccion", "tipo", "categoria", "punto", unique=True),
        {
            "comment": "Lista de puntos que la tableta muestra al mecánico / recepción; editable sin tocar código",
        },
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    tipo: Mapped[str] = mapped_column(
        Enum("Recepcion", "Multipunto", name="tipo_inspeccion"),
        nullable=False,
    )
    categoria: Mapped[str] = mapped_column(String(50), nullable=False)
    punto: Mapped[str] = mapped_column(String(100), nullable=False)
    orden_visual: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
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

    # No hay relación directa en la BD; la vinculación es por (tipo, categoria, punto)
    # contra inspeccion.tipo e inspeccion_puntos.(categoria, punto).

    def __repr__(self) -> str:
        return (
            f"<PlantillaInspeccion id={self.id} tipo={self.tipo!r} "
            f"categoria={self.categoria!r} punto={self.punto!r}>"
        )