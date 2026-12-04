# Fase 4 - Plan de Recuperación y Configuración de Despliegue

**Fecha:** Fri Dec 04 2026  
**Tipo:** Diagnóstico y planificación (sin modificaciones en producción)  
**Validador:** OpenCode Agent  

## 1. Diagnóstico de Vercel

### 1.1 Información del Proyecto
- **Framework frontend:** React 19.3.1 + Vite (build: `tsc -b && vite build`)
- **React Router DOM:** 7.18.5 (SPA con enrutamiento client-side)
- **Tailwind CSS:** 4.3.5
- **Archivo de configuración:** `frontend/vercel.json` (no en la raíz del proyecto)

### 1.2 Configuración Actual de Vercel (`frontend/vercel.json`)
```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "installCommand": "npm install",
  "buildCommand": "npm run build",
  "rewrites": [
    {
      "source": "/(.*)",
      "destination": "/index.html"
    }
  ],
  "headers": [
    {
      "source": "/(.*)",
      "headers": [
        { "key": "X-Content-Type-Options", "value": "nosniff" },
        { "key": "Referrer-Policy", "value": "strict-origin-when-cross-origin" },
        {
          "key": "Content-Security-Policy",
          "value": "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com data:; img-src 'self' data: https:; connect-src 'self' https://*.vercel.app https://*.onrender.com wss://*.onrender.com; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        }
      ]
    }
  ]
}
```

### 1.3 Hallazgo Raíz del Problema
**La URL de producción muestra la página por defecto de Vercel** por las siguientes razones:

1. **Variable de entorno crítica faltante:** `VITE_API_URL` no está configurada en el panel de Vercel
   - Esta variable le indica al frontend la URL pública del backend para hacer llamadas HTTP
   - Sin ella, el frontend no puede conectar con el API (todos los requests fallan con errores de red o CORS)

2. **Backend no conectado:** El backend FastAPI Python no está desplegado en una URL accesible desde el frontend
   - Documentado como `http://127.0.0.1:8000` (localhost, inválido para producción)
   - El `connect-src` en la CSP permite `https://*.onrender.com`, sugiriendo que el backend podría estar en Render.com, pero no hay confirmación

3. **Dominio desconectado:** El subdominio `apex-elite-motorsport-1tm0k097d-jonnatan.vercel.app` está sirviendo el contenido por defecto de Vercel (la pantalla de bienvenida/default), lo que indica que:
   - No se ha realizado un `npm run build` y despliegue exitoso
   - O las variables de entorno no se han inyectado correctamente
   - El directorio raíz de Vercel no apunta al `frontend/` correctamente

### 1.4 Arquitectura Actual vs Recomendada

| Capa | Arquitectura Actual | Arquitectura Recomendada |
|------|--------------------|------------------------|
| **Frontend** | React 19 + Vite, desplegado en Vercel, pero sin conexión al backend | Igual, pero con `VITE_API_URL` configurada y conectada al backend de producción |
| **Backend** | FastAPI Python, local en `127.0.0.1:8000`, base de datos Aiven PostgreSQL | Desplegado en entorno de nube (Render, Railway o similar) con URL pública estática |
| **Base de Datos** | Aiven PostgreSQL (`apex-elite-db-jonnatanm20-c649.k.aivencloud.com:19151`), inicializada con 18 migrations | Igual, pero con variables de entorno SSL configuradas en el despliegue |
| **Frontend-Backend** | Sin conexión (VITE_API_URL faltante, CORS sin configurar para producción) | Frontend conectado vía `VITE_API_URL`, CORS originos alineados |
| **CSP (Content Security Policy)** | Permite `*.vercel.app` y `*.onrender.com` para connect-src | Mantener, pero asegurar que el origen del backend esté incluido |

### 1.5 Variables de Entorno Necesarias

