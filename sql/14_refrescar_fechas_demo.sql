-- =====================================================================
-- Apex Elite Motorsport - Bloque 14: renovar fechas de los datos DEMO
--
-- Se puede ejecutar cada vez que los datos de prueba "caduquen" (por
-- ejemplo antes de una presentación). Siempre calcula las fechas a partir
-- de HOY (CURRENT_DATE), así que nunca vuelven a quedar viejas.
--
--   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/14_refrescar_fechas_demo.sql
--
-- Respeta la regla "nada se borra de verdad" (SEG-07): las citas demo ya
-- pasadas se dan de baja lógica (activo = FALSE) y se crean nuevas; el
-- resto de registros demo se renuevan con UPDATE.
-- Solo toca registros marcados como demo ('[demo]' o 'DEMO-'); los datos
-- reales capturados desde la app NO se modifican.
-- Requiere 01 a 13.
-- =====================================================================

BEGIN;

-- ---------------------------------------------------------------------
-- 1) Citas demo: baja lógica de las pasadas y 8 nuevas en los próximos ~30 días
-- ---------------------------------------------------------------------
DO $$
DECLARE
  v_futuras   INTEGER;
  v_vehiculos INTEGER;
  i           INTEGER;
  r           RECORD;
  d           DATE;
  offsets     INTEGER[] := ARRAY[1, 2, 4, 7, 10, 14, 20, 27];
  horas       TIME[]    := ARRAY['09:00','10:30','12:00','16:00','09:30','11:00','13:00','17:00']::TIME[];
  motivos     TEXT[]    := ARRAY[
    'Servicio mayor programado', 'Ruido en suspensión delantera', 'Diagnóstico electrónico',
    'Cambio de pastillas y discos', 'Revisión previa a viaje', 'Cambio de aceite y filtros',
    'Alineación y balanceo', 'Revisión de aire acondicionado'];
BEGIN
  UPDATE citas
     SET activo = FALSE
   WHERE notas LIKE '[demo]%' AND activo = TRUE
     AND fecha_hora < CURRENT_DATE
     AND estado IN ('Agendada', 'Confirmada');

  SELECT COUNT(*) INTO v_futuras
    FROM citas WHERE notas LIKE '[demo]%' AND activo = TRUE AND fecha_hora >= CURRENT_DATE;
  SELECT COUNT(*) INTO v_vehiculos FROM vehiculos WHERE activo = TRUE;

  IF v_futuras < 8 AND v_vehiculos > 0 THEN
    FOR i IN 1..8 LOOP
      SELECT v.id AS vehiculo_id, v.cliente_id, (c.categoria = 'VIP') AS es_vip
        INTO r
        FROM vehiculos v JOIN clientes c ON c.id = v.cliente_id
       WHERE v.activo = TRUE
       ORDER BY v.id OFFSET ((i - 1) % v_vehiculos) LIMIT 1;

      d := CURRENT_DATE + offsets[i];
      IF EXTRACT(ISODOW FROM d) = 6 THEN d := d + 2;   -- sábado -> lunes
      ELSIF EXTRACT(ISODOW FROM d) = 7 THEN d := d + 1; -- domingo -> lunes
      END IF;

      INSERT INTO citas
        (cliente_id, vehiculo_id, fecha_hora, duracion_min, motivo, estado,
         recogida_domicilio, requiere_auto_cortesia, notas)
      VALUES
        (r.cliente_id, r.vehiculo_id, d + horas[i], 60 + (i % 3) * 30, motivos[i],
         CASE WHEN i % 2 = 0 THEN 'Confirmada' ELSE 'Agendada' END::estado_cita,
         r.es_vip, r.es_vip, '[demo] Cita de ejemplo generada automáticamente');
    END LOOP;
  END IF;
END $$;

-- ---------------------------------------------------------------------
-- 2) Pólizas demo: crear para autos sin póliza y renovar las vencidas
-- ---------------------------------------------------------------------
INSERT INTO polizas_seguro
  (vehiculo_id, aseguradora, numero_poliza, vigencia_inicio, vigencia_fin, cobertura)
