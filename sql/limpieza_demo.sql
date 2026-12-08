-- ============================================================================
-- LIMPIEZA DE BASE DE DATOS PARA ENTORNO DE DEMOSTRACIÓN
-- Apex Elite Motorsport - PostgreSQL 16 (Aiven)
-- ============================================================================
-- Conserva 8 clientes reales, elimina duplicados "Cliente Lujo/VIP",
-- limpia en orden de FK y repuebla a 25 registros por tabla principal.
-- ============================================================================

BEGIN;

-- -----------------------------------------------------------------------------
-- 1. IDENTIFICAR CLIENTES REALES A CONSERVAR
-- -----------------------------------------------------------------------------
-- Creamos una tabla temporal con los 8 clientes reales (por nombre completo)
CREATE TEMP TABLE clientes_reales AS
SELECT id, nombre, apellido_paterno, apellido_materno
FROM clientes
WHERE (nombre || ' ' || apellido_paterno || ' ' || COALESCE(apellido_materno, '')) ILIKE ANY (ARRAY[
    '%Rodrigo Salgado%',
    '%Mariana Cortés%',
    '%Alejandra Ríos%',
    '%Emilio Duarte%',
    '%Héctor Mendoza%',
    '%Javier Ortega%',
    '%Sofía Vargas%',
    '%Valeria Núñez%'
]);

-- Verificación: deben ser exactamente 8
DO $$
DECLARE
    cnt integer;
BEGIN
    SELECT count(*) INTO cnt FROM clientes_reales;
    IF cnt <> 8 THEN
        RAISE EXCEPTION 'Se esperaban 8 clientes reales, se encontraron %', cnt;
    END IF;
    RAISE NOTICE 'Clientes reales confirmados: %', cnt;
END $$;

-- -----------------------------------------------------------------------------
-- 2. IDENTIFICAR CLIENTES FALSOS A ELIMINAR
-- -----------------------------------------------------------------------------
CREATE TEMP TABLE clientes_falsos AS
SELECT id
FROM clientes
WHERE (nombre ILIKE 'Cliente Lujo%' OR nombre ILIKE 'Cliente VIP%')
   AND id NOT IN (SELECT id FROM clientes_reales);

-- -----------------------------------------------------------------------------
-- 3. BORRADO EN CASCADA CONTROLADO (orden de FK)
-- -----------------------------------------------------------------------------

-- 3.1 Borrar detalle_orden de órdenes de clientes falsos
DELETE FROM detalle_orden
WHERE orden_id IN (
    SELECT id FROM ordenes_servicio WHERE cliente_id IN (SELECT id FROM clientes_falsos)
);
RAISE NOTICE 'detalle_orden eliminados: %', SQL%ROWCOUNT;

-- 3.2 Borrar pagos de órdenes de clientes falsos
DELETE FROM pagos
WHERE orden_id IN (
    SELECT id FROM ordenes_servicio WHERE cliente_id IN (SELECT id FROM clientes_falsos)
);
RAISE NOTICE 'pagos eliminados: %', SQL%ROWCOUNT;

-- 3.3 Borrar facturas vinculadas a esos pagos (por si acaso)
DELETE FROM facturas
WHERE pago_id IN (
    SELECT id FROM pagos WHERE orden_id IN (
        SELECT id FROM ordenes_servicio WHERE cliente_id IN (SELECT id FROM clientes_falsos)
    )
);
RAISE NOTICE 'facturas eliminadas: %', SQL%ROWCOUNT;

-- 3.4 Borrar ordenes_servicio de clientes falsos
DELETE FROM ordenes_servicio
WHERE cliente_id IN (SELECT id FROM clientes_falsos);
RAISE NOTICE 'ordenes_servicio eliminadas: %', SQL%ROWCOUNT;

-- 3.5 Borrar vehículos de clientes falsos
DELETE FROM vehiculos
WHERE cliente_id IN (SELECT id FROM clientes_falsos);
RAISE NOTICE 'vehiculos eliminados: %', SQL%ROWCOUNT;

-- 3.6 Borrar pólizas de vehículos ya eliminados (seguridad extra)
DELETE FROM polizas_seguro
WHERE vehiculo_id NOT IN (SELECT id FROM vehiculos);
RAISE NOTICE 'polizas_seguro huérfanas eliminadas: %', SQL%ROWCOUNT;

-- 3.7 Finalmente borrar los clientes falsos
DELETE FROM clientes
WHERE id IN (SELECT id FROM clientes_falsos);
RAISE NOTICE 'clientes falsos eliminados: %', SQL%ROWCOUNT;

-- -----------------------------------------------------------------------------
-- 4. VERIFICAR Y COMPLETAR A 25 CLIENTES
-- -----------------------------------------------------------------------------
-- Contar clientes restantes
DO $$
DECLARE
    cnt integer;
    necesitan integer;
BEGIN
    SELECT count(*) INTO cnt FROM clientes;
    RAISE NOTICE 'Clientes actuales: %', cnt;
    necesitan := 25 - cnt;
    IF necesitan > 0 THEN
        RAISE NOTICE 'Faltan % clientes para llegar a 25', necesitan;
    ELSE
        RAISE NOTICE 'Clientes OK (>=25)';
    END IF;
END $$;

-- Insertar clientes de relleno si faltan (nombres genéricos pero realistas)
-- Usamos una CTE para generar 17 clientes adicionales si hacen falta
WITH nuevos_clientes AS (
    SELECT *
    FROM (VALUES
        ('Carlos', 'Méndez', 'López', 'MELC850101HDFNDR01', '601', '5512345678', 'carlos.mendez@email.com'),
        ('Patricia', 'González', 'Ruiz', 'GORP900515MDFNZT02', '602', '5523456789', 'patricia.gonzalez@email.com'),
        ('Fernando', 'Ramírez', 'Torres', 'RAFT820320HDFMRN03', '603', '5534567890', 'fernando.ramirez@email.com'),
        ('Gabriela', 'Herrera', 'Vargas', 'HEVG951210MDFRRB04', '604', '5545678901', 'gabriela.herrera@email.com'),
        ('Roberto', 'Jiménez', 'Castro', 'JICR780707HDFMRS05', '605', '5556789012', 'roberto.jimenez@email.com'),
        ('Lucía', 'Morales', 'Ortiz', 'MOLL990112MDFRRC06', '606', '5567890123', 'lucia.morales@email.com'),
        ('Andrés', 'Sánchez', 'Delgado', 'SAAD880909HDFNCG07', '607', '5578901234', 'andres.sanchez@email.com'),
        ('Mónica', 'Flores', 'Rojas', 'FOMR910404MDFLRJ08', '608', '5589012345', 'monica.flores@email.com'),
        ('Diego', 'Vega', 'Mendoza', 'VEMD840606HDFGNZ09', '609', '5590123456', 'diego.vega@email.com'),
        ('Isabel', 'Ríos', 'Gutiérrez', 'RIGI961111MDFSRT10', '610', '5501234567', 'isabel.rios@email.com'),
        ('Sergio', 'Torres', 'Pérez', 'TOPS930808HDFRRR11', '611', '5511122233', 'sergio.torres@email.com'),
        ('Carolina', 'Vargas', 'Soto', 'VASC970202MDFRCT12', '612', '5522233344', 'carolina.vargas@email.com'),
        ('Miguel', 'Cruz', 'Reyes', 'CURM890303HDFRYG13', '613', '5533344455', 'miguel.cruz@email.com'),
        ('Valentina', 'Ortega', 'Herrera', 'OEHV940505MDFTRR14', '614', '5544455566', 'valentina.ortega@email.com'),
        ('Alejandro', 'Reyes', 'Flores', 'REFA920707HDFYLS15', '615', '5555566677', 'alejandro.reyes@email.com'),
        ('Daniela', 'Gutiérrez', 'Morales', 'GUMD980909MDFTRL16', '616', '5566677788', 'daniela.gutierrez@email.com'),
        ('Ricardo', 'Soto', 'Cruz', 'SOCR901010HDFTZR17', '617', '5577788899', 'ricardo.soto@email.com')
    ) AS t(nombre, apellido_paterno, apellido_materno, rfc, codigo_postal, telefono, email)
    LIMIT (SELECT GREATEST(0, 25 - count(*)) FROM clientes)
)
INSERT INTO clientes (nombre, apellido_paterno, apellido_materno, rfc, regimen_fiscal, codigo_postal, telefono, email, categoria_vip, fecha_registro)
SELECT
    nombre,
    apellido_paterno,
    apellido_materno,
    rfc,
    '601',
    codigo_postal,
    telefono,
    email,
    CASE WHEN random() < 0.15 THEN true ELSE false END, -- ~15% VIP
    (now() - interval '1 day' * floor(random() * 365))::timestamp
FROM nuevos_clientes
ON CONFLICT (rfc) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 5. ASEGURAR 25 VEHÍCULOS
-- -----------------------------------------------------------------------------
-- Primero eliminar vehículos huérfanos (sin cliente válido - seguridad)
DELETE FROM vehiculos
WHERE cliente_id NOT IN (SELECT id FROM clientes);

-- Contar vehículos actuales
DO $$
DECLARE
    cnt integer;
BEGIN
    SELECT count(*) INTO cnt FROM vehiculos;
    RAISE NOTICE 'Vehículos actuales: %', cnt;
END $$;

-- Insertar vehículos de relleno para llegar a 25
WITH clientes_con_pocos_autos AS (
    SELECT c.id AS cliente_id,
           count(v.id) AS num_autos
    FROM clientes c
    LEFT JOIN vehiculos v ON v.cliente_id = c.id
    GROUP BY c.id
    HAVING count(v.id) < 3 -- máx 2 por cliente para distribuir
    ORDER BY random()
    LIMIT 25
),
marcas_modelos AS (
    SELECT * FROM (VALUES
        ('Porsche', '911 Carrera S', 2023, 'Negro'),
        ('Ferrari', 'F8 Tributo', 2022, 'Rosso Corsa'),
        ('Lamborghini', 'Huracán EVO', 2023, 'Arancio Argos'),
        ('McLaren', '720S', 2022, 'Orange'),
        ('Aston Martin', 'DB11', 2023, 'Silver'),
        ('Bentley', 'Continental GT', 2022, 'Beluga'),
        ('Rolls-Royce', 'Ghost', 2023, 'Black'),
        ('Mercedes-AMG', 'GT 63 S', 2023, 'Gris Magnesio'),
        ('BMW', 'M8 Competition', 2022, 'Azul Isle of Man'),
        ('Audi', 'R8 V10 Performance', 2023, 'Rojo Tango'),
        ('Lexus', 'LC 500', 2022, 'Blanco Perlado'),
        ('Maserati', 'MC20', 2023, 'Azzurro Thetis'),
        ('Jaguar', 'F-Type R', 2022, 'Verde British Racing'),
        ('Nissan', 'GT-R Nismo', 2023, 'Plateado'),
        ('Chevrolet', 'Corvette Z06', 2023, 'Amarillo'),
        ('Ford', 'GT', 2022, 'Azul Grabber'),
        ('Dodge', 'Challenger SRT Hellcat', 2023, 'Naranja')
    ) AS t(marca, modelo, anio, color)
),
nuevos_vehiculos AS (
    SELECT
        c.cliente_id,
        m.marca,
        m.modelo,
        m.anio,
        m.color,
        upper(substring(md5(random()::text || c.cliente_id::text || m.marca) from 1 for 7)) AS placas,
        upper(substring(md5(random()::text || c.cliente_id::text || m.modelo) from 1 for 17)) AS vin,
        (30000 + floor(random() * 80000))::int AS kilometraje_actual,
        'Disponible' AS estado,
        now() - interval '1 day' * floor(random() * 180) AS fecha_ingreso
    FROM clientes_con_pocos_autos c
    CROSS JOIN LATERAL (
        SELECT * FROM marcas_modelos
        ORDER BY random()
        LIMIT 1
    ) m
    WHERE (SELECT count(*) FROM vehiculos) < 25
    LIMIT GREATEST(0, 25 - (SELECT count(*) FROM vehiculos))
)
INSERT INTO vehiculos (cliente_id, marca, modelo, anio, numero_placa, vin, color, kilometraje_actual, estado, fecha_ingreso)
SELECT cliente_id, marca, modelo, anio, placas, vin, color, kilometraje_actual, estado, fecha_ingreso
FROM nuevos_vehiculos
ON CONFLICT (numero_placa) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 6. CREAR 25 ÓRDENES DE SERVICIO NUEVAS (con fechas recientes)
-- -----------------------------------------------------------------------------
-- Obtener mecánicos reales
CREATE TEMP TABLE mecanicos_reales AS
SELECT id, nombre
FROM usuarios
WHERE rol = 'Mecanico' AND activo = true
LIMIT 5;

