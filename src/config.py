"""Configurações centrais do dashboard de Sustentabilidade — Pegada de Carbono."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DEFAULT_DATA_PATH = BASE_DIR / "data" / "consumo_departamentos.csv"
DATA_PATH = Path(os.environ.get("SUSTENTABILIDADE_DATA_PATH", DEFAULT_DATA_PATH))

DEFAULT_GOALS_PATH = BASE_DIR / "data" / "metas_reducao.csv"
GOALS_PATH = Path(os.environ.get("SUSTENTABILIDADE_GOALS_PATH", DEFAULT_GOALS_PATH))

DEFAULT_FACTORS_PATH = BASE_DIR / "data" / "fatores_emissao.csv"
FACTORS_PATH = Path(os.environ.get("SUSTENTABILIDADE_FACTORS_PATH", DEFAULT_FACTORS_PATH))

APP_TITLE = "Pegada de Carbono — Sustentabilidade Corporativa"

# --------------------------------------------------------------------------- #
# Fatores de emissão (kg CO2e por unidade de consumo)
#
# Carregados de data/fatores_emissao.csv, variando por ano e por região —
# o mix de geração elétrica no Brasil difere bastante entre subsistemas
# (ex.: Sul, com mais térmica, versus Sudeste, com mais hidrelétrica) e ano
# a ano conforme o nível dos reservatórios. Valores ilustrativos, alinhados
# em ordem de grandeza com fatores públicos de referência (GHG Protocol /
# EPA / DEFRA / MCTI) para fins didáticos deste portfólio — não usar para
# inventário de emissões real sem validar contra a fonte oficial vigente no
# ano-base. Ver src/emissions.py e src/data_loader.py::load_emission_factors.
# --------------------------------------------------------------------------- #

SCOPE_COLUMNS = {
    "scope1_kg": "Escopo 1",
    "scope2_kg": "Escopo 2",
    "scope3_travel_kg": "Escopo 3 — Viagens",
    "scope3_waste_kg": "Escopo 3 — Resíduos",
}

SCOPE_COLORS = {
    "Escopo 1": "#B71C1C",
    "Escopo 2": "#EF6C00",
    "Escopo 3 — Viagens": "#1565C0",
    "Escopo 3 — Resíduos": "#2E7D32",
}

DEPARTMENT_COLORS = {
    "Produção": "#455A64",
    "Logística": "#6D4C41",
    "TI": "#1565C0",
    "Comercial": "#8E24AA",
    "Administrativo": "#00838F",
    "RH": "#C0CA33",
}

# --------------------------------------------------------------------------- #
# Catálogo de ações de mitigação para a projeção de redução (aba "Projeção")
# --------------------------------------------------------------------------- #
MITIGATION_ACTIONS = [
    {
        "id": "solar",
        "label": "Painéis solares (energia renovável)",
        "scope": "Escopo 2",
        "reduction_pct": 0.35,
        "description": (
            "Substitui parte da energia elétrica comprada da rede por geração "
            "solar própria nas unidades."
        ),
    },
    {
        "id": "electric_fleet",
        "label": "Eletrificação da frota",
        "scope": "Escopo 1",
        "reduction_pct": 0.50,
        "description": (
            "Substitui veículos a combustão por elétricos/híbridos na frota "
            "própria e reduz o uso de geradores a diesel."
        ),
    },
    {
        "id": "remote_work",
        "label": "Política de home office e reuniões remotas",
        "scope": "Escopo 3 — Viagens",
        "reduction_pct": 0.30,
        "description": (
            "Reduz viagens aéreas e rodoviárias a trabalho, substituindo parte "
            "delas por reuniões remotas."
        ),
    },
    {
        "id": "recycling",
        "label": "Programa de reciclagem e logística reversa",
        "scope": "Escopo 3 — Resíduos",
        "reduction_pct": 0.40,
        "description": (
            "Reduz o volume de resíduos destinados a aterro, ampliando a taxa "
            "de reciclagem e reaproveitamento."
        ),
    },
]

# Horizonte padrão (em meses) para a projeção de emissões futuras
PROJECTION_MONTHS = 12
