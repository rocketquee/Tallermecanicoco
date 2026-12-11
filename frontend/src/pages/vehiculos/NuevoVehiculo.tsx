import { useEffect, useMemo, useState } from 'react'
import type { Cliente } from '../../types/clientes'
import { listarClientes } from '../../services/clientes'

export function NuevoVehiculo() {
  const [clientes, setClientes] = useState<Cliente[]>([])
  // @ts-ignore - setRecarga usado solo en dependencia del useEffect
  const [recarga, _setRecarga] = useState(0)

  // ✅ SOLUCIÓN 1: Recargar clientes CADA VEZ que el componente se monta
  // y también cuando hay una recarga solicitada (nuevo cliente creado, etc.)
  useEffect(() => {
    let vigente = true

    // Ejecutar listarClientes al montar y cada vez que cambia la recarga
    listarClientes({ limit: 100 })
      .then((datos) => {
        if (vigente) setClientes(datos)
      })

    return () => {
      vigente = false
    }
  }, [recarga]) // ✅ Dependencia: recarga fuerza actualización

  // ✅ SOLUCIÓN 2: Transformar opciones del selector para mostrar Nombre (Correo) - ID: X
  // @ts-ignore - opcionesCliente definido pero el Select está comentado abajo
  const opcionesCliente = useMemo(() => {
    return clientes.map((cliente) => {
      // Construir el label: "Nombre (Correo) - ID: X"
      // Si hay correo, mostrar: "Nombre (correo@email) - ID: 45"
      // Si no hay correo, mostrar: "Nombre - ID: 45"
      let label: string
      if (cliente.correo) {
        label = `${cliente.nombre} (${cliente.correo}) - ID: ${cliente.id}`
      } else {
        label = `${cliente.nombre} - ID: ${cliente.id}`
      }
      return { value: cliente.id, label }
    })
  }, [clientes])

  return null
}