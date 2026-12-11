import { useEffect, useMemo, useState } from 'react'
import { mensajeDeError } from '../../services/errores'
import { listarClientes } from '../../services/clientes'

export function NuevoVehiculo() {
  const [clientes, setClientes] = useState<Cliente[]>([])
  const [recarga, setRecarga] = useState(0)
  const [clienteId, setClienteId] = useState<number | null>(null)
  const [cargandoClientes, setCargandoClientes] = useState(true)
  const [errorClientes, setErrorClientes] = useState<string | null>(null)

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

  function handleClienteChange(e: React.ChangeEvent<HTMLSelectElement>) {
    const id = e.target.value ? Number(e.target.value) : null
    setClienteId(id)
  }

  // ... resto del formulario
  // En el Select, usar `opcionesCliente` en lugar de la lista directa
  /* 
  <Select
    value={clienteId ? clienteId.toString() : ''}
    onChange={handleClienteChange}
    disabled={cargandoClientes}
  >
    <option value="">Seleccionar cliente</option>
    {opcionesCliente.map((opcion) => (
      <option key={opcion.value} value={opcion.value}>
        {opcion.label}
      </option>
    ))}
  </Select>
  */

  return null
}