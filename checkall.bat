cd C:\Users\jonnatan\Desktop\clonaciones\taller\Tallermecanicoco
echo ===== CHECKING UC-02 AND RF-02 IN ALL MD FILES =====
for %%f in (docs\*.md) do (
  echo.
  echo Checking %%f...
  findstr /i "UC-02" "%%f" >nul && echo "  -> UC-02 ENCONTRADA" || echo "  -> UC-02 no encontrada"
  findstr /i "RF-02" "%%f" >nul && echo "  -> RF-02 ENCONTRADA" || echo "  -> RF-02 no encontrada"
)
pause