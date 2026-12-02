-- =====================================================================
-- Apex Elite Motorsport - Bloque 17: preparación para CFDI real
--
-- Claves SAT por concepto. NULL para conservar compatibilidad con los datos
-- existentes y el modo DEMO; el modo real las exige al generar la factura.
-- Aditivo e idempotente.
-- =====================================================================

BEGIN;

ALTER TABLE servicios
  ADD COLUMN IF NOT EXISTS clave_prod_serv VARCHAR(8) NULL,
  ADD COLUMN IF NOT EXISTS clave_unidad VARCHAR(3) NULL;

ALTER TABLE refacciones
  ADD COLUMN IF NOT EXISTS clave_prod_serv VARCHAR(8) NULL,
  ADD COLUMN IF NOT EXISTS clave_unidad VARCHAR(3) NULL;

COMMENT ON COLUMN servicios.clave_prod_serv IS 'Clave de producto o servicio del catálogo SAT; obligatoria para CFDI real';
COMMENT ON COLUMN servicios.clave_unidad IS 'Clave de unidad del catálogo SAT; obligatoria para CFDI real';
COMMENT ON COLUMN refacciones.clave_prod_serv IS 'Clave de producto o servicio del catálogo SAT; obligatoria para CFDI real';
COMMENT ON COLUMN refacciones.clave_unidad IS 'Clave de unidad del catálogo SAT; obligatoria para CFDI real';

COMMIT;
