import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from robo_rocador import visao  # noqa: E402
from robo_rocador.telemetria import CentralComandos  # noqa: E402

GRAMA = (60, 160, 50)
CALCADA = (150, 150, 150)
TERRA = (120, 85, 55)
ASFALTO = (45, 45, 48)


class TestVisao(unittest.TestCase):
    def test_grama_e_verde_calcada_terra_asfalto_nao(self):
        self.assertTrue(visao.eh_verde_grama(GRAMA))
        self.assertFalse(visao.eh_verde_grama(CALCADA))
        self.assertFalse(visao.eh_verde_grama(TERRA))
        self.assertFalse(visao.eh_verde_grama(ASFALTO))

    def test_fracao_e_pode_avancar(self):
        amostra = [GRAMA] * 80 + [CALCADA] * 20
        self.assertAlmostEqual(visao.fracao_grama(amostra), 0.8)
        self.assertTrue(visao.pode_avancar(amostra))
        self.assertFalse(visao.pode_avancar([CALCADA] * 50 + [GRAMA] * 10))

    def test_pessoa_ou_animal(self):
        self.assertTrue(visao.tem_pessoa_ou_animal(["grama", "person"]))
        self.assertTrue(visao.tem_pessoa_ou_animal(["dog"]))
        self.assertFalse(visao.tem_pessoa_ou_animal(["grama", "arvore"]))


class TestTelemetria(unittest.TestCase):
    def test_comandos_validos_e_invalidos(self):
        central = CentralComandos()
        self.assertTrue(central.executar("iniciar")["ok"])
        self.assertEqual(central.estado.estado, "TRABALHANDO")
        self.assertTrue(central.executar("pausar")["ok"])
        self.assertTrue(central.executar("retornar")["ok"])
        self.assertFalse(central.executar("explodir")["ok"])

    def test_altura_de_corte_limitada(self):
        central = CentralComandos()
        self.assertTrue(central.definir_altura_corte(150)["ok"])
        self.assertFalse(central.definir_altura_corte(20)["ok"])
        self.assertFalse(central.definir_altura_corte(500)["ok"])


if __name__ == "__main__":
    unittest.main()
