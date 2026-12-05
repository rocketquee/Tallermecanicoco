"""Endpoints de Reportes (Bloque 6 - Panel Premium Admin).

Reportes exportables a Excel y PDF:
- Ingresos y horas por mecánico
- Carga de trabajo
- Órdenes retrasadas
- Piezas por pedir
- Valor en custodia
- Margen por orden

Solo Administrador.
"""

from datetime import date, datetime, timedelta
from decimal import Decimal
from io import BytesIO
from typing import Annotated, List, Optional

import functools

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy import select, func, and_, or_, text, case
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.deps import UsuarioActual, get_current_user, requiere_roles
from app.models import (
    Compra,
    DetalleCompra,
    DetalleOrden,
    Mecanico,
    MovimientoInventario,
    OrdenMecanico,
    OrdenServicio,
    Pago,
    Refaccion,
    Usuario,
)
from app.schemas.dashboard import (
    ExportRequest,
    ReporteCargaTrabajo,
    ReporteFiltros,
    ReporteIngresosMecanico,
    ReporteMargenOrden,
    ReporteOrdenesRetrasadas,
    ReportePiezasPorPedir,
)

router = APIRouter(
    prefix="/reportes",
    tags=["Reportes"],
    dependencies=[Depends(get_current_user), Depends(requiere_roles("Administrador"))],
)


def _mensaje_error(exc: Exception) -> str:
    """Extrae el mensaje exacto de una excepción.

    SQLAlchemy envuelve el error de psycopg2; la primera línea ya trae el
    mensaje real de PostgreSQL (p. ej. ``column "d.importe" does not exist``).
    """
    texto = str(exc).strip()
    if not texto:
        return type(exc).__name__
    return texto.splitlines()[0]


