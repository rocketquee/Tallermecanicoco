"""Modelo de la tabla vehiculos (VEH-01 a VEH-08 + Bloque 12 ficha técnica).

Refleja exactamente el DDL de sql/02_vehiculos.sql + sql/12_modulo_premium.sql (columnas nuevas).
"""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    # Solo para el chequeo de tipos: importar aqui evita el ciclo
    # clientes.py <-> vehiculos.py en tiempo de ejecucion.
    from app.models.catalogo_modelos import CatalogoModelo
    from app.models.citas import Cita
    from app.models.clientes import Cliente
    from app.models.ordenes_servicio import OrdenServicio
    from app.models.polizas_seguro import PolizaSeguro
    from app.models.recordatorios_mantenimiento import RecordatorioMantenimiento


class Vehiculo(Base):
    """Vehículo de un cliente; guarda placas, VIN, valor y ficha técnica completa."""

    __tablename__ = "vehiculos"
    __table_args__ = (
        Index("idx_vehiculos_cliente", "cliente_id"),
        Index("idx_vehiculos_placas", "placas"),
        Index("idx_vehiculos_vin", "vin"),
        Index("idx_vehiculos_modelo", "modelo_id"),
        {
            "comment": "Vehículos registrados de clientes (VEH-01 a VEH-08 + ficha técnica premium)",
        },
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    cliente_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "clientes.id",
            name="fk_vehiculos_cliente",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    # Referencia opcional al catálogo de modelos (Bloque 12)
    modelo_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "catalogo_modelos.id",
            name="fk_vehiculos_modelo",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
    )
    placas: Mapped[str] = mapped_column(String(20), nullable=False)
    vin: Mapped[str | None] = mapped_column(String(50))
    marca: Mapped[str] = mapped_column(String(50), nullable=False)
    modelo: Mapped[str] = mapped_column(String(50), nullable=False)
    version: Mapped[str | None] = mapped_column(String(80))
    anio: Mapped[int] = mapped_column(Integer, nullable=False)
    color: Mapped[str | None] = mapped_column(String(30))
    kilometraje_entrada: Mapped[int | None] = mapped_column(Integer)
    valor_aproximado: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))

    # --- Ficha técnica (Bloque 12, todas opcionales) ---
    tipo_carroceria: Mapped[str | None] = mapped_column(
        Enum(
            "Sedan",
            "Coupe",
            "Convertible",
            "SUV",
            "Hatchback",
            "Deportivo",
            "Hipercar",
            "Pickup",
            "Otro",
            name="tipo_carroceria",
        )
    )
    combustible: Mapped[str | None] = mapped_column(
        Enum(
            "Gasolina",
            "Diesel",
            "Hibrido",
            "Hibrido_Enchufable",
            "Electrico",
            name="tipo_combustible",
        )
    )
    transmision: Mapped[str | None] = mapped_column(
        Enum(
            "Automatica",
            "Manual",
            "Doble_Embrague",
            "CVT",
            name="tipo_transmision",
        )
    )
    traccion: Mapped[str | None] = mapped_column(
        Enum(
            "Delantera",
            "Trasera",
            "Integral",
            name="tipo_traccion",
        )
    )
    motor: Mapped[str | None] = mapped_column(String(80))
    cilindros: Mapped[int | None] = mapped_column(SmallInteger)
    potencia_hp: Mapped[int | None] = mapped_column(Integer)
    numero_motor: Mapped[str | None] = mapped_column(String(50))
    color_interior: Mapped[str | None] = mapped_column(String(40))
    numero_puertas: Mapped[int | None] = mapped_column(SmallInteger)
    ultimo_servicio_km: Mapped[int | None] = mapped_column(Integer)
    notas_tecnicas: Mapped[str | None] = mapped_column(Text)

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

    # N vehículos -> 1 cliente
    cliente: Mapped["Cliente"] = relationship(back_populates="vehiculos")

    # Referencia opcional al catálogo de modelos (relación, no confundir con columna 'modelo')
    modelo_catalogo: Mapped["CatalogoModelo | None"] = relationship(back_populates="vehiculos")

    # 1 vehículo -> N pólizas (historial por año).
    # La alerta de 30 días (VEH-05) buscará la de vigencia_fin más reciente.
    polizas: Mapped[list["PolizaSeguro"]] = relationship(back_populates="vehiculo")
    ordenes: Mapped[list["OrdenServicio"]] = relationship(back_populates="vehiculo")
    citas: Mapped[list["Cita"]] = relationship(back_populates="vehiculo")
    recordatorios: Mapped[list["RecordatorioMantenimiento"]] = relationship(
        back_populates="vehiculo"
    )

    def __repr__(self) -> str:
        return (
            f"<Vehiculo id={self.id} placas={self.placas!r} "
            f"{self.marca} {self.modelo} {self.anio} cliente_id={self.cliente_id}>"
        )
