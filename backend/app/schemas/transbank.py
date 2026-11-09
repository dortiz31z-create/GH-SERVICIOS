
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


# ============================================================
# IMPORTACIONES
# ============================================================

class TransbankImportacionRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre_archivo: str
    modalidad: str | None
    periodo_desde: datetime | None
    periodo_hasta: datetime | None

    total_registros: int
    registros_validos: int
    registros_observados: int

    estado: str
    observaciones: str | None
    creado_en: datetime


# ============================================================
# OPERACIONES INDIVIDUALES
# ============================================================

class TransbankOperacionRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    documento_tributario_id: int | None

    codigo_comercio: str
    numero_unico: str | None
    tipo_registro: str

    fecha_operacion: date
    fecha_abono: date | None

    modalidad: str | None
    tipo_tarjeta: str | None
    comercio: str | None

    codigo_autorizacion: str | None
    codigo_autorizacion_anulacion: str | None
    tid: str | None
    terminal: str | None
    numero_boleta: str | None

    monto_bruto: Decimal
    comision: Decimal
    iva_comision: Decimal
    otros_descuentos: Decimal
    monto_neto: Decimal

    estado: str
    observaciones: str | None
    creado_en: datetime


# ============================================================
# LIQUIDACIONES
# ============================================================


class TransbankLiquidacionRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    movimiento_bancario_id: int | None

    fecha_liquidacion: date | None
    fecha_abono: date | None

    codigo_comercio: str | None
    comercio: str | None
    cuenta_abono: str | None
    modalidad: str | None

    clave_agrupacion: str

    monto_bruto: Decimal
    comision: Decimal
    iva_comision: Decimal
    otros_descuentos: Decimal
    monto_neto: Decimal

    estado: str
    observaciones: str | None
    creado_en: datetime


# ============================================================
# DETALLE DE LIQUIDACIONES
# ============================================================

class TransbankLiquidacionDetalleRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    liquidacion_id: int

    operacion_id: int | None
    cargo_servicio_id: int | None

    monto_bruto: Decimal
    monto_comision: Decimal
    monto_iva_comision: Decimal
    monto_ajuste: Decimal

    monto_servicio: Decimal
    iva_servicio: Decimal
    comision_producto: Decimal
    iva_comision_producto: Decimal
    devolucion_comision_producto: Decimal
    iva_devolucion_comision_producto: Decimal

    monto_neto: Decimal

    tipo_registro: str
    observaciones: str | None
    creado_en: datetime


# ============================================================
# PREVISUALIZACION DE IMPORTACIONES TRANSBANK
# ============================================================

class TransbankPrevisualizacionRespuesta(BaseModel):
    nombre_archivo: str
    sha256: str

    archivo_duplicado: bool | None = None
    importacion_existente_id: int | None = None

    total_columnas: int
    total_registros: int

    cantidad_ventas: int
    cantidad_ajustes: int
    cantidad_servicios: int

    total_ventas: Decimal
    total_comisiones: Decimal
    total_iva_comisiones: Decimal
    total_abonos_ventas: Decimal

    total_ajustes: Decimal

    total_cobros_servicios: Decimal
    total_iva_servicios: Decimal

    observaciones: list[str] = Field(default_factory=list)


class TransbankImportacionResultadoRespuesta(BaseModel):
    id: int
    nombre_archivo: str
    sha256: str
    modalidad: str | None

    total_registros: int
    registros_validos: int
    registros_observados: int

    cantidad_ventas: int
    cantidad_ajustes: int
    cantidad_servicios: int

    operaciones_nuevas: int
    operaciones_reutilizadas: int

    cargos_servicio_nuevos: int
    cargos_servicio_reutilizados: int

    estado: str
    observaciones: str | None
    creado_en: datetime
