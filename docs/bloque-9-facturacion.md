# Bloque 9 — Cierre de órdenes y facturación CFDI 4.0 DEMO

**Estado:** completado en modo desarrollo  
**Inicio:** 1 de diciembre de 2026

## Alcance

1. Cancelación de órdenes con motivo, usuario e historial (**ORD-11**).
2. Cierre de orden y validación de saldo (**FAC-01, FAC-02, AUT-04**).
3. Paquete de datos CFDI 4.0 ficticio para desarrollo (**FAC-03, FAC-05**).
4. Cancelación de facturas sin editarlas ni borrarlas (**FAC-04**).
5. Pantalla de facturación y pruebas unitarias/HTTP/transaccionales.

> **Importante:** el usuario confirmó que no dispone de datos fiscales reales. Por eso el emisor, certificado, sello y documentos son ficticios y están marcados como DEMO. No tienen validez fiscal. La integración con un PAC (**FAC-06**) queda fuera de esta fase.

## 1. Cancelación de órdenes

- `POST /api/v1/ordenes/{orden_id}/cancelar`, exclusivo del Administrador.
- Motivo obligatorio, normalizado y limitado a 2,000 caracteres.
- La orden pasa a `Cancelado`, pero conserva `activo = TRUE` y todo su historial.
- Registra `historial_etapas` y `bitacora` con etapa anterior, motivo y usuario.
- Bloquea la fila durante la operación y hace `rollback` ante errores.
- No permite cancelar una orden ya `Entregado` o `Cancelado`.
- El detalle muestra el motivo y el modal administrativo en el frontend.

## 2. Cierre y saldo

`POST /api/v1/facturas/orden/{orden_id}` genera el comprobante y entrega la orden en una sola transacción:

- Exige estado `Listo`, importe mayor que cero y datos fiscales del receptor.
- Consulta el saldo real; nunca confía en un saldo enviado por el navegador.
- Rechaza el cierre con saldo si no existe una autorización vigente de tipo `Saldo_Pendiente`.
- Cambia la orden a `Entregado` y registra historial y bitácora.
- Impide duplicar una factura vigente para la misma orden.

`POST /api/v1/facturas/orden/{orden_id}/autorizar-saldo` permite al Administrador autorizar una entrega con saldo con motivo, usuario, fecha y bitácora. No altera el bloqueo económico por monto alto.

## 3. Paquete CFDI 4.0 DEMO

La migración `sql/16_facturacion_cfdi_demo.sql` agrega:

- `facturas.datos_cfdi JSONB`: snapshot inmutable de emisor, receptor, conceptos e impuestos.
- `cancelada_por` y `fecha_cancelacion`: trazabilidad de la cancelación.

El paquete incluye:

- Estructura CFDI 4.0, serie/folio DEMO, moneda MXN y tipo de comprobante.
- Receptor con RFC, razón social, régimen fiscal, código postal y uso CFDI.
- Conceptos, descuentos VIP, bases, IVA y totales.
- Forma y método de pago capturados por factura.
- XML descargable y documento HTML imprimible con logotipo tipográfico.
- Advertencias visibles de que no es un CFDI válido ni tiene timbre.

## 4. Cancelación de facturas

`POST /api/v1/facturas/{factura_id}/cancelar`:

- Exige motivo.
- Guarda usuario y fecha.
- Conserva `activo = TRUE` y el snapshot; no borra ni edita el contenido original.
- Registra la cancelación en bitácora.
- No reabre la orden, que continúa como entregada.

## 5. Frontend

La ruta `/facturacion` sustituyó “Próximamente” por una pantalla funcional:

- Selección de órdenes en `Listo` y visualización de saldo.
- Captura de uso CFDI, forma y método de pago.
- Autorización explícita de entrega con saldo.
- Confirmación obligatoria de que el documento es ficticio.
- Historial de comprobantes, descarga XML/HTML y cancelación con motivo.
- Banner permanente que advierte el modo DEMO.

## Verificación

- **70 pruebas automatizadas superadas.**
- ESLint sin errores ni advertencias.
- Compilación de producción del frontend correcta.
- OpenAPI con **79 rutas**.
- Integración `backend/scripts/demo_bloque9.py` en Aiven:
  - orden con total de $232,000 MXN;
  - anticipo de $50,000 y autorización del saldo restante;
  - factura DEMO, entrega, XML/HTML y cancelación;
  - segunda orden cancelada con motivo;
  - conteos idénticos antes/después y `ROLLBACK` sin residuos.

## Criterio de cierre

- [x] Cancelar órdenes con motivo y trazabilidad.
- [x] Cerrar una orden liquidada o autorizada con saldo.
- [x] Generar el paquete CFDI 4.0 DEMO y su documento imprimible.
- [x] Consultar y cancelar facturas sin borrarlas.
- [x] Sustituir la pantalla “Próximamente” por la pantalla funcional.
- [x] Validar los flujos con pruebas y una integración sin residuos.

Antes de usar facturación real se deben sustituir el emisor DEMO y las claves genéricas, revisar el paquete con el contador y configurar un PAC.
