import unittest
from requisitos_prueba import pendientes


class RequisitosTest(unittest.TestCase):
    def test_vacio_y_actuador_desconocido(self):
        self.assertIn("plantilla de datos no disponible", pendientes("Rueda DI", None))
        self.assertIn("actuador desconocido", pendientes("Otro", {}))

    def test_no_habilita_por_datos_completos(self):
        datos = {
            "placa": {"variante_y_pines_verificados": True},
            "seguridad": {"parada_fisica_cableado_y_efecto_verificados": True,
                          "niveles_arranque_verificados": True},
            "base": {"driver_modelo_confirmado": "ejemplo", "radio_efectivo_m": 0.1,
                     "cuentas_cuadratura_x4_por_vuelta_rueda": 100, "periodo_control_s": 0.02,
                     "limite_velocidad_rad_s": 1,
                     "ruedas": {"DI": {"signo_encoder": 1, "kp": 0, "ki": 0}}},
            "brazo": {"canales_pca_y_limites_confirmados": True, "comportamiento_fallo_verificado": True}}
        for nombre in ("Rueda DI", "Servo q1"):
            faltan = pendientes(nombre, datos)
            self.assertEqual(len(faltan), 1)
            self.assertIn("firmware de actuación", faltan[0])
        datos["base"]["ruedas"]["DI"]["signo_encoder"] = True
        self.assertIn("signo de encoder", pendientes("Rueda DI", datos))


if __name__ == "__main__":
    unittest.main()
