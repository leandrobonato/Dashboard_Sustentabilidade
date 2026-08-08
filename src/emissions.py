"""Cálculo de emissões de GEE (Escopo 1, 2 e 3) a partir do consumo por departamento.

Os fatores de emissão são carregados de um dataset configurável por ano e
região (``data/fatores_emissao.csv``), em vez de constantes fixas no código —
o mix de geração elétrica no Brasil difere bastante entre subsistemas (ex.:
Sul, com mais térmica, versus Sudeste, com mais hidrelétrica) e varia ano a
ano conforme o nível dos reservatórios, o que aproxima o dashboard de um
cenário real com múltiplas filiais.
"""

from __future__ import annotations

import pandas as pd

CONSUMPTION_SOURCES = [
    "fuel_liters",
    "energy_kwh",
    "travel_km_air",
    "travel_km_road",
    "travel_km_rail",
    "waste_kg_landfill",
    "waste_kg_recycled",
]


def _factor_lookup(factors_df: pd.DataFrame) -> pd.DataFrame:
    """Pivota o dataset de fatores (formato longo) para uma linha por (ano, região)."""
    wide = factors_df.pivot_table(
        index=["year", "region"], columns="source", values="factor_kg_co2e_per_unit"
    )
    wide.columns = [f"{col}__factor" for col in wide.columns]
    return wide.reset_index()


def compute_emissions(df: pd.DataFrame, factors_df: pd.DataFrame) -> pd.DataFrame:
    """Adiciona ao DataFrame de consumo as colunas de emissão (kg CO2e) por fonte e escopo.

    Casa cada linha de consumo com o fator de emissão do seu (ano, região) —
    ``df`` precisa ter as colunas ``date`` e ``region``.
    """
    df = df.copy()
    df["year"] = df["date"].dt.year

    factor_lookup = _factor_lookup(factors_df)
    merged = df.merge(factor_lookup, on=["year", "region"], how="left")

    factor_cols = [f"{source}__factor" for source in CONSUMPTION_SOURCES]
    missing_mask = merged[factor_cols].isna().any(axis=1)
    if missing_mask.any():
        missing_combos = sorted(set(zip(merged.loc[missing_mask, "year"], merged.loc[missing_mask, "region"])))
        raise ValueError(
            f"Fatores de emissão ausentes para (ano, região): {missing_combos}. "
            "Verifique data/fatores_emissao.csv."
        )

    merged["scope1_fuel_kg"] = merged["fuel_liters"] * merged["fuel_liters__factor"]
    merged["scope1_kg"] = merged["scope1_fuel_kg"]

    merged["scope2_energy_kg"] = merged["energy_kwh"] * merged["energy_kwh__factor"]
    merged["scope2_kg"] = merged["scope2_energy_kg"]

    merged["scope3_air_kg"] = merged["travel_km_air"] * merged["travel_km_air__factor"]
    merged["scope3_road_kg"] = merged["travel_km_road"] * merged["travel_km_road__factor"]
    merged["scope3_rail_kg"] = merged["travel_km_rail"] * merged["travel_km_rail__factor"]
    merged["scope3_travel_kg"] = merged["scope3_air_kg"] + merged["scope3_road_kg"] + merged["scope3_rail_kg"]

    merged["scope3_landfill_kg"] = merged["waste_kg_landfill"] * merged["waste_kg_landfill__factor"]
    merged["scope3_recycled_kg"] = merged["waste_kg_recycled"] * merged["waste_kg_recycled__factor"]
    merged["scope3_waste_kg"] = merged["scope3_landfill_kg"] + merged["scope3_recycled_kg"]

    merged["scope3_kg"] = merged["scope3_travel_kg"] + merged["scope3_waste_kg"]
    merged["total_kg"] = merged["scope1_kg"] + merged["scope2_kg"] + merged["scope3_kg"]

    return merged.drop(columns=["year", *factor_cols])


def emissions_by_source(df: pd.DataFrame) -> pd.DataFrame:
    """Agrega emissões por escopo/fonte (formato longo), pronto para o Treemap."""
    rows = [
        ("Escopo 1", "Combustível — frota e geradores", df["scope1_fuel_kg"].sum()),
        ("Escopo 2", "Energia elétrica", df["scope2_energy_kg"].sum()),
        ("Escopo 3", "Viagens aéreas", df["scope3_air_kg"].sum()),
        ("Escopo 3", "Viagens rodoviárias", df["scope3_road_kg"].sum()),
        ("Escopo 3", "Viagens ferroviárias", df["scope3_rail_kg"].sum()),
        ("Escopo 3", "Resíduos — aterro", df["scope3_landfill_kg"].sum()),
        ("Escopo 3", "Resíduos — reciclagem", df["scope3_recycled_kg"].sum()),
    ]
    out = pd.DataFrame(rows, columns=["scope", "source", "kg_co2e"])
    return out[out["kg_co2e"] > 0].reset_index(drop=True)
