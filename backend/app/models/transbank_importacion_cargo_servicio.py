
from datetime import datetime
from typing import Any

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class TransbankImportacionCargoServicio(Base):
    __tablename__ = "transbank_importacion_cargos_servicio"

    __table_args__ = (
        UniqueConstraint(
            "importacion_id",
            "numero_fila",
            name="uq_transbank_importacion_cargo_fila",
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

    cargo_servicio_id: Mapped[int] = mapped_column(
        ForeignKey("transbank_cargos_servicio.id"),
        nullable=False,
        index=True,
    )

    numero_fila: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    huella_registro: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
    )

    # Copia de los datos originales de la fila DAT
    datos_originales: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )
