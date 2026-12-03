cd C:\Users\jonnatan\Desktop\clonaciones\taller\Tallermecanicoco
for %%f in (docs\*.md) do (
  findstr /i "mermaid" "%%f" >nul && echo %%f
)
pause