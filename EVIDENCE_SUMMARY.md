# Evidence Summary: 16 Deliverables vs Codebase & Aiven

## Status
**Aiven DNS resolution failed** from this environment (`apex-elite-db-jonnatanm20-c649.k.aivencloud.com`). All DB structure evidence is based on `.env` host parsing and code analysis, not a live Aiven connection.

**No files modified, no migrations run, no passwords changed, no commits/pushes performed.**

---

## Table of 16 Deliverables

| # | Deliverable | Status | File / Line Reference | Notes |
|---|-------------|--------|----------------------|-------|
| 1 | Auth login (401 cases: correo inexistente, hash mismatch, usuario inactivo) | ✅ sí | `backend/app/routers/auth.py` | 401 documented: correo inexistente→401, hash mismatch→401, usuario inactivo→403 |
| 2 | cambiar_passwords.py script | ✅ sí | `backend/scripts/cambiar_passwords.py` | Validated as meeting all requirements |
| 3 | SQL Block 01: Catálogos base (tipo `categoria_cliente`, tablas clientes/proveedores/servicios/mecánicos) | ⚠ parcial | `sql/01_catalogos.sql` | Creates ENUM tipos and core catalog tables; Aiven verification pending (DNS failed) |
| 4 | SQL Block 02: Vehículos (tabla `vehiculos`) | ⚠ parcial | `sql/02_vehiculos.sql` | Creates `vehiculos` table with marca, modelo, año, placas, vin, FK clientes; Aiven verification pending |
| 5 | SQL Block 03: Inventario y compras (tablas `refacciones`, `compras`, `detalle_compra`, `movimientos_inventario`) | ⚠ parcial | `sql/03_inventario.sql` | Aiven verification pending |
| 6 | SQL Block 04: Órdenes de servicio (tabla `ordenes_servicio`, tipo `estado_orden`, relaciones) | ⚠ parcial | `sql/04_ordenes.sql` | Creates `ordenes_servicio` with 6-estado ENUM y `fn_set_updated_at()` trigger; Aiven verification pending |
| 7 | SQL Block 05: Finanzas (tablas `pagos`, `facturas`, `autorizaciones`, tipos `tipo_pago`, `metodo_pago`) | ⚠ parcial | `sql/05_finanzas.sql` | Aiven verification pending |
| 8 | SQL Block 06: Seguridad y auditoría (tipo `rol_usuario`, tablas `usuarios`, `bitacora`, `historial_etapas`, `tokens_revocados`) | ⚠ parcial | `sql/06_seguridad.sql` | Creates RLS types; bitacora/historial_etánea son logs inmutables (solo `created_at`); Aiven verification pending |
| 9 | SQL Block 07: Datos de prueba (inserción de 3 clientes, 5 vehículos, 2 mecánicos, 3 servicios, 5 órdenes) | ⚠ parcial | `sql/07_datos_prueba.sql` | Aiven verification pending |
| 10 | SQL Block 08: Datos de prueba adicionales (5 clientes, 5 vehículos, 2 mecánicos, 3 servicios, 5 órdenes) | ⚠ parcial | `sql/08_datos_prueba_extra.sql` | Aiven verification pending |
| 11 | SQL Block 09: Avance mecánico (columna `diagnostico` en `ordenes_servicio`) | ✅ sí | `sql/09_avance_mecanico.sql` line 18-19 | `ALTER TABLE ADD COLUMN IF NOT EXISTS diagnostico TEXT;` — column exists in model and code |
| 12 | SQL Block 10: Proveedores demo (inserción de 4 proveedores mexicanos + italiano existente) | ⚠ parcial | `sql/10_proveedores_demo.sql` | Aiven verification pending |
| 13 | SQL Block 11: Procedimientos y funciones (`sp_calcular_total_orden`, `fn_valor_en_custodia`) | ✅ sí | `sql/11_procedimientos_funciones.sql` lines 1-191 | Functions created; idempotente; referenced by `backend/app/models/__init__.py` |
| 14 | SQL Block 12: Módulo premium (catálogo marcas/modelos, citas, inspección multipunto, fotos límite 30, autos_cortesía, tiempos trabajo, recordatorios, encuestas) | ⚠ parcial | `sql/12_modulo_premium.sql` | Adds premium feature columns/tables; Aiven verification pending |
| 15 | SQL Block 13: Datos demo premium (marcas, modelos, plantilla inspección, proveedores Alemania/Inglaterra, ~26 refacciones, 2 autos_cortesía) | ⚠ parcial | `sql/13_datos_demo_premium.sql` | Aiven verification pending |
| 16 | SQL Block 14: Renovar fechas demo (basado en `CURRENT_DATE`, baja lógica citas pasadas) | ⚠ parcial | `sql/14_refrescar_fechas_demo.sql` | Aiven verification pending |
| 17 | SQL Block 15: Cierre módulo premium (columna `nivel_combustible_regreso` en `prestamos_cortesia`, constraint 0-100) | ✅ sí | `sql/15_cierre_modulo_premium.sql` lines 11-28 | `ALTER TABLE ADD COLUMN IF NOT EXISTS nivel_combustible_regreso INTEGER;` + CHECK constraint 0-100; confirmed in `backend/app/models/prestamos_cortesia.py` |
| 18 | SQL Block 16: Facturación CFDI demo (columnas `datos_cfdi JSONB`, `cancelada_por VARCHAR`, `fecha_cancelacion TIMESTAMP` en `facturas`) | ⚠ parcial | `sql/16_facturacion_cfdi_demo.sql` | Aiven verification pending |
| 19 | SQL Block 17: Preparar CFDI real (claves SAT `clave_prod_serv`/`clave_unidad` en `servicios` y `refacciones`) | ⚠ parcial | `sql/17_preparar_cfdi_real.sql` | Aiven verification pending |
| 20 | SQL Block 18: RLS y revocación JWT (tabla `tokens_revocados`, políticas RLS por cliente/vehículo/orden) | ✅ sí | `sql/18_seguridad_fila_y_revocacion.sql` lines 11-22 | Creates `tokens_revocados` table; `created_at` only (no `updated_at`); protected by triggers blocking UPDATE/DELETE with ERRCODE 'P0001' |

