"""Geração do relatório Excel exportável a partir da tela atual do dashboard."""

from __future__ import annotations

import io

import pandas as pd


def build_report_workbook(
    filtered_df: pd.DataFrame,
    source_df: pd.DataFrame,
    ranking_df: pd.DataFrame,
    goals_df: pd.DataFrame,
) -> io.BytesIO:
    """Monta um workbook Excel (abas: Resumo, Emissões por Fonte, Ranking, Metas)."""
    buffer = io.BytesIO()

    summary_df = pd.DataFrame(
        {
            "Métrica": [
                "Emissões totais (kg CO2e)",
                "Escopo 1 — direto (kg CO2e)",
                "Escopo 2 — energia (kg CO2e)",
                "Escopo 3 — indireto (kg CO2e)",
            ],
            "Valor": [
                filtered_df["total_kg"].sum() if not filtered_df.empty else 0.0,
                filtered_df["scope1_kg"].sum() if not filtered_df.empty else 0.0,
                filtered_df["scope2_kg"].sum() if not filtered_df.empty else 0.0,
                filtered_df["scope3_kg"].sum() if not filtered_df.empty else 0.0,
            ],
        }
    )

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        summary_df.to_excel(writer, sheet_name="Resumo", index=False)
        source_df.to_excel(writer, sheet_name="Emissoes por Fonte", index=False)
        ranking_df.to_excel(writer, sheet_name="Ranking Departamentos", index=False)
        goals_df.to_excel(writer, sheet_name="Metas e Progresso", index=False)

    buffer.seek(0)
    return buffer
