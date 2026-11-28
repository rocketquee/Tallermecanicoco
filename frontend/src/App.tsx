import { lazy } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from './components/layout/Layout'
import { RutaPorRol } from './components/layout/RutaPorRol'
import { RutaProtegida } from './components/layout/RutaProtegida'
import { AuthProvider } from './context/AuthContext'
import { Login } from './pages/login/Login'
import { ModuloProximamente } from './pages/sistema/ModuloProximamente'
import { NoEncontrada } from './pages/sistema/NoEncontrada'
import type { RolUsuario } from './types/auth'

/*
 * Cada pantalla se descarga en su propio chunk al abrir la ruta. La entrada
 * solo lleva el armazón (React, router y autenticación), así que el primer
 * pintado no paga el peso de inventario, proveedores u órdenes.
 *
 * `Login` se queda estática a propósito: es la primera pantalla del personal
 * que todavía no tiene sesión y no conviene añadirle una petición extra.
 */
const Dashboard = lazy(() =>
  import('./pages/dashboard/Dashboard').then((modulo) => ({
    default: modulo.Dashboard,
  })),
)
const ListaClientes = lazy(() =>
  import('./pages/clientes/ListaClientes').then((modulo) => ({
    default: modulo.ListaClientes,
  })),
)
const NuevoCliente = lazy(() =>
  import('./pages/clientes/NuevoCliente').then((modulo) => ({
    default: modulo.NuevoCliente,
  })),
)
const ClienteDetalle = lazy(() =>
  import('./pages/clientes/ClienteDetalle').then((modulo) => ({
    default: modulo.ClienteDetalle,
  })),
)
const Vehiculos = lazy(() =>
  import('./pages/vehiculos/Vehiculos').then((modulo) => ({
    default: modulo.Vehiculos,
  })),
)
const NuevoVehiculo = lazy(() =>
  import('./pages/vehiculos/NuevoVehiculo').then((modulo) => ({
    default: modulo.NuevoVehiculo,
  })),
)
const OrdenesServicio = lazy(() =>
  import('./pages/ordenes/OrdenesServicio').then((modulo) => ({
    default: modulo.OrdenesServicio,
  })),
)
const DetalleOrden = lazy(() =>
  import('./pages/ordenes/DetalleOrden').then((modulo) => ({
    default: modulo.DetalleOrden,
  })),
)
const NuevaOrden = lazy(() =>
  import('./pages/ordenes/NuevaOrden').then((modulo) => ({
    default: modulo.NuevaOrden,
  })),
)
const Inventario = lazy(() =>
  import('./pages/inventario/Inventario').then((modulo) => ({
    default: modulo.Inventario,
  })),
)
const Proveedores = lazy(() =>
  import('./pages/proveedores/Proveedores').then((modulo) => ({
    default: modulo.Proveedores,
  })),
)
const Autorizaciones = lazy(() =>
  import('./pages/autorizaciones/Autorizaciones').then((modulo) => ({
    default: modulo.Autorizaciones,
  })),
)
const Pagos = lazy(() =>
  import('./pages/pagos/Pagos').then((modulo) => ({
    default: modulo.Pagos,
  })),
)
const Configuracion = lazy(() =>
  import('./pages/configuracion/Configuracion').then((modulo) => ({
    default: modulo.Configuracion,
  })),
)

/**
 * Módulos que todavía no tienen pantalla propia. Todos comparten la misma
 * vista vacía para conservar el fondo, la tipografía y los tokens del panel.
 * `roles` replica los permisos del menú lateral para que la ruta no quede
 * accesible escribiendo la URL a mano.
 */
const MODULOS_EN_CONSTRUCCION: ReadonlyArray<{
  ruta: string
  titulo: string
  descripcion: string
  roles: RolUsuario[]
}> = [
  {
    ruta: '/facturacion',
    titulo: 'Facturación',
    descripcion: 'Comprobantes fiscales, datos del emisor y cancelaciones.',
    roles: ['Administrador'],
  },
  {
    ruta: '/reportes',
    titulo: 'Reportes',
    descripcion:
      'Indicadores del taller, carga de trabajo y desempeño por mecánico.',
    roles: ['Administrador'],
  },
]

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />

          <Route element={<RutaProtegida />}>
            <Route element={<Layout />}>
              <Route path="/dashboard" element={<Dashboard />} />

              <Route path="/clientes" element={<ListaClientes />} />
              <Route path="/clientes/nuevo" element={<NuevoCliente />} />
              <Route path="/clientes/:id" element={<ClienteDetalle />} />
              <Route path="/vehiculos" element={<Vehiculos />} />
              <Route path="/vehiculos/nuevo" element={<NuevoVehiculo />} />
              <Route path="/ordenes" element={<OrdenesServicio />} />
              <Route path="/ordenes/:id" element={<DetalleOrden />} />

              {/* Rutas que solo puede abrir Administración o Recepción. */}
              <Route element={<RutaPorRol roles={['Administrador', 'Recepcion']} />}>
                <Route path="/inventario" element={<Inventario />} />
                <Route path="/ordenes/nuevo" element={<NuevaOrden />} />
                <Route path="/proveedores" element={<Proveedores />} />
                <Route path="/autorizaciones" element={<Autorizaciones />} />
              </Route>

              {/* Rutas exclusivas del Administrador. */}
              <Route element={<RutaPorRol roles={['Administrador']} />}>
                <Route path="/pagos" element={<Pagos />} />
                <Route path="/configuracion" element={<Configuracion />} />
              </Route>

              {MODULOS_EN_CONSTRUCCION.map(
                ({ ruta, titulo, descripcion, roles }) => (
                  <Route key={ruta} element={<RutaPorRol roles={roles} />}>
                    <Route
                      path={ruta}
                      element={
                        <ModuloProximamente
                          titulo={titulo}
                          descripcion={descripcion}
                        />
                      }
                    />
                  </Route>
                ),
              )}

              <Route path="*" element={<NoEncontrada />} />
            </Route>
          </Route>

          <Route path="/" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
