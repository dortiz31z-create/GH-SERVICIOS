
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.database import SessionLocal

from app.schemas.santander import (
    SantanderPrevisualizacionRespuesta,
)

from app.services.santander_service import (
    leer_archivo_santander,
    ErrorImportacionSantander,
)

from app.services.santander_importacion_service import (
    previsualizar_importacion_santander,
    importar_cartola_historica_santander,
    ErrorPrevisualizacionSantander,
    ErrorImportacionHistoricaSantander,
)


router = APIRouter(
    prefix="/api/santander",
    tags=["Santander"],
)


# ============================================================
# PREVISUALIZAR CARTOLA
# ============================================================

@router.post(
    "/previsualizar",
    response_model=SantanderPrevisualizacionRespuesta,
)
async def previsualizar_cartola_santander(
    cuenta_bancaria_gh_id: int = Form(...),
    archivo: UploadFile = File(...),
):
    """
    Previsualiza una cartola histórica Santander.

    No guarda movimientos ni crea pagos.
    """

    if not archivo.filename:
        raise HTTPException(
            status_code=400,
            detail="No se recibió el nombre del archivo.",
        )

    try:
        contenido = await archivo.read()

        resultado = leer_archivo_santander(
            contenido=contenido,
            nombre_archivo=archivo.filename,
        )

    except ErrorImportacionSantander as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="No fue posible procesar la cartola Santander.",
        )

    with SessionLocal() as db:
        try:
            return previsualizar_importacion_santander(
                db=db,
                resultado=resultado,
                cuenta_bancaria_gh_id=cuenta_bancaria_gh_id,
            )

        except ErrorPrevisualizacionSantander as error:
            raise HTTPException(
                status_code=400,
                detail=str(error),
            )

        except Exception:
            raise HTTPException(
                status_code=500,
                detail=(
                    "No fue posible comparar la cartola "
                    "con los registros existentes."
                ),
            )


# ============================================================
# IMPORTAR CARTOLA HISTORICA
# ============================================================

@router.post(
    "/importar",
)
async def importar_cartola_santander(
    cuenta_bancaria_gh_id: int = Form(...),
    archivo: UploadFile = File(...),
):
    """
    Importa una cartola histórica Santander.

    La importación:
    - Relee el XLSX original.
    - Comprueba el SHA-256.
    - Evita movimientos duplicados.
    - Registra las identidades.
    - No crea pagos.
    - No confirma conciliaciones.
    """

    if not archivo.filename:
        raise HTTPException(
            status_code=400,
            detail="No se recibió el nombre del archivo.",
        )

    try:
        contenido = await archivo.read()

        resultado = leer_archivo_santander(
            contenido=contenido,
            nombre_archivo=archivo.filename,
        )

    except ErrorImportacionSantander as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="No fue posible procesar la cartola Santander.",
        )

    with SessionLocal() as db:
        try:
            with db.begin():
                respuesta = importar_cartola_historica_santander(
                    db=db,
                    resultado=resultado,
                    cuenta_bancaria_gh_id=cuenta_bancaria_gh_id,
                )

            return respuesta

        except ErrorImportacionHistoricaSantander as error:
            raise HTTPException(
                status_code=400,
                detail=str(error),
            )

        except Exception:
            raise HTTPException(
                status_code=500,
                detail=(
                    "Ocurrió un error durante la importación "
                    "histórica Santander. La transacción fue revertida."
                ),
            )