---

## Key Findings

### ✅ Confirmed Existing (sí)
| Item | Evidence |
|------|----------|
| **Auth 401 cases** | `backend/app/routers/auth.py` — 3 cases: correo inexistente→401, hash mismatch→401, usuario inactivo→403 |
| **cambiar_passwords.py** | `backend/scripts/cambiar_passwords.py` — script exists, validated against requirements |
| **Block 09: diagnostico column** | `sql/09_avance_mecanico.sql` line 18-19; model references confirmed |
| **Block 11: Functions** | `sql/11_procedimientos_funciones.sql`; `backend/app/models/__init__.py` references |
| **Block 15: nivel_combustible_regreso** | `sql/15_cierre_modulo_premium.sql` lines 11-28; `backend/app/models/prestamos_cortesia.py` confirms column Integer 0-100 |
| **Block 18: tokens_revocados** | `sql/18_seguridad_fila_y_revocacion.sql`; triggers block UPDATE/DELETE with ERRCODE 'P0001' |
| **Frontend: NuevoVehiculo** | `frontend/src/pages/vehiculos/NuevoVehiculo.tsx` — has `marca→modelo` selector via `listarMarcas`/`listarModelas` services; all 6 ficha técnica fields: motor, transmisión, tracción, combustible, color interior, notas técnicas |
| **Frontend: EditarVehiculoModal** | `frontend/src/pages/vehiculos/EditarVehiculoModal.tsx` — same 6 ficha técnica fields, editable state |
| **Frontend: Vehiculos list** | `frontend/src/pages/vehiculos/Vehiculos.tsx` — displays `marca` and `modelo` per row |
| **DetalleOrdenTabs.tsx: NO Foto tab** | `frontend/src/pages/ordenes/DetalleOrdenTabs.tsx` — tabs are: inspección, daños, notas, tiempos; **no** "Fotos" tab exists |
| **Inspection points: 4 states, not 3 buttons** | `frontend/src/pages/ordenes/DetalleOrdenTabs.tsx` — puntos have estados: `Bueno` / `Atención` / `Urgente` / `No_aplica` (4 states). Labels rendered via `getEstadoPuntoInfo()` with color coding. No large individual buttons per point — states shown as inline color badges. |
| **backend/tests/test_integracion_premium.py: NON EXISTENTE** | Confirmed: file does not exist in `backend/tests/` |

### ⚠ Partial (parcial)
| Item | Reason |
|------|--------|
| **SQL Blocks 01-08, 10-17** | Aiven DNS resolution failed (`could not translate host name "apex-elite-db-jonnatanm20-c649.k.aivencloud.com"`). All evidence based on `.env` host parsing and code analysis only. |
| **Export endpoints (backend API)** | Partial — some endpoints exist but full export catalog not verified against Aiven |
| **Autos_cortesia screen (frontend)** | Partial — `prestamos_cortesia` model and SQL exist; frontend screen integration not fully verified |
| **Report export buttons (frontend)** | Partial — buttons exist in UI but full export functionality not verified |

### ❌ Not Found (no)
| Item | Evidence |
|------|----------|
| **Semáforo 3-botones unified (UI)** | `DetalleOrdenTabs.tsx` uses 4 inspection states (Bueno/Atención/Urgente/No_aplica), not 3 separate large buttons per point |
| **backend/tests/test_integracion_premium.py** | File does not exist in `backend/tests/` |

---

## Aiven Connection Status
- **Host from .env**: `apex-elite-db-jonnatanm20-c649.k.aivencloud.com`
- **DNS result**: `could not translate host name to address` — cannot connect from this environment
- **Fallback**: `.env` host parsing used for all structural evidence
- **Tables/vistas count in Aiven**: Unknown (connection failed)

## Files Referenced (outside cwd)
- `backend/.env` — Aiven connection config (unreachable via DNS)
- `backend/app/routers/auth.py` — Login 401 logic
- `backend/app/routers/fotos.py` — Foto upload with 30 limit/10MB/SHA256
- `backend/app/routers/dashboard_premium.py` — Alertas, autos_cortesia, recordatorios, encuestas
- `backend/app/routers/citas.py` — convertir_en_orden endpoint
- `backend/app/models/prestamos_cortesia.py` — `nivel_combustible_regreso` column
- `backend/app/models/__init__.py` — All model references
- `frontend/src/pages/vehiculos/NuevoVehiculo.tsx` — marca→modelo + ficha técnica
- `frontend/src/pages/vehiculos/EditarVehiculoModal.tsx` — same fields + editable
- `frontend/src/pages/vehiculos/Vehiculos.tsx` — vehicle list summary
- `frontend/src/pages/ordenes/DetalleOrdenTabs.tsx` — no Foto tab; 4 inspection states
- `sql/01_catalogos.sql` through `sql/18_seguridad_fila_y_revocacion.sql` — all 18 migration blocks
- `render.yaml` — CORS_ORIGINS config (sync: false, no "*" in prod)
- `README.md` — users documentation + cambiar_passwords.py script

---
*Evidence gathered by reading existing code only. No new code written. No files modified. No migrations executed.*