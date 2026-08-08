from __future__ import annotations

import pandas as pd
import pytest

from src.goals import goal_progress


def _emissions_df():
    dates = pd.to_datetime(["2024-06-01", "2025-06-01"])
    return pd.DataFrame(
        {
            "date": dates,
            "department": ["TI", "TI"],
            "total_kg": [1000.0, 800.0],
        }
    )


def _goals_df():
    return pd.DataFrame(
        {
            "department": ["TI"],
            "baseline_year": [2024],
            "target_year": [2026],
            "target_reduction_pct": [0.30],
        }
    )


def test_goal_progress_computes_achieved_reduction():
    result = goal_progress(_emissions_df(), _goals_df())
    row = result.iloc[0]
    assert row["achieved_reduction_pct"] == pytest.approx(0.2)  # (1000-800)/1000


def test_goal_progress_computes_progress_pct():
    result = goal_progress(_emissions_df(), _goals_df())
    row = result.iloc[0]
    assert row["progress_pct"] == pytest.approx(0.2 / 0.30)


def test_goal_progress_missing_baseline_year_skipped():
    goals = pd.DataFrame(
        {
            "department": ["TI"],
            "baseline_year": [2020],  # não existe no histórico
            "target_year": [2026],
            "target_reduction_pct": [0.30],
        }
    )
    result = goal_progress(_emissions_df(), goals)
    assert result.empty


def test_goal_progress_empty_inputs():
    empty_emissions = pd.DataFrame(columns=["date", "department", "total_kg"])
    result = goal_progress(empty_emissions, _goals_df())
    assert result.empty
