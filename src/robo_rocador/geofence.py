"""Geofence por GPS RTK: o robô não sai da área delimitada.

Duas camadas: (1) posição atual dentro do polígono com margem de
segurança até a borda; (2) previsão — se mantendo a velocidade atual o
robô sairia da área no horizonte de tempo, já considera fora, para dar
tempo de parar antes da borda (calçada, rua, vala).
"""
from __future__ import annotations

from typing import Sequence, Tuple

from .geometria import Ponto, distancia_ate_borda, ponto_no_poligono


class Geofence:
    def __init__(self, poligono: Sequence[Ponto], margem_m: float = 0.8) -> None:
        if len(poligono) < 3:
            raise ValueError("polígono precisa de pelo menos 3 pontos")
        self.poligono = list(poligono)
        self.margem_m = margem_m

    def dentro(self, x: float, y: float) -> bool:
        """Dentro do polígono E a pelo menos `margem_m` da borda."""
        if not ponto_no_poligono((x, y), self.poligono):
            return False
        return distancia_ate_borda((x, y), self.poligono) >= self.margem_m

    def distancia_borda_m(self, x: float, y: float) -> float:
        return distancia_ate_borda((x, y), self.poligono)

    def vai_sair(self, x: float, y: float, vx: float, vy: float,
                 horizonte_s: float = 1.5) -> bool:
        """True se a posição prevista no horizonte já viola o geofence."""
        return not self.dentro(x + vx * horizonte_s, y + vy * horizonte_s)

    def seguro_para_avancar(self, x: float, y: float,
                            vx: float, vy: float) -> bool:
        return self.dentro(x, y) and not self.vai_sair(x, y, vx, vy)
