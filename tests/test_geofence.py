import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from robo_rocador.geofence import Geofence  # noqa: E402

RETANGULO = [(0, 0), (20, 0), (20, 12), (0, 12)]


class TestGeofence(unittest.TestCase):
    def setUp(self):
        self.geo = Geofence(RETANGULO, margem_m=0.8)

    def test_centro_dentro(self):
        self.assertTrue(self.geo.dentro(10, 6))

    def test_fora_do_poligono(self):
        self.assertFalse(self.geo.dentro(25, 6))
        self.assertFalse(self.geo.dentro(10, -1))

    def test_perto_da_borda_viola_margem(self):
        self.assertFalse(self.geo.dentro(0.3, 6))   # dentro, mas a 0,3 m da borda
        self.assertTrue(self.geo.dentro(0.9, 6))

    def test_previsao_de_saida(self):
        # a 1 m da borda leste, andando para leste a 0,8 m/s:
        # em 1,5 s estaria fora da margem -> não pode avançar
        self.assertTrue(self.geo.vai_sair(19.0, 6, vx=0.8, vy=0.0))
        self.assertFalse(self.geo.seguro_para_avancar(19.0, 6, 0.8, 0.0))
        # andando para o centro é seguro
        self.assertTrue(self.geo.seguro_para_avancar(19.0, 6, -0.8, 0.0))


if __name__ == "__main__":
    unittest.main()
