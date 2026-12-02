r"""Integración transaccional del Bloque 8 contra PostgreSQL.

Ejercita orden, inventario, totales, cobranza y autorización con las funciones
reales del backend. Los ``commit`` internos liberan SAVEPOINTS; la transacción
exterior siempre termina en ``rollback`` y no deja datos en Aiven.

Desde ``backend``::

    .\.venv\Scripts\python.exe scripts\demo_bloque8.py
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
from app.routers.autorizaciones import resolver_autorizacion
from app.routers.ordenes import (
    avanzar_etapa,
    crear_orden,
    registrar_avance,
)
from app.routers.pagos import consultar_saldo, registrar_pago
from app.routers.refacciones import surtir_inventario
from app.schemas.autorizaciones import AutorizacionResolverIn
from app.schemas.ordenes import AvanceMecanicoIn, OrdenCreate
from app.schemas.pagos import PagoCreateIn
from app.schemas.refacciones import EntradaInventarioIn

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
)


def conteos(db: Session) -> dict[str, int]:
    return {
        modelo.__tablename__: db.scalar(select(func.count()).select_from(modelo))
        for modelo in MODELOS_CONTEO
    }


with SessionLocal() as db:
    antes = conteos(db)

# join_transaction_mode crea un SAVEPOINT por cada commit del router. El
# BEGIN exterior permanece abierto y se revierte al salir de la conexión.
with engine.connect() as conexion:
    with conexion.begin():
        with Session(
            bind=conexion,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        ) as db:
            sufijo = uuid4().hex[:10]
            cliente = Cliente(
                nombre=f"Cliente B8 {sufijo}",
                categoria="Regular",
                descuento_mano_obra=Decimal("0.00"),
            )
            mecanico = Mecanico(nombre=f"Mecánico B8 {sufijo}")
            admin = Usuario(
                nombre=f"Admin B8 {sufijo}",
                correo=f"b8-{sufijo}@example.com",
                password_hash="hash_temporal_de_integracion",
                rol="Administrador",
            )
            servicio = Servicio(
                nombre=f"Servicio B8 {sufijo}",
                precio_mano_obra=Decimal("100000.00"),
            )
            refaccion = Refaccion(
                nombre=f"Refacción B8 {sufijo}",
                stock_actual=10,
                stock_minimo=2,
                precio_costo=Decimal("50000.00"),
                precio_venta=Decimal("100000.00"),
            )
            db.add_all([cliente, mecanico, admin, servicio, refaccion])
            db.flush()
            vehiculo = Vehiculo(
                cliente=cliente,
                placas=f"B8-{sufijo}",
                marca="Marca de integración",
                modelo="Modelo B8",
                anio=2026,
            )
            db.add(vehiculo)
            db.flush()

            orden_out = crear_orden(
                OrdenCreate(
                    cliente_id=cliente.id,
                    vehiculo_id=vehiculo.id,
                    mecanico_id=mecanico.id,
                    falla_reportada="Integración transaccional Bloque 8",
                ),
                Response(),
                admin,
                db,
            )
            orden_id = orden_out.id

            detalle = registrar_avance(
                orden_id,
                AvanceMecanicoIn(
                    diagnostico="Diagnóstico de integración",
                    etapa_nueva="Diagnostico",
                    refacciones=[{"refaccion_id": refaccion.id, "cantidad": 2}],
                    servicios=[{"servicio_id": servicio.id, "cantidad": 1}],
                ),
                admin,
                db,
            )
            assert detalle.total_piezas == Decimal("200000.00")
            assert detalle.total_mano_obra == Decimal("100000.00")
            assert detalle.subtotal == Decimal("300000.00")
            assert detalle.iva == Decimal("48000.00")
            assert detalle.total == Decimal("348000.00")
            assert refaccion.stock_actual == 8

            try:
                registrar_avance(
                    orden_id,
                    AvanceMecanicoIn(
                        refacciones=[{"refaccion_id": refaccion.id, "cantidad": 99}]
                    ),
                    admin,
                    db,
                )
                raise AssertionError("Se permitió consumir stock insuficiente")
            except HTTPException as error:
                assert error.status_code == 400
                assert "Stock insuficiente" in error.detail
            assert refaccion.stock_actual == 8

            surtir_inventario(
                refaccion.id,
                EntradaInventarioIn(cantidad=5, motivo="Entrada de integración"),
                admin,
                db,
            )
            assert refaccion.stock_actual == 13

            avanzar_etapa(orden_id, admin, db)
            pago = registrar_pago(
                PagoCreateIn(
                    orden_id=orden_id,
                    tipo="Anticipo",
                    monto=Decimal("50000.00"),
                    metodo_pago="Transferencia",
                    referencia=f"B8-{sufijo}",
                ),
                Response(),
                admin,
                db,
            )
            assert pago.resumen.saldo == Decimal("298000.00")

            saldo = consultar_saldo(orden_id, db)
            assert saldo.pagado == Decimal("50000.00")
            assert saldo.saldo == Decimal("298000.00")
            assert not saldo.liquidado

            try:
                registrar_pago(
                    PagoCreateIn(
                        orden_id=orden_id,
                        tipo="Parcialidad",
                        monto=Decimal("300000.00"),
                    ),
                    Response(),
                    admin,
                    db,
                )
                raise AssertionError("Se permitió un sobrepago")
            except HTTPException as error:
                assert error.status_code == 400
                assert "supera el saldo" in error.detail

            autorizacion = resolver_autorizacion(
                orden_id,
                AutorizacionResolverIn(
                    aprobado=True, motivo="Aprobación de integración"
                ),
                admin,
                db,
            )
            assert autorizacion.estado == "Aprobada"
            assert autorizacion.tipo == "Monto_Alto"
            assert not autorizacion.requiere_autorizacion

            orden = db.get(OrdenServicio, orden_id)
            assert orden.estado == "Reparacion"
            assert orden.total == Decimal("348000.00")
            print(
                "integración original: OK | total=348000.00 | stock=13 | "
                "saldo=298000.00 | autorización=Aprobada"
            )

        # ``with conexion.begin()`` confirmaría al salir sin excepciones;
        # hay que revertir explícitamente antes de cerrar ese contexto.
        conexion.rollback()

with SessionLocal() as db:
    despues = conteos(db)
    assert antes == despues, "La transacción exterior dejó datos guardados"
    print("rollback exterior: OK; no quedó ningún dato de integración")
