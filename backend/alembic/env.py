from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context
from app.core.config import settings
from app.models.base import Base
from app.models.usuario import Usuario
from app.models.cliente import Cliente
from app.models.pagador import Pagador
from app.models.banco import Banco
from app.models.importacion_sii import ImportacionSII
from app.models.documento_tributario import DocumentoTributario
from app.models.cuenta_bancaria_gh import CuentaBancariaGH
from app.models.importacion_bancaria import ImportacionBancaria
from app.models.movimiento_bancario import MovimientoBancario
from app.models.identidad_movimiento_bancario import IdentidadMovimientoBancario
from app.models.pago import Pago
from app.models.aplicacion_pago import AplicacionPago
from app.models.conciliacion import Conciliacion
from app.models.tipo_cliente import TipoCliente
from app.models.credito_cliente import CreditoCliente
from app.models.historial_credito import HistorialCredito
from app.models.evaluacion_credito import EvaluacionCredito
from app.models.documento_credito import DocumentoCredito
from app.models.revision_conciliacion import RevisionConciliacion
from app.models.detalle_revision_conciliacion import DetalleRevisionConciliacion
from app.models.grupo_empresarial import GrupoEmpresarial
from app.models.grupo_cliente import GrupoCliente
from app.models.transbank_importacion import TransbankImportacion
from app.models.transbank_operacion import TransbankOperacion
from app.models.transbank_liquidacion import TransbankLiquidacion
from app.models.transbank_liquidacion_detalle import TransbankLiquidacionDetalle
from app.models.transbank_importacion_operacion import TransbankImportacionOperacion
from app.models.transbank_cargo_servicio import TransbankCargoServicio
from app.models.transbank_importacion_cargo_servicio import TransbankImportacionCargoServicio
from app.models.transbank_importacion_liquidacion import TransbankImportacionLiquidacion

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url)
# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
