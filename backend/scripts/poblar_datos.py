#!/usr/bin/env python3
"""Pobla la base de datos Aiven con datos ficticios coherentes para Apex Elite Motorsport."""
import sys
from pathlib import Path
from datetime import datetime, date, timedelta
from decimal import Decimal
import random
import string

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text
from app.core.database import engine
from app.core.config import get_settings

settings = get_settings()

# ---------------------------------------------------------------------------
# Configuración de los datos
# ---------------------------------------------------------------------------

MARCAS_LUXO = ["Ferrari", "Lamborghini", "Porsche", "Bugatti", "Rolls-Royce", "McLaren"]
MODELOS_FERRARI = ["488 GTB", "F8 Tributo", "Roma", "Daytona SP3"]
MODELOS_LAMBORGHINI = ["Aventador", "Huracan", "Sian", "Urus"]
MODELOS_PORSCHE = ["911 Carrera", "718 Cayman", "Taycan", "Panamera"]
MODELOS_BUGATTI = ["Chiron", "Veyron"]
MODELOS_ROLLS = ["Phantom", "Cullinan", "Wraith"]
MODELOS_MCLAREN = ["720S", "570S", "GT", "Artura"]

# Mapeo marca -> modelos disponibles
MARCA_MODELOS = {
    "Ferrari": MODELOS_FERRARI,
    "Lamborghini": MODELOS_LAMBORGHINI,
    "Porsche": MODELOS_PORSCHE,
    "Bugatti": MODELOS_BUGATTI,
    "Rolls-Royce": MODELOS_ROLLS,
    "McLaren": MODELOS_MCLAREN,
    "BMW": ["Serie 3", "Serie 5", "M3", "M5"],
    "Mercedes-Benz": ["Clase C", "Clase E", "Clase S", "AMG GT"],
    "Audi": ["A4", "A6", "R8", "e-tron"],
    "Lexus": ["IS", "GS", "LC", "LX"],
    "Ford": ["Mustang", "F-150", "GT"],
}

estados_orden = ["Recibido", "Diagnostico", "Reparacion", "Listo", "Entregado", "Cancelado"]
peso_estados = {
    "Entregado": 10,
    "Listo": 5,
    "Reparacion": 8,
    "Diagnostico": 4,
    "Recibido": 3,
    "Cancelado": 1,
}

servicios_base = [
    ("Cambio de aceite", Decimal("1200.00")),
    ("Alineación", Decimal("850.00")),
    ("Diagnóstico computarizado", Decimal("650.00")),
    ("Revisión general", Decimal("1500.00")),
    ("Cambio de pastillas", Decimal("1800.00")),
    ("Sistema de frenos", Decimal("3200.00")),
    ("Suspensión", Decimal("2500.00")),
    ("Balanceo y alineación", Decimal("950.00")),
]

refacciones_base = [
    ("Aceite sintético 5W-30 4L", "Castrol", Decimal("180.00"), Decimal("320.00")),
    ("Filtro de aceite", "Mann", Decimal("90.00"), Decimal("180.00")),
    ("Filtro de aire", "Bosch", Decimal("120.00"), Decimal("240.00")),
    ("Bujía iridio (juego x4)", "NGK", Decimal("350.00"), Decimal("650.00")),
    ("Balatas delanteras", "Brembo", Decimal("800.00"), Decimal("1500.00")),
    ("Balatas traseras", "Brembo", Decimal("700.00"), Decimal("1300.00")),
    ("Disco de freno delantero", "Zimmermann", Decimal("950.00"), Decimal("1800.00")),
    ("Líquido de frenos DOT 4 1L", "Pentosin", Decimal("110.00"), Decimal("220.00")),
    ("Anticongelante refrigerante 1L", "Glysantin", Decimal("95.00"), Decimal("190.00")),
    ("Batería AGM 70 Ah", "Varta", Decimal("4900.00"), Decimal("6200.00")),
    ("Compresor de suspensión", "AirLift", Decimal("3500.00"), Decimal("4800.00")),
]

proveedores_nuevos = [
    ("Ferrari Parts", "Italia", "Giulia Ferrari", "+39 055 123 4567", "parts@ferrari.mx", 15, "EUR"),
    ("Lamborghini OEM", "Italia", "Lamborghini Parts", "+39 051 987 6543", "oem@lamborghini.mx", 18, "EUR"),
    ("Porsche Classic", "Alemania", "Porsche Parts", "+49 89 123 4567", "parts@porsche.mx", 12, "EUR"),
    ("Rolls-Royce Service", "Reino Unido", "Royce Parts", "+44 20 123 4567", "spareparts@rolls-royce.mx", 20, "GBP"),
    ("McLaren Service", "Reino Unido", "McLaren Parts", "+44 161 987 6543", "parts@mclaren.mx", 14, "GBP"),
]

VIN_CHARS = string.ascii_uppercase + string.digits
VIN_ALFABETO = "".join(c for c in VIN_CHARS if c not in "IOQ")


def vin_aleatorio() -> str:
    return "".join(random.choice(VIN_ALFABETO) for _ in range(17))


def random_fecha_hace(meses: int) -> date:
    """Retorna una fecha aleatoria hace `meses` meses."""
    hoy = date.today()
    fin = hoy - timedelta(days=1)
    inicio = fin - timedelta(days=30 * (meses + 1))
    dias = (fin - inicio).days
    dia_aleat = random.randint(0, dias)
    return inicio + timedelta(days=dia_aleat)


def random_fecha_este_mes() -> date:
    """Retorna una fecha aleatoria en el mes actual."""
    hoy = date.today()
    inicio = hoy.replace(day=1)
    fin = inicio + timedelta(days=31)
    dias = (fin - inicio).days
    dia_aleat = random.randint(0, dias)
    return inicio + timedelta(days=dia_aleat)


def random_total_orden() -> Decimal:
    return Decimal(random.randint(15000, 250000))


def random_descuento_vip() -> Decimal:
    if random.random() < 0.3:
        return Decimal(random.randint(5, 15)) / Decimal("100")
    return Decimal("0.00")


# ---------------------------------------------------------------------------
# Utilidad: obtener sesión "Administrador" para saltar RLS
# ---------------------------------------------------------------------------

def admin_conn():
    """Contexto que asegura rol=Administrador para RLS."""
    conn = engine.connect()
    conn.execute(text("SELECT set_config('app.rol', 'Administrador', false)"))
    conn.execute(text("SELECT set_config('app.mecanico_id', '', false)"))
    return conn


# ---------------------------------------------------------------------------
# Funciones de poblamiento
# ---------------------------------------------------------------------------

def crear_clientes_nuevos(db, cantidad: int = 15) -> list:
    """Crea `cantidad` clientes nuevos con datos ficticios."""
    categorias = ["VIP", "Regular"]
    nuevos = []

    # Obtener el ID máximo actual para asignar nuevos IDs consecutivos
    max_id = db.execute(text("SELECT MAX(id) FROM clientes")).scalar() or 0
    siguiente_id = (max_id or 0) + 1

    for i in range(cantidad):
        idx = siguiente_id + i
        nombre = f"Cliente VIP {i+1:02d}" if i < 5 else f"Cliente Lujo {i+1:02d}"
        categoria = random.choice(categorias)
        confidencial = categoria == "VIP"
        telefono1 = f"+52 55 5{random.randint(1000, 9999)}"
        telefono2 = f"+52 55 5{random.randint(1000, 9999)}" if random.random() > 0.3 else None
        correo = f"cliente{i+1:03d}@lujo.mx"
        direccion = f"Av. Reforma #{random.randint(100, 999)} Col. Polanco"
        rfc = f"XAXX010101000{i+1:02d}"
        regimen_fiscal = "General"
        codigo_postal = f"{random.randint(10000, 99999)}"
        notas = f"Cliente de lujo número {i+1}, gusta de vehículos de alta gama."

        db.execute(text("""
            INSERT INTO clientes (id, nombre, telefono1, telefono2, correo, direccion,
                                  nombre_asistente, categoria, descuento_mano_obra,
                                  permite_pagos_parciales, confidencial, notas, rfc,
                                  regimen_fiscal, codigo_postal, activo)
            VALUES (:idx, :n, :t1, :t2, :c, :dir, :na, :cat, :dmo, :pp, :conf, :not,
                    :rfc, :reg, :cp, true)
        """), {
            "idx": idx, "n": nombre, "t1": telefono1, "t2": telefono2, "c": correo,
            "dir": direccion, "na": None, "cat": categoria, "dmo": Decimal("0.00"),
            "pp": False, "conf": confidencial, "not": notas, "rfc": rfc,
            "reg": regimen_fiscal, "cp": codigo_postal,
        })
        nuevos.append({
            "id": idx, "nombre": nombre, "categoria": categoria,
            "confidencial": confidencial, "telefono1": telefono1
        })
        print(f"  [cliente] + id={idx} {nombre} ({categoria}, conf={confidencial})")
    db.commit()
    return nuevos


def crear_vehiculos_nuevos(db, clientes: list) -> list:
    """Crea 1 o 2 vehículos por cliente. Todos con datos completos."""
    vehiculos = []
    vin_pool = set()
    idx_veh = db.execute(text("SELECT MAX(id) FROM vehiculos")).scalar() or 0

    for cli in clientes:
        n_veh = random.randint(1, 2)
        for _ in range(n_veh):
            idx_veh += 1
            marca = random.choice(list(MARCA_MODELOS.keys()))
            modelos_disponibles = MARCA_MODELOS[marca]
            modelo = random.choice(modelos_disponibles)
            anio = random.randint(2018, 2026)
            color = random.choice(["Negro", "Blanco", "Rojo", "Azul", "Plateado", "Gris", "Verde"])
            vin = vin_aleatorio()
            while vin in vin_pool:
                vin = vin_aleatorio()
            vin_pool.add(vin)
            placas = f"{marca[:3].upper()}{random.randint(100, 999)}{random.choice('ABCDEFGH')}"
            valor = Decimal(random.randint(800000, 8000000))
            kilometraje = random.randint(5000, 45000)
            tipo_carroceria = random.choice(["Deportivo", "Coupe", "Convertible", "SUV"])
            combustible = random.choice(["Gasolina", "Hibrido", "Hibrido_Enchufable", "Electrico"])
            transmision = random.choice(["Automatica", "Manual"])
            traccion = random.choice(["Delantera", "Trasera", "Integral"])
            numero_puertas = random.choice([2, 4])

            cliente_id = cli["id"]
            db.execute(text("""
                INSERT INTO vehiculos (cliente_id, modelo, marca, anio, color, vin,
                                      placas, valor_aproximado, kilometraje_entrada,
                                      tipo_carroceria, combustible, transmision,
                                      traccion, numero_puertas, activo)
                VALUES (:cl, :mod, :marca, :anio, :col, :vin, :pla, :val, :km,
                        :tc, :comb, :trans, :tra, :puertas, true)
            """), {
                "cl": cliente_id, "mod": modelo, "marca": marca, "anio": anio,
                "col": color, "vin": vin, "pla": placas, "val": valor, "km": kilometraje,
                "tc": tipo_carroceria, "comb": combustible, "trans": transmision,
                "tra": traccion, "puertas": numero_puertas,
            })
            vehiculos.append({
                "id": idx_veh, "cliente_id": cliente_id,
                "marca": marca, "modelo": modelo, "anio": anio,
                "color": color, "vin": vin, "placas": placas,
                "valor": valor, "kilometraje": kilometraje,
            })
            print(f"  [vehiculo] + id={idx_veh} {marca} {modelo} {anio} cliente={cliente_id}")

    db.commit()
    return vehiculos


def random_estado_ponderado() -> str:
    """Selecciona un estado ponderado según los pesos definidos."""
    r = random.choices(list(peso_estados.keys()), weights=list(peso_estados.values()))[0]
    return r


def crear_ordenes_servicio(db, vehiculos: list) -> list:
    """Crea al menos 30 órdenes distribuidas en el tiempo con estados y montos."""
    print("\n== Creando órdenes de servicio ==")
    ordenes = []
    veh_por_estado = {e: 0 for e in estados_orden}

    # 10 órdenes hace 5-6 meses (ya entregadas) -> Entregado
    for _ in range(10):
        veh = random.choice(vehiculos)
        fecha = random_fecha_hace(5) + timedelta(days=random.randint(0, 30))
        total = random_total_orden()
        descuento = random_descuento_vip()

        mecanicos_ids = db.execute(text("SELECT id FROM mecanicos WHERE activo = true")).scalars().all()
        me = random.choice(mecanicos_ids) if mecanicos_ids else 1

        db.execute(text("""
            INSERT INTO ordenes_servicio (cliente_id, vehiculo_id, mecanico_id,
                                          estado, falla_reportada, diagnostico,
                                          total_piezas, total_mano_obra, subtotal, iva, total,
                                          requiere_autorizacion, created_at, updated_at, activo)
            VALUES (:cl, :vh, :me, :est, :fr, :di, :tp, :mo, :st, :iv, :tot, :ra, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, true)
        """), {
            "cl": veh["cliente_id"], "vh": veh["id"], "me": me,
            "est": "Entregado", "fr": f"Falla en {random.choice(['motor', 'transmision', 'frenos'])}",
            "di": f"Diagnóstico completado: {random.choice(['sobrecalentamiento', 'fuga de aceite', 'error electrónica'])}",
            "tp": Decimal("0.00"),
            "mo": (total * Decimal("0.7")).quantize(Decimal("0.01")),
            "st": (total * Decimal("0.65")).quantize(Decimal("0.01")),
            "iv": (total * Decimal("0.16")).quantize(Decimal("0.01")),
            "tot": total, "ra": False,
        })
        ordenes.append({
            "id": len(ordenes) + 1, "vehiculo_id": veh["id"],
            "cliente_id": veh["cliente_id"], "estado": "Entregado",
            "total": total, "fecha": fecha,
        })
        veh_por_estado["Entregado"] += 1
        print(f"  [orden] hace 5-6meses Entregado total=${total}")

    # 8 órdenes hace 3-4 meses (Entregado)
    for _ in range(8):
        veh = random.choice(vehiculos)
        fecha = random_fecha_hace(3) + timedelta(days=random.randint(0, 30))
        total = random_total_orden()
        descuento = random_descuento_vip()
        me = random.choice(db.execute(text("SELECT id FROM mecanicos WHERE activo = true")).scalars().all()) or 1

        db.execute(text("""
            INSERT INTO ordenes_servicio (cliente_id, vehiculo_id, mecanico_id,
                                          estado, falla_reportada, diagnostico,
                                          total_piezas, total_mano_obra, subtotal, iva, total,
                                          requiere_autorizacion, created_at, updated_at, activo)
            VALUES (:cl, :vh, :me, :est, :fr, :di, :tp, :mo, :st, :iv, :tot, :ra, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, true)
        """), {
            "cl": veh["cliente_id"], "vh": veh["id"], "me": me,
            "est": "Entregado", "fr": None, "di": None,
            "tp": Decimal("0.00"),
            "mo": (total * Decimal("0.7")).quantize(Decimal("0.01")),
            "st": (total * Decimal("0.65")).quantize(Decimal("0.01")),
            "iv": (total * Decimal("0.16")).quantize(Decimal("0.01")),
            "tot": total, "ra": False,
        })
        ordenes.append({
            "id": len(ordenes) + 1, "vehiculo_id": veh["id"],
            "cliente_id": veh["cliente_id"], "estado": "Entregado",
            "total": total, "fecha": fecha,
        })
        veh_por_estado["Entregado"] += 1
        print(f"  [orden] hace 3-4meses Entregado total=${total}")

    # 5 órdenes hace 1-2 meses (Listo o Reparación)
    for _ in range(5):
        veh = random.choice(vehiculos)
        estado = random.choices(["Listo", "Reparacion"], weights=[40, 60])[0]
        fecha = random_fecha_hace(1) + timedelta(days=random.randint(0, 30))
        total = random_total_orden()
        descuento = random_descuento_vip()
        me = random.choice(db.execute(text("SELECT id FROM mecanicos WHERE activo = true")).scalars().all()) or 1

        db.execute(text("""
            INSERT INTO ordenes_servicio (cliente_id, vehiculo_id, mecanico_id,
                                          estado, falla_reportada, diagnostico,
                                          total_piezas, total_mano_obra, subtotal, iva, total,
                                          requiere_autorizacion, created_at, updated_at, activo)
            VALUES (:cl, :vh, :me, :est, :fr, :di, :tp, :mo, :st, :iv, :tot, :ra, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, true)
        """), {
            "cl": veh["cliente_id"], "vh": veh["id"], "me": me,
            "est": estado, "fr": None if estado != "Reparacion" else "Falla reportada",
            "di": f"Trabajo en {random.choice(['motor', 'suspensión', 'frenos'])}" if estado == "Reparacion" else None,
            "tp": Decimal("0.00"),
            "mo": (total * Decimal("0.5")).quantize(Decimal("0.01")),
            "st": (total * Decimal("0.35")).quantize(Decimal("0.01")),
            "iv": (total * Decimal("0.16")).quantize(Decimal("0.01")),
            "tot": total, "ra": False,
        })
        ordenes.append({
            "id": len(ordenes) + 1, "vehiculo_id": veh["id"],
            "cliente_id": veh["cliente_id"], "estado": estado,
            "total": total, "fecha": fecha,
        })
        veh_por_estado[estado] += 1
        print(f"  [orden] hace 1-2meses {estado} total=${total}")

    # 7 órdenes este mes (Recibido, Diagnóstico, Reparación)
    for _ in range(7):
        veh = random.choice(vehiculos)
        estado = random.choices(["Recibido", "Diagnostico", "Reparacion"], weights=[30, 30, 40])[0]
        fecha = random_fecha_este_mes()
        total = random_total_orden()
        descuento = random_descuento_vip()
        me = random.choice(db.execute(text("SELECT id FROM mecanicos WHERE activo = true")).scalars().all()) or 1

        db.execute(text("""
            INSERT INTO ordenes_servicio (cliente_id, vehiculo_id, mecanico_id,
                                          estado, falla_reportada, diagnostico,
                                          total_piezas, total_mano_obra, subtotal, iva, total,
                                          requiere_autorizacion, created_at, updated_at, activo)
            VALUES (:cl, :vh, :me, :est, :fr, :di, :tp, :mo, :st, :iv, :tot, :ra, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, true)
        """), {
            "cl": veh["cliente_id"], "vh": veh["id"], "me": me,
            "est": estado, "fr": f"Falla: {random.choice(['motor', 'frenos', 'electrónica'])}",
            "di": f"Diagnóstico inicial" if estado != "Recibido" else None,
            "tp": Decimal("0.00"),
            "mo": (total * Decimal("0.5")).quantize(Decimal("0.01")),
            "st": (total * Decimal("0.30")).quantize(Decimal("0.01")),
            "iv": (total * Decimal("0.16")).quantize(Decimal("0.01")),
            "tot": total, "ra": False,
        })
        ordenes.append({
            "id": len(ordenes) + 1, "vehiculo_id": veh["id"],
            "cliente_id": veh["cliente_id"], "estado": estado,
            "total": total, "fecha": fecha,
        })
        veh_por_estado[estado] += 1
        print(f"  [orden] este mes {estado} total=${total}")

    # Verificar conteos mínimos y agregar órdenes adicionales si es necesario
    min_entregado = 10
    min_listo = 5
    min_reparacion = 8
    min_diag = 4
    min_recibido = 3

    faltantes = {
        "Entregado": max(0, min_entregado - veh_por_estado["Entregado"]),
        "Listo": max(0, min_listo - veh_por_estado["Listo"]),
        "Reparacion": max(0, min_reparacion - veh_por_estado["Reparacion"]),
        "Diagnostico": max(0, min_diag - veh_por_estado["Diagnostico"]),
        "Recibido": max(0, min_recibido - veh_por_estado["Recibido"]),
    }

    total_faltante = sum(faltantes.values())
    if total_faltante > 0:
        estados_necesarios = [e for e, c in faltantes.items() if c > 0]
        distrib = [faltantes[e] for e in estados_necesarios]
        base_fecha = date.today() - timedelta(days=30)
        for i in range(total_faltante):
            idx_est = i % len(estados_necesarios)
            estado = estados_necesarios[idx_est]
            veh = random.choice(vehiculos)
            fecha = base_fecha + timedelta(days=random.randint(0, 30))
            total = random_total_orden()
            descuento = random_descuento_vip()
            me = random.choice(db.execute(text("SELECT id FROM mecanicos WHERE activo = true")).scalars().all()) or 1

            db.execute(text("""
                INSERT INTO ordenes_servicio (cliente_id, vehiculo_id, mecanico_id,
                                              estado, falla_reportada, diagnostico,
                                              total_piezas, total_mano_obra, subtotal, iva, total,
                                              requiere_autorizacion, created_at, updated_at, activo)
                VALUES (:cl, :vh, :me, :est, :fr, :di, :tp, :mo, :st, :iv, :tot, :ra, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, true)
            """), {
                "cl": veh["cliente_id"], "vh": veh["id"], "me": me,
                "est": estado, "fr": None, "di": None,
                "tp": Decimal("0.00"),
                "mo": (total * Decimal("0.5")).quantize(Decimal("0.01")),
                "st": (total * Decimal("0.30")).quantize(Decimal("0.01")),
                "iv": (total * Decimal("0.16")).quantize(Decimal("0.01")),
                "tot": total, "ra": False,
            })
            ordenes.append({
                "id": len(ordenes) + 1, "vehiculo_id": veh["id"],
                "cliente_id": veh["cliente_id"], "estado": estado,
                "total": total, "fecha": fecha,
            })
            veh_por_estado[estado] += 1
            print(f"  [orden extra] {estado} total=${total}")

    # Imprimir conteo final por estado
    print("\n--- CONTEO DE ESTADOS ORDEN ---")
    for e in ["Entregado", "Listo", "Reparacion", "Diagnostico", "Recibido", "Cancelado"]:
        print(f"  {e}: {veh_por_estado[e]}")
    db.commit()

    # Capturar IDs reales de las órdenes insertadas por el autoincremento.
    # Los emparejamos con la lista `ordenes` por posición (últimos insertados = últimos IDs).
    n = min(len(ordenes), 50)  # safety limit
    real_ids = db.execute(text("SELECT id FROM ordenes_servicio ORDER BY id DESC LIMIT :n"), {"n": n}).fetchall()
    for i, (real_id,) in enumerate(real_ids):
        ordenes[-(i + 1)]["id_real"] = real_id

    return ordenes


