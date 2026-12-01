from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class GrupoCliente(Base):
    __tablename__ = "grupo_cliente"

    __table_args__ = (
        UniqueConstraint(
            "grupo_id",
            "cliente_id",
            name="uq_grupo_cliente",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    grupo_id: Mapped[int] = mapped_column(
        ForeignKey("grupos_empresariales.id"),
        nullable=False,
        index=True,
    )

    cliente_id: Mapped[int] = mapped_column(
        ForeignKey("clientes.id"),
        nullable=False,
        index=True,
    )

    tipo_relacion: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="relacionada",
    )

    activo: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    creado_en: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )
