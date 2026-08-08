"""Progresso das metas de redução de emissões por departamento."""

from __future__ import annotations

import pandas as pd


def goal_progress(emissions_df: pd.DataFrame, goals_df: pd.DataFrame) -> pd.DataFrame:
    """Compara emissões do ano-base com o ano mais recente disponível, contra a meta definida.

    Usa sempre o histórico completo por departamento (não o filtro de período da tela),
    pois a meta é referenciada a um ano-base e um ano-alvo fixos, independentes do
    recorte temporal que o usuário está explorando nas demais abas.
    """
    if emissions_df.empty or goals_df.empty:
        return pd.DataFrame(
            columns=[
                "department", "baseline_year", "current_year", "target_year",
                "baseline_kg", "current_kg", "target_reduction_pct",
                "achieved_reduction_pct", "progress_pct",
            ]
        )

    df = emissions_df.copy()
    df["year"] = df["date"].dt.year
    yearly = df.groupby(["department", "year"])["total_kg"].sum().reset_index()

    rows = []
    for _, goal in goals_df.iterrows():
        dept = goal["department"]
        baseline_year = int(goal["baseline_year"])
        target_year = int(goal["target_year"])
        target_pct = float(goal["target_reduction_pct"])

        dept_yearly = yearly[yearly["department"] == dept]
        baseline_row = dept_yearly[dept_yearly["year"] == baseline_year]
        if baseline_row.empty or dept_yearly.empty:
            continue

        baseline_kg = float(baseline_row["total_kg"].iloc[0])
        current_year = int(dept_yearly["year"].max())
        current_kg = float(dept_yearly.loc[dept_yearly["year"] == current_year, "total_kg"].iloc[0])

        achieved_pct = (baseline_kg - current_kg) / baseline_kg if baseline_kg else 0.0
        progress_pct = achieved_pct / target_pct if target_pct else 0.0

        rows.append(
            {
                "department": dept,
                "baseline_year": baseline_year,
                "current_year": current_year,
                "target_year": target_year,
                "baseline_kg": baseline_kg,
                "current_kg": current_kg,
                "target_reduction_pct": target_pct,
                "achieved_reduction_pct": achieved_pct,
                "progress_pct": progress_pct,
            }
        )

    return pd.DataFrame(rows)
