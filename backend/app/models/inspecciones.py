"""Modelo de la tabla inspecciones (Bloque 12 - Módulo Premium).

Una inspección de recepción y una multipunto por orden.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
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
    from app.models.inspeccion_puntos import InspeccionPunto
    from app.models.ordenes_servicio import OrdenServicio
    from app.models.usuarios import Usuario


class Inspeccion(Base):
    """Inspección de recepción o multipunto de un vehículo en una orden."""

    __tablename__ = "inspecciones"
    __table_args__ = (
        CheckConstraint(
            "nivel_combustible IS NULL OR nivel_combustible BETWEEN 0 AND 100",
            name="ck_inspecciones_combustible",
        ),
        Index("idx_inspecciones_orden", "orden_id"),
        Index("uq_inspecciones_orden_tipo", "orden_id", "tipo", unique=True),
        {
            "comment": "Una inspección de recepción y una multipunto por orden",
        },
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    orden_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "ordenes_servicio.id",
            name="fk_inspecciones_orden",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    tipo: Mapped[str] = mapped_column(
        Enum("Recepcion", "Multipunto", name="tipo_inspeccion"),
        nullable=False,
    )
    kilometraje: Mapped[int | None] = mapped_column(Integer)
    nivel_combustible: Mapped[int | None] = mapped_column(Integer)
    testigos_tablero: Mapped[str | None] = mapped_column(Text)
    objetos_personales: Mapped[str | None] = mapped_column(Text)
    observaciones: Mapped[str | None] = mapped_column(Text)
    firma_cliente: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    realizada_por: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "usuarios.id",
            name="fk_inspecciones_usuario",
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

    # N inspecciones -> 1 orden
    orden: Mapped["OrdenServicio"] = relationship(back_populates="inspecciones")
    # N inspecciones -> 1 usuario (opcional)
    usuario: Mapped["Usuario | None"] = relationship(
        back_populates="inspecciones_realizadas"
    )
    # 1 inspección -> N puntos. Sin delete-orphan: el proyecto prohíbe
    # borrados físicos; la baja se realiza con activo = FALSE.
    puntos: Mapped[list["InspeccionPunto"]] = relationship(
        back_populates="inspeccion"
    )

    def __repr__(self) -> str:
        return (
            f"<Inspeccion id={self.id} orden_id={self.orden_id} "
            f"tipo={self.tipo!r} realizada_por={self.realizada_por}>"
        )