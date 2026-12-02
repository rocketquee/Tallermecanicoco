"""Modelo de la tabla tiempos_trabajo (Bloque 12 - Módulo Premium).

Horas reales trabajadas por mecánico y orden (carga de trabajo y bonos justos).
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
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
    from app.models.mecanicos import Mecanico
    from app.models.ordenes_servicio import OrdenServicio


class TiempoTrabajo(Base):
    """Cronómetro de trabajo: inicio/fin de una tarea por mecánico en una orden."""

    __tablename__ = "tiempos_trabajo"
    __table_args__ = (
        CheckConstraint("fin IS NULL OR fin >= inicio", name="ck_tiempos_fin"),
        Index(
            "uq_tiempo_abierto",
            "mecanico_id",
            unique=True,
            postgresql_where=text("fin IS NULL AND activo = TRUE"),
        ),
        Index("idx_tiempos_orden", "orden_id"),
        {
            "comment": "Horas reales trabajadas por mecánico y orden (carga de trabajo y bonos justos)",
        },
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    orden_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "ordenes_servicio.id",
            name="fk_tiempos_orden",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    mecanico_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "mecanicos.id",
            name="fk_tiempos_mecanico",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    tarea: Mapped[str] = mapped_column(String(150), nullable=False)
    inicio: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    fin: Mapped[datetime | None] = mapped_column(DateTime)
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

    # N tiempos -> 1 orden
    orden: Mapped["OrdenServicio"] = relationship(back_populates="tiempos_trabajo")
    # N tiempos -> 1 mecánico
    mecanico: Mapped["Mecanico"] = relationship(back_populates="tiempos_trabajo")

    def __repr__(self) -> str:
        return (
            f"<TiempoTrabajo id={self.id} orden_id={self.orden_id} "
            f"mecanico_id={self.mecanico_id} tarea={self.tarea!r} "
            f"inicio={self.inicio} fin={self.fin}>"
        )