"""Esquema inicial consolidado de los bloques SQL 01 a 18.

La base existente ya contiene estas estructuras. Esta revisión es intencionalmente
vacía para marcar el punto de partida sin recrear tablas, vistas ni políticas.
"""

from collections.abc import Sequence

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
