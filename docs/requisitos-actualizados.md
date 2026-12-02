Clientes
ID	Tipo	Descripción	Actor	Prioridad	Cambio
CLI-03	F	(Modifica) Beneficios VIP: prioridad en la fila, descuento de 10% en mano de obra (automático) y servicios de auto de cortesía y recogida a domicilio (ver CLI-07 y CLI-08).	Sistema, Admin	Media	P7
CLI-07	F	(Nuevo) Módulo de préstamo de auto de cortesía: el auto se registra como activo del taller y cada préstamo guarda a quién se prestó, fecha y hora, kilometraje de salida y de regreso, y una revisión de rayones.	Admin, Recepción	Media	P7
CLI-08	F	(Nuevo) Campo de notas en la orden con la dirección y los datos de recogida a domicilio para el chofer.	Recepción	Media	P7
Vehículos
ID	Tipo	Descripción	Actor	Prioridad	Cambio
VEH-03	F	(Modifica) Guardar hasta 30 fotos por auto, de máximo 10 MB cada una, clasificadas en ingreso, proceso y entrega. Cada foto lleva fecha y hora automáticas. Las de entrega deben quedar firmadas.	Reepción, Mecánico	Alta	P6
VEH-08	NF	(Nuevo) Almacenar las fotos en un servidor de archivos aparte, no en la base de datos. Peor caso estimado: unos 300 MB por auto y hasta cerca de 2.4 GB por semana.	Sistema	Media	P6
Órdenes y Autorizaciones
ID	Tipo	Descripción	Actor	Prioridad	Cambio
AUT-01	F	(Modifica) Exigir autorización del administrador cuando el total de la orden con IVA supere $250,000 MXN. No aplica por pieza suelta.	Sistema	Alta	P2
AUT-07	F	(Nuevo) Si el total de una orden ya autorizada sube más allá de la tolerancia, congelar compras y trabajo hasta una nueva autorización del administrador.	Sistema, Admin	Alta	P2
AUT-08	F	(Nuevo) Parámetro configurable de tolerancia (5% o 10%) para exigir reautorización.	Admin	Media	P2
Pagos
ID	Tipo	Descripción	Actor	Prioridad	Cambio
PAG-03	F	(Modifica) El anticipo de 50% es obligatorio cuando el subtotal de piezas supere un umbral configurable (propuesta: $20,000 a $30,000 MXN).	Sistema	Alta	P3
PAG-06	F	(Nuevo) Parámetro configurable del umbral de “piezas caras”.	Admin	Alta	P3
PAG-07	F	(Nuevo) Cobrar siempre al cliente en pesos mexicanos.	Sistema	Alta	P5
Proveedores y compras
ID	Tipo	Descripción	Actor	Prioridad	Cambio
PRV-07	F	(Modifica) Bloquear el envío de la orden de compra sin aprobación del administrador y sin el anticipo del 50% registrado, cuando aplique.	Sistema, Admin	Alta	P3
PRV-09	F	(Nuevo) Registrar cada compra con moneda original (EUR o GBP), costo en esa moneda, tipo de cambio del día de la compra y equivalente en pesos.	Admin	Alta	P5
PRV-10	F	(Nuevo) Ocultar a mecánicos y recepción los costos de compra y los tipos de cambio.	Sistema	Alta	P5
Facturación
ID	Tipo	Descripción	Actor	Prioridad	Cambio
FAC-03	F	(Modifica) La factura incluye logotipo, datos fiscales, número de orden y desglose de piezas, mano de obra e IVA, en formato CFDI 4.0.	Sistema	Alta	P1
FAC-05	F	(Nuevo) Generar el paquete completo de datos para timbrar el CFDI 4.0: régimen fiscal, uso de CFDI, código postal y demás datos obligatorios. En esta fase, el contador o el taller lo manda a timbrar con un PAC.	Sistema	Alta	P1
FAC-06	F	(Nuevo) Integración directa con un PAC para timbrar desde el sistema.	Sistema	Baja	P1

FAC-06 queda como fase futura, a definir con el contador.