-- Verificar que hay mecánicos
DO $$
DECLARE
    cnt integer;
BEGIN
    SELECT count(*) INTO cnt FROM mecanicos_reales;
    IF cnt = 0 THEN
        RAISE EXCEPTION 'No hay mecánicos activos en la tabla usuarios';
    END IF;
    RAISE NOTICE 'Mecánicos disponibles: %', cnt;
END $$;

-- Limpiar órdenes antiguas de prueba (opcional: las que no son de los 8 clientes reales)
-- Mantenemos solo las órdenes de los 8 clientes reales + las nuevas que vamos a crear
DELETE FROM detalle_orden
WHERE orden_id IN (
    SELECT id FROM ordenes_servicio
    WHERE cliente_id NOT IN (SELECT id FROM clientes_reales)
);

DELETE FROM pagos
WHERE orden_id IN (
    SELECT id FROM ordenes_servicio
    WHERE cliente_id NOT IN (SELECT id FROM clientes_reales)
);

DELETE FROM ordenes_servicio
WHERE cliente_id NOT IN (SELECT id FROM clientes_reales);

-- Ahora crear 25 órdenes nuevas distribuidas entre clientes reales y nuevos
WITH clientes_para_ordenes AS (
    SELECT id FROM clientes ORDER BY random() LIMIT 25
),
vehiculos_disponibles AS (
    SELECT v.id, v.cliente_id, v.marca, v.modelo, v.numero_placa
    FROM vehiculos v
    JOIN clientes_para_ordenes c ON v.cliente_id = c.id
    WHERE v.estado = 'Disponible'
    LIMIT 25
),
mecanicos_asignados AS (
    SELECT id, nombre,
           row_number() OVER (ORDER BY random()) AS rn
    FROM mecanicos_reales
),
etapas_validas AS (
    SELECT unnest(ARRAY['Recibido', 'Diagnostico', 'Reparacion', 'Listo', 'Entregado']) AS etapa
),
ordenes_nuevas AS (
    SELECT
        c.id AS cliente_id,
        v.id AS vehiculo_id,
        v.marca AS vehiculo_marca,
        v.modelo AS vehiculo_modelo,
        v.numero_placa AS vehiculo_placas,
        cli.nombre || ' ' || cli.apellido_paterno AS cliente_nombre,
        m.id AS mecanico_id,
        e.etapa AS estado,
        CASE
            WHEN e.etapa IN ('Listo', 'Entregado') THEN now() - interval '1 day' * floor(random() * 10)
            ELSE now() - interval '1 day' * floor(random() * 30)
        END AS created_at,
        CASE
            WHEN e.etapa = 'Entregado' THEN now() - interval '1 hour' * floor(random() * 24)
            WHEN e.etapa = 'Listo' THEN now() - interval '1 hour' * floor(random() * 12)
            ELSE NULL
        END AS fecha_cierre,
        'ORD-' || to_char(now(), 'YYYYMMDD') || '-' || lpad(row_number() OVER (ORDER BY random())::text, 4, '0') AS numero_orden,
        (5000 + floor(random() * 150000))::numeric(12,2) AS total_general,
        CASE
            WHEN random() < 0.2 THEN 'Diagnostico: Revisión completa de frenos y suspensión.'
            WHEN random() < 0.4 THEN 'Mantenimiento: Cambio de aceite, filtros y revisión de 20 puntos.'
            WHEN random() < 0.6 THEN 'Reparación: Sustitución de pastillas y discos de freno delanteros.'
            WHEN random() < 0.8 THEN 'Diagnostico: Fallo en sistema de inyección electrónica.'
            ELSE 'Reparación: Reconstrucción de motor y cambio de turbo.'
        END AS falla_reportada
    FROM clientes_para_ordenes c
    JOIN vehiculos_disponibles v ON v.cliente_id = c.id
    JOIN clientes cli ON cli.id = c.id
    JOIN mecanicos_asignados m ON m.rn = ((row_number() OVER (ORDER BY random())) % (SELECT count(*) FROM mecanicos_asignados)) + 1
    CROSS JOIN LATERAL (
        SELECT etapa FROM etapas_validas ORDER BY random() LIMIT 1
    ) e
    LIMIT 25
)
INSERT INTO ordenes_servicio (
    cliente_id, vehiculo_id, mecanico_id, etapa_actual, estado,
    total_general, fecha_creacion, fecha_cierre, numero_orden, falla_reportada,
    vehiculo_marca, vehiculo_modelo, vehiculo_placas, cliente_nombre
)
SELECT
    cliente_id, vehiculo_id, mecanico_id, estado, 'Activo',
    total_general, created_at, fecha_cierre, numero_orden, falla_reportada,
    vehiculo_marca, vehiculo_modelo, vehiculo_placas, cliente_nombre
