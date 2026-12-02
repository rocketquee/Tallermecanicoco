"""Construcción de comprobantes CFDI 4.0 ficticios para desarrollo.

Los documentos llevan datos DEMO y no tienen validez fiscal, certificado,
sello ni timbre. El taller podrá sustituir el emisor cuando tenga datos reales.
"""

import base64
import mimetypes
import re
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from html import escape
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from app.core.config import BASE_DIR, settings
from app.models import OrdenServicio

ADVERTENCIA_DEMO = (
    "DOCUMENTO FICTICIO DE DESARROLLO. NO ES UN CFDI VÁLIDO, NO TIENE TIMBRE, "
    "CERTIFICADO NI SELLO DIGITAL."
)
EMISOR_DEMO = {
    "Rfc": "XAXX010101000",
    "Nombre": "APEX ELITE MOTORSPORT DEMO",
    "RegimenFiscal": "616",
    "CodigoPostal": "00000",
}
_CENTAVO = Decimal("0.01")
_TASA_IVA = Decimal("0.16")
ADVERTENCIA_PENDIENTE_PAC = "COMPROBANTE PENDIENTE DE TIMBRAR CON UN PAC."


def es_modo_demo() -> bool:
    return settings.CFDI_MODO_DEMO


def _ruta_logo() -> Path:
    """Resuelve el logo solo dentro de backend/assets, sin rutas externas."""
    raiz = (BASE_DIR / "assets").resolve()
    ruta = (raiz / settings.CFDI_EMISOR_LOGO).resolve()
    try:
        ruta.relative_to(raiz)
    except ValueError as exc:
        raise ValueError("CFDI_EMISOR_LOGO debe estar dentro de backend/assets") from exc
    return ruta


def emisor_actual() -> dict[str, str]:
    """Devuelve el emisor DEMO o valida toda la configuración real."""
    if es_modo_demo():
        return dict(EMISOR_DEMO)

    valores = {
        "CFDI_EMISOR_RFC": settings.CFDI_EMISOR_RFC,
        "CFDI_EMISOR_NOMBRE": settings.CFDI_EMISOR_NOMBRE,
        "CFDI_EMISOR_REGIMEN_FISCAL": settings.CFDI_EMISOR_REGIMEN_FISCAL,
        "CFDI_EMISOR_CODIGO_POSTAL": settings.CFDI_EMISOR_CODIGO_POSTAL,
        "CFDI_EMISOR_LOGO": settings.CFDI_EMISOR_LOGO,
    }
    faltantes = [nombre for nombre, valor in valores.items() if not valor.strip()]
    if faltantes:
        raise ValueError(
            "Configuración CFDI real incompleta: " + ", ".join(faltantes)
        )
    if not re.fullmatch(r"[A-ZÑ&]{3,4}[0-9]{6}[A-Z0-9]{3}", valores["CFDI_EMISOR_RFC"]):
        raise ValueError("El RFC del emisor no tiene un formato válido")
    if valores["CFDI_EMISOR_RFC"] in {"XAXX010101000", "XEXX010101000"}:
        raise ValueError("El RFC genérico DEMO no es válido para producción")
    if not re.fullmatch(r"[0-9]{3}", valores["CFDI_EMISOR_REGIMEN_FISCAL"]):
        raise ValueError("El régimen fiscal del emisor debe ser una clave SAT de 3 dígitos")
    if not re.fullmatch(r"[0-9]{5}", valores["CFDI_EMISOR_CODIGO_POSTAL"]):
        raise ValueError("El código postal del emisor debe tener 5 dígitos")
    if valores["CFDI_EMISOR_CODIGO_POSTAL"] == "00000":
        raise ValueError("El código postal 00000 es ficticio")
    if not _ruta_logo().is_file():
        raise ValueError("No existe el logotipo configurado en backend/assets")

    return {
        "Rfc": valores["CFDI_EMISOR_RFC"],
        "Nombre": valores["CFDI_EMISOR_NOMBRE"],
        "RegimenFiscal": valores["CFDI_EMISOR_REGIMEN_FISCAL"],
        "CodigoPostal": valores["CFDI_EMISOR_CODIGO_POSTAL"],
    }


def _dinero(valor: Decimal) -> Decimal:
    return valor.quantize(_CENTAVO, rounding=ROUND_HALF_UP)


def validar_receptor(orden: OrdenServicio) -> None:
    """Exige los datos fiscales mínimos del cliente antes de generar."""
    cliente = orden.cliente
    faltantes = []
    if not cliente.rfc:
        faltantes.append("RFC")
    if not (cliente.razon_social or cliente.nombre):
        faltantes.append("razón social")
    if not cliente.regimen_fiscal:
        faltantes.append("régimen fiscal")
    if not cliente.codigo_postal:
        faltantes.append("código postal")
    if faltantes:
        raise ValueError(
            "El cliente no tiene datos fiscales completos: "
            + ", ".join(faltantes)
        )
    if not es_modo_demo():
        if not re.fullmatch(r"[A-ZÑ&]{3,4}[0-9]{6}[A-Z0-9]{3}", cliente.rfc or ""):
            raise ValueError("El RFC del cliente no tiene un formato válido")
        if cliente.rfc in {"XAXX010101000", "XEXX010101000"}:
            raise ValueError("El RFC genérico DEMO no es válido para producción")
        if not re.fullmatch(r"[0-9]{3}", cliente.regimen_fiscal or ""):
            raise ValueError("El régimen fiscal del cliente debe ser una clave SAT de 3 dígitos")
        if not re.fullmatch(r"[0-9]{5}", cliente.codigo_postal or ""):
            raise ValueError("El código postal del cliente debe tener 5 dígitos")
        if cliente.codigo_postal == "00000":
            raise ValueError("El código postal 00000 del cliente es ficticio")
        # También valida el emisor y su logotipo antes de escribir la factura.
        emisor_actual()


def construir_snapshot(
    orden: OrdenServicio,
    payload: Any,
    factura_id: int,
) -> dict[str, Any]:
    """Guarda emisor, receptor, conceptos e impuestos de forma inmutable."""
    validar_receptor(orden)
    cliente = orden.cliente
    emisor = emisor_actual()
    descuento = Decimal(cliente.descuento_mano_obra or 0) / Decimal("100")
    conceptos = []

    for linea in orden.detalles:
        if not linea.activo:
            continue
        es_servicio = linea.servicio_id is not None
        bruto = _dinero(linea.precio_unitario * linea.cantidad)
        descuento_linea = _dinero(bruto * descuento) if es_servicio else Decimal("0.00")
        base = _dinero(bruto - descuento_linea)
        catalogo = linea.servicio if es_servicio else linea.refaccion
        clave_prod_serv = (
            "01010101" if es_modo_demo() else getattr(catalogo, "clave_prod_serv", None)
        )
        clave_unidad = (
            ("E48" if es_servicio else "H87")
            if es_modo_demo()
            else getattr(catalogo, "clave_unidad", None)
        )
        if not clave_prod_serv or not clave_unidad:
            raise ValueError(
                f"El concepto '{getattr(catalogo, 'nombre', 'sin nombre')}' no tiene "
                "clave_prod_serv y clave_unidad del catálogo SAT"
            )
        conceptos.append(
            {
                "ClaveProdServ": clave_prod_serv,
                "Cantidad": str(linea.cantidad),
                "ClaveUnidad": clave_unidad,
                "Unidad": "Servicio" if es_servicio else "Pieza",
                "Descripcion": (
                    linea.servicio.nombre
                    if es_servicio and linea.servicio
                    else linea.refaccion.nombre if linea.refaccion else "Concepto"
                ),
                "ValorUnitario": str(_dinero(linea.precio_unitario)),
                "Importe": str(bruto),
                "Descuento": str(descuento_linea),
                "Base": str(base),
                "ObjetoImp": "02",
                "Impuesto": "002",
                "TipoFactor": "Tasa",
                "TasaOCuota": "0.160000",
                "Iva": str(_dinero(base * _TASA_IVA)),
            }
        )

    return {
        "Version": "4.0",
        "Serie": "DEMO" if es_modo_demo() else settings.CFDI_SERIE,
        "Folio": str(factura_id),
        "Fecha": datetime.now().isoformat(timespec="seconds"),
        "Moneda": "MXN",
        "TipoDeComprobante": "I",
        "Exportacion": "01",
        "LugarExpedicion": emisor["CodigoPostal"],
        "NoCertificado": "DEMO" if es_modo_demo() else "",
        "Certificado": "SIN_VALIDEZ_FISCAL" if es_modo_demo() else "",
        "Sello": "DOCUMENTO_DEMO" if es_modo_demo() else "",
        "Emisor": emisor,
        "Receptor": {
            "Rfc": cliente.rfc,
            "Nombre": cliente.razon_social or cliente.nombre,
            "RegimenFiscalReceptor": cliente.regimen_fiscal,
            "DomicilioFiscalReceptor": cliente.codigo_postal,
            "UsoCFDI": payload.uso_cfdi,
        },
        "FormaPago": payload.forma_pago,
        "MetodoPago": payload.metodo_pago,
        "Conceptos": conceptos,
        "Totales": {
            "Piezas": str(orden.total_piezas),
            "ManoObra": str(orden.total_mano_obra),
            "SubTotal": str(orden.subtotal),
            "Iva": str(orden.iva),
            "Total": str(orden.total),
        },
        "OrdenId": orden.id,
        "Advertencia": ADVERTENCIA_DEMO if es_modo_demo() else ADVERTENCIA_PENDIENTE_PAC,
    }


