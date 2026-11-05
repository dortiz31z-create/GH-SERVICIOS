import { useRef, useState } from 'react'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const formatoCLP = (valor) =>
  new Intl.NumberFormat('es-CL', {
    style: 'currency',
    currency: 'CLP',
    maximumFractionDigits: 0,
  }).format(Number(valor || 0))

const ui = {
  page: { padding: '30px 32px 50px', width: '100%', boxSizing: 'border-box', color: '#172033' },
  steps: { display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 14, marginBottom: 22 },
  step: { display: 'flex', alignItems: 'center', gap: 12, padding: '15px 17px', background: '#fff', border: '1px solid #e5e7eb', borderRadius: 10 },
  stepNumber: { width: 34, height: 34, flexShrink: 0, display: 'grid', placeItems: 'center', borderRadius: 9, background: '#eff6ff', color: '#2563eb', fontWeight: 800, fontSize: 13 },
  stepTitle: { fontSize: 13, fontWeight: 700, marginBottom: 3 },
  stepText: { fontSize: 11, color: '#64748b' },
  card: { background: '#fff', border: '1px solid #e2e8f0', borderRadius: 12, padding: 24, marginBottom: 20, boxShadow: '0 1px 2px rgba(15,23,42,.03)' },
  cardTitle: { margin: 0, fontSize: 16, fontWeight: 750, color: '#172033' },
  cardText: { margin: '6px 0 0', fontSize: 12, color: '#64748b', lineHeight: 1.6 },
  drop: { marginTop: 20, border: '2px dashed #cbd5e1', borderRadius: 11, background: '#f8fafc', padding: '30px 20px', textAlign: 'center', transition: 'all .15s ease' },
  dropActive: { borderColor: '#2563eb', background: '#eff6ff' },
  primary: { border: 0, borderRadius: 8, background: '#2563eb', color: '#fff', padding: '11px 17px', fontSize: 12, fontWeight: 700, cursor: 'pointer' },
  secondary: { border: '1px solid #cbd5e1', borderRadius: 8, background: '#fff', color: '#334155', padding: '10px 16px', fontSize: 12, fontWeight: 650, cursor: 'pointer' },
  disabled: { opacity: .5, cursor: 'not-allowed' },
  meta: { display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: 8, marginTop: 15 },
  pill: { display: 'inline-flex', alignItems: 'center', gap: 5, padding: '5px 9px', borderRadius: 20, background: '#f1f5f9', color: '#475569', fontSize: 10, fontWeight: 650 },
  selected: { display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap', marginTop: 15, padding: '12px 14px', border: '1px solid #bfdbfe', background: '#eff6ff', borderRadius: 9, fontSize: 12, color: '#1e40af' },
  alertError: { marginTop: 16, padding: 13, borderRadius: 8, border: '1px solid #fecaca', background: '#fef2f2', color: '#b91c1c', fontSize: 12 },
  alertSuccess: { padding: 13, borderRadius: 8, border: '1px solid #a7f3d0', background: '#ecfdf5', color: '#047857', fontSize: 12, marginBottom: 16 },
  alertWarning: { padding: 13, borderRadius: 8, border: '1px solid #fcd34d', background: '#fffbeb', color: '#92400e', fontSize: 12, marginBottom: 16, lineHeight: 1.5 },
  grid: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 14, marginBottom: 20 },
  metric: { background: '#fff', border: '1px solid #e2e8f0', borderRadius: 11, padding: 18 },
  metricLabel: { color: '#64748b', fontSize: 11, fontWeight: 600 },
  metricValue: { color: '#172033', fontSize: 25, fontWeight: 800, marginTop: 9 },
  row: { display: 'flex', justifyContent: 'space-between', gap: 12, padding: '12px 0', borderBottom: '1px solid #eef2f7', fontSize: 12 },
  twoCols: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 16 },
  small: { color: '#64748b', fontSize: 11, lineHeight: 1.6, overflowWrap: 'anywhere' },
}

function Indicador({ titulo, valor }) {
  return <div style={ui.metric}><div style={ui.metricLabel}>{titulo}</div><div style={ui.metricValue}>{valor ?? 0}</div></div>
}

