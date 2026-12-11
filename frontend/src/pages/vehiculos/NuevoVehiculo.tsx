import { useEffect, useState, useCallback } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { ArrowLeft, ChevronDown, ChevronUp, Search, Car, Fuel, Settings, FileText } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoSelect } from '../../components/formularios/CampoSelect'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { CampoAreaTexto } from '../../components/formularios/CampoAreaTexto'
import { clasesBoton } from '../../components/ui/estilosBoton'
import { EncabezadoPagina } from '../../components/ui/EncabezadoPagina'
import { Panel, PanelCabecera } from '../../components/ui/Panel'
import { useAuth } from '../../context/useAuth'
import { listarTodosLosClientes } from '../../services/clientes'
import {
  listarMarcas,
  listarModelos,
  crearVehiculo,
  type VehiculoPayload,
  type CatalogoMarca,
  type CatalogoModelo,
} from '../../services/vehiculos'
import { mensajeDeError } from '../../services/errores'
import type { Cliente } from '../../types/clientes'

const ANIO_ACTUAL = new Date().getFullYear()

type SeccionFicha =
  | 'identificacion'
  | 'motor-transmision'
  | 'interior-extras'
  | 'notas-tecnicas'

interface SeccionEstado {
  identificacion: boolean
  'motor-transmision': boolean
  'interior-extras': boolean
  'notas-tecnicas': boolean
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
]

