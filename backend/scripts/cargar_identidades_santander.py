
import sys
from pathlib import Path
from collections import Counter

# Incorporar backend a las rutas de Python
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import func, select

from app.database import SessionLocal
from app.models.cuenta_bancaria_gh import CuentaBancariaGH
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


def contar_identidades(db, cuenta_id):
    return db.scalar(
        select(func.count())
        .select_from(IdentidadMovimientoBancario)
        .where(
            IdentidadMovimientoBancario.cuenta_bancaria_gh_id
            == cuenta_id
        )
    )


def contar_pagos(db, movimiento_ids):
    return db.scalar(
        select(func.count())
        .select_from(Pago)
        .where(Pago.movimiento_bancario_id.in_(movimiento_ids))
    )


def main():
    db = SessionLocal()

    try:
        print("\n===== CARGA DE IDENTIDADES SANTANDER =====")

        with db.begin():

            # 1. Bloquear la importación mientras se realiza el proceso
            importacion = db.scalar(
                select(ImportacionBancaria)
                .where(ImportacionBancaria.id == IMPORTACION_ID)
                .with_for_update()
            )

            if importacion is None:
                raise ValueError("No existe la importación histórica.")

            if importacion.cuenta_bancaria_gh_id != CUENTA_BANCARIA_ID:
                raise ValueError(
                    "La importación no pertenece a la cuenta esperada."
                )

            print(f"Importación: {importacion.id}")
            print(f"Cuenta bancaria: {importacion.cuenta_bancaria_gh_id}")

            # 2. Obtener los movimientos históricos
            movimientos = db.scalars(
                select(MovimientoBancario)
                .where(
                    MovimientoBancario.importacion_bancaria_id
                    == IMPORTACION_ID
                )
                .order_by(MovimientoBancario.id)
            ).all()

            if len(movimientos) != MOVIMIENTOS_ESPERADOS:
                raise ValueError(
                    f"Se esperaban {MOVIMIENTOS_ESPERADOS} movimientos; "
                    f"se encontraron {len(movimientos)}."
                )

            movimiento_ids = [mov.id for mov in movimientos]

            if len(movimiento_ids) != len(set(movimiento_ids)):
                raise ValueError("Hay movimientos con IDs repetidos.")

            # 3. Impedir una segunda carga para esta cuenta
            identidades_cuenta = contar_identidades(
                db, CUENTA_BANCARIA_ID
            )

            if identidades_cuenta != 0:
                raise ValueError(
                    "La cuenta ya tiene identidades registradas. "
                    "Se cancela la carga."
                )

            # 4. Verificar los pagos antes de insertar
            pagos_antes = contar_pagos(db, movimiento_ids)

            if pagos_antes != PAGOS_ESPERADOS:
                raise ValueError(
                    f"Se esperaban {PAGOS_ESPERADOS} pagos vinculados; "
                    f"se encontraron {pagos_antes}."
                )

            # 5. Calcular y validar las huellas
            registros = []

            for mov in movimientos:
                datos = {
                    "fecha_movimiento": mov.fecha_movimiento,
                    "descripcion_original": mov.descripcion_original,
                    "numero_documento": mov.numero_documento,
                    "sucursal": mov.sucursal,
                    "monto": mov.monto,
                    "cargo_abono": mov.cargo_abono,
                }

                huella = calcular_huella_registro(datos)

                registros.append({
                    "movimiento_id": mov.id,
                    "huella": huella,
                })

            conteo = Counter(
                registro["huella"] for registro in registros
            )

            repetidas = [
                huella
                for huella, cantidad in conteo.items()
                if cantidad > 1
            ]

            if repetidas:
                raise ValueError(
                    "Se detectaron huellas repetidas. "
                    "Se cancela la carga."
                )

            # 6. Preparar las 178 identidades
            nuevas_identidades = [
                IdentidadMovimientoBancario(
                    cuenta_bancaria_gh_id=CUENTA_BANCARIA_ID,
                    movimiento_bancario_id=registro["movimiento_id"],
                    huella_registro=registro["huella"],
                    numero_ocurrencia=1,
                )
                for registro in registros
            ]

            print(
                f"Identidades preparadas: {len(nuevas_identidades)}"
            )

            # 7. Insertar dentro de la transacción
            db.add_all(nuevas_identidades)
            db.flush()

            identidades_despues = contar_identidades(
                db, CUENTA_BANCARIA_ID
            )

            if identidades_despues != MOVIMIENTOS_ESPERADOS:
                raise ValueError(
                    "La cantidad de identidades insertadas no coincide."
                )

            # 8. Comprobar que los pagos siguen intactos
            pagos_despues = contar_pagos(db, movimiento_ids)

            if pagos_despues != PAGOS_ESPERADOS:
                raise ValueError(
                    "Cambió la cantidad de pagos vinculados."
                )

            print(f"Identidades verificadas: {identidades_despues}")
            print(f"Pagos antes: {pagos_antes}")
            print(f"Pagos después: {pagos_despues}")

        # La transacción se confirma al salir correctamente del bloque.
        print("\n===== CARGA COMPLETADA =====")
        print("178 identidades registradas correctamente.")
        print("70 pagos existentes conservados.")
        print("No se modificaron movimientos bancarios.")

    except Exception as error:
        print("\n===== CARGA CANCELADA =====")
        print(f"Motivo: {error}")
        print("La transacción fue revertida si había cambios pendientes.")
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
