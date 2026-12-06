import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import {
  AlertTriangle,
  Car,
  LoaderCircle,
  Save,
  ShieldCheck,
  X,
  ChevronDown,
  ChevronUp,
  Search,
  Settings,
  Fuel,
  FileText,
} from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoSelect } from '../../components/formularios/CampoSelect'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { CampoAreaTexto } from '../../components/formularios/CampoAreaTexto'
import { mensajeDeError } from '../../services/errores'
import api from '../../services/api'
import { actualizarPoliza, crearPoliza } from '../../services/polizas'
import { actualizarVehiculo, listarMarcas, listarModelos, type VehiculoUpdatePayload, type CatalogoMarca, type CatalogoModelo } from '../../services/vehiculos'
import { diasEntre, estadoPoliza, formatearFechaCorta } from '../../lib/formato'
import type { Cliente } from '../../types/clientes'
import type { Poliza } from '../../types/polizas'
import type { Vehiculo } from '../../types/vehiculos'

const ANIO_ACTUAL = new Date().getFullYear()

type SeccionFicha =
  | 'identificacion'
  | 'motor-transmision'
  | 'interior-extras'
  | 'notas-tecnicas'
  | 'poliza'

interface SeccionEstado {
  identificacion: boolean
  'motor-transmision': boolean
  'interior-extras': boolean
  'notas-tecnicas': boolean
  poliza: boolean
}

const SECCIONES: { id: SeccionFicha; titulo: string; icono: React.ReactNode; descripcion: string }[] = [
  {
    id: 'identificacion',
    titulo: 'Identificación',
    icono: <Car className="h-4 w-4" />,
    descripcion: 'Datos básicos y catálogo de marca/modelo',
  },
  {
    id: 'motor-transmision',
    titulo: 'Motor y transmisión',
    icono: <Settings className="h-4 w-4" />,
    descripcion: 'Motor, cilindrada, potencia, transmisión y tracción',
  },
  {
    id: 'interior-extras',
    titulo: 'Interior y extras',
    icono: <Fuel className="h-4 w-4" />,
    descripcion: 'Combustible, color interior, puertas, kilometraje de servicio',
  },
  {
    id: 'notas-tecnicas',
    titulo: 'Notas técnicas',
    icono: <FileText className="h-4 w-4" />,
    descripcion: 'Observaciones adicionales para el taller',
  },
  {
    id: 'poliza',
    titulo: 'Póliza de seguro',
    icono: <ShieldCheck className="h-4 w-4" />,
    descripcion: 'Aseguradora, número, vigencia y cobertura (VEH-04)',
  },
]

interface Props {
  vehiculo: Vehiculo
  clientes: Cliente[]
  onCerrar: () => void
  onGuardado: (mensaje: string) => void
}

/**
 * Modal para corregir los datos de una unidad ya registrada. Usa el PUT
 * parcial del backend: solo viaja lo que el usuario confirma al guardar.
 * Incluye ficha técnica completa (Bloque 12) con catálogo de marca/modelo.
 */
