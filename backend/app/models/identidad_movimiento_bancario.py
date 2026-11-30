
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class IdentidadMovimientoBancario(Base):
    __tablename__ = "identidades_movimientos_bancarios"

    __table_args__ = (
        UniqueConstraint(
            "cuenta_bancaria_gh_id",
            "huella_registro",
            "numero_ocurrencia",
            name="uq_movimiento_bancario_cuenta_huella_ocurrencia",
        ),
        UniqueConstraint(
            "movimiento_bancario_id",
            name="uq_identidad_movimiento_bancario",
        ),
        CheckConstraint(
            "numero_ocurrencia >= 1",
            name="ck_identidad_movimiento_numero_ocurrencia_positivo",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    cuenta_bancaria_gh_id: Mapped[int] = mapped_column(
        ForeignKey("cuentas_bancarias_gh.id"),
        nullable=False,
        index=True,
    )

    movimiento_bancario_id: Mapped[int] = mapped_column(
        ForeignKey("movimientos_bancarios.id"),
        nullable=False,
    )

    huella_registro: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
    )

    numero_ocurrencia: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )
