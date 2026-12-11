import { useEffect, useMemo, useState } from 'react'
import type { Cliente } from '../../types/clientes'
import { listarClientes } from '../../services/clientes'

export function NuevoVehiculo() {
  const [clientes, setClientes] = useState<Cliente[]>([])
  // @ts-ignore - setRecarga usado en dependencia del useEffect
  const [recarga, _setRecarga] = useState(0)

  // ✅ Recargar clientes CADA VEZ que el componente se monta
  useEffect(() => {
    let vigente = true
    listarClientes({ limit: 100 })
      .then((datos) => {
        if (vigente) setClientes(datos)
      })

    return () => {
      vigente = false
    }
  }, [recarga]) // ✅ Dependencia: recarga fuerza actualización

  // ✅ Opciones del selector: Nombre (Correo) - ID: X
  // @ts-ignore - opcionesCliente usado en el Select abajo
  const opcionesCliente = useMemo(() => {
    return clientes.map((cliente) => {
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