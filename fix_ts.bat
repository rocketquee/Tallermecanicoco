powershell -Command "
$file = '.\frontend\src\pages\ordenes\DetalleOrden.tsx'
$content = Get-Content $file
# Reemplazar la línea del const podeSubirFotos
$old = \"const podeSubirFotos =\"
$new = \"const podeSubirFotos: boolean =\"
# Hacer el reemplazo simple primero
Write-Host \"Archivo actual length: $($content.Length)\"
# Mostrar líneas 1227-1233
for $i in (1226..1234) {
    Write-Host \"Línea $i: $($content[$i-1])\"
}
"