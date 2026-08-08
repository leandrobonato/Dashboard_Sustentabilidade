from __future__ import annotations

import pandas as pd
import pytest

from src.data_loader import SchemaError, load_consumption, load_emission_factors, load_goals


def _write_csv(tmp_path, name, df):
    path = tmp_path / name
    df.to_csv(path, index=False)
    return path


def test_load_consumption_ok(tmp_path):
    df = pd.DataFrame(
        {
            "date": ["2024-01-01"],
            "department": ["TI"],
            "region": ["Sudeste"],
            "employees": [10],
            "energy_kwh": [100.0],
            "fuel_liters": [5.0],
            "travel_km_air": [0.0],
            "travel_km_road": [50.0],
            "travel_km_rail": [0.0],
            "waste_kg_landfill": [10.0],
            "waste_kg_recycled": [5.0],
        }
    )
    path = _write_csv(tmp_path, "consumo.csv", df)

    result = load_consumption(path)

    assert len(result) == 1
    assert pd.api.types.is_datetime64_any_dtype(result["date"])
    assert result.loc[0, "employees"] == 10


def test_load_consumption_missing_column_raises(tmp_path):
    df = pd.DataFrame({"date": ["2024-01-01"], "department": ["TI"]})
    path = _write_csv(tmp_path, "consumo.csv", df)

    with pytest.raises(SchemaError):
        load_consumption(path)


def test_load_consumption_sorted_by_date(tmp_path):
    df = pd.DataFrame(
        {
            "date": ["2024-02-01", "2024-01-01"],
            "department": ["TI", "TI"],
            "region": ["Sudeste", "Sudeste"],
            "employees": [10, 10],
            "energy_kwh": [100.0, 90.0],
            "fuel_liters": [5.0, 4.0],
            "travel_km_air": [0.0, 0.0],
            "travel_km_road": [0.0, 0.0],
            "travel_km_rail": [0.0, 0.0],
            "waste_kg_landfill": [0.0, 0.0],
            "waste_kg_recycled": [0.0, 0.0],
        }
    )
    path = _write_csv(tmp_path, "consumo.csv", df)

    result = load_consumption(path)

    assert result["date"].tolist() == sorted(result["date"].tolist())


def test_load_goals_ok(tmp_path):
    df = pd.DataFrame(
        {
            "department": ["TI"],
            "baseline_year": [2024],
            "target_year": [2026],
            "target_reduction_pct": [0.15],
        }
    )
    path = _write_csv(tmp_path, "metas.csv", df)

    result = load_goals(path)

    assert len(result) == 1
    assert result.loc[0, "target_reduction_pct"] == pytest.approx(0.15)


def test_load_goals_missing_column_raises(tmp_path):
    df = pd.DataFrame({"department": ["TI"]})
    path = _write_csv(tmp_path, "metas.csv", df)

    with pytest.raises(SchemaError):
        load_goals(path)


def test_load_emission_factors_ok(tmp_path):
    df = pd.DataFrame(
        {
            "year": [2024],
            "region": ["Sudeste"],
            "source": ["energy_kwh"],
            "factor_kg_co2e_per_unit": [0.08],
        }
    )
    path = _write_csv(tmp_path, "fatores.csv", df)

    result = load_emission_factors(path)

    assert len(result) == 1
    assert result.loc[0, "factor_kg_co2e_per_unit"] == pytest.approx(0.08)


def test_load_emission_factors_missing_column_raises(tmp_path):
    df = pd.DataFrame({"year": [2024], "region": ["Sudeste"]})
    path = _write_csv(tmp_path, "fatores.csv", df)

    with pytest.raises(SchemaError):
        load_emission_factors(path)
