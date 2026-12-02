"""Modelo de la tabla prestamos_cortesia (Bloque 12 - Módulo Premium).

Quién se llevó cada auto de cortesía, con km y daños a la salida y al regreso.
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
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.autos_cortesia import AutoCortesia
    from app.models.clientes import Cliente
    from app.models.ordenes_servicio import OrdenServicio
    from app.models.usuarios import Usuario


class PrestamoCortesia(Base):
    """Préstamo de un auto de cortesía a un cliente."""

    __tablename__ = "prestamos_cortesia"
    __table_args__ = (
        CheckConstraint(
            "km_regreso IS NULL OR km_regreso >= km_salida",
            name="ck_prestamos_km",
        ),
        CheckConstraint(
            "nivel_combustible_salida IS NULL OR nivel_combustible_salida BETWEEN 0 AND 100",
            name="ck_prestamos_combustible",
        ),
        CheckConstraint(
            "nivel_combustible_regreso IS NULL OR nivel_combustible_regreso BETWEEN 0 AND 100",
            name="ck_prestamos_combustible_regreso",
        ),
        Index(
            "uq_prestamo_abierto",
            "auto_cortesia_id",
            unique=True,
            postgresql_where=text("fecha_regreso IS NULL AND activo = TRUE"),
        ),
        Index("idx_prestamos_cliente", "cliente_id"),
        {
            "comment": "Quién se llevó cada auto de cortesía, con km y daños a la salida y al regreso",
        },
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    auto_cortesia_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "autos_cortesia.id",
            name="fk_prestamos_auto",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    cliente_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "clientes.id",
            name="fk_prestamos_cliente",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    orden_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "ordenes_servicio.id",
            name="fk_prestamos_orden",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
    )
    fecha_salida: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    fecha_regreso_estimada: Mapped[datetime | None] = mapped_column(DateTime)
    fecha_regreso: Mapped[datetime | None] = mapped_column(DateTime)
    km_salida: Mapped[int] = mapped_column(Integer, nullable=False)
    km_regreso: Mapped[int | None] = mapped_column(Integer)
    nivel_combustible_salida: Mapped[int | None] = mapped_column(Integer)
    nivel_combustible_regreso: Mapped[int | None] = mapped_column(Integer)
    danos_salida: Mapped[str | None] = mapped_column(Text)
    danos_regreso: Mapped[str | None] = mapped_column(Text)
    entregado_por: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "usuarios.id",
            name="fk_prestamos_entregado",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
    )
    recibido_por: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "usuarios.id",
            name="fk_prestamos_recibido",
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

    # N préstamos -> 1 auto de cortesía
    auto: Mapped["AutoCortesia"] = relationship(back_populates="prestamos")
    # N préstamos -> 1 cliente
    cliente: Mapped["Cliente"] = relationship(back_populates="prestamos_cortesia")
    # N préstamos -> 1 orden (opcional)
    orden: Mapped["OrdenServicio | None"] = relationship(
        back_populates="prestamos_cortesia"
    )
    # N préstamos -> 1 usuario que entregó (opcional)
    usuario_entregado: Mapped["Usuario | None"] = relationship(
        foreign_keys=[entregado_por], back_populates="prestamos_entregados"
    )
    # N préstamos -> 1 usuario que recibió (opcional)
    usuario_recibido: Mapped["Usuario | None"] = relationship(
        foreign_keys=[recibido_por], back_populates="prestamos_recibidos"
    )

    def __repr__(self) -> str:
        return (
            f"<PrestamoCortesia id={self.id} auto_id={self.auto_cortesia_id} "
            f"cliente_id={self.cliente_id} fecha_salida={self.fecha_salida} "
            f"fecha_regreso={self.fecha_regreso}>"
        )