from fastapi import APIRouter, UploadFile, File, HTTPException
from sqlalchemy import inspect, select

from app.database import SessionLocal
from app.models.transbank_importacion import TransbankImportacion

from app.schemas.transbank import (
    TransbankPrevisualizacionRespuesta,
    TransbankImportacionResultadoRespuesta,
)

from app.services.transbank_service import (
    leer_archivo_transbank,
    ErrorImportacionTransbank,
)

from app.services.transbank_importacion_service import (
    importar_resultado_transbank,
    ErrorImportacionDuplicada,
    ErrorIntegridadTransbank,
)


router = APIRouter(
    prefix="/api/transbank",
    tags=["Transbank"],
)


@router.post(
    "/previsualizar",
    response_model=TransbankPrevisualizacionRespuesta,
)
async def previsualizar_importacion_transbank(
    archivo: UploadFile = File(...),
):
    """
    Previsualiza un archivo DAT.
    No guarda información financiera.
    """

    if not archivo.filename:
        raise HTTPException(
            status_code=400,
            detail="No se recibió el nombre del archivo.",
        )

    try:
        contenido = await archivo.read()

        resultado = leer_archivo_transbank(
            contenido=contenido,
            nombre_archivo=archivo.filename,
        )

    except ErrorImportacionTransbank as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="No fue posible procesar el archivo Transbank.",
        )

    importacion_existente = None
    tabla_disponible = False

    with SessionLocal() as db:
        inspector = inspect(db.get_bind())

        tabla_disponible = inspector.has_table(
            "transbank_importaciones"
        )

        if tabla_disponible:
            importacion_existente = db.scalar(
                select(TransbankImportacion).where(
                    TransbankImportacion.sha256
                    == resultado["sha256"]
                )
            )

    if tabla_disponible:
        resultado["archivo_duplicado"] = (
            importacion_existente is not None
        )

        resultado["importacion_existente_id"] = (
            importacion_existente.id
            if importacion_existente
            else None
        )

    else:
        resultado["archivo_duplicado"] = None
        resultado["importacion_existente_id"] = None

        resultado.setdefault("observaciones", []).append(
            "No se pudo comprobar si el archivo está duplicado."
        )

    return resultado


@router.post(
    "/importar",
    response_model=TransbankImportacionResultadoRespuesta,
)
async def importar_archivo_transbank(
    archivo: UploadFile = File(...),
):
    """
    Importa definitivamente un archivo DAT de Transbank.

    La importación requiere una acción explícita del usuario.
    """

    if not archivo.filename:
        raise HTTPException(
            status_code=400,
            detail="No se recibió el nombre del archivo.",
        )

    try:
        contenido = await archivo.read()

        resultado = leer_archivo_transbank(
            contenido=contenido,
            nombre_archivo=archivo.filename,
        )

    except ErrorImportacionTransbank as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="No fue posible procesar el archivo Transbank.",
        )

    with SessionLocal() as db:
        try:
            return importar_resultado_transbank(
                db=db,
                resultado=resultado,
            )

        except ErrorImportacionDuplicada as error:
            raise HTTPException(
                status_code=409,
                detail=str(error),
            )

        except ErrorIntegridadTransbank as error:
            raise HTTPException(
                status_code=409,
                detail=str(error),
            )