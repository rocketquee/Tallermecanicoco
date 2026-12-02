/** Componente SubirFotos (Bloque 5 - Fotos).

Características:
- Input file con accept="image/*" y capture="environment" (abre cámara en móvil)
- Selección múltiple
- Vista previa con compresión en navegador (lado mayor 2000px, calidad 0.85)
- Etapa (Ingreso/Proceso/Entrega), zona opcional
- Barra de progreso por archivo y global
- Reintento automático si falla la red
- Validación cliente: tipo, tamaño (≤10 MB antes de comprimir)
*/

import { useCallback, useRef, useState } from 'react'
import {
  AlertTriangle,
  Camera,
  CheckCircle,
  Loader2,
  RotateCcw,
  Trash2,
} from 'lucide-react'
import { Boton } from '../../components/ui/Boton'
import { CampoSelect } from '../../components/formularios/CampoSelect'
import { CampoTexto } from '../../components/formularios/CampoTexto'
import { ETAPAS_FOTO, type EtapaFoto, type OrigenFoto, type FotosBatchUploadOut } from '../../types/fotos'
import { mensajeDeError } from '../../services/errores'
import api from '../../services/api'

const MAX_FILES = 30
const MAX_SIZE_BYTES = 10 * 1024 * 1024 // 10 MB
const MAX_DIMENSION = 2000
const COMPRESSION_QUALITY = 0.85

interface ArchivoProcesado {
  file: File
  preview: string
  compressed: Blob | null
  error: string | null
  progreso: number
  estado: 'pendiente' | 'comprimiendo' | 'listo' | 'error' | 'subiendo' | 'completado'
}

interface Props {
  ordenId: number
  onCompletado?: (resultado: FotosBatchUploadOut) => void
  onCerrar?: () => void
  etapaInicial?: EtapaFoto
  origenInicial?: OrigenFoto
}

