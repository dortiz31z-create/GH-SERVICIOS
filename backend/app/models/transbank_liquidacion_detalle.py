from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    Numeric,
    DateTime,
    ForeignKey,
    Text,
)
from app.models.base import Base


class TransbankLiquidacionDetalle(Base):
    __tablename__ = "transbank_liquidacion_detalles"

    id = Column(Integer, primary_key=True, index=True)

    liquidacion_id = Column(
        Integer,
        ForeignKey("transbank_liquidaciones.id"),
        nullable=False,
        index=True
    )

    operacion_id = Column(
        Integer,
        ForeignKey("transbank_operaciones.id"),
        nullable=False,
        index=True
    )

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

    observaciones = Column(Text, nullable=True)

    creado_en = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )