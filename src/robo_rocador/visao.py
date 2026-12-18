"""Detecção de grama por cor (HSV) + interface do detector de pessoas.

A segmentação por HSV é o filtro rápido e barato: grama/mato é verde
saturado; calçada, terra e asfalto não são. Ela NÃO substitui o modelo
de segmentação treinado (YOLO11n-seg exportado para OpenVINO, ver
docs/arquitetura.md) — os dois trabalham juntos: HSV decide "é grama?",
o modelo decide "tem pessoa/animal/obstáculo?".

OpenCV é opcional: sem ele, as funções de pixel puro (biblioteca
padrão) continuam funcionando, o que mantém testes e simulador leves.
"""
from __future__ import annotations

import colorsys
from typing import Iterable, Optional, Sequence, Tuple

PixelRGB = Tuple[int, int, int]

# faixa de verde de grama/mato em HSV (H em graus 0-360, S/V em 0-1).
# Calibre no seu terreno, de manhã e no fim da tarde.
H_MIN, H_MAX = 60.0, 170.0
S_MIN = 0.25
V_MIN, V_MAX = 0.08, 0.95


def eh_verde_grama(pixel: PixelRGB) -> bool:
    r, g, b = (c / 255.0 for c in pixel)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    return (H_MIN <= h * 360.0 <= H_MAX and s >= S_MIN
            and V_MIN <= v <= V_MAX)


def fracao_grama(pixels: Iterable[PixelRGB]) -> float:
    """Fração (0..1) de pixels verdes de grama numa amostra."""
    total = verdes = 0
    for pixel in pixels:
        total += 1
        if eh_verde_grama(pixel):
            verdes += 1
    return verdes / total if total else 0.0


def pode_avancar(pixels_frente: Iterable[PixelRGB],
                 limiar: float = 0.55) -> bool:
    """Só avança se a região à frente for majoritariamente grama."""
    return fracao_grama(pixels_frente) >= limiar


def fracao_grama_frame(frame) -> Optional[float]:
    """Versão com OpenCV/numpy para frames de câmera (BGR).

    Retorna None se OpenCV não estiver instalado — quem chama deve
    tratar None como "desconhecido" e não avançar por visão.
    """
    try:
        import cv2  # type: ignore
    except ImportError:
        return None
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    # OpenCV usa H em 0-179
    mascara = cv2.inRange(hsv, (30, 64, 20), (85, 255, 242))
    h, w = mascara.shape
    roi = mascara[h // 2:, w // 4: 3 * w // 4]  # onde o robô vai pisar
    return float((roi > 0).mean())


CLASSES_CRITICAS = {"person", "pessoa", "dog", "cat", "horse", "cow",
                    "animal"}


def tem_pessoa_ou_animal(classes_detectadas: Sequence[str]) -> bool:
    """True se o modelo de detecção viu pessoa/animal no frame.

    Erro que importa é o falso negativo: na dúvida, pare. Por isso o
    limiar de confiança do modelo deve ser baixo para essas classes.
    """
    return any(c.lower() in CLASSES_CRITICAS for c in classes_detectadas)
