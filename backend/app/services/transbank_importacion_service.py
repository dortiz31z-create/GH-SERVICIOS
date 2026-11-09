import json
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.transbank_importacion import TransbankImportacion
from app.models.transbank_operacion import TransbankOperacion
from app.models.transbank_cargo_servicio import TransbankCargoServicio
from app.models.transbank_importacion_operacion import (
    TransbankImportacionOperacion,
)
from app.models.transbank_importacion_cargo_servicio import (
    TransbankImportacionCargoServicio,
)


class ErrorImportacionDuplicada(Exception):
    pass


class ErrorIntegridadTransbank(Exception):
    pass


def _fecha(valor):
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    return None


def _decimal(registro, campo):
    valor = registro.get(campo)
    return valor if isinstance(valor, Decimal) else Decimal(str(valor or 0))


def _modalidad(resultado):
    modalidades = {
        str(r.get("Medio de pago")).strip().upper()
        for r in resultado["ventas"] + resultado["ajustes"] + resultado["servicios"]
        if r.get("Medio de pago")
    }

    if len(modalidades) == 1:
        return modalidades.pop()

    if len(modalidades) > 1:
        return "MIXTO"

    nombre = resultado["nombre_archivo"].lower()

    for modalidad in ("debito", "credito", "prepago"):
        if modalidad in nombre:
            return modalidad.upper()

    return None


def _periodo(resultado):
    fechas = []

    registros = (
        resultado["ventas"]
        + resultado["ajustes"]
        + resultado["servicios"]
    )

    for registro in registros:
        for campo in (
            "Fecha de movimiento",
            "Fecha de abono/retencion",
        ):
            valor = registro.get(campo)
            if isinstance(valor, datetime):
                fechas.append(valor)

    if not fechas:
        return None, None

    return min(fechas), max(fechas)


def _crear_operacion(registro):
    tipo = registro["clasificacion_gh"]

    fecha_operacion = _fecha(
        registro.get("Fecha de movimiento")
    )

    codigo_comercio = registro.get("Codigo de comercio")
    numero_unico = registro.get("Numero unico")

    if not fecha_operacion:
        raise ErrorIntegridadTransbank(
            "Una operación no tiene fecha de movimiento."
        )

    if not codigo_comercio:
        raise ErrorIntegridadTransbank(
            "Una operación no tiene código de comercio."
        )

    # En ventas se utiliza el monto original.
    # En ajustes se utiliza el monto válido para abono,
    # porque el monto original puede ser cero.
    if tipo == "VENTA":
        monto_bruto = _decimal(
            registro,
            "Monto original de venta",
        )
    else:
        monto_bruto = _decimal(
            registro,
            "Monto venta valido para abono (+)",
        )

    otros_descuentos = _decimal(
        registro,
        "Monto de retencion anulacion",
    )

    # Conservamos todos los campos originales del DAT
    # para auditoría y futuras ampliaciones.
    observaciones = json.dumps(
        {
            "origen": "TRANSBANK_DAT",
            "datos_originales": registro,
        },
        ensure_ascii=False,
        default=str,
    )

    return TransbankOperacion(
        codigo_comercio=str(codigo_comercio),
        numero_unico=str(numero_unico) if numero_unico else None,
        tipo_registro=tipo,
        fecha_operacion=fecha_operacion,
        fecha_abono=_fecha(
            registro.get("Fecha de abono/retencion")
        ),
        modalidad=registro.get("Medio de pago"),
        tipo_tarjeta=registro.get("Tipo de tarjeta"),
        comercio=registro.get("Nombre local"),
        cuenta_abono=registro.get("Cuenta de abono"),
        codigo_autorizacion=registro.get(
            "Codigo de autorizacion de venta"
        ),
        codigo_autorizacion_anulacion=registro.get(
            "Codigo de autorizacion de anulacion"
        ),
        tid=registro.get("ID de la transaccion (TID)"),
        numero_boleta=registro.get("Nro de boleta"),
        monto_bruto=monto_bruto,
        comision=_decimal(
            registro,
            "Comision Transbank (-)",
        ),
        iva_comision=_decimal(
            registro,
            "IVA comision Transbank (-)",
        ),
        otros_descuentos=otros_descuentos,
        monto_neto=_decimal(
            registro,
            "Total abono (=)",
        ),
        estado="VIGENTE",
        observaciones=observaciones,
    )


def _crear_cargo(registro):
    huella = registro.get("huella_registro")
    ocurrencia = registro.get("numero_ocurrencia")

    if not huella or ocurrencia is None:
        raise ErrorIntegridadTransbank(
            "Un cargo de servicio no tiene huella u ocurrencia."
        )

    return TransbankCargoServicio(
        codigo_comercio=str(
            registro.get("Codigo de comercio") or ""
        ),
        comercio=registro.get("Nombre local"),
        cuenta_abono=registro.get("Cuenta de abono"),
        huella_registro=huella,
        numero_ocurrencia=ocurrencia,
        tipo_cargo="SERVICIO",
        fecha_movimiento=_fecha(
            registro.get("Fecha de movimiento")
        ),
        fecha_abono=_fecha(
            registro.get("Fecha de abono/retencion")
        ),
        periodo_cobro=registro.get("Periodo de cobro"),
        descripcion=registro.get(
            "Detalle del cobro u observacion"
        ),
        motivo=registro.get("Motivo de retencion"),
        monto_servicio=_decimal(
            registro,
            "Monto cobro por servicio (-)",
        ),
        iva_servicio=_decimal(
            registro,
            "IVA cobro por servicio (-)",
        ),
        comision_producto=_decimal(
            registro,
            "Comision asociada a producto (-)",
        ),
        iva_comision_producto=_decimal(
            registro,
            "IVA asociada a producto (-)",
        ),
        devolucion_comision_producto=_decimal(
            registro,
            "Devolucion comision asociada a producto (+)",
        ),
        iva_devolucion_comision_producto=_decimal(
            registro,
            "IVA devolucion comision asociada a producto (+)",
        ),
        observaciones=json.dumps(
            {
                "origen": "TRANSBANK_DAT",
                "datos_originales": registro.get(
                    "datos_originales", {}
                ),
            },
            ensure_ascii=False,
            default=str,
        ),
    )


