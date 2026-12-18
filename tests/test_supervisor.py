import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from robo_rocador.supervisor import Entradas, Supervisor  # noqa: E402


class TestSupervisor(unittest.TestCase):
    def test_trabalho_normal(self):
        d = Supervisor().avaliar(Entradas())
        self.assertEqual(d.estado, "TRABALHANDO")
        self.assertTrue(d.embreagem)

    def test_estop_para_tudo(self):
        d = Supervisor().avaliar(Entradas(estop=True))
        self.assertEqual(d.estado, "EMERGENCIA")
        self.assertEqual(d.tracao, 0.0)
        self.assertFalse(d.embreagem)

    def test_perda_de_radio_para_tudo(self):
        d = Supervisor().avaliar(Entradas(radio_ok=False))
        self.assertEqual(d.estado, "EMERGENCIA")
        self.assertFalse(d.embreagem)

    def test_pessoa_desliga_lamina_imediatamente(self):
        d = Supervisor().avaliar(Entradas(pessoa_ou_animal=True))
        self.assertEqual(d.estado, "PESSOA_OU_ANIMAL_DETECTADO")
        self.assertEqual(d.tracao, 0.0)
        self.assertFalse(d.embreagem)
        self.assertTrue(d.alerta)

    def test_sem_rtk_nao_corta(self):
        d = Supervisor().avaliar(Entradas(rtk_fixo=False))
        self.assertEqual(d.estado, "AGUARDANDO_RTK")
        self.assertFalse(d.embreagem)

    def test_fora_do_geofence_e_inclinacao(self):
        self.assertEqual(
            Supervisor().avaliar(Entradas(dentro_geofence=False)).estado,
            "FORA_DO_GEOFENCE")
        self.assertEqual(
            Supervisor().avaliar(Entradas(inclinacao_graus=30)).estado,
            "INCLINACAO_EXCESSIVA")

    def test_obstaculo_ultrassonico_para_tracao(self):
        d = Supervisor().avaliar(Entradas(ultrassom_frente_m=0.4))
        self.assertEqual(d.estado, "OBSTACULO_A_FRENTE")
        self.assertEqual(d.tracao, 0.0)

    def test_queda_de_rpm_recua_e_sobe_deck(self):
        sup = Supervisor()
        d = sup.avaliar(Entradas(rpm=1800, acelerador_pct=85), agora_s=0.0)
        self.assertTrue(d.estado.startswith("RECUPERANDO_MOTOR"))
        self.assertLess(d.tracao, 0)          # ré
        self.assertGreater(d.subir_deck_mm, 0)
        # durante o recuo continua recuando, sem contar nova tentativa
        d2 = sup.avaliar(Entradas(rpm=1800, acelerador_pct=85), agora_s=1.0)
        self.assertLess(d2.tracao, 0)
        self.assertEqual(sup.tentativas, 1)
        # RPM recuperado zera as tentativas
        d3 = sup.avaliar(Entradas(rpm=3400), agora_s=3.0)
        self.assertEqual(d3.estado, "TRABALHANDO")
        self.assertEqual(sup.tentativas, 0)

    def test_limite_de_tentativas_desliga_e_alerta(self):
        sup = Supervisor(max_tentativas=3, tempo_recuo_s=2.0)
        tempo = 0.0
        decisao = None
        for _ in range(4):  # 3 recuos + a 4ª sobrecarga vira falha
            decisao = sup.avaliar(Entradas(rpm=1800, acelerador_pct=85),
                                  agora_s=tempo)
            tempo += 3.0  # espera o recuo terminar, RPM continua baixo
        self.assertEqual(decisao.estado, "FALHA_MOTOR_SOBRECARGA")
        self.assertFalse(decisao.embreagem)
        self.assertTrue(decisao.alerta)

    def test_rpm_baixo_com_acelerador_baixo_nao_e_sobrecarga(self):
        # marcha lenta proposital não dispara a proteção
        d = Supervisor().avaliar(Entradas(rpm=1500, acelerador_pct=10))
        self.assertEqual(d.estado, "TRABALHANDO")


if __name__ == "__main__":
    unittest.main()
