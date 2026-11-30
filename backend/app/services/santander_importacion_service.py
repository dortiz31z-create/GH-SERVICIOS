
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.cuenta_bancaria_gh import CuentaBancariaGH
from app.models.importacion_bancaria import ImportacionBancaria
from app.models.identidad_movimiento_bancario import (
    IdentidadMovimientoBancario,
)
from app.models.movimiento_bancario import MovimientoBancario


# ============================================================
# ERRORES
# ============================================================

class ErrorPrevisualizacionSantander(Exception):
    pass


class ErrorImportacionHistoricaSantander(Exception):
    pass


# ============================================================
# PREVISUALIZACION Y COMPARACION
# ============================================================

def previsualizar_importacion_santander(
    db: Session,
    resultado: dict,
    cuenta_bancaria_gh_id: int,
) -> dict:
    """
    Compara una cartola Santander con las identidades existentes.

    IMPORTANTE:
    - No inserta registros.
    - No modifica movimientos.
    - No crea pagos.
    - No confirma conciliaciones.
    """

    # --------------------------------------------------------
    # 1. Validar cuenta bancaria
    # --------------------------------------------------------

    cuenta = db.get(
        CuentaBancariaGH,
        cuenta_bancaria_gh_id,
    )

    if cuenta is None:
        raise ErrorPrevisualizacionSantander(
            "La cuenta bancaria indicada no existe."
        )

    if not cuenta.activo:
        raise ErrorPrevisualizacionSantander(
            "La cuenta bancaria indicada está inactiva."
        )

    # --------------------------------------------------------
    # 2. Comprobar si el archivo ya fue importado
    # --------------------------------------------------------

    importacion_existente = db.scalar(
        select(ImportacionBancaria).where(
            ImportacionBancaria.cuenta_bancaria_gh_id
            == cuenta_bancaria_gh_id,
            ImportacionBancaria.sha256_archivo
            == resultado["sha256"],
        )
    )

    archivo_duplicado = importacion_existente is not None

    # --------------------------------------------------------
    # 3. Obtener las ocurrencias existentes por huella
    # --------------------------------------------------------

    consulta_identidades = (
        select(
            IdentidadMovimientoBancario.huella_registro,
            func.count(
                IdentidadMovimientoBancario.id
            ).label("cantidad"),
        )
        .where(
            IdentidadMovimientoBancario.cuenta_bancaria_gh_id
            == cuenta_bancaria_gh_id
        )
        .group_by(
            IdentidadMovimientoBancario.huella_registro
        )
    )

    identidades_existentes = db.execute(
        consulta_identidades
    ).all()

    cantidades_existentes = {
        huella: cantidad
        for huella, cantidad in identidades_existentes
    }

    # --------------------------------------------------------
    # 4. Comparar movimientos
    # --------------------------------------------------------

    movimientos_previsualizados = []

    movimientos_nuevos = 0
    movimientos_existentes = 0

    for movimiento in resultado["movimientos"]:

        huella = movimiento["huella_registro"]

        ocurrencia_archivo = movimiento[
            "numero_ocurrencia"
        ]

        cantidad_existente = cantidades_existentes.get(
            huella,
            0,
        )

        ocurrencia_cuenta = ocurrencia_archivo

        if (
            archivo_duplicado
            or ocurrencia_archivo <= cantidad_existente
        ):
            estado = "EXISTENTE"
            movimientos_existentes += 1

        else:
            estado = "NUEVO"
            movimientos_nuevos += 1

        movimientos_previsualizados.append({
            "numero_fila": movimiento["numero_fila"],
            "fecha_movimiento": movimiento["fecha_movimiento"],
            "descripcion_original": movimiento[
                "descripcion_original"
            ],
            "numero_documento": movimiento[
                "numero_documento"
            ],
            "sucursal": movimiento["sucursal"],
            "tipo_movimiento": movimiento["tipo_movimiento"],
            "cargo_abono": movimiento["cargo_abono"],
            "monto": movimiento["monto"],
            "numero_ocurrencia_archivo": ocurrencia_archivo,
            "numero_ocurrencia_cuenta": ocurrencia_cuenta,
            "estado": estado,
        })

    # --------------------------------------------------------
    # 5. Preparar observaciones
    # --------------------------------------------------------

    observaciones = [
        {
            "numero_fila": observacion["numero_fila"],
            "motivo": observacion["motivo"],
        }
        for observacion in resultado["observaciones"]
    ]

    # --------------------------------------------------------
    # 6. Construir respuesta
    # --------------------------------------------------------

    return {
        "nombre_archivo": resultado["nombre_archivo"],
        "sha256": resultado["sha256"],

        "cuenta_bancaria_gh_id": cuenta_bancaria_gh_id,

        "archivo_duplicado": archivo_duplicado,

        "importacion_existente_id": (
            importacion_existente.id
            if importacion_existente
            else None
        ),

        "total_registros": resultado["total_registros"],

        "cantidad_abonos": resultado["cantidad_abonos"],
        "cantidad_cargos": resultado["cantidad_cargos"],

        "total_abonos": resultado["total_abonos"],
        "total_cargos": resultado["total_cargos"],

        "movimientos_nuevos": movimientos_nuevos,
        "movimientos_existentes": movimientos_existentes,

        "cantidad_observaciones": len(observaciones),

        "movimientos": movimientos_previsualizados,
        "observaciones": observaciones,
    }


