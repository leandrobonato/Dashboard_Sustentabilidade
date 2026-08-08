"""Pegada de Carbono — Dashboard de Sustentabilidade Corporativa (Dash).

Ponto de entrada da aplicação. Layout, filtros e callbacks ficam neste
módulo; as regras de negócio (emissões, ranking, projeção, metas) vivem em
``src/``.
"""

from __future__ import annotations

import os

import dash
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, State, dash_table, dcc, html

from src.config import (
    APP_TITLE,
    DATA_PATH,
    DEPARTMENT_COLORS,
    FACTORS_PATH,
    GOALS_PATH,
    MITIGATION_ACTIONS,
    SCOPE_COLORS,
)
from src.data_loader import load_consumption, load_emission_factors, load_goals
from src.emissions import compute_emissions, emissions_by_source
from src.goals import goal_progress
from src.projections import project_emissions
from src.ranking import department_ranking
from src.report import build_report_workbook

RAW_DF = load_consumption(DATA_PATH)
GOALS_DF = load_goals(GOALS_PATH)
FACTORS_DF = load_emission_factors(FACTORS_PATH)
DF = compute_emissions(RAW_DF, FACTORS_DF)

MIN_DATE = DF["date"].min().date()
MAX_DATE = DF["date"].max().date()
DEPARTMENTS = sorted(DF["department"].unique())

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.FLATLY], title=APP_TITLE)
server = app.server  # exposto para deploy via gunicorn/render/etc.


# --------------------------------------------------------------------------- #
# Helpers de formatação e figuras vazias
# --------------------------------------------------------------------------- #

def format_ton(kg: float) -> str:
    return f"{kg / 1000:,.1f} t CO2e".replace(",", "X").replace(".", ",").replace("X", ".")


def format_percent(fraction: float) -> str:
    return f"{fraction * 100:.1f}%"


def _empty_figure(message: str) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=message, xref="paper", yref="paper", x=0.5, y=0.5, showarrow=False,
        font=dict(size=14, color="#888"),
    )
    fig.update_layout(
        xaxis=dict(visible=False), yaxis=dict(visible=False),
        template="plotly_white", height=320,
    )
    return fig


def _apply_filters(start_date, end_date, departments) -> pd.DataFrame:
    filtered = DF
    if start_date:
        filtered = filtered[filtered["date"] >= pd.Timestamp(start_date)]
    if end_date:
        filtered = filtered[filtered["date"] <= pd.Timestamp(end_date)]
    if departments:
        filtered = filtered[filtered["department"].isin(departments)]
    return filtered


# --------------------------------------------------------------------------- #
# Componentes de layout
# --------------------------------------------------------------------------- #

def kpi_card(title: str, value_id: str) -> dbc.Card:
    return dbc.Card(
        dbc.CardBody(
            [
                html.P(title, className="kpi-label"),
                html.H3(id=value_id, className="kpi-value"),
            ]
        ),
        className="kpi-card shadow-sm",
    )


def data_table(df: pd.DataFrame, page_size: int = 10) -> dash_table.DataTable:
    return dash_table.DataTable(
        data=df.to_dict("records"),
        columns=[{"name": col.replace("_", " ").title(), "id": col} for col in df.columns],
        page_size=page_size,
        sort_action="native",
        filter_action="native",
        style_table={"overflowX": "auto"},
        style_cell={"fontFamily": "Segoe UI, sans-serif", "fontSize": 13, "padding": "6px 10px"},
        style_header={"fontWeight": "600", "backgroundColor": "#eef1f5"},
    )


filters = dbc.Row(
    [
        dbc.Col(
            [
                html.Label("Período", className="filter-label"),
                dcc.DatePickerRange(
                    id="date-range",
                    min_date_allowed=MIN_DATE,
                    max_date_allowed=MAX_DATE,
                    start_date=MIN_DATE,
                    end_date=MAX_DATE,
                    display_format="MM/YYYY",
                ),
            ],
            md=4,
        ),
        dbc.Col(
            [
                html.Label("Departamento", className="filter-label"),
                dcc.Dropdown(
                    id="department-filter",
                    options=[{"label": d, "value": d} for d in DEPARTMENTS],
                    multi=True,
                    placeholder="Todos os departamentos",
                ),
            ],
            md=5,
        ),
        dbc.Col(
            [
                html.Label(" ", className="filter-label d-none d-md-block"),
                html.Div(
                    [
                        dbc.Button("Limpar filtros", id="reset-filters-button", color="link", size="sm", className="px-0 me-3"),
                        dbc.Button("Baixar relatório (Excel)", id="export-button", color="success", size="sm", outline=True),
                        dcc.Download(id="download-report"),
                    ],
                    className="d-flex align-items-center h-100",
                ),
            ],
            md=3,
        ),
    ],
    className="filters-row g-3",
)