SELECT v.id, 'Aseguradora Demo', 'DEMO-' || v.id,
       CURRENT_DATE + (CASE v.id % 4 WHEN 0 THEN 25 WHEN 1 THEN 90 WHEN 2 THEN 200 ELSE 330 END) - 365,
       CURRENT_DATE + (CASE v.id % 4 WHEN 0 THEN 25 WHEN 1 THEN 90 WHEN 2 THEN 200 ELSE 330 END),
       'Cobertura amplia (demo)'
  FROM vehiculos v
 WHERE v.activo = TRUE
   AND NOT EXISTS (SELECT 1 FROM polizas_seguro p WHERE p.vehiculo_id = v.id);

UPDATE polizas_seguro
   SET vigencia_inicio = CURRENT_DATE + (CASE vehiculo_id % 4 WHEN 0 THEN 25 WHEN 1 THEN 90 WHEN 2 THEN 200 ELSE 330 END) - 365,
       vigencia_fin    = CURRENT_DATE + (CASE vehiculo_id % 4 WHEN 0 THEN 25 WHEN 1 THEN 90 WHEN 2 THEN 200 ELSE 330 END)
 WHERE numero_poliza LIKE 'DEMO-%' AND vigencia_fin < CURRENT_DATE;

-- ---------------------------------------------------------------------
-- 3) Compras pendientes: fecha estimada de llegada en las próximas semanas
-- ---------------------------------------------------------------------
UPDATE compras
   SET fecha_estimada_llegada = CURRENT_DATE + (5 + (id % 5) * 7)
 WHERE activo = TRUE
   AND estado IN ('Aprobada', 'Enviada')
   AND (fecha_estimada_llegada IS NULL OR fecha_estimada_llegada < CURRENT_DATE);

-- ---------------------------------------------------------------------
-- 4) Recordatorios de mantenimiento demo
-- ---------------------------------------------------------------------
INSERT INTO recordatorios_mantenimiento (vehiculo_id, descripcion, fecha_objetivo)
SELECT v.id, '[demo] Servicio programado de mantenimiento',
       CURRENT_DATE + 10 + (v.id % 4) * 12
  FROM vehiculos v
 WHERE v.activo = TRUE
   AND NOT EXISTS (SELECT 1 FROM recordatorios_mantenimiento r
                    WHERE r.vehiculo_id = v.id AND r.descripcion LIKE '[demo]%');

UPDATE recordatorios_mantenimiento
   SET fecha_objetivo = CURRENT_DATE + 7 + (id % 4) * 9
 WHERE descripcion LIKE '[demo]%' AND cumplido = FALSE AND fecha_objetivo < CURRENT_DATE;

-- ---------------------------------------------------------------------
-- 5) Un préstamo de auto de cortesía vigente (demo) para un cliente VIP
-- ---------------------------------------------------------------------
INSERT INTO prestamos_cortesia
  (auto_cortesia_id, cliente_id, fecha_salida, fecha_regreso_estimada, km_salida,
   nivel_combustible_salida, danos_salida)
SELECT a.id, c.id, CURRENT_TIMESTAMP - INTERVAL '1 day', CURRENT_TIMESTAMP + INTERVAL '3 days',
       a.kilometraje_actual, 80, '[demo] Sin daños visibles a la salida'
  FROM autos_cortesia a
  CROSS JOIN LATERAL (SELECT id FROM clientes
                       WHERE categoria = 'VIP' AND activo = TRUE ORDER BY id LIMIT 1) c
 WHERE a.placas = 'COR-001' AND a.disponible = TRUE
   AND NOT EXISTS (SELECT 1 FROM prestamos_cortesia p
                    WHERE p.auto_cortesia_id = a.id AND p.fecha_regreso IS NULL);

UPDATE prestamos_cortesia
   SET fecha_regreso_estimada = CURRENT_TIMESTAMP + INTERVAL '3 days'
 WHERE danos_salida LIKE '[demo]%' AND fecha_regreso IS NULL
   AND fecha_regreso_estimada < CURRENT_TIMESTAMP;

COMMIT;
