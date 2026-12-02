"""Cierre de órdenes y comprobantes CFDI 4.0 ficticios para desarrollo.

FAC-01/FAC-02: facturar cierra la orden solo desde Listo y exige saldo cero o
una autorización vigente para entregar con saldo. FAC-03/FAC-05: guarda un
snapshot completo para el PAC. FAC-04: cancelación con motivo y usuario.
"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.deps import UsuarioActual, requiere_roles
from app.models import (
    Autorizacion,
    Bitacora,
    DetalleOrden,
    Factura,
    HistorialEtapa,
    OrdenServicio,
)
from app.schemas.facturacion import (
    AutorizacionSaldoIn,
    AutorizacionSaldoOut,
    CancelacionFacturaIn,
    ConfirmarTimbradoIn,
    FacturaCreateIn,
    FacturaOut,
)
from app.services.cfdi import (
    construir_snapshot,
    es_modo_demo,
    generar_documento_html,
    generar_xml,
    validar_receptor,
)
from app.services.finanzas import saldo_de_orden

router = APIRouter(
    prefix="/facturas",
    tags=["Facturación DEMO"],
    dependencies=[Depends(requiere_roles("Administrador"))],
)

_TABLA = "facturas"


def _consulta_orden():
    return select(OrdenServicio).options(
        selectinload(OrdenServicio.cliente),
        selectinload(OrdenServicio.detalles).selectinload(DetalleOrden.servicio),
        selectinload(OrdenServicio.detalles).selectinload(DetalleOrden.refaccion),
    )


def _orden_o_404(db: Session, orden_id: int) -> OrdenServicio:
    orden = db.scalars(
        _consulta_orden()
        .where(OrdenServicio.id == orden_id)
        .with_for_update()
    ).first()
    if orden is None:
        raise HTTPException(status_code=404, detail=f"Orden {orden_id} no encontrada")
    return orden


def _factura_o_404(db: Session, factura_id: int) -> Factura:
    factura = db.get(Factura, factura_id)
    if factura is None:
        raise HTTPException(status_code=404, detail=f"Factura {factura_id} no encontrada")
    return factura


@router.get("", response_model=list[FacturaOut], summary="Listar comprobantes DEMO")
def listar_facturas(db: Session = Depends(get_db)) -> list[Factura]:
    return list(db.scalars(select(Factura).order_by(Factura.id.desc())).all())


@router.post(
    "/orden/{orden_id}/autorizar-saldo",
    response_model=AutorizacionSaldoOut,
    summary="Autorizar entrega con saldo pendiente",
)
def autorizar_entrega_con_saldo(
    orden_id: int,
    payload: AutorizacionSaldoIn,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> AutorizacionSaldoOut:
    orden = _orden_o_404(db, orden_id)
    if not orden.activo or orden.estado == "Cancelado":
        raise HTTPException(status_code=400, detail="La orden no admite autorización")
    saldo = saldo_de_orden(db, orden)
    if saldo.saldo <= 0:
        raise HTTPException(status_code=400, detail="La orden no tiene saldo pendiente")

    existente = db.scalars(
        select(Autorizacion).where(
            Autorizacion.orden_id == orden.id,
            Autorizacion.tipo == "Saldo_Pendiente",
            Autorizacion.aprobado.is_(True),
            Autorizacion.activo.is_(True),
        )
    ).first()
    if existente is not None:
        raise HTTPException(
            status_code=409,
            detail="La entrega con saldo ya fue autorizada",
        )

    autorizacion = Autorizacion(
        orden_id=orden.id,
        tipo="Saldo_Pendiente",
        monto_orden=orden.total,
        aprobado=True,
        aprobado_por=usuario.nombre,
        fecha_aprobacion=datetime.now(),
    )
    db.add(autorizacion)
    try:
        db.flush()
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada="autorizaciones",
                registro_id=autorizacion.id,
                accion="Autorizacion",
                detalle=(
                    f"Entrega con saldo de la orden {orden.id} autorizada. "
                    f"Saldo: {saldo.saldo} MXN. Motivo: {payload.motivo}"
                ),
            )
        )
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="No se pudo autorizar la entrega") from exc

    db.refresh(autorizacion)
    return AutorizacionSaldoOut(
        autorizacion_id=autorizacion.id,
        orden_id=orden.id,
        estado="Aprobada",
        saldo=saldo.saldo,
        aprobado_por=autorizacion.aprobado_por,
        fecha_resolucion=autorizacion.fecha_aprobacion,
        mensaje="Entrega con saldo autorizada y registrada en bitácora",
    )


@router.post(
    "/orden/{orden_id}",
    response_model=FacturaOut,
    status_code=status.HTTP_201_CREATED,
    summary="Generar CFDI DEMO y entregar la orden",
)
def facturar_y_entregar(
    orden_id: int,
    payload: FacturaCreateIn,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> Factura:
    orden = _orden_o_404(db, orden_id)
    if not orden.activo:
        raise HTTPException(status_code=400, detail="La orden está dada de baja")
    if orden.estado != "Listo":
        raise HTTPException(
            status_code=409,
            detail=f"La orden debe estar en Listo; estado actual: {orden.estado}",
        )
    if orden.total <= 0:
        raise HTTPException(status_code=400, detail="La orden no tiene importe")
    try:
        validar_receptor(orden)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    existente = db.scalars(
        select(Factura).where(
            Factura.orden_id == orden.id,
            Factura.estado.in_(["Borrador", "Timbrada"]),
            Factura.activo.is_(True),
        )
    ).first()
    if existente is not None:
        raise HTTPException(status_code=409, detail="La orden ya tiene una factura vigente")

    saldo = saldo_de_orden(db, orden)
    if saldo.saldo > 0:
        autorizacion = db.scalars(
            select(Autorizacion).where(
                Autorizacion.orden_id == orden.id,
                Autorizacion.tipo == "Saldo_Pendiente",
                Autorizacion.aprobado.is_(True),
                Autorizacion.activo.is_(True),
            )
        ).first()
        if autorizacion is None:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"La orden tiene saldo pendiente de {saldo.saldo} MXN. "
                    "Autoriza primero la entrega con saldo."
                ),
            )

    factura = Factura(
        orden_id=orden.id,
        subtotal=orden.subtotal,
        iva=orden.iva,
        total=orden.total,
        uso_cfdi=payload.uso_cfdi,
        forma_pago=payload.forma_pago,
        metodo_pago=payload.metodo_pago,
    )
    db.add(factura)
    try:
        db.flush()
        prefijo = "DEMO-" if es_modo_demo() else ""
        factura.numero_factura = f"{prefijo}BORRADOR-{factura.id}"
        factura.datos_cfdi = construir_snapshot(orden, payload, factura.id)

        etapa_anterior = orden.estado
        orden.estado = "Entregado"
        db.add(
            HistorialEtapa(
                orden_id=orden.id,
                etapa_anterior=etapa_anterior,
                etapa_nueva="Entregado",
                usuario_id=usuario.id,
            )
        )
        db.add(
            Bitacora(
                usuario_id=usuario.id,
                tabla_afectada=_TABLA,
                registro_id=factura.id,
                accion="Creacion",
                detalle=(
                    f"Factura {factura.numero_factura} generada para la "
                    f"orden {orden.id}; orden entregada. Saldo: {saldo.saldo} MXN"
                ),
            )
        )
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="No se pudo generar la factura") from exc

    db.refresh(factura)
    return factura


@router.get("/{factura_id}", response_model=FacturaOut, summary="Consultar comprobante DEMO")
def obtener_factura(factura_id: int, db: Session = Depends(get_db)) -> Factura:
    return _factura_o_404(db, factura_id)


@router.get("/{factura_id}/xml", summary="Descargar XML DEMO")
def descargar_xml(factura_id: int, db: Session = Depends(get_db)) -> Response:
    factura = _factura_o_404(db, factura_id)
    if not factura.datos_cfdi:
        raise HTTPException(status_code=409, detail="La factura no tiene datos CFDI")
    return Response(
        content=generar_xml(factura.datos_cfdi),
        media_type="application/xml",
        headers={
            "Content-Disposition": f'attachment; filename="factura-demo-{factura.id}.xml"'
        },
    )


@router.get("/{factura_id}/documento", response_class=HTMLResponse, summary="Documento imprimible DEMO")
def documento_factura(factura_id: int, db: Session = Depends(get_db)) -> str:
    factura = _factura_o_404(db, factura_id)
    if not factura.datos_cfdi:
        raise HTTPException(status_code=409, detail="La factura no tiene datos CFDI")
    return generar_documento_html(factura.datos_cfdi)


@router.post(
    "/{factura_id}/confirmar-timbrado",
    response_model=FacturaOut,
    summary="Registrar el resultado devuelto por un PAC",
)
def confirmar_timbrado(
    factura_id: int,
    payload: ConfirmarTimbradoIn,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> Factura:
    """Registra un timbre externo sin editar conceptos ni totales."""
    factura = _factura_o_404(db, factura_id)
    if factura.estado == "Timbrada":
        raise HTTPException(status_code=409, detail="La factura ya está timbrada")
    if factura.estado == "Cancelada":
        raise HTTPException(status_code=409, detail="No se puede timbrar una factura cancelada")
    if not factura.datos_cfdi:
        raise HTTPException(status_code=409, detail="La factura no tiene datos CFDI")

    factura.numero_factura = payload.numero_factura
    factura.uuid_cfdi = str(payload.uuid_cfdi)
    factura.estado = "Timbrada"
    factura.datos_cfdi = {
        **factura.datos_cfdi,
        "TimbreFiscalDigital": {
            "Version": "1.1",
            "UUID": str(payload.uuid_cfdi),
            "FechaTimbrado": payload.fecha_timbrado.isoformat(),
            "RfcProvCertif": payload.rfc_pac,
            "SelloCFD": payload.sello_cfdi,
            "NoCertificadoSAT": payload.no_certificado_sat,
            "SelloSAT": payload.sello_sat,
        },
        "Advertencia": "TIMBRE REGISTRADO POR PAC EXTERNO",
    }
    db.add(
        Bitacora(
            usuario_id=usuario.id,
            tabla_afectada=_TABLA,
            registro_id=factura.id,
            accion="Actualizacion",
            detalle=(
                f"Factura {factura.id} timbrada por PAC {payload.rfc_pac}; "
                f"UUID {payload.uuid_cfdi}"
            ),
        )
    )
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="No se pudo registrar el timbre") from exc

    db.refresh(factura)
    return factura


@router.post(
    "/{factura_id}/cancelar",
    response_model=FacturaOut,
    summary="Cancelar comprobante sin borrarlo",
)
def cancelar_factura(
    factura_id: int,
    payload: CancelacionFacturaIn,
    usuario: UsuarioActual,
    db: Session = Depends(get_db),
) -> Factura:
    factura = _factura_o_404(db, factura_id)
    if factura.estado == "Cancelada":
        raise HTTPException(status_code=409, detail="La factura ya está cancelada")

    factura.estado = "Cancelada"
    factura.motivo_cancelacion = payload.motivo
    factura.cancelada_por = usuario.nombre
    factura.fecha_cancelacion = datetime.now()
    db.add(
        Bitacora(
            usuario_id=usuario.id,
            tabla_afectada=_TABLA,
            registro_id=factura.id,
            accion="Cancelacion",
            detalle=(
                f"Factura {factura.id} cancelada por {usuario.nombre}. "
                f"Motivo: {payload.motivo}"
            ),
        )
    )
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="No se pudo cancelar la factura") from exc

    db.refresh(factura)
    return factura