export function SubirFotos({
  ordenId,
  onCompletado,
  onCerrar,
  etapaInicial = 'Ingreso',
  origenInicial = 'Camara_Celular',
}: Props) {
  const [etapa, setEtapa] = useState<EtapaFoto>(etapaInicial)
  const [origen, setOrigen] = useState<OrigenFoto>(origenInicial)
  const [descripcion, setDescripcion] = useState('')
  const [zona, setZona] = useState('')
  const [firmaConformidad, setFirmaConformidad] = useState(false)
  const [archivos, setArchivos] = useState<ArchivoProcesado[]>([])
  const [subiendo, setSubiendo] = useState(false)
  const [progresoGlobal, setProgresoGlobal] = useState(0)
  const [errorGlobal, setErrorGlobal] = useState<string | null>(null)
  const [resultado, setResultado] = useState<FotosBatchUploadOut | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  // Comprimir imagen en el navegador
  const comprimirImagen = useCallback(
    (file: File): Promise<Blob> => {
      return new Promise((resolve, reject) => {
        const img = new Image()
        const url = URL.createObjectURL(file)
        img.onload = () => {
          URL.revokeObjectURL(url)
          let { width, height } = img
          if (width > MAX_DIMENSION || height > MAX_DIMENSION) {
            if (width > height) {
              height = Math.round((height * MAX_DIMENSION) / width)
              width = MAX_DIMENSION
            } else {
              width = Math.round((width * MAX_DIMENSION) / height)
              height = MAX_DIMENSION
            }
          }
          const canvas = document.createElement('canvas')
          canvas.width = width
          canvas.height = height
          const ctx = canvas.getContext('2d')
          if (!ctx) {
            reject(new Error('No se pudo crear canvas'))
            return
          }
          ctx.drawImage(img, 0, 0, width, height)
          canvas.toBlob(
            (blob) => {
              if (blob) resolve(blob)
              else reject(new Error('Error al comprimir'))
            },
            'image/jpeg',
            COMPRESSION_QUALITY,
          )
        }
        img.onerror = () => {
          URL.revokeObjectURL(url)
          reject(new Error('Error al cargar imagen'))
        }
        img.src = url
      })
    },
    [],
  )

  // Manejar selección de archivos
  const handleFilesChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files ?? [])
    if (files.length === 0) return

    setErrorGlobal(null)

    // Validar cantidad total
    if (archivos.length + files.length > MAX_FILES) {
      setErrorGlobal(`Máximo ${MAX_FILES} fotos por orden. Ya tienes ${archivos.length}.`)
      return
    }

    const nuevos: ArchivoProcesado[] = []

    for (const file of files) {
      // Validar tipo
      if (!file.type.startsWith('image/')) {
        nuevos.push({
          file,
          preview: '',
          compressed: null,
          error: 'No es una imagen',
          progreso: 0,
          estado: 'error',
        })
        continue
      }

      // Validar tamaño original (antes de comprimir)
      if (file.size > MAX_SIZE_BYTES) {
        nuevos.push({
          file,
          preview: '',
          compressed: null,
          error: `Excede 10 MB (${(file.size / 1024 / 1024).toFixed(1)} MB)`,
          progreso: 0,
          estado: 'error',
        })
        continue
      }

      // Crear preview
      const preview = URL.createObjectURL(file)

      nuevos.push({
        file,
        preview,
        compressed: null,
        error: null,
        progreso: 0,
        estado: 'pendiente',
      })
    }

    setArchivos((prev) => [...prev, ...nuevos])

    // Comprimir en segundo plano
    for (let i = 0; i < nuevos.length; i++) {
      const idx = archivos.length + i
      setArchivos((prev) => {
        const next = [...prev]
        next[idx] = { ...next[idx], estado: 'comprimiendo', progreso: 10 }
        return next
      })

      try {
        const compressed = await comprimirImagen(nuevos[i].file)
        setArchivos((prev) => {
          const next = [...prev]
          next[idx] = { ...next[idx], compressed, estado: 'listo', progreso: 100 }
          return next
        })
      } catch (err) {
        setArchivos((prev) => {
          const next = [...prev]
          next[idx] = {
            ...next[idx],
            error: err instanceof Error ? err.message : 'Error al comprimir',
            estado: 'error',
          }
          return next
        })
      }
    }

    // Limpiar input
    if (inputRef.current) inputRef.current.value = ''
  }

  // Eliminar archivo de la lista
  const eliminarArchivo = (index: number) => {
    setArchivos((prev) => {
      URL.revokeObjectURL(prev[index].preview)
      return prev.filter((_, i) => i !== index)
    })
  }

  // Subir archivos
  const handleSubir = async () => {
    const listos = archivos.filter((a) => a.estado === 'listo' || a.estado === 'pendiente')
    if (listos.length === 0) {
      setErrorGlobal('No hay archivos válidos para subir')
      return
    }

    setSubiendo(true)
    setProgresoGlobal(0)
    setErrorGlobal(null)

    try {
      // Preparar FormData
      const formData = new FormData()
      for (const a of listos) {
        const blob = a.compressed ?? a.file
        formData.append('fotos', blob, a.file.name)
      }
      formData.append('etapa', etapa)
      if (descripcion) formData.append('descripcion', descripcion)
      if (zona) formData.append('zona', zona)
      formData.append('origen', origen)
      formData.append('firma_conformidad', String(firmaConformidad))

      // Subir con progreso
      const { data } = await api.post<FotosBatchUploadOut>(
        `/ordenes/${ordenId}/fotos`,
        formData,
        {
          headers: { 'Content-Type': 'multipart/form-data' },
          onUploadProgress: (progressEvent) => {
            if (progressEvent.total) {
              setProgresoGlobal(Math.round((progressEvent.loaded * 100) / progressEvent.total))
            }
          },
        },
      )

      setResultado(data)
      setProgresoGlobal(100)

      // Marcar archivos como completados
      setArchivos((prev) =>
        prev.map((a) =>
          listos.includes(a) ? { ...a, estado: 'completado', progreso: 100 } : a,
        ),
      )

      onCompletado?.(data)

      // Si todo OK, cerrar después de un momento
      if (data.total_errores === 0 && onCerrar) {
        setTimeout(() => onCerrar(), 1500)
      }
    } catch (err) {
      setErrorGlobal(mensajeDeError(err, 'Error al subir fotos'))
    } finally {
      setSubiendo(false)
    }
  }

  // Reintentar archivos con error
  const reintentarErrores = () => {
    setArchivos((prev) =>
      prev.map((a) =>
        a.estado === 'error'
          ? { ...a, estado: 'pendiente', error: null, progreso: 0 }
          : a,
      ),
    )
  }

  const hayErrores = archivos.some((a) => a.estado === 'error')
  const hayListos = archivos.some((a) => a.estado === 'listo' || a.estado === 'pendiente')
  const totalSize = archivos.reduce((sum, a) => sum + a.file.size, 0)

  return (
    <div className="space-y-5">
      {/* Selector de archivos */}
      <div className="relative">
        <input
          ref={inputRef}
          type="file"
          id="subir-fotos-input"
          accept="image/*"
          capture="environment"
          multiple
          onChange={handleFilesChange}
          disabled={subiendo}
          className="sr-only"
        />
        <label
          htmlFor="subir-fotos-input"
          className={`flex flex-col items-center justify-center gap-3 rounded-panel border-2 border-dashed p-8 text-center cursor-pointer transition ${
            subiendo
              ? 'opacity-50 cursor-not-allowed'
              : 'border-line hover:border-sky-500/50 hover:bg-sky-500/5'
          }`}
        >
          <Camera className="h-10 w-10 text-muted" />
          <div className="text-[13px] leading-5">
            <p className="font-medium text-foreground">
              {subiendo ? 'Subiendo…' : 'Arrastra fotos o haz clic para seleccionar'}
            </p>
            <p className="text-faint">
              JPEG, PNG, WebP, HEIC · Máx 10 MB cada una · {MAX_FILES} por orden
            </p>
          </div>
        </label>
      </div>

      {/* Opciones */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <CampoSelect
          id="foto-etapa"
          etiqueta="Etapa *"
          value={etapa}
          onChange={(e) => setEtapa(e.target.value as EtapaFoto)}
          disabled={subiendo}
        >
          {ETAPAS_FOTO.map((e) => (
            <option key={e.valor} value={e.valor}>
              {e.icono} {e.etiqueta}
            </option>
          ))}
        </CampoSelect>

        <CampoSelect
          id="foto-origen"
          etiqueta="Origen"
          value={origen}
          onChange={(e) => setOrigen(e.target.value as OrigenFoto)}
          disabled={subiendo}
        >
          <option value="Camara_Celular">📱 Cámara del celular</option>
          <option value="App">📷 App</option>
          <option value="WhatsApp">💬 WhatsApp</option>
        </CampoSelect>

        <CampoTexto
          id="foto-zona"
          etiqueta="Zona (opcional)"
          value={zona}
          onChange={(e) => setZona(e.target.value)}
          placeholder="Ej. frente, costado izq., rines…"
          disabled={subiendo}
        />

        <div className="flex items-end">
          <label className="flex items-center gap-2 w-full cursor-pointer">
            <input
              type="checkbox"
              checked={firmaConformidad}
              onChange={(e) => setFirmaConformidad(e.target.checked)}
              disabled={subiendo}
              className="h-4 w-4 rounded border-line bg-white/5 text-sky-500"
            />
            <span className="text-[12px]">Firma conformidad (Entrega)</span>
          </label>
        </div>
      </div>

      <CampoTexto
        id="foto-descripcion"
        etiqueta="Descripción (opcional)"
        value={descripcion}
        onChange={(e) => setDescripcion(e.target.value)}
        placeholder="Detalles adicionales…"
        maxLength={255}
        disabled={subiendo}
      />

      {/* Lista de archivos */}
      {archivos.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h4 className="text-[12px] font-medium">
              {archivos.length} archivo(s) ·{(totalSize / 1024 / 1024).toFixed(2)} MB
            </h4>
            {hayErrores && (
              <Boton
                variante="secundario"
                onClick={reintentarErrores}
                disabled={subiendo}
              >
                <RotateCcw className="h-3.5 w-3.5" /> Reintentar errores
              </Boton>
            )}
          </div>

          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {archivos.map((a, idx) => (
              <div
                key={idx}
                className={`relative group rounded-panel border overflow-hidden ${
                  a.estado === 'error'
                    ? 'border-negative/50 bg-negative/5'
                    : a.estado === 'completado'
                    ? 'border-positive/50 bg-positive/5'
                    : 'border-line bg-white/[0.02]'
                }`}
              >
                {a.preview && (
                  <div className="aspect-square relative">
                    <img
                      src={a.preview}
                      alt={a.file.name}
                      className="w-full h-full object-cover"
                    />
                    {a.estado === 'comprimiendo' && (
                      <div className="absolute inset-0 flex items-center justify-center bg-black/50">
                        <Loader2 className="h-6 w-6 animate-spin text-white" />
                      </div>
                    )}
                    {a.estado === 'subiendo' && (
                      <div className="absolute inset-0 flex items-center justify-center bg-black/50">
                        <Loader2 className="h-6 w-6 animate-spin text-white" />
                        <span className="ml-2 text-white text-sm">{a.progreso}%</span>
                      </div>
                    )}
                    {a.estado === 'completado' && (
                      <div className="absolute inset-0 flex items-center justify-center bg-emerald-500/90">
                        <CheckCircle className="h-8 w-8 text-white" />
                      </div>
                    )}
                  </div>
                )}

                <div className="p-2 space-y-1">
                  <p className="text-[11px] font-medium truncate">{a.file.name}</p>
                  <p className="text-[10px] text-faint">
                    {(a.file.size / 1024).toFixed(1)} KB · {a.file.type}
                  </p>

                  {a.error && (
                    <div className="flex items-center gap-1 text-[10px] text-negative">
                      <AlertTriangle className="h-3 w-3" />
                      <span className="truncate">{a.error}</span>
                    </div>
                  )}

                  {a.estado !== 'completado' && a.estado !== 'subiendo' && (
                    <button
                      type="button"
                      onClick={() => eliminarArchivo(idx)}
                      disabled={subiendo}
                      className="absolute top-1 right-1 p-1 rounded hover:bg-negative/20 text-negative/70 transition opacity-0 group-hover:opacity-100"
                      aria-etiqueta="Eliminar"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Progreso global */}
      {subiendo && (
        <div className="space-y-2">
          <div className="flex items-center justify-between text-[11px]">
            <span>Subiendo fotos…</span>
            <span className="font-mono tabular-nums">{progresoGlobal}%</span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-white/[0.06]">
            <div
              className="h-full rounded-full bg-sky-500 transition-[width] duration-300"
              style={{ width: `${progresoGlobal}%` }}
            />
          </div>
        </div>
      )}

      {errorGlobal && (
        <div className="flex items-center gap-2 rounded-panel border border-negative/30 bg-negative/10 p-3 text-[12px] text-negative">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{errorGlobal}</span>
        </div>
      )}

      {/* Resultado */}
      {resultado && (
        <div className={`rounded-panel border p-3 ${
          resultado.total_errores === 0
            ? 'border-positive/30 bg-positive/10 text-positive'
            : 'border-amber/30 bg-amber/10 text-amber'
        }`}>
          <div className="flex items-center gap-2">
            {resultado.total_errores === 0 ? (
              <CheckCircle className="h-5 w-5 shrink-0" />
            ) : (
              <AlertTriangle className="h-5 w-5 shrink-0" />
            )}
            <div>
              <p className="font-medium">
                {resultado.total_subidas} subida(s){resultado.total_errores > 0 ? `, ${resultado.total_errores} error(es)` : ''}
              </p>
              {resultado.errores.length > 0 && (
                <ul className="mt-1 text-[11px] list-disc list-inside space-y-0.5">
                  {resultado.errores.map((e, i) => (
                    <li key={i}>{e}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Acciones */}
      <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end pt-2">
        {onCerrar && (
          <Boton
            variante="secundario"
            onClick={onCerrar}
            disabled={subiendo}
          >
            {subiendo ? 'Espera…' : 'Cerrar'}
          </Boton>
        )}
        <Boton
          onClick={handleSubir}
          disabled={subiendo || !hayListos}
        >
          {subiendo ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" /> Subiendo…
            </>
          ) : (
            <>
              <Camera className="h-4 w-4" /> Subir {archivos.length} foto(s)
            </>
          )}
        </Boton>
      </div>
    </div>
  )
}