kpi_row = dbc.Row(
    [
        dbc.Col(kpi_card("Emissões totais (CO2e)", "kpi-total"), md=3, sm=6),
        dbc.Col(kpi_card("Escopo 1 — direto", "kpi-scope1"), md=3, sm=6),
        dbc.Col(kpi_card("Escopo 2 — energia", "kpi-scope2"), md=3, sm=6),
        dbc.Col(kpi_card("Escopo 3 — indireto", "kpi-scope3"), md=3, sm=6),
    ],
    className="g-3 my-3",
)

tab_overview = dbc.Tab(
    label="Emissões por Escopo",
    tab_id="tab-overview",
    children=[
        dbc.Row(
            [
                dbc.Col(dcc.Graph(id="treemap-graph"), md=6),
                dbc.Col(dcc.Graph(id="timeline-graph"), md=6),
            ],
            className="g-3 mt-1",
        ),
    ],
)

tab_ranking = dbc.Tab(
    label="Ranking de Departamentos",
    tab_id="tab-ranking",
    children=[
        dcc.Graph(id="ranking-graph", className="mt-2"),
        html.H5("Detalhamento por departamento", className="mt-3"),
        html.Div(id="ranking-table-container"),
    ],
)

tab_projection = dbc.Tab(
    label="Projeção de Redução",
    tab_id="tab-projection",
    children=[
        dbc.Row(
            [
                dbc.Col(
                    [
                        html.Label("Ações de mitigação simuladas", className="filter-label"),
                        dcc.Checklist(
                            id="mitigation-actions",
                            options=[
                                {"label": f" {a['label']} (-{a['reduction_pct']*100:.0f}% no {a['scope']})", "value": a["id"]}
                                for a in MITIGATION_ACTIONS
                            ],
                            value=[],
                            className="mitigation-checklist",
                            labelStyle={"display": "block", "marginBottom": "8px"},
                        ),
                        html.P(id="mitigation-summary", className="text-muted mt-2 small"),
                    ],
                    md=4,
                ),
                dbc.Col(dcc.Graph(id="projection-graph"), md=8),
            ],
            className="g-3 mt-1",
        ),
    ],
)

tab_goals = dbc.Tab(
    label="Metas e Progresso",
    tab_id="tab-goals",
    children=[
        html.Div(id="goals-cards-container", className="mt-3"),
        html.H5("Detalhamento das metas", className="mt-4"),
        html.Div(id="goals-table-container"),
    ],
)

app.layout = dbc.Container(
    [
        html.Div(
            [
                html.H1(APP_TITLE),
                html.P(
                    "Demonstração de gestão de pegada de carbono corporativa a partir de "
                    "dados sintéticos: emissões de Escopo 1/2/3, ranking de departamentos, "
                    "projeção de redução com ações de mitigação e progresso de metas.",
                    className="lead",
                ),
            ],
            className="app-header",
        ),
        filters,
        kpi_row,
        dbc.Tabs(
            [tab_overview, tab_ranking, tab_projection, tab_goals],
            id="tabs",
            active_tab="tab-overview",
        ),
        html.Footer(
            "Dashboard construído com Dash + Plotly · dados 100% sintéticos, gerados para "
            "fins demonstrativos · fatores de emissão ilustrativos (não usar para inventário real).",
            className="app-footer",
        ),
    ],
    fluid=True,
    className="app-container",
)


# --------------------------------------------------------------------------- #
# Callback principal — recalcula tudo a partir dos filtros selecionados
# --------------------------------------------------------------------------- #

