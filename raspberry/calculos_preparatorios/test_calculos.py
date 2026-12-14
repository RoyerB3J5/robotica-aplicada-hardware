import math
import unittest
from calculos import trayectoria_quintica, ruedas_diferenciales


class CalculosTest(unittest.TestCase):
    def test_extremos_y_medio(self):
        inicio, fin = (0., 1., -1., 2.), (2., 3., 1., 0.)
        for t, esperado in ((-1, inicio), (0, inicio), (2, fin), (3, fin)):
            r = trayectoria_quintica(inicio, fin, 2, t)
            self.assertEqual(r.posicion, esperado)
            self.assertEqual(r.velocidad, (0.,)*4)
            self.assertEqual(r.aceleracion, (0.,)*4)
        r = trayectoria_quintica(inicio, fin, 2, 1)
        self.assertEqual(r.posicion, (1., 2., 0., 1.))
        self.assertEqual(r.aceleracion, (0.,)*4)

    def test_invalidos(self):
        for duracion in (0, -1, math.inf, math.nan):
            with self.assertRaises(ValueError):
                trayectoria_quintica((0,)*4, (1,)*4, duracion, 0)
        with self.assertRaises(ValueError):
            trayectoria_quintica((0,)*3, (1,)*4, 1, 0)
        with self.assertRaises(ValueError):
            ruedas_diferenciales(1, 0, .325, 0)

    def test_ruedas(self):
        self.assertEqual(ruedas_diferenciales(1, 0, .325, .1), (10., 10.))
        izq, der = ruedas_diferenciales(0, 1, .325, .1)
        self.assertAlmostEqual(izq, -1.625)
        self.assertAlmostEqual(der, 1.625)


if __name__ == '__main__':
    unittest.main()
