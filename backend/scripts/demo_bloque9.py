r"""Integración del Bloque 9: cancelación y facturación DEMO con ROLLBACK.

Desde ``backend``::

    .\.venv\Scripts\python.exe scripts\demo_bloque9.py
"""

import sys
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.database import SessionLocal, engine
from app.models import (
    Autorizacion,
    Bitacora,
    Cliente,
    DetalleOrden,
    Factura,
    HistorialEtapa,
    Mecanico,
    MovimientoInventario,
    OrdenServicio,
    Pago,
    Refaccion,
    Servicio,
    Usuario,
    Vehiculo,
)
from app.routers.facturacion import (
    autorizar_entrega_con_saldo,
    cancelar_factura,
    descargar_xml,
    documento_factura,
    facturar_y_entregar,
)
from app.routers.ordenes import cancelar_orden, crear_orden, registrar_avance
from app.routers.pagos import registrar_pago
from app.schemas.facturacion import (
    AutorizacionSaldoIn,
    CancelacionFacturaIn,
    FacturaCreateIn,
)
from app.schemas.ordenes import AvanceMecanicoIn, CancelacionOrdenIn, OrdenCreate
from app.schemas.pagos import PagoCreateIn

MODELOS_CONTEO = (
    Cliente,
    Vehiculo,
    Mecanico,
    Usuario,
    Servicio,
    Refaccion,
    OrdenServicio,
    DetalleOrden,
    MovimientoInventario,
    HistorialEtapa,
    Bitacora,
    Pago,
    Autorizacion,
    Factura,
)


def conteos(db: Session) -> dict[str, int]:
    return {
        modelo.__tablename__: db.scalar(select(func.count()).select_from(modelo))
        for modelo in MODELOS_CONTEO
    }


with SessionLocal() as db:
    antes = conteos(db)

with engine.connect() as conexion:
    conexion.begin()
    try:
        with Session(
            bind=conexion,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        ) as db:
            sufijo = uuid4().hex[:10]
            cliente = Cliente(
                nombre=f"Cliente B9 {sufijo}",
                categoria="Regular",
                rfc="XAXX010101000",
                razon_social="Cliente B9 DEMO",
                regimen_fiscal="616",
                codigo_postal="00000",
            )
            mecanico = Mecanico(nombre=f"Mecánico B9 {sufijo}")
            admin = Usuario(
                nombre=f"Admin B9 {sufijo}",
                correo=f"b9-{sufijo}@example.com",
                password_hash="hash_temporal_de_integracion",
                rol="Administrador",
            )
            servicio = Servicio(
                nombre=f"Servicio B9 {sufijo}",
                precio_mano_obra=Decimal("100000.00"),
            )
            refaccion = Refaccion(
                nombre=f"Refacción B9 {sufijo}",
                stock_actual=5,
                stock_minimo=1,
                precio_costo=Decimal("40000.00"),
                precio_venta=Decimal("100000.00"),
            )
            db.add_all([cliente, mecanico, admin, servicio, refaccion])
            db.flush()
            vehiculo = Vehiculo(
                cliente=cliente,
                placas=f"B9-{sufijo}",
                marca="Marca DEMO",
                modelo="Modelo B9",
                anio=2026,
            )
            db.add(vehiculo)
            db.flush()

            orden = crear_orden(
                OrdenCreate(
                    cliente_id=cliente.id,
                    vehiculo_id=vehiculo.id,
                    mecanico_id=mecanico.id,
                    falla_reportada="Integración facturación DEMO",
                ),
                Response(),
                admin,
                db,
            )
            detalle = registrar_avance(
                orden.id,
                AvanceMecanicoIn(
                    diagnostico="Trabajo terminado para facturar",
                    etapa_nueva="Listo",
                    refacciones=[{"refaccion_id": refaccion.id, "cantidad": 1}],
                    servicios=[{"servicio_id": servicio.id, "cantidad": 1}],
                ),
                admin,
                db,
            )
            assert detalle.total == Decimal("232000.00")

            registrar_pago(
                PagoCreateIn(
                    orden_id=orden.id,
                    tipo="Anticipo",
                    monto=Decimal("50000.00"),
                    metodo_pago="Transferencia",
                ),
                Response(),
                admin,
                db,
            )
            datos_factura = FacturaCreateIn(
                uso_cfdi="G03",
                forma_pago="03",
                metodo_pago="PUE",
                acepta_demo=True,
            )
            try:
                facturar_y_entregar(orden.id, datos_factura, admin, db)
                raise AssertionError("Se permitió facturar con saldo sin autorización")
            except HTTPException as error:
                assert error.status_code == 409
                assert "saldo pendiente" in error.detail

            autorizar_entrega_con_saldo(
                orden.id,
                AutorizacionSaldoIn(motivo="Autorización DEMO de integración"),
                admin,
                db,
            )
            factura = facturar_y_entregar(orden.id, datos_factura, admin, db)
            assert factura.estado == "Borrador"
            assert factura.numero_factura.startswith("DEMO-BORRADOR-")
            assert factura.datos_cfdi["OrdenId"] == orden.id
            assert db.get(OrdenServicio, orden.id).estado == "Entregado"

            xml = descargar_xml(factura.id, db)
            assert b"DOCUMENTO_DEMO" in xml.body
            html = documento_factura(factura.id, db)
            assert "NO ES UN CFDI VÁLIDO" in html

            cancelar_factura(
                factura.id,
                CancelacionFacturaIn(motivo="Cancelación DEMO de integración"),
                admin,
                db,
            )
            assert factura.estado == "Cancelada"
            assert factura.cancelada_por == admin.nombre

            # Segunda orden: ORD-11 conserva la fila activa y el motivo.
            segunda = crear_orden(
                OrdenCreate(
                    cliente_id=cliente.id,
                    vehiculo_id=vehiculo.id,
                    mecanico_id=mecanico.id,
                    falla_reportada="Orden para cancelación DEMO",
                ),
                Response(),
                admin,
                db,
            )
            cancelar_orden(
                segunda.id,
                CancelacionOrdenIn(motivo="Cancelación DEMO de integración"),
                admin,
                db,
            )
            orden_cancelada = db.get(OrdenServicio, segunda.id)
            assert orden_cancelada.estado == "Cancelado"
            assert orden_cancelada.activo is True
            assert orden_cancelada.motivo_cancelacion

            print(
                "integración B9: OK | factura DEMO + XML/HTML + saldo autorizado "
                "+ cancelaciones | ROLLBACK pendiente"
            )
    finally:
        # Nunca se confirma la transacción exterior, ni en éxito ni en error.
        conexion.rollback()

with SessionLocal() as db:
    despues = conteos(db)
    assert antes == despues, "La integración dejó datos guardados"
    print("rollback B9: OK; no quedó ningún dato de integración")