@app.callback(
    Output("kpi-total", "children"),
    Output("kpi-scope1", "children"),
    Output("kpi-scope2", "children"),
    Output("kpi-scope3", "children"),
    Output("treemap-graph", "figure"),
    Output("timeline-graph", "figure"),
    Output("ranking-graph", "figure"),
    Output("ranking-table-container", "children"),
    Output("projection-graph", "figure"),
    Output("mitigation-summary", "children"),
    Output("goals-cards-container", "children"),
    Output("goals-table-container", "children"),
    Input("date-range", "start_date"),
    Input("date-range", "end_date"),
    Input("department-filter", "value"),
    Input("mitigation-actions", "value"),
)
def update_dashboard(start_date, end_date, departments, action_ids):
    action_ids = action_ids or []
    filtered = _apply_filters(start_date, end_date, departments)

    # ---- KPIs -------------------------------------------------------- #
    total_kg = filtered["total_kg"].sum()
    scope1_kg = filtered["scope1_kg"].sum()
    scope2_kg = filtered["scope2_kg"].sum()
    scope3_kg = filtered["scope3_kg"].sum()

    # ---- Treemap por fonte (destaque) ----------------------------------- #
    source_df = emissions_by_source(filtered)
    if not source_df.empty:
        treemap_fig = px.treemap(
            source_df, path=["scope", "source"], values="kg_co2e",
            color="scope", color_discrete_map=SCOPE_COLORS,
            title="Emissões por escopo e fonte (kg CO2e)",
        )
        treemap_fig.update_traces(textinfo="label+value+percent parent")
        treemap_fig.update_layout(template="plotly_white", height=440, margin=dict(t=50, l=10, r=10, b=10))
    else:
        treemap_fig = _empty_figure("Sem dados no período/filtro selecionado.")

    # ---- Linha do tempo por escopo --------------------------------------- #
    if not filtered.empty:
        monthly = (
            filtered.groupby(pd.Grouper(key="date", freq="MS"))
            [["scope1_kg", "scope2_kg", "scope3_travel_kg", "scope3_waste_kg"]]
            .sum()
            .reset_index()
        )
        monthly = monthly.rename(
            columns={
                "scope1_kg": "Escopo 1", "scope2_kg": "Escopo 2",
                "scope3_travel_kg": "Escopo 3 — Viagens", "scope3_waste_kg": "Escopo 3 — Resíduos",
            }
        )
        monthly_long = monthly.melt(id_vars="date", var_name="Escopo", value_name="kg_co2e")
        timeline_fig = px.area(
            monthly_long, x="date", y="kg_co2e", color="Escopo",
            color_discrete_map=SCOPE_COLORS,
            labels={"date": "Mês", "kg_co2e": "Emissões (kg CO2e)"},
            title="Evolução mensal das emissões por escopo",
        )
        timeline_fig.update_layout(template="plotly_white", height=440)
    else:
        timeline_fig = _empty_figure("Sem dados no período/filtro selecionado.")

    # ---- Ranking de departamentos ----------------------------------------- #
    ranking_df = department_ranking(filtered)
    if not ranking_df.empty:
        ranking_fig = px.bar(
            ranking_df.sort_values("per_capita_kg", ascending=False),
            x="per_capita_kg", y="department", orientation="h", color="department",
            color_discrete_map=DEPARTMENT_COLORS,
            labels={"per_capita_kg": "Emissão per capita (kg CO2e/colaborador)", "department": "Departamento"},
            title="Ranking de sustentabilidade — emissão per capita (menor é melhor)",
        )
        ranking_fig.update_layout(template="plotly_white", height=420, showlegend=False)
        ranking_table = data_table(ranking_df.round(1))
    else:
        ranking_fig = _empty_figure("Sem dados no período/filtro selecionado.")
        ranking_table = html.P("Sem dados no período/filtro selecionado.", className="text-muted")

    # ---- Projeção de redução ---------------------------------------------- #
    baseline_projection = project_emissions(filtered, action_ids=[])
    scenario_projection = project_emissions(filtered, action_ids=action_ids)

    if not scenario_projection.empty:
        projection_fig = go.Figure()
        historical = scenario_projection[~scenario_projection["is_projection"]]
        projection_fig.add_trace(
            go.Scatter(
                x=historical["date"], y=historical["total_kg"], mode="lines",
                name="Histórico", line=dict(color="#455A64", width=2),
            )
        )

        baseline_future = baseline_projection[baseline_projection["is_projection"]]
        projection_fig.add_trace(
            go.Scatter(
                x=baseline_future["date"], y=baseline_future["total_kg"], mode="lines",
                name="Projeção — sem ações", line=dict(color="#B71C1C", width=2, dash="dot"),
            )
        )

        if action_ids:
            scenario_future = scenario_projection[scenario_projection["is_projection"]]
            projection_fig.add_trace(
                go.Scatter(
                    x=scenario_future["date"], y=scenario_future["total_kg"], mode="lines",
                    name="Projeção — com ações selecionadas", line=dict(color="#2E7D32", width=2, dash="dash"),
                )
            )

        projection_fig.update_layout(
            template="plotly_white", height=460,
            title="Emissões totais — histórico e projeção (12 meses)",
            xaxis_title="Mês", yaxis_title="Emissões (kg CO2e)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )

        if action_ids:
            end_baseline = baseline_future["total_kg"].iloc[-1] if not baseline_future.empty else 0
            end_scenario = scenario_projection[scenario_projection["is_projection"]]["total_kg"].iloc[-1]
            reduction = (end_baseline - end_scenario) / end_baseline if end_baseline else 0.0
            mitigation_summary = (
                f"Com as ações selecionadas, a emissão projetada ao final de 12 meses cai "
                f"{format_percent(reduction)} em relação ao cenário sem intervenção."
            )
        else:
            mitigation_summary = "Selecione uma ou mais ações para simular o impacto na projeção."
    else:
        projection_fig = _empty_figure("Histórico insuficiente para projetar (selecione um período maior).")
        mitigation_summary = ""

    # ---- Metas e progresso -------------------------------------------------- #
    dept_filter = departments if departments else None
    goals_scope = GOALS_DF[GOALS_DF["department"].isin(dept_filter)] if dept_filter else GOALS_DF
    progress_df = goal_progress(DF, goals_scope)

    if not progress_df.empty:
        goal_cards = []
        for _, row in progress_df.iterrows():
            progress_pct = max(0.0, min(1.0, row["progress_pct"]))
            on_track = row["achieved_reduction_pct"] >= 0
            bar_color = "success" if row["progress_pct"] >= 1 else ("warning" if on_track else "danger")
            goal_cards.append(
                dbc.Col(
                    dbc.Card(
                        dbc.CardBody(
                            [
                                html.H6(row["department"], className="goal-dept"),
                                html.P(
                                    f"Meta: -{format_percent(row['target_reduction_pct'])} até {row['target_year']} "
                                    f"(base {row['baseline_year']})",
                                    className="text-muted small mb-2",
                                ),
                                dbc.Progress(value=progress_pct * 100, color=bar_color, className="mb-2"),
                                html.P(
                                    f"Alcançado até {row['current_year']}: {format_percent(row['achieved_reduction_pct'])}",
                                    className="small mb-0",
                                ),
                            ]
                        ),
                        className="shadow-sm goal-card",
                    ),
                    md=4, sm=6, className="mb-3",
                )
            )
        goals_cards_container = dbc.Row(goal_cards)
        goals_table = data_table(progress_df.round(3))
    else:
        goals_cards_container = html.P("Sem metas disponíveis para os departamentos selecionados.", className="text-muted")
        goals_table = html.P("Sem dados disponíveis.", className="text-muted")

    return (
        format_ton(total_kg),
        format_ton(scope1_kg),
        format_ton(scope2_kg),
        format_ton(scope3_kg),
        treemap_fig,
        timeline_fig,
        ranking_fig,
        ranking_table,
        projection_fig,
        mitigation_summary,
        goals_cards_container,
        goals_table,
    )


# --------------------------------------------------------------------------- #
# Limpar filtros
# --------------------------------------------------------------------------- #

@app.callback(
    Output("date-range", "start_date"),
    Output("date-range", "end_date"),
    Output("department-filter", "value"),
    Input("reset-filters-button", "n_clicks"),
    prevent_initial_call=True,
)
def reset_filters(n_clicks):
    return MIN_DATE, MAX_DATE, None


# --------------------------------------------------------------------------- #
# Exportar relatório (Excel)
# --------------------------------------------------------------------------- #

@app.callback(
    Output("download-report", "data"),
    Input("export-button", "n_clicks"),
    State("date-range", "start_date"),
    State("date-range", "end_date"),
    State("department-filter", "value"),
    prevent_initial_call=True,
)
def export_report(n_clicks, start_date, end_date, departments):
    filtered = _apply_filters(start_date, end_date, departments)

    source_df = emissions_by_source(filtered)
    ranking_df = department_ranking(filtered)

    dept_filter = departments if departments else None
    goals_scope = GOALS_DF[GOALS_DF["department"].isin(dept_filter)] if dept_filter else GOALS_DF
    progress_df = goal_progress(DF, goals_scope)

    workbook = build_report_workbook(filtered, source_df, ranking_df, progress_df)
    return dcc.send_bytes(workbook.getvalue(), "relatorio_sustentabilidade.xlsx")


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=int(os.environ.get("PORT", 8050)))