Reportes
ID	Tipo	Descripción	Actor	Prioridad	Cambio
REP-07	F	(Nuevo, inferido) Margen por orden: costo real en pesos (con tipo de cambio) contra precio cobrado.	Admin	Baja	P5
Seguridad
ID	Tipo	Descripción	Actor	Prioridad	Cambio
SEG-05	NF	(Modifica) Permisos por rol y por cliente, no solo por rol.	Sistema	Alta	P4
SEG-17	F	(Nuevo) Marcar clientes como confidenciales (ver duda 1 abajo).	Admin	Alta	P4
SEG-18	F	(Nuevo) En órdenes de clientes confidenciales, el mecánico ve solo placas y el trabajo asignado, sin nombre del dueño.	Sistema	Alta	P4
SEG-19	NF	(Nuevo) Aplicar esa restricción a nivel de base de datos (seguridad por fila), no solo en la interfaz.	Sistema	Alta	P4
SEG-20	NF	(Nuevo, inferido) Registrar quién consultó expedientes confidenciales y cuándo.	Sistema	Media	P4
Efectos sobre requisitos existentes
Primer día (P33): “facturar” ahora significa generar la factura con los datos CFDI listos para timbrar. El timbrado queda fuera, salvo que decidan integrar el PAC desde el inicio.
Búsqueda (CLI-05, VEH-06) y pantalla de órdenes (ORD-03): deben respetar SEG-18. Un mecánico no puede buscar por nombre de dueño en clientes confidenciales.
Contradicción que conviene aclarar

El cliente sugiere una tolerancia de 5% a 10%, pero su ejemplo ($300,000 a $320,000) es un aumento de 6.7%. Con 5% se congelaría, como él espera, pero con 10% no. Hay que fijar el valor con él, y con 5% o menos su ejemplo se cumple.

---

## Módulo Premium (Bloque 12) — Nuevos requisitos

### Catálogo de marcas y modelos
ID	Tipo	Descripción	Actor	Prioridad	Prefijo
CIT-01	F	Catálogo de marcas con país de origen y bandera "es lujo" para el selector al registrar vehículos.	Recepción, Admin	Alta	CIT
CIT-02	F	Catálogo de modelos por marca con tipo de carrocería y año de inicio (referencia).	Recepción, Admin	Alta	CIT
CIT-03	F	Vinculación opcional del vehículo al catálogo (modelo_id) para normalizar marca/modelo/carrocería.	Recepción	Media	CIT

### Citas (Agenda de recepción)
ID	Tipo	Descripción	Actor	Prioridad	Prefijo
CIT-04	F	Agendar cita con cliente, vehículo, fecha/hora, duración, motivo, servicio y mecánico opcional.	Recepción	Alta	CIT
CIT-05	F	Estados de cita: Agendada, Confirmada, Cumplida, No asistió, Cancelada.	Recepción, Admin	Alta	CIT
CIT-06	F	Marcar recogida a domicilio y dirección; vincular a auto de cortesía si el cliente lo requiere (CLI-07/08).	Recepción	Media	CIT
CIT-07	F	Convertir cita en orden de servicio (poblar orden_id) sin volver a capturar datos.	Recepción	Alta	CIT
CIT-08	F	Listado de próximas citas (30 días) con filtros por estado, cliente, vehículo.	Recepción, Admin	Alta	CIT

### Inspecciones (Recepción y Multipunto)
ID	Tipo	Descripción	Actor	Prioridad	Prefijo
INS-01	F	Plantilla configurable de puntos por tipo (Recepción / Multipunto) con categoría, punto y orden visual.	Admin	Alta	INS
INS-02	F	Inspección de recepción: km, nivel combustible, testigos, objetos personales, observaciones, firma cliente.	Recepción, Mecánico	Alta	INS
INS-03	F	Inspección multipunto (30+ puntos): frenos, motor, suspensión, llantas, transmisión, eléctrico, carrocería.	Mecánico	Alta	INS
INS-04	F	Resultado por punto: Bueno / Atención / Urgente / No aplica + nota libre.	Mecánico	Alta	INS
INS-05	F	Una inspección de cada tipo por orden (única).	Sistema	Alta	INS
INS-06	F	Registro de quién realizó la inspección y cuándo.	Sistema	Alta	INS

### Daños del vehículo
ID	Tipo	Descripción	Actor	Prioridad	Prefijo
DAN-01	F	Registrar daños previos (es_previo = true) al recibir el auto: zona, tipo, descripción.	Recepción	Alta	DAN
DAN-02	F	Registrar daños detectados en taller (es_previo = false) durante la reparación.	Mecánico	Media	DAN
DAN-03	F	Vincular opcionalmente una foto como evidencia del daño.	Recepción, Mecánico	Media	DAN
DAN-04	F	Historial de daños por orden para evitar reclamos posteriores.	Admin	Alta	DAN

