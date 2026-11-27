
import hashlib
import json
import re
import unicodedata

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from io import BytesIO
from pathlib import Path

import pandas as pd


class ErrorImportacionSantander(Exception):
    """Error controlado durante la lectura de cartolas Santander."""


NOMBRE_HOJA = "Cartola Historica CtaCte"

COLUMNAS_REQUERIDAS = {
    "MONTO",
    "DESCRIPCIONMOVIMIENTO",
    "FECHA",
    "NDOCUMENTO",
    "SUCURSAL",
    "CARGOABONO",
}


def normalizar_columna(valor):
    """Normaliza nombres de columnas y textos de identificación."""
    texto = unicodedata.normalize("NFKD", str(valor))
    texto = "".join(
        c for c in texto if not unicodedata.combining(c)
    )
    return re.sub(r"[^A-Z0-9]", "", texto.upper())


def valor_texto(valor):
    """Convierte un valor Excel en texto limpio o None."""
    if valor is None or pd.isna(valor):
        return None

    texto = str(valor).strip()

    if texto.lower() in ("", "nan", "none", "nat", "n/a"):
        return None

    return texto


def convertir_fecha(valor):
    """Convierte una fecha de Excel a datetime.date."""
    if valor is None or pd.isna(valor):
        raise ErrorImportacionSantander("Fecha vacía.")

    try:
        fecha = pd.to_datetime(
            valor,
            dayfirst=True,
            errors="raise",
        )
        return fecha.date()

    except Exception:
        raise ErrorImportacionSantander(
            f"Fecha no válida: {valor}"
        )


def convertir_monto(valor):
    """
    Convierte montos Excel a Decimal.

    Los valores numéricos de Excel se conservan como números.
    Los textos se interpretan usando formato chileno:
    1.234.567,89
    """
    if valor is None or pd.isna(valor):
        raise ErrorImportacionSantander("Monto vacío.")

    try:
        if isinstance(valor, (int, float, Decimal)):
            monto = Decimal(str(valor))

        else:
            texto = str(valor).strip()
            texto = texto.replace("$", "").replace(" ", "")

            if "." in texto and "," in texto:
                texto = texto.replace(".", "").replace(",", ".")

            elif "," in texto:
                texto = texto.replace(",", ".")

            monto = Decimal(texto)

        return abs(
            monto.quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )
        )

    except (InvalidOperation, ValueError):
        raise ErrorImportacionSantander(
            f"Monto no válido: {valor}"
        )


def normalizar_cargo_abono(valor):
    """Normaliza el indicador bancario de cargo o abono."""
    texto = str(valor or "").strip().upper()

    if texto in ("A", "ABONO", "ABONOS"):
        return "A"

    if texto in ("C", "CARGO", "CARGOS"):
        return "C"

    raise ErrorImportacionSantander(
        f"Tipo cargo/abono no reconocido: {valor}"
    )


def calcular_sha256(contenido):
    """Calcula la huella SHA-256 del archivo completo."""
    return hashlib.sha256(contenido).hexdigest()


def calcular_huella_registro(registro):
    """
    Calcula una huella estable para identificar un movimiento.

    No incluye número de fila ni número de ocurrencia.
    Las repeticiones legítimas se distinguen mediante
    numero_ocurrencia.
    """
    datos = {
        "fecha": registro["fecha_movimiento"].isoformat(),
        "descripcion": registro["descripcion_original"],
        "documento": registro["numero_documento"],
        "sucursal": registro["sucursal"],
        "monto": str(registro["monto"]),
        "cargo_abono": registro["cargo_abono"],
    }

    contenido = json.dumps(
        datos,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        contenido.encode("utf-8")
    ).hexdigest()


def detectar_fin_detalle(fila):
    """
    Detecta si una fila marca el término del detalle bancario.

    Las secciones posteriores, como resumen de comisiones
    y saldos diarios, no son movimientos individuales.
    """
    textos_fila = [
        normalizar_columna(valor)
        for valor in fila.tolist()
        if valor is not None and not pd.isna(valor)
    ]

    return any(
        "RESUMENCOMISIONES" in texto
        or "SALDOSDIARIOS" in texto
        for texto in textos_fila
    )


