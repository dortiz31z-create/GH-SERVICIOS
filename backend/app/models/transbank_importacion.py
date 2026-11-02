
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class TransbankImportacion(Base):
    __tablename__ = "transbank_importaciones"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    nombre_archivo: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    modalidad: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    periodo_desde: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    periodo_hasta: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    total_registros: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    registros_validos: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    registros_observados: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    estado: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="PENDIENTE",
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
