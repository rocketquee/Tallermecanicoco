#!/usr/bin/env python3
"""Limpia y puebla la base de Aiven (Apex Elite Motorsport).

Ejecutar con:  backend\\.venv\\Scripts\\python.exe backend/scripts/limpiar_y_poblar.py

Acciones:
  1. Vehículos: elimina duplicados por placas y por VIN (conserva el ID más
     bajo; las referencias con vehiculo_id se reasignan al registro conservado).
  2. Vehículos con datos vacíos ("Sin datos adicionales" / NULL): les pone
     datos ficticios (color, kilometraje, VIN aleatorio, ficha técnica).
  3. Refacciones: inserta 10 piezas nuevas con stock > 5 (precios realistas).
  4. Proveedores: inserta AutoZone, Refaccionaria Central y Distribuidora OEM
     (si la tabla está vacía, o los que falten por nombre).
  5. Autorizaciones: inserta 2 autorizaciones ficticias vinculadas a órdenes
     activas que aún no tengan autorización.

Al final imprime SELECT COUNT(*) de cada tabla modificada.
"""

import random
import string
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text  # noqa: E402

from app.core.database import engine  # noqa: E402

# ---------------------------------------------------------------------------
# Datos ficticios
# ---------------------------------------------------------------------------

REFACCIONES_NUEVAS = [
    # nombre, marca, stock, stock_minimo, precio_costo, precio_venta, clave_unidad, clave_prod_serv
    ("Aceite sintetico 5W-30 4L", "Castrol", 40, 5, "180.00", "320.00", "LTR", "78192100"),
    ("Filtro de aceite", "Mann", 30, 5, "90.00", "180.00", "H87", "78181500"),
    ("Filtro de aire", "Bosch", 25, 5, "120.00", "240.00", "H87", "78181500"),
    ("Bujia iridio (juego x4)", "NGK", 20, 4, "350.00", "650.00", "H87", "84111100"),
    ("Balatas delanteras", "Brembo", 15, 3, "800.00", "1500.00", "H87", "87411000"),
    ("Balatas traseras", "Brembo", 15, 3, "700.00", "1300.00", "H87", "87411000"),
    ("Disco de freno delantero", "Zimmermann", 12, 2, "950.00", "1800.00", "H87", "87421000"),
    ("Amortiguador delantero", "Bilstein", 8, 2, "2200.00", "3900.00", "H87", "87439000"),
    ("Liquido de frenos DOT 4 1L", "Pentosin", 35, 5, "110.00", "220.00", "LTR", "78192100"),
    ("Anticongelante refrigerante 1L", "Glysantin", 40, 5, "95.00", "190.00", "LTR", "78192100"),
]

PROVEEDORES_NUEVOS = [
    # nombre, pais, contacto, telefono, correo, tiempo_entrega_dias, moneda
    ("AutoZone", "Mexico", "Sucursal Polanco", "+52 55 5000 1000", "ventas@autozone.mx", 3, "MXN"),
    ("Refaccionaria Central", "Mexico", "Juan Perez", "+52 55 5000 2000", "contacto@refaccionariacentral.mx", 2, "MXN"),
    ("Distribuidora OEM", "Alemania", "Parts Export GmbH", "+49 40 5000 3000", "sales@oem-parts.de", 21, "EUR"),
]

AUTORIZACIONES_FICTICIAS = [
    # tipo, aprobado_por (lleva el motivo en texto)
    ("Saldo_Pendiente", "Gabriel Pizarro (Admin) - entrega con saldo autorizada por convenio"),
    ("Monto_Alto", "Gabriel Pizarro (Admin) - descuento especial autorizado"),
]

VIN_CHARS = string.ascii_uppercase + string.digits  # sin I, O, Q (parecen 1, 0)
VIN_ALFABETO = "".join(c for c in VIN_CHARS if c not in "IOQ")


def vin_aleatorio() -> str:
    """VIN ficticio de 17 caracteres."""
    return "".join(random.choice(VIN_ALFABETO) for _ in range(17))


def limpiar_vehiculos_duplicados(conn) -> int:
    """Elimina vehículos duplicados por placas o VIN; conserva el ID más bajo."""
    eliminados = 0
    grupos: list[tuple[str, list[int]]] = []

    for campo in ("placas", "vin"):
        where_vin = "AND vin IS NOT NULL AND TRIM(vin) <> ''" if campo == "vin" else ""
        filas = conn.execute(text(f"""
            SELECT {campo}, ARRAY_AGG(id ORDER BY id) ids
            FROM vehiculos
            WHERE activo = true {where_vin}
            GROUP BY {campo}
            HAVING COUNT(*) > 1
        """)).fetchall()
        for _, ids in filas:
            grupos.append((campo, list(ids)))

    # Tablas que referencian vehiculos(vehiculo_id): reasignar antes de borrar
    tablas_ref = [
        r[0] for r in conn.execute(text("""
            SELECT table_name FROM information_schema.columns
            WHERE table_schema = 'public' AND column_name = 'vehiculo_id'
            ORDER BY 1
        """)).fetchall()
    ]

    for campo, ids in grupos:
        conservar = ids[0]
        for victima in ids[1:]:
            for tabla in tablas_ref:
                conn.execute(
                    text(f"UPDATE {tabla} SET vehiculo_id = :keep WHERE vehiculo_id = :victim"),
                    {"keep": conservar, "victim": victima},
                )
            res = conn.execute(text("DELETE FROM vehiculos WHERE id = :id"), {"id": victima})
            eliminados += res.rowcount
            print(f"  [dup] {campo}: conservado id={conservar}, eliminado id={victima}")
    return eliminados


def poblar_vehiculos_vacios(conn) -> int:
    """UPDATE a vehículos con campos vacíos: datos ficticios."""
    filas = conn.execute(text("""
        SELECT id FROM vehiculos
        WHERE activo = true
          AND (color IS NULL OR TRIM(color) = ''
               OR kilometraje_entrada IS NULL
               OR vin IS NULL OR TRIM(vin) = ''
               OR notas_tecnicas IS NULL OR TRIM(notas_tecnicas) = ''
               OR LOWER(COALESCE(notas_tecnicas, '')) LIKE '%sin datos%')
        ORDER BY id
    """)).fetchall()
    for (vid,) in filas:
        conn.execute(text("""
            UPDATE vehiculos SET
              color = COALESCE(NULLIF(TRIM(color), ''), 'Negro'),
              kilometraje_entrada = COALESCE(kilometraje_entrada, 45000),
              vin = COALESCE(NULLIF(TRIM(vin), ''), :vin),
              notas_tecnicas = 'Ficha tecnica ficticia: motor V8 biturbo, 4 puertas, interior piel negro. Servicio mayor al corriente.',
              tipo_carroceria = COALESCE(tipo_carroceria, 'Sedan'),
              combustible = COALESCE(combustible, 'Gasolina'),
              transmision = COALESCE(transmision, 'Automatica'),
              numero_puertas = COALESCE(numero_puertas, 4),
              color_interior = COALESCE(color_interior, 'Negro')
            WHERE id = :id
        """), {"id": vid, "vin": vin_aleatorio()})
        print(f"  [vacio] vehiculo id={vid} poblado (color Negro, km 45000, VIN nuevo)")
    return len(filas)


def poblar_refacciones(conn) -> int:
    proveedor_id = conn.execute(
        text("SELECT id FROM proveedores WHERE activo = true ORDER BY id LIMIT 1")
    ).scalar()
    insertados = 0
    for nombre, marca, stock, minimo, costo, venta, unidad, clave in REFACCIONES_NUEVAS:
        existe = conn.execute(
            text("SELECT 1 FROM refacciones WHERE nombre = :n AND activo = true"),
            {"n": nombre},
        ).first()
        if existe:
            print(f"  [refaccion] ya existe: {nombre} (se omite)")
            continue
        conn.execute(text("""
            INSERT INTO refacciones
              (nombre, marca, es_especial, stock_actual, stock_minimo,
               precio_costo, precio_venta, proveedor_id, clave_prod_serv, clave_unidad, activo)
            VALUES
              (:nombre, :marca, false, :stock, :minimo,
               :costo, :venta, :prov, :clave, :unidad, true)
        """), {
            "nombre": nombre, "marca": marca, "stock": stock, "minimo": minimo,
            "costo": costo, "venta": venta, "prov": proveedor_id,
            "clave": clave, "unidad": unidad,
        })
        insertados += 1
        print(f"  [refaccion] + {nombre} (stock {stock}, venta ${venta})")
    return insertados


def poblar_proveedores(conn) -> int:
    total = conn.execute(text("SELECT COUNT(*) FROM proveedores WHERE activo = true")).scalar()
    insertados = 0
    for nombre, pais, contacto, telefono, correo, dias, moneda in PROVEEDORES_NUEVOS:
        existe = conn.execute(
            text("SELECT 1 FROM proveedores WHERE nombre = :n AND activo = true"),
            {"n": nombre},
        ).first()
        if existe:
            print(f"  [proveedor] ya existe: {nombre} (se omite)")
            continue
        conn.execute(text("""
            INSERT INTO proveedores
              (nombre, pais, contacto, telefono, correo, tiempo_entrega_dias, moneda, activo)
            VALUES (:nombre, :pais, :contacto, :telefono, :correo, :dias, :moneda, true)
        """), {
            "nombre": nombre, "pais": pais, "contacto": contacto, "telefono": telefono,
            "correo": correo, "dias": dias, "moneda": moneda,
        })
        insertados += 1
        print(f"  [proveedor] + {nombre} ({pais}, entrega {dias} dias, {moneda})")
    if total == 0:
        print("  (la tabla estaba vacía: se insertaron los 3 proveedores base)")
    return insertados


def poblar_autorizaciones(conn) -> int:
    ordenes = conn.execute(text("""
        SELECT o.id, o.total FROM ordenes_servicio o
        WHERE o.activo = true
          AND NOT EXISTS (SELECT 1 FROM autorizaciones a WHERE a.orden_id = o.id AND a.activo = true)
        ORDER BY o.id
        LIMIT 10
    """)).fetchall()
    insertados = 0
    ahora = datetime.now(timezone.utc).replace(tzinfo=None)
    for (orden_id, total), (tipo, aprobado_por) in zip(ordenes, AUTORIZACIONES_FICTICIAS):
        conn.execute(text("""
            INSERT INTO autorizaciones
              (orden_id, tipo, monto_orden, aprobado, aprobado_por, fecha_aprobacion, activo)
            VALUES (:orden, :tipo, :monto, true, :por, :fecha, true)
        """), {"orden": orden_id, "tipo": tipo, "monto": total or 0, "por": aprobado_por, "fecha": ahora})
        insertados += 1
        print(f"  [autorizacion] + orden {orden_id} tipo={tipo} monto={total} ({aprobado_por})")
        if insertados >= 2:
            break
    if not ordenes:
        print("  [autorizacion] no hay órdenes activas sin autorización")
    return insertados


def imprimir_conteos(conn) -> None:
    print("\n== CONTEO FINAL (SELECT COUNT(*)) ==")
    for tabla in ("vehiculos", "refacciones", "proveedores", "autorizaciones",
                  "ordenes_servicio", "citas", "clientes", "bitacora"):
        n = conn.execute(text(f"SELECT COUNT(*) FROM {tabla}")).scalar()
        print(f"  {tabla}: {n}")


def main() -> None:
    random.seed(20261204)
    with engine.connect() as conn:
        # RLS (FORCE) en vehiculos/ordenes: actuar como Administrador en la sesión
        conn.execute(text("SELECT set_config('app.rol', 'Administrador', false)"))
        conn.execute(text("SELECT set_config('app.mecanico_id', '', false)"))
        conn.commit()

        print("== 1. Vehículos duplicados (conserva ID más bajo) ==")
        n = limpiar_vehiculos_duplicados(conn)
        print(f"  Eliminados: {n}")
        conn.commit()

        print("\n== 2. Vehículos con datos vacíos ==")
        n = poblar_vehiculos_vacios(conn)
        print(f"  Actualizados: {n}")
        conn.commit()

        print("\n== 3. Refacciones nuevas (stock > 5) ==")
        n = poblar_refacciones(conn)
        print(f"  Insertadas: {n}")
        conn.commit()

        print("\n== 4. Proveedores ==")
        n = poblar_proveedores(conn)
        print(f"  Insertados: {n}")
        conn.commit()

        print("\n== 5. Autorizaciones ficticias ==")
        n = poblar_autorizaciones(conn)
        print(f"  Insertadas: {n}")
        conn.commit()

        imprimir_conteos(conn)
        conn.commit()


if __name__ == "__main__":
    main()
