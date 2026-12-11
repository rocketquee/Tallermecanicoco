import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, Plus, RefreshCw } from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoCheckbox } from '../../components/formularios/CampoCheckbox'
import { CampoSelect } from '../../components/formularios/CampoSelect'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { clasesBoton } from '../../components/ui/estilosBoton'
import { EncabezadoPagina } from '../../components/ui/EncabezadoPagina'
import { mensajeDeError } from '../../services/errores'
import { obtenerUsuario } from '../../services/sesion'
import type { AnioModelo, CatalogoMarca, CatalogoModelo, Vehiculo } from '../../types/vehiculos'
import { listarClientes } from '../../services/clientes'
import { listarMarcas } from '../../services/marcas'
import { listarModelos } from '../../services/modelos'
import { listarServicios } from '../../services/servicios'
import { listarRefacciones } from '../../services/refacciones'
import { RefaccionInventario } from '../../types/inventario'

// ... (comentarios y tipos iniciales)

export function NuevoVehiculo() {
  const usuario = obtenerUsuario()
  const puedeGestionar =
    usuario?.rol === 'Administrador' || usuario?.rol === 'Recepcion'
  const esMecanico = usuario?.rol === 'Mecanico'

  const [clientes, setClientes] = useState<Cliente[]>([])
  const [marcas, setMarcas] = useState<CatalogoMarca[]>([])
  const [modelos, setModelos] = useState<CatalogoModelo[]>([])
  const [servicios, setServicios] = useState<Servicio[]>([])
  const [refacciones, setRefacciones] = useState<RefaccionInventario[]>([])
  const [clienteId, setClienteId] = useState<number | null>(null)
  const [marca, setMarca] = useState<string>('')
  const [modelo, setModelo] = useState<string>('')
  const [anio, setAnio] = useState<number | null>(null)
  const [color, setColor] = useState<string>('')
  const [kilometraje, setKilometraje] = useState<number | null>(null)
  const [valor, setValor] = useState<number | null>(null)
  const [cilindros, setCilindros] = useState<number | null>(null)
  const [potenciaHp, setPotenciaHp] = useState<number | null>(null)
  const [numeroPuertas, setNumeroPuertas] = useState<number | null>(null)
  const [numeroMotor, setNumeroMotor] = useState<string>('')
  const [numeroChasis, setNumeroChasis] = useState<string>('')
  const [tipoCarroceria, setTipoCarroceria] = useState<string>('')
  const [combustible, setCombustible] = useState<string>('')
  const [transmision, setTransmision] = useState<string>('')
  const [traccion, setTraccion] = useState<string>('')
  const [motor, setMotor] = useState<string>('')
  const [cilindrosRef, setCilindrosRef] = useState<number | null>(null)
  const [potenciaHpRef, setPotenciaHpRef] = useState<number | null>(null)
  const [numeroPuertasRef, setNumeroPuertasRef] = useState<number | null>(null)
  const [ultimoServicioKm, setUltimoServicioKm] = useState<number | null>(null)
  const [notasTecnicas, setNotasTecnicas] = useState<string>('')
  const [error, setError] = useState<string | null>(null)
  const [cargando, setCargando] = useState(false)
  const [cargandoClientes, setCargandoClientes] = useState(true)
  const [cargandoMarcas, setCargandoMarcas] = useState(true)
  const [cargandoModelos, setCargandoModelos] = useState(true)
  const [recarga, setRecarga] = useState(0)

  // ✅ SOLUCIÓN 1: Recargar clientes CADA VEZ que el componente se monta
  // y también cuando hay una recarga solicitada (nuevo cliente creado, etc.)
  useEffect(() => {
    let vigente = true
    setCargandoClientes(true)
    setErrorClientes(null)

    // Ejecutar listarClientes al montar y cada vez que cambia la recarga
    listarClientes({ limit: 100 })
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
  }, [recarga]) // ✅ Dependencia: recarga fuerza actualización

  // ✅ SOLUCIÓN 2: Transformar opciones del selector para mostrar Nombre (Correo) - ID: X
  const opcionesCliente = useMemo(() => {
    return clientes.map((cliente) => {
      // Construir el label: "Nombre (Correo) - ID: X"
      const nombreCompleto = `${cliente.nombre} ${cliente.apellido_paterno} ${cliente.apellido_materno || ''}`.trim()
      const correo = cliente.correo || ''
      // Si hay correo, mostrar: "Nombre (correo@email) - ID: 45"
      // Si no hay correo, mostrar: "Nombre - ID: 45"
      let label: string
      if (correo) {
        label = `${nombreCompleto} (${correo}) - ID: ${cliente.id}`
      } else {
        label = `${nombreCompleto} - ID: ${cliente.id}`
      }
      return { value: cliente.id, label }
    })
  }, [clientes])

  // ... resto del código (marcas, modelos, etc.)

  // Cuando se cambia el cliente seleccionado
  function handleClienteChange(e: React.ChangeEvent<HTMLSelectElement>) {
    const id = e.target.value ? Number(e.target.value) : null
    setClienteId(id)
  }

  // ... resto del formulario

  // En el Select, usar `opcionesCliente` en lugar de la lista directa
  // Ejemplo de cómo quedaría el Select:
  /*
  <CampoSelect
    id="seleccionar-cliente"
    etiqueta="Cliente dueño"
    value={clienteId ? clienteId.toString() : ''}
    onChange={handleClienteChange}
  >
    <option value="">Seleccionar cliente</option>
    {opcionesCliente.map((opcion) => (
      <option key={opcion.value} value={opcion.value}>
        {opcion.label}
      </option>
    ))}
  </CampoSelect>
  */

  // ... resto del componente
}