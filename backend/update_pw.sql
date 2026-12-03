-- Actualizar contraseñas de los 3 usuarios principales
-- Contraseña temporal: TempPass123 (mínimo 12 caracteres)
-- Hash generado con la función scrypt del proyecto

UPDATE usuarios SET 
  password_hash = 'scrypt$16384$8$1$UrWsd84OHxeitBwvDbsHxQ==$+0OzMc0AVsHCxce4LgxAktswkNjKb+Y1NdqJ+Vcu+fOVUW1yJ9TN5MCfyPUEUkHYu+HqVNaEWfxv11azfQyWnw--' WHERE id = 1,
  activo = True;

UPDATE usuarios SET 
  password_hash = 'scrypt$16384$8$1$IxI3LmjSi/cHJD28CzdkbA==$x5UaAcfGDZrok6qiVDdKZOsksTm7/+rZNNSslHNxW3Z2yILAtc/sCTTTSEBiLyeVDeDtGc5HHNR0yfiAjIt96g--' WHERE id = 2,
  activo = True;

UPDATE usuarios SET 
  password_hash = 'scrypt$16384$8$1$8ZCr8Ier201LUWh/4FPhpQ==$ub6BDMG96VMTIWIkGM/z1yqw/QWlhc/WchtYlzB7NrtDtJj9pxGLsP4bNzjn51J0iZ+hY3+B28SgaYxijYU5IA--' WHERE id = 3,
  activo = True;

SELECT 'Contraseñas actualizadas para los 3 usuarios' AS resultado;
SELECT id, correo, activo FROM usuarios;