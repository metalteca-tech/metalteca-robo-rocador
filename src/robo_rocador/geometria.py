"""Geometria 2D simples, só com a biblioteca padrão.

Suficiente para o planejador de cobertura e para o geofence sem depender
de numpy/shapely. Coordenadas em metros, referencial local (ENU: x=leste,
y=norte), convertidas a partir do GPS RTK pela camada de localização.
"""
from __future__ import annotations

import math
from typing import List, Sequence, Tuple

Ponto = Tuple[float, float]


def ponto_no_poligono(ponto: Ponto, poligono: Sequence[Ponto]) -> bool:
    """Teste ponto-em-polígono (ray casting). Borda conta como dentro."""
    x, y = ponto
    dentro = False
    n = len(poligono)
    for i in range(n):
        x1, y1 = poligono[i]
        x2, y2 = poligono[(i + 1) % n]
        # ponto exatamente sobre a aresta
        if distancia_ponto_segmento(ponto, (x1, y1), (x2, y2)) < 1e-9:
            return True
        if (y1 > y) != (y2 > y):
            x_cruz = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x_cruz > x:
                dentro = not dentro
    return dentro


def distancia_ponto_segmento(p: Ponto, a: Ponto, b: Ponto) -> float:
    """Menor distância do ponto p ao segmento ab."""
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    comp2 = dx * dx + dy * dy
    if comp2 == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / comp2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def distancia_ate_borda(ponto: Ponto, poligono: Sequence[Ponto]) -> float:
    """Menor distância do ponto até qualquer aresta do polígono."""
    n = len(poligono)
    return min(
        distancia_ponto_segmento(ponto, poligono[i], poligono[(i + 1) % n])
        for i in range(n)
    )


def area_poligono(poligono: Sequence[Ponto]) -> float:
    """Área absoluta (fórmula do cadarço / shoelace)."""
    soma = 0.0
    n = len(poligono)
    for i in range(n):
        x1, y1 = poligono[i]
        x2, y2 = poligono[(i + 1) % n]
        soma += x1 * y2 - x2 * y1
    return abs(soma) / 2.0


def intervalos_na_linha_y(poligono: Sequence[Ponto], y: float) -> List[Tuple[float, float]]:
    """Intervalos de x onde a reta horizontal em `y` cruza o interior.

    Usado pelo planejador boustrophedon para recortar cada faixa ao
    polígono da área de trabalho (funciona com polígonos côncavos).
    """
    cruzamentos: List[float] = []
    n = len(poligono)
    for i in range(n):
        x1, y1 = poligono[i]
        x2, y2 = poligono[(i + 1) % n]
        if (y1 <= y < y2) or (y2 <= y < y1):
            cruzamentos.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    cruzamentos.sort()
    return [
        (cruzamentos[i], cruzamentos[i + 1])
        for i in range(0, len(cruzamentos) - 1, 2)
        if cruzamentos[i + 1] - cruzamentos[i] > 1e-6
    ]


def rotacionar(ponto: Ponto, angulo_rad: float) -> Ponto:
    x, y = ponto
    c, s = math.cos(angulo_rad), math.sin(angulo_rad)
    return (x * c - y * s, x * s + y * c)
