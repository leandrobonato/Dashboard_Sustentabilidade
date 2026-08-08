from __future__ import annotations

import pandas as pd

from src.emissions import compute_emissions
from src.projections import monthly_totals, project_emissions


def _growing_df(factors_df, n_months: int = 6):
    dates = pd.date_range("2024-01-01", periods=n_months, freq="MS")
    rows = []
    for i, date in enumerate(dates):
        rows.append(
            {
                "date": date,
                "department": "TI",
                "region": "Sudeste",
                "employees": 10,
                "energy_kwh": 1000.0 + i * 100,
                "fuel_liters": 10.0,
                "travel_km_air": 0.0,
                "travel_km_road": 0.0,
                "travel_km_rail": 0.0,
                "waste_kg_landfill": 0.0,
                "waste_kg_recycled": 0.0,
            }
        )
    return compute_emissions(pd.DataFrame(rows), factors_df)


def test_monthly_totals_aggregates_by_month(factors_df):
    result = monthly_totals(_growing_df(factors_df))
    assert len(result) == 6
    assert "total_kg" in result.columns


def test_monthly_totals_empty_input():
    empty = pd.DataFrame(columns=["date", "scope1_kg", "scope2_kg", "scope3_travel_kg", "scope3_waste_kg"])
    result = monthly_totals(empty)
    assert result.empty


def test_project_emissions_extends_horizon(factors_df):
    result = project_emissions(_growing_df(factors_df), action_ids=[], months_ahead=12)
    projected_rows = result[result["is_projection"]]
    assert len(projected_rows) == 12


def test_project_emissions_continues_upward_trend(factors_df):
    result = project_emissions(_growing_df(factors_df), action_ids=[], months_ahead=3)
    historical_last = result[~result["is_projection"]]["total_kg"].iloc[-1]
    projected_first = result[result["is_projection"]]["total_kg"].iloc[0]
    assert projected_first > historical_last


def test_project_emissions_with_action_reduces_scope2(factors_df):
    baseline = project_emissions(_growing_df(factors_df), action_ids=[], months_ahead=3)
    with_solar = project_emissions(_growing_df(factors_df), action_ids=["solar"], months_ahead=3)

    baseline_future_total = baseline[baseline["is_projection"]]["total_kg"].sum()
    scenario_future_total = with_solar[with_solar["is_projection"]]["total_kg"].sum()

    assert scenario_future_total < baseline_future_total


def test_project_emissions_flat_history_no_error(factors_df):
    dates = pd.date_range("2024-01-01", periods=3, freq="MS")
    rows = [
        {
            "date": d, "department": "TI", "region": "Sudeste", "employees": 10,
            "energy_kwh": 500.0, "fuel_liters": 5.0, "travel_km_air": 0.0,
            "travel_km_road": 0.0, "travel_km_rail": 0.0,
            "waste_kg_landfill": 0.0, "waste_kg_recycled": 0.0,
        }
        for d in dates
    ]
    df = compute_emissions(pd.DataFrame(rows), factors_df)
    result = project_emissions(df, action_ids=[], months_ahead=2)
    assert not result["total_kg"].isna().any()


def test_project_emissions_empty_input():
    empty = pd.DataFrame(columns=["date", "scope1_kg", "scope2_kg", "scope3_travel_kg", "scope3_waste_kg"])
    result = project_emissions(empty, action_ids=[])
    assert result.empty
