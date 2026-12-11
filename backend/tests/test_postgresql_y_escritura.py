"""Pruebas de regresion para migracion PostgreSQL: Identity(), Boolean, schemas y errores BD."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from pydantic import ValidationError
from sqlalchemy import Boolean, Integer
from sqlalchemy.exc import DBAPIError, IntegrityError, SQLAlchemyError
from sqlalchemy.orm import configure_mappers

from app.core.database import Base
from app.core.db_errors import error_bd_a_http
from app.core.deps import get_current_user
from app.core.security import crear_token_acceso
import app.models  # noqa: F401
from app.models import Usuario
from app.schemas.citas import CitaCreate
from app.schemas.clientes import ClienteCreate
from app.schemas.dashboard import AutoCortesiaCreate, RecordatorioCreate
from app.schemas.refacciones import RefaccionCreateIn


class ModelosPostgresqlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        configure_mappers()

    def test_todas_las_tablas_con_id_entero_usan_identity(self) -> None:
        sin_identity: list[str] = []
        for nombre, tabla in Base.metadata.tables.items():
            if "id" not in tabla.c:
                continue
            col_id = tabla.c["id"]
            if isinstance(col_id.type, Integer) and col_id.primary_key:
                if col_id.identity is None:
                    sin_identity.append(nombre)
        self.assertEqual([], sin_identity)

    def test_campos_bandera_usan_boolean_nativo(self) -> None:
        banderas = {
            "activo",
            "confidencial",
            "permite_pagos_parciales",
            "es_especial",
            "requiere_autorizacion",
            "aprobado",
            "firma_conformidad",
            "es_lujo",
            "recogida_domicilio",
            "requiere_auto_cortesia",
            "firma_cliente",
            "es_previo",
            "disponible",
            "cumplido",
        }
        mal_tipados: list[str] = []
        for nombre, tabla in Base.metadata.tables.items():
            for col in tabla.columns:
                if col.name in banderas and not isinstance(col.type, Boolean):
                    mal_tipados.append(f"{nombre}.{col.name}={col.type}")
        self.assertEqual([], mal_tipados)


class SchemasCreacionTest(unittest.TestCase):
    def test_cliente_opcionales_vacios_se_convierten_a_none(self) -> None:
        c = ClienteCreate(
            nombre="  Cliente Prueba  ",
            nombre_asistente="   ",
            razon_social="",
            correo="",
            rfc="",
            codigo_postal="",
            permite_pagos_parciales=True,
            confidencial=False,
        )
        self.assertEqual("Cliente Prueba", c.nombre)
        self.assertIsNone(c.nombre_asistente)
        self.assertIsNone(c.razon_social)
        self.assertTrue(c.permite_pagos_parciales)
        self.assertFalse(c.confidencial)

    def test_booleanos_rechazan_enteros_mysql(self) -> None:
        with self.assertRaises(ValidationError):
            ClienteCreate(nombre="Test", confidencial=1)  # type: ignore[arg-type]
        with self.assertRaises(ValidationError):
            RefaccionCreateIn(
                nombre="Filtro",
                precio_costo=Decimal("100.00"),
                precio_venta=Decimal("200.00"),
                es_especial=0,  # type: ignore[arg-type]
            )

    def test_cita_acepta_iso_con_z_sin_typeerror(self) -> None:
        futura = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat().replace("+00:00", "Z")
        cita = CitaCreate(
            cliente_id=1,
            vehiculo_id=1,
            fecha_hora=futura,  # type: ignore[arg-type]
            motivo="Servicio mayor",
            recogida_domicilio=False,
            requiere_auto_cortesia=True,
        )
        self.assertIsNone(cita.fecha_hora.tzinfo)

    def test_auto_cortesia_create_no_pide_id(self) -> None:
        auto = AutoCortesiaCreate(
            placas="cor-003",
            marca="BMW",
            modelo="Serie 3",
            anio=0,
            disponible=True,
        )
        self.assertEqual("COR-003", auto.placas)
        self.assertIsNone(auto.anio)

    def test_recordatorio_exige_fecha_o_km(self) -> None:
        with self.assertRaises(ValidationError):
            RecordatorioCreate(vehiculo_id=1, descripcion="Cambio de aceite")


class ErroresPostgresqlYRlsTest(unittest.TestCase):
    def test_traduce_codigos_sqlstate_comunes(self) -> None:
        def _exc(pgcode: str, msg: str, constraint: str | None = None):
            orig = SimpleNamespace(
                pgcode=pgcode,
                diag=SimpleNamespace(
                    message_primary=msg,
                    message_detail=None,
                    constraint_name=constraint,
                ),
            )
            return IntegrityError("INSERT", {}, orig) if pgcode.startswith("23") else DBAPIError("INSERT", {}, orig)

        e_pkey = error_bd_a_http(_exc("23505", "duplicate key", "clientes_pkey"), "Error cliente")
        self.assertEqual(409, e_pkey.status_code)
        self.assertIn("secuencia autoincremental", e_pkey.detail)

        e_perm = error_bd_a_http(_exc("42501", "permission denied for table clientes"), "Error cliente")
        self.assertEqual(403, e_perm.status_code)
        self.assertIn("permission denied", e_perm.detail)

        e_col = error_bd_a_http(_exc("42703", 'column "clave_prod_serv" does not exist'), "Error servicio")
        self.assertEqual(500, e_col.status_code)
        self.assertIn("clave_prod_serv", e_col.detail)

    def test_rls_se_configura_incluso_si_falta_tokens_revocados(self) -> None:
        usuario = Usuario(
            id=1,
            nombre="Admin",
            correo="admin@example.com",
            rol="Administrador",
            mecanico_id=None,
            activo=True,
        )
        token, _ = crear_token_acceso(
            usuario_id=1, correo=usuario.correo, rol=usuario.rol
        )
        db = Mock()
        db.scalar.side_effect = SQLAlchemyError("relation tokens_revocados does not exist")
        db.get.return_value = usuario

        actual = get_current_user(token, db)
        self.assertIs(usuario, actual)
        db.rollback.assert_called_once()
        self.assertIn("app.rol", db.execute.call_args.args[0].text)


if __name__ == "__main__":
    unittest.main()
