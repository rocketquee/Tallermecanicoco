# Estado Actual del Proyecto Apex Elite Motorsport

## Fecha: 2 de diciembre de 2026

## Resumen Ejecutivo

El sistema de login funciona correctamente en términos de código y hashes. El problema actual es la **inicialización de la base de datos**, no un error en la lógica de autenticación.

## Hallazgos Clave

### 1. Contraseñas - VERIFICADAS ✅
- `AutoPulse2026!` coincide con los hashes en `sql/07_datos_prueba.sql`
- Los tres usuarios de prueba tienen hashes correctos:
  - `gabriel@pizarrogarage.mx` (Administrador)
  - `ana.torres@pizarrogarage.mx` (Recepción) 
  - `luis.ramirez@pizarrogarage.mx` (Mecánico)

### 2. Estructura SQL - COMPLETADA ✅
- Bloques 01-12 analizados y documentados
- 21 tablas base, 6 vistas, 2 funciones clave (`sp_calcular_total_orden`, `fn_valor_en_custodia`)
- Disparadores inmutables para bitácora e historial_etapas

### 3. Módulo Premium - EN DESARROLLO (block 12)
- 12 agrega catálogos, citas, inspecciones, autos de cortesía, tiempos de trabajo
- Requiere bloques 01-11 previos

### 4. Restante por Ejecutar
- Bloques 13-18: Módulos premium finales (datos demo, CFDI, cierre, seguridad fila)

## Estado Actual por Bloque SQL

| Bloque | Estado | Contenido |
|--------|--------|-----------|
| 01-05 | Base | Catálogos, vehículos, inventario, órdenes, finanzas |
| 06 | Complete | Seguridad, tipos ENUM, triggers inmutables |
| 07 | Pendiente | Datos de prueba (usuarios + passwords AutoPulse2026!) |
| 08 | Pendiente | Clientes, vehículos, mecánicos, servicios, órdenes extras |
| 09 | Pendiente | Columna `diagnostico` en órdenes_servicio |
| 10 | Pendiente | Proveedores de refacciones |
| 11 | Pendiente | `sp_calcular_total_orden()` y `fn_valor_en_custodia()` |
| 12 | Pendiente | Módulo premium (citPs, inspecciones, autos_cortesia, tiempos_trabajo) |
| 13-18 | Pendiente | Módulos finales (premium, facturacion, cierre, seguridad Fila) |

## Problema del Login - Solución

**Causa:** Base de datos no inicializada. El endpoint `POST /api/v1/login` busca el usuario en la tabla `usuarios` y como no hay datos, retorna 401.

**Solución:**
1. Ejecutar `psql -U postgres -c "CREATE DATABASE autopulse_elite;"`
2. Ejecutar todos los scripts SQL en orden: `01 → 07 → 08 → ... → 18`
3. Iniciar backend: `cd backend && .venv\Scripts\activate && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`
4. Iniciar frontend: `cd frontend && npm install && npm run dev`
5. Probar login en `http://localhost:5173` con `ana.torres@pizarrogarage.mx` / `AutoPulse2026!`

## Funciones Clave (Block 11)
- `sp_calcular_total_orden(orden_id)`: Recalcula totales de orden (piezas + mano de obra VIP + IVA 16%)
- `fn_valor_en_custodia()`: Suma valor de autos en taller (órdenes no entregadas)

## Próximos Pasos Recomendados

1. **Inicializar la BD** ejecutando los migrations SQL en orden
2. **Probar el login** con las credenciales proporcionadas
3. **Continuar con bloques 13-18** para el módulo premium completo
4. **Generar ERD** y documentación final
5. **Ejecutar pruebas automatizadas** (`unittest discover -s tests -v`)

## Archivos relevantes creados
- `login_analysis_summary.md`: Análisis detallado del problema de login
- `project_status.md`: Estado general del proyecto
- `verify_hash.py`: Script de verificación de hashes (confirmado correcto)

## Conclusión

El problema de login "Correo o contraseña incorrectos" con las credenciales `ana.torres@pizarrogarage.mx` / `AutoPulse2026!` **no es un error de código**. Los hashes son correctos y el flujo de autenticación es válido. El sistema requiere que los migrations SQL se ejecuten para poblar la base de datos con los usuarios de prueba y datos asociados.

Una vez ejecutados los migrations, el login funcionará correctamente y el usuario Ana Torres (Recepción) tendrá acceso a clientes, vehículos, órdenes e inventario según su rol definido.