### Fotos con metadatos extendidos (VEH-03, VEH-08)
ID	Tipo	Descripción	Actor	Prioridad	Prefijo
FOT-01	F	Origen de la foto: App / Cámara del celular / WhatsApp (enum).	Sistema	Alta	FOT
FOT-02	F	Metadatos: descripción, zona, MIME type, tamaño en bytes, SHA-256, mensaje WhatsApp ID, fecha/hora de toma.	Sistema	Alta	FOT
FOT-03	F	Límite duro de 30 fotos activas por orden (trigger en BD).	Sistema	Alta	FOT
FOT-04	F	Límite de 10 MB por archivo (check constraint en BD).	Sistema	Alta	FOT
FOT-05	F	Firma de conformidad en fotos de entrega (ya existía).	Mecánico, Cliente	Alta	FOT

### Autos de cortesía y préstamos (CLI-07)
ID	Tipo	Descripción	Actor	Prioridad	Prefijo
COR-01	F	Catálogo de autos de cortesía del taller: placas, marca, modelo, año, color, km actual, disponible.	Admin	Media	COR
COR-02	F	Préstamo a cliente VIP: fecha/hora salida, fecha regreso estimada, km salida, combustible, daños salida.	Recepción	Media	COR
COR-03	F	Recepción del auto: fecha/hora regreso, km regreso, combustible, daños regreso, quién recibe.	Recepción	Media	COR
COR-04	F	Regla: un auto no puede estar prestado a dos clientes a la vez (índice único parcial).	Sistema	Alta	COR
COR-05	F	Sincronismo automático: al prestar -> auto.disponible = false; al recibir -> true + km_actual = max(km_actual, km_regreso).	Sistema	Alta	COR
COR-06	F	Listado de préstamos activos con alerta de vencidos.	Admin	Media	COR

### Cronómetro de trabajo (tiempos_trabajo)
ID	Tipo	Descripción	Actor	Prioridad	Prefijo
TIE-01	F	Iniciar/terminar tarea por mecánico en una orden (descripción libre).	Mecánico	Media	TIE
TIE-02	F	Regla: un mecánico solo puede tener un cronómetro abierto a la vez (índice único parcial).	Sistema	Alta	TIE
TIE-03	F	Cálculo de horas reales por mecánico y mes (vista v_horas_por_mecanico_mes) para bonos (REP-03).	Admin	Media	TIE

### Notas internas de la orden
ID	Tipo	Descripción	Actor	Prioridad	Prefijo
NOT-01	F	Notas de comunicación interna vinculadas a la orden: texto, autor, visibilidad (Taller / Administración).	Mecánico, Recepción, Admin	Media	NOT
NOT-02	F	El rol Mecánico ve notas con visibilidad "Taller"; Administración ve todas.	Sistema	Media	NOT

### Recordatorios de mantenimiento
ID	Tipo	Descripción	Actor	Prioridad	Prefijo
REC-01	F	Recordatorio por vehículo: descripción, fecha objetivo y/o km objetivo, servicio asociado opcional.	Recepción, Admin	Media	REC
REC-02	F	Marcar como cumplido con fecha de cumplimiento.	Recepción, Admin	Media	REC
REC-03	F	Listado de recordatorios próximos (30 días) para panel matutino (vista v_recordatorios_proximos).	Admin	Media	REC
REC-04	F	Alerta de pólizas por vencer (30 días) en panel (vista v_polizas_por_vencer).	Admin	Media	REC

### Encuesta de satisfacción
ID	Tipo	Descripción	Actor	Prioridad	Prefijo
ENC-01	F	Encuesta 1–5 estrellas + comentario libre por orden (una por orden).	Admin	Baja	ENC
ENC-02	F	Resumen de satisfacción: promedio, total encuestas, insatisfechos (≤2) (vista v_satisfaccion_resumen).	Admin	Baja	ENC

### Vistas de apoyo al panel (solo lectura)
ID	Tipo	Descripción	Actor	Prioridad	Prefijo
VIS-01	F	v_agenda_proximos_dias: citas próximas 30 días con cliente, vehículo, estado, recogida, auto cortesía.	Admin, Recepción	Alta	VIS
VIS-02	F	v_polizas_por_vencer: pólizas que vencen en 30 días con días restantes.	Admin	Alta	VIS
VIS-03	F	v_prestamos_cortesia_activos: préstamos sin fecha_regreso con datos de auto, cliente, km salida.	Admin	Media	VIS
VIS-04	F	v_recordatorios_proximos: recordatorios no cumplidos con fecha/km objetivo en 30 días.	Admin	Media	VIS
VIS-05	F	v_horas_por_mecanico_mes: horas trabajadas por mes/mecánico con ranking (para bonos).	Admin	Media	VIS
VIS-06	F	v_satisfaccion_resumen: promedio, total, insatisfechos.	Admin	Baja	VIS