FROM ordenes_nuevas;

-- -----------------------------------------------------------------------------
-- 7. CREAR DETALLE_ORDEN PARA LAS 25 ÓRDENES NUEVAS
-- -----------------------------------------------------------------------------
WITH ordenes_recien_creadas AS (
    SELECT id, total_general
    FROM ordenes_servicio
    WHERE numero_orden LIKE 'ORD-' || to_char(now(), 'YYYYMMDD') || '-%'
    ORDER BY fecha_creacion
    LIMIT 25
),
conceptos AS (
    SELECT * FROM (VALUES
        ('mano_obra', 'Diagnóstico computarizado', 1, 1500.00),
        ('pieza', 'Pastillas de freno Brembo (juego delantero)', 1, 8500.00),
        ('mano_obra', 'Cambio de pastillas y discos delanteros', 2, 3200.00),
        ('pieza', 'Discos de freno ventilados (par)', 1, 12000.00),
        ('mano_obra', 'Alineación y balanceo', 1, 1800.00),
        ('pieza', 'Aceite sintético 5W-40 (10L)', 1, 2500.00),
        ('mano_obra', 'Cambio de aceite y filtro', 1, 1200.00),
        ('pieza', 'Filtro de aceite OEM', 1, 800.00),
        ('pieza', 'Filtro de aire', 1, 1200.00),
        ('mano_obra', 'Revisión de 20 puntos', 1, 2500.00),
        ('pieza', 'Bujías de iridio (juego 8)', 1, 6500.00),
        ('mano_obra', 'Cambio de bujías', 1, 3500.00),
        ('pieza', 'Bobina de encendido', 2, 4200.00),
        ('mano_obra', 'Sustitución bobinas y diagnóstico inyección', 2, 4800.00),
        ('pieza', 'Kit de distribución', 1, 15000.00),
        ('mano_obra', 'Cambio de distribución y bomba de agua', 3, 12000.00),
        ('pieza', 'Turbo Garrett GTX', 1, 45000.00),
        ('mano_obra', 'Reconstrucción motor + turbo', 1, 35000.00)
    ) AS t(concepto, descripcion, cantidad, precio_unitario)
),
detalles_generados AS (
    SELECT
        o.id AS orden_id,
        con.concepto,
        con.descripcion,
        con.cantidad,
        con.precio_unitario,
        row_number() OVER (PARTITION BY o.id ORDER BY random()) AS rn
    FROM ordenes_recien_creadas o
    CROSS JOIN LATERAL (
        SELECT * FROM conceptos ORDER BY random() LIMIT (2 + floor(random() * 3)::int)
    ) con
)
INSERT INTO detalle_orden (orden_id, concepto, descripcion, cantidad, precio_unitario)
SELECT orden_id, concepto, descripcion, cantidad, precio_unitario
FROM detalles_generados
WHERE rn <= 4; -- máx 4 conceptos por orden

