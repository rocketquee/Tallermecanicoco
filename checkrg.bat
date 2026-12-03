cd C:\Users\jonnatan\Desktop\clonaciones\taller\Tallermecanicoco
echo ===== BUSCANDO RG-01 =====
findstr /i "RG-01" docs\*.md >nul && echo "RG-01 ENCONTRADO en docs" || echo "RG-01 no encontrado en docs"
findstr /i "RG-01" docs\*.md
pause