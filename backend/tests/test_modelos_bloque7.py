"""Pruebas sin base de datos para los modelos ORM del Bloque 7 (Premium)."""

from datetime import datetime
import unittest

from sqlalchemy import CheckConstraint
from sqlalchemy.orm import configure_mappers

from app.core.database import Base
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
    PrestamoCortesia,
    RecordatorioMantenimiento,
    Servicio,
    TiempoTrabajo,
    Usuario,
    Vehiculo,
)


class ModelosBloque7Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        configure_mappers()

    def test_registra_las_trece_tablas_nuevas(self) -> None:
        esperadas = {
            "catalogo_marcas",
            "catalogo_modelos",
            "citas",
            "plantilla_inspeccion",
            "inspecciones",
            "inspeccion_puntos",
            "danos_vehiculo",
            "autos_cortesia",
            "prestamos_cortesia",
            "tiempos_trabajo",
            "notas_orden",
            "recordatorios_mantenimiento",
            "encuestas_satisfaccion",
        }
        self.assertTrue(esperadas.issubset(Base.metadata.tables))
        self.assertEqual(35, len(Base.metadata.tables))

    def test_relaciones_bidireccionales(self) -> None:
        marca = CatalogoMarca(nombre="Marca de prueba")
        modelo = CatalogoModelo(marca=marca, nombre="Modelo de prueba")
        cliente = Cliente(nombre="Cliente de prueba")
        vehiculo = Vehiculo(
            cliente=cliente,
            modelo_catalogo=modelo,
            placas="PRUEBA-7",
            marca="Marca",
            modelo="Modelo",
            anio=2026,
        )
        mecanico = Mecanico(nombre="Mecánico de prueba")
        servicio = Servicio(nombre="Servicio de prueba")
        usuario = Usuario(
            nombre="Usuario de prueba",
            correo="bloque7@example.com",
            password_hash="hash_de_prueba",
            rol="Administrador",
        )
        orden = OrdenServicio(cliente=cliente, vehiculo=vehiculo, mecanico=mecanico)

        cita = Cita(
            cliente=cliente,
            vehiculo=vehiculo,
            servicio=servicio,
            mecanico=mecanico,
            creador=usuario,
            orden=orden,
            fecha_hora=datetime(2026, 12, 1, 10, 0),
        )
        self.assertIn(modelo, marca.modelos)
        self.assertIn(vehiculo, modelo.vehiculos)
        self.assertIn(cita, cliente.citas)
        self.assertIn(cita, vehiculo.citas)
        self.assertIn(cita, servicio.citas)
        self.assertIn(cita, mecanico.citas)
        self.assertIn(cita, usuario.citas_creadas)
        self.assertIn(cita, orden.citas)

        inspeccion = Inspeccion(orden=orden, usuario=usuario, tipo="Recepcion")
        punto = InspeccionPunto(
            inspeccion=inspeccion,
            categoria="Frenos",
            punto="Discos",
            estado="Bueno",
        )
        self.assertIn(inspeccion, orden.inspecciones)
        self.assertIn(inspeccion, usuario.inspecciones_realizadas)
        self.assertIn(punto, inspeccion.puntos)

        foto = FotoVehiculo(
            orden=orden,
            usuario_subida=usuario,
            url_foto="prueba.jpg",
            etapa="Ingreso",
        )
        dano = DanoVehiculo(
            orden=orden,
            foto=foto,
            usuario=usuario,
            zona="Defensa",
            tipo="Rayón",
        )
        self.assertIn(foto, usuario.fotos_subidas)
        self.assertIn(dano, orden.danos)
        self.assertIn(dano, foto.danos)
        self.assertIn(dano, usuario.danos_registrados)

        auto = AutoCortesia(placas="CORTESIA-7", marca="Marca", modelo="Modelo")
        prestamo = PrestamoCortesia(
            auto=auto,
            cliente=cliente,
            orden=orden,
            usuario_entregado=usuario,
            usuario_recibido=usuario,
            km_salida=100,
            nivel_combustible_regreso=60,
        )
        self.assertIn(prestamo, auto.prestamos)
        self.assertIn(prestamo, cliente.prestamos_cortesia)
        self.assertIn(prestamo, orden.prestamos_cortesia)
        self.assertIn(prestamo, usuario.prestamos_entregados)
        self.assertIn(prestamo, usuario.prestamos_recibidos)

        tiempo = TiempoTrabajo(orden=orden, mecanico=mecanico, tarea="Diagnóstico")
        nota = NotaOrden(orden=orden, usuario=usuario, texto="Nota de prueba")
        recordatorio = RecordatorioMantenimiento(
            vehiculo=vehiculo,
            servicio=servicio,
            descripcion="Cambio de aceite",
            km_objetivo=10000,
        )
        encuesta = EncuestaSatisfaccion(orden=orden, calificacion=5)
        self.assertIn(tiempo, orden.tiempos_trabajo)
        self.assertIn(tiempo, mecanico.tiempos_trabajo)
        self.assertIn(nota, orden.notas)
        self.assertIn(nota, usuario.notas_orden)
        self.assertIn(recordatorio, vehiculo.recordatorios)
        self.assertIn(recordatorio, servicio.recordatorios)
        self.assertIs(encuesta, orden.encuesta)

    def test_indices_parciales_y_restricciones(self) -> None:
        prestamo = Base.metadata.tables["prestamos_cortesia"]
        indice_prestamo = next(i for i in prestamo.indexes if i.name == "uq_prestamo_abierto")
        self.assertEqual(
            "fecha_regreso IS NULL AND activo = TRUE",
            str(indice_prestamo.dialect_options["postgresql"]["where"]),
        )

        tiempos = Base.metadata.tables["tiempos_trabajo"]
        indice_tiempo = next(i for i in tiempos.indexes if i.name == "uq_tiempo_abierto")
        self.assertEqual(
            "fin IS NULL AND activo = TRUE",
            str(indice_tiempo.dialect_options["postgresql"]["where"]),
        )

        restricciones_esperadas = {
            "citas": "ck_citas_duracion",
            "inspecciones": "ck_inspecciones_combustible",
            "fotos_vehiculo": "ck_fotos_tamano",
            "prestamos_cortesia": "ck_prestamos_km",
            "tiempos_trabajo": "ck_tiempos_fin",
            "recordatorios_mantenimiento": "ck_recordatorio_objetivo",
            "encuestas_satisfaccion": "ck_encuesta_calificacion",
        }
        for tabla, nombre in restricciones_esperadas.items():
            with self.subTest(tabla=tabla):
                nombres = {
                    constraint.name
                    for constraint in Base.metadata.tables[tabla].constraints
                    if isinstance(constraint, CheckConstraint)
                }
                self.assertIn(nombre, nombres)

        self.assertIn("nivel_combustible_regreso", prestamo.columns)
        nombres_prestamo = {
            constraint.name
            for constraint in prestamo.constraints
            if isinstance(constraint, CheckConstraint)
        }
        self.assertIn("ck_prestamos_combustible_regreso", nombres_prestamo)

    def test_las_relaciones_no_permiten_borrado_fisico_en_cascada(self) -> None:
        for relacion in (
            CatalogoMarca.modelos,
            Inspeccion.puntos,
            AutoCortesia.prestamos,
        ):
            self.assertNotIn("delete-orphan", relacion.property.cascade)
            self.assertNotIn("delete", relacion.property.cascade)


if __name__ == "__main__":
    unittest.main()