export function NuevoVehiculo() {
  const { usuario } = useAuth()
  const navegar = useNavigate()
  const puedeGestionar =
    usuario?.rol === 'Administrador' || usuario?.rol === 'Recepcion'

  // Clientes
  const [clientes, setClientes] = useState<Cliente[]>([])
  const [cargandoClientes, setCargandoClientes] = useState(true)
  const [errorClientes, setErrorClientes] = useState<string | null>(null)
  const [recargaClientes, setRecargaClientes] = useState(0)
  const [busquedaCliente, setBusquedaCliente] = useState('')

  // Catálogo marcas
  const [marcas, setMarcas] = useState<CatalogoMarca[]>([])
  const [cargandoMarcas, setCargandoMarcas] = useState(false)
  const [modelos, setModelos] = useState<CatalogoModelo[]>([])
  const [cargandoModelos, setCargandoModelos] = useState(false)
  const [busquedaMarca, setBusquedaMarca] = useState('')

  // Formulario
  const [clienteId, setClienteId] = useState('')
  const [placas, setPlacas] = useState('')
  const [vin, setVin] = useState('')
  const [marca, setMarca] = useState('')
  const [marcaPersonalizada, setMarcaPersonalizada] = useState('')
  const [modelo, setModelo] = useState('')
  const [modeloId, setModeloId] = useState<string | null>(null)
  const [version, setVersion] = useState('')
  const [anio, setAnio] = useState(String(ANIO_ACTUAL))
  const [color, setColor] = useState('')

  // Ficha técnica - Identificación
  const [tipoCarroceria, setTipoCarroceria] = useState<string | null>(null)

  // Ficha técnica - Motor y transmisión
  const [motor, setMotor] = useState('')
  const [cilindros, setCilindros] = useState('')
  const [potenciaHp, setPotenciaHp] = useState('')
  const [numeroMotor, setNumeroMotor] = useState('')
  const [transmision, setTransmision] = useState<string | null>(null)
  const [traccion, setTraccion] = useState<string | null>(null)

  // Ficha técnica - Interior y extras
  const [combustible, setCombustible] = useState<string | null>(null)
  const [colorInterior, setColorInterior] = useState('')
  const [numeroPuertas, setNumeroPuertas] = useState('')
  const [ultimoServicioKm, setUltimoServicioKm] = useState('')

  // Ficha técnica - Notas
  const [notasTecnicas, setNotasTecnicas] = useState('')

  // Comunes
  const [kilometraje, setKilometraje] = useState('')
  const [valor, setValor] = useState('')

  // UI
  const [seccionesAbiertas, setSeccionesAbiertas] = useState<SeccionEstado>({
    identificacion: true,
    'motor-transmision': false,
    'interior-extras': false,
    'notas-tecnicas': false,
  })

  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Cargar clientes
  useEffect(() => {
    let vigente = true
    setCargandoClientes(true)
    setErrorClientes(null)

    listarTodosLosClientes()
      .then((datos) => {
        if (vigente) setClientes(datos)
      })
      .catch((fallo: unknown) => {
        if (!vigente) return
        setClientes([])
        setErrorClientes(
          mensajeDeError(fallo, 'No se pudo cargar el directorio de clientes.'),
        )
      })
      .finally(() => {
        if (vigente) setCargandoClientes(false)
      })

    return () => {
      vigente = false
    }
  }, [recargaClientes])

  // Filtro local del selector: nombre, correo, teléfono o ID. Mantiene visible
  // al cliente ya elegido aunque no coincida con el texto de búsqueda.
  const clientesFiltrados = (() => {
    const texto = busquedaCliente.trim().toLowerCase()
    if (!texto) {
      return clientes
    }

    const coincidencias = clientes.filter((cliente) =>
      [
        cliente.nombre,
        cliente.correo ?? '',
        cliente.telefono1 ?? '',
        cliente.telefono2 ?? '',
        String(cliente.id),
      ].some((valor) => valor.toLowerCase().includes(texto)),
    )

    const seleccionado = clientes.find(
      (cliente) => String(cliente.id) === clienteId,
    )
    if (
      seleccionado &&
      !coincidencias.some((cliente) => cliente.id === seleccionado.id)
    ) {
      coincidencias.unshift(seleccionado)
    }

    return coincidencias
  })()

  // Cargar marcas
  useEffect(() => {
    setCargandoMarcas(true)
    listarMarcas({ solo_activas: true })
      .then((datos) => {
        setMarcas(datos)
      })
      .catch(() => {
        setMarcas([])
      })
      .finally(() => {
        setCargandoMarcas(false)
      })
  }, [])

  // Marca seleccionada por ID (busca en lista de marcas)
  const marcaId = marcas.find((m) => m.nombre.toLowerCase() === marca.toLowerCase())?.id ?? null

  // Cargar modelos al cambiar marca
  useEffect(() => {
    if (!marcaId) {
      setModelos([])
      setModeloId(null)
      setModelo('')
      // No limpiar tipo_carroceria si el usuario lo editó manualmente
      return
    }
    setCargandoModelos(true)
    listarModelos({ marca_id: marcaId, solo_activos: true })
      .then((datos) => {
        setModelos(datos)
        // Si hay un modelo seleccionado y tipo_carroceria está vacío, autollenar
        const modeloSel = datos.find((m) => m.id === Number(modeloId))
        if (modeloSel && !tipoCarroceria && modeloSel.tipo_carroceria) {
          setTipoCarroceria(modeloSel.tipo_carroceria)
        }
      })
      .catch(() => {
        setModelos([])
      })
      .finally(() => {
        setCargandoModelos(false)
      })
  }, [marcaId, modeloId, tipoCarroceria])

  // Cuando se selecciona un modelo del catálogo, actualizar marca, modelo y tipo_carroceria
  const handleModeloChange = useCallback((evento: React.ChangeEvent<HTMLSelectElement>) => {
    const id = evento.target.value ? Number(evento.target.value) : null
    setModeloId(id ? String(id) : null)
    if (id) {
      const m = modelos.find((mod) => mod.id === id)
      if (m) {
        setModelo(m.nombre)
        // Actualizar marca si es distinto
        const marcaCat = marcas.find((mar) => mar.id === m.marca_id)
        if (marcaCat) setMarca(marcaCat.nombre)
        // Autollenar tipo_carroceria si está vacío
        if (!tipoCarroceria && m.tipo_carroceria) {
          setTipoCarroceria(m.tipo_carroceria)
        }
      }
    } else {
      setModelo('')
    }
  }, [modelos, marcas, tipoCarroceria])

  // Toggle sección
  const toggleSeccion = (id: SeccionFicha) => {
    setSeccionesAbiertas((prev) => ({ ...prev, [id]: !prev[id] }))
  }

  if (!puedeGestionar) {
    return <Navigate to="/vehiculos" replace />
  }

  function validar(): string | null {
    const marcaFinal = marca === 'Otro' ? marcaPersonalizada.trim() : marca.trim()
    if (!clienteId) return 'Selecciona el cliente dueño del vehículo.'
    if (placas.trim().length < 4) return 'Las placas deben tener al menos 4 caracteres.'
    if (!marcaFinal) return 'La marca es obligatoria.'
    if (!modelo.trim()) return 'El modelo es obligatorio.'

    const anioNumero = Number(anio)
    if (!Number.isInteger(anioNumero) || anioNumero < 1900 || anioNumero > ANIO_ACTUAL + 1) {
      return `El año debe estar entre 1900 y ${ANIO_ACTUAL + 1}.`
    }

    if (kilometraje.trim()) {
      const km = Number(kilometraje)
      if (!Number.isInteger(km) || km < 0) return 'El kilometraje debe ser un número entero ≥ 0.'
    }

    if (valor.trim()) {
      const monto = Number(valor)
      if (!Number.isFinite(monto) || monto < 0) return 'El valor aproximado debe ser un número ≥ 0.'
    }

    if (cilindros.trim()) {
      const cil = Number(cilindros)
      if (!Number.isInteger(cil) || cil < 1 || cil > 16) return 'Cilindros debe estar entre 1 y 16.'
    }

    if (potenciaHp.trim()) {
      const hp = Number(potenciaHp)
      if (!Number.isInteger(hp) || hp < 1 || hp > 2000) return 'Potencia (HP) debe estar entre 1 y 2000.'
    }

    if (numeroPuertas.trim()) {
      const p = Number(numeroPuertas)
      if (!Number.isInteger(p) || p < 1 || p > 5) return 'Número de puertas debe estar entre 1 y 5.'
    }

    if (ultimoServicioKm.trim() && kilometraje.trim()) {
      const ult = Number(ultimoServicioKm)
      const km = Number(kilometraje)
      if (ult > km) return 'Último servicio km no puede ser mayor que kilometraje de entrada.'
    }

    return null
  }

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setError(null)

    const errorValidacion = validar()
    if (errorValidacion) {
      setError(errorValidacion)
      return
    }

    setGuardando(true)
    try {
      const marcaFinal = marca === 'Otro' ? marcaPersonalizada.trim() : marca.trim()
      const payload: VehiculoPayload = {
        cliente_id: Number(clienteId),
        modelo_id: modeloId ? Number(modeloId) : null,
        placas: placas.trim().toUpperCase(),
        vin: vin.trim() ? vin.trim().toUpperCase() : null,
        marca: marcaFinal,
        modelo: modelo.trim(),
        version: version.trim() || null,
        anio: Number(anio),
        color: color.trim() || null,
        kilometraje_entrada: kilometraje.trim() ? Number(kilometraje) : null,
        valor_aproximado: valor.trim() ? Number(valor) : null,
        tipo_carroceria: tipoCarroceria as VehiculoPayload['tipo_carroceria'],
        combustible: combustible as VehiculoPayload['combustible'],
        transmision: transmision as VehiculoPayload['transmision'],
        traccion: traccion as VehiculoPayload['traccion'],
        motor: motor.trim() || null,
        cilindros: cilindros.trim() ? Number(cilindros) : null,
        potencia_hp: potenciaHp.trim() ? Number(potenciaHp) : null,
        numero_motor: numeroMotor.trim() || null,
        color_interior: colorInterior.trim() || null,
        numero_puertas: numeroPuertas.trim() ? Number(numeroPuertas) : null,
        ultimo_servicio_km: ultimoServicioKm.trim() ? Number(ultimoServicioKm) : null,
        notas_tecnicas: notasTecnicas.trim() || null,
      }

      await crearVehiculo(payload)
      navegar('/vehiculos', {
        replace: true,
        state: { mensaje: 'Vehículo registrado correctamente.' },
      })
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo registrar el vehículo.'))
    } finally {
      setGuardando(false)
    }
  }

  // Filtrar marcas por búsqueda
  const marcasFiltradas = marcas.filter((m) =>
    m.nombre.toLowerCase().includes(busquedaMarca.toLowerCase()),
  )

  return (
    <div className="mx-auto w-full max-w-6xl space-y-5">
      <EncabezadoPagina
        etiqueta="Flota del taller"
        titulo="Nuevo vehículo"
        descripcion="Registra una unidad con su ficha técnica completa. Usa el catálogo para autollenar datos."
        acciones={
          <Link to="/vehiculos" className={clasesBoton('secundario')}>
            <ArrowLeft className="h-3.5 w-3.5" />
            Volver a vehículos
          </Link>
        }
      />

      {errorClientes && (
        <div
          role="alert"
          className="flex flex-col items-start gap-3 rounded-panel border border-negative/30 bg-negative/10 px-4 py-3.5 text-[12px] text-negative sm:flex-row sm:items-center sm:justify-between"
        >
          <p>{errorClientes}</p>
          <button
            type="button"
            onClick={() => setRecargaClientes((v) => v + 1)}
            className="rounded-panel border border-negative/30 px-3 py-2 font-medium transition hover:border-negative/60"
          >
            Reintentar
          </button>
        </div>
      )}

      {error && !errorClientes && (
        <div
          role="alert"
          className="rounded-panel border border-negative/30 bg-negative/10 px-4 py-3.5 text-[12px] text-negative"
        >
          {error}
        </div>
      )}

      <form onSubmit={enviar}>
        {/* Panel: Cliente y placas */}
        <Panel>
          <PanelCabecera
            titulo="Datos básicos"
            descripcion="Cliente dueño e identificación de la unidad. Obligatorio."
          />
          <div className="grid gap-4 p-4 sm:grid-cols-2 sm:p-5">
            <div className="sm:col-span-2">
              <CampoTexto
                id="vehiculo-buscar-cliente"
                etiqueta="Buscar cliente"
                type="search"
                value={busquedaCliente}
                onChange={(e) => setBusquedaCliente(e.target.value)}
                placeholder="Nombre, correo, teléfono o ID"
                autoComplete="off"
                disabled={cargandoClientes || guardando}
              />
              <p className="mt-1.5 text-[11px] text-faint">
                {cargandoClientes
                  ? 'Cargando directorio…'
                  : `${clientesFiltrados.length} de ${clientes.length} clientes`}
              </p>
            </div>

            <div className="sm:col-span-2">
              <CampoSelect
                id="vehiculo-cliente"
                etiqueta="Cliente dueño *"
                value={clienteId}
                onChange={(e) => setClienteId(e.target.value)}
                disabled={cargandoClientes || guardando}
              >
                <option value="">
                  {cargandoClientes ? 'Cargando clientes…' : 'Selecciona un cliente'}
                </option>
                {clientesFiltrados.map((cliente) => (
                  <option key={cliente.id} value={cliente.id}>
                    {cliente.correo
                      ? `${cliente.nombre} (${cliente.correo}) - ID: ${cliente.id}`
                      : `${cliente.nombre} - ID: ${cliente.id}`}
                  </option>
                ))}
              </CampoSelect>
              {!cargandoClientes &&
                clientes.length > 0 &&
                clientesFiltrados.length === 0 && (
                  <p className="mt-1.5 text-[11px] text-amber-300">
                    Ningún cliente coincide con “{busquedaCliente.trim()}”.
                  </p>
                )}
            </div>

            <CampoTexto
              id="vehiculo-placas"
              etiqueta="Placas *"
              value={placas}
              onChange={(e) => setPlacas(e.target.value)}
              placeholder="Ej. PPG-009-I"
              maxLength={20}
              autoComplete="off"
              disabled={guardando}
            />

            <CampoTexto
              id="vehiculo-vin"
              etiqueta="VIN"
              value={vin}
              onChange={(e) => setVin(e.target.value)}
              placeholder="Número de serie de 17 caracteres"
              maxLength={50}
              autoComplete="off"
              disabled={guardando}
            />
          </div>
        </Panel>

        {/* Panel: Catálogo Marca/Modelo + Ficha técnica en secciones plegables */}
        <Panel>
          <PanelCabecera
            titulo="Catálogo y ficha técnica"
            descripcion="Selecciona marca y modelo del catálogo para autollenar tipo de carrocería. Puedes escribir 'Otro' manualmente."
          />

          <div className="grid gap-4 p-4 sm:grid-cols-2 sm:p-5">
            {/* Marca con búsqueda */}
            <div className="sm:col-span-2 space-y-2">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-faint" />
                <input
                  type="text"
                  className="w-full rounded-panel border border-line bg-white/[0.02] pl-9 pr-3 py-2 text-[12px] text-foreground placeholder:text-faint"
                  value={busquedaMarca}
                  onChange={(e) => setBusquedaMarca(e.target.value)}
                  placeholder="Filtrar marca en catálogo…"
                  disabled={guardando}
                />
              </div>
              <div className="relative">
                <CampoSelect
                  id="vehiculo-marca"
                  etiqueta="Marca *"
                  value={marca}
                  onChange={(e) => {
                    const val = e.target.value
                    setMarca(val)
                    if (val !== 'Otro') {
                      setMarcaPersonalizada('')
                    }
                    if (!val || val === 'Otro') {
                      setModelos([])
                      setModeloId(null)
                    }
                  }}
                  disabled={cargandoMarcas || guardando}
                >
                  <option value="">Selecciona una marca o elige 'Otro'</option>
                  {marcasFiltradas.map((m) => (
                    <option key={m.id} value={m.nombre}>
                      {m.nombre}
                    </option>
                  ))}
                  <option value="Otro">Otro (escribir manualmente)</option>
                </CampoSelect>
                {cargandoMarcas && (
                  <div className="absolute right-3 top-1/2 -translate-y-1/2 h-4 w-4 animate-spin text-faint border-2 border-current border-t-transparent rounded-full" />
                )}
              </div>
              {marca === 'Otro' && (
                <CampoTexto
                  id="vehiculo-marca-personalizada"
                  etiqueta="Escribe la marca *"
                  value={marcaPersonalizada}
                  onChange={(e) => setMarcaPersonalizada(e.target.value)}
                  placeholder="Ej. Pagani, Koenigsegg, Lotus"
                  maxLength={50}
                  disabled={guardando}
                />
              )}
            </div>

            {/* Modelo dependiente */}
            <div className="sm:col-span-2">
              <CampoSelect
                id="vehiculo-modelo-catalogo"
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
              id="vehiculo-modelo-libre"
              etiqueta="Modelo * (manual si no está en catálogo)"
              value={modelo}
              onChange={(e) => setModelo(e.target.value)}
              placeholder="Ej. 911 Carrera S"
              maxLength={50}
              disabled={guardando}
            />

            <CampoTexto
              id="vehiculo-version"
              etiqueta="Versión"
              value={version}
              onChange={(e) => setVersion(e.target.value)}
              placeholder="Ej. GTB, Sportback, Competition"
              maxLength={80}
              disabled={guardando}
            />

            <CampoTexto
              id="vehiculo-anio"
              etiqueta="Año *"
              type="number"
              min={1900}
              max={ANIO_ACTUAL + 1}
              value={anio}
              onChange={(e) => setAnio(e.target.value)}
              disabled={guardando}
            />

            <CampoTexto
              id="vehiculo-color"
              etiqueta="Color exterior"
              value={color}
              onChange={(e) => setColor(e.target.value)}
              placeholder="Ej. Gris"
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
                          id="vehiculo-tipo-carroceria"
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
                          id="vehiculo-motor"
                          etiqueta="Motor"
                          value={motor}
                          onChange={(e) => setMotor(e.target.value)}
                          placeholder="Ej. 3.9 V8 Twin-Turbo, 4.0 Flat-6"
                          maxLength={80}
                          disabled={guardando}
                        />
                        <CampoTexto
                          id="vehiculo-cilindros"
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
                          id="vehiculo-potencia"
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
                          id="vehiculo-numero-motor"
                          etiqueta="Número de motor"
                          value={numeroMotor}
                          onChange={(e) => setNumeroMotor(e.target.value)}
                          placeholder="Ej. F136IB"
                          maxLength={50}
                          disabled={guardando}
                        />
                        <CampoSelect
                          id="vehiculo-transmision"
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
                          id="vehiculo-traccion"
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
                          id="vehiculo-combustible"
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
                          id="vehiculo-color-interior"
                          etiqueta="Color interior"
                          value={colorInterior}
                          onChange={(e) => setColorInterior(e.target.value)}
                          placeholder="Ej. Rojo, Negro, Beige"
                          maxLength={40}
                          disabled={guardando}
                        />
                        <CampoTexto
                          id="vehiculo-numero-puertas"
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
                          id="vehiculo-ultimo-servicio"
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
                          id="vehiculo-notas-tecnicas"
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
                  </div>
                )}
              </div>
            ))}
          </div>
        </Panel>

        {/* Panel: Kilometraje y valor */}
        <Panel>
          <PanelCabecera
            titulo="Kilometraje y valor"
            descripcion="Datos económicos y de kilometraje para la orden y custodia."
          />
          <div className="grid gap-4 p-4 sm:grid-cols-2 sm:p-5">
            <CampoTexto
              id="vehiculo-kilometraje"
              etiqueta="Kilometraje de entrada"
              type="number"
              min={0}
              step={1}
              value={kilometraje}
              onChange={(e) => setKilometraje(e.target.value)}
              placeholder="Ej. 18500"
              disabled={guardando}
            />

            <CampoTexto
              id="vehiculo-valor"
              etiqueta="Valor aproximado (MXN)"
              type="number"
              min={0}
              step="0.01"
              value={valor}
              onChange={(e) => setValor(e.target.value)}
              placeholder="Ej. 980000"
              disabled={guardando}
            />
          </div>
        </Panel>

        <div className="flex flex-col-reverse gap-2 border-t border-line px-4 py-4 sm:flex-row sm:justify-end sm:px-5">
          <Link to="/vehiculos" className={clasesBoton('secundario')}>
            Cancelar
          </Link>
          <Boton type="submit" disabled={guardando || cargandoClientes || Boolean(errorClientes)}>
            {guardando ? 'Registrando…' : 'Registrar vehículo'}
          </Boton>
        </div>
      </form>
    </div>
  )
}