export function EditarVehiculoModal({
  vehiculo,
  clientes,
  onCerrar,
  onGuardado,
}: Props) {
  // Estado básico
  const [clienteId, setClienteId] = useState(String(vehiculo.cliente_id))
  const [placas, setPlacas] = useState(vehiculo.placas)
  const [vin, setVin] = useState(vehiculo.vin ?? '')
  const [marca, setMarca] = useState(vehiculo.marca)
  const [modelo, setModelo] = useState(vehiculo.modelo)
  const [modeloId, setModeloId] = useState<string | null>(
    vehiculo.modelo_id ? String(vehiculo.modelo_id) : null,
  )
  const [version, setVersion] = useState(vehiculo.version ?? '')
  const [anio, setAnio] = useState(String(vehiculo.anio))
  const [color, setColor] = useState(vehiculo.color ?? '')

  // Ficha técnica - Identificación
  const [tipoCarroceria, setTipoCarroceria] = useState<string | null>(vehiculo.tipo_carroceria)

  // Ficha técnica - Motor y transmisión
  const [motor, setMotor] = useState(vehiculo.motor ?? '')
  const [cilindros, setCilindros] = useState(vehiculo.cilindros ?? '')
  const [potenciaHp, setPotenciaHp] = useState(vehiculo.potencia_hp ?? '')
  const [numeroMotor, setNumeroMotor] = useState(vehiculo.numero_motor ?? '')
  const [transmision, setTransmision] = useState<string | null>(vehiculo.transmision)
  const [traccion, setTraccion] = useState<string | null>(vehiculo.traccion)

  // Ficha técnica - Interior y extras
  const [combustible, setCombustible] = useState<string | null>(vehiculo.combustible)
  const [colorInterior, setColorInterior] = useState(vehiculo.color_interior ?? '')
  const [numeroPuertas, setNumeroPuertas] = useState(vehiculo.numero_puertas ?? '')
  const [ultimoServicioKm, setUltimoServicioKm] = useState(vehiculo.ultimo_servicio_km ?? '')

  // Ficha técnica - Notas
  const [notasTecnicas, setNotasTecnicas] = useState(vehiculo.notas_tecnicas ?? '')

  // Comunes
  const [kilometraje, setKilometraje] = useState(
    vehiculo.kilometraje_entrada === null ? '' : String(vehiculo.kilometraje_entrada),
  )
  const [valor, setValor] = useState(vehiculo.valor_aproximado ?? '')

  // Póliza de seguro (VEH-04): se edita la póliza activa vigente; si no hay,
  // se crea una nueva al guardar (el historial se conserva).
  const [polizas, setPolizas] = useState<Poliza[]>([])
  const [aseguradora, setAseguradora] = useState('')
  const [numeroPoliza, setNumeroPoliza] = useState('')
  const [vigenciaInicio, setVigenciaInicio] = useState('')
  const [vigenciaFin, setVigenciaFin] = useState('')
  const [cobertura, setCobertura] = useState('')
  const [cargandoPolizas, setCargandoPolizas] = useState(false)

  // Catálogo
  const [marcas, setMarcas] = useState<CatalogoMarca[]>([])
  const [cargandoMarcas, setCargandoMarcas] = useState(false)
  const [modelos, setModelos] = useState<CatalogoModelo[]>([])
  const [cargandoModelos, setCargandoModelos] = useState(false)
  const [busquedaMarca, setBusquedaMarca] = useState('')

  // UI
  const [seccionesAbiertas, setSeccionesAbiertas] = useState<SeccionEstado>({
    identificacion: true,
    'motor-transmision': false,
    'interior-extras': false,
    'notas-tecnicas': false,
    poliza: true,
  })

  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Si el directorio de clientes no trae al dueño actual, se conserva una opción.
  const duenoEnLista = clientes.some((cliente) => cliente.id === vehiculo.cliente_id)

  // Cargar marcas al abrir
  useEffect(() => {
    setCargandoMarcas(true)
    listarMarcas({ solo_activas: true })
      .then((datos) => setMarcas(datos))
      .catch(() => setMarcas([]))
      .finally(() => setCargandoMarcas(false))
  }, [])

  // Cargar pólizas del vehículo al abrir y precargar la vigente
  useEffect(() => {
    setCargandoPolizas(true)
    api
      .get<Poliza[]>(`/vehiculos/${vehiculo.id}/polizas`)
      .then(({ data: datos }) => {
        setPolizas(datos)
        const activa = datos.find((p) => p.activo) ?? datos[0] ?? null
        if (activa) {
          setAseguradora(activa.aseguradora)
          setNumeroPoliza(activa.numero_poliza)
          setVigenciaInicio(activa.vigencia_inicio)
          setVigenciaFin(activa.vigencia_fin)
          setCobertura(activa.cobertura ?? '')
        }
      })
      .catch(() => setPolizas([]))
      .finally(() => setCargandoPolizas(false))
  }, [vehiculo.id])

  // Póliza vigente para el badge de vencimiento (alerta a 30 días, VEH-05)
  const hoyIso = new Date().toISOString().slice(0, 10)
  const polizaPrincipal = polizas.find((p) => p.activo) ?? polizas[0] ?? null
  const estadoPolizaActual = polizaPrincipal
    ? estadoPoliza(polizaPrincipal.vigencia_fin, hoyIso)
    : null
  const diasRestantes = polizaPrincipal
    ? diasEntre(hoyIso, polizaPrincipal.vigencia_fin)
    : null

  // Marca seleccionada por ID
  const marcaId = marcas.find((m) => m.nombre.toLowerCase() === marca.toLowerCase())?.id ?? null

  // Cargar modelos al cambiar marca
  useEffect(() => {
    if (!marcaId) {
      setModelos([])
      setModeloId(null)
      setModelo('')
      return
    }
    setCargandoModelos(true)
    listarModelos({ marca_id: marcaId, solo_activos: true })
      .then((datos) => {
        setModelos(datos)
        const modeloSel = datos.find((m) => m.id === Number(modeloId))
        if (modeloSel && !tipoCarroceria && modeloSel.tipo_carroceria) {
          setTipoCarroceria(modeloSel.tipo_carroceria)
        }
      })
      .catch(() => setModelos([]))
      .finally(() => setCargandoModelos(false))
  }, [marcaId, modeloId, tipoCarroceria])

  const handleModeloChange = (evento: React.ChangeEvent<HTMLSelectElement>) => {
    const id = evento.target.value ? Number(evento.target.value) : null
    setModeloId(id ? String(id) : null)
    if (id) {
      const m = modelos.find((mod) => mod.id === id)
      if (m) {
        setModelo(m.nombre)
        const marcaCat = marcas.find((mar) => mar.id === m.marca_id)
        if (marcaCat) setMarca(marcaCat.nombre)
        if (!tipoCarroceria && m.tipo_carroceria) {
          setTipoCarroceria(m.tipo_carroceria)
        }
      }
    } else {
      setModelo('')
    }
  }

  const toggleSeccion = (id: SeccionFicha) => {
    setSeccionesAbiertas((prev) => ({ ...prev, [id]: !prev[id] }))
  }

  // Helper para validar campos numéricos que pueden venir como string | number
  const validarNumero = (valor: string | number, min: number, max: number, nombre: string): string | null => {
    const str = String(valor).trim()
    if (!str) return null
    const num = Number(str)
    if (!Number.isInteger(num) || num < min || num > max) {
      return `${nombre} debe estar entre ${min} y ${max}.`
    }
    return null
  }

  // Bloquea el scroll del fondo y permite cerrar con Escape.
  useEffect(() => {
    function alPresionarTecla(evento: KeyboardEvent) {
      if (evento.key === 'Escape' && !guardando) {
        onCerrar()
      }
    }

    document.addEventListener('keydown', alPresionarTecla)
    const overflowPrevio = document.body.style.overflow
    document.body.style.overflow = 'hidden'

    return () => {
      document.removeEventListener('keydown', alPresionarTecla)
      document.body.style.overflow = overflowPrevio
    }
  }, [guardando, onCerrar])

  function validar(): string | null {
    if (!clienteId) return 'Selecciona el cliente dueño del vehículo.'
    if (String(placas).trim().length < 4) return 'Las placas deben tener al menos 4 caracteres.'
    if (!String(marca).trim()) return 'La marca es obligatoria.'
    if (!String(modelo).trim()) return 'El modelo es obligatorio.'

    const anioNumero = Number(anio)
    if (!Number.isInteger(anioNumero) || anioNumero < 1900 || anioNumero > ANIO_ACTUAL + 1) {
      return `El año debe estar entre 1900 y ${ANIO_ACTUAL + 1}.`
    }

    const kmStr = String(kilometraje).trim()
    if (kmStr) {
      const km = Number(kmStr)
      if (!Number.isInteger(km) || km < 0) return 'El kilometraje debe ser un número entero ≥ 0.'
    }

    const valorStr = String(valor).trim()
    if (valorStr) {
      const monto = Number(valorStr)
      if (!Number.isFinite(monto) || monto < 0) return 'El valor aproximado debe ser un número ≥ 0.'
    }

    const errCil = validarNumero(cilindros, 1, 16, 'Cilindros')
    if (errCil) return errCil

    const errHp = validarNumero(potenciaHp, 1, 2000, 'Potencia (HP)')
    if (errHp) return errHp

    const errPuertas = validarNumero(numeroPuertas, 1, 5, 'Número de puertas')
    if (errPuertas) return errPuertas

    const ultStr = String(ultimoServicioKm).trim()
    const kmStr2 = String(kilometraje).trim()
    if (ultStr && kmStr2) {
      const ult = Number(ultStr)
      const km = Number(kmStr2)
      if (ult > km) return 'Último servicio km no puede ser mayor que kilometraje de entrada.'
    }

    // Póliza de seguro: si se captura cualquier dato, todos los obligatorios
    // deben venir completos y la vigencia fin no puede ser anterior al inicio.
    const hayDatosPoliza = [aseguradora, numeroPoliza, vigenciaInicio, vigenciaFin, cobertura]
      .some((v) => String(v).trim() !== '')
    if (hayDatosPoliza) {
      if (!String(aseguradora).trim()) return 'La aseguradora es obligatoria para registrar la póliza.'
      if (!String(numeroPoliza).trim()) return 'El número de póliza es obligatorio.'
      if (!vigenciaInicio) return 'La fecha de inicio de vigencia es obligatoria.'
      if (!vigenciaFin) return 'La fecha de fin de vigencia es obligatoria.'
      if (vigenciaFin < vigenciaInicio) return 'La vigencia fin no puede ser anterior a la de inicio.'
    }

    return null
  }

  async function alGuardar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setError(null)

    const errorValidacion = validar()
    if (errorValidacion) {
      setError(errorValidacion)
      return
    }

    setGuardando(true)
    try {
      // Helper para campos que pueden ser string | number
      const s = (v: string | number) => String(v).trim()

      const payload: VehiculoUpdatePayload = {
        cliente_id: Number(clienteId),
        modelo_id: modeloId ? Number(modeloId) : null,
        placas: s(placas).toUpperCase(),
        vin: s(vin) ? s(vin).toUpperCase() : null,
        marca: s(marca),
        modelo: s(modelo),
        version: s(version) || null,
        anio: Number(anio),
        color: s(color) || null,
        kilometraje_entrada: s(kilometraje) ? Number(kilometraje) : null,
        valor_aproximado: s(valor) ? Number(valor) : null,
        tipo_carroceria: tipoCarroceria as VehiculoUpdatePayload['tipo_carroceria'],
        combustible: combustible as VehiculoUpdatePayload['combustible'],
        transmision: transmision as VehiculoUpdatePayload['transmision'],
        traccion: traccion as VehiculoUpdatePayload['traccion'],
        motor: s(motor) || null,
        cilindros: s(cilindros) ? Number(cilindros) : null,
        potencia_hp: s(potenciaHp) ? Number(potenciaHp) : null,
        numero_motor: s(numeroMotor) || null,
        color_interior: s(colorInterior) || null,
        numero_puertas: s(numeroPuertas) ? Number(numeroPuertas) : null,
        ultimo_servicio_km: s(ultimoServicioKm) ? Number(ultimoServicioKm) : null,
        notas_tecnicas: s(notasTecnicas) || null,
      }

      const actualizado = await actualizarVehiculo(vehiculo.id, payload)

      // Guardar la póliza de seguro (VEH-04): actualiza la activa o crea una
      // nueva si el vehículo aún no tiene.
      const hayDatosPoliza = [aseguradora, numeroPoliza, vigenciaInicio, vigenciaFin, cobertura]
        .some((v) => String(v).trim() !== '')
      if (hayDatosPoliza) {
        const polizaPayload = {
          aseguradora: s(aseguradora),
          numero_poliza: s(numeroPoliza),
          vigencia_inicio: vigenciaInicio,
          vigencia_fin: vigenciaFin,
          cobertura: s(cobertura) || null,
        }
        const activa = polizas.find((p) => p.activo) ?? null
        if (activa) {
          await actualizarPoliza(activa.id, polizaPayload)
        } else {
          await crearPoliza({ vehiculo_id: vehiculo.id, ...polizaPayload })
        }
      }

      onGuardado(`Vehículo ${actualizado.placas} actualizado correctamente.`)
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo actualizar el vehículo.'))
      setGuardando(false)
    }
  }

