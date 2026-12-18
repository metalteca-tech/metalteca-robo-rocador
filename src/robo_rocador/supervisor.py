"""Supervisor de segurança + proteção do motor.

Regra de fusão: o robô só trabalha se TODAS as fontes disserem "ok".
Qualquer fonte dizendo "não" para a tração e/ou desliga a lâmina
(embreagem). Pessoa ou animal detectado desliga a lâmina imediatamente.

Proteção do motor: se a rotação cair abaixo do limiar com o acelerador
em rotação de trabalho (mato pesado demais), o robô recua um pouco,
sobe a plataforma de corte e tenta de novo mais devagar. No máximo
`max_tentativas` vezes; depois desliga a embreagem e alerta.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Entradas:
    estop: bool = False                 # botão físico de emergência
    radio_ok: bool = True               # heartbeat do rádio de emergência
    pessoa_ou_animal: bool = False      # visão computacional
    dentro_geofence: bool = True
    rtk_fixo: bool = True               # GPS RTK com fixo (cm)
    inclinacao_graus: float = 0.0
    rpm: float = 3400.0
    acelerador_pct: float = 85.0
    ultrassom_frente_m: float = -1.0    # -1 = sem leitura (desconhecido)
    sensor_critico_ok: bool = True


@dataclass
class Decisao:
    estado: str
    tracao: Optional[float] = None      # None = controle normal decide; 0 = parado; <0 = ré
    embreagem: bool = False
    acelerador_pct: Optional[float] = None  # None = mantém; 0 = marcha lenta
    subir_deck_mm: float = 0.0
    alerta: bool = False


class Supervisor:
    def __init__(
        self,
        rpm_minimo_trabalho: float = 2400.0,
        rpm_recuperado: float = 3000.0,
        acelerador_minimo_pct: float = 70.0,
        max_tentativas: int = 3,
        tempo_recuo_s: float = 2.0,
        inclinacao_max_graus: float = 25.0,
        distancia_obstaculo_m: float = 0.6,
    ) -> None:
        self.rpm_minimo = rpm_minimo_trabalho
        self.rpm_recuperado = rpm_recuperado
        self.acelerador_minimo = acelerador_minimo_pct
        self.max_tentativas = max_tentativas
        self.tempo_recuo_s = tempo_recuo_s
        self.inclinacao_max = inclinacao_max_graus
        self.distancia_obstaculo = distancia_obstaculo_m
        self.tentativas = 0
        self._recuo_ate: Optional[float] = None

    def _parar(self, motivo: str) -> Decisao:
        return Decisao(estado=motivo, tracao=0.0, embreagem=False,
                       acelerador_pct=0.0, alerta=True)

    def avaliar(self, e: Entradas, agora_s: float = 0.0) -> Decisao:
        # --- falhas que param tudo e desligam a lâmina ---
        if e.estop or not e.radio_ok or not e.sensor_critico_ok:
            return self._parar("EMERGENCIA")
        if e.pessoa_ou_animal:
            return self._parar("PESSOA_OU_ANIMAL_DETECTADO")
        if not e.dentro_geofence:
            return self._parar("FORA_DO_GEOFENCE")
        if e.inclinacao_graus > self.inclinacao_max:
            return self._parar("INCLINACAO_EXCESSIVA")
        if not e.rtk_fixo:
            # sem posição confiável não corta; aguarda o fixo voltar
            return Decisao(estado="AGUARDANDO_RTK", tracao=0.0,
                           embreagem=False, alerta=True)
        if 0 < e.ultrassom_frente_m < self.distancia_obstaculo:
            # obstáculo rígido à frente: para a tração, mantém o tambor
            # girando só enquanto o planejador decide o desvio
            return Decisao(estado="OBSTACULO_A_FRENTE", tracao=0.0,
                           embreagem=True)

        # --- proteção do motor (queda de RPM sob carga) ---
        sobrecarregado = (e.acelerador_pct > self.acelerador_minimo
                          and 0 < e.rpm < self.rpm_minimo)
        if e.rpm >= self.rpm_recuperado:
            self.tentativas = 0
            self._recuo_ate = None
        if self._recuo_ate is not None and agora_s < self._recuo_ate:
            return Decisao(estado=f"RECUPERANDO_MOTOR_{self.tentativas}",
                           tracao=-0.3, embreagem=True, subir_deck_mm=50.0)
        if sobrecarregado:
            self.tentativas += 1
            if self.tentativas > self.max_tentativas:
                return Decisao(estado="FALHA_MOTOR_SOBRECARGA", tracao=0.0,
                               embreagem=False, acelerador_pct=0.0,
                               alerta=True)
            self._recuo_ate = agora_s + self.tempo_recuo_s
            return Decisao(estado=f"RECUPERANDO_MOTOR_{self.tentativas}",
                           tracao=-0.3, embreagem=True, subir_deck_mm=50.0)

        return Decisao(estado="TRABALHANDO", tracao=None, embreagem=True)
