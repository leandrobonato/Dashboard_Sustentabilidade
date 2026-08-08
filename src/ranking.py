"""Ranking de departamentos por emissões — total e per capita."""

from __future__ import annotations

import pandas as pd


def department_ranking(df: pd.DataFrame) -> pd.DataFrame:
    """Rankeia departamentos por emissão per capita (menor = mais sustentável)."""
    if df.empty:
        return pd.DataFrame(
            columns=["rank", "department", "total_kg", "avg_employees", "per_capita_kg"]
        )

    grouped = (
        df.groupby("department")
        .agg(total_kg=("total_kg", "sum"), avg_employees=("employees", "mean"))
        .reset_index()
    )
    grouped["per_capita_kg"] = grouped["total_kg"] / grouped["avg_employees"]
    grouped = grouped.sort_values("per_capita_kg").reset_index(drop=True)
    grouped.insert(0, "rank", grouped.index + 1)

    return grouped
