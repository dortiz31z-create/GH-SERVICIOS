
from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select

from app.database import SessionLocal
from app.models.banco import Banco
from app.models.cuenta_bancaria_gh import CuentaBancariaGH
from app.models.importacion_bancaria import ImportacionBancaria


router = APIRouter(
    prefix="/api/bancos",
    tags=["Bancos"],
)


# ============================================================
# LISTAR CUENTAS BANCARIAS ACTIVAS
# ============================================================

@router.get("/cuentas")
def listar_cuentas_bancarias():

    with SessionLocal() as db:
        try:
            consulta = (
                select(
                    CuentaBancariaGH.id,
                    CuentaBancariaGH.banco_id,
                    Banco.nombre.label("banco"),
                    CuentaBancariaGH.numero_cuenta,
                    CuentaBancariaGH.tipo_cuenta,
                    CuentaBancariaGH.moneda,
                    CuentaBancariaGH.titular,
                    CuentaBancariaGH.rut_titular,
                    CuentaBancariaGH.activo,
                )
                .join(
                    Banco,
                    CuentaBancariaGH.banco_id == Banco.id,
                )
                .where(
                    CuentaBancariaGH.activo.is_(True),
                    Banco.activo.is_(True),
                )
                .order_by(
                    Banco.nombre,
                    CuentaBancariaGH.numero_cuenta,
                )
            )

            resultados = db.execute(
                consulta
            ).mappings().all()

            return [
                dict(registro)
                for registro in resultados
            ]

        except Exception:
            raise HTTPException(
                status_code=500,
                detail="No fue posible consultar las cuentas bancarias.",
            )


# ============================================================
# HISTORIAL DE IMPORTACIONES
# ============================================================

@router.get("/importaciones")
def listar_importaciones_bancarias(
    cuenta_bancaria_gh_id: int | None = Query(
        default=None,
        gt=0,
    ),
):

    with SessionLocal() as db:
        try:
            consulta = (
                select(
                    ImportacionBancaria.id,
                    ImportacionBancaria.cuenta_bancaria_gh_id,
                    Banco.nombre.label("banco"),
                    CuentaBancariaGH.numero_cuenta,
                    ImportacionBancaria.nombre_archivo,
                    ImportacionBancaria.sha256_archivo,
                    ImportacionBancaria.fecha_desde,
                    ImportacionBancaria.fecha_hasta,
                    ImportacionBancaria.cantidad_registros,
                    ImportacionBancaria.estado,
                    ImportacionBancaria.creado_en,
                )
                .join(
                    CuentaBancariaGH,
                    ImportacionBancaria.cuenta_bancaria_gh_id
                    == CuentaBancariaGH.id,
                )
                .join(
                    Banco,
                    CuentaBancariaGH.banco_id == Banco.id,
                )
            )

            if cuenta_bancaria_gh_id is not None:
                consulta = consulta.where(
                    ImportacionBancaria.cuenta_bancaria_gh_id
                    == cuenta_bancaria_gh_id
                )

            consulta = consulta.order_by(
                ImportacionBancaria.creado_en.desc(),
                ImportacionBancaria.id.desc(),
            )

            resultados = db.execute(
                consulta
            ).mappings().all()

            return [
                dict(registro)
                for registro in resultados
            ]

        except Exception:
            raise HTTPException(
                status_code=500,
                detail="No fue posible consultar el historial bancario.",
            )
