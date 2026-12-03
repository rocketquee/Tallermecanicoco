cd C:\Users\jonnatan\Desktop\clonaciones\taller\Tallermecanicoco
echo ===== CONFIGURACIÓN PARA RENDER =====
echo.
echo "El problema: El build command intenta ejecutar psql contra Aiven"
echo " y pide password de forma interactiva, lo cual falla en la nube."
echo.
echo "SOLUCIÓN: Configurar variables en el dashboard de Render"
echo.
echo "1. Ve a https://render.com/dashboard"
echo "2. Selecciona tu servicio Web Service"
echo "3. Click en 'Environment' pestaña"
echo "4. Agrega las siguientes variables:"
echo.
echo "   DB_HOST: apex-elite-db-jonnatanm20-c649.k.aivencloud.com"
echo "   DB_PORT: 19151"
echo "   DB_USER: avnadmin"
echo "   DB_PASSWORD: AVNS_K0GzUpQ8vTCnaQSQ4vZ    <-- Tu password Aiven"
echo "   DB_NAME: defaultdb"
echo "   DB_SSLMODE: require"
echo.
echo "   APP_ENV: development"
echo "   DEBUG: true"
echo "   RLS_ENABLED: true"
echo.
echo "   CORS_ORIGINS: https://tu-frontend.vercel.app,http://localhost:5173"
echo.
echo "   JWT_SECRET_KEY: tu_clave_secreta_aquí"
echo "   CFDI_SERIE: A"
echo.
echo "5. Actualiza el Build Command a:"
echo.
echo "   npm run build && .venv\\Scripts\\python.exe -m pytest tests -q"
echo.
echo "6. En el apartado 'Service', asegúrate de:"
echo "   - Runtime: Node.js (para frontend) + Python (para backend)"
echo "   - Build Command: npm run build"
echo "   - Start Command: .venv\\Scripts\\python.exe -m uvicorn app.main:app"
echo.
echo "7. Haz clic en 'Save Changes' y luego 'Deploy'"
echo.
echo "⚠️ NOTA: El password de Aiven (DB_PASSWORD) se almacena solo en el dashboard"
echo "de Render, NO se comite en el código ni en .env (respetando restricciones)."
echo.
pause