def crear_pagos(db, ordenes: list) -> list:
    """Registra pagos: completos para órdenes entregadas, anticipos (50%) para las en proceso."""
    print("\n== Creando pagos ==")
    pagos = []

    for o in ordenes:
        if o["estado"] == "Entregado":
            db.execute(text("""
                INSERT INTO pagos (orden_id, tipo, monto, metodo_pago, referencia, created_at, activo)
                VALUES (:ord, 'Liquidacion', :monto, 'Transferencia', :ref, CURRENT_TIMESTAMP, true)
            """), {
                "ord": o["id_real"], "monto": o["total"], "ref": f"Pago completo ord-{o['id_real']}",
            })
            pagos.append({"id": len(pagos) + 1, "orden_id": o["id_real"],
                          "tipo": "Liquidacion", "monto": o["total"],
                          "metodo": "Transferencia"})
            print(f"  [pago] ord-{o['id_real']} Liquidacion ${o['total']} (entregado)")
        else:
            anticipo = (o["total"] * Decimal("0.5")).quantize(Decimal("0.01"))
            db.execute(text("""
                INSERT INTO pagos (orden_id, tipo, monto, metodo_pago, referencia, created_at, activo)
                VALUES (:ord, 'Anticipo', :monto, 'Tarjeta', :ref, CURRENT_TIMESTAMP, true)
            """), {
                "ord": o["id_real"], "monto": anticipo, "ref": f"Anticipo ord-{o['id_real']}",
            })
            pagos.append({"id": len(pagos) + 1, "orden_id": o["id_real"],
                          "tipo": "Anticipo", "monto": anticipo,
                          "metodo": "Tarjeta"})
            print(f"  [pago] ord-{o['id_real']} Anticipo ${anticipo} (en proceso)")

    db.commit()
    return pagos


def crear_polizas_seguro(db, vehiculos: list) -> list:
    """Asigna una póliza a cada vehículo nuevo. Algunas vencen en 20-30 días."""
    print("\n== Creando pólizas de seguro ==")
    polizas = []
    hoy = date.today()
    aseguradoras = ["Aseguradora Premium", "Lloyd's MX", "MAPFRE", "AXA", "Zurich"]

    for v in vehiculos:
        dias_vigencia = random.randint(30, 365)
        vigencia_inicio = hoy - timedelta(days=random.randint(0, 90))
        vigencia_fin = vigencia_inicio + timedelta(days=dias_vigencia)

        # 20% de las pólizas vencen en 20-30 días (alerta)
        if random.random() < 0.2:
            vigencia_fin = vigencia_inicio + timedelta(days=random.randint(20, 30))

        num_poliza = f"POL-{random.randint(100000, 999999)}"
        aseguradora = random.choice(aseguradoras)
        cobertura = random.choice(["Daños Tercios", "Cobertura Amplia", "Todo Riesgo"])

        v_id = v["id"]
        db.execute(text("""
            INSERT INTO polizas_seguro (vehiculo_id, aseguradora, numero_poliza,
                                       vigencia_inicio, vigencia_fin, cobertura, activo)
            VALUES (:vid, :aseg, :num, :ini, :fin, :cov, true)
        """), {
            "vid": v_id, "aseg": aseguradora, "num": num_poliza,
            "ini": vigencia_inicio, "fin": vigencia_fin, "cov": cobertura,
        })
        polizas.append({"id": len(polizas) + 1, "vehiculo_id": v_id,
                        "aseguradora": aseguradora, "numero_poliza": num_poliza,
                        "vigencia_inicio": vigencia_inicio, "vigencia_fin": vigencia_fin,
                        "cobertura": cobertura})
        alerta = " VENCIMIENTO PROXIMO" if dias_vigencia <= 30 else ""
        print(f"  [poliza] veh-{v_id} {aseguradora} {num_poliza} {vigencia_inicio}..{vigencia_fin}{alerta}")

    db.commit()
    return polizas


def crear_refacciones_y_compras(db) -> None:
    """Asegura al menos 20 refacciones con stock > 5 y proveedores nuevos."""
    print("\n== Refacciones y proveedores ==")

    count_ref = db.execute(text("SELECT COUNT(*) FROM refacciones WHERE activo = true")).scalar()
    print(f"  Refacciones existentes: {count_ref}")

    if count_ref < 20:
        prov_id = db.execute(text("SELECT id FROM proveedores WHERE activo = true ORDER BY id LIMIT 1")).scalar()
        for i, (nombre, marca, costo, venta) in enumerate(refacciones_base[:15]):
            stock = random.randint(6, 50)
            existe = db.execute(
                text("SELECT 1 FROM refacciones WHERE nombre = :n AND activo = true"),
                {"n": nombre},
            ).first()
            if existe:
                continue
            db.execute(text("""
                INSERT INTO refacciones (nombre, marca, es_especial, stock_actual, stock_minimo,
                                         precio_costo, precio_venta, proveedor_id, clave_prod_serv, clave_unidad, activo)
                VALUES (:n, :mar, :esp, :sto, :min, :cos, :ven, :prov, :clave, :unidad, true)
            """), {
                "n": nombre, "mar": marca, "esp": False, "sto": stock, "min": 2,
                "cos": costo, "ven": venta, "prov": prov_id, "clave": f"CL{i:03d}",
                "unidad": "LTR",
            })
            print(f"  [refaccion nueva] {nombre} stock={stock} ${venta}")
        db.commit()

    # Proveedores nuevos
    for nombre, pais, contacto, telefono, correo, dias, moneda in proveedores_nuevos:
        existe = db.execute(
            text("SELECT 1 FROM proveedores WHERE nombre = :n AND activo = true"),
            {"n": nombre},
        ).first()
        if existe:
            print(f"  [proveedor] ya existe: {nombre}")
            continue
        db.execute(text("""
            INSERT INTO proveedores (nombre, pais, contacto, telefono, correo,
                                     tiempo_entrega_dias, moneda, activo)
            VALUES (:n, :pais, :cto, :tel, :corr, :dias, :mon, true)
        """), {
            "n": nombre, "pais": pais, "cto": contacto, "tel": telefono,
            "corr": correo, "dias": dias, "mon": moneda,
        })
        print(f"  [proveedor nuevo] {nombre} ({pais}, {moneda}, {dias} dias)")

    db.commit()


def crear_detalles_orden(db, ordenes: list) -> None:
    """Inserta detalle_orden para cada orden: servicio XOR refacción."""
    print("\n== Creando detalles de orden ==")
    servicios_ids = db.execute(text("SELECT id FROM servicios WHERE activo = true")).scalars().all()
    refacciones_ids = db.execute(text("SELECT id FROM refacciones WHERE activo = true")).scalars().all()

    if not servicios_ids and not refacciones_ids:
        print("  ERROR: No hay servicios o refacciones en la BD")
        return

    for o in ordenes:
        es_servicio = random.random() < 0.5

        if es_servicio and servicios_ids:
            servicio_id = random.choice(servicios_ids)
            refaccion_id = None
            cantidad = random.randint(1, 3)
            precio_unitario = random.randint(800, 3000)

            db.execute(text("""
                INSERT INTO detalle_orden (orden_id, servicio_id, refaccion_id,
                                          cantidad, precio_unitario, created_at, activo)
                VALUES (:ord, :serv, :ref, :cant, :pre, CURRENT_TIMESTAMP, true)
            """), {
                "ord": o["id_real"], "serv": servicio_id, "ref": None,
                "cant": cantidad, "pre": Decimal(precio_unitario),
            })
            print(f"  [detalle] ord-{o['id_real']} Servicio ${precio_unitario} x{cantidad}")

        elif refacciones_ids:
            refaccion_id = random.choice(refacciones_ids)
            servicio_id = None
            cantidad = random.randint(1, 5)
            precio_unitario = random.randint(200, 2000)

            db.execute(text("""
                INSERT INTO detalle_orden (orden_id, servicio_id, refaccion_id,
                                          cantidad, precio_unitario, created_at, activo)
                VALUES (:ord, :serv, :ref, :cant, :pre, CURRENT_TIMESTAMP, true)
            """), {
                "ord": o["id_real"], "serv": None, "ref": refaccion_id,
                "cant": cantidad, "pre": Decimal(precio_unitario),
            })
            print(f"  [detalle] ord-{o['id_real']} Refacción ${precio_unitario} x{cantidad}")

    db.commit()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    print("=" * 60)
    print("POBLANDO BASE DE DATOS AIVEN - Apex Elite Motorsport")
    print("=" * 60)

    with admin_conn() as conn:
        # Asegurar configuración inicial
        conn.commit()

    # Paso 1: Clientes nuevos (mínimo 15)
    print("\n--- Paso 1: Clientes nuevos ---")
    with admin_conn() as db:
        clientes = crear_clientes_nuevos(db, 15)

    # Paso 2: Vehículos nuevos (1-2 por cliente)
    print("\n--- Paso 2: Vehículos nuevos ---")
    with admin_conn() as db:
        vehiculos = crear_vehiculos_nuevos(db, clientes)

    # Paso 3: Órdenes de servicio (30+ distribuidas)
    print("\n--- Paso 3: Órdenes de servicio ---")
    with admin_conn() as db:
        ordenes = crear_ordenes_servicio(db, vehiculos)

    # Paso 4: Pagos
    print("\n--- Paso 4: Pagos ---")
    with admin_conn() as db:
        pagos = crear_pagos(db, ordenes)

    # Paso 5: Pólizas de seguro
    print("\n--- Paso 5: Pólizas de seguro ---")
    with admin_conn() as db:
        polizas = crear_polizas_seguro(db, vehiculos)

    # Paso 6: Refacciones y proveedores
    print("\n--- Paso 6: Refacciones y proveedores ---")
    with admin_conn() as db:
        crear_refacciones_y_compras(db)

    # Paso 7: Detalles de orden
    print("\n--- Paso 7: Detalles de orden ---")
    with admin_conn() as db:
        crear_detalles_orden(db, ordenes)

    # Validación final
    print("\n" + "=" * 60)
    print("VALIDACIÓN FINAL - CONTEOS")
    print("=" * 60)
    with admin_conn() as db:
        for tabla in ("clientes", "vehiculos", "ordenes_servicio", "pagos",
                      "polizas_seguro", "refacciones", "proveedores", "detalle_orden"):
            n = db.execute(text(f"SELECT COUNT(*) FROM {tabla}")).scalar()
            print(f"  {tabla}: {n}")

    # Verificar órdenes por mes (últimos 6)
    print("\nÓrdenes por mes (últimos 6 meses):")
    with admin_conn() as db:
        for r in db.execute(text("""
            SELECT to_char(date_trunc('month', created_at), 'YYYY-MM') AS mes,
                   COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE estado = 'Entregado') AS entregadas
            FROM ordenes_servicio WHERE activo = true
            GROUP BY 1 ORDER BY 1
        """)):
            print(f"  {r[0]}: total={r[1]}, entregadas={r[2]}")

    print("\n¡Poblado completado exitosamente!")


if __name__ == "__main__":
    main()