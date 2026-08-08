from __future__ import annotations

import pandas as pd
import pytest

from src.emissions import compute_emissions, emissions_by_source


def _sample_df():
    return pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-01"]),
            "department": ["TI"],
            "region": ["Sudeste"],
            "employees": [10],
            "energy_kwh": [1000.0],
            "fuel_liters": [100.0],
            "travel_km_air": [200.0],
            "travel_km_road": [300.0],
            "travel_km_rail": [50.0],
            "waste_kg_landfill": [40.0],
            "waste_kg_recycled": [20.0],
        }
    )


def test_compute_emissions_scope1(factors_df):
    result = compute_emissions(_sample_df(), factors_df)
    assert result.loc[0, "scope1_kg"] == 100.0 * 2.68


def test_compute_emissions_scope2(factors_df):
    result = compute_emissions(_sample_df(), factors_df)
    assert result.loc[0, "scope2_kg"] == 1000.0 * 0.08


def test_compute_emissions_scope3_travel(factors_df):
    result = compute_emissions(_sample_df(), factors_df)
    expected = 200.0 * 0.180 + 300.0 * 0.192 + 50.0 * 0.041
    assert result.loc[0, "scope3_travel_kg"] == pytest.approx(expected)


def test_compute_emissions_total_is_sum_of_scopes(factors_df):
    result = compute_emissions(_sample_df(), factors_df)
    row = result.loc[0]
    expected_total = row["scope1_kg"] + row["scope2_kg"] + row["scope3_kg"]
    assert row["total_kg"] == expected_total


def test_compute_emissions_varies_by_region(factors_df):
    """O mesmo consumo em regiões diferentes deve gerar emissões de Escopo 2 diferentes."""
    custom_factors = factors_df.copy()
    custom_factors.loc[
        (custom_factors["region"] == "Sul") & (custom_factors["source"] == "energy_kwh"), "factor_kg_co2e_per_unit"
    ] = 0.20

    sudeste_df = _sample_df()
    sul_df = _sample_df()
    sul_df["region"] = "Sul"

    sudeste_result = compute_emissions(sudeste_df, custom_factors)
    sul_result = compute_emissions(sul_df, custom_factors)

    assert sul_result.loc[0, "scope2_kg"] > sudeste_result.loc[0, "scope2_kg"]


def test_compute_emissions_missing_factor_raises(factors_df):
    df = _sample_df()
    df["region"] = "Norte"  # região sem fator cadastrado na fixture
    with pytest.raises(ValueError):
        compute_emissions(df, factors_df)


def test_emissions_by_source_excludes_zero_sources(factors_df):
    df = _sample_df()
    df["travel_km_rail"] = 0.0
    result = emissions_by_source(compute_emissions(df, factors_df))
    assert "Viagens ferroviárias" not in result["source"].values


def test_emissions_by_source_totals_match(factors_df):
    result_df = compute_emissions(_sample_df(), factors_df)
    source_df = emissions_by_source(result_df)
    assert source_df["kg_co2e"].sum() == pytest.approx(result_df["total_kg"].sum())
