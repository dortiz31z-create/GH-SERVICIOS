
import { useEffect, useState } from 'react'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const colores = {
  fondo: '#f5f7fb',
  tarjeta: '#ffffff',
  texto: '#172033',
  secundario: '#64748b',
  borde: '#e2e8f0',
  azul: '#2563eb',
  verde: '#15803d',
  rojo: '#b91c1c',
  naranja: '#b45309',
  gris: '#94a3b8',
}

const formatoCLP = (valor) =>
  new Intl.NumberFormat('es-CL', {
    style: 'currency',
    currency: 'CLP',
    maximumFractionDigits: 0,
  }).format(Number(valor ?? 0))

const formatoFecha = (fecha) => {
  if (!fecha) return '—'

  const [anio, mes, dia] = String(fecha).slice(0, 10).split('-')
  return dia && mes && anio ? `${dia}/${mes}/${anio}` : '—'
}

async function leerRespuesta(response) {
  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(
      data.detail || data.mensaje || 'Ocurrió un error en la solicitud.'
    )
  }

  return data
}

const panel = {
  background: colores.tarjeta,
  border: `1px solid ${colores.borde}`,
  borderRadius: 12,
  padding: 20,
  minWidth: 0,
}

const boton = {
  border: 'none',
  borderRadius: 8,
  padding: '11px 16px',
  fontWeight: 650,
  cursor: 'pointer',
  fontSize: 13,
}

const campo = {
  width: '100%',
  boxSizing: 'border-box',
  border: `1px solid ${colores.borde}`,
  borderRadius: 8,
  padding: '11px 12px',
  background: '#ffffff',
  color: colores.texto,
  fontSize: 13,
}

