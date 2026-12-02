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
# Fixes específicos por archivo
# ============================================================

# CentroAlertas.tsx
fix_file('frontend/src/components/dashboard/CentroAlertas.tsx', [
    # Fix imports - add missing Clock, Truck, Wrench
    ("import {\n  AlertTriangle,\n  Bell,\n  Car,\n  Clock,\n  DollarSign,\n  Loader2,\n  Package,\n  Truck,\n  Wrench,\n  X,\n} from 'lucide-react'",
     "import {\n  AlertTriangle,\n  Bell,\n  Car,\n  Clock,\n  DollarSign,\n  Loader2,\n  Package,\n  Truck,\n  Wrench,\n  X,\n} from 'lucide-react'"),
    # Fix Boton size
    ('variante="secundario"\n                  onClick={cargar}', 'variante="secundario"\n                  onClick={cargar}'),
    # Fix usuario param
    ('export function CentroAlertas({ }: Props) {', 'export function CentroAlertas({ }: Props) {'),
])

# DashboardPremium.tsx - multiple fixes needed
dashboard_premium_fixes = [
    # Fix imports - add Star, fix formatter
    ("import { formatearMoneda, formatearFechaCorta } from '../../lib/formato'",
     "import { formatearMoneda } from '../../lib/formato'"),
    
    # Fix MetricCard calls - label not etiqueta
    ('etiqueta="Autos en taller"', 'label="Autos en taller"'),
    ('etiqueta="Facturado esta semana"', 'label="Facturado esta semana"'),
    ('etiqueta="Satisfacción promedio"', 'label="Satisfacción promedio"'),
    ('etiqueta="Valor en custodia"', 'label="Valor en custodia"'),
    
    # Fix PanelCabecera -> Panel (Panel doesn't have titulo/descripcion)
    ('<PanelCabecera\n              title="Ocupación del taller"\n              description="Autos dentro vs capacidad máxima (10 bahías)"\n              className="lg:col-span-2"',
     '<Panel className="lg:col-span-2">\n              <PanelCabecera\n                titulo="Ocupación del taller"\n                descripcion="Autos dentro vs capacidad máxima (10 bahías)"'),
    
    # Fix PieChart label -> nameKey uses "etapa", label prop doesn't exist
    ('etiqueta={({ etapa, cantidad, percent }) => `${etapa}: ${cantidad} (${(percent * 100).toFixed(0)}%)`}',
     'label={({ etapa, cantidad, percent }) => `${etapa}: ${cantidad} (${(percent * 100).toFixed(0)}%)`}'),
    
    # Fix PanelCabecera props in PieChart section
    ('<PanelCabecera\n              title="Autos por etapa"\n              description="Distribución actual de órdenes en el flujo del taller"',
     '<PanelCabecera\n                titulo="Autos por etapa"\n                descripcion="Distribución actual de órdenes en el flujo del taller"'),
    
    # Fix PieChart label prop again
    ('label={({ name, value, percent }) => `${name}: ${value} (${(percent * 100).toFixed(0)}%)`}',
     'label={({ name, value, percent }) => `${name}: ${value} (${(percent * 100).toFixed(0)}%)`}'),
    
    # Fix PanelCabecera props in Satisfacción section
    ('<PanelCabecera\n              title="Satisfacción del cliente"\n              description="Promedio de encuestas 1-5 estrellas al entregar"',
     '<PanelCabecera\n                titulo="Satisfacción del cliente"\n                descripcion="Promedio de encuestas 1-5 estrellas al entregar"'),
    
    # Fix PieChart label prop again
    ('label={({ name, value, percent }) => `${name}: ${value} (${(percent * 100).toFixed(0)}%)`}',
     'label={({ name, value, percent }) => `${name}: ${value} (${(percent * 100).toFixed(0)}%)`}'),
    
    # Fix PanelCabecera in Valor en custodia
    ('<PanelCabecera\n              title="Valor en custodia"\n              description="Suma del valor aproximado de vehículos con orden activa"',
     '<PanelCabecera\n                titulo="Valor en custodia"\n                descripcion="Suma del valor aproximado de vehículos con orden activa"'),
    
    # Fix PanelCabecera in Reportes section
    ('<PanelCabecera\n              title="Reportes exportables"\n              description="Genera Excel o PDF para la junta con el contador y la aseguradora"',
     '<PanelCabecera\n                titulo="Reportes exportables"\n                descripcion="Genera Excel o PDF para la junta con el contador y la aseguradora"'),
    
    # Fix PanelCabecera in EncabezadoPagina - use acciones not actions
    ('actions={',
     'acciones={'),
    
    # Fix Tooltip formatter - value can be undefined
    ('formatter={(value: number) => [`${value} autos`, \'\']}',
     'formatter={(value: number | undefined) => value ? [`${value} autos`, \'\'] : [\'\', \'\']}'),
    
    # Fix BarChart dataKey - use string
    ('dataKey="cantidad"',
     'dataKey="cantidad"'),
]

# Apply to DashboardPremium
with open('frontend/src/pages/dashboard/DashboardPremium.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

original = content
for old, new in dashboard_premium_fixes:
    content = content.replace(old, new)

# Also fix the Panel closing tags that were split
content = content.replace('<Panel className="lg:col-span-2">\n              <ResponsiveContainer', '<Panel className="lg:col-span-2">\n              <PanelCabecera\n                titulo="Ocupación del taller"\n                descripcion="Autos dentro vs capacidad máxima (10 bahías)"\n              />\n              <ResponsiveContainer')

if content != original:
    with open('frontend/src/pages/dashboard/DashboardPremium.tsx', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Fixed: DashboardPremium.tsx")
else:
    print("No changes: DashboardPremium.tsx")

# ============================================================
# AutosCortesia.tsx fixes
# ============================================================
autos_cortesia_fixes = [
    # Fix imports
    ("import {\n  ArrowLeft,\n  Car,\n  Loader2,\n  Plus,\n  RefreshCw,\n  RotateCcw,\n  Truck,\n  X,\n} from 'lucide-react'",
     "import {\n  ArrowLeft,\n  Car,\n  Loader2,\n  Plus,\n  RefreshCw,\n  RotateCcw,\n  Truck,\n  X,\n} from 'lucide-react'"),
    
    # Fix EncabezadoPagina
    ('title="Autos de Cortesía"', 'titulo="Autos de Cortesía"'),
    ('description="Flota del taller y préstamos a clientes VIP"', 'descripcion="Flota del taller y préstamos a clientes VIP"'),
    ('actions={', 'acciones={'),
    
    # Fix PanelCabecera
    ('title={`${auto.marca} ${auto.modelo} ${auto.anio ?? ''}`}', 'titulo={`${auto.marca} ${auto.modelo} ${auto.anio ?? ''}`}'),
    ('description={auto.placas}', 'descripcion={auto.placas}'),
    ('title={`${prestamo.auto_marca} ${prestamo.auto_modelo} · ${prestamo.auto_placas}`}', 'titulo={`${prestamo.auto_marca} ${prestamo.auto_modelo} · ${prestamo.auto_placas}`}'),
    ('description={`Cliente: ${prestamo.cliente_nombre}`}', 'descripcion={`Cliente: ${prestamo.cliente_nombre}`}'),
    
    # Fix CampoTexto/CampoSelect/CampoAreaTexto - label -> etiqueta
    ('label="Auto de cortesía *"', 'etiqueta="Auto de cortesía *"'),
    ('label="Cliente ID *"', 'etiqueta="Cliente ID *"'),
    ('label="Orden ID (opcional)"', 'etiqueta="Orden ID (opcional)"'),
    ('label="Kilometraje de salida *"', 'etiqueta="Kilometraje de salida *"'),
    ('label="Combustible salida (%)"', 'etiqueta="Combustible salida (%)"'),
    ('label="Fecha regreso estimada"', 'etiqueta="Fecha regreso estimada"'),
    ('label="Daños a la salida"', 'etiqueta="Daños a la salida"'),
    
    ('label="Kilometraje de regreso *"', 'etiqueta="Kilometraje de regreso *"'),
    ('label="Combustible regreso (%)"', 'etiqueta="Combustible regreso (%)"'),
    ('label="Daños al regreso"', 'etiqueta="Daños al regreso"'),
    
    ('label="Placas *"', 'etiqueta="Placas *"'),
    ('label="Marca *"', 'etiqueta="Marca *"'),
    ('label="Modelo *"', 'etiqueta="Modelo *"'),
    ('label="Año"', 'etiqueta="Año"'),
    ('label="Color"', 'etiqueta="Color"'),
    ('label="Kilometraje actual"', 'etiqueta="Kilometraje actual"'),
    ('label="Notas"', 'etiqueta="Notas"'),
    
    ('label="Dev-km"', 'etiqueta="Dev-km"'),
    ('label="Dev-combustible"', 'etiqueta="Dev-combustible"'),
    ('label="Dev-danos"', 'etiqueta="Dev-danos"'),
]

with open('frontend/src/pages/dashboard/AutosCortesia.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

original = content
for old, new in autos_cortesia_fixes:
    content = content.replace(old, new)

if content != original:
    with open('frontend/src/pages/dashboard/AutosCortesia.tsx', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Fixed: AutosCortesia.tsx")
else:
    print("No changes: AutosCortesia.tsx")

# ============================================================
# Recordatorios.tsx fixes
# ============================================================
recordatorios_fixes = [
    # Fix EncabezadoPagina
    ('title="Recordatorios y Encuestas"', 'titulo="Recordatorios y Encuestas"'),
    ('description="Mantenimiento programado y satisfacción del cliente"', 'descripcion="Mantenimiento programado y satisfacción del cliente"'),
    ('actions={', 'acciones={'),
]

with open('frontend/src/pages/dashboard/Recordatorios.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

original = content
for old, new in recordatorios_fixes:
    content = content.replace(old, new)

if content != original:
    with open('frontend/src/pages/dashboard/Recordatorios.tsx', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Fixed: Recordatorios.tsx")
else:
    print("No changes: Recordatorios.tsx")

# ============================================================
# Reportes.tsx fixes
# ============================================================
reportes_fixes = [
    # Fix EncabezadoPagina
    ('title="Reportes"', 'titulo="Reportes"'),
    ('description="Exporta a Excel o PDF para la junta con el contador y la aseguradora"', 'descripcion="Exporta a Excel o PDF para la junta con el contador y la aseguradora"'),
    ('actions={', 'acciones={'),
    
    # Fix PanelCabecera
    ('title={reporteConfig.label}', 'titulo={reporteConfig.label}'),
    ('description={reporteConfig.desc}', 'descripcion={reporteConfig.desc}'),
    
    # Fix EncabezadoPagina in Ficha360
    ('title={esCliente ? \'Ficha 360 Cliente\' : \'Ficha 360 Vehículo\'}', 'titulo={esCliente ? \'Ficha 360 Cliente\' : \'Ficha 360 Vehículo\'}'),
    ('description={descripcion}', 'descripcion={descripcion}'),
    ('actions={', 'acciones={'),
]

with open('frontend/src/pages/dashboard/Reportes.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

original = content
for old, new in reportes_fixes:
    content = content.replace(old, new)

if content != original:
    with open('frontend/src/pages/dashboard/Reportes.tsx', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Fixed: Reportes.tsx")
else:
    print("No changes: Reportes.tsx")

# ============================================================
# Ficha360.tsx fixes
# ============================================================
ficha360_fixes = [
    # Fix EncabezadoPagina
    ('title={esCliente ? \'Ficha 360 Cliente\' : \'Ficha 360 Vehículo\'}', 'titulo={esCliente ? \'Ficha 360 Cliente\' : \'Ficha 360 Vehículo\'}'),
    ('description={descripcion}', 'descripcion={descripcion}'),
    ('actions={', 'acciones={'),
]

with open('frontend/src/pages/dashboard/Ficha360.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

original = content
for old, new in ficha360_fixes:
    content = content.replace(old, new)

if content != original:
    with open('frontend/src/pages/dashboard/Ficha360.tsx', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Fixed: Ficha360.tsx")
else:
    print("No changes: Ficha360.tsx")

# ============================================================
# SubirFotos.tsx - remove unused import
# ============================================================
with open('frontend/src/components/fotos/SubirFotos.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace("import { subirFotos } from '../../services/fotos'\n", "")

with open('frontend/src/components/fotos/SubirFotos.tsx', 'w', encoding='utf-8') as f:
    f.write(content)
print("Fixed: SubirFotos.tsx")

print("\nDone!")