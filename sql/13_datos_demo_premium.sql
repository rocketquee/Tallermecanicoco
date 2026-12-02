-- =====================================================================
-- Apex Elite Motorsport - Bloque 13: datos demo del módulo premium
--
-- Carga: catálogo de marcas/modelos, plantilla de inspección, proveedores
-- de Alemania e Inglaterra, ~26 refacciones nuevas (con algunas en alerta
-- de stock bajo), 2 autos de cortesía y el enlace de los vehículos
-- existentes con el catálogo.
--
-- Idempotente: no duplica nada si se ejecuta otra vez (y no pisa lo que ya
-- se haya editado desde la app). Requiere 01 a 12.
-- Los nombres de proveedores de Alemania e Inglaterra son FICTICIOS (demo).
-- anio_inicio de los modelos es una referencia aproximada.
-- =====================================================================

BEGIN;

-- ---------------------------------------------------------------------
-- Marcas
-- ---------------------------------------------------------------------
INSERT INTO catalogo_marcas (nombre, pais_origen, es_lujo) VALUES
  ('Aston Martin', 'Reino Unido', TRUE),
  ('Audi',         'Alemania',    TRUE),
  ('Bentley',      'Reino Unido', TRUE),
  ('BMW',          'Alemania',    TRUE),
  ('Bugatti',      'Francia',     TRUE),
  ('Chevrolet',    'Estados Unidos', FALSE),
  ('Ferrari',      'Italia',      TRUE),
  ('Ford',         'Estados Unidos', FALSE),
  ('Lamborghini',  'Italia',      TRUE),
  ('Lexus',        'Japón',       TRUE),
  ('Maserati',     'Italia',      TRUE),
  ('McLaren',      'Reino Unido', TRUE),
  ('Mercedes-Benz','Alemania',    TRUE),
  ('Nissan',       'Japón',       FALSE),
  ('Porsche',      'Alemania',    TRUE),
  ('Rolls-Royce',  'Reino Unido', TRUE),
  ('Toyota',       'Japón',       FALSE),
  ('Volkswagen',   'Alemania',    FALSE)
ON CONFLICT (nombre) DO NOTHING;

-- ---------------------------------------------------------------------
-- Modelos
-- ---------------------------------------------------------------------
INSERT INTO catalogo_modelos (marca_id, nombre, tipo_carroceria, anio_inicio)
SELECT m.id, v.modelo, v.carroceria::tipo_carroceria, v.anio
  FROM (VALUES
    ('Aston Martin','DB11','Coupe',2016), ('Aston Martin','Vantage','Deportivo',2018),
    ('Aston Martin','DBX','SUV',2020), ('Aston Martin','DBS Superleggera','Coupe',2018),
    ('Audi','R8','Deportivo',2006), ('Audi','RS6 Avant','Otro',2002),
    ('Audi','RS Q8','SUV',2020), ('Audi','Q5','SUV',2008),
    ('Bentley','Continental GT','Coupe',2003), ('Bentley','Bentayga','SUV',2016),
    ('Bentley','Flying Spur','Sedan',2005), ('Bentley','Mulsanne','Sedan',2010),
    ('BMW','M3','Sedan',1986), ('BMW','M4 Competition','Coupe',2014),
    ('BMW','M5','Sedan',1985), ('BMW','X5 M','SUV',2009),
    ('Bugatti','Veyron','Hipercar',2005), ('Bugatti','Chiron','Hipercar',2016),
    ('Bugatti','Divo','Hipercar',2018), ('Bugatti','Mistral','Hipercar',2024),
    ('Bugatti','Tourbillon','Hipercar',2024),
    ('Chevrolet','Corvette','Deportivo',1953), ('Chevrolet','Camaro','Coupe',1966),
    ('Ferrari','458 Italia','Deportivo',2009), ('Ferrari','488 GTB','Deportivo',2015),
    ('Ferrari','F8 Tributo','Deportivo',2019), ('Ferrari','812 Superfast','Deportivo',2017),
    ('Ferrari','Roma','Coupe',2020), ('Ferrari','Portofino','Convertible',2017),
    ('Ferrari','SF90 Stradale','Hipercar',2019), ('Ferrari','296 GTB','Deportivo',2022),
    ('Ferrari','Purosangue','SUV',2022),
    ('Ford','Mustang GT','Coupe',1964), ('Ford','F-150 Raptor','Pickup',2010),
    ('Lamborghini','Gallardo','Deportivo',2003), ('Lamborghini','Aventador','Deportivo',2011),
    ('Lamborghini','Huracán','Deportivo',2014), ('Lamborghini','Urus','SUV',2018),
    ('Lamborghini','Revuelto','Deportivo',2023),
    ('Lexus','LC 500','Coupe',2017), ('Lexus','RX 350','SUV',1998), ('Lexus','LX 600','SUV',2022),
    ('Maserati','GranTurismo','Coupe',2007), ('Maserati','Ghibli','Sedan',2013),
    ('Maserati','Levante','SUV',2016), ('Maserati','MC20','Deportivo',2020),
    ('McLaren','570S','Deportivo',2015), ('McLaren','720S','Deportivo',2017),
    ('McLaren','GT','Coupe',2019), ('McLaren','Artura','Deportivo',2021),
    ('Mercedes-Benz','Clase S','Sedan',1972), ('Mercedes-Benz','E 300','Sedan',1993),
    ('Mercedes-Benz','AMG GT','Deportivo',2014), ('Mercedes-Benz','G 63 AMG','SUV',2012),
    ('Nissan','GT-R','Deportivo',2007), ('Nissan','370Z','Coupe',2009),
    ('Porsche','911','Deportivo',1964), ('Porsche','718 Cayman','Coupe',2016),
    ('Porsche','Cayenne','SUV',2002), ('Porsche','Macan','SUV',2014),
    ('Porsche','Panamera','Sedan',2009), ('Porsche','Taycan','Sedan',2019),
    ('Rolls-Royce','Phantom','Sedan',2003), ('Rolls-Royce','Ghost','Sedan',2009),
    ('Rolls-Royce','Wraith','Coupe',2013), ('Rolls-Royce','Dawn','Convertible',2015),
    ('Rolls-Royce','Cullinan','SUV',2018), ('Rolls-Royce','Spectre','Coupe',2023),
    ('Toyota','Corolla','Sedan',1966), ('Toyota','Supra','Coupe',2019),
    ('Toyota','Land Cruiser','SUV',1951),
    ('Volkswagen','Golf GTI','Hatchback',1976)
  ) AS v(marca, modelo, carroceria, anio)
  JOIN catalogo_marcas m ON m.nombre = v.marca
ON CONFLICT (marca_id, nombre) DO NOTHING;

-- Enlaza los vehículos que ya existen con el catálogo (coincidencia por prefijo,
-- gana el nombre de modelo más largo). Solo toca los que aún no tienen modelo_id.
UPDATE vehiculos v
   SET modelo_id = x.modelo_id,
       tipo_carroceria = COALESCE(v.tipo_carroceria, x.tipo_carroceria)
  FROM (
    SELECT DISTINCT ON (v2.id) v2.id AS vid, cm.id AS modelo_id, cm.tipo_carroceria
      FROM vehiculos v2
      JOIN catalogo_marcas ma ON lower(ma.nombre) = lower(v2.marca)
      JOIN catalogo_modelos cm ON cm.marca_id = ma.id
                              AND lower(v2.modelo) LIKE lower(cm.nombre) || '%'
     WHERE v2.modelo_id IS NULL
     ORDER BY v2.id, length(cm.nombre) DESC
  ) x
 WHERE v.id = x.vid;

-- ---------------------------------------------------------------------
-- Plantilla de inspección (lo que ve la tableta del mecánico / recepción)
-- ---------------------------------------------------------------------
INSERT INTO plantilla_inspeccion (tipo, categoria, punto, orden_visual)
SELECT v.tipo::tipo_inspeccion, v.categoria, v.punto, v.orden
  FROM (VALUES
    ('Recepcion','Accesorios','Llanta de refacción / kit de reparación',1),
    ('Recepcion','Accesorios','Gato y herramienta',2),
    ('Recepcion','Accesorios','Tapetes',3),
    ('Recepcion','Accesorios','Llaves entregadas (cantidad)',4),
    ('Recepcion','Accesorios','Documentos en guantera',5),
    ('Recepcion','Funcionamiento','Pantalla / sistema de audio',6),
    ('Recepcion','Funcionamiento','Aire acondicionado',7),
    ('Recepcion','Funcionamiento','Testigos encendidos en el tablero',8),
    ('Multipunto','Frenos','Pastillas delanteras',1),
    ('Multipunto','Frenos','Pastillas traseras',2),
    ('Multipunto','Frenos','Discos',3),
    ('Multipunto','Frenos','Líquido de frenos',4),
    ('Multipunto','Motor','Nivel y estado del aceite',5),
    ('Multipunto','Motor','Fugas visibles',6),
    ('Multipunto','Motor','Refrigerante',7),
    ('Multipunto','Motor','Bandas y mangueras',8),
    ('Multipunto','Motor','Batería',9),
    ('Multipunto','Suspensión y dirección','Amortiguadores',10),
    ('Multipunto','Suspensión y dirección','Rótulas y terminales',11),
    ('Multipunto','Suspensión y dirección','Alineación',12),
    ('Multipunto','Llantas','Desgaste de banda',13),
    ('Multipunto','Llantas','Presión',14),
    ('Multipunto','Llantas','Rines (golpes / rayones)',15),
    ('Multipunto','Transmisión','Nivel y estado del fluido',16),
    ('Multipunto','Transmisión','Embrague / doble embrague',17),
    ('Multipunto','Eléctrico y luces','Luces delanteras y traseras',18),
    ('Multipunto','Eléctrico y luces','Limpiaparabrisas',19),
    ('Multipunto','Eléctrico y luces','Lectura de códigos con escáner',20),
    ('Multipunto','Carrocería e interior','Golpes o rayones nuevos',21),
    ('Multipunto','Carrocería e interior','Elevadores y cerraduras',22)
  ) AS v(tipo, categoria, punto, orden)