#### Variables Obligatorias en Vercel:
| Variable | Valor Actual | Valor Requerido | Descripción |
|----------|-------------|----------------|-----------|
| `VITE_API_URL` | No configurada | `https://<url-del-backend-produccion>` | URL pública del backend que el frontend usará para todas las llamadas API |
| `JWT_SECRET_KEY` | `tu_clave_secreta_larga` (en config.py) | Valor largo y aleatorio | Firmeza para firmar los tokens JWT (debe coincidir con el backend) |
| `DB_HOST` | `apex-elite-db-jonnatanm20-c649.k.aivencloud.com` | Igual | Servidor PostgreSQL Aiven |
| `DB_PORT` | `19151` | Igual | Puerto de conexión Aiven |
| `DB_USER` | `avnadmin` | Igual | Usuario de la base de datos |
| `DB_PASSWORD` | `AVNS_K0GzUpQ8vTCnaQSQ4vZ` | Igual | Contraseña de la base de datos (secreto) |
| `DB_NAME` | `autopulse_elite` | Igual | Nombre de la base de datos |
| `DB_SSLMODE` | `require` | Igual | Modo SSL para conexión Aiven |
| `CORS_ORIGINS` | `https://localhost:5173` | `https://<url-de-produccion-vercel>` | Orígenes permitidos para llamadas cross-origin desde el navegador |
| `APP_ENV` | `development` | `production` | Entorno de la aplicación |
| `DEBUG` | `true` | `false` | Modo debug (evitar en producción) |

#### Variables Opcionales pero Recomendadas:
- `CFDI_MODO_DEMO`: `true` (para facturación de pruebas sin conectar SAT real)
- `CFDI_SERIE`: `A` (configuración CFDI)
- `RLS_ENABLED`: `true` (seguridad por filas en PostgreSQL)

### 1.6 Diagnóstico del Backend

#### Estado Actual:
- **Backend levantado localmente:** `http://127.0.0.1:8000` (solo para desarrollo)
- **Endpoints verificados:** 20 salud, login JWT para los 3 usuarios, clientes, vehículos, órdens, citas
- **Base de datos:** PostgreSQL Aiven inicializada con 41 tablas, 3 usuarios de prueba
- **Puertos:** 8000 (backend), 19151 (PostgreSQL Aiven)

#### Despliegue Requerido:
El backend FastAPI Python **debe desplegarse en un servicio en la nube** con:
- URL pública HTTPS (no localhost)
- Puerto 80 o 443 (estándar web)
- Variables de entorno idénticas a las de local desarrollo
- Conexión SSL al PostgreSQL Aiven

**Opciones compatibles:**
1. **Render.com** - Fácil despliegue de FastAPI, soporte Docker o direct Python
2. **Railway.app** - Similar a Render, despliegue simplificado
3. **Aiven Web API** - El propio proveedor de base de datos ofrece endpoints
4. **Vercel Serverless Functions** - Posible pero requiere configuración CORS cuidadosa

#### Endpoints Críticos que Deben Estar Disponibles en Producción:
- `GET /api/v1/salud` - Health check
- `POST /api/v1/login` - Autenticación JWT
- `GET /api/v1/clientes` - Listado de clientes
- `GET /api/v1/vehiculos` - Listado de vehículos
- `GET /api/v1/ordenes` - Órdenes de servicio
- `GET /api/v1/citas` - Citas médicas/automotrices

### 1.7 conexión Frontend-Backend

#### Flujo Actual (Rotto):
1. Frontend (Vercel) intenta hacer requests a `VITE_API_URL`
2. `VITE_API_URL` no está definida → requests usan URL relativa o fallan
3. CSP bloquea conexiones no autorizadas (unless `VITE_API_URL` se configura correctamente)
4. Errores en consola: `NetworkError`, `CORS policy`, o `404/500` responses

#### Flujo Requerido:
1. Definir `VITE_API_URL` en Vercel → `https://<url-del-backend-produccion>/api/v1/`
2. El frontend (Vite) inyecta esta variable en tiempo de build
3. Todas las llamadas HTTP desde axios/react-query usan esta base URL
4. CORS en el backend acepta el origen del frontend (`https://<url-de-vercel>.vercel.app`)
5. Tokens JWT fluyen correctamente: login → token → almacenamiento → uso en headers `Authorization: Bearer <token>`

#### Configuración CORS Específica:
El backend FastAPI tiene `CORS_ORIGINS` configurado actualmente en `* ` (para desarrollo) o `https://localhost:5173`. Para producción debe ser:
```
https://apex-elite-motorsport-1tm0k097d-jonnatan.vercel.app
```
O en formato lista:
```
https://apex-elite-motorsport-1tm0k097d-jonnatan.vercel.app
```

### 1.8 Riesgos de Seguridad

