r"""Integración del flujo de compras del Bloque 10, siempre con ROLLBACK.

Desde ``backend``::

    .\.venv\Scripts\python.exe scripts\demo_bloque10.py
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
    Bitacora,
    Cliente,
    Compra,
    DetalleCompra,
    DetalleOrden,
    Mecanico,
    MovimientoInventario,
    OrdenServicio,
    Pago,
    Proveedor,
    Refaccion,
    Servicio,
    Usuario,
    Vehiculo,
)
from app.routers.compras import aprobar_compra, crear_compra, enviar_compra, recibir_compra
from app.routers.ordenes import crear_orden, registrar_avance
from app.routers.pagos import registrar_pago
from app.schemas.compras import CompraCreateIn
from app.schemas.ordenes import AvanceMecanicoIn, OrdenCreate
from app.schemas.pagos import PagoCreateIn

MODELOS_CONTEO = (
    Cliente,
    Vehiculo,
    Mecanico,
    Usuario,
    Servicio,
    Refaccion,
    Proveedor,
    OrdenServicio,
    DetalleOrden,
    MovimientoInventario,
    Bitacora,
    Pago,
    Compra,
    DetalleCompra,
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
            cliente = Cliente(nombre=f"Cliente B10 {sufijo}", categoria="Regular")
            mecanico = Mecanico(nombre=f"Mecánico B10 {sufijo}")
            admin = Usuario(
                nombre=f"Admin B10 {sufijo}",
                correo=f"b10-{sufijo}@example.com",
                password_hash="hash_temporal_de_integracion",
                rol="Administrador",
            )
            proveedor = Proveedor(
                nombre=f"Proveedor B10 {sufijo}",
                pais="México",
                moneda="MXN",
            )
            refaccion = Refaccion(
                nombre=f"Refacción B10 {sufijo}",
                stock_actual=10,
                stock_minimo=2,
                precio_costo=Decimal("20000.00"),
                precio_venta=Decimal("30000.00"),
                proveedor=proveedor,
            )
            servicio = Servicio(nombre=f"Servicio B10 {sufijo}", precio_mano_obra=0)
            db.add_all([cliente, mecanico, admin, proveedor, refaccion, servicio])
            db.flush()
            vehiculo = Vehiculo(
                cliente=cliente,
                placas=f"B10-{sufijo}",
                marca="Marca DEMO",
                modelo="Modelo B10",
                anio=2026,
            )
            db.add(vehiculo)
            db.flush()

            orden = crear_orden(
                OrdenCreate(
                    cliente_id=cliente.id,
                    vehiculo_id=vehiculo.id,
                    mecanico_id=mecanico.id,
                    falla_reportada="Integración compra con anticipo",
                ),
                Response(),
                admin,
                db,
            )
            detalle_orden = registrar_avance(
                orden.id,
                AvanceMecanicoIn(
                    refacciones=[{"refaccion_id": refaccion.id, "cantidad": 1}]
                ),
                admin,
                db,
            )
            assert detalle_orden.total_piezas == Decimal("30000.00")
            assert refaccion.stock_actual == 9

            compra = crear_compra(
                CompraCreateIn(
                    proveedor_id=proveedor.id,
                    refaccion_id=refaccion.id,
                    cantidad=5,
                    orden_id=orden.id,
                ),
                Response(),
                admin,
                db,
            )
            compra = aprobar_compra(compra.id, admin, db)
            assert compra.estado == "Aprobada"

            try:
                enviar_compra(compra.id, admin, db)
                raise AssertionError("Se envió la compra sin el anticipo obligatorio")
            except HTTPException as error:
                assert error.status_code == 409
                assert "15000.00" in error.detail
            assert compra.estado == "Aprobada"

            registrar_pago(
                PagoCreateIn(
                    orden_id=orden.id,
                    tipo="Anticipo",
                    monto=Decimal("15000.00"),
                    metodo_pago="Transferencia",
                ),
                Response(),
                admin,
                db,
            )
            compra = enviar_compra(compra.id, admin, db)
            assert compra.estado == "Enviada"

            compra = recibir_compra(compra.id, admin, db)
            assert compra.estado == "Recibida"
            assert refaccion.stock_actual == 14

            try:
                recibir_compra(compra.id, admin, db)
                raise AssertionError("Se duplicó la recepción de inventario")
            except HTTPException as error:
                assert error.status_code == 409
            assert refaccion.stock_actual == 14

            print(
                "integración B10: OK | aprobación + anticipo 50% + recepción "
                "| stock final=14 | segunda recepción bloqueada"
            )
    finally:
        conexion.rollback()

with SessionLocal() as db:
    despues = conteos(db)
    assert antes == despues, "La integración dejó datos guardados"
    print("rollback B10: OK; no quedó ningún dato de integración")
