
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


# ============================================================
# OBSERVACIONES DE LECTURA
# ============================================================

class SantanderObservacionRespuesta(BaseModel):
    numero_fila: int
    motivo: str


# ============================================================
# MOVIMIENTOS DE PREVISUALIZACION
# ============================================================

class SantanderMovimientoPrevisualizacionRespuesta(BaseModel):
    numero_fila: int

    fecha_movimiento: date
    descripcion_original: str
    numero_documento: str | None
    sucursal: str | None

    tipo_movimiento: str
    cargo_abono: str
    monto: Decimal

    numero_ocurrencia_archivo: int
    numero_ocurrencia_cuenta: int

    estado: Literal["NUEVO", "EXISTENTE"]


# ============================================================
# PREVISUALIZACION DE IMPORTACION HISTORICA
# ============================================================

class SantanderPrevisualizacionRespuesta(BaseModel):
    nombre_archivo: str
    sha256: str

    cuenta_bancaria_gh_id: int

    archivo_duplicado: bool = False
    importacion_existente_id: int | None = None

    total_registros: int

    cantidad_abonos: int
    cantidad_cargos: int

    total_abonos: Decimal
    total_cargos: Decimal

    movimientos_nuevos: int
    movimientos_existentes: int

    cantidad_observaciones: int

    movimientos: list[
        SantanderMovimientoPrevisualizacionRespuesta
    ] = Field(default_factory=list)

    observaciones: list[
        SantanderObservacionRespuesta
    ] = Field(default_factory=list)
