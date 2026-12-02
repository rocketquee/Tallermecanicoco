"""Modelo de la tabla danos_vehiculo (Bloque 12 - Módulo Premium).

Daños documentados al recibir el auto (es_previo = TRUE) o detectados en el taller.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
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
    from app.models.fotos_vehiculo import FotoVehiculo
    from app.models.ordenes_servicio import OrdenServicio
    from app.models.usuarios import Usuario


class DanoVehiculo(Base):
    """Daño documentado en un vehículo (preexistente o detectado en taller)."""

    __tablename__ = "danos_vehiculo"
    __table_args__ = (
        Index("idx_danos_orden", "orden_id"),
        {
            "comment": "Daños documentados al recibir el auto (es_previo = TRUE) o detectados en el taller",
        },
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    orden_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "ordenes_servicio.id",
            name="fk_danos_orden",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    zona: Mapped[str] = mapped_column(String(60), nullable=False)
    tipo: Mapped[str] = mapped_column(String(40), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(String(255))
    es_previo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    foto_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "fotos_vehiculo.id",
            name="fk_danos_foto",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
    )
    registrado_por: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "usuarios.id",
            name="fk_danos_usuario",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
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

    # N daños -> 1 orden
    orden: Mapped["OrdenServicio"] = relationship(back_populates="danos")
    # N daños -> 1 foto (opcional)
    foto: Mapped["FotoVehiculo | None"] = relationship(back_populates="danos")
    # N daños -> 1 usuario (opcional)
    usuario: Mapped["Usuario | None"] = relationship(
        back_populates="danos_registrados"
    )

    def __repr__(self) -> str:
        return (
            f"<DanoVehiculo id={self.id} orden_id={self.orden_id} "
            f"zona={self.zona!r} tipo={self.tipo!r} es_previo={self.es_previo}>"
        )