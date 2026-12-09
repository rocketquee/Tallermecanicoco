#!/usr/bin/env python3
"""
Generador de PDF para Manuales Técnicos Apex Elite Motorsport.

Lee un archivo HTML y exporta a PDF usando WeasyPrint (mejor calidad)
con fallback a pdfkit + wkhtmltopdf.

Uso:
    python generar_manual.py --input docs/presentacion-final/manual-base-de-datos-completo.html \
                             --output docs/presentacion-final/manual-base-de-datos-completo.pdf

Requisitos:
    pip install weasyprint        # Recomendado (mejor CSS, @page, flex, grid)
    # O fallback:
    pip install pdfkit            # Requiere wkhtmltopdf: https://wkhtmltopdf.org/downloads.html

En Windows, WeasyPrint requiere GTK3:
    MSYS2: pacman -S mingw-w64-x86_64-gtk3 mingw-w64-x86_64-gobject-introspection
"""

from pathlib import Path
import sys
import argparse


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Genera PDF desde HTML para manuales Apex Elite Motorsport",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  python generar_manual.py \\
    --input docs/presentacion-final/manual-base-de-datos-completo.html \\
    --output docs/presentacion-final/manual-base-de-datos-completo.pdf

  python generar_manual.py -i manual-tecnico.html -o manual-tecnico.pdf
        """
    )
    parser.add_argument(
        "-i", "--input",
        type=Path,
        default=Path("docs/presentacion-final/manual-tecnico.html"),
        help="Ruta al archivo HTML de entrada (default: manual-tecnico.html)"
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=Path("docs/presentacion-final/manual-tecnico.pdf"),
        help="Ruta al archivo PDF de salida (default: manual-tecnico.pdf)"
    )
    parser.add_argument(
        "--engine",
        choices=["auto", "weasyprint", "pdfkit"],
        default="auto",
        help="Motor de renderizado (default: auto = weasyprint -> pdfkit)"
    )
    return parser.parse_args()


def check_weasyprint() -> bool:
    """Verifica si weasyprint está disponible."""
    try:
        import weasyprint
        return True
    except ImportError:
        return False


def check_gtk() -> bool:
    """Verifica si GTK está disponible (requerido por WeasyPrint en Windows)."""
    try:
        import gi
        gi.require_version('Gtk', '3.0')
        from gi.repository import Gtk
        return True
    except Exception:
        return False


def generate_with_weasyprint(html_path: Path, pdf_path: Path) -> bool:
    """Genera PDF usando WeasyPrint (mejor calidad, soporta CSS moderno)."""
    try:
        from weasyprint import HTML, CSS
        from weasyprint.text.fonts import FontConfiguration

        print(f"📖 Leyendo HTML: {html_path}")
        if not html_path.exists():
            print(f"❌ No existe el archivo HTML: {html_path}")
            return False

        font_config = FontConfiguration()

        # CSS adicional para impresión (forzar fondo blanco, ajustar márgenes)
        print_css = CSS(string='''
            @page {
                size: A4;
                margin: 15mm 15mm 15mm 15mm;
                @bottom-center {
                    content: "Apex Elite Motorsport — Manual Técnico v1.0 — Página " counter(page);
                    font-size: 9px;
                    color: #666;
                }
            }
            body {
                background: white !important;
                color: #111 !important;
                font-size: 11px;
            }
            .panel {
                background: #f8f8f8 !important;
                border-color: #ddd !important;
                box-shadow: none !important;
                break-inside: avoid;
                page-break-inside: avoid;
            }
            .bg-surface { background: white !important; }
            .bg-panel { background: #f8f8f8 !important; }
            .border-line { border-color: #ddd !important; }
            .text-foreground { color: #111 !important; }
            .text-muted { color: #444 !important; }
            .text-faint { color: #666 !important; }
            .accent-text { color: #b45309 !important; }
            .badge { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
            .no-print { display: none !important; }
            .sidebar, .sidebar-toggle, .overlay { display: none !important; }
            mermaid { page-break-inside: avoid; }
            pre.code-block { page-break-inside: avoid; }
            h2, h3, h4 { page-break-after: avoid; }
            table { page-break-inside: avoid; }
        ''', font_config=font_config)

        html = HTML(filename=str(html_path))
        print(f"🔄 Generando PDF con WeasyPrint...")
        html.write_pdf(
            target=str(pdf_path),
            stylesheets=[print_css],
            font_config=font_config,
            optimize_size=('fonts', 'images'),
        )

        size_mb = pdf_path.stat().st_size / (1024 * 1024)
        print(f"✅ PDF generado: {pdf_path} ({size_mb:.2f} MB)")
        return True

    except Exception as e:
        print(f"❌ Error con WeasyPrint: {e}")
        return False


def generate_with_pdfkit(html_path: Path, pdf_path: Path) -> bool:
    """Fallback: genera PDF usando pdfkit + wkhtmltopdf."""
    try:
        import pdfkit

        print(f"📖 Leyendo HTML: {html_path}")
        if not html_path.exists():
            print(f"❌ No existe el archivo HTML: {html_path}")
            return False

        options = {
            'page-size': 'A4',
            'margin-top': '15mm',
            'margin-right': '15mm',
            'margin-bottom': '15mm',
            'margin-left': '15mm',
            'encoding': 'UTF-8',
            'enable-local-file-access': None,
            'print-media-type': None,
            'disable-smart-shrinking': None,
            'footer-center': 'Apex Elite Motorsport — Manual Técnico v1.0 — Página [page]',
            'footer-font-size': '9',
            'footer-spacing': '5',
        }

        print(f"🔄 Generando PDF con pdfkit (wkhtmltopdf)...")
        pdfkit.from_file(str(html_path), str(pdf_path), options=options)

        size_mb = pdf_path.stat().st_size / (1024 * 1024)
        print(f"✅ PDF generado: {pdf_path} ({size_mb:.2f} MB)")
        return True

    except OSError as e:
        if "wkhtmltopdf" in str(e).lower():
            print("❌ wkhtmltopdf no está instalado o no está en PATH.")
            print("   Instalar: https://wkhtmltopdf.org/downloads.html")
        else:
            print(f"❌ Error con pdfkit: {e}")
        return False
    except Exception as e:
        print(f"❌ Error con pdfkit: {e}")
        return False


def main():
    args = parse_args()

    print("=" * 60)
    print("  GENERADOR DE MANUAL TÉCNICO - APEX ELITE MOTORSPORT")
    print("=" * 60)
    print(f"📄 Entrada:  {args.input}")
    print(f"📄 Salida:   {args.output}")
    print(f"⚙️  Motor:   {args.engine}")
    print("-" * 60)

    # Resolver rutas relativas al directorio del script
    project_root = Path(__file__).parent
    html_path = args.input if args.input.is_absolute() else (project_root / args.input)
    pdf_path = args.output if args.output.is_absolute() else (project_root / args.output)

    # Asegurar directorio de salida
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    if not html_path.exists():
        print(f"❌ No se encontró el HTML en: {html_path}")
        sys.exit(1)

    # Determinar motor
    use_weasyprint = False
    if args.engine == "weasyprint":
        use_weasyprint = True
    elif args.engine == "pdfkit":
        use_weasyprint = False
    else:  # auto
        if check_weasyprint():
            if check_gtk():
                use_weasyprint = True
            else:
                print("⚠️ WeasyPrint detectado pero GTK3 no disponible (requerido en Windows)")
                print("   Instalar: https://weasyprint.readthedocs.io/en/latest/first_steps.html#windows")
        else:
            print("⚠️ WeasyPrint no instalado")

    # Intentar generación
    success = False
    if use_weasyprint:
        print("🔧 Usando WeasyPrint (motor preferido)")
        success = generate_with_weasyprint(html_path, pdf_path)
        if not success:
            print("⚠️ WeasyPrint falló, intentando pdfkit...")
    else:
        print("🔧 Usando pdfkit (fallback)")

    if not success:
        success = generate_with_pdfkit(html_path, pdf_path)

    if success:
        print("\n" + "=" * 60)
        print("  ✅ GENERACIÓN EXITOSA")
        print("=" * 60)
        sys.exit(0)

    # Si todo falla
    print("\n❌ No se pudo generar el PDF.")
    print("\nSoluciones:")
    print("  1. Instalar WeasyPrint + GTK3 (recomendado para mejor calidad):")
    print("     pip install weasyprint")
    print("     # Windows: https://weasyprint.readthedocs.io/en/latest/first_steps.html#windows")
    print("  2. O instalar pdfkit + wkhtmltopdf:")
    print("     pip install pdfkit")
    print("     # Descargar wkhtmltopdf: https://wkhtmltopdf.org/downloads.html")
    print("  3. En WSL2/Linux/Docker funciona out-of-the-box.")
    sys.exit(1)


if __name__ == "__main__":
    main()