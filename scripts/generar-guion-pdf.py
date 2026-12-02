# -*- coding: utf-8 -*-
"""Genera docs/guion-entrevista.pdf a partir de docs/guion-entrevista.md.

Diseño profesional con ReportLab: portada, titulos H1/H2, texto justificado,
saltos de pagina entre las 4 personas y pie de pagina con numeracion.

Uso:
    python scripts/generar-guion-pdf.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
)

RAIZ = Path(__file__).resolve().parents[1]
ENTRADA = RAIZ / "docs" / "guion-entrevista.md"
SALIDA = RAIZ / "docs" / "guion-entrevista.pdf"

# ---------------------------------------------------------------------------
# Colores y diseno
# ---------------------------------------------------------------------------
AZUL = colors.HexColor("#1b2a41")
AZUL_CLARO = colors.HexColor("#2f4a6d")
ORO = colors.HexColor("#9a7b2f")
GRIS = colors.HexColor("#5b6675")
TINTA = colors.HexColor("#1c2430")
LINEA = colors.HexColor("#c8d0da")
FONDO_TABLA = colors.HexColor("#eef2f7")

ANCHO_UTIL = 166 * mm

# ---------------------------------------------------------------------------
# Fuentes
# ---------------------------------------------------------------------------
def registrar_fuentes() -> None:
    familias = {
        "Times": ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf"),
        "Arial": ("arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf"),
        "Courier": ("cour.ttf", "courbd.ttf", "couri.ttf", "courbi.ttf"),
    }
    carpeta = Path(r"C:\Windows\Fonts")
    for familia, (n, ne, c, nc) in familias.items():
        rutas = [carpeta / n, carpeta / ne, carpeta / c, carpeta / nc]
        if not all(r.exists() for r in rutas):
            continue
        pdfmetrics.registerFont(TTFont(familia, str(rutas[0])))
        pdfmetrics.registerFont(TTFont(f"{familia}-Bold", str(rutas[1])))
        pdfmetrics.registerFont(TTFont(f"{familia}-Italic", str(rutas[2])))
        pdfmetrics.registerFont(TTFont(f"{familia}-BoldItalic", str(rutas[3])))

registrar_fuentes()

SERIF = "Times" if "Times" in pdfmetrics.getRegisteredFontNames() else "Times-Roman"
SANS = "Arial" if "Arial" in pdfmetrics.getRegisteredFontNames() else "Helvetica"
MONO = "Courier" if "Courier" in pdfmetrics.getRegisteredFontNames() else "Courier"
SERIF_BOLD = f"{SERIF}-Bold" if SERIF == "Times" else "Times-Bold"
SANS_BOLD = f"{SANS}-Bold" if SANS == "Arial" else "Helvetica-Bold"

# ---------------------------------------------------------------------------
# Estilos de parrafo
# ---------------------------------------------------------------------------
E = {}

E["cuerpo"] = ParagraphStyle(
    "cuerpo", fontName=SERIF, fontSize=10.6, leading=15.4,
    alignment=TA_JUSTIFY, textColor=TINTA, spaceAfter=5.2,
)
E["H1"] = ParagraphStyle(
    "H1", fontName=SANS_BOLD, fontSize=20, leading=24,
    textColor=AZUL, spaceBefore=6, spaceAfter=4, alignment=TA_LEFT,
)
E["H2"] = ParagraphStyle(
    "H2", fontName=SANS_BOLD, fontSize=14, leading=18,
    textColor=AZUL_CLARO, spaceBefore=12, spaceAfter=4, alignment=TA_LEFT,
)
E["H3"] = ParagraphStyle(
    "H3", fontName=SANS_BOLD, fontSize=11.5, leading=15,
    textColor=AZUL_CLARO, spaceBefore=10, spaceAfter=3, alignment=TA_LEFT,
)
E["lista"] = ParagraphStyle(
    "lista", parent=E["cuerpo"], leftIndent=16, bulletIndent=4,
    spaceAfter=2.6, bulletFontName=SERIF, bulletFontSize=10.6,
)
E["cita"] = ParagraphStyle(
    "cita", parent=E["cuerpo"], fontSize=9.9, leading=14,
    textColor=colors.HexColor("#3a4553"), leftIndent=14,
)
E["codigo"] = ParagraphStyle(
    "codigo", fontName=MONO, fontSize=7.8, leading=10,
    textColor=TINTA, leftIndent=11, rightIndent=4,
)
E["celda"] = ParagraphStyle(
    "celda", fontName=SANS, fontSize=8.3, leading=10.6, textColor=TINTA,
)
E["celda_c"] = ParagraphStyle("celda_c", parent=E["celda"], alignment=TA_CENTER)
E["cabecera"] = ParagraphStyle(
    "cabecera", fontName=SANS_BOLD, fontSize=8.3, leading=10.6,
    textColor=AZUL,
)
E["cabecera_c"] = ParagraphStyle("cabecera_c", parent=E["cabecera"], alignment=TA_CENTER)

E["titulo_portada"] = ParagraphStyle(
    "titulo_portada", fontName=SANS_BOLD, fontSize=36, leading=44,
    alignment=TA_CENTER, textColor=AZUL,
)
E["subtitulo_portada"] = ParagraphStyle(
    "subtitulo_portada", fontName=SANS, fontSize=14, leading=20,
    alignment=TA_CENTER, textColor=AZUL_CLARO,
)
E["tipo_portada"] = ParagraphStyle(
    "tipo_portada", fontName=SANS_BOLD, fontSize=11, leading=15,
    alignment=TA_CENTER, textColor=TINTA,
)
E["etiqueta_portada"] = ParagraphStyle(
    "etiqueta_portada", fontName=SANS_BOLD, fontSize=8, leading=12,
    alignment=TA_CENTER, textColor=ORO,
)
E["autor_portada"] = ParagraphStyle(
    "autor_portada", fontName=SERIF, fontSize=10.8, leading=15,
    alignment=TA_CENTER, textColor=TINTA,
)
E["pie_portada"] = ParagraphStyle(
    "pie_portada", fontName=SANS, fontSize=8.4, leading=12,
    alignment=TA_CENTER, textColor=GRIS,
)

# ---------------------------------------------------------------------------
# Utilidades inline y tablas
# ---------------------------------------------------------------------------
def inline(texto: str, codigo: float = 9.2) -> str:
    t = texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(
        r"`([^`]+)`",
        lambda m: f'<font face="{MONO}" size="{codigo}" color="#1b2a41">{m.group(1)}</font>',
        t,
    )
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", t)
    return t

def ancho_mixto(texto: str, codigo: float = 8.0) -> float:
    total = 0.0
    for parte in re.split(r"(`[^`]+`)", texto):
        if not parte:
            continue
        if len(parte) > 1 and parte.startswith("`") and parte.endswith("`"):
            total += pdfmetrics.stringWidth(parte[1:-1], MONO, codigo)
        else:
            total += pdfmetrics.stringWidth(
                parte.replace("**", "").replace("*", ""), SANS, 8.1
            )
    return total

def construir_tabla(filas, disponible=ANCHO_UTIL):
    cabecera = [c.strip() for c in filas[0].strip().strip("|").split("|")]
    alineaciones = ["left"] * len(cabecera)
    cuerpo = filas[1:]
    if len(filas) > 1 and re.match(r"^[\s|:\-]+$", filas[1]):
        alineaciones = []
        for c in filas[1].strip().strip("|").split("|"):
            c = c.strip()
            if c.startswith(":") and c.endswith(":"):
                alineaciones.append("center")
            elif c.endswith(":"):
                alineaciones.append("right")
            else:
                alineaciones.append("left")
        cuerpo = filas[2:]

    datos = []
    for fila in cuerpo:
        celdas = [c.strip() for c in fila.strip().strip("|").split("|")]
        if len(celdas) < len(cabecera):
            celdas += [""] * (len(cabecera) - len(celdas))
        datos.append(celdas[: len(cabecera)])
    if not datos:
        return None

    estilos = {"left": E["celda"], "center": E["celda_c"], "right": E["celda"]}
    estilos_cab = {
        "left": E["cabecera"], "center": E["cabecera_c"], "right": E["cabecera"],
    }

    tabla_datos = [
        [Paragraph(inline(t, codigo=8.0), estilos_cab[alineaciones[i]]) for i, t in enumerate(cabecera)]
    ]
    for fila in datos:
        tabla_datos.append(
            [Paragraph(inline(t, codigo=8.0), estilos[alineaciones[i]]) for i, t in enumerate(fila)]
        )

    anchos = _anchos_columnas([cabecera] + datos, disponible)
    from reportlab.platypus import LongTable, TableStyle
    tabla = LongTable(
        tabla_datos, colWidths=anchos, repeatRows=1, hAlign="LEFT",
        splitByRow=1, splitInRow=0,
    )
    estilos_tabla = [
        ("BACKGROUND", (0, 0), (-1, 0), FONDO_TABLA),
        ("GRID", (0, 0), (-1, -1), 0.5, LINEA),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3.4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3.4),
        ("TOPPADDING", (0, 0), (-1, -1), 2.8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.8),
    ]
    for indice in range(1, len(tabla_datos)):
        if indice % 2 == 0:
            estilos_tabla.append(("BACKGROUND", (0, indice), (-1, indice), colors.HexColor("#fafbfc")))
    tabla.setStyle(TableStyle(estilos_tabla))
    return tabla

def _anchos_columnas(datos, disponible=ANCHO_UTIL):
    columnas = len(datos[0])
    deseado = []
    minimo = []
    for c in range(columnas):
        textos = [f[c] for f in datos if c < len(f)]
        medido = 0.0
        token = 0.0
        for texto in textos:
            medido = max(medido, ancho_mixto(texto))
            for palabra in re.split(r"\s+", texto):
                token = max(token, ancho_mixto(palabra))
        deseado.append(min(medido + 8, (0.45 if columnas <= 3 else 0.32) * disponible))
        minimo.append(min(token + 9, 0.45 * disponible))

    total = sum(deseado) or 1
    anchos = [disponible * d / total for d in deseado]

    for _ in range(8):
        deficit = sum(max(0.0, minimo[c] - anchos[c]) for c in range(columnas))
        if deficit < 0.5:
            break
        donantes = [c for c in range(columnas) if anchos[c] > minimo[c] + 0.5]
        holgura = sum(anchos[c] - minimo[c] for c in donantes)
        if holgura <= 0.5:
            break
        for c in range(columnas):
            if anchos[c] < minimo[c]:
                anchos[c] = minimo[c]
            elif c in donantes:
                anchos[c] -= min(
                    anchos[c] - minimo[c], deficit * (anchos[c] - minimo[c]) / holgura
                )

    factor = disponible / sum(anchos)
    return [a * factor for a in anchos]


# ---------------------------------------------------------------------------
# Parser de bloques Markdown
# ---------------------------------------------------------------------------
def es_inicio_de_bloque(linea: str) -> bool:
    s = linea.strip()
    return bool(
        re.match(r"^(#{1,4}\s|```|\||>|<!--|---$)", s)
        or re.match(r"^([-*+]|\d+[.)])\s", s)
    )


def bloques(texto: str):
    lineas = texto.split("\n")
    i = 0
    while i < len(lineas):
        s = lineas[i].strip()
        if not s:
            i += 1
            continue
        if s.startswith("<!--"):
            if "salto-de-pagina" in s:
                yield ("salto", None)
            i += 1
            continue
        if re.match(r"^-{3,}$", s):
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            yield (f"h{len(m.group(1))}", m.group(2).strip())
            i += 1
            continue
        if s.startswith("```"):
            idioma = s[3:].strip()
            i += 1
            codigo = []
            while i < len(lineas) and not lineas[i].strip().startswith("```"):
                codigo.append(lineas[i])
                i += 1
            i += 1
            yield ("codigo", (idioma, codigo))
            continue
        if s.startswith(">"):
            partes = []
            while i < len(lineas) and lineas[i].strip().startswith(">"):
                partes.append(lineas[i].strip().lstrip(">").strip())
                i += 1
            yield ("cita", " ".join(partes))
            continue
        if s.startswith("|"):
            filas = []
            while i < len(lineas) and lineas[i].strip().startswith("|"):
                filas.append(lineas[i].strip())
                i += 1
            yield ("tabla", filas)
            continue
        m = re.match(r"^([-*+]|\d+[.)])\s+(.*)$", s)
        if m:
            items = []
            while i < len(lineas):
                mm_ = re.match(r"^([-*+]|\d+[.)])\s+(.*)$", lineas[i].strip())
                if mm_:
                    items.append([mm_.group(1), mm_.group(2).strip()])
                    i += 1
                elif lineas[i].strip() and not es_inicio_de_bloque(lineas[i]) and items:
                    items[-1][1] += " " + lineas[i].strip()
                    i += 1
                elif not lineas[i].strip():
                    break
                else:
                    break
            yield ("lista", items)
            continue

        parrafo = [s]
        i += 1
        while i < len(lineas):
            siguiente = lineas[i]
            if not siguiente.strip() or es_inicio_de_bloque(siguiente):
                break
            parrafo.append(siguiente.strip())
            i += 1
        yield ("parrafo", " ".join(parrafo))


# ---------------------------------------------------------------------------
# Documento con plantillas de pagina
# ---------------------------------------------------------------------------
class GuionDoc(BaseDocTemplate):
    def __init__(self, ruta, **kw):
        super().__init__(str(ruta), pagesize=A4, **kw)
        portada = Frame(30 * mm, 40 * mm, 150 * mm, 205 * mm, id="portada", showBoundary=0)
        cuerpo = Frame(22 * mm, 22 * mm, 166 * mm, 253 * mm, id="cuerpo", showBoundary=0)
        self.addPageTemplates([
            PageTemplate(id="portada", frames=[portada], onPage=self.decorar_portada),
            PageTemplate(id="cuerpo", frames=[cuerpo], onPage=self.decorar_pagina),
        ])

    def decorar_portada(self, lienzo, doc):
        ancho, alto = A4
        lienzo.saveState()
        lienzo.setFillColor(AZUL)
        lienzo.rect(0, alto - 17 * mm, ancho, 17 * mm, stroke=0, fill=1)
        lienzo.setStrokeColor(colors.Color(0.60, 0.48, 0.18, alpha=0.55))
        lienzo.setLineWidth(0.8)
        lienzo.rect(18 * mm, 26 * mm, ancho - 36 * mm, alto - 52 * mm, stroke=1, fill=0)
        lienzo.setFillColor(GRIS)
        lienzo.setFont(SANS, 8.2)
        lienzo.drawCentredString(
            ancho / 2, 17 * mm, "Apex Elite Motorsport · Guion de entrevista · 2026"
        )
        lienzo.restoreState()

    def decorar_pagina(self, lienzo, doc):
        ancho, _ = A4
        lienzo.saveState()
        lienzo.setStrokeColor(ORO)
        lienzo.setLineWidth(0.5)
        lienzo.line(22 * mm, 16 * mm, ancho - 22 * mm, 16 * mm)
        lienzo.setFillColor(GRIS)
        lienzo.setFont(SANS, 7.6)
        lienzo.drawString(22 * mm, 11 * mm, "Apex Elite Motorsport · Guion de presentacion")
        lienzo.drawRightString(ancho - 22 * mm, 11 * mm, f"Pagina {doc.page}")
        lienzo.restoreState()


# ---------------------------------------------------------------------------
# Construccion de la historia
# ---------------------------------------------------------------------------
def armar_historia(markdown_texto: str):
    lineas = markdown_texto.split("\n")
    titulo = "Apex Elite Motorsport"
    subtitulo = ""
    resto = []
    i = 0
    while i < len(lineas):
        linea = lineas[i]
        if i == 0 and linea.startswith("# "):
            titulo = linea[2:].strip()
            i += 1
            continue
        resto.append(linea)
        i += 1
    cuerpo = "\n".join(resto)

    historia = []

    # ---- Portada ----
    historia.append(Spacer(1, 30 * mm))
    historia.append(Paragraph(titulo, E["titulo_portada"]))
    historia.append(Spacer(1, 8 * mm))
    historia.append(HRFlowable(width="40%", thickness=2.2, color=ORO, hAlign="CENTER"))
    historia.append(Spacer(1, 8 * mm))
    historia.append(Paragraph("Guion de Presentacion para Entrevista", E["subtitulo_portada"]))
    historia.append(Spacer(1, 4 * mm))
    historia.append(Paragraph("Sistema de gestion para taller de autos de lujo", E["tipo_portada"]))
    historia.append(Spacer(1, 18 * mm))
    historia.append(HRFlowable(width="20%", thickness=0.8, color=ORO, hAlign="CENTER"))
    historia.append(Spacer(1, 6 * mm))
    historia.append(Paragraph("EQUIPO DE PRESENTACION", E["etiqueta_portada"]))
    historia.append(Spacer(1, 3 * mm))
    for persona in ["Persona 1 - Introduccion y Arquitectura",
                    "Persona 2 - Base de Datos e Ingenieria Inversa",
                    "Persona 3 - Flujo de Usuario y Roles",
                    "Persona 4 - Demostracion Final y Cierre"]:
        historia.append(Paragraph(persona, E["autor_portada"]))
    historia.append(Spacer(1, 18 * mm))
    historia.append(Paragraph("Apex Elite Motorsport", E["pie_portada"]))
    historia.append(Paragraph("Taller de autos de lujo · Diseno de BD", E["pie_portada"]))
    historia.append(NextPageTemplate("cuerpo"))
    historia.append(PageBreak())

    # ---- Cuerpo ----
    for tipo, contenido in bloques(cuerpo):
        if tipo == "h2":
            if contenido.startswith(("1.", "2.", "3.", "4.")):
                historia.append(PageBreak())
            historia.append(Paragraph(inline(contenido), E["H2"]))
            historia.append(Spacer(1, 4))
            historia.append(HRFlowable(width="100%", thickness=1.1, color=ORO, spaceAfter=6))
        elif tipo == "h3":
            historia.append(Paragraph(inline(contenido), E["H3"]))
        elif tipo == "h4":
            historia.append(Paragraph(inline(contenido), E["H4"]))
        elif tipo == "parrafo":
            historia.append(Paragraph(inline(contenido), E["cuerpo"]))
        elif tipo == "lista":
            for marca, texto in contenido:
                vineta = "\u2022"
                if re.match(r"^\d+[.)]$", marca):
                    vineta = marca
                historia.append(Paragraph(inline(texto), E["lista"], bulletText=vineta))
            historia.append(Spacer(1, 3))
        elif tipo == "tabla":
            tabla = construir_tabla(contenido)
            if tabla is not None:
                historia.append(Spacer(1, 2.5))
                historia.append(tabla)
                historia.append(Spacer(1, 5.5))
        elif tipo == "codigo":
            historia.append(Spacer(1, 2))
            from reportlab.platypus import Preformatted
            payload = contenido[1]
            if isinstance(payload, tuple) and len(payload) == 2:
                _lineas = payload[1]
            else:
                _lineas = payload if isinstance(payload, list) else [str(payload)]
            texto_codigo = "\n".join(_lineas) if _lineas else " "
            historia.append(Preformatted(texto_codigo, E["codigo"]))
            historia.append(Spacer(1, 6))
        elif tipo == "cita":
            historia.append(Spacer(1, 2))
            historia.append(Paragraph(inline(contenido), E["cita"]))
            historia.append(Spacer(1, 6))
        elif tipo == "salto":
            historia.append(PageBreak())

    return historia


# ---------------------------------------------------------------------------
# Construccion final
# ---------------------------------------------------------------------------
def construir(destino: Path, markdown_texto: str) -> int:
    doc = GuionDoc(
        destino,
        leftMargin=22 * mm,
        rightMargin=22 * mm,
        topMargin=22 * mm,
        bottomMargin=22 * mm,
        title="Apex Elite Motorsport — Guion de entrevista",
        author="Equipo Apex Elite Motorsport",
        subject="Guion de presentacion para entrevista del sistema de gestion de taller",
        keywords="Apex Elite Motorsport, guion, entrevista, taller, automotor, PostgreSQL, FastAPI, React",
        creator="Apex Elite Motorsport",
        producer="ReportLab",
    )
    doc.multiBuild(armar_historia(markdown_texto))
    return doc.page


def main() -> int:
    if not ENTRADA.exists():
        print(f"No existe el archivo de entrada: {ENTRADA}")
        return 1

    markdown_texto = ENTRADA.read_text(encoding="utf-8")
    SALIDA.parent.mkdir(parents=True, exist_ok=True)

    paginas = construir(SALIDA, markdown_texto)
    print(f"PDF generado: {SALIDA}")
    print(f"  Paginas: {paginas}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
