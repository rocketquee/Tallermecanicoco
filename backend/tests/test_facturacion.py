"""Pruebas de cierre, snapshot CFDI DEMO y cancelación de facturas."""

from datetime import datetime
from decimal import Decimal
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from uuid import UUID
from xml.etree import ElementTree as ET

from fastapi import HTTPException

from app.models import (
    Autorizacion,
    Bitacora,
    Cliente,
    DetalleOrden,
    Factura,
    HistorialEtapa,
    OrdenServicio,
    Refaccion,
    Servicio,
    Usuario,
)
from app.routers.facturacion import (
    autorizar_entrega_con_saldo,
    cancelar_factura,
    confirmar_timbrado,
    facturar_y_entregar,
)
from app.schemas.facturacion import (
    AutorizacionSaldoIn,
    CancelacionFacturaIn,
    ConfirmarTimbradoIn,
    FacturaCreateIn,
)
from app.services.cfdi import (
    ADVERTENCIA_DEMO,
    construir_snapshot,
    generar_documento_html,
    generar_xml,
    validar_receptor,
)
from app.services.finanzas import SaldoOrden


def resultado(valor) -> Mock:
    salida = Mock()
    salida.first.return_value = valor
    return salida


def saldo(valor: str) -> SaldoOrden:
    return SaldoOrden(
        total=Decimal("1160.00"),
        pagado=Decimal("1160.00") - Decimal(valor),
        numero_pagos=1,
        ultimo_pago=None,
    )


def orden_fiscal() -> OrdenServicio:
    cliente = Cliente(
        id=1,
        nombre="Cliente DEMO",
        rfc="XAXX010101000",
        razon_social="Cliente DEMO SA",
        regimen_fiscal="601",
        codigo_postal="00000",
        descuento_mano_obra=Decimal("10.00"),
    )
    servicio = Servicio(id=1, nombre="Mano de obra DEMO")
    refaccion = Refaccion(id=1, nombre="Pieza DEMO")
    return OrdenServicio(
        id=1,
        cliente=cliente,
        estado="Listo",
        activo=True,
        total_piezas=Decimal("500.00"),
        total_mano_obra=Decimal("450.00"),
        subtotal=Decimal("950.00"),
        iva=Decimal("152.00"),
        total=Decimal("1102.00"),
        detalles=[
            DetalleOrden(
                id=1,
                servicio_id=1,
                servicio=servicio,
                cantidad=1,
                precio_unitario=Decimal("500.00"),
                activo=True,
            ),
            DetalleOrden(
                id=2,
                refaccion_id=1,
                refaccion=refaccion,
                cantidad=1,
                precio_unitario=Decimal("500.00"),
                activo=True,
            ),
        ],
    )


def payload() -> FacturaCreateIn:
    return FacturaCreateIn(
        uso_cfdi="G03",
        forma_pago="03",
        metodo_pago="PUE",
        acepta_demo=True,
    )


class SnapshotCfdiTest(unittest.TestCase):
    def test_snapshot_conserva_descuento_impuestos_y_marca_demo(self) -> None:
        snapshot = construir_snapshot(orden_fiscal(), payload(), 9)

        self.assertEqual("DEMO", snapshot["Serie"])
        self.assertEqual("00000", snapshot["LugarExpedicion"])
        self.assertEqual("G03", snapshot["Receptor"]["UsoCFDI"])
        self.assertEqual(2, len(snapshot["Conceptos"]))
        servicio = next(c for c in snapshot["Conceptos"] if c["ClaveUnidad"] == "E48")
        self.assertEqual("50.00", servicio["Descuento"])
        self.assertEqual("450.00", servicio["Base"])
        self.assertEqual("72.00", servicio["Iva"])
        self.assertEqual(ADVERTENCIA_DEMO, snapshot["Advertencia"])

        xml = generar_xml(snapshot)
        ET.fromstring(xml)
        self.assertIn("DOCUMENTO_DEMO", xml)
        html = generar_documento_html(snapshot)
        self.assertIn("APEX", html)
        self.assertIn("NO ES UN CFDI VÁLIDO", html)

    def test_rechaza_un_cliente_sin_datos_fiscales(self) -> None:
        orden = orden_fiscal()
        orden.cliente.rfc = None
        orden.cliente.regimen_fiscal = None

        with self.assertRaises(ValueError) as error:
            validar_receptor(orden)

        self.assertIn("RFC", str(error.exception))
        self.assertIn("régimen fiscal", str(error.exception))


class FacturarOrdenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.orden = orden_fiscal()
        self.admin = Usuario(id=1, nombre="Administrador", rol="Administrador")

    def preparar_db(self, autorizacion=None, consultar_autorizacion: bool = False) -> Mock:
        db = Mock()
        llamadas = [resultado(self.orden), resultado(None)]
        if consultar_autorizacion:
            llamadas.append(resultado(autorizacion))
        db.scalars.side_effect = llamadas

        def asignar_id() -> None:
            factura = next(
                llamada.args[0]
                for llamada in db.add.call_args_list
                if isinstance(llamada.args[0], Factura)
            )
            factura.id = 9
            factura.created_at = datetime(2026, 12, 1, 12, 0)

        db.flush.side_effect = asignar_id
        return db

    def test_genera_factura_y_entrega_en_una_sola_transaccion(self) -> None:
        db = self.preparar_db()

        with patch("app.routers.facturacion.saldo_de_orden", return_value=saldo("0.00")):
            factura = facturar_y_entregar(1, payload(), self.admin, db)

        self.assertEqual("DEMO-BORRADOR-9", factura.numero_factura)
        self.assertEqual("Entregado", self.orden.estado)
        self.assertEqual(1, factura.datos_cfdi["OrdenId"])
        agregados = [llamada.args[0] for llamada in db.add.call_args_list]
        self.assertTrue(any(isinstance(x, HistorialEtapa) for x in agregados))
        self.assertTrue(any(isinstance(x, Bitacora) for x in agregados))
        db.commit.assert_called_once_with()
        db.rollback.assert_not_called()

    def test_permite_entrega_con_saldo_solo_con_autorizacion(self) -> None:
        autorizacion = Autorizacion(tipo="Saldo_Pendiente", aprobado=True)
        db = self.preparar_db(autorizacion, consultar_autorizacion=True)

        with patch("app.routers.facturacion.saldo_de_orden", return_value=saldo("100.00")):
            factura = facturar_y_entregar(1, payload(), self.admin, db)

        self.assertEqual("Entregado", self.orden.estado)
        self.assertIsNotNone(factura.datos_cfdi)

    def test_bloquea_saldo_sin_autorizacion(self) -> None:
        db = self.preparar_db(consultar_autorizacion=True)

        with patch("app.routers.facturacion.saldo_de_orden", return_value=saldo("100.00")):
            with self.assertRaises(HTTPException) as error:
                facturar_y_entregar(1, payload(), self.admin, db)

        self.assertEqual(409, error.exception.status_code)
        self.assertIn("saldo pendiente", error.exception.detail)
        self.assertEqual("Listo", self.orden.estado)
        db.commit.assert_not_called()

    def test_exige_estado_listo(self) -> None:
        self.orden.estado = "Reparacion"
        db = Mock()
        db.scalars.return_value = resultado(self.orden)

        with self.assertRaises(HTTPException) as error:
            facturar_y_entregar(1, payload(), self.admin, db)

        self.assertEqual(409, error.exception.status_code)
        db.commit.assert_not_called()


class AutorizacionSaldoTest(unittest.TestCase):
    def test_registra_autorizacion_para_entregar_con_saldo(self) -> None:
        orden = orden_fiscal()
        admin = Usuario(id=1, nombre="Administrador", rol="Administrador")
        db = Mock()
        db.scalars.side_effect = [resultado(orden), resultado(None)]

        def asignar_id() -> None:
            autorizacion = next(
                llamada.args[0]
                for llamada in db.add.call_args_list
                if isinstance(llamada.args[0], Autorizacion)
            )
            autorizacion.id = 4

        db.flush.side_effect = asignar_id
        with patch("app.routers.facturacion.saldo_de_orden", return_value=saldo("100.00")):
            salida = autorizar_entrega_con_saldo(
                1, AutorizacionSaldoIn(motivo="Cliente de confianza"), admin, db
            )

        self.assertEqual("Aprobada", salida.estado)
        self.assertEqual(Decimal("100.00"), salida.saldo)
        db.commit.assert_called_once_with()


class CancelacionFacturaTest(unittest.TestCase):
    def test_cancela_con_motivo_usuario_y_bitacora(self) -> None:
        factura = Factura(id=9, orden_id=1, estado="Borrador", activo=True)
        admin = Usuario(id=1, nombre="Administrador", rol="Administrador")
        db = Mock()
        db.get.return_value = factura

        salida = cancelar_factura(
            9,
            CancelacionFacturaIn(motivo="Comprobante DEMO capturado por error"),
            admin,
            db,
        )

        self.assertEqual("Cancelada", salida.estado)
        self.assertEqual("Administrador", salida.cancelada_por)
        self.assertIsNotNone(salida.fecha_cancelacion)
        self.assertTrue(salida.activo)
        agregados = [llamada.args[0] for llamada in db.add.call_args_list]
        self.assertTrue(any(isinstance(x, Bitacora) for x in agregados))
        db.commit.assert_called_once_with()

    def test_no_permite_cancelar_dos_veces(self) -> None:
        factura = Factura(id=9, estado="Cancelada")
        db = Mock()
        db.get.return_value = factura

        with self.assertRaises(HTTPException) as error:
            cancelar_factura(
                9,
                CancelacionFacturaIn(motivo="Segunda cancelación"),
                Usuario(id=1, nombre="Administrador", rol="Administrador"),
                db,
            )

        self.assertEqual(409, error.exception.status_code)
        db.commit.assert_not_called()


class ConfiguracionRealCfdiTest(unittest.TestCase):
    def test_modo_real_usa_emisor_claves_y_logo_configurados(self) -> None:
        orden = orden_fiscal()
        orden.cliente.rfc = "BBB010101BBB"
        orden.cliente.codigo_postal = "12345"
        for linea in orden.detalles:
            catalogo = linea.servicio or linea.refaccion
            catalogo.clave_prod_serv = "80101500"
            catalogo.clave_unidad = "E48" if linea.servicio else "H87"

        assets = Path("assets").resolve()
        with tempfile.TemporaryDirectory(dir=assets) as temporal:
            logo = Path(temporal) / "logo.png"
            logo.write_bytes(b"logo-de-pruebas")
            with patch.multiple(
                "app.services.cfdi.settings",
                CFDI_MODO_DEMO=False,
                CFDI_SERIE="A",
                CFDI_EMISOR_RFC="AAA010101AAA",
                CFDI_EMISOR_NOMBRE="Taller real de prueba",
                CFDI_EMISOR_REGIMEN_FISCAL="601",
                CFDI_EMISOR_CODIGO_POSTAL="12345",
                CFDI_EMISOR_LOGO=f"{Path(temporal).name}/{logo.name}",
            ):
                snapshot = construir_snapshot(orden, payload(), 10)
                html = generar_documento_html(snapshot)

        self.assertEqual("A", snapshot["Serie"])
        self.assertEqual("AAA010101AAA", snapshot["Emisor"]["Rfc"])
        self.assertEqual("", snapshot["Certificado"])
        self.assertEqual("80101500", snapshot["Conceptos"][0]["ClaveProdServ"])
        self.assertIn("data:image/png;base64", html)

    def test_modo_real_rechaza_un_concepto_sin_claves_sat(self) -> None:
        orden = orden_fiscal()
        orden.cliente.rfc = "BBB010101BBB"
        orden.cliente.codigo_postal = "12345"

        with patch("app.services.cfdi._ruta_logo") as ruta_logo:
            ruta_logo.return_value.is_file.return_value = True
            with patch.multiple(
                "app.services.cfdi.settings",
                CFDI_MODO_DEMO=False,
                CFDI_EMISOR_RFC="AAA010101AAA",
                CFDI_EMISOR_NOMBRE="Taller real de prueba",
                CFDI_EMISOR_REGIMEN_FISCAL="601",
                CFDI_EMISOR_CODIGO_POSTAL="12345",
                CFDI_EMISOR_LOGO="logo.png",
            ):
                with self.assertRaises(ValueError) as error:
                    construir_snapshot(orden, payload(), 10)

        self.assertIn("no tiene clave_prod_serv", str(error.exception))


class ConfirmarTimbradoTest(unittest.TestCase):
    def test_registra_uuid_y_timbre_en_snapshot_y_xml(self) -> None:
        factura = Factura(
            id=9,
            orden_id=1,
            estado="Borrador",
            datos_cfdi=construir_snapshot(orden_fiscal(), payload(), 9),
        )
        db = Mock()
        db.get.return_value = factura
        uuid = UUID("123e4567-e89b-12d3-a456-426614174000")
        payload_timbrado = ConfirmarTimbradoIn(
            numero_factura="A-100",
            uuid_cfdi=uuid,
            fecha_timbrado=datetime(2026, 12, 1, 12, 30),
            rfc_pac="AAA010101AAA",
            no_certificado_sat="000010000001",
            sello_cfdi="sello-demo",
            sello_sat="sello-sat-demo",
        )

        salida = confirmar_timbrado(
            9,
            payload_timbrado,
            Usuario(id=1, nombre="Administrador", rol="Administrador"),
            db,
        )

        self.assertEqual("Timbrada", salida.estado)
        self.assertEqual(str(uuid), salida.uuid_cfdi)
        self.assertEqual(str(uuid), salida.datos_cfdi["TimbreFiscalDigital"]["UUID"])
        self.assertIn(str(uuid), generar_xml(salida.datos_cfdi))
        db.commit.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
