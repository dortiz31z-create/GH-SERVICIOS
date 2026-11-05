
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class TransbankImportacionLiquidacion(Base):
    __tablename__ = "transbank_importacion_liquidaciones"

    __table_args__ = (
        UniqueConstraint(
            "importacion_id",
            "liquidacion_id",
            name="uq_transbank_importacion_liquidacion",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    importacion_id: Mapped[int] = mapped_column(
        ForeignKey("transbank_importaciones.id"),
        nullable=False,
        index=True,
    )

    liquidacion_id: Mapped[int] = mapped_column(
        ForeignKey("transbank_liquidaciones.id"),
        nullable=False,
        index=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )
