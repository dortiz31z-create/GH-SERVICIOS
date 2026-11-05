
import csv
import hashlib
import json

from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


class ErrorImportacionTransbank(Exception):
    """Error controlado durante la importación Transbank."""


COLUMNAS_MONTO = {
    "Monto original de venta",
    "Monto afecto",
    "Monto exento",
    "Monto vuelto",
    "Propina",
    "Monto venta valido para abono (+)",
    "Comision Transbank (-)",
    "IVA comision Transbank (-)",
    "Total abono (=)",
    "Monto anulado (-)",
    "Monto de retencion anulacion",
    "Devolucion comision Transbank por anulacion (+)",
    "IVA devolucion comision Transbank por anulacion (+)",
    "Monto cobro por servicio (-)",
    "IVA cobro por servicio (-)",
    "Comision asociada a producto (-)",
    "IVA asociada a producto (-)",
    "Devolucion comision asociada a producto (+)",
    "IVA devolucion comision asociada a producto (+)",
}


COLUMNAS_FECHA = {
    "Fecha de movimiento",
    "Fecha de venta de la anulacion",
    "Fecha de abono/retencion",
}


def convertir_decimal(valor: Any) -> Decimal:
    """Convierte importes con formato chileno a Decimal."""

    if valor is None or str(valor).strip() in ("", "N/A"):
        return Decimal("0")

    valor = str(valor).strip().replace(".", "").replace(",", ".")

    try:
        return Decimal(valor)
    except InvalidOperation:
        raise ErrorImportacionTransbank(
            f"Importe no válido: {valor}"
        )


def convertir_fecha(valor: Any):
    """Convierte fechas DD/MM/YYYY HH:MM o DD/MM/YYYY."""

    if not valor or str(valor).strip() in ("", "N/A"):
        return None

    valor = str(valor).strip()

    for formato in ("%d/%m/%Y %H:%M", "%d/%m/%Y"):
        try:
            return datetime.strptime(valor, formato)
        except ValueError:
            continue

    raise ErrorImportacionTransbank(
        f"Fecha no válida: {valor}"
    )


def calcular_sha256(contenido: bytes) -> str:
    """Genera la huella digital del archivo original."""

    return hashlib.sha256(contenido).hexdigest()


def calcular_huella_registro(registro: dict) -> str:
    """
    Genera una huella estable para identificar un registro Transbank.

    Utiliza los valores originales del archivo, normalizando espacios
    y ordenando las columnas para obtener una huella reproducible.
    """

    datos_normalizados = {
        str(clave): (
            str(valor).strip()
            if valor is not None
            and str(valor).strip() not in ("", "N/A")
            else None
        )
        for clave, valor in registro.items()
    }

    contenido = json.dumps(
        datos_normalizados,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        contenido.encode("utf-8")
    ).hexdigest()


def identificar_tipo_venta(registro: dict) -> str:
    """
    Diferencia ventas normales de ajustes Transbank.

    La identificación se realiza mediante Nro de tarjeta.
    """

    numero_tarjeta = str(
        registro.get("Nro de tarjeta") or ""
    ).strip().upper()

    if numero_tarjeta == "AJUSTE DEBITO":
        return "AJUSTE_DEBITO"

    if numero_tarjeta == "AJUSTE CREDITO":
        return "AJUSTE_CREDITO"

    return "VENTA"


def leer_archivo_transbank(
    contenido: bytes,
    nombre_archivo: str,
) -> dict:
    """
    Lee un archivo DAT de extracción masiva Transbank.

    No guarda información en la base de datos.

    Separa:
    - Ventas.
    - Ajustes.
    - Servicios.

    Además:
    - Calcula SHA-256 del archivo.
    - Calcula huellas individuales de servicios.
    - Identifica ocurrencias de registros idénticos.
    - Conserva la fila original y su número de línea.
    - Permite extracciones válidas sin movimientos.
    """

    if not nombre_archivo:
        raise ErrorImportacionTransbank(
            "No se recibió el nombre del archivo."
        )

    if Path(nombre_archivo).suffix.lower() != ".dat":
        raise ErrorImportacionTransbank(
            "El archivo Transbank debe tener extensión .dat."
        )

    if not contenido:
        raise ErrorImportacionTransbank(
            "El archivo está vacío."
        )

    hash_archivo = calcular_sha256(contenido)

    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            texto = contenido.decode("cp1252")
        except UnicodeDecodeError:
            raise ErrorImportacionTransbank(
                "No se reconoce la codificación del archivo."
            )

    lineas = texto.splitlines()

    indice_encabezado = next(
        (
            i
            for i, linea in enumerate(lineas)
            if linea.startswith("Tipo de movimiento;")
        ),
        None,
    )

    if indice_encabezado is None:
        raise ErrorImportacionTransbank(
            "No se encontró la tabla de movimientos Transbank."
        )

    lector = csv.DictReader(
        lineas[indice_encabezado:],
        delimiter=";",
    )

    columnas = lector.fieldnames or []

    if len(columnas) != 44:
        raise ErrorImportacionTransbank(
            f"Se esperaban 44 columnas y se encontraron {len(columnas)}."
        )

    ventas = []
    ajustes = []
    servicios = []
    observaciones = []

    # Control de ocurrencias de servicios idénticos
    # dentro del mismo archivo.
    ocurrencias_servicio = {}

    for numero_fila, fila in enumerate(lector, start=1):

        if not fila or not fila.get("Tipo de movimiento"):
            continue

        # Validar cantidad de columnas.
        if None in fila:
            observaciones.append(
                f"Registro {numero_fila}: cantidad de columnas incorrecta."
            )
            continue

        # Conservar los valores originales antes de convertirlos.
        fila_original = dict(fila)

        # Número real de línea dentro del archivo DAT.
        # Se considera que el encabezado está en una línea anterior.
        numero_fila_archivo = (
            indice_encabezado + numero_fila + 1
        )

        registro = {}

        for columna, valor in fila.items():

            valor = valor.strip() if valor else ""

            if columna in COLUMNAS_MONTO:
                registro[columna] = convertir_decimal(valor)

            elif columna in COLUMNAS_FECHA:
                registro[columna] = convertir_fecha(valor)

            else:
                registro[columna] = (
                    None if valor in ("", "N/A") else valor
                )

        tipo = registro.get("Tipo de movimiento")

        if tipo == "Venta":

            clasificacion = identificar_tipo_venta(registro)

            registro["clasificacion_gh"] = clasificacion

            if clasificacion == "VENTA":
                ventas.append(registro)
            else:
                ajustes.append(registro)

        elif tipo == "Servicio":

            registro["clasificacion_gh"] = "SERVICIO"

            # Huella del registro original, sin modificar
            # sus importes, fechas ni descripciones.
            huella = calcular_huella_registro(
                fila_original
            )

            # Contar cuántas veces aparece la misma huella
            # dentro de este archivo.
            ocurrencias_servicio[huella] = (
                ocurrencias_servicio.get(huella, 0) + 1
            )

            registro["huella_registro"] = huella

            registro["numero_ocurrencia"] = (
                ocurrencias_servicio[huella]
            )

            registro["numero_fila"] = numero_fila_archivo

            # Copia de los datos originales para auditoría.
            registro["datos_originales"] = fila_original

            servicios.append(registro)

        else:

            observaciones.append(
                f"Registro {numero_fila}: tipo desconocido ({tipo})."
            )

    # Una extracción sin movimientos puede ser válida.

    cero = Decimal("0")

    total_ventas = sum(
        (
            r["Monto venta valido para abono (+)"]
            for r in ventas
        ),
        cero,
    )

    total_comisiones = sum(
        (
            r["Comision Transbank (-)"]
            for r in ventas
        ),
        cero,
    )

    total_iva_comisiones = sum(
        (
            r["IVA comision Transbank (-)"]
            for r in ventas
        ),
        cero,
    )

    total_abonos_ventas = sum(
        (
            r["Total abono (=)"]
            for r in ventas
        ),
        cero,
    )

    total_ajustes = sum(
        (
            r["Total abono (=)"]
            for r in ajustes
        ),
        cero,
    )

    total_servicios = sum(
        (
            r["Monto cobro por servicio (-)"]
            for r in servicios
        ),
        cero,
    )

    total_iva_servicios = sum(
        (
            r["IVA cobro por servicio (-)"]
            for r in servicios
        ),
        cero,
    )

    return {
        "nombre_archivo": nombre_archivo,
        "sha256": hash_archivo,
        "total_columnas": len(columnas),

        "total_registros": (
            len(ventas) + len(ajustes) + len(servicios)
        ),

        "cantidad_ventas": len(ventas),
        "cantidad_ajustes": len(ajustes),
        "cantidad_servicios": len(servicios),

        "total_ventas": total_ventas,
        "total_comisiones": total_comisiones,
        "total_iva_comisiones": total_iva_comisiones,
        "total_abonos_ventas": total_abonos_ventas,

        "total_ajustes": total_ajustes,

        "total_cobros_servicios": total_servicios,
        "total_iva_servicios": total_iva_servicios,

        "ventas": ventas,
        "ajustes": ajustes,
        "servicios": servicios,
        "observaciones": observaciones,
    }