def generar_xml(snapshot: dict[str, Any]) -> str:
    """Representa el snapshot en XML con estructura CFDI, sin timbrar."""
    ET.register_namespace("cfdi", "http://www.sat.gob.mx/cfd/4")
    namespace = "{http://www.sat.gob.mx/cfd/4}"
    atributos = {
        key: str(snapshot[key])
        for key in (
            "Version",
            "Serie",
            "Folio",
            "Fecha",
            "Moneda",
            "TipoDeComprobante",
            "Exportacion",
            "LugarExpedicion",
            "FormaPago",
            "MetodoPago",
            "NoCertificado",
            "Certificado",
            "Sello",
        )
    }
    atributos.update(
        {
            "SubTotal": snapshot["Totales"]["SubTotal"],
            "Total": snapshot["Totales"]["Total"],
        }
    )
    raiz = ET.Element(f"{namespace}Comprobante", atributos)
    ET.SubElement(raiz, f"{namespace}Emisor", snapshot["Emisor"])
    ET.SubElement(raiz, f"{namespace}Receptor", snapshot["Receptor"])
    nodo_conceptos = ET.SubElement(raiz, f"{namespace}Conceptos")
    for concepto in snapshot["Conceptos"]:
        nodo = ET.SubElement(
            nodo_conceptos,
            f"{namespace}Concepto",
            {
                key: str(concepto[key])
                for key in (
                    "ClaveProdServ",
                    "Cantidad",
                    "ClaveUnidad",
                    "Unidad",
                    "Descripcion",
                    "ValorUnitario",
                    "Importe",
                    "Descuento",
                    "ObjetoImp",
                )
            },
        )
        impuestos = ET.SubElement(nodo, f"{namespace}Impuestos")
        traslados = ET.SubElement(impuestos, f"{namespace}Traslados")
        ET.SubElement(
            traslados,
            f"{namespace}Traslado",
            {
                "Base": concepto["Base"],
                "Impuesto": "002",
                "TipoFactor": "Tasa",
                "TasaOCuota": "0.160000",
                "Importe": concepto["Iva"],
            },
        )
    traslados = ET.SubElement(
        ET.SubElement(
            ET.SubElement(raiz, f"{namespace}Impuestos", {"TotalImpuestosTrasladados": snapshot["Totales"]["Iva"]}),
            f"{namespace}Traslados",
        ),
        f"{namespace}Traslado",
        {
            "Impuesto": "002",
            "TipoFactor": "Tasa",
            "TasaOCuota": "0.160000",
            "Importe": snapshot["Totales"]["Iva"],
        },
    )
    if snapshot.get("TimbreFiscalDigital"):
        ET.SubElement(
            raiz,
            f"{namespace}TimbreFiscalDigital",
            {
                key: str(value)
                for key, value in snapshot["TimbreFiscalDigital"].items()
                if value is not None
            },
        )
    ET.SubElement(raiz, f"{namespace}Addenda", {"Advertencia": snapshot["Advertencia"]})
    return ET.tostring(raiz, encoding="unicode", xml_declaration=True)


def _logo_html(es_demo: bool) -> str:
    if es_demo:
        return '<div class="logo">APEX<small>ELITE MOTORSPORT · DEMO</small></div>'
    ruta = _ruta_logo()
    mime = mimetypes.guess_type(ruta.name)[0] or "image/png"
    contenido = base64.b64encode(ruta.read_bytes()).decode("ascii")
    return (
        f'<img src="data:{mime};base64,{contenido}" alt="Logotipo del taller" '
        'style="max-height:80px;max-width:240px">'
    )


def generar_documento_html(snapshot: dict[str, Any]) -> str:
    """Documento HTML imprimible DEMO o pendiente de timbrado real."""
    es_demo = snapshot["Serie"] == "DEMO"
    titulo = "CFDI 4.0 DEMO" if es_demo else "CFDI 4.0"
    logo = _logo_html(es_demo)
    pie_pagina = (
        "Clave de producto/servicio DEMO: 01010101. El contador debe revisar y "
        "sustituir los datos ficticios antes de cualquier timbrado real."
        if es_demo
        else "Documento pendiente de timbrado con PAC."
    )
    conceptos = "".join(
        "<tr>"
        f"<td>{escape(c['Descripcion'])}</td>"
        f"<td class='num'>{escape(c['Cantidad'])}</td>"
        f"<td class='num'>${escape(c['ValorUnitario'])}</td>"
        f"<td class='num'>${escape(c['Descuento'])}</td>"
        f"<td class='num'>${escape(c['Base'])}</td>"
        f"<td class='num'>${escape(c['Iva'])}</td>"
        "</tr>"
        for c in snapshot["Conceptos"]
    )
    emisor = snapshot["Emisor"]
    receptor = snapshot["Receptor"]
    totales = snapshot["Totales"]
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><title>{titulo} {snapshot['Folio']}</title>
<style>
body{{font-family:Arial,sans-serif;color:#172033;max-width:1000px;margin:32px auto;padding:0 24px}}
.demo{{background:#fff3cd;border:2px solid #b7791f;padding:12px;font-weight:bold;text-align:center}}
header{{display:flex;justify-content:space-between;align-items:start;border-bottom:3px solid #172033;padding:20px 0}}
.logo{{font-size:26px;font-weight:900;letter-spacing:2px}} .logo small{{display:block;font-size:11px;letter-spacing:3px}}
.datos{{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin:24px 0}} table{{width:100%;border-collapse:collapse}}
th,td{{padding:8px;border-bottom:1px solid #ccd3dd;text-align:left;font-size:12px}} th{{background:#edf1f7}} .num{{text-align:right}}
.totales{{margin-left:auto;width:330px;margin-top:20px}} .total{{font-size:18px;font-weight:bold}} footer{{margin-top:28px;font-size:11px;color:#556}}
@media print{{.no-print{{display:none}}body{{margin:0}}}}
</style></head><body>
<div class="demo">{escape(snapshot['Advertencia'])}</div>
<header>{logo}
<div><strong>{titulo}</strong><br>Serie: {snapshot['Serie']} · Folio: {snapshot['Folio']}<br>Orden: ORD-{snapshot['OrdenId']:04d}<br>{escape(snapshot['Fecha'])}</div></header>
<button class="no-print" onclick="window.print()">Imprimir / Guardar como PDF</button>
<section class="datos"><div><h3>Emisor</h3><p>{escape(emisor['Nombre'])}<br>RFC: {escape(emisor['Rfc'])}<br>Régimen: {escape(emisor['RegimenFiscal'])}<br>CP: {escape(emisor['CodigoPostal'])}</p></div>
<div><h3>Receptor</h3><p>{escape(receptor['Nombre'])}<br>RFC: {escape(receptor['Rfc'])}<br>Régimen: {escape(receptor['RegimenFiscalReceptor'])}<br>CP: {escape(receptor['DomicilioFiscalReceptor'])}<br>Uso CFDI: {escape(receptor['UsoCFDI'])}</p></div></section>
<p>Forma de pago: {escape(snapshot['FormaPago'])} · Método: {escape(snapshot['MetodoPago'])} · Moneda: MXN</p>
<table><thead><tr><th>Concepto</th><th class="num">Cant.</th><th class="num">Unitario</th><th class="num">Descuento</th><th class="num">Base</th><th class="num">IVA</th></tr></thead><tbody>{conceptos}</tbody></table>
<table class="totales"><tr><td>Piezas</td><td class="num">${totales['Piezas']}</td></tr><tr><td>Mano de obra</td><td class="num">${totales['ManoObra']}</td></tr><tr><td>Subtotal</td><td class="num">${totales['SubTotal']}</td></tr><tr><td>IVA 16%</td><td class="num">${totales['Iva']}</td></tr><tr class="total"><td>Total MXN</td><td class="num">${totales['Total']}</td></tr></table>
<footer>{pie_pagina}</footer>
</body></html>"""