ON CONFLICT (tipo, categoria, punto) DO NOTHING;

-- ---------------------------------------------------------------------
-- Proveedores de Alemania e Inglaterra (demo) — la entrevista menciona
-- Italia, Alemania e Inglaterra con 2 a 8 semanas de entrega.
-- ---------------------------------------------------------------------
INSERT INTO proveedores (nombre, pais, contacto, telefono, correo, tiempo_entrega_dias, moneda)
SELECT v.nombre, v.pais, NULL, NULL, NULL, v.dias, v.moneda::moneda_proveedor
  FROM (VALUES
    ('Bavaria Teile GmbH',     'Alemania',   56, 'EUR'),
    ('Albion Motor Parts Ltd', 'Inglaterra', 35, 'GBP')
  ) AS v(nombre, pais, dias, moneda)
 WHERE NOT EXISTS (SELECT 1 FROM proveedores p WHERE p.nombre = v.nombre);

-- ---------------------------------------------------------------------
-- Refacciones nuevas. Consumibles/tornillería: stock_minimo 2 (alerta con 2 o
-- menos). Piezas especiales por marca: sin stock, se piden por trabajo.
-- Cada pieza con stock genera su movimiento de 'Entrada' de carga inicial.
-- ---------------------------------------------------------------------
WITH nuevas AS (
  INSERT INTO refacciones
    (nombre, marca, es_especial, stock_actual, stock_minimo, precio_costo, precio_venta, proveedor_id)
  SELECT v.nombre, v.marca, v.especial, v.stock, v.minimo, v.costo, v.venta,
         (SELECT p.id FROM proveedores p WHERE p.nombre = v.proveedor LIMIT 1)
    FROM (VALUES
      -- Consumibles y tornillería
      ('Aceite sintético 5W-40 (litro)',          'Mobil 1',       FALSE, 36, 2,    280.00,    460.00, 'SAFE Refacciones'),
      ('Aceite sintético 0W-40 (litro)',          'Castrol Edge',  FALSE, 24, 2,    310.00,    520.00, 'Refacciones Originales OEM'),
      ('Filtro de aceite',                        'Mann-Filter',   FALSE, 18, 2,    180.00,    320.00, 'SAFE Refacciones'),
      ('Filtro de aire de motor',                 'Mann-Filter',   FALSE, 10, 2,    450.00,    780.00, 'Embler Autopartes'),
      ('Filtro de cabina carbón activado',        'Mahle',         FALSE, 12, 2,    220.00,    420.00, 'Embler Autopartes'),
      ('Bujía de iridio',                         'NGK',           FALSE, 40, 2,    260.00,    450.00, 'SAFE Refacciones'),
      ('Líquido de frenos DOT 4 (1 L)',           'Brembo',        FALSE, 14, 2,    190.00,    340.00, 'Refacciones Originales OEM'),
      ('Refrigerante G12+ (galón)',               'Febi Bilstein', FALSE,  9, 2,    380.00,    650.00, 'SAFE Refacciones'),
      ('Limpiaparabrisas (par)',                  'Bosch',         FALSE,  8, 2,    420.00,    720.00, 'SAFE Refacciones'),
      ('Batería AGM 70 Ah',                       'Varta',         FALSE,  3, 2,   3100.00,   4900.00, 'Embler Autopartes'),
      ('Kit de tornillería M10 inoxidable',       'Bosch',         FALSE, 25, 2,    540.00,    890.00, 'SAFE Refacciones'),
      ('Grasa de cobre antiagarrotamiento',       'Liqui Moly',    FALSE,  2, 2,    150.00,    290.00, 'SAFE Refacciones'),
      ('Sellador de silicón alta temperatura',    'Permatex',      FALSE,  1, 2,    120.00,    240.00, 'SAFE Refacciones'),
      ('Surtido de fusibles automotriz',          'Bosch',         FALSE,  2, 2,    210.00,    380.00, 'SAFE Refacciones'),
      -- Piezas de alto desempeño con existencia
      ('Pastillas de freno cerámicas (eje delantero)', 'Brembo',   FALSE,  4, 2,  14500.00,  21800.00, 'Refacciones Originales OEM'),
      ('Discos de freno ventilados (par)',        'Brembo',        FALSE,  3, 2,  18500.00,  27500.00, 'Refacciones Originales OEM'),
      ('Amortiguadores deportivos (par)',         'Bilstein',      FALSE,  2, 2,  22000.00,  33500.00, 'Refacciones Originales OEM'),
      ('Kit de embrague',                         'Sachs',         FALSE,  1, 2,  16500.00,  25800.00, 'Embler Autopartes'),
      ('Bomba de agua',                           'Febi Bilstein', FALSE,  2, 2,   4800.00,   7600.00, 'SAFE Refacciones'),
      ('Correa de accesorios',                    'Gates',         FALSE,  6, 2,    950.00,   1650.00, 'SAFE Refacciones'),
      -- Piezas especiales por marca (no se guardan en inventario: se piden por trabajo)
      ('Pastillas cerámicas de carbono Ferrari 488 GTB',          'Ferrari',     TRUE, 0, 0,  90000.00, 120000.00, 'Ricambi Milano S.r.l.'),
      ('Discos carbono-cerámicos Lamborghini Huracán (par)',      'Lamborghini', TRUE, 0, 0, 130000.00, 180000.00, 'Ricambi Milano S.r.l.'),
      ('Módulo de transmisión doble embrague Ferrari F8',         'Ferrari',     TRUE, 0, 0, 210000.00, 285000.00, 'Ricambi Milano S.r.l.'),
      ('Sistema de escape deportivo Porsche 911',                 'Akrapovič',   TRUE, 0, 0,  85000.00, 118000.00, 'Bavaria Teile GmbH'),
      ('Compresor de suspensión neumática Mercedes Clase S',      'Mercedes-Benz',TRUE,0, 0,  48000.00,  68000.00, 'Bavaria Teile GmbH'),
      ('Faro LED matricial Audi RS6',                             'Audi',        TRUE, 0, 0,  38000.00,  52000.00, 'Bavaria Teile GmbH'),
      ('Compresor de suspensión neumática Rolls-Royce Phantom',   'Rolls-Royce', TRUE, 0, 0,  62000.00,  88000.00, 'Albion Motor Parts Ltd'),
      ('Kit de frenos carbono-cerámico Bentley Continental GT',   'Bentley',     TRUE, 0, 0, 120000.00, 165000.00, 'Albion Motor Parts Ltd')
    ) AS v(nombre, marca, especial, stock, minimo, costo, venta, proveedor)
   WHERE NOT EXISTS (SELECT 1 FROM refacciones r WHERE r.nombre = v.nombre)
  RETURNING id, stock_actual
)
INSERT INTO movimientos_inventario (refaccion_id, tipo, cantidad, motivo, usuario)
SELECT id, 'Entrada', stock_actual, 'Carga inicial (demo)', 'Sistema'
  FROM nuevas WHERE stock_actual > 0;

-- ---------------------------------------------------------------------
-- Autos de cortesía (demo)
-- ---------------------------------------------------------------------
INSERT INTO autos_cortesia (placas, marca, modelo, anio, color, kilometraje_actual, notas) VALUES
  ('COR-001', 'Mercedes-Benz', 'Clase C', 2023, 'Gris', 8200, 'Auto de cortesía (demo)'),
  ('COR-002', 'BMW',           'Serie 5', 2022, 'Negro', 15400, 'Auto de cortesía (demo)')
ON CONFLICT (placas) DO NOTHING;

COMMIT;
