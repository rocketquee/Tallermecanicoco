$file = ".\frontend\src\pages\ordenes\DetalleOrden.tsx"
$content = Get-Content $file

# Encontrar la sección de fotos y reemplazarla completamente
$nueva_seccion = @'
      {/* Tab: Fotos - Prototipo: visualización simple sin permisos complejos */}
      {tabActiva === 'fotos' && (
        <div role="tabpanel" id="panel-fotos" aria-labelledby="tab-fotos" className="lg:col-span-2">
          <div className="space-y-5">
            <Panel>
              <PanelCabecera
                titulo="Evidencia fotográfica"
                descripcion="Módulo de fotos desactivado en prototipo"
              />
              <div className="text-center py-8 text-faint">
                <AlertTriangle className="h-10 w-10 mx-auto mb-2 text-muted" />
                <p>Subida de fotos disponible en versión completa</p>
              </div>
            </Panel>
          </div>
        </div>
      )}
'@'

# Buscar el patrón de la sección antigua y reemplazar
for ($i = 0; $i -lt $content.Length; $i++) {
    if ($content[$i] -match "\{tabActiva === 'fotos' && ") {
        # Reemplazar desde esta línea hasta la línea 1291 (cierre del div)
        $replacement_start = $i
        # Encontrar dónde termina (buscar el cierre del grid/gap)
        for ($j = $i; $j -lt $content.Length; $j++) {
            if ($content[$j] -match "^-}\)) }$") {
                $replacement_end = $j + 1
                break
            }
        }
        # Reemplazar
        $new_content = $content
        # Esto es complejo, hagamos un reemplazo más simple: borrar las líneas problemáticas
        Write-Host "Sección fotos encontrada en línea $($i+1)"
        break
    }
}
Write-Host "Procesando..."
Write-Host "Líneas totales: $($content.Length)"
# Mostrar líneas alrededor de la sección
for ($i = 1220; $i -lt 1295; $i++) {
    if ($i -lt $content.Length) {
        Write-Host "Línea $i: $($content[$i])"
    }
}