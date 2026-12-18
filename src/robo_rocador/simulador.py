"""Simulador sem hardware: o robô virtual percorre as faixas de corte.

Demonstra, usando os módulos reais do projeto:
  1. cobertura boustrophedon num polígono, com memória do que cortou;
  2. desvio de um obstáculo rígido (árvore) no meio de uma faixa;
  3. parada imediata da lâmina ao detectar pessoa, e retomada;
  4. proteção do motor: queda de RPM em mato pesado -> recua, sobe a
     plataforma, tenta de novo e segue;
  5. geofence conferido a cada passo.

Rode com:  python3 simular.py     (na raiz do repositório)
"""
from __future__ import annotations

import math
from typing import List, Tuple

from .cobertura import MemoriaCorte, PlanejadorCobertura
from .geofence import Geofence
from .geometria import Ponto, distancia_ponto_segmento
from .supervisor import Entradas, Supervisor

# cenário: terreno retangular de 20 x 12 m, uma árvore e um trecho de
# mato pesado no canto sudeste
POLIGONO: List[Ponto] = [(0, 0), (20, 0), (20, 12), (0, 12)]
ARVORE: Tuple[float, float, float] = (10.0, 5.475, 1.0)  # x, y, raio (m)
VELOCIDADE_MS = 0.8
DT_S = 0.5


def _desviar_da_arvore(faixas: List[List[Ponto]], log):
    """Transforma as faixas numa rota única, contornando a árvore."""
    ox, oy, raio = ARVORE
    folga = raio + 0.7
    rota: List[Ponto] = []
    desvios = 0
    for faixa in faixas:
        a, b = faixa[0], faixa[-1]
        if distancia_ponto_segmento((ox, oy), a, b) < folga:
            # pontos de contorno acima e abaixo da árvore
            sentido = 1 if b[0] > a[0] else -1
            antes = (ox - sentido * folga, a[1])
            contorno = [(ox - sentido * folga, oy + folga),
                        (ox + sentido * folga, oy + folga)]
            depois = (ox + sentido * folga, b[1])
            rota += [a, antes] + contorno + [depois, b]
            desvios += 1
            log(f"  desvio planejado: árvore em ({ox:.0f}, {oy:.1f}) "
                f"na faixa y={a[1]:.2f} m")
        else:
            rota += [a, b]
    return rota, desvios


def simular(verbose: bool = True) -> dict:
    linhas: List[str] = []

    def log(msg: str) -> None:
        linhas.append(msg)
        if verbose:
            print(msg)

    planejador = PlanejadorCobertura(POLIGONO, largura_corte_m=1.0)
    faixas = planejador.gerar_faixas()
    geofence = Geofence(POLIGONO, margem_m=0.8)
    memoria = MemoriaCorte(POLIGONO)
    supervisor = Supervisor()

    log("=== Simulador do robô roçador @metalteca ===")
    log(f"área 20 x 12 m | {len(faixas)} faixas de corte | "
        f"percurso planejado {planejador.comprimento_total_m(faixas):.0f} m")
    rota, n_desvios = _desviar_da_arvore(faixas, log)

    x, y = rota[0]
    alvo_idx = 1
    tempo = distancia = 0.0
    eventos = {"desvio_arvore": n_desvios, "parada_pessoa": 0,
               "recuperacao_rpm": 0, "violacoes_geofence": 0}
    pessoa_ativa = 0          # ticks restantes de pessoa detectada
    pessoa_ja_ocorreu = False
    rpm = 3400.0
    mato_pesado_resolvido = False
    recuo_acumulado = 0.0
    altura_deck_mm = 80.0

    while alvo_idx < len(rota):
        tempo += DT_S
        # --- cenário: pessoa aparece uma vez, no meio do trabalho ---
        if not pessoa_ja_ocorreu and distancia > 60.0:
            pessoa_ativa = 3
            pessoa_ja_ocorreu = True
            eventos["parada_pessoa"] += 1
            log(f"[{tempo:6.1f}s] PESSOA DETECTADA em ({x:.1f}, {y:.1f}) "
                f"-> lâmina desligada, tração parada")
        # --- cenário: mato pesado derruba a rotação ---
        if (not mato_pesado_resolvido and x >= 15.0 and y < 3.0
                and rpm > 3000):
            rpm = 1800.0
            eventos["recuperacao_rpm"] += 1
            log(f"[{tempo:6.1f}s] RPM caiu para {rpm:.0f} em mato pesado "
                f"em ({x:.1f}, {y:.1f}) -> proteção do motor acionada")

        entradas = Entradas(
            pessoa_ou_animal=pessoa_ativa > 0,
            dentro_geofence=geofence.dentro(x, y),
            rpm=rpm,
            acelerador_pct=85.0,
        )
        if not entradas.dentro_geofence:
            eventos["violacoes_geofence"] += 1
        decisao = supervisor.avaliar(entradas, agora_s=tempo)

        if pessoa_ativa > 0:
            pessoa_ativa -= 1
            if pessoa_ativa == 0:
                log(f"[{tempo:6.1f}s] área livre de novo -> retomando o corte")
            continue  # parado, lâmina desligada

        if decisao.tracao is not None and decisao.tracao < 0:
            # recuo da proteção do motor
            passo = abs(decisao.tracao) * DT_S
            x -= passo
            if recuo_acumulado == 0.0:
                altura_deck_mm += decisao.subir_deck_mm
            recuo_acumulado += passo
            log(f"[{tempo:6.1f}s] {decisao.estado}: recuando, plataforma "
                f"subindo (altura {altura_deck_mm:.0f} mm)")
            if recuo_acumulado >= 0.4:
                rpm = 3350.0
                mato_pesado_resolvido = True
                log(f"[{tempo:6.1f}s] RPM recuperado ({rpm:.0f}) -> "
                    f"tentando de novo, mais devagar")
            continue
        if decisao.tracao == 0.0:
            log(f"[{tempo:6.1f}s] PARADO: {decisao.estado}")
            break

        # --- avanço normal rumo ao próximo ponto da rota ---
        tx, ty = rota[alvo_idx]
        dx, dy = tx - x, ty - y
        dist_alvo = math.hypot(dx, dy)
        passo = VELOCIDADE_MS * DT_S
        if dist_alvo <= passo:
            x, y = tx, ty
            distancia += dist_alvo
            alvo_idx += 1
        else:
            x += dx / dist_alvo * passo
            y += dy / dist_alvo * passo
            distancia += passo
        # marca a pegada do tambor (1,0 m) na memória de corte,
        # interpolando o passo para não pular células da grade
        for fracao in (0.0, 0.5, 1.0):
            mx = x - (dx / dist_alvo * passo) * (1 - fracao) if dist_alvo > passo else x
            my = y - (dy / dist_alvo * passo) * (1 - fracao) if dist_alvo > passo else y
            for desloc in (-0.4, -0.2, 0.0, 0.2, 0.4):
                memoria.marcar(mx, my + desloc, decisao.embreagem, rpm > 3000)

    resumo = {
        "faixas": len(faixas),
        "distancia_m": round(distancia, 1),
        "tempo_simulado_s": tempo,
        "cobertura_estimada_pct": round(memoria.percentual(), 1),
        "eventos": eventos,
        "concluiu_rota": alvo_idx >= len(rota),
    }
    log("--- resumo ---")
    log(f"rota concluída: {resumo['concluiu_rota']} | "
        f"distância {resumo['distancia_m']} m | "
        f"tempo simulado {tempo / 60:.1f} min")
    log(f"cobertura estimada: {resumo['cobertura_estimada_pct']}% da área")
    log(f"eventos: desvio de árvore x{eventos['desvio_arvore']}, "
        f"parada por pessoa x{eventos['parada_pessoa']}, "
        f"recuperação de RPM x{eventos['recuperacao_rpm']}, "
        f"violações de geofence x{eventos['violacoes_geofence']}")
    return resumo


if __name__ == "__main__":
    resultado = simular()
    raise SystemExit(0 if resultado["concluiu_rota"] else 1)
