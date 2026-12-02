import os
import re

def fix_file(filepath, replacements):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original = content
    for old, new in replacements:
        content = content.replace(old, new)
    
    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Fixed: {filepath}")
    else:
        print(f"No changes: {filepath}")

# ============================================================
# Fixes para CampoTexto, CampoSelect, CampoAreaTexto: label -> etiqueta
# ============================================================
component_props_fixes = [
    ('label=', 'etiqueta='),
    ('label={', 'etiqueta={'),
]

# ============================================================
# Fixes para EncabezadoPagina: title -> titulo, description -> descripcion
# ============================================================
encabezado_fixes = [
    ('title=', 'titulo='),
    ('description=', 'descripcion='),
]

# ============================================================
# Fixes para PanelCabecera: title -> titulo, description -> descripcion
# ============================================================
panel_cabecera_fixes = [
    ('title=', 'titulo='),
    ('description=', 'descripcion='),
]

# ============================================================
# Fixes para Boton: quitar size="sm" / size={"sm"}
# ============================================================
boton_fixes = [
    ('size="sm" ', ''),
    ('size={"sm"} ', ''),
    ('size=\'sm\' ', ''),
]

# ============================================================
# Fixes para imports no usados (remover líneas completas)
# ============================================================
unused_imports = [
    # CentroAlertas.tsx
    "  ChevronRight,\n",
    "  Eye,\n",
    "  Filter,\n",
    "  Star,\n",
    "  Users,\n",
    "  Panel,\n",
    # DashboardPremium.tsx
    "  AreaChart,\n",
    "  Area,\n",
    "  LineChart,\n",
    "  Line,\n",
    "  ChevronDown,\n",
    "  Clock,\n",
    "  Gauge,\n",
    "  Truck,\n",
    "  Users,\n",
    "  Wrench,\n",
    # AutosCortesia.tsx
    "  Calendar,\n",
    "  ChevronRight,\n",
    "  MapPin,\n",
    "  User,\n",
    "  Wrench,\n",
    "  Mail,\n",
    # SubirFotos.tsx
    "import { subirFotos } from '../../services/fotos'\n",
]

# ============================================================
# Aplicar fixes a archivos
# ============================================================

files_to_fix = [
    'frontend/src/components/dashboard/CentroAlertas.tsx',
    'frontend/src/pages/dashboard/DashboardPremium.tsx',
    'frontend/src/pages/dashboard/AutosCortesia.tsx',
    'frontend/src/pages/dashboard/Recordatorios.tsx',
    'frontend/src/pages/dashboard/Reportes.tsx',
    'frontend/src/components/fotos/SubirFotos.tsx',
    'frontend/src/pages/dashboard/Ficha360.tsx',
]

# Reemplazos específicos por archivo
specific_fixes = {
    'frontend/src/components/dashboard/CentroAlertas.tsx': [
        # Remover imports no usados
        ("import {\n  AlertTriangle,\n  Bell,\n  Car,\n  ChevronRight,\n  Clock,\n  DollarSign,\n  Eye,\n  Filter,\n  Loader2,\n  Package,\n  Star,\n  Truck,\n  Users,\n  Wrench,\n  X,\n} from 'lucide-react'", 
         "import {\n  AlertTriangle,\n  Bell,\n  Car,\n  Clock,\n  DollarSign,\n  Loader2,\n  Package,\n  Truck,\n  Wrench,\n  X,\n} from 'lucide-react'"),
        # Fix props Boton - remover size
        ('variante="secundario"\n                  size="sm"\n                  onClick={cargar}', 'variante="secundario"\n                  onClick={cargar}'),
        # Fix usuario param no usado
        ('export function CentroAlertas({ usuario }: Props) {', 'export function CentroAlertas({ }: Props) {'),
    ],
    'frontend/src/pages/dashboard/DashboardPremium.tsx': [
        # Remover imports no usados
        ("import {\n  AreaChart,\n  Area,\n  BarChart,\n  Bar,\n  LineChart,\n  Line,\n  PieChart,\n  Pie,\n  Cell,\n  XAxis,\n  YAxis,\n  CartesianGrid,\n  Tooltip,\n  Legend,\n  ResponsiveContainer,\n  ComposedChart,\n} from 'recharts'\nimport {\n  AlertTriangle,\n  Car,\n  ChevronDown,\n  Clock,\n  DollarSign,\n  Download,\n  Gauge,\n  Loader2,\n  Package,\n  Star,\n  Truck,\n  Users,\n  Wrench,\n} from 'lucide-react'",
         "import {\n  BarChart,\n  Bar,\n  PieChart,\n  Pie,\n  Cell,\n  XAxis,\n  YAxis,\n  CartesianGrid,\n  Tooltip,\n  Legend,\n  ResponsiveContainer,\n  ComposedChart,\n} from 'recharts'\nimport {\n  AlertTriangle,\n  Car,\n  DollarSign,\n  Download,\n  Loader2,\n  Package,\n  Star,\n  Truck,\n  Wrench,\n} from 'lucide-react'"),
        # Fix formatearFechaCorta no usado
        ("import { formatearFechaCorta, formatearMoneda } from '../../lib/formato'",
         "import { formatearMoneda } from '../../lib/formato'"),
        # Fix Panel children missing
        ('<Panel className="lg:col-span-2">\n            <ResponsiveContainer', '<Panel className="lg:col-span-2">\n              <ResponsiveContainer'),
        # Fix Tooltip formatter
        ("formatter={(v: number) => [`${v} autos`, '']}", "formatter={(value: number) => [`${value} autos`, '']}"),
    ],
    'frontend/src/pages/dashboard/AutosCortesia.tsx': [
        # Remover imports no usados
        ("import {\n  ArrowLeft,\n  Car,\n  Calendar,\n  ChevronRight,\n  Loader2,\n  MapPin,\n  Plus,\n  RefreshCw,\n  RotateCcw,\n  Truck,\n  User,\n  Wrench,\n  X,\n} from 'lucide-react'",
         "import {\n  ArrowLeft,\n  Car,\n  Loader2,\n  Plus,\n  RefreshCw,\n  RotateCcw,\n  Truck,\n  X,\n} from 'lucide-react'"),
        # Fix EncabezadoPagina props
        ("title=\"Autos de Cortesía\"", "titulo=\"Autos de Cortesía\""),
        ("description=\"Flota del taller y préstamos a clientes VIP\"", "descripcion=\"Flota del taller y préstamos a clientes VIP\""),
        # Fix PanelCabecera props
        ("title={`${auto.marca} ${auto.modelo} ${auto.anio ?? ''}`}", "titulo={`${auto.marca} ${auto.modelo} ${auto.anio ?? ''}`}"),
        ("description={auto.placas}", "descripcion={auto.placas}"),
        ("title={`${prestamo.auto_marca} ${prestamo.auto_modelo} · ${prestamo.auto_placas}`}", "titulo={`${prestamo.auto_marca} ${prestamo.auto_modelo} · ${prestamo.auto_placas}`}"),
        ("description={`Cliente: ${prestamo.cliente_nombre}`}", "descripcion={`Cliente: ${prestamo.cliente_nombre}`}"),
        # Fix CampoTexto/CampoSelect/CampoAreaTexto label -> etiqueta
        # These will be caught by general replacement
        # Fix Boton size
        ('variante="secundario"\n              size="sm"\n              onClick={cargar}', 'variante="secundario"\n              onClick={cargar}'),
        # Fix nuevoAuto anio string -> number
        ("anio: '',", "anio: 0,"),
        ("anio: e.target.value", "anio: Number(e.target.value)"),
        # Fix nuevoPrestamo auto_cortesia_id string -> number
        ("auto_cortesia_id: 0,", "auto_cortesia_id: 0,"),
        ("auto_cortesia_id: autosDisponibles[0].id,", "auto_cortesia_id: autosDisponibles[0].id,"),
        ("auto_cortesia_id: Number(e.target.value)", "auto_cortesia_id: Number(e.target.value)"),
        # Fix nuevoPrestamo cliente_id string -> number
        ("cliente_id: 0,", "cliente_id: 0,"),
        ("cliente_id: Number(e.target.value)", "cliente_id: Number(e.target.value)"),
        # Fix nuevoPrestamo orden_id
        ("orden_id: undefined,", "orden_id: undefined,"),
        ("orden_id: e.target.value ? Number(e.target.value) : undefined", "orden_id: e.target.value ? Number(e.target.value) : undefined"),
        # Fix km_salida
        ("km_salida: 0,", "km_salida: 0,"),
        ("km_salida: Number(e.target.value)", "km_salida: Number(e.target.value)"),
        # Fix devolucion km_regreso
        ("km_regreso: 0,", "km_regreso: 0,"),
        ("km_regreso: Number(e.target.value)", "km_regreso: Number(e.target.value)"),
    ],
    'frontend/src/pages/dashboard/Recordatorios.tsx': [
        # Fix EncabezadoPagina
        ("title=\"Recordatorios y Encuestas\"", "titulo=\"Recordatorios y Encuestas\""),
        ("description=\"Mantenimiento programado y satisfacción del cliente\"", "descripcion=\"Mantenimiento programado y satisfacción del cliente\""),
        # Fix Boton size
        ('variante="secundario"\n              size="sm"\n              onClick={onCumplir}', 'variante="secundario"\n              onClick={onCumplir}'),
        # Fix CampoTexto/CampoSelect/CampoAreaTexto - handled by general
    ],
    'frontend/src/pages/dashboard/Reportes.tsx': [
        # Fix EncabezadoPagina
        ("title=\"Reportes\"", "titulo=\"Reportes\""),
        ("description=\"Exporta a Excel o PDF para la junta con el contador y la aseguradora\"", "descripcion=\"Exporta a Excel o PDF para la junta con el contador y la aseguradora\""),
        # Fix PanelCabecera
        ("title={reporteConfig.label}", "titulo={reporteConfig.label}"),
        ("description={reporteConfig.desc}", "descripcion={reporteConfig.desc}"),
        # Fix Boton size
        ('variante="secundario"\n                    onClick={() => handleExportar(\'excel\')}', 'variante="secundario"\n                    onClick={() => handleExportar(\'excel\')}'),
    ],
    'frontend/src/components/fotos/SubirFotos.tsx': [
        # Remover import no usado
        ("import { subirFotos } from '../../services/fotos'\n", ""),
    ],
    'frontend/src/pages/dashboard/Ficha360.tsx': [
        # Fix EncabezadoPagina
        ("title={esCliente ? 'Ficha 360 Cliente' : 'Ficha 360 Vehículo'}", "titulo={esCliente ? 'Ficha 360 Cliente' : 'Ficha 360 Vehículo'}"),
        ("description={descripcion}", "descripcion={descripcion}"),
        ("actions={", "acciones={"),
    ],
}

# Aplicar fixes generales + específicos
for filepath in files_to_fix:
    if not os.path.exists(filepath):
        print(f"NOT FOUND: {filepath}")
        continue
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original = content
    
    # General fixes
    for old, new in component_props_fixes:
        content = content.replace(old, new)
    for old, new in encabezado_fixes:
        content = content.replace(old, new)
    for old, new in panel_cabecera_fixes:
        content = content.replace(old, new)
    for old, new in boton_fixes:
        content = content.replace(old, new)
    
    # Specific fixes
    if filepath in specific_fixes:
        for old, new in specific_fixes[filepath]:
            content = content.replace(old, new)
    
    # Remover imports no usados
    for imp in unused_imports:
        content = content.replace(imp, '')
    
    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Fixed: {filepath}")
    else:
        print(f"No changes: {filepath}")

print("\nDone!")