# ============================================================
# IMPORTACION HISTORICA SANTANDER
# ============================================================

def importar_cartola_historica_santander(
    db: Session,
    resultado: dict,
    cuenta_bancaria_gh_id: int,
) -> dict:
    """
    Importa una cartola histórica Santander.

    IMPORTANTE:
    - Debe ejecutarse dentro de una transacción db.begin().
    - No crea pagos.
    - No modifica pagos existentes.
    - No realiza conciliaciones.
    - No modifica movimientos existentes.
    - Conserva las ocurrencias legítimas de movimientos repetidos.
    """

    # --------------------------------------------------------
    # 1. Validaciones iniciales
    # --------------------------------------------------------

    if not resultado.get("nombre_archivo"):
        raise ErrorImportacionHistoricaSantander(
            "No se recibió el nombre del archivo."
        )

    if not resultado.get("sha256"):
        raise ErrorImportacionHistoricaSantander(
            "No se pudo calcular la huella SHA-256 del archivo."
        )

    movimientos = resultado.get("movimientos", [])
    observaciones = resultado.get("observaciones", [])

    if observaciones:
        raise ErrorImportacionHistoricaSantander(
            f"La cartola contiene {len(observaciones)} "
            "observaciones. No se realizará una importación parcial."
        )

    if not movimientos:
        raise ErrorImportacionHistoricaSantander(
            "La cartola no contiene movimientos válidos."
        )

    # --------------------------------------------------------
    # 2. Bloquear cuenta bancaria
    # --------------------------------------------------------
    # Evita que dos importaciones simultáneas de la misma
    # cuenta calculen las identidades al mismo tiempo.
    #
    # PostgreSQL mantiene este bloqueo hasta finalizar
    # la transacción.

    cuenta = db.scalar(
        select(CuentaBancariaGH)
        .where(
            CuentaBancariaGH.id == cuenta_bancaria_gh_id
        )
        .with_for_update()
    )

    if cuenta is None:
        raise ErrorImportacionHistoricaSantander(
            "La cuenta bancaria indicada no existe."
        )

    if not cuenta.activo:
        raise ErrorImportacionHistoricaSantander(
            "La cuenta bancaria indicada está inactiva."
        )

    # --------------------------------------------------------
    # 3. Validar que el archivo no esté importado
    # --------------------------------------------------------

    importacion_existente = db.scalar(
        select(ImportacionBancaria).where(
            ImportacionBancaria.cuenta_bancaria_gh_id
            == cuenta_bancaria_gh_id,
            ImportacionBancaria.sha256_archivo
            == resultado["sha256"],
        )
    )

    if importacion_existente is not None:
        raise ErrorImportacionHistoricaSantander(
            "Este archivo ya fue importado anteriormente "
            f"en esta cuenta. Importación ID: "
            f"{importacion_existente.id}."
        )

    # --------------------------------------------------------
    # 4. Obtener identidades existentes
    # --------------------------------------------------------

    consulta_identidades = select(
        IdentidadMovimientoBancario.huella_registro,
        IdentidadMovimientoBancario.numero_ocurrencia,
    ).where(
        IdentidadMovimientoBancario.cuenta_bancaria_gh_id
        == cuenta_bancaria_gh_id
    )

    identidades = db.execute(
        consulta_identidades
    ).all()

    identidades_existentes = {
        (huella, ocurrencia)
        for huella, ocurrencia in identidades
    }

    # --------------------------------------------------------
    # 5. Preparar registro de importación
    # --------------------------------------------------------

    fechas = [
        movimiento["fecha_movimiento"]
        for movimiento in movimientos
    ]

    importacion = ImportacionBancaria(
        cuenta_bancaria_gh_id=cuenta_bancaria_gh_id,
        nombre_archivo=resultado["nombre_archivo"],
        sha256_archivo=resultado["sha256"],
        fecha_desde=min(fechas),
        fecha_hasta=max(fechas),
        cantidad_registros=0,
        estado="procesando",
    )

    db.add(importacion)
    db.flush()

    # --------------------------------------------------------
    # 6. Procesar movimientos
    # --------------------------------------------------------

    cantidad_importados = 0
    cantidad_existentes = 0

    for registro in movimientos:

        huella = registro["huella_registro"]
        ocurrencia = registro["numero_ocurrencia"]

        identidad = (
            huella,
            ocurrencia,
        )

        # --------------------------------------------
        # 6.1. Evitar duplicación
        # --------------------------------------------

        if identidad in identidades_existentes:
            cantidad_existentes += 1
            continue

        # --------------------------------------------
        # 6.2. Crear movimiento bancario
        # --------------------------------------------

        movimiento = MovimientoBancario(
            importacion_bancaria_id=importacion.id,

            fecha_movimiento=registro["fecha_movimiento"],

            descripcion_original=registro[
                "descripcion_original"
            ],

            numero_documento=registro[
                "numero_documento"
            ],

            sucursal=registro["sucursal"],

            tipo_movimiento=registro[
                "tipo_movimiento"
            ],

            monto=registro["monto"],

            cargo_abono=registro["cargo_abono"],

            monto_abono=registro["monto_abono"],

            monto_cargo=registro["monto_cargo"],

            saldo_diario=registro["saldo_diario"],

            rut_pagador_detectado=registro[
                "rut_pagador_detectado"
            ],

            nombre_pagador_detectado=registro[
                "nombre_pagador_detectado"
            ],
        )

        db.add(movimiento)
        db.flush()

        # --------------------------------------------
        # 6.3. Registrar identidad del movimiento
        # --------------------------------------------

        nueva_identidad = IdentidadMovimientoBancario(
            cuenta_bancaria_gh_id=cuenta_bancaria_gh_id,

            movimiento_bancario_id=movimiento.id,

            huella_registro=huella,

            numero_ocurrencia=ocurrencia,
        )

        db.add(nueva_identidad)

        db.flush()

        # Registrar en memoria para evitar repetir
        # la misma identidad durante este proceso.

        identidades_existentes.add(identidad)

        cantidad_importados += 1

    # --------------------------------------------------------
    # 7. Actualizar importación
    # --------------------------------------------------------

    importacion.cantidad_registros = cantidad_importados
    importacion.estado = "importada"

    db.flush()

    # --------------------------------------------------------
    # 8. Resultado
    # --------------------------------------------------------

    return {
        "mensaje": "Cartola Santander importada correctamente.",

        "importacion_id": importacion.id,

        "nombre_archivo": importacion.nombre_archivo,

        "cuenta_bancaria_gh_id": cuenta_bancaria_gh_id,

        "sha256": resultado["sha256"],

        "movimientos_archivo": len(movimientos),

        "movimientos_importados": cantidad_importados,

        "movimientos_existentes_omitidos": cantidad_existentes,

        "cantidad_observaciones": 0,

        "fecha_desde": min(fechas).isoformat(),

        "fecha_hasta": max(fechas).isoformat(),
    }