export default function TransbankView() {
  const [archivo, setArchivo] = useState(null)
  const [resultado, setResultado] = useState(null)
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState('')
  const [arrastrando, setArrastrando] = useState(false)
  const inputRef = useRef(null)

  function procesarSeleccion(seleccionado) {
    setArchivo(null)
    setResultado(null)
    setError('')
    if (!seleccionado) return
    if (!seleccionado.name.toLowerCase().endsWith('.dat')) {
      setError('El archivo seleccionado debe tener extensión .dat.')
      if (inputRef.current) inputRef.current.value = ''
      return
    }
    setArchivo(seleccionado)
  }

  function seleccionarArchivo(event) {
    procesarSeleccion(event.target.files?.[0])
  }

  function soltarArchivo(event) {
    event.preventDefault()
    setArrastrando(false)
    procesarSeleccion(event.dataTransfer.files?.[0])
  }

  async function previsualizar() {
    if (!archivo) {
      setError('Selecciona un archivo Transbank antes de continuar.')
      return
    }
    setCargando(true)
    setError('')
    setResultado(null)
    try {
      const formulario = new FormData()
      formulario.append('archivo', archivo)
      const response = await fetch(`${API_URL}/api/transbank/previsualizar`, { method: 'POST', body: formulario })
      const data = await response.json()
      if (!response.ok) {
        throw new Error(typeof data.detail === 'string' ? data.detail : 'No fue posible procesar el archivo Transbank.')
      }
      setResultado(data)
    } catch (err) {
      setError(err.message || 'No se pudo conectar con el servidor.')
    } finally {
      setCargando(false)
    }
  }

  function limpiarPrevisualizacion() {
    setArchivo(null)
    setResultado(null)
    setError('')
    if (inputRef.current) inputRef.current.value = ''
  }

  return (
    <section style={ui.page}>
      <div style={ui.steps}>
        <div style={ui.step}><div style={ui.stepNumber}>01</div><div><div style={ui.stepTitle}>Importar archivo</div><div style={ui.stepText}>Selecciona el DAT descargado</div></div></div>
        <div style={ui.step}><div style={ui.stepNumber}>02</div><div><div style={ui.stepTitle}>Previsualizar datos</div><div style={ui.stepText}>Validar ventas, ajustes y cargos</div></div></div>
        <div style={ui.step}><div style={ui.stepNumber}>03</div><div><div style={ui.stepTitle}>Revisar información</div><div style={ui.stepText}>Analizar el resumen antes de continuar</div></div></div>
      </div>

      <div style={ui.card}>
        <div style={{ marginBottom: 18 }}>
          <h3 style={ui.cardTitle}>Importar archivo DAT</h3>
          <p style={ui.cardText}>Selecciona el archivo descargado desde Transbank. El sistema analizará su contenido sin guardar ni modificar información financiera.</p>
        </div>

        <div
          style={{ ...ui.drop, ...(arrastrando ? ui.dropActive : {}) }}
          onDragOver={(event) => { event.preventDefault(); setArrastrando(true) }}
          onDragLeave={() => setArrastrando(false)}
          onDrop={soltarArchivo}
        >
          <div style={{ fontSize: 30, color: '#2563eb', marginBottom: 8 }}>☁</div>
          <div style={{ fontSize: 14, fontWeight: 750, color: '#172033' }}>Arrastra aquí tu archivo DAT</div>
          <div style={{ margin: '6px 0 15px', fontSize: 12, color: '#64748b' }}>o selecciónalo desde tu equipo</div>
          <input ref={inputRef} id="archivo-transbank" type="file" accept=".dat" onChange={seleccionarArchivo} disabled={cargando} style={{ display: 'none' }} />
          <button type="button" style={{ ...ui.secondary, ...(cargando ? ui.disabled : {}) }} onClick={() => inputRef.current?.click()} disabled={cargando}>Seleccionar archivo</button>
          <div style={ui.meta}><span style={ui.pill}>Formato .DAT</span><span style={ui.pill}>Validación SHA-256</span><span style={ui.pill}>Solo previsualización</span></div>
        </div>

        {archivo && <div style={ui.selected}><span>✓ <strong>{archivo.name}</strong> · {(archivo.size / 1024).toFixed(1)} KB</span><button type="button" onClick={limpiarPrevisualizacion} disabled={cargando} style={{ border: 0, background: 'transparent', color: '#1d4ed8', cursor: 'pointer', fontWeight: 700 }}>Quitar</button></div>}

        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginTop: 18 }}>
          <button type="button" onClick={previsualizar} disabled={!archivo || cargando} style={{ ...ui.primary, ...(!archivo || cargando ? ui.disabled : {}) }}>{cargando ? 'Procesando archivo…' : 'Previsualizar archivo →'}</button>
          <button type="button" onClick={limpiarPrevisualizacion} disabled={cargando} style={{ ...ui.secondary, ...(cargando ? ui.disabled : {}) }}>Limpiar</button>
        </div>
        {cargando && <p style={{ ...ui.cardText, marginTop: 12 }}>Estamos leyendo y validando el archivo. No cierres esta pantalla.</p>}
        {error && <div style={ui.alertError}>{error}</div>}
      </div>

      {resultado && (
        <>
          <div style={ui.card}>
            <h3 style={ui.cardTitle}>Resultado de la previsualización</h3>
            <p style={ui.cardText}>{resultado.nombre_archivo}</p>
            {resultado.archivo_duplicado === true && <div style={{ ...ui.alertWarning, marginTop: 16 }}>Este archivo ya fue importado anteriormente. No se ha realizado ninguna modificación.</div>}
            {resultado.archivo_duplicado === false && <div style={{ ...ui.alertSuccess, marginTop: 16 }}>No se encontró una importación anterior con el mismo SHA-256. Esta comprobación no significa que el archivo haya sido guardado.</div>}
            {resultado.archivo_duplicado === null && <div style={{ ...ui.alertWarning, marginTop: 16 }}>No fue posible comprobar si el archivo está duplicado.</div>}
          </div>

          <div style={ui.grid}>
            <Indicador titulo="Total de registros" valor={resultado.total_registros} />
            <Indicador titulo="Ventas" valor={resultado.cantidad_ventas} />
            <Indicador titulo="Ajustes" valor={resultado.cantidad_ajustes} />
            <Indicador titulo="Servicios" valor={resultado.cantidad_servicios} />
          </div>

          <div style={ui.twoCols}>
            <div style={ui.card}>
              <h3 style={ui.cardTitle}>Ventas y abonos</h3>
              <div style={ui.row}><span>Total ventas</span><strong>{formatoCLP(resultado.total_ventas)}</strong></div>
              <div style={ui.row}><span>Comisiones</span><strong>{formatoCLP(resultado.total_comisiones)}</strong></div>
              <div style={ui.row}><span>IVA comisiones</span><strong>{formatoCLP(resultado.total_iva_comisiones)}</strong></div>
              <div style={ui.row}><span>Total abonos ventas</span><strong>{formatoCLP(resultado.total_abonos_ventas)}</strong></div>
            </div>
            <div style={ui.card}>
              <h3 style={ui.cardTitle}>Ajustes</h3>
              <div style={ui.row}><span>Total ajustes</span><strong>{formatoCLP(resultado.total_ajustes)}</strong></div>
            </div>
            <div style={ui.card}>
              <h3 style={ui.cardTitle}>Cargos por servicios</h3>
              <div style={ui.row}><span>Cobros servicios</span><strong>{formatoCLP(resultado.total_cobros_servicios)}</strong></div>
              <div style={ui.row}><span>IVA servicios</span><strong>{formatoCLP(resultado.total_iva_servicios)}</strong></div>
            </div>
          </div>

          {resultado.observaciones?.length > 0 && <div style={ui.card}>
            <h3 style={ui.cardTitle}>Observaciones del archivo</h3>
            <ul style={{ paddingLeft: 20, marginBottom: 0 }}>
              {resultado.observaciones.map((observacion, index) => <li key={index} style={{ marginBottom: 9, fontSize: 12, color: '#92400e' }}>{observacion}</li>)}
            </ul>
          </div>}

          <div style={ui.card}>
            <h3 style={ui.cardTitle}>Identificación y trazabilidad</h3>
            <p style={ui.small}>Nombre: {resultado.nombre_archivo}</p>
            <p style={ui.small}>SHA-256: {resultado.sha256}</p>
            <p style={ui.small}>Columnas detectadas: {resultado.total_columnas}</p>
            {resultado.importacion_existente_id != null && <p style={ui.small}>ID de importación anterior: {resultado.importacion_existente_id}</p>}
          </div>
          <div style={ui.alertWarning}><strong>Importante:</strong> esta pantalla realiza únicamente una previsualización. No guarda importaciones, no crea liquidaciones y no modifica pagos ni movimientos bancarios.</div>
        </>
      )}
    </section>
  )
}
