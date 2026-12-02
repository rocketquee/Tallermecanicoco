"""Pruebas de administración de usuarios, catálogos, parámetros y pólizas."""

from datetime import date, datetime
from decimal import Decimal
import unittest
from unittest.mock import Mock

from fastapi import HTTPException

from app.models import Bitacora, Parametro, PolizaSeguro, Usuario, Vehiculo
from app.routers.mecanicos import crear_mecanico
from app.routers.parametros import actualizar_parametro
from app.routers.polizas import actualizar_poliza, crear_poliza
from app.routers.servicios import actualizar_servicio
from app.routers.usuarios import actualizar_usuario, crear_usuario
from app.schemas.mecanicos import MecanicoCreateIn
from app.schemas.parametros import ParametroUpdateIn
from app.schemas.polizas import PolizaCreateIn, PolizaUpdateIn
from app.schemas.servicios import ServicioUpdateIn
from app.schemas.usuarios import UsuarioCreateIn, UsuarioUpdateIn
from app.core.security import verify_password


class UsuariosAdministracionTest(unittest.TestCase):
    def test_crea_usuario_con_hash_y_bitacora_sin_exponer_password(self) -> None:
        admin = Usuario(id=1, nombre="Administrador", rol="Administrador")
        db = Mock()

        def asignar_id() -> None:
            usuario = next(
                llamada.args[0]
                for llamada in db.add.call_args_list
                if isinstance(llamada.args[0], Usuario)
            )
            usuario.id = 9

        db.flush.side_effect = asignar_id
        salida = crear_usuario(
            UsuarioCreateIn(
                nombre="Usuario Nuevo",
                correo=" NUEVO@example.com ",
                password="Clave-Secreta-8",
                rol="Recepcion",
            ),
            admin,
            db,
        )

        self.assertEqual("nuevo@example.com", salida.correo)
        self.assertNotEqual("Clave-Secreta-8", salida.password_hash)
        self.assertTrue(verify_password("Clave-Secreta-8", salida.password_hash))
        agregados = [llamada.args[0] for llamada in db.add.call_args_list]
        self.assertTrue(any(isinstance(x, Bitacora) for x in agregados))
        db.commit.assert_called_once_with()

    def test_no_permite_que_el_admin_se_desactive_a_si_mismo(self) -> None:
        admin = Usuario(id=1, nombre="Administrador", rol="Administrador", activo=True)
        db = Mock()
        db.get.return_value = admin

        with self.assertRaises(HTTPException) as error:
            actualizar_usuario(
                1,
                UsuarioUpdateIn(activo=False),
                admin,
                db,
            )

        self.assertEqual(400, error.exception.status_code)
        db.commit.assert_not_called()


class CatalogosAdministracionTest(unittest.TestCase):
    def test_crea_mecanico_con_bitacora(self) -> None:
        db = Mock()
        salida = crear_mecanico(
            MecanicoCreateIn(nombre="Mecánico Nuevo", especialidad="Suspensión"),
            Usuario(id=1, nombre="Admin"),
            db,
        )

        self.assertEqual("Mecánico Nuevo", salida.nombre)
        agregados = [llamada.args[0] for llamada in db.add.call_args_list]
        self.assertTrue(any(isinstance(x, Bitacora) for x in agregados))
        db.commit.assert_called_once_with()

    def test_actualiza_servicio_y_claves_sat(self) -> None:
        from app.models import Servicio

        servicio = Servicio(id=1, nombre="Diagnóstico", activo=True)
        db = Mock()
        db.get.return_value = servicio

        salida = actualizar_servicio(
            1,
            ServicioUpdateIn(
                precio_mano_obra=Decimal("1500.00"),
                clave_prod_serv="80101500",
                clave_unidad="E48",
            ),
            Usuario(id=1, nombre="Admin"),
            db,
        )

        self.assertEqual(Decimal("1500.00"), salida.precio_mano_obra)
        self.assertEqual("80101500", salida.clave_prod_serv)
        self.assertEqual("E48", salida.clave_unidad)
        db.commit.assert_called_once_with()

    def test_actualiza_tolerancia_y_rechaza_valor_invalido(self) -> None:
        parametro = Parametro(
            id=1,
            clave="tolerancia_reautorizacion",
            valor="5",
            activo=True,
        )
        db = Mock()
        db.get.return_value = parametro
        salida = actualizar_parametro(
            1,
            ParametroUpdateIn(valor="10", descripcion="Tolerancia demo"),
            Usuario(id=1, nombre="Admin"),
            db,
        )
        self.assertEqual("10", salida.valor)
        db.commit.assert_called_once_with()

        with self.assertRaises(HTTPException) as error:
            actualizar_parametro(
                1,
                ParametroUpdateIn(valor="cinco"),
                Usuario(id=1, nombre="Admin"),
                db,
            )
        self.assertEqual(400, error.exception.status_code)


class PolizasAdministracionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.vehiculo = Vehiculo(id=1, placas="ABC-001", activo=True)
        self.admin = Usuario(id=1, nombre="Admin")

    def test_crea_poliza_vinculada(self) -> None:
        db = Mock()
        db.get.return_value = self.vehiculo

        def asignar_id() -> None:
            poliza = next(
                llamada.args[0]
                for llamada in db.add.call_args_list
                if isinstance(llamada.args[0], PolizaSeguro)
            )
            poliza.id = 3

        db.flush.side_effect = asignar_id
        db.refresh.side_effect = lambda poliza: (
            setattr(poliza, "activo", True),
            setattr(poliza, "vehiculo", self.vehiculo),
            setattr(poliza, "created_at", datetime(2026, 12, 1, 12, 0)),
        )
        salida = crear_poliza(
            PolizaCreateIn(
                vehiculo_id=1,
                aseguradora="Aseguradora DEMO",
                numero_poliza="POL-3",
                vigencia_inicio=date(2026, 1, 1),
                vigencia_fin=date(2027, 1, 1),
            ),
            self.admin,
            db,
        )

        self.assertEqual("ABC-001", salida.vehiculo_placas)
        self.assertEqual("POL-3", salida.numero_poliza)
        db.commit.assert_called_once_with()

    def test_no_permite_vigencia_fin_anterior_al_inicio(self) -> None:
        poliza = PolizaSeguro(
            id=3,
            vehiculo_id=1,
            vigencia_inicio=date(2026, 1, 1),
            vigencia_fin=date(2027, 1, 1),
        )
        db = Mock()
        db.get.return_value = poliza

        with self.assertRaises(HTTPException) as error:
            actualizar_poliza(
                3,
                PolizaUpdateIn(vigencia_fin=date(2025, 1, 1)),
                self.admin,
                db,
            )

        self.assertEqual(400, error.exception.status_code)
        db.commit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