#### Riesgos Identificados:
1. **Credenciales en entorno no seguro:** El archivo `.env` del backend contiene `DB_PASSWORD` y `JWT_SECRET_KEY`. Estos no deben subirse al repositorio ni exponerse en el despliegue público.
2. **CORS mal configurado:** Usar `CORS_ORIGINS: "*"` permite cualquier origen consultar la API (solo para desarrollo/pruebas). En producción debe ser el dominio exacto de Vercel.
3. **SSL PostgreSQL:** `DB_SSLMODE=require` es correcto para Aiven, pero las certificados deben estar confiables en el entorno de despliegue.
4. **Exposición de endpoints:** Los endpoints de la API son públicos si no hay autenticación adicional. El JWT auth está implementado pero requiere que el frontend envíe el token en cada request.
5. **Sin rate limiting en producción:** El login limiter está configurado pero podría necesitar ajuste para entornos con IP fija vs dinámicas.

#### Credenciales que Requieren Rotación (Planificado, no inmediato):
- `DB_PASSWORD` - Rotar después de desplegar y verificar que la conexión funciona
- `JWT_SECRET_KEY` - Rotar si se sospecha exposición (no hay evidencia de exposición actual)
- `CFDI_EMISOR_RFC`, `CFDI_EMISOR_NOMBRE` - Solo si se pasa a modo CFDI real (actualmente modo demo)

**No se deben rotar en esta fase** según las reglas de la Fase 4. Las rotaciones deben programarse como mantenimiento posterior.

### 1.9 Riesgos del Plan

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| Backend no despuesa correctamente | Media | Alto | Probar endpoints manualmente antes de finalizar el despliegue |
| Frontend no conecta con backend | Alta | Medio | Verificar `VITE_API_URL` y CORS después del primer despliegue |
| Base de datos conexión SSL falla | Media | Alto | Probar conexión `psql` con SSL desde el host de despliegue antes de hacer el frontend |
| CSP bloquea conexiones del backend | Media | Medio | Verificar que `connect-src` incluya la URL del backend |
| Datos se pierden en el despliegue | Baja | Alto | La base de datos ya está inicializada; solo mover la URL de conexión |

### 1.10 Acciones que Requieren Autorización

Las siguientes acciones **no deben realizarse sin autorización explícita**:

1. **Rotar contraseñas y secretos** (DB_PASSWORD, JWT_SECRET_KEY) - Pendiente de mantenimiento posterior
2. **Cambiar el dominio de producción** (apex-elite-motorsport-... vercel.app) - Requiere actualización de certificados y DNS
3. **Migrar la base de datos a otro proveedor** - Risco de pérdida de datos; la base actual está funcionando
4. **Cambiar la arquitectura fundamental** (ej. de React a Next.js, o de FastAPI a Node) - Fuera del scope actual
5. **Desactivar seguridad por filas (RLS) en PostgreSQL** - Comprometería el aislamiento por rol de usuarios
6. **Habilitar modo CFDI real** - Requiere configuración SAT, certificados y autorizaciones fiscales

### 2. Pasos Ejecutables (Orden de Prioridad)

#### Paso 1: Identificar el Despliegue del Backend (Alta Prioridad)
- [ ] Determinar dónde estará realmente desplegado el backend FastAPI
- [ ] Verificar si está en Render.com, Railway, Aiven u otro servicio
- [ ] Obtener la URL HTTPS pública del backend una vez desplegado
- **Responsable:** Equipo de despliegue / DevOps
- **Autorización necesaria:** No (solo investigación)

#### Paso 2: Configurar Variables de Entorno en Vercel (Alta Prioridad)
- [ ] Acceder al panel de Vercel del proyecto
- [ ] Ir a Settings → Environment Variables
- [ ] Agregar `VITE_API_URL` con el valor `https://<url-del-backend-produccion>/api/v1`
- [ ] Agregar `CORS_ORIGINS` con valor `https://apex-elite-motorsport-1tm0k097d-jonnatan.vercel.app`
- [ ] Agregar `APP_ENV` con valor `production`
- [ ] Agregar `DEBUG` con valor `false`
- [ ] Agregar las variables DB (DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME, DB_SSLMODE)
- [ ] Agregar `JWT_SECRET_KEY` con un valor largo y aleatorio
- [ ] **Autorización necesaria:** Requerida - esperar la confirmación antes de aplicar
- **Nota:** No aplicar aún. Esperar autorización.