def importar_resultado_transbank(
    db: Session,
    resultado: dict,
) -> dict:
    """
    Persiste una importación Transbank completa.

    Toda la operación se ejecuta dentro de una transacción.
    """

    try:
        with db.begin():

            # 1. Control de duplicidad del archivo.
            existente = db.scalar(
                select(TransbankImportacion).where(
                    TransbankImportacion.sha256
                    == resultado["sha256"]
                )
            )

            if existente:
                raise ErrorImportacionDuplicada(
                    f"El archivo ya fue importado. "
                    f"ID de importación: {existente.id}"
                )

            fecha_desde, fecha_hasta = _periodo(resultado)

            ventas = resultado["ventas"]
            ajustes = resultado["ajustes"]
            servicios = resultado["servicios"]

            registros_operacion = ventas + ajustes

            total_registros = resultado["total_registros"]
            observaciones = resultado.get("observaciones", [])

            # 2. Crear cabecera de importación.
            importacion = TransbankImportacion(
                nombre_archivo=resultado["nombre_archivo"],
                sha256=resultado["sha256"],
                modalidad=_modalidad(resultado),
                periodo_desde=fecha_desde,
                periodo_hasta=fecha_hasta,
                total_registros=total_registros,
                registros_validos=total_registros,
                registros_observados=len(observaciones),
                estado=(
                    "IMPORTADA_CON_OBSERVACIONES"
                    if observaciones
                    else "IMPORTADA"
                ),
                observaciones=(
                    "\n".join(observaciones)
                    if observaciones
                    else None
                ),
            )

            db.add(importacion)
            db.flush()

            operaciones_nuevas = 0
            operaciones_reutilizadas = 0

            # 3. Guardar o reutilizar operaciones.
            for registro in registros_operacion:

                operacion_nueva = _crear_operacion(registro)

                operacion = None

                if operacion_nueva.numero_unico:
                    operacion = db.scalar(
                        select(TransbankOperacion).where(
                            TransbankOperacion.codigo_comercio
                            == operacion_nueva.codigo_comercio,
                            TransbankOperacion.numero_unico
                            == operacion_nueva.numero_unico,
                        )
                    )

                if operacion:
                    # No reutilizar silenciosamente una operación
                    # cuya información financiera sea diferente.
                    misma_operacion = (
                        operacion.fecha_operacion
                        == operacion_nueva.fecha_operacion
                        and operacion.tipo_registro
                        == operacion_nueva.tipo_registro
                        and operacion.monto_bruto
                        == operacion_nueva.monto_bruto
                        and operacion.monto_neto
                        == operacion_nueva.monto_neto
                    )

                    if not misma_operacion:
                        raise ErrorIntegridadTransbank(
                            "Se encontró un número único existente "
                            "con información financiera diferente: "
                            f"{operacion_nueva.numero_unico}"
                        )

                    operaciones_reutilizadas += 1

                else:
                    operacion = operacion_nueva
                    db.add(operacion)
                    db.flush()
                    operaciones_nuevas += 1

                # Crear relación solo si todavía no existe.
                relacion = db.scalar(
                    select(TransbankImportacionOperacion).where(
                        TransbankImportacionOperacion.importacion_id
                        == importacion.id,
                        TransbankImportacionOperacion.operacion_id
                        == operacion.id,
                    )
                )

                if not relacion:
                    db.add(
                        TransbankImportacionOperacion(
                            importacion_id=importacion.id,
                            operacion_id=operacion.id,
                        )
                    )

            # 4. Guardar o reutilizar cargos por servicio.
            cargos_nuevos = 0
            cargos_reutilizados = 0

            for registro in servicios:

                cargo_nuevo = _crear_cargo(registro)

                cargo = db.scalar(
                    select(TransbankCargoServicio).where(
                        TransbankCargoServicio.huella_registro
                        == cargo_nuevo.huella_registro,
                        TransbankCargoServicio.numero_ocurrencia
                        == cargo_nuevo.numero_ocurrencia,
                    )
                )

                if cargo:
                    mismo_cargo = (
                        cargo.codigo_comercio
                        == cargo_nuevo.codigo_comercio
                        and cargo.monto_servicio
                        == cargo_nuevo.monto_servicio
                        and cargo.iva_servicio
                        == cargo_nuevo.iva_servicio
                        and cargo.periodo_cobro
                        == cargo_nuevo.periodo_cobro
                    )

                    if not mismo_cargo:
                        raise ErrorIntegridadTransbank(
                            "Se encontró una huella de servicio "
                            "con información diferente: "
                            f"{cargo_nuevo.huella_registro}"
                        )

                    cargos_reutilizados += 1

                else:
                    cargo = cargo_nuevo
                    db.add(cargo)
                    db.flush()
                    cargos_nuevos += 1

                relacion = db.scalar(
                    select(
                        TransbankImportacionCargoServicio
                    ).where(
                        TransbankImportacionCargoServicio.importacion_id
                        == importacion.id,
                        TransbankImportacionCargoServicio.numero_fila
                        == registro["numero_fila"],
                    )
                )

                if not relacion:
                    db.add(
                        TransbankImportacionCargoServicio(
                            importacion_id=importacion.id,
                            cargo_servicio_id=cargo.id,
                            numero_fila=registro["numero_fila"],
                            huella_registro=registro[
                                "huella_registro"
                            ],
                            datos_originales=registro.get(
                                "datos_originales", {}
                            ),
                        )
                    )

            db.flush()

            # 5. Respuesta de importación.
            respuesta = {
                "id": importacion.id,
                "nombre_archivo": importacion.nombre_archivo,
                "sha256": importacion.sha256,
                "modalidad": importacion.modalidad,
                "total_registros": importacion.total_registros,
                "registros_validos": importacion.registros_validos,
                "registros_observados": importacion.registros_observados,
                "cantidad_ventas": len(ventas),
                "cantidad_ajustes": len(ajustes),
                "cantidad_servicios": len(servicios),
                "operaciones_nuevas": operaciones_nuevas,
                "operaciones_reutilizadas": operaciones_reutilizadas,
                "cargos_servicio_nuevos": cargos_nuevos,
                "cargos_servicio_reutilizados": cargos_reutilizados,
                "estado": importacion.estado,
                "observaciones": importacion.observaciones,
                "creado_en": importacion.creado_en,
            }

        return respuesta

    except IntegrityError as error:
        raise ErrorIntegridadTransbank(
            "Conflicto de integridad al guardar Transbank. "
            "No se confirmó la importación; revisa si existe "
            "un registro duplicado."
        ) from error