-- -----------------------------------------------------------------------------
-- 8. CREAR PAGOS PARA ÓRDENES EN ESTADO LISTO/ENTREGADO
-- -----------------------------------------------------------------------------
WITH ordenes_pagables AS (
    SELECT id, total_general, cliente_id
    FROM ordenes_servicio
    WHERE estado IN ('Listo', 'Entregado')
      AND total_general > 0
      AND numero_orden LIKE 'ORD-' || to_char(now(), 'YYYYMMDD') || '-%'
)
INSERT INTO pagos (orden_id, monto, tipo, metodo_pago, fecha_pago, saldo_pendiente, comprobante_fiscal)
SELECT
    id,
    total_general,
    CASE WHEN random() < 0.3 THEN 'anticipo' WHEN random() < 0.6 THEN 'parcial' ELSE 'liquidacion' END,
    CASE WHEN random() < 0.5 THEN 'Transferencia' WHEN random() < 0.8 THEN 'Tarjeta' ELSE 'Efectivo' END,
    now() - interval '1 hour' * floor(random() * 48),
    0,
    'COMP-' || to_char(now(), 'YYYYMMDD') || '-' || lpad(row_number() OVER (ORDER BY random())::text, 6, '0')
FROM ordenes_pagables;

-- -----------------------------------------------------------------------------
-- 9. VERIFICACIÓN FINAL
-- -----------------------------------------------------------------------------
DO $$
DECLARE
    c_cli integer;
    c_veh integer;
    c_ord integer;
    c_det integer;
    c_pag integer;
BEGIN
    SELECT count(*) INTO c_cli FROM clientes;
    SELECT count(*) INTO c_veh FROM vehiculos;
    SELECT count(*) INTO c_ord FROM ordenes_servicio;
    SELECT count(*) INTO c_det FROM detalle_orden;
    SELECT count(*) INTO c_pag FROM pagos;

    RAISE NOTICE '=== RESUMEN FINAL ===';
    RAISE NOTICE 'Clientes: % (esperado 25)', c_cli;
    RAISE NOTICE 'Vehículos: % (esperado 25)', c_veh;
    RAISE NOTICE 'Órdenes: % (esperado 25)', c_ord;
    RAISE NOTICE 'Detalles: %', c_det;
    RAISE NOTICE 'Pagos: %', c_pag;

    IF c_cli <> 25 OR c_veh <> 25 OR c_ord <> 25 THEN
        RAISE WARNING 'ALGUNA TABLA NO TIENE 25 REGISTROS EXACTOS';
    ELSE
        RAISE NOTICE '✓ Todas las tablas principales tienen exactamente 25 registros';
    END IF;
END $$;

-- Limpiar tablas temporales
DROP TABLE IF EXISTS clientes_reales;
DROP TABLE IF EXISTS clientes_falsos;
DROP TABLE IF EXISTS mecanicos_reales;

COMMIT;

-- ============================================================================
-- FIN DEL SCRIPT
-- ============================================================================