# Diagrama Entidad-Relación — Apex Elite Motorsport

Base de datos: `autopulse_elite` · PostgreSQL 16 · UTF-8

34 tablas (21 núcleo + 13 premium). Cada tabla incluye `created_at`, `updated_at` y `activo` (borrado lógico), salvo los
logs inmutables `bitacora` e `historial_etapas`, que solo llevan `created_at` por diseño.

```mermaid
erDiagram
    %% Núcleo
    clientes ||--o{ vehiculos : "posee"
    clientes ||--o{ ordenes_servicio : "solicita"
    vehiculos ||--o{ polizas_seguro : "tiene"
    vehiculos ||--o{ ordenes_servicio : "ingresa_en"
    mecanicos |o--o{ ordenes_servicio : "responsable_principal"
    mecanicos ||--o{ orden_mecanicos : "participa"
    mecanicos |o--o{ usuarios : "usuario_de"
    proveedores |o--o{ refacciones : "surte"
    proveedores ||--o{ compras : "recibe_pedido"
    compras ||--o{ detalle_compra : "contiene"
    refacciones ||--o{ detalle_compra : "se_pide"
    refacciones ||--o{ movimientos_inventario : "mueve"
    refacciones |o--o{ detalle_orden : "se_usa"
    servicios |o--o{ detalle_orden : "se_cobra"
    ordenes_servicio ||--o{ detalle_orden : "detalla"
    ordenes_servicio ||--o{ fotos_vehiculo : "documenta"
    ordenes_servicio ||--o{ pagos : "cobra"
    ordenes_servicio ||--o{ facturas : "factura"
    ordenes_servicio ||--o{ autorizaciones : "requiere"
    ordenes_servicio ||--o{ orden_mecanicos : "asigna"
    ordenes_servicio ||--o{ historial_etapas : "cambia_etapa"
    ordenes_servicio |o--o{ compras : "origina"
    usuarios ||--o{ bitacora : "audita"
    usuarios ||--o{ historial_etapas : "provoca"

    %% Premium (Bloque 12)
    catalogo_marcas ||--o{ catalogo_modelos : "tiene"
    catalogo_modelos |o--o{ vehiculos : "referencia"
    clientes ||--o{ citas : "agenda"
    vehiculos ||--o{ citas : "cita_para"
    servicios |o--o{ citas : "servicio"
    mecanicos |o--o{ citas : "asignado_a"
    usuarios |o--o{ citas : "crea"
    ordenes_servicio |o--o{ citas : "origina"
    ordenes_servicio ||--o{ inspecciones : "inspecciona"
    usuarios |o--o{ inspecciones : "realiza"
    inspecciones ||--o{ inspeccion_puntos : "puntos"
    plantilla_inspeccion ||--o{ inspeccion_puntos : "define"
    ordenes_servicio ||--o{ danos_vehiculo : "documenta"
    fotos_vehiculo |o--o{ danos_vehiculo : "evidencia"
    usuarios |o--o{ danos_vehiculo : "registra"
    autos_cortesia ||--o{ prestamos_cortesia : "presta"
    clientes ||--o{ prestamos_cortesia : "recibe"
    ordenes_servicio |o--o{ prestamos_cortesia : "relaciona"
    usuarios |o--o{ prestamos_cortesia : "entrega_recibe"
    ordenes_servicio ||--o{ tiempos_trabajo : "cronometra"
    mecanicos ||--o{ tiempos_trabajo : "trabaja"
    ordenes_servicio ||--o{ notas_orden : "anota"
    usuarios ||--o{ notas_orden : "escribe"
    vehiculos ||--o{ recordatorios_mantenimiento : "programa"
    servicios |o--o{ recordatorios_mantenimiento : "servicio"
    ordenes_servicio ||--o| encuestas_satisfaccion : "evalúa"

    clientes {
        int id PK
        varchar nombre
        varchar telefono1
        varchar telefono2
        varchar correo
        varchar direccion
        varchar nombre_asistente
        enum categoria
        decimal descuento_mano_obra
        boolean permite_pagos_parciales
        boolean confidencial
        text notas
        varchar rfc
        varchar razon_social
        varchar regimen_fiscal
        varchar codigo_postal
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    proveedores {
        int id PK
        varchar nombre
        varchar pais
        varchar contacto
        varchar telefono
        varchar correo
        int tiempo_entrega_dias
        enum moneda
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    mecanicos {
        int id PK
        varchar nombre
        varchar telefono
        varchar correo
        varchar especialidad
        text notas
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    servicios {
        int id PK
        varchar nombre
        text descripcion
        decimal precio_mano_obra
        decimal duracion_estimada_horas
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    vehiculos {
        int id PK
        int cliente_id FK
        int modelo_id FK
        varchar placas
        varchar vin
        varchar marca
        varchar modelo
        varchar version
        int anio
        varchar color
        int kilometraje_entrada
        decimal valor_aproximado
        enum tipo_carroceria
        enum combustible
        enum transmision
        enum traccion
        varchar motor
        smallint cilindros
        int potencia_hp
        varchar numero_motor
        varchar color_interior
        smallint numero_puertas
        int ultimo_servicio_km
        text notas_tecnicas
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    polizas_seguro {
        int id PK
        int vehiculo_id FK
        varchar aseguradora
        varchar numero_poliza
        date vigencia_inicio
        date vigencia_fin
        text cobertura
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    refacciones {
        int id PK
        varchar nombre
        varchar marca
        boolean es_especial
        int stock_actual
        int stock_minimo
        decimal precio_costo
        decimal precio_venta
        int proveedor_id FK
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    compras {
        int id PK
        int proveedor_id FK
        int orden_id FK
        timestamp fecha_pedido
        date fecha_estimada_llegada
        enum estado
        enum moneda_original
        decimal tipo_cambio
        decimal total_moneda_original
        decimal total_mxn
        varchar solicitado_por
        varchar aprobado_por
        timestamp fecha_aprobacion
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    detalle_compra {
        int id PK
        int compra_id FK
        int refaccion_id FK
        int cantidad
        decimal precio_unitario_moneda
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    movimientos_inventario {
        int id PK
        int refaccion_id FK
        enum tipo
        int cantidad
        varchar motivo
        varchar usuario
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    ordenes_servicio {
        int id PK
        int cliente_id FK
        int vehiculo_id FK
        int mecanico_id FK
        enum estado
        text falla_reportada
        text diagnostico
        decimal total_piezas
        decimal total_mano_obra
        decimal subtotal
        decimal iva
        decimal total
        boolean requiere_autorizacion
        text motivo_cancelacion
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    detalle_orden {
        int id PK
        int orden_id FK
        int servicio_id FK
        int refaccion_id FK
        int cantidad
        decimal precio_unitario
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    fotos_vehiculo {
        int id PK
        int orden_id FK
        varchar url_foto
        enum etapa
        boolean firma_conformidad
        varchar descripcion
        varchar zona
        enum origen
        int subida_por FK
        varchar mime_type
        int tamano_bytes
        char sha256
        varchar whatsapp_message_id
        timestamp tomada_en
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    pagos {
        int id PK
        int orden_id FK
        enum tipo
        decimal monto
        enum metodo_pago
        varchar referencia
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    facturas {
        int id PK
        int orden_id FK
        varchar numero_factura
        decimal subtotal
        decimal iva
        decimal total
        enum estado
        varchar uuid_cfdi
        varchar uso_cfdi
        varchar forma_pago
        varchar metodo_pago
        text motivo_cancelacion
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    autorizaciones {
        int id PK
        int orden_id FK
        enum tipo
        decimal monto_orden
        boolean aprobado
        varchar aprobado_por
        timestamp fecha_aprobacion
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    usuarios {
        int id PK
        varchar nombre
        varchar correo
        varchar password_hash
        enum rol
        int mecanico_id FK
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    bitacora {
        int id PK
        int usuario_id FK
        varchar tabla_afectada
        int registro_id
        enum accion
        text detalle
        timestamp created_at
    }

    orden_mecanicos {
        int id PK
        int orden_id FK
        int mecanico_id FK
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    historial_etapas {
        int id PK
        int orden_id FK
        enum etapa_anterior
        enum etapa_nueva
        int usuario_id FK
        timestamp created_at
    }

    parametros {
        int id PK
        varchar clave
        varchar valor
        text descripcion
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    %% === BLOQUE 12: MÓDULO PREMIUM ===

    catalogo_marcas {
        int id PK
        varchar nombre
        varchar pais_origen
        boolean es_lujo
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    catalogo_modelos {
        int id PK
        int marca_id FK
        varchar nombre
        enum tipo_carroceria
        int anio_inicio
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    citas {
        int id PK
        int cliente_id FK
        int vehiculo_id FK
        timestamp fecha_hora
        int duracion_min
        varchar motivo
        int servicio_id FK
        int mecanico_id FK
        enum estado
        boolean recogida_domicilio
        varchar direccion_recogida
        boolean requiere_auto_cortesia
        text notas
        int creada_por FK
        int orden_id FK
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    plantilla_inspeccion {
        int id PK
        enum tipo
        varchar categoria
        varchar punto
        int orden_visual
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    inspecciones {
        int id PK
        int orden_id FK
        enum tipo
        int kilometraje
        int nivel_combustible
        text testigos_tablero
        text objetos_personales
        text observaciones
        boolean firma_cliente
        int realizada_por FK
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    inspeccion_puntos {
        int id PK
        int inspeccion_id FK
        varchar categoria
        varchar punto
        enum estado
        varchar nota
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    danos_vehiculo {
        int id PK
        int orden_id FK
        varchar zona
        varchar tipo
        varchar descripcion
        boolean es_previo
        int foto_id FK
        int registrado_por FK
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    autos_cortesia {
        int id PK
        varchar placas
        varchar marca
        varchar modelo
        int anio
        varchar color
        int kilometraje_actual
        boolean disponible
        text notas
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    prestamos_cortesia {
        int id PK
        int auto_cortesia_id FK
        int cliente_id FK
        int orden_id FK
        timestamp fecha_salida
        timestamp fecha_regreso_estimada
        timestamp fecha_regreso
        int km_salida
        int km_regreso
        int nivel_combustible_salida
        text danos_salida
        text danos_regreso
        int entregado_por FK
        int recibido_por FK
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    tiempos_trabajo {
        int id PK
        int orden_id FK
        int mecanico_id FK
        varchar tarea
        timestamp inicio
        timestamp fin
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    notas_orden {
        int id PK
        int orden_id FK
        int usuario_id FK
        enum visibilidad
        text texto
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    recordatorios_mantenimiento {
        int id PK
        int vehiculo_id FK
        int servicio_id FK
        varchar descripcion
        date fecha_objetivo
        int km_objetivo
        boolean cumplido
        timestamp fecha_cumplido
        timestamp created_at
        timestamp updated_at
        boolean activo
    }

    encuestas_satisfaccion {
        int id PK
        int orden_id FK
        smallint calificacion
        text comentario
        timestamp created_at
        timestamp updated_at
        boolean activo
    }
```

