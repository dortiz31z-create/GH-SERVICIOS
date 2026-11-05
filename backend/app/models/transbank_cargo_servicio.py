
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Date,
    DateTime,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class TransbankCargoServicio(Base):
    __tablename__ = "transbank_cargos_servicio"

    __table_args__ = (
        UniqueConstraint(
            "huella_registro",
            "numero_ocurrencia",
            name="uq_transbank_cargo_huella_ocurrencia",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    # Identificación del comercio
    codigo_comercio: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )

    comercio: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    cuenta_abono: Mapped[str | None] = mapped_column(
    String(150),
    nullable=True,
)

    # Identificación del registro
    huella_registro: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
    )

    # Permite distinguir cargos legítimos con datos idénticos
    numero_ocurrencia: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )

    tipo_cargo: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="SERVICIO",
        index=True,
    )

    # Fechas y periodo
    fecha_movimiento: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        index=True,
    )

    fecha_abono: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        index=True,
    )

    periodo_cobro: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
        index=True,
    )

    # Descripción del cargo
    descripcion: Mapped[str | None] = mapped_column(
        String(250),
        nullable=True,
    )

    motivo: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    # Importes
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

    observaciones: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )
