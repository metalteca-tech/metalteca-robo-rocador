"""Planejamento de cobertura em faixas paralelas (boustrophedon).

O robô varre a área como um robô aspirador: faixas paralelas com
sobreposição, alternando o sentido (vai e volta), recortadas ao polígono
da área. A memória de células registra o que já foi cortado de verdade
(só marca com embreagem engatada e rotação em faixa de trabalho), para
retomar de onde parou após pausa, abastecimento ou falha.
"""
from __future__ import annotations

import json
import math
from typing import Dict, List, Sequence, Tuple

from .geometria import Ponto, area_poligono, intervalos_na_linha_y, rotacionar


class PlanejadorCobertura:
    def __init__(
        self,
        poligono: Sequence[Ponto],
        largura_corte_m: float = 1.0,
        sobreposicao: float = 0.15,
        margem_m: float = 0.8,
        angulo_graus: float = 0.0,
    ) -> None:
        if len(poligono) < 3:
            raise ValueError("polígono precisa de pelo menos 3 pontos")
        self.poligono = list(poligono)
        self.passo_m = largura_corte_m * (1.0 - sobreposicao)
        self.margem_m = margem_m
        self.angulo_rad = math.radians(angulo_graus)

    def gerar_faixas(self) -> List[List[Ponto]]:
        """Retorna a lista de faixas; cada faixa é [início, fim] em metros.

        As faixas são geradas no referencial girado por `angulo_graus`
        (alinhe ao lado mais longo do terreno) e devolvidas no
        referencial original. A margem encurta cada faixa nas pontas e
        afasta a primeira/última faixa das bordas — é uma aproximação;
        quem garante a segurança de borda é o geofence.
        """
        girado = [rotacionar(p, -self.angulo_rad) for p in self.poligono]
        ys = [p[1] for p in girado]
        y = min(ys) + self.margem_m + self.passo_m / 2.0
        y_max = max(ys) - self.margem_m
        faixas: List[List[Ponto]] = []
        ida = True
        while y <= y_max + 1e-9:
            for x_ini, x_fim in intervalos_na_linha_y(girado, y):
                x_ini += self.margem_m
                x_fim -= self.margem_m
                if x_fim - x_ini < 0.5:  # trecho curto demais, ignora
                    continue
                pontos = [(x_ini, y), (x_fim, y)] if ida else [(x_fim, y), (x_ini, y)]
                faixas.append([rotacionar(p, self.angulo_rad) for p in pontos])
            y += self.passo_m
            ida = not ida
        return faixas

    def comprimento_total_m(self, faixas: Sequence[Sequence[Ponto]]) -> float:
        total = 0.0
        for faixa in faixas:
            for a, b in zip(faixa, faixa[1:]):
                total += math.hypot(b[0] - a[0], b[1] - a[1])
        return total


class MemoriaCorte:
    """Grade de células cortadas (padrão 0,2 m), persistível em JSON."""

    def __init__(self, poligono: Sequence[Ponto], celula_m: float = 0.2) -> None:
        self.area_total_m2 = area_poligono(poligono)
        self.celula_m = celula_m
        self.celulas: Dict[Tuple[int, int], bool] = {}

    def marcar(self, x: float, y: float, embreagem_on: bool, rpm_ok: bool) -> bool:
        """Só marca se estava realmente cortando. Retorna True se marcou."""
        if not (embreagem_on and rpm_ok):
            return False
        chave = (int(x / self.celula_m), int(y / self.celula_m))
        self.celulas[chave] = True
        return True

    def percentual(self) -> float:
        if self.area_total_m2 <= 0:
            return 0.0
        cortado = len(self.celulas) * self.celula_m ** 2
        return min(100.0, 100.0 * cortado / self.area_total_m2)

    def salvar(self, caminho: str) -> None:
        dados = {"celula_m": self.celula_m,
                 "celulas": [list(c) for c in self.celulas]}
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f)

    def carregar(self, caminho: str) -> None:
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
        self.celula_m = dados["celula_m"]
        self.celulas = {tuple(c): True for c in dados["celulas"]}
