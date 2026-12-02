# Bloque 8 — Pruebas y estabilización

**Estado:** implementación completada; workflow de CI listo para su primera ejecución remota  
**Inicio:** 1 de diciembre de 2026

## Objetivo

Convertir los flujos críticos del sistema en comportamiento verificable y repetible, sin depender de datos de demostración ni modificar Aiven durante la suite normal.

## Reglas de trabajo

1. Las pruebas unitarias y de contrato HTTP **no se conectan a PostgreSQL**. La dependencia `get_db` se sustituye por una sesión controlada.
2. Las credenciales, contraseñas y secretos reales no se escriben en las pruebas.
3. Las pruebas de integración contra Aiven se ejecutan por separado y terminan en `ROLLBACK`.
4. Las pruebas usan `unittest`, incluido en Python. Solo se agrega `httpx` como dependencia de desarrollo para `fastapi.testclient.TestClient`.
5. Toda regresión encontrada debe quedar cubierta por una prueba antes de darla por cerrada.

## Ejecución local

Desde `backend` y usando siempre el intérprete del entorno virtual:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Las integraciones son comprobaciones independientes y transaccionales:

```powershell
# Módulo Premium
.\.venv\Scripts\python.exe scripts\demo_bloque7.py

# Órdenes, inventario, cobranza y autorizaciones
.\.venv\Scripts\python.exe scripts\demo_bloque8.py
```

`demo_bloque8.py` utiliza una transacción exterior y SAVEPOINTS para los `commit` internos de los routers. Antes de salir revierte explícitamente la transacción exterior y compara los conteos de todas las tablas utilizadas.

## Cobertura incorporada

| Archivo | Alcance |
|---|---|
| `tests/test_auth_api.py` | Login real mediante HTTP, contraseña incorrecta, correo desconocido, usuario inactivo, JWT vigente e inválido; nunca expone `password_hash`. |
| `tests/test_autorizacion.py` | Roles permitidos y denegados; el rol actual de la BD prevalece sobre el rol histórico del token. |
| `tests/test_seguridad.py` | scrypt, salts independientes, hashes malformados, expiración, tipo y firma de JWT. |
| `tests/test_privacidad.py` | Datos confidenciales y económicos ocultos al Mecánico, sin ocultarlos a Recepción. |
| `tests/test_rate_limit.py` | Límite por IP/correo, ventanas independientes, expiración y limpieza. |
| `tests/test_modelos_bloque7.py` | Modelos, relaciones, índices parciales y restricciones Premium. |
| `tests/test_transacciones_taller.py` | Avance de etapas, consumo y surtido de inventario, descuento VIP, IVA, bitácora, validaciones y rollback. |
| `tests/test_finanzas.py` | Saldos, anticipos, parcialidades, sobrepagos, liquidaciones, autorizaciones, rechazo, bloqueo y umbral exacto. |
| `tests/test_permisos_http.py` | Matriz HTTP de Administrador, Recepción y Mecánico para órdenes, catálogos, citas, autorizaciones, cobranza y usuarios. |

**Resultado:** 57 pruebas superadas sin conexión a la base de datos.

También se eliminaron los **25 errores y 7 advertencias** iniciales de ESLint. Se tiparon iconos, gráficas y reportes, se estabilizaron dependencias de hooks y se retiró código sin uso. `npm run lint` y `npm run build` terminan correctamente.

## Integración real con PostgreSQL

`backend/scripts/demo_bloque8.py` comprueba en Aiven, sin dejar registros:

- Alta de una orden y apertura de historial.
- Diagnóstico, mano de obra y consumo de refacciones.
- Total de $348,000 MXN desglosado en piezas, mano de obra e IVA.
- Rechazo de consumo con stock insuficiente y de sobrepagos.
- Entrada de inventario y trazabilidad en bitácora.
- Anticipo de $50,000 y saldo de $298,000.
- Avance a `Reparacion` y aprobación por monto alto.
- Reversión exterior completa y conteos idénticos antes/después.

## Integración continua

El workflow `.github/workflows/calidad.yml` tiene dos trabajos independientes:

- **Backend:** crea `backend/.venv`, instala `requirements-dev.txt` y ejecuta la suite sin PostgreSQL.
- **Frontend:** instala dependencias con `npm ci` y ejecuta ESLint y compilación de producción.

Se activa con `push` y `pull_request`. No contiene credenciales de Aiven ni ejecuta las integraciones contra la base real. Su primera ejecución remota ocurrirá cuando los cambios se envíen a GitHub.

## Criterio de cierre

- [x] Los flujos críticos tienen pruebas de éxito y de error.
- [x] Las pruebas normales no requieren credenciales ni modifican datos reales.
- [x] La matriz de roles queda verificada en HTTP.
- [x] Las integraciones con PostgreSQL terminan sin residuos.
- [x] Backend y frontend tienen un único flujo repetible de CI.
