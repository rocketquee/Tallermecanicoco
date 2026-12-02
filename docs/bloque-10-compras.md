# Bloque 10 — Flujo completo de compras e inventario

**Estado:** completado  
**Fecha:** 1 de diciembre de 2026

## Objetivo

Completar el flujo de abastecimiento que anteriormente terminaba en `Borrador`:

`Borrador → Aprobada → Enviada → Recibida`

Todo queda reservado al Administrador, con bloqueo de filas, bitácora y rollback ante errores.

## Reglas implementadas

### Aprobación

`POST /api/v1/compras/{compra_id}/aprobar`

- Solo permite aprobar desde `Borrador`.
- Guarda `aprobado_por` y `fecha_aprobacion`.
- Registra la decisión en bitácora.

### Envío al proveedor

`POST /api/v1/compras/{compra_id}/enviar`

- Exige estado `Aprobada`; un borrador no se puede enviar (**PRV-07**).
- Si la compra no está ligada a una orden de servicio, no exige anticipo.
- Si la orden tiene piezas por encima de `umbral_piezas_caras` (actualmente $25,000 MXN), exige anticipos vigentes por al menos el 50 % del total de piezas.
- Consulta el parámetro en cada operación y usa $25,000 como respaldo si falta o está mal capturado.
- No confía en importes enviados por el frontend.

### Recepción e inventario

`POST /api/v1/compras/{compra_id}/recibir`

- Solo permite recibir desde `Enviada`.
- Bloquea cada refacción por id antes de aumentar existencias.
- Suma las cantidades de las líneas vigentes.
- Crea un `movimientos_inventario` de tipo `Entrada` por línea.
- Marca la compra como `Recibida` y registra bitácora.
- Una segunda recepción responde `409` y no vuelve a sumar inventario.

## Frontend

La tabla de órdenes de compra ahora muestra la acción correspondiente:

- `Borrador`: **Aprobar**.
- `Aprobada`: **Enviar**.
- `Enviada`: **Recibir**.
- `Recibida`: **Inventario actualizado**.

Incluye indicador de procesamiento y mensajes de éxito/error.

## Verificación

- **77 pruebas automatizadas superadas.**
- ESLint y compilación del frontend correctos.
- OpenAPI con **82 rutas**.
- Integración `backend/scripts/demo_bloque10.py` en Aiven:
  - compra ligada a una orden con $30,000 en piezas;
  - envío rechazado sin anticipo;
  - anticipo de $15,000 y envío autorizado;
  - recepción con inventario final de 14 unidades;
  - segunda recepción bloqueada sin duplicar existencias;
  - `ROLLBACK` exterior y conteos idénticos antes/después.

## Pendiente relacionado

El atajo para generar un borrador automáticamente desde una alerta de stock bajo (**PRV-06/PEN-14**) sigue siendo una mejora separada; no forma parte de este flujo manual de recepción.
