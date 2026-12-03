$file = ".\frontend\src\pages\ordenes\DetalleOrden.tsx"
$content = Get-Content $file

# Reemplazar la sección problemática líneas 1227-1232
# La condición actual causa TS1109 y TS1382
$oldLine = "const podeSubirFotos ="
$newLine = "const podeSubirFotos: boolean ="

# Encontrar y reemplazar
for ($i = 0; $i -lt $content.Length; $i++) {
    if ($content[$i] -match "^const podeSubirFotos =") {
        $content[$i] = $newLine
        Write-Host "Reemplazada línea $($i+1)"
        break
    }
}

# Agregar tipo y correción a la expresión completa
# Vamos a buscar la línea con "usuario.rol === 'Mecanico' &&"
for ($i = 0; $i -lt $content.Length; $i++) {
    if ($content[$i] -match "usuario.rol === .Mecanico. &&") {
        # Reemplazar toda la bloque multilínea
        Write-Host "Encontrada línea Mecanico en $($i+1)"
        break
    }
}

# Guardar el archivo
$content | Set-Content $file -Encoding UTF8
Write-Host "Archivo guardado"