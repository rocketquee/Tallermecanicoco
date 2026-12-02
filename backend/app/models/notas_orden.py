"""Modelo de la tabla notas_orden (Bloque 12 - Módulo Premium).

Comunicación interna (mecánico / recepción / admin) con visibilidad Taller / Administración.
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
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.ordenes_servicio import OrdenServicio
    from app.models.usuarios import Usuario


class NotaOrden(Base):
    """Nota interna de una orden (comunicación entre mecánico, recepción y admin)."""

    __tablename__ = "notas_orden"
    __table_args__ = (
        Index("idx_notas_orden", "orden_id"),
        {
            "comment": "Comunicación interna (mecánico / recepción / admin) con visibilidad Taller / Administración",
        },
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    orden_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "ordenes_servicio.id",
            name="fk_notas_orden",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    usuario_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "usuarios.id",
            name="fk_notas_usuario",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    visibilidad: Mapped[str] = mapped_column(
        Enum("Taller", "Administracion", name="visibilidad_nota"),
        nullable=False,
        server_default=text("'Taller'"),
    )
    texto: Mapped[str] = mapped_column(Text, nullable=False)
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

    # N notas -> 1 orden
    orden: Mapped["OrdenServicio"] = relationship(back_populates="notas")
    # N notas -> 1 usuario
    usuario: Mapped["Usuario"] = relationship(back_populates="notas_orden")

    def __repr__(self) -> str:
        return (
            f"<NotaOrden id={self.id} orden_id={self.orden_id} "
            f"usuario_id={self.usuario_id} visibilidad={self.visibilidad!r}>"
        )