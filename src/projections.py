"""Projeção de emissões futuras com base em tendência histórica e ações de mitigação."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import MITIGATION_ACTIONS, PROJECTION_MONTHS, SCOPE_COLUMNS


def monthly_totals(df: pd.DataFrame) -> pd.DataFrame:
    """Agrega emissões por mês nas 4 sub-categorias de escopo usadas na projeção."""
    if df.empty:
        return pd.DataFrame(columns=["date", *SCOPE_COLUMNS, "total_kg"])

    monthly = (
        df.groupby(pd.Grouper(key="date", freq="MS"))[list(SCOPE_COLUMNS)]
        .sum()
        .reset_index()
    )
    monthly["total_kg"] = monthly[list(SCOPE_COLUMNS)].sum(axis=1)
    return monthly


def _trend_projection(values: np.ndarray, months_ahead: int) -> np.ndarray:
    """Extrapola uma série mensal por regressão linear simples (mínimos quadrados)."""
    n = len(values)
    if n < 2 or np.allclose(values, values[0]):
        base = float(values[-1]) if n else 0.0
        return np.full(months_ahead, base)

    x = np.arange(n)
    slope, intercept = np.polyfit(x, values, 1)
    future_x = np.arange(n, n + months_ahead)
    projected = intercept + slope * future_x
    return np.clip(projected, a_min=0.0, a_max=None)


def _combined_reduction(action_ids: list[str]) -> dict[str, float]:
    """Combina a redução de todas as ações selecionadas que afetam o mesmo escopo."""
    reduction_by_scope: dict[str, float] = {}
    for action in MITIGATION_ACTIONS:
        if action["id"] not in action_ids:
            continue
        scope = action["scope"]
        current = reduction_by_scope.get(scope, 0.0)
        reduction_by_scope[scope] = 1 - (1 - current) * (1 - action["reduction_pct"])
    return reduction_by_scope


def project_emissions(
    df: pd.DataFrame,
    action_ids: list[str] | None = None,
    months_ahead: int = PROJECTION_MONTHS,
) -> pd.DataFrame:
    """Retorna o histórico mensal + projeção futura, aplicando reduções das ações selecionadas."""
    action_ids = action_ids or []
    monthly = monthly_totals(df)
    if monthly.empty:
        return monthly.assign(is_projection=False)

    monthly = monthly.copy()
    monthly["is_projection"] = False

    reduction_by_scope = _combined_reduction(action_ids)
    n = len(monthly)
    last_date = monthly["date"].max()
    future_dates = pd.date_range(last_date + pd.DateOffset(months=1), periods=months_ahead, freq="MS")

    future = pd.DataFrame({"date": future_dates, "is_projection": True})
    for col, scope_label in SCOPE_COLUMNS.items():
        projected = _trend_projection(monthly[col].to_numpy(), months_ahead)
        reduction = reduction_by_scope.get(scope_label, 0.0)
        future[col] = projected * (1 - reduction)

    future["total_kg"] = future[list(SCOPE_COLUMNS)].sum(axis=1)

    return pd.concat([monthly, future], ignore_index=True)
