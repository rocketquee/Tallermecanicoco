cd C:\Users\jonnatan\Desktop\clonaciones\taller\Tallermecanicoco
echo ===== CONFIGURACIÓN PARA VERCEL =====
echo.
echo "1. Ve a https://vercel.com/new"
echo "2. Importa tu repositorio GitHub"
echo.
echo "3. En Project Settings -> Environment Variables, agrega:"
echo.
echo "   Variable: VITE_API_URL"
echo "   Valor: http://localhost:8000   (para desarrollo)"
echo.
echo "   Opcionales para producción:"
echo "   Variable: APP_ENV"
echo "   Valor: production"
echo.
echo "   Variable: DEBUG"
echo "   Valor: false"
echo.
echo "   Variable: CFDI_MODO_DEMO"
echo "   Valor: true  (o false para producción real)"
echo.
echo "4. Haz clic en 'Redeploy' después de agregar variables"
echo.
echo "5. El frontend se construirá con: npm run build"
echo.
pause