# tests/test_logica.py
# Pruebas automáticas de STELLAR ASSAULT.
#
# Comprueba:
# - Configuración de oleadas.
# - Supervivencia después del nivel 5.
# - Validación del nombre.
# - Ranking de diez resultados.
#
# No necesita abrir una ventana gráfica.

import tempfile
import unittest

from pathlib import Path

from config import (
    configuracion_oleada,
)

from ranking import (
    registrar,
    leer,
    nombre_valido,
)


class Pruebas(unittest.TestCase):

    def test_cinco_y_supervivencia(self):
        """Debe continuar después de la oleada 5."""

        # La quinta oleada requiere 30 objetivos.
        self.assertEqual(
            configuracion_oleada(5)["meta"],
            30
        )

        # La sexta oleada debe continuar aumentando
        # la dificultad.
        self.assertGreater(
            configuracion_oleada(6)["meta"],
            30
        )

        # Verificar límite de velocidad incluso
        # en oleadas muy avanzadas.
        self.assertLessEqual(
            configuracion_oleada(99)["rapidez"],
            1.85
        )

    def test_nombre(self):
        """Debe validar el nombre del jugador."""

        self.assertEqual(
            nombre_valido("  Ana  Maria "),
            "Ana Maria"
        )

        # Rechazar nombre vacío.
        self.assertIsNone(
            nombre_valido("")
        )

        # Rechazar nombre mayor a 15 caracteres.
        self.assertIsNone(
            nombre_valido("a" * 16)
        )

    def test_top_diez(self):
        """Debe conservar diez resultados."""

        # Crear carpeta temporal.
        with tempfile.TemporaryDirectory() as carpeta:

            ruta = (
                Path(carpeta)
                / "ranking.json"
            )

            # Registrar doce resultados.
            for i in range(12):

                resultado = registrar(
                    f"Alumno{i}",
                    i * 100,
                    1,
                    ruta
                )

                self.assertTrue(
                    resultado
                )

            # Recuperar clasificación.
            datos = leer(ruta)

            # Deben permanecer solo diez resultados.
            self.assertEqual(
                len(datos),
                10
            )

            # Comprobar mayor puntuación.
            self.assertEqual(
                datos[0]["puntos"],
                1100
            )

            # Comprobar menor resultado conservado.
            self.assertEqual(
                datos[-1]["puntos"],
                200
            )


if __name__ == "__main__":

    unittest.main()
