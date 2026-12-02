-- =====================================================================
-- Apex Elite Motorsport - Bloque 15: cierre del módulo premium
--
-- COR-03: guarda el nivel de combustible al recibir un auto de cortesía.
-- Es una migración aditiva e idempotente para bases donde sql/12 ya se
-- aplicó antes de agregar esta columna. Requiere los bloques 01 a 12.
-- =====================================================================

BEGIN;

ALTER TABLE prestamos_cortesia
  ADD COLUMN IF NOT EXISTS nivel_combustible_regreso INTEGER NULL;

DO $$ BEGIN
  IF NOT EXISTS (
    SELECT 1
      FROM pg_constraint
     WHERE conname = 'ck_prestamos_combustible_regreso'
       AND conrelid = 'prestamos_cortesia'::regclass
  ) THEN
    ALTER TABLE prestamos_cortesia
      ADD CONSTRAINT ck_prestamos_combustible_regreso
      CHECK (
        nivel_combustible_regreso IS NULL
        OR nivel_combustible_regreso BETWEEN 0 AND 100
      );
  END IF;
END $$;

COMMENT ON COLUMN prestamos_cortesia.nivel_combustible_regreso IS
  'Porcentaje de combustible al recibir el auto de cortesía (0 a 100)';

COMMIT;
