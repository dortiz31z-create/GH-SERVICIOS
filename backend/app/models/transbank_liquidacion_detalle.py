
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class TransbankLiquidacionDetalle(Base):
    __tablename__ = "transbank_liquidacion_detalles"

    __table_args__ = (
        UniqueConstraint(
            "liquidacion_id",
            "operacion_id",
            name="uq_transbank_liquidacion_operacion",
        ),
        UniqueConstraint(
            "liquidacion_id",
            "cargo_servicio_id",
            name="uq_transbank_liquidacion_cargo",
        ),
        CheckConstraint(
            """
            (
                operacion_id IS NOT NULL
                AND cargo_servicio_id IS NULL
            )
            OR
            (
                operacion_id IS NULL
                AND cargo_servicio_id IS NOT NULL
            )
            """,
            name="ck_transbank_detalle_un_solo_origen",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    liquidacion_id: Mapped[int] = mapped_column(
        ForeignKey("transbank_liquidaciones.id"),
        nullable=False,
        index=True,
    )

    # Origen del detalle: operación o cargo de servicio.
    operacion_id: Mapped[int | None] = mapped_column(
        ForeignKey("transbank_operaciones.id"),
        nullable=True,
        index=True,
    )

    cargo_servicio_id: Mapped[int | None] = mapped_column(
        ForeignKey("transbank_cargos_servicio.id"),
        nullable=True,
        index=True,
    )

    # Importes correspondientes a ventas y ajustes.
    monto_bruto: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    monto_comision: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    monto_iva_comision: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    monto_ajuste: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    # Importes correspondientes a cargos y servicios.
    monto_servicio: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    iva_servicio: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    comision_producto: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    iva_comision_producto: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    devolucion_comision_producto: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    iva_devolucion_comision_producto: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    monto_neto: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=Decimal("0"),
    )

    tipo_registro: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="VENTA",
        index=True,
    )

    observaciones: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )
