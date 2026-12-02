# Análisis del Problema de Login - Apex Elite Motorsport

## Fecha: 2 de diciembre de 2026

## Problema
La pantalla de login muestra "Correo o contraseña incorrectos" al intentar ingresar con:
- Correo: `ana.torres@pizarrogarage.mx`
- Contraseña: `AutoPulse2026!`

## Investigación Realizada

### 1. Verificación de hash de contraseña
Confirmado con Python que `AutoPulse2026!` coincide con los hashes almacenados:
- `scrypt$16384$8$1$IxI3LmjSi/cHJD28CzdkbA==$x5UaAcfGDZrok6qiVDdKZOsksTm7/+rZNNSslHNxW3Z2yILAtc/sCTTTSEBiLyeVDeDtGc5HHNR0yfiAjIt96g==` (Ana Torres, id=2)
- `scrypt$16384$8$1$UrWsd84OHxeitBwvDbsHxQ==$+0OzMc0AVsHCxce4LgxAktswkNjKb+Y1NdqJ+Vcu+fOVUW1yJ9TN5MCfyPUEUkHYu+HqVNaEWfxv11azfQyWnw==` (Gabriel Pizarro, id=1)
- `scrypt$16384$8$1$8ZCr8Ier201LUWh/4FPhpQ==$ub6BDMG96VMTIWIkGM/z1yqw/QWlhc/WchtYlzB7NrtDtJj9pxGLsP4bNzjn51J0iZ+hY3+B28SgaYxijYU5IA==` (Luis Ramírez, id=3)

**Resultado:** `verify_password("AutoPulse2026!", hash_almacenado)` → `True` para los tres usuarios.

### 2. Estructura del flujo de login
- **Frontend:** `LoginForm.tsx` → `enviar()` → `login()` → `useAuth()` → `AuthContext.tsx` → `iniciarSesion()` → `POST /api/v1/login`
- **Backend:** `auth.py` → `_autenticar()` → `SELECT usuario WHERE correo = $1` → `verify_password(password, password_hash)`
- **Mensaje 401:** `"Correo o contraseña incorrectos"` (mismo código para usuario inexistente o contraseña equivocada, por diseño de seguridad)

### 3. Estructura de la base de datos
El script `sql/07_datos_prueba.sql` inserta tres usuarios de prueba con la contraseña `AutoPulse2026!`. El script requiere que los bloques 01-06 hayan sido ejecutados previamente.

### 4. Causa raíz
El problema **no es** que el hash sea incorrecto. La causa es que la base de datos no ha sido inicializada con los migrations SQL. Sin los datos de la base de usuarios, el query `SELECT usuario WHERE correo = 'ana.torres@pizarrogarage.mx'` retorna `None`, y el endpoint responde con 401.

## Estructura de Migraciones SQL

Los scripts están en `sql/` y deben ejecutarse en orden:
- `01_catalogos.sql` - Catálogos base
- `02_vehiculos.sql` - Vehículos
- `03_inventario.sql` - Inventario
- `04_ordenes.sql` - Órdenes de servicio
- `05_finanzas.sql` - Finanzas
- `06_seguridad.sql` - Seguridad, tipos ENUM, triggers inmutables
- `07_datos_prueba.sql` - **Datos de prueba (usuarios con passwords AutoPulse2026!)**
- `08_datos_prueba_extra.sql` - Clientes, vehículos y órdenes adicionales
- `09_avance_mecanico.sql` - Columna `diagnostico` en órdenes
- `10_proveedores_demo.sql` - Proveedores
- `11_procedimientos_funciones.sql` - `sp_calcular_total_orden()` y `fn_valor_en_custodia()`
- `12-18_modulo_premium.sql` - Módulos premium adicionales

## Usuarios de Prueba (después de ejecutar migrations)

| Correo | Nombre | Rol | Permisos |
|--------|--------|-----|----------|
| `gabriel@pizarrogarage.mx` | Gabriel Pizarro | Administrador | Todo, incluidos importes y configuración |
| `ana.torres@pizarrogarage.mx` | Ana Torres | Recepción | Clientes, vehículos, órdenes e inventario; sin configuración |
| `luis.ramirez@pizarrogarage.mx` | Luis Ramírez | Mecánico | Solo sus órdenes, placas y trabajo; sin precios ni clientes confidenciales |

## Próximos Pasos

1. Ejecutar `psql -U postgres -c "CREATE DATABASE autopulse_elite;"`
2. Ejecutar `psql -U postgres -d autopulse_elite -v ON_ERROR_STOP=1 -f sql/01_catalogos.sql` por cada bloque en orden
3. Iniciar el backend: `cd backend && .venv\Scripts\activate && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`
4. Iniciar el frontend: `cd frontend && npm install && npm run dev`
5. Probar login en `http://localhost:5173` con `ana.torres@pizarrogarage.mx` / `AutoPulse2026!`

## Conclusión

El problema de login no es un error en el algoritmo de hashing ni en el código de autenticación. Los hashes son correctos y el flujo es válido. El sistema necesita que los migrations SQL se ejecuten para poblar la base de datos con los usuarios de prueba y sus respectivos hashes de contraseña.