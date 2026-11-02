from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    DateTime,
    Numeric,
    Text,
    ForeignKey,
)
from sqlalchemy.orm import relationship

from app.models.base import Base


class TransbankLiquidacion(Base):
    __tablename__ = "transbank_liquidaciones"

    id = Column(Integer, primary_key=True, index=True)

    importacion_id = Column(
        Integer,
        ForeignKey("transbank_importaciones.id"),
        nullable=False,
        index=True
    )

    movimiento_bancario_id = Column(
        Integer,
        ForeignKey("movimientos_bancarios.id"),
        nullable=True,
        index=True
    )

    fecha_liquidacion = Column(Date, nullable=False, index=True)

    fecha_abono = Column(Date, nullable=True, index=True)

    comercio = Column(String(150), nullable=True)

    modalidad = Column(String(30), nullable=True)

    monto_bruto = Column(Numeric(15, 2), nullable=False)

    comision = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    iva_comision = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    otros_descuentos = Column(
        Numeric(15, 2),
        nullable=False,
        default=0
    )

    monto_neto = Column(Numeric(15, 2), nullable=False)

    estado = Column(
        String(30),
        nullable=False,
        default="PENDIENTE",
        index=True
    )

    observaciones = Column(Text, nullable=True)

    creado_en = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )