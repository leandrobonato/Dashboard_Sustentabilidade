from __future__ import annotations

import pandas as pd

from src.ranking import department_ranking


def _emissions_df():
    return pd.DataFrame(
        {
            "department": ["A", "A", "B", "B"],
            "employees": [10, 10, 5, 5],
            "total_kg": [1000.0, 1000.0, 100.0, 100.0],
        }
    )


def test_department_ranking_orders_by_per_capita_ascending():
    result = department_ranking(_emissions_df())
    assert result["department"].tolist() == ["B", "A"]


def test_department_ranking_assigns_sequential_rank():
    result = department_ranking(_emissions_df())
    assert result["rank"].tolist() == [1, 2]


def test_department_ranking_per_capita_value():
    result = department_ranking(_emissions_df())
    dept_a = result[result["department"] == "A"].iloc[0]
    assert dept_a["per_capita_kg"] == 200.0  # 2000 kg / 10 employees


def test_department_ranking_empty_input():
    empty = pd.DataFrame(columns=["department", "employees", "total_kg"])
    result = department_ranking(empty)
    assert result.empty
