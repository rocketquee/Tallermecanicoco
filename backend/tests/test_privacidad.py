"""Contrato de privacidad para clientes confidenciales y datos económicos."""

from datetime import datetime
from decimal import Decimal
import unittest

from app.core.privacidad import (
    CAMPOS_PRIVADOS,
    ETIQUETA_CONFIDENCIAL,
    cliente_visible,
    vehiculo_visible,
)
from app.models import Cliente, Usuario, Vehiculo


class PrivacidadTest(unittest.TestCase):
    def setUp(self) -> None:
        ahora = datetime(2026, 12, 1, 12, 0)
        self.cliente = Cliente(
            id=1,
            nombre="Persona confidencial",
            telefono1="5550000000",
            telefono2="5550000001",
            correo="privado@example.com",
            direccion="Dirección privada",
            nombre_asistente="Asistente",
            categoria="VIP",
            descuento_mano_obra=Decimal("10.00"),
            permite_pagos_parciales=True,
            confidencial=True,
            notas="Nota privada",
            rfc="RFC-PRIVADO",
            razon_social="Razón social privada",
            regimen_fiscal="612",
            codigo_postal="00000",
            activo=True,
            created_at=ahora,
            updated_at=ahora,
        )
        self.mecanico = Usuario(id=2, rol="Mecanico", activo=True)

    def test_mecanico_no_recibe_identidad_ni_condiciones_comerciales(self) -> None:
        visible = cliente_visible(self.cliente, self.mecanico)

        self.assertEqual(ETIQUETA_CONFIDENCIAL, visible.nombre)
        self.assertEqual(Decimal("0.00"), visible.descuento_mano_obra)
        self.assertFalse(visible.permite_pagos_parciales)
        for campo in CAMPOS_PRIVADOS:
            with self.subTest(campo=campo):
                self.assertIsNone(getattr(visible, campo))

    def test_recepcion_conserva_los_datos_autorizados(self) -> None:
        recepcion = Usuario(id=3, rol="Recepcion", activo=True)

        visible = cliente_visible(self.cliente, recepcion)

        self.assertEqual(self.cliente.nombre, visible.nombre)
        self.assertEqual(self.cliente.correo, visible.correo)
        self.assertEqual(Decimal("10.00"), visible.descuento_mano_obra)
        self.assertTrue(visible.permite_pagos_parciales)

    def test_el_valor_del_vehiculo_se_oculta_solo_al_mecanico(self) -> None:
        ahora = datetime(2026, 12, 1, 12, 0)
        vehiculo = Vehiculo(
            id=1,
            cliente_id=1,
            placas="CONF-001",
            marca="Porsche",
            modelo="911",
            anio=2026,
            valor_aproximado=Decimal("2500000.00"),
            activo=True,
            created_at=ahora,
            updated_at=ahora,
        )

        del_mecanico = vehiculo_visible(vehiculo, self.mecanico)
        de_recepcion = vehiculo_visible(
            vehiculo, Usuario(id=3, rol="Recepcion", activo=True)
        )

        self.assertIsNone(del_mecanico.valor_aproximado)
        self.assertEqual("CONF-001", del_mecanico.placas)
        self.assertEqual(Decimal("2500000.00"), de_recepcion.valor_aproximado)


if __name__ == "__main__":
    unittest.main()