def leer_archivo_santander(contenido, nombre_archivo):
    """
    Lee una cartola histórica Santander XLSX.

    No consulta ni modifica la base de datos.

    Devuelve:
    - Movimientos válidos.
    - Filas observadas con errores.
    - Huella SHA-256 del archivo.
    - Huella individual de cada movimiento.
    - Número de ocurrencia para movimientos repetidos.
    - Totales de cargos y abonos.
    """

    # --------------------------------------------------
    # 1. Validaciones iniciales
    # --------------------------------------------------

    if not nombre_archivo:
        raise ErrorImportacionSantander(
            "No se recibió el nombre del archivo."
        )

    if Path(nombre_archivo).suffix.lower() != ".xlsx":
        raise ErrorImportacionSantander(
            "La cartola Santander debe ser un archivo .xlsx."
        )

    if not contenido:
        raise ErrorImportacionSantander(
            "El archivo está vacío."
        )

    sha256 = calcular_sha256(contenido)

    # --------------------------------------------------
    # 2. Lectura del Excel
    # --------------------------------------------------

    try:
        df = pd.read_excel(
            BytesIO(contenido),
            sheet_name=NOMBRE_HOJA,
            header=None,
            dtype=object,
            engine="openpyxl",
        )

    except ValueError:
        raise ErrorImportacionSantander(
            f"No se encontró la hoja '{NOMBRE_HOJA}'."
        )

    except Exception as error:
        raise ErrorImportacionSantander(
            f"No fue posible leer el Excel: {error}"
        )

    # --------------------------------------------------
    # 3. Identificación de encabezados
    # --------------------------------------------------

    indice_encabezado = None

    for indice, fila in df.iterrows():

        columnas = {
            normalizar_columna(valor)
            for valor in fila.tolist()
            if valor is not None and not pd.isna(valor)
        }

        if COLUMNAS_REQUERIDAS.issubset(columnas):
            indice_encabezado = indice
            break

    if indice_encabezado is None:
        raise ErrorImportacionSantander(
            "No se encontró una fila con todas las columnas requeridas."
        )

    encabezados = [
        normalizar_columna(valor)
        for valor in df.iloc[indice_encabezado].tolist()
    ]

    df_datos = df.iloc[indice_encabezado + 1:].copy()
    df_datos.columns = encabezados

    # --------------------------------------------------
    # 4. Preparación de movimientos
    # --------------------------------------------------

    movimientos = []
    observaciones = []
    ocurrencias = {}

    # --------------------------------------------------
    # 5. Procesamiento del detalle bancario
    # --------------------------------------------------

    for indice, fila in df_datos.iterrows():

        numero_fila = int(indice) + 1

        # Detener lectura al llegar a secciones de resumen.
        # No importar comisiones resumidas ni saldos diarios.
        if detectar_fin_detalle(fila):
            break

        valores = {
            columna: fila.get(columna)
            for columna in COLUMNAS_REQUERIDAS
        }

        # Ignorar filas completamente vacías.
        if all(
            valor is None or pd.isna(valor)
            for valor in valores.values()
        ):
            continue

        try:
            # ------------------------------------------
            # 5.1. Validación y conversión
            # ------------------------------------------

            fecha = convertir_fecha(
                valores["FECHA"]
            )

            monto_abs = convertir_monto(
                valores["MONTO"]
            )

            cargo_abono = normalizar_cargo_abono(
                valores["CARGOABONO"]
            )

            descripcion = valor_texto(
                valores["DESCRIPCIONMOVIMIENTO"]
            )

            if not descripcion:
                raise ErrorImportacionSantander(
                    "Descripción del movimiento vacía."
                )

            numero_documento = valor_texto(
                valores["NDOCUMENTO"]
            )

            sucursal = valor_texto(
                valores["SUCURSAL"]
            )

            # ------------------------------------------
            # 5.2. Determinación de montos
            # ------------------------------------------

            monto = (
                monto_abs
                if cargo_abono == "A"
                else -monto_abs
            )

            # ------------------------------------------
            # 5.3. Construcción del movimiento
            # ------------------------------------------

            registro = {
                "fecha_movimiento": fecha,
                "descripcion_original": descripcion,
                "numero_documento": numero_documento,
                "sucursal": sucursal,
                "tipo_movimiento": (
                    "ABONO" if cargo_abono == "A" else "CARGO"
                ),
                "monto": monto,
                "cargo_abono": cargo_abono,
                "monto_abono": (
                    monto_abs if cargo_abono == "A" else None
                ),
                "monto_cargo": (
                    monto_abs if cargo_abono == "C" else None
                ),
                "saldo_diario": None,
                "rut_pagador_detectado": None,
                "nombre_pagador_detectado": None,
                "numero_fila": numero_fila,
            }

            # ------------------------------------------
            # 5.4. Identificación de repeticiones
            # ------------------------------------------

            huella = calcular_huella_registro(registro)

            ocurrencias[huella] = (
                ocurrencias.get(huella, 0) + 1
            )

            registro["huella_registro"] = huella
            registro["numero_ocurrencia"] = ocurrencias[huella]

            movimientos.append(registro)

        except ErrorImportacionSantander as error:

            observaciones.append({
                "numero_fila": numero_fila,
                "motivo": str(error),
            })

        except Exception as error:

            observaciones.append({
                "numero_fila": numero_fila,
                "motivo": f"Error inesperado: {error}",
            })

    # --------------------------------------------------
    # 6. Cálculo de totales
    # --------------------------------------------------

    total_abonos = sum(
        (
            movimiento["monto_abono"]
            for movimiento in movimientos
            if movimiento["monto_abono"] is not None
        ),
        Decimal("0.00"),
    )

    total_cargos = sum(
        (
            movimiento["monto_cargo"]
            for movimiento in movimientos
            if movimiento["monto_cargo"] is not None
        ),
        Decimal("0.00"),
    )

    cantidad_abonos = sum(
        1
        for movimiento in movimientos
        if movimiento["cargo_abono"] == "A"
    )

    cantidad_cargos = sum(
        1
        for movimiento in movimientos
        if movimiento["cargo_abono"] == "C"
    )

    # --------------------------------------------------
    # 7. Resultado de lectura
    # --------------------------------------------------

    return {
        "nombre_archivo": nombre_archivo,
        "sha256": sha256,
        "total_registros": len(movimientos),
        "cantidad_abonos": cantidad_abonos,
        "cantidad_cargos": cantidad_cargos,
        "total_abonos": total_abonos,
        "total_cargos": total_cargos,
        "cantidad_observaciones": len(observaciones),
        "movimientos": movimientos,
        "observaciones": observaciones,
    }
