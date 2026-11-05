
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class TransbankImportacionOperacion(Base):
    __tablename__ = "transbank_importacion_operaciones"

    __table_args__ = (
        UniqueConstraint(
            "importacion_id",
            "operacion_id",
            name="uq_transbank_importacion_operacion",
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

    operacion_id: Mapped[int] = mapped_column(
        ForeignKey("transbank_operaciones.id"),
        nullable=False,
        index=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )
