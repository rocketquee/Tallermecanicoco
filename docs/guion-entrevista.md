# Guion de Entrevista — Apex Elite Motorsport

## Credenciales de prueba

Todos los usuarios de prueba usan contraseñas genéricas:

| Correo | Nombre | Rol | Qué puede hacer |
|---|---|---|---|
| `gabriel@pizarrogarage.mx` | Gabriel Pizarro | Administrador | Ve todo: clientes, órdenes, finanzas, usuarios, inventario, autorizaciones, proveedores. |
| `ana.torres@pizarrogarage.mx` | Ana Torres | Recepción | Registra clientes, vehículos e órdenes; no ve precios ni finanzas. |
| `luis.ramirez@pizarrogarage.mx` | Luis Ramírez | Mecánico | Solo ve sus órdenes, registra avances; no ve precios ni clientes confidenciales. |

> **IMPORTANTE**: En producción **DEBES cambiar todas las contraseñas** antes de exponer el sistema.
> Usa el script `backend/scripts/cambiar_passwords.py` o restablece desde **Configuración → Usuarios** (solo Administrador).

---

## 1. Introducción y Arquitectura — Persona 1

**Resumen del proyecto**

Apex Elite Motorsport es un sistema de gestión para un taller de autos de lujo. Resuelve el problema de operar con libretas y Excel, que provoca errores, falta de trazabilidad y riesgo en la discreción de clientes que son figuras públicas. El sistema concentra clientes VIP, vehículos de alto valor, órdenes de servicio con cuatro etapas, inventario, proveedores internacionales, pagos parciales, facturación CFDI 4.0 y autorizaciones por monto, todo con acceso controlado por roles.

**Stack tecnológico**

- **Frontend:** React + TypeScript con Vite y Tailwind CSS. Se despliega en **Vercel**.
- **Backend:** Python + FastAPI con SQLAlchemy y Pydantic. Se despliega en **Render**.
- **Base de datos:** PostgreSQL 16 en **Aiven** (plan gratuito).

**Cómo se comunican las partes**

El navegador del usuario accede al frontend alojado en Vercel. Cuando el usuario inicia sesión o consulta información, el frontend envía peticiones HTTP al backend desplegado en Render. Render consulta y escribe en la base de datos PostgreSQL alojada en Aiven. El flujo es:

```
Usuario → Vercel (Frontend React) → Render (Backend FastAPI) → Aiven (PostgreSQL)
```

Todas las comunicaciones van cifradas en tránsito (HTTPS) y la base de datos está cifrada en reposo.

**Indicaciones para la Persona 1**

> Tú abrirás la presentación, mostrarás la arquitectura y explicarás esto:
>
> - Qué es Apex Elite Motorsport y qué problema resuelve (reemplazar libretas y Excel con un sistema seguro y trazable).
> - El stack: React en el frontend, Python/FastAPI en el backend y PostgreSQL en Aiven.
> - Cómo se comunican: Vercel → Render → Aiven, siempre por HTTPS.
> - Los tres roles del sistema y por qué la seguridad por rol es crítica para clientes figuras públicas.

---

## 2. La Base de Datos e Ingeniería Inversa — Persona 2

**Las 21 tablas y sus relaciones**

La base de datos se llama `autopulse_elite` y está construida con PostgreSQL 16. Contiene 21 tablas organizadas en terceras forma normal (3FN), lo que evita redundancia de datos y garantiza integridad.

Las relaciones principales son de **1 a N** (uno a muchos). Por ejemplo:

- Un cliente posee muchos vehículos (`clientes` → `vehiculos`).
- Un vehículo tiene muchas órdenes de servicio (`vehiculos` → `ordenes_servicio`).
- Una orden detalla muchas refacciones y servicios (`ordenes_servicio` → `detalle_orden`).
- Una orden genera muchos pagos y una factura (`ordenes_servicio` → `pagos`, `facturas`).

Todas las llaves foráneas usan `ON DELETE RESTRICT`, por lo que nada se borra físicamente; se aplica borrado lógico con el campo `activo`.

**Ingeniería inversa hacia SQLAlchemy**

No se diseñaron las tablas desde cero en Python. Se usó **ingeniería inversa**: las 21 tablas ya creadas en PostgreSQL se mapearon automáticamente a modelos de SQLAlchemy 2.x en el backend. Así, cada tabla tiene su clase Python correspondiente, con los mismos nombres en español y `snake_case` (por ejemplo, `clientes`, `ordenes_servicio`, `detalle_orden`).

**Procedimientos y funciones almacenadas**

- `sp_calcular_total_orden`: procedimiento almacenado que calcula el total de una orden desglosando piezas, mano de obra, descuento VIP (10 % solo en mano de obra) e IVA (16 %). El backend lo llama siempre que se modifica una orden, para que el total sea consistente y no dependa del frontend.
- `fn_valor_en_custodia`: función que devuelve el valor aproximado de todos los vehículos que están dentro del taller en ese momento, útil para reportes a la aseguradora.

**Indicaciones para la Persona 2**

> Tú mostrarás el diagrama E-R y las capturas de la base de datos:
>
> - El diagrama entidad-relación en 3FN con las 21 tablas y sus relaciones 1 a N.
> - Las capturas de pantalla de pgAdmin o DBeaver mostrando las tablas creadas.
> - El procedimiento `sp_calcular_total_orden` y la función `fn_valor_en_custodia`, explicando qué hacen y por qué están en la base de datos y no solo en el código.
> - Cómo se usó ingeniería inversa para llevar esas tablas a modelos de SQLAlchemy en Python.

---

## 3. El Flujo de Usuario y los Roles — Persona 3

**Tres roles y sus permisos**

| Rol | Usuario de prueba | Qué puede ver y hacer |
|---|---|---|
| Administrador | Gabriel | Todo: clientes, órdenes, finanzas, usuarios, inventario, autorizaciones, proveedores. |
| Recepción | Ana | Registra clientes, vehículos e órdenes; no ve precios ni finanzas. |
| Mecánico | Luis | Solo ve sus órdenes asignadas, registra avances; no ve precios ni clientes confidenciales. |

**Cómo se aplica la seguridad**

- El mecánico ve las placas y el trabajo de la orden, pero los precios de cobro y los nombres de clientes confidenciales aparecen enmascarados.
- Recepción no accede a módulos financieros ni a la configuración de usuarios.
- Solo el administrador puede autorizar órdenes de más de $250,000 MXN, crear usuarios y ver reportes de facturación.
- Todas las acciones quedan registradas en una bitácora inmutable (`bitacora` e `historial_etapas`) protegida con triggers que impiden borrar o modificar entradas.

**Indicaciones para la Persona 3**

> Tú harás la demostración en vivo. Entrarás con Ana y Luis para mostrar cómo cambia la pantalla y las restricciones de seguridad:
>
> - Inicia sesión como **Ana** y muestra que puede registrar clientes, vehículos y órdenes, pero no ve precios ni finanzas.
> - Cierra sesión e inicia como **Luis** y muestra que solo ve sus órdenes, puede registrar avances, pero los precios y clientes confidenciales aparecen enmascarados.
> - Inicia sesión como **Gabriel** y muestra que ve todo, incluyendo importes y la configuración del sistema.
> - Resalta que los datos de clientes figuras públicas están protegidos y que cada acción queda en la bitácora de auditoría.

---

## 4. Demostración Final y Cierre — Persona 4

**Recorrido por las pantallas principales**

1. **Dashboard:** panel matutino con autos por etapa, órdenes listas para entrega, valor en custodia (solo admin) y refacciones por reponer.
2. **Órdenes:** tablero de bahías donde se ven todos los autos en el taller y su etapa actual (recibido, diagnóstico, reparación, listo).
3. **Inventario:** catálogo de refacciones con existencias, alerta de stock bajo y surtido automático al asignar piezas a una orden.
4. **Pagos:** cálculo de totales con desglose de piezas, mano de obra, descuento VIP e IVA; registro de anticipos y pagos parciales.

**Flujo real de un auto**

1. Llega el auto al taller.
2. Recepción registra al cliente y el vehículo (placas, VIN, marca, modelo, año, valor aproximado).
3. Se abre la orden en etapa "recibido" con la falla reportada.
4. El mecánico avanza la orden a "diagnóstico", registra diagnóstico y mano de obra.
5. Se avanzan las etapas a "reparación" y luego a "listo", consumiendo refacciones del inventario.
6. El sistema calcula el total con IVA y descuentos.
7. Se registran pagos y, al cierre, se genera la factura con un solo botón.

**Indicaciones para la Persona 4**

> Tú harás la demostración del flujo completo, mostrarás el sistema en la nube (link de Vercel) y cerrarás la presentación:
>
> - Recorre las pantallas: Dashboard, Órdenes, Inventario y Pagos.
> - Muestra el flujo completo: desde que llega el auto hasta que se factura.
> - Accede al sistema publicado en Vercel para demostrar que funciona en la nube, no solo en localhost.
> - Cierra agradeciendo y ofreciendo responder preguntas del entrevistador.

---

## Preguntas frecuentes

**¿Por qué PostgreSQL y no MySQL?**  
Por sus tipos estrictos, `ENUM` nativo, mayor seguridad y un ecosistema administrado sólido como Aiven. Para el volumen del taller (5 usuarios, unos 8 autos por semana) cualquiera funciona, pero PostgreSQL es más mantenible.

**¿Por qué sitio web y no app de escritorio?**  
Porque el administrador consulta desde su celular, el mecánico usa una tablet y recepción usa computadora. Con un solo código React y PWA, no hace falta instalar nada en cada dispositivo.

**¿Por qué Python/FastAPI?**  
Python es rápido para prototipar lógica de negocio compleja (IVA, autorizaciones, márgenes con tipo de cambio). FastAPI genera documentación OpenAPI automática, lo que facilita la integración con React.

**¿Cómo se protegen los datos de clientes figuras públicas?**  
Con roles estrictos: el mecánico no ve precios ni nombres confidenciales, recepción no ve finanzas, y toda consulta queda registrada en la bitácora inmutable. Además, los datos viajan cifrados por HTTPS y la base de datos está cifrada en reposo.

**¿Qué hace la ingeniería inversa en este proyecto?**  
Mapea las 21 tablas ya creadas en PostgreSQL a modelos de SQLAlchemy en Python, evitando volver a diseñar el esquema desde cero y garantizando que la base de datos y el backend estén sincronizados.

**¿Cómo se calcula el total de una orden?**  
El backend llama al procedimiento `sp_calcular_total_orden`, que desglosa piezas, mano de obra con descuento VIP (10 %) e IVA (16 %). El resultado es consistente porque el cálculo vive en la base de datos, no solo en el frontend.

**¿Qué pasa si se intenta borrar un cliente con órdenes activas?**  
No se puede. Las llaves foráneas usan `ON DELETE RESTRICT` y el borrado es lógico (`activo = false`), así que nada se elimina físicamente y se conserva la trazabilidad.
