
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


class TransbankOperacion(Base):
    __tablename__ = "transbank_operaciones"

    __table_args__ = (
        UniqueConstraint(
            "codigo_comercio",
            "numero_unico",
            name="uq_transbank_comercio_numero_unico",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    documento_tributario_id: Mapped[int | None] = mapped_column(
        ForeignKey("documentos_tributarios.id"),
        nullable=True,
        index=True,
    )

    codigo_comercio: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )

    numero_unico: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    tipo_registro: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="VENTA",
        index=True,
    )

    fecha_operacion: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
    )

    fecha_abono: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        index=True,
    )

    modalidad: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    tipo_tarjeta: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    comercio: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    cuenta_abono: Mapped[str | None] = mapped_column(
    String(150),
    nullable=True,
)

    codigo_autorizacion: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    codigo_autorizacion_anulacion: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    tid: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    terminal: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    numero_boleta: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    monto_bruto: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
    )

    comision: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=0,
    )

    iva_comision: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=0,
    )

    otros_descuentos: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=0,
    )

    monto_neto: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
    )

    estado: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="VIGENTE",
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
