cd C:\Users\jonnatan\Desktop\clonaciones\taller\Tallermecanicoco
for %i in (docs\*.md) do (
  findstr /i "flowchart UC-02 RF-02" "%i" >nul && echo %i
)
pause