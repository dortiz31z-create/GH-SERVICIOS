
"""agregar control importacion historica Santander

Revision ID: 75fc0001a446
Revises: e58159dbaa2d
Create Date: 2026-11-30
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "75fc0001a446"
down_revision: Union[str, Sequence[str], None] = "e58159dbaa2d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "identidades_movimientos_bancarios",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("cuenta_bancaria_gh_id", sa.Integer(), nullable=False),
        sa.Column("movimiento_bancario_id", sa.Integer(), nullable=False),
        sa.Column("huella_registro", sa.String(length=64), nullable=False),
        sa.Column("numero_ocurrencia", sa.Integer(), nullable=False),
        sa.Column("creado_en", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "numero_ocurrencia >= 1",
            name="ck_identidad_movimiento_numero_ocurrencia_positivo",
        ),
        sa.ForeignKeyConstraint(
            ["cuenta_bancaria_gh_id"],
            ["cuentas_bancarias_gh.id"],
        ),
        sa.ForeignKeyConstraint(
            ["movimiento_bancario_id"],
            ["movimientos_bancarios.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "cuenta_bancaria_gh_id",
            "huella_registro",
            "numero_ocurrencia",
            name="uq_movimiento_bancario_cuenta_huella_ocurrencia",
        ),
        sa.UniqueConstraint(
            "movimiento_bancario_id",
            name="uq_identidad_movimiento_bancario",
        ),
    )

    op.create_index(
        "ix_identidades_movimientos_bancarios_cuenta_bancaria_gh_id",
        "identidades_movimientos_bancarios",
        ["cuenta_bancaria_gh_id"],
        unique=False,
    )

    op.create_index(
        "ix_identidades_movimientos_bancarios_huella_registro",
        "identidades_movimientos_bancarios",
        ["huella_registro"],
        unique=False,
    )

    op.add_column(
        "importaciones_bancarias",
        sa.Column("sha256_archivo", sa.String(length=64), nullable=True),
    )

    op.create_unique_constraint(
        "uq_importacion_bancaria_cuenta_sha256",
        "importaciones_bancarias",
        ["cuenta_bancaria_gh_id", "sha256_archivo"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_importacion_bancaria_cuenta_sha256",
        "importaciones_bancarias",
        type_="unique",
    )

    op.drop_column(
        "importaciones_bancarias",
        "sha256_archivo",
    )

    op.drop_index(
        "ix_identidades_movimientos_bancarios_huella_registro",
        table_name="identidades_movimientos_bancarios",
    )

    op.drop_index(
        "ix_identidades_movimientos_bancarios_cuenta_bancaria_gh_id",
        table_name="identidades_movimientos_bancarios",
    )

    op.drop_table("identidades_movimientos_bancarios")
