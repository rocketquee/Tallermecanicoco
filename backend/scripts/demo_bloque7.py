r"""Prueba de integracion del Bloque 7 contra PostgreSQL, sin dejar datos.

Crea en memoria y en una transaccion real todas las relaciones Premium,
comprueba los triggers de cortesia y termina con ``rollback``. Ejecutar desde
``backend`` con::

    .\.venv\Scripts\python.exe scripts\demo_bloque7.py
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4

from sqlalchemy import func, select

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.database import SessionLocal
from app.models import (
    AutoCortesia,
    CatalogoMarca,
    CatalogoModelo,
    Cita,
    Cliente,
    DanoVehiculo,
    EncuestaSatisfaccion,
    FotoVehiculo,
    Inspeccion,
    InspeccionPunto,
    Mecanico,
    NotaOrden,
    OrdenServicio,
    PlantillaInspeccion,
    PrestamoCortesia,
    RecordatorioMantenimiento,
    Servicio,
    TiempoTrabajo,
    Usuario,
    Vehiculo,
)

MODELOS_CONTEO = (
    CatalogoMarca,
    CatalogoModelo,
    Cita,
    PlantillaInspeccion,
    Inspeccion,
    InspeccionPunto,
    DanoVehiculo,
    AutoCortesia,
    PrestamoCortesia,
    TiempoTrabajo,
    NotaOrden,
    RecordatorioMantenimiento,
    EncuestaSatisfaccion,
)


def conteos(s) -> dict[str, int]:
    return {
        modelo.__tablename__: s.scalar(select(func.count()).select_from(modelo))
        for modelo in MODELOS_CONTEO
    }


with SessionLocal() as s:
    antes = conteos(s)
    try:
        sufijo = uuid4().hex[:10]
        ahora = datetime.now()

        marca = CatalogoMarca(nombre=f"Marca B7 {sufijo}", pais_origen="Prueba")
        modelo = CatalogoModelo(
            marca=marca, nombre=f"Modelo {sufijo}", tipo_carroceria="Coupe"
        )
        cliente = Cliente(
            nombre=f"Cliente B7 {sufijo}", categoria="VIP", descuento_mano_obra=10
        )
        mecanico = Mecanico(nombre=f"Mecánico B7 {sufijo}")
        servicio = Servicio(nombre=f"Servicio B7 {sufijo}", precio_mano_obra=1000)
        usuario = Usuario(
            nombre=f"Usuario B7 {sufijo}",
            correo=f"b7-{sufijo}@example.com",
            password_hash="hash_temporal_de_prueba",
            rol="Recepcion",
        )
        vehiculo = Vehiculo(
            cliente=cliente,
            modelo_catalogo=modelo,
            placas=f"B7-{sufijo}",
            marca=marca.nombre,
            modelo=modelo.nombre,
            anio=2026,
            motor="V8 de prueba",
        )
        orden = OrdenServicio(
            cliente=cliente,
            vehiculo=vehiculo,
            mecanico=mecanico,
            falla_reportada="Prueba transaccional del Bloque 7",
        )
        s.add_all([marca, cliente, mecanico, servicio, usuario, vehiculo, orden])
        s.flush()

        cita = Cita(
            cliente=cliente,
            vehiculo=vehiculo,
            servicio=servicio,
            mecanico=mecanico,
            creador=usuario,
            orden=orden,
            fecha_hora=ahora + timedelta(days=1),
            motivo="Prueba Bloque 7",
        )
        plantilla = PlantillaInspeccion(
            tipo="Recepcion", categoria="Frenos", punto="Discos", orden_visual=1
        )
        inspeccion = Inspeccion(
            orden=orden,
            usuario=usuario,
            tipo="Recepcion",
            kilometraje=1000,
            nivel_combustible=80,
        )
        punto = InspeccionPunto(
            inspeccion=inspeccion,
            categoria=plantilla.categoria,
            punto=plantilla.punto,
            estado="Bueno",
        )
        foto = FotoVehiculo(
            orden=orden,
            usuario_subida=usuario,
            url_foto=f"pruebas/b7-{sufijo}.jpg",
            etapa="Ingreso",
            origen="App",
            mime_type="image/jpeg",
            tamano_bytes=1024,
            sha256=uuid4().hex + uuid4().hex,
        )
        dano = DanoVehiculo(
            orden=orden,
            foto=foto,
            usuario=usuario,
            zona="Defensa",
            tipo="Rayón",
            es_previo=True,
        )
        auto = AutoCortesia(
            placas=f"C7-{sufijo}",
            marca="Marca de prueba",
            modelo="Cortesía",
            kilometraje_actual=1000,
        )
        prestamo = PrestamoCortesia(
            auto=auto,
            cliente=cliente,
            orden=orden,
            usuario_entregado=usuario,
            km_salida=1000,
            nivel_combustible_salida=80,
        )
        inicio = ahora - timedelta(hours=2)
        tiempos = [
            TiempoTrabajo(
                orden=orden,
                mecanico=mecanico,
                tarea="Diagnóstico previo",
                inicio=inicio,
                fin=inicio + timedelta(minutes=30),
            ),
            TiempoTrabajo(
                orden=orden,
                mecanico=mecanico,
                tarea="Revisión posterior",
                inicio=inicio + timedelta(hours=1),
                fin=ahora,
            ),
        ]
        nota = NotaOrden(orden=orden, usuario=usuario, texto="Nota transaccional")
        recordatorio = RecordatorioMantenimiento(
            vehiculo=vehiculo,
            servicio=servicio,
            descripcion="Recordatorio transaccional",
            km_objetivo=10000,
        )
        encuesta = EncuestaSatisfaccion(orden=orden, calificacion=5)
        s.add_all(
            [
                cita,
                plantilla,
                inspeccion,
                punto,
                foto,
                dano,
                auto,
                prestamo,
                *tiempos,
                nota,
                recordatorio,
                encuesta,
            ]
        )
        s.flush()
        s.refresh(auto)
        assert auto.disponible is False, "El préstamo no ocupó el auto"
        assert cita in orden.citas and punto in inspeccion.puntos
        assert dano in foto.danos and encuesta is orden.encuesta

        prestamo.fecha_regreso = ahora
        prestamo.km_regreso = 1100
        prestamo.nivel_combustible_regreso = 65
        prestamo.usuario_recibido = usuario
        s.flush()
        s.refresh(auto)
        s.refresh(prestamo)
        assert auto.disponible is True, "La devolución no liberó el auto"
        assert auto.kilometraje_actual == 1100, "No se actualizó el kilometraje"
        assert prestamo.nivel_combustible_regreso == 65

        # Un préstamo histórico y otro abierto para el mismo auto comprueban
        # que el índice único es parcial y no limita todo el historial.
        segundo_prestamo = PrestamoCortesia(
            auto=auto,
            cliente=cliente,
            usuario_entregado=usuario,
            km_salida=1100,
            nivel_combustible_salida=65,
        )
        s.add(segundo_prestamo)
        s.flush()
        s.refresh(auto)
        assert auto.disponible is False

        print("integracion: OK (13 tablas, relaciones y triggers de cortesía)")
        print("combustible_regreso:", prestamo.nivel_combustible_regreso)
        print("kilometraje_actual:", auto.kilometraje_actual)
    except Exception:
        s.rollback()
        raise

    s.rollback()
    despues = conteos(s)
    assert antes == despues, "El rollback no restauró los conteos originales"
    print("rollback: OK; no quedó ningún dato de prueba guardado")
