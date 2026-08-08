"""Carregamento e validação do consumo por departamento e das metas de redução."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

CONSUMPTION_REQUIRED_COLUMNS = {
    "date",
    "department",
    "region",
    "employees",
    "energy_kwh",
    "fuel_liters",
    "travel_km_air",
    "travel_km_road",
    "travel_km_rail",
    "waste_kg_landfill",
    "waste_kg_recycled",
}

GOALS_REQUIRED_COLUMNS = {
    "department",
    "baseline_year",
    "target_year",
    "target_reduction_pct",
}

FACTORS_REQUIRED_COLUMNS = {
    "year",
    "region",
    "source",
    "factor_kg_co2e_per_unit",
}

NUMERIC_COLUMNS = [
    "energy_kwh",
    "fuel_liters",
    "travel_km_air",
    "travel_km_road",
    "travel_km_rail",
    "waste_kg_landfill",
    "waste_kg_recycled",
]


class SchemaError(ValueError):
    """Levantado quando um CSV de entrada não tem as colunas esperadas."""


def load_consumption(path: str | Path) -> pd.DataFrame:
    """Lê o CSV de consumo mensal por departamento, valida o schema e normaliza tipos."""
    df = pd.read_csv(path)

    missing = CONSUMPTION_REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise SchemaError(f"Colunas obrigatórias ausentes no dataset de consumo: {sorted(missing)}")

    df["date"] = pd.to_datetime(df["date"])
    df["department"] = df["department"].astype(str)
    df["region"] = df["region"].astype(str)
    df["employees"] = df["employees"].astype(int)
    for col in NUMERIC_COLUMNS:
        df[col] = df[col].astype(float)

    return df.sort_values(["date", "department"]).reset_index(drop=True)


def load_goals(path: str | Path) -> pd.DataFrame:
    """Lê o CSV de metas de redução por departamento e valida o schema."""
    df = pd.read_csv(path)

    missing = GOALS_REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise SchemaError(f"Colunas obrigatórias ausentes no dataset de metas: {sorted(missing)}")

    df["department"] = df["department"].astype(str)
    df["baseline_year"] = df["baseline_year"].astype(int)
    df["target_year"] = df["target_year"].astype(int)
    df["target_reduction_pct"] = df["target_reduction_pct"].astype(float)

    return df.reset_index(drop=True)


def load_emission_factors(path: str | Path) -> pd.DataFrame:
    """Lê o CSV de fatores de emissão (por ano e região) e valida o schema."""
    df = pd.read_csv(path)

    missing = FACTORS_REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise SchemaError(f"Colunas obrigatórias ausentes no dataset de fatores de emissão: {sorted(missing)}")

    df["year"] = df["year"].astype(int)
    df["region"] = df["region"].astype(str)
    df["source"] = df["source"].astype(str)
    df["factor_kg_co2e_per_unit"] = df["factor_kg_co2e_per_unit"].astype(float)

    return df.reset_index(drop=True)
