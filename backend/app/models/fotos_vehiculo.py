"""Modelo de la tabla fotos_vehiculo (VEH-03, VEH-08 + Bloque 12 metadatos).

Refleja exactamente el DDL de sql/04_ordenes.sql + sql/12_modulo_premium.sql (columnas nuevas).

Las imagenes NO se guardan en la base: aqui solo vive la ruta o URL
(``url_foto``) y los metadatos. Los archivos van al filesystem local en
desarrollo (``UPLOAD_DIR``) y a un S3-compatible en produccion.

Limites de aplicacion, no de esquema: 30 fotos por auto y 10 MB por archivo.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CHAR,
    CheckConstraint,
    DateTime,
    Enum,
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
    from app.models.danos_vehiculo import DanoVehiculo
    from app.models.ordenes_servicio import OrdenServicio
    from app.models.usuarios import Usuario


class FotoVehiculo(Base):
    """Foto del estado del vehículo (ingreso, proceso o entrega) con metadatos completos."""

    __tablename__ = "fotos_vehiculo"
    __table_args__ = (
        CheckConstraint(
            "tamano_bytes IS NULL OR tamano_bytes BETWEEN 1 AND 10485760",
            name="ck_fotos_tamano",
        ),
        Index("idx_fotos_orden", "orden_id"),
        Index("idx_fotos_etapa", "etapa"),
        Index(
            "uq_fotos_whatsapp_msg",
            "whatsapp_message_id",
            unique=True,
            postgresql_where=text("whatsapp_message_id IS NOT NULL"),
        ),
        {
            "comment": "Fotos del estado del vehículo por orden, almacenadas fuera de la BD (VEH-03, VEH-08)",
        },
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    orden_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey(
            "ordenes_servicio.id",
            name="fk_fotos_orden",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
        nullable=False,
    )
    url_foto: Mapped[str] = mapped_column(String(500), nullable=False)
    etapa: Mapped[str] = mapped_column(
        Enum("Ingreso", "Proceso", "Entrega", name="etapa_foto"),
        nullable=False,
    )
    firma_conformidad: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )

    # --- Metadatos extendidos (Bloque 12, todas opcionales salvo origen) ---
    descripcion: Mapped[str | None] = mapped_column(String(255))
    zona: Mapped[str | None] = mapped_column(String(60))
    origen: Mapped[str] = mapped_column(
        Enum("App", "Camara_Celular", "WhatsApp", name="origen_foto"),
        nullable=False,
        server_default=text("'App'"),
    )
    subida_por: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey(
            "usuarios.id",
            name="fk_fotos_subida_por",
            ondelete="RESTRICT",
            onupdate="CASCADE",
        ),
    )
    mime_type: Mapped[str | None] = mapped_column(String(50))
    tamano_bytes: Mapped[int | None] = mapped_column(Integer)
    sha256: Mapped[str | None] = mapped_column(CHAR(64))
    whatsapp_message_id: Mapped[str | None] = mapped_column(String(120))
    tomada_en: Mapped[datetime | None] = mapped_column(DateTime)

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

    orden: Mapped["OrdenServicio"] = relationship(back_populates="fotos")
    # N fotos -> 1 usuario que subió (opcional)
    usuario_subida: Mapped["Usuario | None"] = relationship(
        back_populates="fotos_subidas"
    )
    # 1 foto -> N daños que la referencian
    danos: Mapped[list["DanoVehiculo"]] = relationship(back_populates="foto")

    def __repr__(self) -> str:
        return (
            f"<FotoVehiculo id={self.id} etapa={self.etapa!r} "
            f"orden_id={self.orden_id} origen={self.origen!r} "
            f"firma={self.firma_conformidad}>"
        )
