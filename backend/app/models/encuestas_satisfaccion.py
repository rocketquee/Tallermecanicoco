"""Modelo de la tabla encuestas_satisfaccion (Bloque 12 - Módulo Premium).

Encuesta de satisfacción por orden (1 a 5 estrellas + comentario).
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
    SmallInteger,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.ordenes_servicio import OrdenServicio


class EncuestaSatisfaccion(Base):
    """Encuesta de satisfacción del cliente tras la entrega de la orden."""

    __tablename__ = "encuestas_satisfaccion"
    __table_args__ = (
        CheckConstraint(
            "calificacion BETWEEN 1 AND 5", name="ck_encuesta_calificacion"
        ),
        Index("uq_encuesta_orden", "orden_id", unique=True),
        {
            "comment": "Encuesta de satisfacción por orden (1 a 5 estrellas + comentario)",
        },
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    orden_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "ordenes_servicio.id",
            name="fk_encuesta_orden",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    calificacion: Mapped[int] = mapped_column(
        SmallInteger, nullable=False
    )
    comentario: Mapped[str | None] = mapped_column(Text)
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

    # 1 encuesta -> 1 orden
    orden: Mapped["OrdenServicio"] = relationship(back_populates="encuesta")

    def __repr__(self) -> str:
        return (
            f"<EncuestaSatisfaccion id={self.id} orden_id={self.orden_id} "
            f"calificacion={self.calificacion}>"
        )