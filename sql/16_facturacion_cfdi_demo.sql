-- =====================================================================
-- Apex Elite Motorsport - Bloque 16: cierre y facturación CFDI demo
--
-- FAC-03/FAC-05: conserva una copia inmutable de los datos del comprobante
-- para que cambios posteriores del cliente u orden no alteren el documento.
-- FAC-04: registra quién y cuándo canceló una factura.
-- Aditivo e idempotente. Requiere los bloques anteriores.
-- =====================================================================

BEGIN;

ALTER TABLE facturas
  ADD COLUMN IF NOT EXISTS datos_cfdi JSONB NULL,
  ADD COLUMN IF NOT EXISTS cancelada_por VARCHAR(150) NULL,
  ADD COLUMN IF NOT EXISTS fecha_cancelacion TIMESTAMP NULL;

COMMENT ON COLUMN facturas.datos_cfdi IS
  'Snapshot JSON del CFDI 4.0 DEMO generado; no tiene validez fiscal ni timbre';
COMMENT ON COLUMN facturas.cancelada_por IS
  'Usuario administrador que canceló la factura (FAC-04)';
COMMENT ON COLUMN facturas.fecha_cancelacion IS
  'Fecha y hora de cancelación de la factura (FAC-04)';

COMMIT;
