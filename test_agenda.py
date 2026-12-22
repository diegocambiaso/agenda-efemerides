"""Pruebas unitarias para el gestor CLI de efemérides."""

from contextlib import redirect_stderr, redirect_stdout
from datetime import date
import io
from pathlib import Path
import tempfile
import unittest

import agenda


class TestValidarFecha(unittest.TestCase):
    def test_fechas_validas(self):
        for fecha in ("01-01", "10-09", "12-22", "02-29"):
            with self.subTest(fecha=fecha):
                self.assertEqual(agenda.validar_fecha(fecha), fecha)

    def test_fechas_invalidas(self):
        for fecha in (
            "02-30",
            "13-01",
            "13-40",
            "00-10",
            "04-31",
            "1-5",
            "2024-10-09",
            "",
        ):
            with self.subTest(fecha=fecha):
                with self.assertRaises(ValueError):
                    agenda.validar_fecha(fecha)


class TestPersistencia(unittest.TestCase):
    def test_cargar_archivo_inexistente_devuelve_lista_vacia(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "no_existe.json"
            self.assertEqual(agenda.cargar_efemerides(ruta), [])

    def test_agregar_y_recargar_con_anio_y_etiquetas(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "efemerides.json"
            creado = agenda.agregar_efemeride(
                ruta,
                "10-09",
                "  Creación de la música rock  ",
                anio=1940,
                etiquetas="Rock, Música, rock,  ",
            )
            self.assertEqual(
                creado,
                {
                    "fecha": "10-09",
                    "titulo": "Creación de la música rock",
                    "anio": 1940,
                    "etiquetas": ["rock", "música"],
                },
            )

            contenido_crudo = ruta.read_text(encoding="utf-8")
            self.assertIn("Creación de la música rock", contenido_crudo)
            self.assertIn("música", contenido_crudo)
            self.assertNotIn("\\u00f3", contenido_crudo)

            recargadas = agenda.cargar_efemerides(ruta)
            self.assertEqual(recargadas, [creado])

    def test_agregar_sin_campos_opcionales(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "efemerides.json"
            creado = agenda.agregar_efemeride(ruta, "12-22", "Solsticio")
            self.assertEqual(
                creado,
                {
                    "fecha": "12-22",
                    "titulo": "Solsticio",
                    "anio": None,
                    "etiquetas": [],
                },
            )
            self.assertEqual(agenda.cargar_efemerides(ruta), [creado])

    def test_agregar_rechaza_titulo_vacio_y_fecha_invalida(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "efemerides.json"
            with self.assertRaises(ValueError):
                agenda.agregar_efemeride(ruta, "12-22", "   ")
            with self.assertRaises(ValueError):
                agenda.agregar_efemeride(ruta, "02-30", "Título válido")
            with self.assertRaises(ValueError):
                agenda.agregar_efemeride(ruta, "12-22", "Título", anio=True)
            self.assertFalse(ruta.exists())


class TestConsultas(unittest.TestCase):
    def setUp(self):
        self.lista = [
            {
                "fecha": "10-09",
                "titulo": "Nacimiento de John Lennon",
                "anio": 1940,
                "etiquetas": ["rock", "musica"],
            },
            {
                "fecha": "10-12",
                "titulo": "Encuentro de dos mundos",
                "anio": 1492,
                "etiquetas": ["historia"],
            },
            {
                "fecha": "12-22",
                "titulo": "Aniversario del proyecto",
                "anio": 2026,
                "etiquetas": ["musica", "codigo"],
            },
        ]

    def test_filtrar_por_fecha_exacta(self):
        resultado = agenda.consultar_efemerides(self.lista, fecha="10-09")
        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado[0]["titulo"], "Nacimiento de John Lennon")

    def test_filtrar_por_mes(self):
        resultado = agenda.consultar_efemerides(self.lista, mes=10)
        self.assertEqual(
            [e["fecha"] for e in resultado],
            ["10-09", "10-12"],
        )

    def test_filtrar_por_mes_invalido(self):
        for mes in (0, 13, True):
            with self.subTest(mes=mes):
                with self.assertRaises(ValueError):
                    agenda.consultar_efemerides(self.lista, mes=mes)

    def test_filtrar_por_etiqueta_sin_distinguir_mayusculas(self):
        resultado = agenda.consultar_efemerides(self.lista, etiqueta="MUSICA")
        self.assertEqual(
            [e["fecha"] for e in resultado],
            ["10-09", "12-22"],
        )

    def test_filtrar_por_etiqueta_vacia_lanza_error(self):
        with self.assertRaises(ValueError):
            agenda.consultar_efemerides(self.lista, etiqueta="   ")

    def test_filtros_combinados(self):
        resultado = agenda.consultar_efemerides(
            self.lista,
            mes=10,
            etiqueta="rock",
        )
        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado[0]["fecha"], "10-09")


class TestCLI(unittest.TestCase):
    def test_sin_argumentos_muestra_ayuda(self):
        salida = io.StringIO()
        with redirect_stdout(salida):
            codigo = agenda.main([])
        self.assertEqual(codigo, 0)
        self.assertIn("usage: agenda.py", salida.getvalue())

    def test_agregar_y_listar_con_archivo_antes_y_despues(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = str(Path(tmp) / "datos.json")

            salida_agregar = io.StringIO()
            with redirect_stdout(salida_agregar):
                codigo = agenda.main(
                    [
                        "agregar",
                        "10-09",
                        "Nacimiento de John Lennon",
                        "--anio",
                        "1940",
                        "--etiquetas",
                        "rock,musica",
                        "--archivo",
                        ruta,
                    ]
                )
            self.assertEqual(codigo, 0)
            self.assertIn("Nacimiento de John Lennon", salida_agregar.getvalue())

            salida_listar_despues = io.StringIO()
            with redirect_stdout(salida_listar_despues):
                codigo = agenda.main(
                    ["listar", "--mes", "10", "--archivo", ruta]
                )
            self.assertEqual(codigo, 0)
            self.assertIn("10-09 (1940) - Nacimiento de John Lennon", salida_listar_despues.getvalue())

            salida_listar_antes = io.StringIO()
            with redirect_stdout(salida_listar_antes):
                codigo = agenda.main(
                    ["--archivo", ruta, "listar", "--etiqueta", "rock"]
                )
            self.assertEqual(codigo, 0)
            self.assertIn("[rock, musica]", salida_listar_antes.getvalue())

    def test_hoy_con_y_sin_coincidencias(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = str(Path(tmp) / "hoy.json")

            salida_vacia = io.StringIO()
            with redirect_stdout(salida_vacia):
                codigo = agenda.main(["hoy", "--archivo", ruta])
            self.assertEqual(codigo, 0)
            self.assertIn("No se encontraron efemérides.", salida_vacia.getvalue())

            fecha_hoy = date.today().strftime("%m-%d")
            agenda.agregar_efemeride(ruta, fecha_hoy, "Evento de hoy")

            salida = io.StringIO()
            with redirect_stdout(salida):
                codigo = agenda.main(["hoy", "--archivo", ruta])
            self.assertEqual(codigo, 0)
            self.assertIn("Evento de hoy", salida.getvalue())

    def test_cli_fecha_invalida_devuelve_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = str(Path(tmp) / "datos.json")
            errores = io.StringIO()
            with redirect_stderr(errores):
                codigo = agenda.main(
                    ["agregar", "13-01", "Inválida", "--archivo", ruta]
                )
            self.assertEqual(codigo, 1)
            self.assertIn("Error:", errores.getvalue())


if __name__ == "__main__":
    unittest.main()
