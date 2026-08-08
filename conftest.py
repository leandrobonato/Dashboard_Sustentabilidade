"""Torna a raiz do projeto importável (``import src...``) nos testes."""

from __future__ import annotations

import pandas as pd
import pytest

_FLAT_FACTORS = {
    "fuel_liters": 2.68,
    "energy_kwh": 0.08,
    "travel_km_air": 0.180,
    "travel_km_road": 0.192,
    "travel_km_rail": 0.041,
    "waste_kg_landfill": 0.467,
    "waste_kg_recycled": 0.021,
}


@pytest.fixture
def factors_df() -> pd.DataFrame:
    """Fatores de emissão constantes para 2024/2025 em duas regiões fictícias."""
    rows = []
    for year in (2024, 2025):
        for region in ("Sudeste", "Sul"):
            for source, factor in _FLAT_FACTORS.items():
                rows.append({"year": year, "region": region, "source": source, "factor_kg_co2e_per_unit": factor})
    return pd.DataFrame(rows)