## Notas de diseño

### Cardinalidades

- `|o--o{` indica FK **opcional**: `mecanicos → ordenes_servicio.mecanico_id`,
  `mecanicos → usuarios.mecanico_id`, `proveedores → refacciones.proveedor_id`,
  `ordenes_servicio → compras.orden_id`, `servicios → detalle_orden.servicio_id` y
  `refacciones → detalle_orden.refaccion_id`.
- `||--o{` indica FK **obligatoria**.
- `||--o|` indica 1:1 (opcional en un lado): `ordenes_servicio → encuestas_satisfaccion`.
- Todas las FK usan `ON DELETE RESTRICT` y `ON UPDATE CASCADE`. Nada se borra
  físicamente: el borrado es lógico con `activo = 0` (SEG-07).
- Las tablas `bitacora` e `historial_etapas` son inmutables (solo `created_at`,
  triggers bloquean `UPDATE`/`DELETE`).

### Reglas garantizadas en la base de datos

| Regla | Implementación |
|---|---|
| Detalle de orden: servicio **o** refacción, nunca ambos ni ninguno | Triggers `trg_detalle_orden_bi` / `trg_detalle_orden_bu` (regla validada en la base con mensaje de negocio) |
| Bitácora inmutable (SEG-06) | Triggers `trg_bitacora_bu` / `trg_bitacora_bd` bloquean `UPDATE` y `DELETE` |
| Historial de etapas inmutable (ORD-06) | Triggers `trg_historial_etapas_bu` / `trg_historial_etapas_bd` |
| Un mecánico no se asigna dos veces a la misma orden | `UNIQUE (orden_id, mecanico_id)` en `orden_mecanicos` |
| Un usuario por correo | `UNIQUE (correo)` en `usuarios` |
| Factura sin folio duplicado ni UUID repetido | `UNIQUE (numero_factura)` y `UNIQUE (uuid_cfdi)`; ambos admiten múltiples `NULL` |
| Máx. 30 fotos activas por orden | Trigger `trg_fotos_limite` (Bloque 12) |
| Un auto de cortesía no se presta dos veces | Índice único parcial `uq_prestamo_abierto` en `prestamos_cortesia` |
| Un cronómetro abierto por mecánico | Índice único parcial `uq_tiempo_abierto` en `tiempos_trabajo` |
| Una encuesta por orden | `UNIQUE (orden_id)` en `encuestas_satisfaccion` |
| Una inspección de cada tipo por orden | `UNIQUE (orden_id, tipo)` en `inspecciones` |

