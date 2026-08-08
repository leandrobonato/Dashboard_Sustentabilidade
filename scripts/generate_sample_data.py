"""Gera datasets sintéticos de consumo e metas para o dashboard de Sustentabilidade.

Simula o consumo mensal (energia, combustível, viagens e resíduos) de 6
departamentos ao longo de 24 meses, com perfis distintos por área, leve
sazonalidade e tendências de longo prazo (alguns departamentos melhorando,
outros crescendo em consumo), para popular todas as visualizações do
dashboard — Escopo 1/2/3, ranking, projeção com ações de mitigação e metas.

Uso:
    python scripts/generate_sample_data.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_MONTHS = 24
START_MONTH = "2024-01-01"

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data"
CONSUMPTION_OUTPUT_PATH = OUTPUT_DIR / "consumo_departamentos.csv"
GOALS_OUTPUT_PATH = OUTPUT_DIR / "metas_reducao.csv"
FACTORS_OUTPUT_PATH = OUTPUT_DIR / "fatores_emissao.csv"

# Perfil mensal médio (mês 0) de cada departamento + tendência mensal (CAGR
# mensal aproximado). Departamentos com trend > 0 representam operação em
# crescimento (mais emissão ao longo do tempo); trend < 0 representam ganhos
# de eficiência já em curso. "region" define qual filial/subsistema elétrico
# usar em data/fatores_emissao.csv — Produção e Logística ficam na unidade
# fabril do Sul, as demais áreas na matriz no Sudeste.
DEPARTMENTS = {
    "Produção": {
        "employees": 140, "region": "Sul",
        "energy_kwh": 45000, "fuel_liters": 1200,
        "travel_km_air": 150, "travel_km_road": 800, "travel_km_rail": 50,
        "waste_kg_landfill": 3200, "waste_kg_recycled": 900,
        "trend": 0.0035,
    },
    "Logística": {
        "employees": 95, "region": "Sul",
        "energy_kwh": 8000, "fuel_liters": 2600,
        "travel_km_air": 300, "travel_km_road": 3200, "travel_km_rail": 100,
        "waste_kg_landfill": 1400, "waste_kg_recycled": 350,
        "trend": 0.0025,
    },
    "TI": {
        "employees": 60, "region": "Sudeste",
        "energy_kwh": 15500, "fuel_liters": 60,
        "travel_km_air": 900, "travel_km_road": 400, "travel_km_rail": 150,
        "waste_kg_landfill": 380, "waste_kg_recycled": 260,
        "trend": -0.0060,
    },
    "Comercial": {
        "employees": 80, "region": "Sudeste",
        "energy_kwh": 5200, "fuel_liters": 180,
        "travel_km_air": 2600, "travel_km_road": 2200, "travel_km_rail": 300,
        "waste_kg_landfill": 420, "waste_kg_recycled": 180,
        "trend": -0.0040,
    },
    "Administrativo": {
        "employees": 50, "region": "Sudeste",
        "energy_kwh": 9200, "fuel_liters": 90,
        "travel_km_air": 250, "travel_km_road": 500, "travel_km_rail": 120,
        "waste_kg_landfill": 500, "waste_kg_recycled": 220,
        "trend": -0.0015,
    },
    "RH": {
        "employees": 20, "region": "Sudeste",
        "energy_kwh": 3100, "fuel_liters": 20,
        "travel_km_air": 100, "travel_km_road": 250, "travel_km_rail": 60,
        "waste_kg_landfill": 180, "waste_kg_recycled": 90,
        "trend": -0.0010,
    },
}

# Fatores de emissão (kg CO2e por unidade) por ano e região. Só a eletricidade
# varia por região (mix de geração do subsistema Sul, com mais térmica, é mais
# intenso em carbono que o Sudeste, com mais hidrelétrica) e por ano (nível de
# reservatórios); as demais fontes usam o mesmo fator em qualquer região.
FACTORS_BY_YEAR_REGION = {
    (2024, "Sudeste"): {"energy_kwh": 0.0817},
    (2024, "Sul"): {"energy_kwh": 0.0950},
    (2025, "Sudeste"): {"energy_kwh": 0.0790},
    (2025, "Sul"): {"energy_kwh": 0.0920},
}
FLAT_FACTORS = {
    "fuel_liters": 2.68,
    "travel_km_air": 0.180,
    "travel_km_road": 0.192,
    "travel_km_rail": 0.041,
    "waste_kg_landfill": 0.467,
    "waste_kg_recycled": 0.021,
}

CONSUMPTION_COLUMNS = [
    "energy_kwh", "fuel_liters", "travel_km_air", "travel_km_road",
    "travel_km_rail", "waste_kg_landfill", "waste_kg_recycled",
]

# Sazonalidade leve: mais viagens/energia em meses de maior atividade
# comercial (mar-jun, ago-nov), menos em dezembro/janeiro (recesso).
SEASONAL_FACTOR = {
    1: 0.85, 2: 0.95, 3: 1.05, 4: 1.08, 5: 1.06, 6: 1.02,
    7: 0.95, 8: 1.04, 9: 1.07, 10: 1.06, 11: 1.03, 12: 0.80,
}

GOALS = [
    {"department": "Produção", "baseline_year": 2024, "target_year": 2026, "target_reduction_pct": 0.25},
    {"department": "Logística", "baseline_year": 2024, "target_year": 2026, "target_reduction_pct": 0.20},
    {"department": "TI", "baseline_year": 2024, "target_year": 2026, "target_reduction_pct": 0.15},
    {"department": "Comercial", "baseline_year": 2024, "target_year": 2026, "target_reduction_pct": 0.15},
    {"department": "Administrativo", "baseline_year": 2024, "target_year": 2026, "target_reduction_pct": 0.10},
    {"department": "RH", "baseline_year": 2024, "target_year": 2026, "target_reduction_pct": 0.10},
]


def generate_consumption(seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    months = pd.date_range(START_MONTH, periods=N_MONTHS, freq="MS")

    rows = []
    for dept, profile in DEPARTMENTS.items():
        employees = profile["employees"]
        for month_idx, month in enumerate(months):
            # Cresce/reduz vagas muito lentamente ao longo do período
            month_employees = employees + int(month_idx // 8)

            growth = (1 + profile["trend"]) ** month_idx
            seasonal = SEASONAL_FACTOR[month.month]

            row = {
                "date": month, "department": dept, "region": profile["region"],
                "employees": month_employees,
            }
            for col in CONSUMPTION_COLUMNS:
                base = profile[col]
                noise = rng.normal(loc=1.0, scale=0.06)
                value = base * growth * seasonal * noise
                row[col] = max(0.0, round(float(value), 1))
            rows.append(row)

    return pd.DataFrame(rows).sort_values(["date", "department"]).reset_index(drop=True)


def generate_goals() -> pd.DataFrame:
    return pd.DataFrame(GOALS)


def generate_emission_factors() -> pd.DataFrame:
    rows = []
    for (year, region), overrides in FACTORS_BY_YEAR_REGION.items():
        factors = {**FLAT_FACTORS, **overrides}
        for source, factor in factors.items():
            rows.append({"year": year, "region": region, "source": source, "factor_kg_co2e_per_unit": factor})
    return pd.DataFrame(rows)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    consumption_df = generate_consumption()
    consumption_df.to_csv(CONSUMPTION_OUTPUT_PATH, index=False)

    goals_df = generate_goals()
    goals_df.to_csv(GOALS_OUTPUT_PATH, index=False)

    factors_df = generate_emission_factors()
    factors_df.to_csv(FACTORS_OUTPUT_PATH, index=False)

    print(f"Dataset de consumo gerado: {CONSUMPTION_OUTPUT_PATH}")
    print(f"  Linhas: {len(consumption_df):,}".replace(",", "."))
    print(f"  Período: {consumption_df['date'].min().date()} a {consumption_df['date'].max().date()}")
    print(f"  Departamentos: {consumption_df['department'].nunique()}")
    print(f"Dataset de metas gerado: {GOALS_OUTPUT_PATH}")
    print(f"  Linhas: {len(goals_df)}")
    print(f"Dataset de fatores de emissão gerado: {FACTORS_OUTPUT_PATH}")
    print(f"  Linhas: {len(factors_df)}")


if __name__ == "__main__":
    sys.exit(main())
