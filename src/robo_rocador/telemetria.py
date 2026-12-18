"""Estado do robô, comandos do app e backend opcional.

O núcleo (EstadoRobo + CentralComandos) é biblioteca padrão pura e é o
que os testes cobrem. FastAPI (HTTP) e MQTT são opcionais: se estiverem
instalados, `criar_app_fastapi()` expõe /telemetria e /comando/{acao};
se não, retorna None e o resto continua funcionando.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import List, Optional

COMANDOS_VALIDOS = {"iniciar", "pausar", "parar", "retornar"}


@dataclass
class EstadoRobo:
    estado: str = "PARADO"
    combustivel_pct: float = 100.0
    rpm: float = 0.0
    bateria_tracao_pct: float = 100.0
    bateria_12v_v: float = 12.6
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    altura_corte_mm: float = 80.0
    percentual_cortado: float = 0.0
    alerta: Optional[str] = None

    def para_dict(self) -> dict:
        return asdict(self)


@dataclass
class CentralComandos:
    """Valida e registra comandos vindos do app (iniciar/pausar/...)."""

    estado: EstadoRobo = field(default_factory=EstadoRobo)
    historico: List[str] = field(default_factory=list)

    def executar(self, acao: str) -> dict:
        acao = acao.strip().lower()
        if acao not in COMANDOS_VALIDOS:
            return {"ok": False, "erro": f"comando inválido: {acao!r}",
                    "validos": sorted(COMANDOS_VALIDOS)}
        self.historico.append(acao)
        self.estado.estado = {
            "iniciar": "TRABALHANDO",
            "pausar": "PAUSADO",
            "parar": "PARADO",
            "retornar": "RETORNANDO_A_BASE",
        }[acao]
        return {"ok": True, "acao": acao, "estado": self.estado.estado}

    def definir_altura_corte(self, mm: float) -> dict:
        """Altura manual pelo app: 50 mm (grama) a 300 mm (mato alto)."""
        if not 50.0 <= mm <= 300.0:
            return {"ok": False, "erro": "altura fora de 50-300 mm"}
        self.estado.altura_corte_mm = mm
        return {"ok": True, "altura_corte_mm": mm}


def criar_app_fastapi(central: Optional[CentralComandos] = None):
    """Backend HTTP do app. Retorna None se o FastAPI não estiver instalado."""
    try:
        from fastapi import FastAPI  # type: ignore
    except ImportError:
        return None
    central = central or CentralComandos()
    app = FastAPI(title="Robô Roçador @metalteca")

    @app.get("/telemetria")
    def telemetria():
        return central.estado.para_dict()

    @app.post("/comando/{acao}")
    def comando(acao: str):
        return central.executar(acao)

    @app.post("/altura/{mm}")
    def altura(mm: float):
        return central.definir_altura_corte(mm)

    # vídeo das 4 câmeras: servir MJPEG em /video/frente, /video/tras,
    # /video/esquerda, /video/direita a partir do nó de percepção.
    return app


def publicar_mqtt(topico: str, mensagem: str,
                  host: str = "localhost") -> bool:
    """Publica via MQTT se o paho-mqtt estiver instalado."""
    try:
        import paho.mqtt.publish as publish  # type: ignore
    except ImportError:
        return False
    publish.single(topico, mensagem, hostname=host)
    return True