def _manejar_errores(nombre: str):
    """Decorador: ante cualquier error del endpoint responde 500 con JSON.

    El cuerpo es ``{"detail": "<nombre>: <mensaje exacto>"}`` para que el
    frontend (``mensajeDeError``) muestre la causa real en vez de un
    "Internal Server Error" genérico. Las HTTPException ya lanzadas se
    re-lanzan tal cual.
    """

    def decorador(func):
        @functools.wraps(func)
        def envoltura(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except HTTPException:
                raise
            except Exception as exc:
                db = kwargs.get("db") or (args[0] if args else None)
                if db is not None:
                    try:
                        db.rollback()
                    except Exception:
                        pass
                raise HTTPException(
                    status_code=500,
                    detail=f"{nombre}: {_mensaje_error(exc)}",
                ) from exc

        return envoltura

    return decorador


def _aplicar_filtros_ordenes(stmt, filtros: Optional[ReporteFiltros]):
    """Aplica filtros comunes a consultas de órdenes."""
    if not filtros:
        return stmt
    if filtros.fecha_desde:
        stmt = stmt.where(func.date(OrdenServicio.created_at) >= filtros.fecha_desde)
    if filtros.fecha_hasta:
        stmt = stmt.where(func.date(OrdenServicio.created_at) <= filtros.fecha_hasta)
    if filtros.mecanico_id:
        stmt = stmt.where(OrdenServicio.mecanico_id == filtros.mecanico_id)
    if filtros.cliente_id:
        stmt = stmt.where(OrdenServicio.cliente_id == filtros.cliente_id)
    return stmt


def _generar_excel(datos: List[dict], nombre_hoja: str) -> BytesIO:
    """Genera un archivo Excel simple con openpyxl."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, Border, Side
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="openpyxl no instalado. Ejecuta: pip install openpyxl",
        )

    wb = Workbook()
    ws = wb.active
    ws.title = nombre_hoja[:31]

    if not datos:
        ws.append(["Sin datos"])
    else:
        # Encabezados
        headers = list(datos[0].keys())
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal="center")

        # Datos
        for row in datos:
            ws.append([row.get(h, "") for h in headers])

        # Ajustar anchos
        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 50)

    output = BytesIO()
    wb.save(output)
    output.seek(0)
    return output


def _generar_pdf(datos: List[dict], titulo: str) -> BytesIO:
    """Genera un PDF simple con reportlab."""
    try:
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib import colors
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="reportlab no instalado. Ejecuta: pip install reportlab",
        )

    output = BytesIO()
    doc = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        leftMargin=1*cm,
        rightMargin=1*cm,
        topMargin=1.5*cm,
        bottomMargin=1*cm,
    )

    styles = getSampleStyleSheet()
    elements = []

    # Título
    elements.append(Paragraph(titulo, styles["Title"]))
    elements.append(Paragraph(f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    if not datos:
        elements.append(Paragraph("Sin datos para el período seleccionado.", styles["Normal"]))
    else:
        headers = list(datos[0].keys())
        table_data = [headers]
        for row in datos:
            table_data.append([str(row.get(h, "")) for h in headers])

        table = Table(table_data, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
            ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f5f5f5")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        elements.append(table)

    doc.build(elements)
    output.seek(0)
    return output


# ============================================================
# Reportes
# ============================================================

@router.get(
    "/ingresos-mecanico",
    response_model=List[ReporteIngresosMecanico],
    summary="Ingresos y horas por mecánico",
    description="Usa vista v_horas_por_mecanico_mes y facturas para calcular ingresos.",
)
@_manejar_errores("ingresos_mecanico")
def reporte_ingresos_mecanico(
    db: Session = Depends(get_db),
    mes: Annotated[Optional[date], Query(description="Mes (primer día)")] = None,
) -> List[ReporteIngresosMecanico]:
    if not mes:
        hoy = date.today()
        mes = date(hoy.year, hoy.month, 1)

    resultados = db.execute(text("""
        SELECT
            m.id as mecanico_id,
            m.nombre as mecanico,
            COALESCE(v.horas, 0) as horas,
            COALESCE(v.lugar, 0) as lugar
        FROM mecanicos m
        LEFT JOIN v_horas_por_mecanico_mes v ON v.mecanico_id = m.id AND v.mes = :mes
        WHERE m.activo = true
        ORDER BY horas DESC
    """), {"mes": mes}).fetchall()

    # Ingresos por órdenes entregadas en el mes (importe = precio_unitario * cantidad)
    ingresos_por_mecanico = db.execute(text("""
        SELECT
            o.mecanico_id,
            COALESCE(SUM(o.total), 0) as ingreso_total,
            COALESCE(SUM(CASE WHEN d.refaccion_id IS NOT NULL THEN d.precio_unitario * d.cantidad ELSE 0 END), 0) as ingreso_piezas,
            COALESCE(SUM(CASE WHEN d.servicio_id IS NOT NULL THEN d.precio_unitario * d.cantidad ELSE 0 END), 0) as ingreso_mano_obra,
            COUNT(DISTINCT o.id) as ordenes_atendidas
        FROM ordenes_servicio o
        LEFT JOIN detalle_orden d ON d.orden_id = o.id AND d.activo = true
        WHERE o.activo = true
          AND o.estado = 'Entregado'
          AND date_trunc('month', o.updated_at) = :mes
        GROUP BY o.mecanico_id
    """), {"mes": mes}).fetchall()

    ingresos_dict = {row.mecanico_id: row for row in ingresos_por_mecanico}

    salida = []
    for r in resultados:
        ing = ingresos_dict.get(r.mecanico_id)
        salida.append(
            ReporteIngresosMecanico(
                mecanico_id=r.mecanico_id,
                mecanico_nombre=r.mecanico,
                horas_trabajadas=float(r.horas or 0),
                ordenes_atendidas=ing.ordenes_atendidas if ing else 0,
                ingreso_total=ing.ingreso_total if ing else Decimal("0"),
                ingreso_piezas=ing.ingreso_piezas if ing else Decimal("0"),
                ingreso_mano_obra=ing.ingreso_mano_obra if ing else Decimal("0"),
            )
        )
    return salida


@router.get(
    "/carga-trabajo",
    response_model=List[ReporteCargaTrabajo],
    summary="Carga de trabajo por mecánico",
)
@_manejar_errores("carga_trabajo")
def reporte_carga_trabajo(
    db: Session = Depends(get_db),
    filtros: Annotated[Optional[ReporteFiltros], Query()] = None,
) -> List[ReporteCargaTrabajo]:
    stmt = select(Mecanico).where(Mecanico.activo.is_(True))

    # Subconsultas para métricas
    from sqlalchemy import select as sel

    ordenes_asignadas = sel(func.count(OrdenServicio.id)).where(
        OrdenServicio.mecanico_id == Mecanico.id,
        OrdenServicio.activo.is_(True),
    ).scalar_subquery()

    ordenes_en_progreso = sel(func.count(OrdenServicio.id)).where(
        OrdenServicio.mecanico_id == Mecanico.id,
        OrdenServicio.activo.is_(True),
        OrdenServicio.estado.in_(["Recibido", "Diagnostico", "Reparacion"]),
    ).scalar_subquery()

    ordenes_terminadas = sel(func.count(OrdenServicio.id)).where(
        OrdenServicio.mecanico_id == Mecanico.id,
        OrdenServicio.activo.is_(True),
        OrdenServicio.estado == "Entregado",
        func.date_trunc("month", OrdenServicio.updated_at) == func.date_trunc("month", func.current_date()),
    ).scalar_subquery()

    horas_totales = sel(func.coalesce(func.sum(
        func.extract("epoch", (OrdenServicio.updated_at - OrdenServicio.created_at)) / 3600
    ), 0)).where(
        OrdenServicio.mecanico_id == Mecanico.id,
        OrdenServicio.activo.is_(True),
    ).scalar_subquery()

    resultados = db.execute(
        select(
            Mecanico.id,
            Mecanico.nombre,
            ordenes_asignadas.label("ordenes_asignadas"),
            ordenes_en_progreso.label("ordenes_en_progreso"),
            ordenes_terminadas.label("ordenes_terminadas_mes"),
            horas_totales.label("horas_totales"),
        ).where(Mecanico.activo.is_(True))
    ).fetchall()

    return [
        ReporteCargaTrabajo(
            mecanico_id=r.id,
            mecanico_nombre=r.nombre,
            ordenes_asignadas=r.ordenes_asignadas or 0,
            ordenes_en_progreso=r.ordenes_en_progreso or 0,
            ordenes_terminadas_mes=r.ordenes_terminadas_mes or 0,
            horas_totales=float(r.horas_totales or 0),
        )
        for r in resultados
    ]


@router.get(
    "/ordenes-retrasadas",
    response_model=List[ReporteOrdenesRetrasadas],
    summary="Órdenes con retraso (>5 días sin cambio)",
)
@_manejar_errores("ordenes_retrasadas")
def reporte_ordenes_retrasadas(
    db: Session = Depends(get_db),
) -> List[ReporteOrdenesRetrasadas]:
    ahora = datetime.utcnow()
    limite = ahora - timedelta(days=5)

    ordenes = db.scalars(
        select(OrdenServicio)
        .where(
            OrdenServicio.activo.is_(True),
            OrdenServicio.estado.in_(["Recibido", "Diagnostico", "Reparacion"]),
            OrdenServicio.updated_at <= limite,
        )
        .options(
            selectinload(OrdenServicio.cliente),
            selectinload(OrdenServicio.vehiculo),
            selectinload(OrdenServicio.mecanico),
        )
    ).all()

    return [
        ReporteOrdenesRetrasadas(
            orden_id=o.id,
            orden_numero=f"{o.id:04d}",
            cliente=o.cliente.nombre if o.cliente else "N/A",
            vehiculo=f"{o.vehiculo.placas} - {o.vehiculo.marca} {o.vehiculo.modelo}" if o.vehiculo else "N/A",
            etapa_actual=o.estado,
            dias_en_etapa=(ahora - o.updated_at).days if o.updated_at else 0,
            mecanico_nombre=o.mecanico.nombre if o.mecanico else None,
        )
        for o in ordenes
    ]


@router.get(
    "/piezas-por-pedir",
    response_model=List[ReportePiezasPorPedir],
    summary="Piezas que hay que pedir (stock <= 2)",
)
@_manejar_errores("piezas_por_pedir")
def reporte_piezas_por_pedir(
    db: Session = Depends(get_db),
) -> List[ReportePiezasPorPedir]:
    refacciones = db.scalars(
        select(Refaccion)
        .where(
            Refaccion.activo.is_(True),
            Refaccion.stock_actual <= 2,
        )
        .options(selectinload(Refaccion.proveedor))
    ).all()

    return [
        ReportePiezasPorPedir(
            refaccion_id=r.id,
            refaccion_nombre=r.nombre,
            stock_actual=r.stock_actual,
            proveedor_principal=r.proveedor.nombre if r.proveedor else "Sin proveedor",
            tiempo_entrega_dias=r.proveedor.tiempo_entrega_dias if r.proveedor else None,
            ordenes_esperando=0,  # Se podría calcular buscando en detalle_orden
        )
        for r in refacciones
    ]


@router.get(
    "/valor-custodia",
    summary="Valor en custodia (delegado a dashboard existente)",
    description="Redirige a /dashboard/valor-custodia que ya existe.",
)
@_manejar_errores("valor_custodia")
def reporte_valor_custodia(
    db: Session = Depends(get_db),
):
    from app.routers.dashboard import valor_custodia
    return valor_custodia(db)


@router.get(
    "/margen-orden",
    response_model=List[ReporteMargenOrden],
    summary="Margen por orden (costo real vs precio cobrado)",
)
@_manejar_errores("margen_orden")
def reporte_margen_orden(
    db: Session = Depends(get_db),
    filtros: Annotated[Optional[ReporteFiltros], Query()] = None,
) -> List[ReporteMargenOrden]:
    stmt = select(OrdenServicio).where(
        OrdenServicio.activo.is_(True),
        OrdenServicio.estado == "Entregado",
    )
    stmt = _aplicar_filtros_ordenes(stmt, filtros)

    ordenes = db.scalars(
        stmt.options(
            selectinload(OrdenServicio.detalles).selectinload(DetalleOrden.refaccion),
            selectinload(OrdenServicio.detalles).selectinload(DetalleOrden.servicio),
            selectinload(OrdenServicio.cliente),
        )
    ).all()

    resultados = []
    for o in ordenes:
        ingreso = o.total if o.total is not None else Decimal("0")
        costo_ref = Decimal("0")
        costo_mo = Decimal("0")

        for d in o.detalles or []:
            if d.refaccion:
                # Costo real: precio_costo de la refacción * cantidad
                ref_costo = d.refaccion.precio_costo or (d.precio_unitario or Decimal("0"))
                costo_ref += ref_costo * d.cantidad
            elif d.servicio:
                costo_mo += (d.servicio.precio_mano_obra or Decimal("0")) * d.cantidad

        costo_total = costo_ref + costo_mo
        margen = ingreso - costo_total
        margen_pct = float((margen / ingreso * 100) if ingreso and ingreso > 0 else 0)

        resultados.append(ReporteMargenOrden(
            orden_id=o.id,
            orden_numero=f"{o.id:04d}",
            cliente=o.cliente.nombre if o.cliente else "N/A",
            ingreso_total=ingreso,
            costo_refacciones=costo_ref,
            costo_mano_obra=costo_mo,
            margen_bruto=margen,
            margen_porcentaje=round(margen_pct, 1),
        ))

    return resultados


# ============================================================
# Exportación
# ============================================================

def _valor_custodia_lista(db: Session) -> list:
    """Valor en custodia como lista de un modelo Pydantic (exportable)."""
    from app.routers.dashboard import valor_custodia
    return [valor_custodia(db)]


@router.post(
    "/exportar",
    summary="Exportar reporte a Excel o PDF",
    description="Genera y descarga el archivo. Requiere body con tipo (excel|pdf), reporte y filtros opcionales.",
)
def exportar_reporte(
    payload: ExportRequest,
    db: Session = Depends(get_db),
) -> StreamingResponse:
    # Mapear reporte a función
    reporte_funcs = {
        "ingresos_mecanico": lambda: reporte_ingresos_mecanico(db, mes=payload.filtros.fecha_desde or date.today().replace(day=1)),
        "carga_trabajo": lambda: reporte_carga_trabajo(db, payload.filtros),
        "ordenes_retrasadas": lambda: reporte_ordenes_retrasadas(db),
        "piezas_por_pedir": lambda: reporte_piezas_por_pedir(db),
        "margen_orden": lambda: reporte_margen_orden(db, payload.filtros),
        "valor_custodia": lambda: _valor_custodia_lista(db),
    }

    if payload.reporte not in reporte_funcs:
        raise HTTPException(status_code=400, detail=f"Reporte '{payload.reporte}' no soportado")

    # Cualquier falla (consulta SQL, columna inexistente, generación del
    # archivo) se devuelve como JSON {"error": "<mensaje exacto>"} en vez de
    # un 500 genérico que rompe el frontend.
    try:
        datos_objetos = reporte_funcs[payload.reporte]()

        # Convertir a lista de dicts (un reporte sin filas exporta archivo vacío)
        if not datos_objetos:
            datos = []
        elif hasattr(datos_objetos[0], "model_dump"):
            datos = [d.model_dump() for d in datos_objetos]
        else:
            # Para objetos SQLAlchemy o namedtuples
            datos = []
            for d in datos_objetos:
                if hasattr(d, "_mapping"):
                    datos.append(dict(d._mapping))
                elif hasattr(d, "__dict__"):
                    datos.append({k: v for k, v in d.__dict__.items() if not k.startswith("_")})
                else:
                    datos.append(dict(d))

        if payload.tipo == "excel":
            excel = _generar_excel(datos, payload.reporte)
            return StreamingResponse(
                excel,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-Disposition": f"attachment; filename={payload.reporte}_{date.today()}.xlsx"},
            )
        else:
            pdf = _generar_pdf(datos, payload.reporte.replace("_", " ").title())
            return StreamingResponse(
                pdf,
                media_type="application/pdf",
                headers={"Content-Disposition": f"attachment; filename={payload.reporte}_{date.today()}.pdf"},
            )
    except HTTPException as exc:
        # Los endpoints de reporte ya traen el mensaje exacto en detail.
        return JSONResponse(
            status_code=200,
            content={"error": f"exportar {payload.reporte}: {exc.detail}"},
        )
    except Exception as exc:
        db.rollback()
        return JSONResponse(
            status_code=200,
            content={"error": f"exportar {payload.reporte}: {_mensaje_error(exc)}"},
        )
