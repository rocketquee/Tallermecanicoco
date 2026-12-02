# Guía de Despliegue - Apex Elite Motorsport

**Versión:** 1.0
**Fecha:** 2026-12-01
**Entorno:** Render (Backend) + Vercel (Frontend) + PostgreSQL en Aiven

---

## Orden exacto de despliegue

> **⚠ IMPORTANTE**: Seguir este orden exacto. Saltar pasos o cambiar el orden causará fallos.

---

### 0. Pre-requisitos

- Cuenta en [Render](https://render.com) (plan Free o superior)
- Cuenta en [Vercel](https://vercel.com)
- Cuenta en [Aiven](https://aiven.io) para PostgreSQL 16 (plan Free o superior)
- Repositorio en GitHub conectado a Render y Vercel
- CLI de Aiven instalado (`pip install aiven-client`) o acceso al panel web

---

### 1. Respaldo de la base de datos en Aiven

**Antes de cualquier cambio en producción:**

```bash
# Opción A: Desde el panel de Aiven
# 1. Entrar al servicio PostgreSQL
# 2. Pestaña "Backups" → "Create backup"
# 3. Esperar a que complete y descargar el archivo .dump

# Opción B: Usando pg_dump (si tienes acceso de red)
pg_dump -h <AIVEN_HOST> -p <AIVEN_PORT> -U <AIVEN_USER> -d autopulse_elite \
  --no-owner --no-privileges --format=custom \
  -f respaldo_$(date +%Y%m%d_%H%M%S).dump
```

**Verificar el respaldo:**
```bash
pg_restore --list respaldo_YYYYMMDD_HHMMSS.dump | head -20
```

---

### 2. Aplicar scripts SQL nuevos con `cargar_aiven.py`

**Solo si hay cambios en el esquema (nuevos bloques SQL):**

```bash
cd backend

# Verificar que .env tiene credenciales de Aiven (DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME, DB_SSLMODE=require)
# El script usa las variables de entorno, NO el .env.local

python scripts/cargar_aiven.py
```

**Qué hace `cargar_aiven.py`:**
- Lee todos los archivos `.sql` de `../sql/` en orden numérico
- Los ejecuta en una sola transacción por archivo (si falla uno, hace rollback de ese archivo)
- Es idempotente: se puede re-ejecutar sin duplicar datos ni romper constraints
- Muestra progreso y resumen de tablas creadas/actualizadas

**Si falla:**
1. Revisar el error en consola
2. Restaurar desde el respaldo del paso 1 si es crítico:
   ```bash
   pg_restore -h <HOST> -p <PORT> -U <USER> -d autopulse_elite \
     --clean --if-exists respaldo_YYYYMMDD_HHMMSS.dump
   ```

---

### 3. Push a GitHub (desencadena deploy en Render)

```bash
git add -A
git commit -m "deploy: <descripción del cambio>"
git push origin main
```

**Qué ocurre en Render al hacer push:**
1. Detecta cambios en `render.yaml` o en `backend/`
2. Inicia build: `pip install -r requirements.txt`
3. Arranca: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Ejecuta health check en `/` (root)
5. Si pasa, despliega la nueva versión

**Verificar en Render Dashboard:**
- Build logs: sin errores de pip ni de sintaxis
- Deploy logs: "Conexion a PostgreSQL OK", "CORS origenes exactos: [...]"
- Service URL: `https://apex-elite-api.onrender.com` (o tu nombre)

---

### 4. Verificar endpoint `/salud`

```bash
# Desde terminal local
curl https://TU_API.onrender.com/api/v1/salud

# Respuesta esperada:
{
  "estado": "ok",
  "postgresql": "16.x",
  "base_de_datos": "autopulse_elite",
  "tablas": 21
}
```

**Si falla:**
- Revisar logs en Render → Events → Deploy logs
- Verificar que `CORS_ORIGINS` está configurado en Environment Variables (no en render.yaml, tiene `sync: false`)
- Verificar que `JWT_SECRET_KEY` no es el valor por defecto

---

### 5. Redeploy de Vercel (solo si cambió `VITE_API_URL`)

**Cuándo hacer redeploy en Vercel:**
- Cambiaste `VITE_API_URL` en `frontend/.env.production` o en Vercel Environment Variables
- Cambiaste el dominio del backend en Render
- Primera vez desplegando

**Cómo hacer redeploy:**
```bash
# Opción A: Desde Vercel Dashboard
# 1. Entrar al proyecto → Deployments → "..." → Redeploy

# Opción B: Push vacío (trigger automático)
git commit --allow-empty -m "chore: trigger vercel redeploy"
git push origin main
```

**Verificar en Vercel Dashboard:**
- Build logs: `npm run build` exitoso (tsc + vite build)
- Function logs: sin errores de CORS
- Abrir `https://TU_APP.vercel.app` → Login funciona

---

## Variables de entorno críticas

### Render (Backend) - Configurar en Dashboard → Environment

| Variable | Valor | Dónde viene |
|---|---|---|
| `DB_HOST` | `xxx.aivencloud.com` | Aiven → Connection info |
| `DB_PORT` | `12345` | Aiven → Connection info (¡NO siempre 5432!) |
| `DB_USER` | `avnadmin` | Aiven → Connection info |
| `DB_PASSWORD` | `********` | Aiven → Connection info |
| `DB_NAME` | `autopulse_elite` | Fijo |
| `DB_SSLMODE` | `require` | **Obligatorio en Aiven** |
| `JWT_SECRET_KEY` | *generado por Render* | `render.yaml` usa `generateValue: true` |
| `CORS_ORIGINS` | `https://TU_APP.vercel.app` | **Configurar manualmente en Render** (sync: false) |
| `APP_ENV` | `production` | `render.yaml` |
| `DEBUG` | `false` | `render.yaml` |

### Vercel (Frontend) - Configurar en Dashboard → Settings → Environment Variables

| Variable | Valor | Entorno |
|---|---|---|
| `VITE_API_URL` | `https://TU_API.onrender.com` | Production, Preview |

---

## Checklist post-despliegue

- [ ] `/api/v1/salud` responde `estado: ok` y `tablas: 21`
- [ ] Login funciona con los 3 roles (Admin, Recepción, Mecánico)
- [ ] CORS: no hay errores en consola del navegador
- [ ] Rate limiting login: 5 intentos fallidos → 429 por 15 min
- [ ] Headers seguridad: `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `CSP`
- [ ] Bitácora registra `Consulta_Confidencial` al abrir cliente VIP como Mecánico
- [ ] Fotos: subida múltiple, compresión, URLs firmadas funcionan
- [ ] Dashboard Premium: métricas cargan, gráficas Recharts renderizan
- [ ] Exportar reportes: Excel y PDF se descargan

---

## Rollback de emergencia

Si el despliegue rompe producción:

```bash
# 1. En Render: Dashboard → tu servicio → "Rollback" al deploy anterior
# 2. En Vercel: Deployments → "..." en el anterior → "Promote to Production"
# 3. Si hubo migración SQL irreversible:
#    pg_restore -h <HOST> -p <PORT> -U <USER> -d autopulse_elite \
#      --clean --if-exists respaldo_YYYYMMDD_HHMMSS.dump
# 4. Verificar /salud y login
```

---

## Notas importantes

1. **`CORS_ORIGINS` en Render**: Tiene `sync: false` en `render.yaml`, así que NO se guarda en Git. Configúralo manualmente en Render Dashboard → Environment → `CORS_ORIGINS = https://tu-app.vercel.app` (sin barra final).

2. **`JWT_SECRET_KEY`**: Render la genera automáticamente (`generateValue: true`). En local usa una cadena larga aleatoria en `.env`.

3. **Puerto en Render**: NUNCA fijes el puerto en código. Render inyecta `$PORT` en `startCommand`. El `render.yaml` ya lo maneja bien.

4. **SSL en Aiven**: `DB_SSLMODE=require` es obligatorio. En local déjalo vacío.

5. **Datos de prueba**: Los scripts `sql/07_datos_prueba.sql` y `sql/08_datos_prueba_extra.sql` SOLO para desarrollo. NO ejecutar en producción.

6. **Cambiar passwords de prueba**: Antes de exponer a internet, ejecutar:
   ```bash
   cd backend && python scripts/cambiar_passwords.py
   ```

---

## Contacto / Soporte

- **Repositorio**: https://github.com/rocketquee/Tallermecanicoco
- **Issues**: GitHub Issues del repo
- **Documentación técnica**: `docs/reporte-practica.md` y `docs/pendientes.md`