const marcasFiltradas = marcas.filter((m) =>
    m.nombre.toLowerCase().includes(busquedaMarca.toLowerCase()),
  )

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center p-0 sm:items-center sm:p-6">
      <button
        type="button"
        aria-label="Cerrar edición de vehículo"
        onClick={onCerrar}
        disabled={guardando}
        className="absolute inset-0 h-full w-full cursor-default bg-black/70 backdrop-blur-[2px] animate-[fundido-entrada_160ms_ease-out] disabled:cursor-not-allowed"
      />

      <form
        role="dialog"
        aria-modal="true"
        aria-labelledby="titulo-editar-vehiculo"
        onSubmit={alGuardar}
        className="relative flex max-h-[92vh] w-full max-w-3xl flex-col overflow-hidden rounded-t-panel border border-line bg-panel shadow-2xl animate-[panel-entrada_180ms_ease-out] sm:rounded-panel"
      >
        <header className="flex items-start justify-between gap-4 border-b border-line px-5 py-4">
          <div className="min-w-0">
            <p className="text-[10px] font-medium tracking-[0.16em] text-faint uppercase">
              Editar vehículo
            </p>
            <h2 id="titulo-editar-vehiculo" className="mt-1 text-[18px] font-semibold tracking-tight text-foreground">
              {vehiculo.marca} {vehiculo.modelo}
            </h2>
            <p className="mt-1 font-mono text-[11px] tracking-wider text-faint">
              {vehiculo.placas}
            </p>
          </div>
          <button
            type="button"
            onClick={onCerrar}
            disabled={guardando}
            aria-label="Cerrar"
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-panel text-faint transition hover:bg-white/[0.04] hover:text-foreground disabled:opacity-40"
          >
            <X className="h-4 w-4" />
          </button>
        </header>

        <div className="flex-1 space-y-4 overflow-y-auto px-5 py-5">
          <div className="flex items-start gap-2 rounded-panel border border-sky-400/20 bg-sky-400/5 px-3.5 py-3 text-[11px] leading-5 text-sky-100">
            <Car className="mt-0.5 h-3.5 w-3.5 shrink-0" strokeWidth={1.8} />
            <p>
              Los cambios quedan en la bitácora del sistema. Deja vacío un
              campo opcional para borrar su valor.
            </p>
          </div>

          <CampoSelect
            id="editar-vehiculo-cliente"
            etiqueta="Cliente dueño *"
            value={clienteId}
            onChange={(e) => setClienteId(e.target.value)}
            disabled={guardando}
          >
            <option value="">Selecciona un cliente</option>
            {!duenoEnLista && (
              <option value={vehiculo.cliente_id}>
                Cliente actual (#{vehiculo.cliente_id})
              </option>
            )}
            {clientes.map((cliente) => (
              <option key={cliente.id} value={cliente.id}>
                {cliente.nombre} · {cliente.categoria}
                {cliente.activo ? '' : ' · Inactivo'}
              </option>
            ))}
          </CampoSelect>

          <div className="grid gap-4 sm:grid-cols-2">
            <CampoTexto
              id="editar-vehiculo-placas"
              etiqueta="Placas *"
              value={placas}
              onChange={(e) => setPlacas(e.target.value)}
              maxLength={20}
              autoComplete="off"
              disabled={guardando}
            />

            <CampoTexto
              id="editar-vehiculo-vin"
              etiqueta="VIN"
              value={vin}
              onChange={(e) => setVin(e.target.value)}
              maxLength={50}
              autoComplete="off"
              disabled={guardando}
            />

            {/* Marca con búsqueda: el buscador es un campo propio (z-20) por
                encima del select (z-10); el ícono de lupa va dentro del input
                (relative + absolute + pl-9) para que no se superponga. */}
            <div className="sm:col-span-2">
              <div className="relative z-20">
                <Search className="pointer-events-none absolute left-3 top-1/2 z-10 h-3.5 w-3.5 -translate-y-1/2 text-faint" />
                <input
                  id="editar-vehiculo-marca-busqueda"
                  type="text"
                  value={busquedaMarca}
                  onChange={(e) => {
                    const val = e.target.value
                    setBusquedaMarca(val)
                    // Al elegir "Otro" este campo es la captura manual de la marca
                    if (marca === 'Otro') setMarca(val)
                  }}
                  placeholder={marca === 'Otro' ? 'Escribe la marca manualmente…' : 'Buscar marca…'}
                  autoComplete="off"
                  disabled={guardando}
                  className="w-full rounded-panel border border-line bg-white/[0.02] py-2.5 pl-9 pr-3 text-[13px] text-foreground placeholder:text-faint outline-none transition focus:border-line-strong focus:ring-1 focus:ring-white/10 disabled:cursor-not-allowed disabled:opacity-60"
                />
              </div>
              <div className="relative z-10 mt-2">
                <CampoSelect
                  id="editar-vehiculo-marca"
                  etiqueta="Marca *"
                  value={marca}
                  onChange={(e) => {
                    const val = e.target.value
                    setMarca(val)
                    if (val && val !== 'Otro') {
                      setBusquedaMarca('')
                      const m = marcas.find((mar) => mar.nombre === val)
                      if (m && m.id !== marcaId) {
                        // trigger useEffect de modelos
                      }
                    } else if (!val) {
                      setModelos([])
                      setModeloId(null)
                      setModelo('')
                    }
                  }}
                  disabled={cargandoMarcas || guardando}
                >
                  <option value="">Selecciona una marca o escribe 'Otro'</option>
                  {marcasFiltradas.map((m) => (
                    <option key={m.id} value={m.nombre}>
                      {m.nombre}
                    </option>
                  ))}
                  <option value="Otro">Otro (escribir manualmente)</option>
                </CampoSelect>
                {cargandoMarcas && (
                  <div className="pointer-events-none absolute right-3 top-[60%] h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent text-faint" />
                )}
              </div>
            </div>

            {/* Modelo dependiente */}
            <div className="sm:col-span-2">
              <CampoSelect
                id="editar-vehiculo-modelo-catalogo"
                etiqueta="Modelo (catálogo)"
                value={modeloId ?? ''}
                onChange={handleModeloChange}
                disabled={cargandoModelos || guardando || !marcaId}
              >
                <option value="">
                  {cargandoModelos
                    ? 'Cargando modelos…'
                    : marcaId
                    ? 'Selecciona un modelo'
                    : 'Primero selecciona una marca del catálogo'}
                </option>
                {modelos.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.nombre} {m.tipo_carroceria && `· ${m.tipo_carroceria}`}
                  </option>
                ))}
              </CampoSelect>
              {cargandoModelos && (
                <div className="mt-1.5 h-1 w-full bg-white/5 rounded-full overflow-hidden">
                  <div className="h-full bg-sky-400 animate-pulse w-1/3" />
                </div>
              )}
            </div>

            {/* Modelo libre */}
            <CampoTexto
              id="editar-vehiculo-modelo-libre"
              etiqueta="Modelo * (manual si no está en catálogo)"
              value={modelo}
              onChange={(e) => setModelo(e.target.value)}
              maxLength={50}
              disabled={guardando}
            />

            <CampoTexto
              id="editar-vehiculo-version"
              etiqueta="Versión"
              value={version}
              onChange={(e) => setVersion(e.target.value)}
              maxLength={80}
              disabled={guardando}
            />

            <CampoTexto
              id="editar-vehiculo-anio"
              etiqueta="Año *"
              type="number"
              min={1900}
              max={ANIO_ACTUAL + 1}
              value={anio}
              onChange={(e) => setAnio(e.target.value)}
              disabled={guardando}
            />

            <CampoTexto
              id="editar-vehiculo-color"
              etiqueta="Color exterior"
              value={color}
              onChange={(e) => setColor(e.target.value)}
              maxLength={30}
              disabled={guardando}
            />
          </div>

          {/* Secciones plegables de ficha técnica */}
          <div className="border-t border-line px-4 py-3 sm:px-5">
            {SECCIONES.map((sec) => (
              <div key={sec.id} className="border-b border-line/50 last:border-0">
                <button
                  type="button"
                  onClick={() => toggleSeccion(sec.id)}
                  className="flex w-full items-center justify-between gap-3 py-3 text-left focus:outline-none focus:ring-2 focus:ring-sky-400/30 rounded-panel"
                  aria-expanded={seccionesAbiertas[sec.id]}
                >
                  <div className="flex items-center gap-2.5">
                    <span className="flex h-8 w-8 items-center justify-center rounded-panel bg-white/5 text-foreground">
                      {sec.icono}
                    </span>
                    <div>
                      <p className="text-[13px] font-medium text-foreground">{sec.titulo}</p>
                      <p className="text-[10px] text-faint">{sec.descripcion}</p>
                    </div>
                    {sec.id === 'poliza' && estadoPolizaActual === 'Por vencer' && diasRestantes !== null && (
                      <span className="inline-flex items-center gap-1 rounded-full border border-amber-400/40 bg-amber-400/10 px-2 py-0.5 text-[10px] font-semibold text-amber-300">
                        <AlertTriangle className="h-3 w-3" />
                        Vence en {diasRestantes} días
                      </span>
                    )}
                    {sec.id === 'poliza' && estadoPolizaActual === 'Vencida' && (
                      <span className="inline-flex items-center gap-1 rounded-full border border-negative/40 bg-negative/10 px-2 py-0.5 text-[10px] font-semibold text-negative">
                        <AlertTriangle className="h-3 w-3" />
                        Póliza vencida
                      </span>
                    )}
                  </div>
                  {seccionesAbiertas[sec.id] ? (
                    <ChevronUp className="h-5 w-5 text-faint" />
                  ) : (
                    <ChevronDown className="h-5 w-5 text-faint" />
                  )}
                </button>

                {seccionesAbiertas[sec.id] && (
                  <div className="grid gap-4 p-4 sm:grid-cols-2 animate-[aparecer_150ms_ease-out]">
                    {/* Identificación */}
                    {sec.id === 'identificacion' && (
                      <>
                        <CampoSelect
                          id="editar-vehiculo-tipo-carroceria"
                          etiqueta="Tipo de carrocería"
                          value={tipoCarroceria ?? ''}
                          onChange={(e) => setTipoCarroceria(e.target.value || null)}
                          disabled={guardando}
                        >
                          <option value="">Sin especificar</option>
                          <option value="Sedan">Sedán</option>
                          <option value="Coupe">Coupé</option>
                          <option value="Convertible">Convertible</option>
                          <option value="SUV">SUV</option>
                          <option value="Hatchback">Hatchback</option>
                          <option value="Deportivo">Deportivo</option>
                          <option value="Hipercar">Hipercar</option>
                          <option value="Pickup">Pickup</option>
                          <option value="Otro">Otro</option>
                        </CampoSelect>
                      </>
                    )}

                    {/* Motor y transmisión */}
                    {sec.id === 'motor-transmision' && (
                      <>
                        <CampoTexto
                          id="editar-vehiculo-motor"
                          etiqueta="Motor"
                          value={motor}
                          onChange={(e) => setMotor(e.target.value)}
                          placeholder="Ej. 3.9 V8 Twin-Turbo, 4.0 Flat-6"
                          maxLength={80}
                          disabled={guardando}
                        />
                        <CampoTexto
                          id="editar-vehiculo-cilindros"
                          etiqueta="Cilindros"
                          type="number"
                          min={1}
                          max={16}
                          step={1}
                          value={cilindros}
                          onChange={(e) => setCilindros(e.target.value)}
                          placeholder="Ej. 8"
                          disabled={guardando}
                        />
                        <CampoTexto
                          id="editar-vehiculo-potencia"
                          etiqueta="Potencia (HP)"
                          type="number"
                          min={1}
                          max={2000}
                          step={1}
                          value={potenciaHp}
                          onChange={(e) => setPotenciaHp(e.target.value)}
                          placeholder="Ej. 670"
                          disabled={guardando}
                        />
                        <CampoTexto
                          id="editar-vehiculo-numero-motor"
                          etiqueta="Número de motor"
                          value={numeroMotor}
                          onChange={(e) => setNumeroMotor(e.target.value)}
                          placeholder="Ej. F136IB"
                          maxLength={50}
                          disabled={guardando}
                        />
                        <CampoSelect
                          id="editar-vehiculo-transmision"
                          etiqueta="Transmisión"
                          value={transmision ?? ''}
                          onChange={(e) => setTransmision(e.target.value || null)}
                          disabled={guardando}
                        >
                          <option value="">Sin especificar</option>
                          <option value="Automatica">Automática</option>
                          <option value="Manual">Manual</option>
                          <option value="Doble_Embrague">Doble embrague</option>
                          <option value="CVT">CVT</option>
                        </CampoSelect>
                        <CampoSelect
                          id="editar-vehiculo-traccion"
                          etiqueta="Tracción"
                          value={traccion ?? ''}
                          onChange={(e) => setTraccion(e.target.value || null)}
                          disabled={guardando}
                        >
                          <option value="">Sin especificar</option>
                          <option value="Delantera">Delantera</option>
                          <option value="Trasera">Trasera</option>
                          <option value="Integral">Integral (AWD/4WD)</option>
                        </CampoSelect>
                      </>
                    )}

                    {/* Interior y extras */}
                    {sec.id === 'interior-extras' && (
                      <>
                        <CampoSelect
                          id="editar-vehiculo-combustible"
                          etiqueta="Combustible"
                          value={combustible ?? ''}
                          onChange={(e) => setCombustible(e.target.value || null)}
                          disabled={guardando}
                        >
                          <option value="">Sin especificar</option>
                          <option value="Gasolina">Gasolina</option>
                          <option value="Diesel">Diésel</option>
                          <option value="Hibrido">Híbrido (HEV)</option>
                          <option value="Hibrido_Enchufable">Híbrido enchufable (PHEV)</option>
                          <option value="Electrico">Eléctrico (BEV)</option>
                        </CampoSelect>
                        <CampoTexto
                          id="editar-vehiculo-color-interior"
                          etiqueta="Color interior"
                          value={colorInterior}
                          onChange={(e) => setColorInterior(e.target.value)}
                          placeholder="Ej. Rojo, Negro, Beige"
                          maxLength={40}
                          disabled={guardando}
                        />
                        <CampoTexto
                          id="editar-vehiculo-numero-puertas"
                          etiqueta="Número de puertas"
                          type="number"
                          min={1}
                          max={5}
                          step={1}
                          value={numeroPuertas}
                          onChange={(e) => setNumeroPuertas(e.target.value)}
                          placeholder="Ej. 2, 4, 5"
                          disabled={guardando}
                        />
                        <CampoTexto
                          id="editar-vehiculo-ultimo-servicio"
                          etiqueta="Último servicio (km)"
                          type="number"
                          min={0}
                          step={1}
                          value={ultimoServicioKm}
                          onChange={(e) => setUltimoServicioKm(e.target.value)}
                          placeholder="Ej. 45000"
                          disabled={guardando}
                        />
                      </>
                    )}

                    {/* Notas técnicas */}
                    {sec.id === 'notas-tecnicas' && (
                      <div className="sm:col-span-2">
                        <CampoAreaTexto
                          id="editar-vehiculo-notas-tecnicas"
                          etiqueta="Notas técnicas"
                          value={notasTecnicas}
                          onChange={(e) => setNotasTecnicas(e.target.value)}
                          placeholder="Observaciones para el taller: modificaciones, particularidades, historial conocido…"
                          rows={4}
                          maxLength={2000}
                          disabled={guardando}
                        />
                      </div>
                    )}

                    {/* Póliza de seguro (VEH-04) */}
                    {sec.id === 'poliza' && (
                      <>
                        {cargandoPolizas && (
                          <p className="flex items-center gap-2 text-[11px] text-faint sm:col-span-2">
                            <LoaderCircle className="h-3.5 w-3.5 animate-spin" />
                            Cargando póliza del vehículo…
                          </p>
                        )}
                        {polizaPrincipal && (
                          <p className="text-[11px] leading-5 text-faint sm:col-span-2">
                            Póliza registrada: {polizaPrincipal.aseguradora} ·{' '}
                            {polizaPrincipal.numero_poliza} · vigente hasta{' '}
                            {formatearFechaCorta(polizaPrincipal.vigencia_fin)}
                            {estadoPolizaActual === 'Por vencer' && diasRestantes !== null && (
                              <span className="ml-1 font-semibold text-amber-300">
                                (vence en {diasRestantes} días)
                              </span>
                            )}
                            {estadoPolizaActual === 'Vencida' && (
                              <span className="ml-1 font-semibold text-negative">(vencida)</span>
                            )}
                            . Al guardar se actualiza esta póliza; si el vehículo no
                            tiene ninguna, se registra una nueva.
                          </p>
                        )}
                        <CampoTexto
                          id="editar-vehiculo-aseguradora"
                          etiqueta="Aseguradora"
                          value={aseguradora}
                          onChange={(e) => setAseguradora(e.target.value)}
                          placeholder="Ej. Qualitas, AXA, GNP"
                          maxLength={100}
                          disabled={guardando}
                        />
                        <CampoTexto
                          id="editar-vehiculo-numero-poliza"
                          etiqueta="Número de póliza"
                          value={numeroPoliza}
                          onChange={(e) => setNumeroPoliza(e.target.value)}
                          placeholder="Ej. POL-12345"
                          maxLength={50}
                          disabled={guardando}
                        />
                        <CampoTexto
                          id="editar-vehiculo-vigencia-inicio"
                          etiqueta="Vigencia inicio"
                          type="date"
                          value={vigenciaInicio}
                          onChange={(e) => setVigenciaInicio(e.target.value)}
                          disabled={guardando}
                        />
                        <CampoTexto
                          id="editar-vehiculo-vigencia-fin"
                          etiqueta="Vigencia fin"
                          type="date"
                          value={vigenciaFin}
                          onChange={(e) => setVigenciaFin(e.target.value)}
                          disabled={guardando}
                        />
                        <div className="sm:col-span-2">
                          <CampoAreaTexto
                            id="editar-vehiculo-cobertura"
                            etiqueta="Cobertura"
                            value={cobertura}
                            onChange={(e) => setCobertura(e.target.value)}
                            placeholder="Ej. Daños materiales, robo total, responsabilidad civil, grúa…"
                            rows={3}
                            maxLength={2000}
                            disabled={guardando}
                          />
                        </div>
                      </>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* Kilometraje y valor */}
          <div className="grid gap-4 sm:grid-cols-2 border-t border-line px-4 py-3 sm:px-5">
            <CampoTexto
              id="editar-vehiculo-kilometraje"
              etiqueta="Kilometraje de entrada"
              type="number"
              min={0}
              step={1}
              value={kilometraje}
              onChange={(e) => setKilometraje(e.target.value)}
              disabled={guardando}
            />

            <CampoTexto
              id="editar-vehiculo-valor"
              etiqueta="Valor aproximado (MXN)"
              type="number"
              min={0}
              step="0.01"
              value={valor}
              onChange={(e) => setValor(e.target.value)}
              disabled={guardando}
            />
          </div>

          {error && (
            <div
              role="alert"
              className="flex items-start gap-2 rounded-panel border border-negative/30 bg-negative/10 px-3.5 py-3 text-[12px] leading-5 text-negative"
            >
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <p>{error}</p>
            </div>
          )}
        </div>

        <footer className="flex flex-col-reverse gap-2 border-t border-line px-5 py-4 sm:flex-row sm:justify-end">
          <Boton variante="secundario" onClick={onCerrar} disabled={guardando} type="button">
            Cancelar
          </Boton>
          <Boton type="submit" disabled={guardando}>
            {guardando ? (
              <LoaderCircle className="h-4 w-4 animate-spin" />
            ) : (
              <Save className="h-4 w-4" />
            )}
            {guardando ? 'Guardando…' : 'Guardar cambios'}
          </Boton>
        </footer>
      </form>
    </div>
  )
}