### Decisión sobre `ordenes_servicio.mecanico_id`

`ordenes_servicio.mecanico_id` identifica al **mecánico principal o responsable** de la orden.
La tabla `orden_mecanicos` guarda a **todos** los mecánicos que participan (ORD-09). El campo
es una referencia directa para consultas rápidas y para la pantalla de órdenes (ORD-03); la
tabla puente es la fuente completa de asignaciones.

### Trazabilidad

- `bitacora` registra altas, cambios, cancelaciones, autorizaciones y consultas a expedientes
  confidenciales (SEG-06, SEG-20), siempre con `usuario_id`, tabla y registro afectado.
- `movimientos_inventario` es el libro de entradas, salidas y ajustes de refacciones (INV-02, INV-05).
- `historial_etapas` permite calcular los días transcurridos en la etapa actual (ORD-06) y
  auditar retrocesos, que solo el administrador puede hacer (ORD-05).

### Parámetros configurables

`parametros` guarda valores de negocio sin recompilar:

| clave | valor | requisito |
|---|---|---|
| `tolerancia_reautorizacion` | `5` | AUT-08 (porcentaje antes de pedir reautorización) |
| `umbral_piezas_caras` | `25000` | PAG-06 (MXN para exigir 50% de anticipo) |

### Bloque 12: Módulo Premium (nuevas tablas)

| Tabla | Propósito | Requisitos |
|---|---|---|
| `catalogo_marcas` / `catalogo_modelos` | Selectores tipados al registrar vehículos | VEH-01, VEH-02 |
| `citas` | Agenda de recepción con recogida y auto de cortesía | CLI-07, CLI-08 |
| `plantilla_inspeccion` / `inspecciones` / `inspeccion_puntos` | Inspección de recepción y multipunto configurable | VEH-03, ORD-08 |
| `danos_vehiculo` | Daños previos y detectados (evita reclamos) | VEH-03 |
| `fotos_vehiculo` (columnas nuevas) | Metadatos: origen App/Cámara/WhatsApp, SHA-256, límite 30/orden | VEH-03, VEH-08 |
| `autos_cortesia` / `prestamos_cortesia` | Flota y préstamos con km, combustible, daños | CLI-07 |
| `tiempos_trabajo` | Cronómetro por mecánico/orden (carga y bonos) | REP-03 |
| `notas_orden` | Comunicación interna con visibilidad Taller/Admin | ORD-08 |
| `recordatorios_mantenimiento` | Próximos servicios por fecha/km | VEH-05 |
| `encuestas_satisfaccion` | 1–5 estrellas + comentario por orden | REP-06 (inferido) |