"""Identificadores JWT revocados antes de su expiración (PEN-20)."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class TokenRevocado(Base):
    __tablename__ = "tokens_revocados"
    __table_args__ = (
        Index("idx_tokens_revocados_usuario", "usuario_id"),
        Index("idx_tokens_revocados_expira", "expires_at"),
        {"comment": "Identificadores JWT revocados antes de su expiración"},
    )

    jti: Mapped[str] = mapped_column(String(36), primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", name="fk_tokens_revocados_usuario", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    motivo: Mapped[str | None] = mapped_column(Text)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
