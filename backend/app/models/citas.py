"""Modelo de la tabla citas (Bloque 12 - Módulo Premium).

Agenda de recepción: cuándo llegará cada auto. orden_id se llena al convertir la cita en orden.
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
    from app.models.clientes import Cliente
    from app.models.mecanicos import Mecanico
    from app.models.ordenes_servicio import OrdenServicio
    from app.models.servicios import Servicio
    from app.models.usuarios import Usuario
    from app.models.vehiculos import Vehiculo


class Cita(Base):
    """Cita de recepción (agenda)."""

    __tablename__ = "citas"
    __table_args__ = (
        CheckConstraint("duracion_min > 0", name="ck_citas_duracion"),
        Index("idx_citas_fecha", "fecha_hora"),
        Index("idx_citas_cliente", "cliente_id"),
        Index("idx_citas_vehiculo", "vehiculo_id"),
        Index("idx_citas_estado", "estado"),
        {
            "comment": "Agenda de recepción: cuándo llegará cada auto. orden_id se llena al convertir la cita en orden",
        },
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    cliente_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "clientes.id",
            name="fk_citas_cliente",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    vehiculo_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "vehiculos.id",
            name="fk_citas_vehiculo",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    duracion_min: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("60")
    )
    motivo: Mapped[str | None] = mapped_column(String(255))
    servicio_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "servicios.id",
            name="fk_citas_servicio",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
    )
    mecanico_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "mecanicos.id",
            name="fk_citas_mecanico",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
    )
    estado: Mapped[str] = mapped_column(
        Enum(
            "Agendada",
            "Confirmada",
            "Cumplida",
            "No_asistio",
            "Cancelada",
            name="estado_cita",
        ),
        nullable=False,
        server_default=text("'Agendada'"),
    )
    recogida_domicilio: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    direccion_recogida: Mapped[str | None] = mapped_column(String(255))
    requiere_auto_cortesia: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    notas: Mapped[str | None] = mapped_column(Text)
    creada_por: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "usuarios.id",
            name="fk_citas_creada_por",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
    )
    orden_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "ordenes_servicio.id",
            name="fk_citas_orden",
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

    # N citas -> 1 cliente
    cliente: Mapped["Cliente"] = relationship(back_populates="citas")
    # N citas -> 1 vehículo
    vehiculo: Mapped["Vehiculo"] = relationship(back_populates="citas")
    # N citas -> 1 servicio (opcional)
    servicio: Mapped["Servicio | None"] = relationship(back_populates="citas")
    # N citas -> 1 mecánico (opcional)
    mecanico: Mapped["Mecanico | None"] = relationship(back_populates="citas")
    # N citas -> 1 usuario creador (opcional)
    creador: Mapped["Usuario | None"] = relationship(back_populates="citas_creadas")
    # 1 cita -> 1 orden (opcional, cuando se convierte)
    orden: Mapped["OrdenServicio | None"] = relationship(back_populates="citas")

    def __repr__(self) -> str:
        return (
            f"<Cita id={self.id} fecha_hora={self.fecha_hora} "
            f"estado={self.estado!r} cliente_id={self.cliente_id}>"
        )