#### Paso 3: Desplegar el Backend en Producción (Alta Prioridad)
- [ ] Desplegar la aplicación FastAPI Python en el servicio elegido (Render, Railway, etc.)
- [ ] Verificar que los endpoints respondan (health check, login, clientes, etc.)
- [ ] Confirmar que la conexión SSL a PostgreSQL Aiven funcione desde el host de despliegue
- [ ] Anotar la URL pública HTTPS del backend
- **Autorización necesaria:** Requerida

#### Paso 4: Desplegar el Frontend a Vercel (Alta Prioridad)
- [ ] Con las variables de entorno del Paso 2 ya configuradas
- [ ] Ejecutar `npm run build` localmente para verificar que compile
- [ ] Hacer deploy `vercel deploy` o dejar que Vercel haga el deploy automático desde la rama
- [ ] Verificar que la aplicación carga sin errores de consola
- [ ] Probar login con una de las cuentas de prueba (Ana, Gabriel o Luis)
- **Autorización necesaria:** Requerida después del Paso 2

#### Paso 5: Verificar Conexión Completa (Media Prioridad)
- [ ] Navegar por los módulos de Luis, Ana y Gabriel
- [ ] Probar creación de citas y conversión a órdenes
- [ ] Probar los reportes disponibles (ingresos-mecanico, carga-trabajo)
- [ ] Verificar que no haya pantallas grises ni errores de consola
- [ ] Probar exportación a PDF/Excel (esperar que fallen por dependencias ausentes, no por conexión)
- **Autorización necesaria:** No (solo pruebas de verificación)

#### Paso 6: Post-Despliegue y Seguridad (Baja Prioridad)
- [ ] Después de confirmado el funcionamiento, programar rotación de `JWT_SECRET_KEY`
- [ ] Programar rotación de `DB_PASSWORD` después de la primera semana de producción
- [ ] Monitorear logs de errores en Vercel y el backend
- [ ] Verificar que los reportes de seguridad no fallen
- **Autorización necesaria:** Requerida después de la verificación exitosa

### 3. Riesgos Residuales Post-Despliegue

Even after successful deployment, these risks should be monitored:

1. **Expiración de tokens:** Los JWT tienen 480 minutos (8 horas) de expiración. Los usuarios deberán hacer login nuevamente después de ese tiempo.
2. **Timeouts de inactividad:** Los servicios en la nube pueden dormir después de períodos de inactividad, causando que la primera petición sea lenta.
3. **Límites de velocidad:** El login limiter (5 intentos/15 min por IP+email) podría bloquear pruebas exhaustivas.
4. **Actualizaciones de dependencias:** Vite, React y Tailwind reciben actualizaciones periódicas; mantener las versiones compatibles.
5. **Backup de base de datos:** Los snapshots automáticos de Aiven deben verificarse mensualmente.

### 4. Conclusión

El sistema Apex Elite Motorsport tiene todos los componentes necesarios para funcionar:

✅ **Base de datos:** Inicializada correctamente (41 tablas, 3 usuarios, migrations al día)
✅ **Backend API:** Funcional localmente con todos los endpoints verificados
✅ **Frontend:** React 19 + Vite + Tailwind CSS, estructura lista
✅ **Autenticación:** JWT funcional con 3 roles de prueba
❌ **Despliegue conectado:** Faltan configurar variables de entorno y desplegar el backend en producción

**El problema principal es la desconexión entre el frontend despliegado en Vercel y el backend.** Una vez que:
1. Se desarrolle e invoque el backend en una URL pública HTTPS
2. Se configure `VITE_API_URL` en Vercel apunte a ese backend
3. Se configuren los CORS origins apropiados
4. Se redeploye el frontend

...el sistema funcionará completamente, permitiendo que los tres usuarios (Gabriel, Ana, Luis) naveguen por sus módulos autorizados, creen citas, conviertan cotizaciones en órdenes, y gestionen las operaciones del taller.

---

**Informe generado:** Fri Dec 04 2026  
**Próximo paso autorizado:** Configurar variables de entorno en Vercel y desplegar el backend en producción  
**Archivo generado:** `reports/FASE_4_PLAN_DESPLIEGUE.md` (tamaño: pending bytes)  

---
*Este informe es estrictamente diagnóstico y de planificación. No se realizaron modificaciones en producción, base de datos ni despliegues. Todos los hallazgos basados en inspección de archivos y código existente.*