from __future__ import annotations

import openpyxl
import pandas as pd

from src.report import build_report_workbook


def _filtered_df():
    return pd.DataFrame(
        {
            "total_kg": [100.0, 200.0],
            "scope1_kg": [40.0, 80.0],
            "scope2_kg": [30.0, 60.0],
            "scope3_kg": [30.0, 60.0],
        }
    )


def _source_df():
    return pd.DataFrame({"scope": ["Escopo 1"], "source": ["Combustível"], "kg_co2e": [120.0]})


def _ranking_df():
    return pd.DataFrame({"rank": [1], "department": ["TI"], "total_kg": [300.0], "per_capita_kg": [30.0]})


def _goals_df():
    return pd.DataFrame({"department": ["TI"], "achieved_reduction_pct": [0.1], "progress_pct": [0.5]})


def test_build_report_workbook_has_expected_sheets():
    buffer = build_report_workbook(_filtered_df(), _source_df(), _ranking_df(), _goals_df())
    workbook = openpyxl.load_workbook(buffer)
    assert workbook.sheetnames == ["Resumo", "Emissoes por Fonte", "Ranking Departamentos", "Metas e Progresso"]


def test_build_report_workbook_summary_total_matches():
    buffer = build_report_workbook(_filtered_df(), _source_df(), _ranking_df(), _goals_df())
    workbook = openpyxl.load_workbook(buffer)
    summary_sheet = workbook["Resumo"]
    total_value = summary_sheet.cell(row=2, column=2).value
    assert total_value == 300.0


def test_build_report_workbook_empty_filtered_df():
    empty = pd.DataFrame(columns=["total_kg", "scope1_kg", "scope2_kg", "scope3_kg"])
    buffer = build_report_workbook(empty, _source_df(), _ranking_df(), _goals_df())
    workbook = openpyxl.load_workbook(buffer)
    summary_sheet = workbook["Resumo"]
    assert summary_sheet.cell(row=2, column=2).value == 0.0
