# Bloque 11 — Preparación CFDI real y operación pendiente

**Estado:** completado  
**Fecha:** 1 de diciembre de 2026

## 1. Facturación preparada para datos reales y PAC

Se mantuvo el modo DEMO separado del modo real:

- `CFDI_MODO_DEMO` controla el comportamiento.
- Emisor configurable: RFC, razón social, régimen fiscal, código postal y logotipo.
- El logotipo real solo se acepta dentro de `backend/assets`.
- El modo real rechaza RFC/códigos ficticios y configuración incompleta.
- `servicios` y `refacciones` tienen `clave_prod_serv` y `clave_unidad`; son obligatorias en modo real.
- `POST /facturas/{id}/confirmar-timbrado` registra el resultado de un PAC externo: folio, UUID, fecha, RFC PAC, certificado y sellos.
- El snapshot incorpora `TimbreFiscalDigital` y el XML lo incluye al descargarlo.
- La pantalla permite capturar la respuesta del PAC sin alterar conceptos ni totales.

**Límite explícito:** no se afirma integración directa con un PAC. Esa integración requiere elegir proveedor y conocer su API/credenciales. Actualmente se registra el resultado devuelto por un PAC externo.

Migración aplicada: `sql/17_preparar_cfdi_real.sql`.

## 2. Compras desde alertas de stock

- `POST /compras/desde-alerta` crea un borrador usando el proveedor habitual.
- Solo permite refacciones en o por debajo de su mínimo.
- Exige proveedor habitual y valida tipo de cambio cuando aplique.
- La cantidad es editable; no se inventó una regla de reposición.
- Inventario muestra **Comprar** al Administrador para las refacciones en alerta.

## 3. Edición y reasignación de órdenes

- `PUT /ordenes/{id}` actualiza falla y/o `mecanico_ids` en una sola transacción.
- El primer id queda como responsable principal.
- Las asignaciones que salen del equipo se desactivan, nunca se borran.
- Es posible dejar la orden sin mecánicos.
- No se permite editar órdenes `Entregado` o `Cancelado`.
- `GET /mecanicos` alimenta el selector.
- El detalle muestra el equipo completo y permite editarlo con casillas.

## 4. Galería fotográfica

La pestaña de fotos ya no muestra “pendiente”:

- Subida múltiple con vista previa y compresión.
- Etapas Ingreso/Proceso/Entrega, zona, origen y conformidad.
- Filtros, vista ampliada y metadatos.
- Baja lógica con motivo, sin borrar el archivo.
- Se corrigió la baja para usar `accion = 'Cancelacion'` y no escribir una columna `notas` inexistente.

## Verificación

- **87 pruebas automatizadas superadas.**
- ESLint y compilación del frontend correctos.
- OpenAPI con **85 rutas**.
- Modo real probado con emisor, logo y claves configurados.
- Registro de UUID y `TimbreFiscalDigital` probado en XML.
