#!/usr/bin/env python3
"""Roda o simulador do robô roçador (sem hardware, sem instalar nada).

Uso:  python3 simular.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from robo_rocador.simulador import simular  # noqa: E402

if __name__ == "__main__":
    resultado = simular()
    sys.exit(0 if resultado["concluiu_rota"] else 1)