function BancosView() {
  const [cuentas, setCuentas] = useState([])
  const [cuentaId, setCuentaId] = useState('')
  const [archivo, setArchivo] = useState(null)
  const [previsualizacion, setPrevisualizacion] = useState(null)
  const [importaciones, setImportaciones] = useState([])

  const [cargando, setCargando] = useState(true)
  const [procesando, setProcesando] = useState(false)
  const [error, setError] = useState('')
  const [mensaje, setMensaje] = useState('')

  useEffect(() => {
    cargarCuentas()
  }, [])

  useEffect(() => {
    if (cuentaId) {
      cargarImportaciones(cuentaId)
    } else {
      setImportaciones([])
    }
  }, [cuentaId])

  async function cargarCuentas() {
    setCargando(true)
    setError('')

    try {
      const response = await fetch(`${API_URL}/api/bancos/cuentas`)
      const data = await leerRespuesta(response)

      setCuentas(data)

      if (data.length > 0) {
        setCuentaId(String(data[0].id))
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setCargando(false)
    }
  }

  async function cargarImportaciones(id = cuentaId) {
    if (!id) return

    try {
      const response = await fetch(
        `${API_URL}/api/bancos/importaciones?cuenta_bancaria_gh_id=${id}`
      )

      const data = await leerRespuesta(response)
      setImportaciones(data)
    } catch (err) {
      setError(err.message)
    }
  }

  function seleccionarArchivo(event) {
    const seleccionado = event.target.files?.[0] || null

    setArchivo(seleccionado)
    setPrevisualizacion(null)
    setMensaje('')
    setError('')
  }

  async function previsualizarArchivo() {
    if (!cuentaId || !archivo) {
      setError('Selecciona una cuenta bancaria y un archivo Excel.')
      return
    }

    setProcesando(true)
    setError('')
    setMensaje('')
    setPrevisualizacion(null)

    try {
      const formulario = new FormData()

      formulario.append('cuenta_bancaria_gh_id', cuentaId)
      formulario.append('archivo', archivo)

      const response = await fetch(
        `${API_URL}/api/santander/previsualizar`,
        {
          method: 'POST',
          body: formulario,
        }
      )

      const data = await leerRespuesta(response)

      setPrevisualizacion(data)

      if (data.archivo_duplicado) {
        setMensaje(
          'Este archivo ya fue importado anteriormente. No debes volver a importarlo.'
        )
      } else if (data.cantidad_observaciones > 0) {
        setMensaje(
          'La cartola contiene observaciones. Revisa los detalles antes de continuar.'
        )
      } else {
        setMensaje(
          'Previsualización completada. Revisa los movimientos antes de importar.'
        )
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setProcesando(false)
    }
  }

  async function importarArchivo() {
    if (!archivo || !previsualizacion || !cuentaId) return

    if (
      previsualizacion.archivo_duplicado ||
      previsualizacion.cantidad_observaciones > 0
    ) {
      setError('La importación está bloqueada. Revisa el resultado de la previsualización.')
      return
    }

    const confirmado = window.confirm(
      `¿Confirmas la importación de ${previsualizacion.total_registros} movimientos de ${previsualizacion.nombre_archivo}?`
    )

    if (!confirmado) return

    setProcesando(true)
    setError('')
    setMensaje('')

    try {
      const formulario = new FormData()

      formulario.append('cuenta_bancaria_gh_id', cuentaId)
      formulario.append('archivo', archivo)

      const response = await fetch(
        `${API_URL}/api/santander/importar`,
        {
          method: 'POST',
          body: formulario,
        }
      )

      const data = await leerRespuesta(response)

      setMensaje(
        `${data.mensaje} Importados: ${data.movimientos_importados}. Omitidos: ${data.movimientos_existentes_omitidos}.`
      )

      setArchivo(null)
      setPrevisualizacion(null)

      const selector = document.getElementById('archivo-cartola')
      if (selector) selector.value = ''

      await cargarImportaciones(cuentaId)
    } catch (err) {
      setError(err.message)
    } finally {
      setProcesando(false)
    }
  }

  function limpiarFormulario() {
    setArchivo(null)
    setPrevisualizacion(null)
    setMensaje('')
    setError('')

    const selector = document.getElementById('archivo-cartola')
    if (selector) selector.value = ''
  }

  const cuentaSeleccionada = cuentas.find(
    (cuenta) => String(cuenta.id) === String(cuentaId)
  )

  const totalImportado = importaciones.reduce(
    (total, item) => total + Number(item.cantidad_registros || 0),
    0
  )

  const importacionBloqueada =
    !previsualizacion ||
    previsualizacion.archivo_duplicado ||
    previsualizacion.cantidad_observaciones > 0

  const textoBotonImportacion = !previsualizacion
    ? 'Confirmar importación'
    : previsualizacion.archivo_duplicado
      ? 'Archivo ya importado'
      : previsualizacion.cantidad_observaciones > 0
        ? 'Importación bloqueada'
        : 'Confirmar importación'

  if (cargando) {
    return <div style={panel}>Cargando información bancaria...</div>
  }

  return (
    <div style={{ display: 'grid', gap: 20, color: colores.texto }}>

      {/* ENCABEZADO */}

      <div>
        <h2 style={{ margin: 0, fontSize: 23 }}>
          Administración bancaria
        </h2>

        <p style={{
          color: colores.secundario,
          fontSize: 13,
          marginTop: 7,
        }}>
          Gestión de cuentas, importación de cartolas e historial bancario.
        </p>
      </div>

      {/* INDICADORES */}

      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))',
        gap: 15,
      }}>
        <div style={panel}>
          <div style={{ color: colores.secundario, fontSize: 12 }}>
            Cuentas bancarias activas
          </div>

          <div style={{ fontSize: 27, fontWeight: 750, marginTop: 8 }}>
            {cuentas.length}
          </div>
        </div>

        <div style={panel}>
          <div style={{ color: colores.secundario, fontSize: 12 }}>
            Cartolas importadas
          </div>

          <div style={{ fontSize: 27, fontWeight: 750, marginTop: 8 }}>
            {importaciones.length}
          </div>
        </div>

        <div style={panel}>
          <div style={{ color: colores.secundario, fontSize: 12 }}>
            Movimientos históricos
          </div>

          <div style={{ fontSize: 27, fontWeight: 750, marginTop: 8 }}>
            {totalImportado.toLocaleString('es-CL')}
          </div>
        </div>
      </div>

      {/* CUENTA BANCARIA */}

      <section style={panel}>
        <h3 style={{ margin: '0 0 16px', fontSize: 16 }}>
          Cuenta bancaria
        </h3>

        {cuentas.length === 0 ? (
          <p>No hay cuentas bancarias activas registradas.</p>
        ) : (
          <>
            <label style={{
              display: 'block',
              fontSize: 12,
              fontWeight: 650,
              marginBottom: 8,
            }}>
              Seleccionar cuenta
            </label>

            <select
              value={cuentaId}
              onChange={(event) => {
                setCuentaId(event.target.value)
                setArchivo(null)
                setPrevisualizacion(null)
                setMensaje('')
                setError('')

                const selector = document.getElementById('archivo-cartola')
                if (selector) selector.value = ''
              }}
              style={{ ...campo, maxWidth: 550 }}
            >
              {cuentas.map((cuenta) => (
                <option key={cuenta.id} value={cuenta.id}>
                  {cuenta.banco} · {cuenta.numero_cuenta}
                </option>
              ))}
            </select>

            {cuentaSeleccionada && (
              <div style={{
                marginTop: 16,
                padding: 15,
                background: '#f8fafc',
                borderRadius: 9,
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
                gap: 12,
                fontSize: 12,
              }}>
                <div>
                  <strong>Banco</strong>
                  <div>{cuentaSeleccionada.banco}</div>
                </div>

                <div>
                  <strong>Tipo de cuenta</strong>
                  <div>{cuentaSeleccionada.tipo_cuenta || '—'}</div>
                </div>

                <div>
                  <strong>Moneda</strong>
                  <div>{cuentaSeleccionada.moneda}</div>
                </div>

                <div>
                  <strong>Titular</strong>
                  <div>{cuentaSeleccionada.titular || '—'}</div>
                </div>
              </div>
            )}
          </>
        )}
      </section>

      {/* IMPORTAR CARTOLA */}

      <section style={panel}>
        <h3 style={{ margin: '0 0 6px', fontSize: 16 }}>
          Importar cartola bancaria
        </h3>

        <p style={{
          color: colores.secundario,
          fontSize: 12,
          margin: '0 0 18px',
        }}>
          Selecciona el archivo Excel, revisa la previsualización y confirma
          manualmente la importación.
        </p>

        <label style={{
          display: 'block',
          fontSize: 12,
          fontWeight: 650,
          marginBottom: 8,
        }}>
          Archivo de cartola Santander (.xlsx)
        </label>

        <input
          id="archivo-cartola"
          type="file"
          accept=".xlsx"
          onChange={seleccionarArchivo}
          style={{ ...campo, maxWidth: 600 }}
          disabled={procesando}
        />

        {archivo && (
          <div style={{
            marginTop: 10,
            color: colores.secundario,
            fontSize: 12,
          }}>
            Archivo seleccionado: <strong>{archivo.name}</strong>
          </div>
        )}

        <div style={{
          display: 'flex',
          flexWrap: 'wrap',
          gap: 10,
          marginTop: 18,
        }}>
          <button
            type="button"
            onClick={previsualizarArchivo}
            disabled={!archivo || !cuentaId || procesando}
            style={{
              ...boton,
              background: colores.azul,
              color: '#fff',
              opacity: !archivo || procesando ? 0.55 : 1,
              cursor: !archivo || procesando ? 'not-allowed' : 'pointer',
            }}
          >
            {procesando ? 'Procesando...' : 'Previsualizar cartola'}
          </button>

          <button
            type="button"
            onClick={limpiarFormulario}
            disabled={procesando}
            style={{
              ...boton,
              background: '#f1f5f9',
              color: colores.texto,
              cursor: procesando ? 'not-allowed' : 'pointer',
            }}
          >
            Limpiar
          </button>
        </div>

        {error && (
          <div style={{
            marginTop: 16,
            padding: 12,
            background: '#fef2f2',
            color: colores.rojo,
            borderRadius: 8,
            fontSize: 13,
          }}>
            {error}
          </div>
        )}

        {mensaje && (
          <div style={{
            marginTop: 16,
            padding: 12,
            background: '#eff6ff',
            color: '#1d4ed8',
            borderRadius: 8,
            fontSize: 13,
          }}>
            {mensaje}
          </div>
        )}
      </section>

      {/* PREVISUALIZACIÓN */}

      {previsualizacion && (
        <section style={panel}>
          <h3 style={{ margin: '0 0 16px', fontSize: 16 }}>
            Resultado de la previsualización
          </h3>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(145px, 1fr))',
            gap: 12,
          }}>
            {[
              ['Total movimientos', previsualizacion.total_registros],
              ['Abonos', previsualizacion.cantidad_abonos],
              ['Cargos', previsualizacion.cantidad_cargos],
              ['Movimientos nuevos', previsualizacion.movimientos_nuevos],
              ['Movimientos existentes', previsualizacion.movimientos_existentes],
              ['Observaciones', previsualizacion.cantidad_observaciones],
            ].map(([titulo, valor]) => (
              <div
                key={titulo}
                style={{
                  padding: 13,
                  background: '#f8fafc',
                  borderRadius: 8,
                }}
              >
                <div style={{ fontSize: 11, color: colores.secundario }}>
                  {titulo}
                </div>

                <div style={{
                  fontSize: 21,
                  fontWeight: 750,
                  marginTop: 5,
                }}>
                  {Number(valor || 0).toLocaleString('es-CL')}
                </div>
              </div>
            ))}
          </div>

          <div style={{
            marginTop: 18,
            display: 'grid',
            gap: 8,
            fontSize: 12,
            overflowWrap: 'anywhere',
          }}>
            <div>
              <strong>Archivo:</strong> {previsualizacion.nombre_archivo}
            </div>

            <div>
              <strong>SHA-256:</strong> {previsualizacion.sha256}
            </div>

            <div>
              <strong>Abonos:</strong> {formatoCLP(previsualizacion.total_abonos)}
            </div>

            <div>
              <strong>Cargos:</strong> {formatoCLP(previsualizacion.total_cargos)}
            </div>

            <div>
              <strong>Archivo duplicado:</strong>{' '}
              {previsualizacion.archivo_duplicado ? 'Sí' : 'No'}
            </div>
          </div>

          {previsualizacion.observaciones?.length > 0 && (
            <div style={{ marginTop: 18 }}>
              <h4>Observaciones</h4>

              {previsualizacion.observaciones.map((item, index) => (
                <div key={index} style={{ fontSize: 12, marginBottom: 6 }}>
                  Fila {item.numero_fila}: {item.motivo}
                </div>
              ))}
            </div>
          )}

          <div style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: 12,
            marginTop: 20,
          }}>
            <span style={{
              fontSize: 12,
              color: colores.secundario,
            }}>
              Revisa los movimientos antes de confirmar.
            </span>

            <button
              type="button"
              onClick={importarArchivo}
              disabled={procesando || importacionBloqueada}
              style={{
                ...boton,
                background: importacionBloqueada
                  ? colores.gris
                  : colores.verde,
                color: '#fff',
                opacity: procesando ? 0.6 : 1,
                cursor:
                  procesando || importacionBloqueada
                    ? 'not-allowed'
                    : 'pointer',
              }}
            >
              {procesando ? 'Procesando...' : textoBotonImportacion}
            </button>
          </div>

          <div style={{
            marginTop: 18,
            overflowX: 'auto',
          }}>
            <table style={{
              width: '100%',
              borderCollapse: 'collapse',
              fontSize: 12,
              minWidth: 750,
            }}>
              <thead>
                <tr style={{
                  background: '#f8fafc',
                  textAlign: 'left',
                }}>
                  {[
                    'Fila',
                    'Fecha',
                    'Descripción',
                    'Documento',
                    'Tipo',
                    'Monto',
                    'Ocurrencia',
                    'Estado',
                  ].map((titulo) => (
                    <th
                      key={titulo}
                      style={{
                        padding: 11,
                        borderBottom: `1px solid ${colores.borde}`,
                      }}
                    >
                      {titulo}
                    </th>
                  ))}
                </tr>
              </thead>

              <tbody>
                {previsualizacion.movimientos?.map((movimiento, index) => (
                  <tr key={`${movimiento.numero_fila}-${index}`}>
                    <td style={{
                      padding: 10,
                      borderBottom: `1px solid ${colores.borde}`,
                    }}>
                      {movimiento.numero_fila}
                    </td>

                    <td style={{
                      padding: 10,
                      borderBottom: `1px solid ${colores.borde}`,
                      whiteSpace: 'nowrap',
                    }}>
                      {formatoFecha(movimiento.fecha_movimiento)}
                    </td>

                    <td style={{
                      padding: 10,
                      borderBottom: `1px solid ${colores.borde}`,
                      minWidth: 220,
                    }}>
                      {movimiento.descripcion_original}
                    </td>

                    <td style={{
                      padding: 10,
                      borderBottom: `1px solid ${colores.borde}`,
                    }}>
                      {movimiento.numero_documento || '—'}
                    </td>

                    <td style={{
                      padding: 10,
                      borderBottom: `1px solid ${colores.borde}`,
                    }}>
                      {movimiento.cargo_abono}
                    </td>

                    <td style={{
                      padding: 10,
                      borderBottom: `1px solid ${colores.borde}`,
                      whiteSpace: 'nowrap',
                    }}>
                      {formatoCLP(movimiento.monto)}
                    </td>

                    <td style={{
                      padding: 10,
                      borderBottom: `1px solid ${colores.borde}`,
                    }}>
                      {movimiento.numero_ocurrencia_archivo}
                    </td>

                    <td style={{
                      padding: 10,
                      borderBottom: `1px solid ${colores.borde}`,
                    }}>
                      <span style={{
                        color: movimiento.estado === 'NUEVO'
                          ? colores.verde
                          : colores.naranja,
                        fontWeight: 700,
                      }}>
                        {movimiento.estado}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* HISTORIAL */}

      <section style={panel}>
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: 12,
          flexWrap: 'wrap',
          marginBottom: 16,
        }}>
          <div>
            <h3 style={{ margin: 0, fontSize: 16 }}>
              Historial de importaciones
            </h3>

            <p style={{
              color: colores.secundario,
              fontSize: 12,
              margin: '5px 0 0',
            }}>
              Cartolas registradas para la cuenta seleccionada.
            </p>
          </div>

          <button
            type="button"
            onClick={() => cargarImportaciones()}
            style={{
              ...boton,
              background: '#f1f5f9',
              color: colores.texto,
            }}
          >
            Actualizar historial
          </button>
        </div>

        <div style={{ overflowX: 'auto' }}>
          <table style={{
            width: '100%',
            borderCollapse: 'collapse',
            minWidth: 650,
            fontSize: 12,
          }}>
            <thead>
              <tr style={{
                background: '#f8fafc',
                textAlign: 'left',
              }}>
                {[
                  'ID',
                  'Archivo',
                  'Desde',
                  'Hasta',
                  'Movimientos',
                  'Estado',
                ].map((titulo) => (
                  <th
                    key={titulo}
                    style={{
                      padding: 12,
                      borderBottom: `1px solid ${colores.borde}`,
                    }}
                  >
                    {titulo}
                  </th>
                ))}
              </tr>
            </thead>

            <tbody>
              {importaciones.map((item) => (
                <tr key={item.id}>
                  <td style={{
                    padding: 12,
                    borderBottom: `1px solid ${colores.borde}`,
                  }}>
                    {item.id}
                  </td>

                  <td style={{
                    padding: 12,
                    borderBottom: `1px solid ${colores.borde}`,
                    minWidth: 250,
                  }}>
                    {item.nombre_archivo}
                  </td>

                  <td style={{
                    padding: 12,
                    borderBottom: `1px solid ${colores.borde}`,
                    whiteSpace: 'nowrap',
                  }}>
                    {formatoFecha(item.fecha_desde)}
                  </td>

                  <td style={{
                    padding: 12,
                    borderBottom: `1px solid ${colores.borde}`,
                    whiteSpace: 'nowrap',
                  }}>
                    {formatoFecha(item.fecha_hasta)}
                  </td>

                  <td style={{
                    padding: 12,
                    borderBottom: `1px solid ${colores.borde}`,
                  }}>
                    {Number(item.cantidad_registros).toLocaleString('es-CL')}
                  </td>

                  <td style={{
                    padding: 12,
                    borderBottom: `1px solid ${colores.borde}`,
                  }}>
                    <span style={{
                      color: item.estado === 'importada'
                        ? colores.verde
                        : colores.naranja,
                      fontWeight: 700,
                    }}>
                      {item.estado}
                    </span>
                  </td>
                </tr>
              ))}

              {importaciones.length === 0 && (
                <tr>
                  <td
                    colSpan="6"
                    style={{
                      padding: 25,
                      textAlign: 'center',
                      color: colores.secundario,
                    }}
                  >
                    No hay importaciones registradas para esta cuenta.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

    </div>
  )
}

export default BancosView
