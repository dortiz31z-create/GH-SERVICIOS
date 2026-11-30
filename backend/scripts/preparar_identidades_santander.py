import sys
from pathlib import Path
from collections import Counter

# Agregar la carpeta backend a las rutas de Python
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import func, select

from app.database import SessionLocal
from app.models.importacion_bancaria import ImportacionBancaria
from app.models.movimiento_bancario import MovimientoBancario
from app.models.identidad_movimiento_bancario import (
    IdentidadMovimientoBancario,
)
from app.models.pago import Pago
from app.services.santander_service import calcular_huella_registro


IMPORTACION_ID = 1
CUENTA_BANCARIA_ID = 1
MOVIMIENTOS_ESPERADOS = 178
PAGOS_ESPERADOS = 70


def main():
    db = SessionLocal()

    try:
        print("\n===== PREPARACION DE IDENTIDADES SANTANDER =====")

        # 1. Verificar importación y cuenta bancaria
        importacion = db.get(ImportacionBancaria, IMPORTACION_ID)

        if importacion is None:
            raise ValueError("No existe la importación histórica ID 1.")

        print(f"Importación: {importacion.id}")
        print(f"Cuenta asociada: {importacion.cuenta_bancaria_gh_id}")

        if importacion.cuenta_bancaria_gh_id != CUENTA_BANCARIA_ID:
            raise ValueError("La importación no pertenece a la cuenta esperada.")

        # 2. Obtener movimientos de esa importación
        movimientos = db.scalars(
            select(MovimientoBancario)
            .where(
                MovimientoBancario.importacion_bancaria_id
                == IMPORTACION_ID
            )
            .order_by(MovimientoBancario.id)
        ).all()

        print(f"Movimientos encontrados: {len(movimientos)}")

        if len(movimientos) != MOVIMIENTOS_ESPERADOS:
            raise ValueError(
                f"Se esperaban {MOVIMIENTOS_ESPERADOS} movimientos."
            )

        ids = [mov.id for mov in movimientos]

        if len(ids) != len(set(ids)):
            raise ValueError("Hay IDs de movimientos repetidos.")

        # 3. Calcular huellas con la misma función del importador
        huellas = []

        for mov in movimientos:
            registro = {
                "fecha_movimiento": mov.fecha_movimiento,
                "descripcion_original": mov.descripcion_original,
                "numero_documento": mov.numero_documento,
                "sucursal": mov.sucursal,
                "monto": mov.monto,
                "cargo_abono": mov.cargo_abono,
            }

            huellas.append(calcular_huella_registro(registro))

        conteo_huellas = Counter(huellas)
        repetidas = {
            huella: cantidad
            for huella, cantidad in conteo_huellas.items()
            if cantidad > 1
        }

        print(f"Huellas calculadas: {len(huellas)}")
        print(f"Huellas únicas: {len(conteo_huellas)}")
        print(f"Grupos de huellas repetidas: {len(repetidas)}")

        if repetidas:
            raise ValueError(
                "Se encontraron huellas repetidas. Revisar antes de continuar."
            )

        # 4. Verificar que no existan identidades previamente cargadas
        identidades_totales = db.scalar(
            select(func.count())
            .select_from(IdentidadMovimientoBancario)
        )

        identidades_movimientos = db.scalar(
            select(func.count())
            .select_from(IdentidadMovimientoBancario)
            .where(
                IdentidadMovimientoBancario.movimiento_bancario_id.in_(ids)
            )
        )

        print(f"Identidades existentes en tabla: {identidades_totales}")
        print(
            "Identidades asociadas a estos movimientos: "
            f"{identidades_movimientos}"
        )

        if identidades_totales != 0:
            raise ValueError(
                "La tabla de identidades no está vacía. No insertar."
            )

        # 5. Verificar pagos existentes
        pagos_vinculados = db.scalar(
            select(func.count())
            .select_from(Pago)
            .where(Pago.movimiento_bancario_id.in_(ids))
        )

        print(f"Pagos vinculados: {pagos_vinculados}")

        if pagos_vinculados != PAGOS_ESPERADOS:
            raise ValueError(
                f"Se esperaban {PAGOS_ESPERADOS} pagos vinculados."
            )

        print("\n===== RESULTADO =====")
        print("VALIDACION COMPLETADA")
        print("Identidades que se prepararian: 178")
        print("Numero de ocurrencia para cada huella: 1")
        print("Cambios realizados en la base de datos: NINGUNO")
        print("No se insertaron identidades ni se modificaron pagos.")

    except Exception as error:
        print("\n===== VALIDACION DETENIDA =====")
        print(f"Motivo: {error}")
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
