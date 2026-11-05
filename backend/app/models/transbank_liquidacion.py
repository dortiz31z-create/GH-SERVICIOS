
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class TransbankLiquidacion(Base):
    __tablename__ = "transbank_liquidaciones"

    __table_args__ = (
        UniqueConstraint(
            "clave_agrupacion",
            name="uq_transbank_liquidacion_clave",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    # Asociación bancaria exclusivamente manual.
    movimiento_bancario_id: Mapped[int | None] = mapped_column(
        ForeignKey("movimientos_bancarios.id"),
        nullable=True,
        index=True,
    )

    # Fecha de liquidación confirmada, si se dispone de ella.
    fecha_liquidacion: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        index=True,
    )

    # Fecha de abono informada por Transbank.
    fecha_abono: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        index=True,
    )

    codigo_comercio: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        index=True,
    )

    comercio: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    # Cuenta indicada en el archivo DAT.
    cuenta_abono: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    modalidad: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    # Identificador estable de la agrupación preliminar.
    clave_agrupacion: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
    )

    monto_bruto: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    comision: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    iva_comision: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    otros_descuentos: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    monto_neto: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    estado: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="PENDIENTE",
        index=True,
    )

    observaciones: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )
