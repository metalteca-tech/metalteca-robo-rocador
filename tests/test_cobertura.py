import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from robo_rocador.cobertura import MemoriaCorte, PlanejadorCobertura  # noqa: E402

RETANGULO = [(0, 0), (20, 0), (20, 12), (0, 12)]


class TestCobertura(unittest.TestCase):
    def test_gera_faixas_alternando_sentido(self):
        faixas = PlanejadorCobertura(RETANGULO).gerar_faixas()
        self.assertGreaterEqual(len(faixas), 10)
        # faixa 1 vai da esquerda p/ direita, faixa 2 volta (boustrophedon)
        self.assertLess(faixas[0][0][0], faixas[0][-1][0])
        self.assertGreater(faixas[1][0][0], faixas[1][-1][0])

    def test_faixas_dentro_da_area_com_margem(self):
        faixas = PlanejadorCobertura(RETANGULO, margem_m=0.8).gerar_faixas()
        for faixa in faixas:
            for x, y in faixa:
                self.assertGreaterEqual(x, 0.8 - 1e-9)
                self.assertLessEqual(x, 20 - 0.8 + 1e-9)
                self.assertGreaterEqual(y, 0.8)
                self.assertLessEqual(y, 12 - 0.8 + 1e-9)

    def test_poligono_concavo_recorta_faixas(self):
        # L: metade superior só existe à esquerda
        ele = [(0, 0), (20, 0), (20, 6), (10, 6), (10, 12), (0, 12)]
        faixas = PlanejadorCobertura(ele).gerar_faixas()
        altas = [f for f in faixas if f[0][1] > 6]
        self.assertTrue(altas)
        for faixa in altas:
            for x, _ in faixa:
                self.assertLessEqual(x, 10 - 0.8 + 1e-9)

    def test_memoria_so_marca_cortando_de_verdade(self):
        memoria = MemoriaCorte(RETANGULO)
        self.assertFalse(memoria.marcar(5, 5, embreagem_on=False, rpm_ok=True))
        self.assertFalse(memoria.marcar(5, 5, embreagem_on=True, rpm_ok=False))
        self.assertEqual(memoria.percentual(), 0.0)
        self.assertTrue(memoria.marcar(5, 5, embreagem_on=True, rpm_ok=True))
        self.assertGreater(memoria.percentual(), 0.0)


if __name__ == "__main__":
    unittest.main()
