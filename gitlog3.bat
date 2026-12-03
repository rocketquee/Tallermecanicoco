cd C:\Users\jonnatan\Desktop\clonaciones\taller\Tallermecanicoco
for /f "tokens=*" %i in ('git log --oneline') do (
  echo %i
  echo %i | findstr "149f52c b59d91c" && echo COINCIDE
)
pause