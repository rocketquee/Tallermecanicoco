"""Modelo de la tabla recordatorios_mantenimiento (Bloque 12 - Módulo Premium).

Recordatorios de mantenimiento por vehículo (por fecha y/o kilometraje).
"""

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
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
    from app.models.servicios import Servicio
    from app.models.vehiculos import Vehiculo


class RecordatorioMantenimiento(Base):
    """Recordatorio de mantenimiento programado para un vehículo."""

    __tablename__ = "recordatorios_mantenimiento"
    __table_args__ = (
        CheckConstraint(
            "fecha_objetivo IS NOT NULL OR km_objetivo IS NOT NULL",
            name="ck_recordatorio_objetivo",
        ),
        Index("idx_recordatorios_fecha", "fecha_objetivo"),
        {
            "comment": "Recordatorios de mantenimiento por vehículo (por fecha y/o kilometraje)",
        },
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    vehiculo_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "vehiculos.id",
            name="fk_recordatorios_vehiculo",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    servicio_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "servicios.id",
            name="fk_recordatorios_servicio",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
    )
    descripcion: Mapped[str] = mapped_column(String(200), nullable=False)
    fecha_objetivo: Mapped[date | None] = mapped_column(Date)
    km_objetivo: Mapped[int | None] = mapped_column(Integer)
    cumplido: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    fecha_cumplido: Mapped[datetime | None] = mapped_column(DateTime)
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

    # N recordatorios -> 1 vehículo
    vehiculo: Mapped["Vehiculo"] = relationship(back_populates="recordatorios")
    # N recordatorios -> 1 servicio (opcional)
    servicio: Mapped["Servicio | None"] = relationship(back_populates="recordatorios")

    def __repr__(self) -> str:
        return (
            f"<RecordatorioMantenimiento id={self.id} vehiculo_id={self.vehiculo_id} "
            f"descripcion={self.descripcion!r} fecha_objetivo={self.fecha_objetivo} "
            f"km_objetivo={self.km_objetivo} cumplido={self.cumplido}>"
        )