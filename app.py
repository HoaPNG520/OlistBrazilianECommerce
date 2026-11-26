"""
Olist E-Commerce Analytics Dashboard
=====================================
Run locally:   python app.py          (http://localhost:8050)
Deploy:        gunicorn app:server

Reads the outputs of the notebooks in processed/:
  - master_orders.csv            (01)
  - repeat_customers.csv, repeat_by_cohort.csv, repeat_drivers.csv, repeat_model_metrics.csv   (03)
  - demand_forecasts.csv, forecast_metrics.csv                                                  (04)
  - customer_segments.csv, segment_summary.csv                                                  (05)
"""

import dash
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, dcc, html

# ── THEME ───────────────────────────────────────────────────────────────
BG = "#111410"
BG_CARD = "#181a16"
GREEN = "#4ade80"
BLUE = "#60a5fa"
ORANGE = "#fb923c"
PURPLE = "#c084fc"
YELLOW = "#fbbf24"
TEXT = "#e4e8e0"
MUTED = "#6a7068"
BORDER = "#2a2e28"

PLOT_LAYOUT = dict(
    plot_bgcolor=BG,
    paper_bgcolor=BG_CARD,
    font=dict(color=TEXT, size=12),
    margin=dict(t=40, b=30, l=10, r=10),
    xaxis=dict(gridcolor=BORDER, zerolinecolor=BORDER),
    yaxis=dict(gridcolor=BORDER, zerolinecolor=BORDER),
)

SEGMENT_ORDER = ["Repeat customers", "Recent, high value", "Recent, low value", "Lapsed, high value",
                 "Lapsed, low value"]
SEGMENT_COLORS = dict(zip(SEGMENT_ORDER, [GREEN, BLUE, YELLOW, ORANGE, PURPLE]))
WIN_START, WIN_END = "2017-01-01", "2018-08-31 23:59:59"      # complete months only (see notebook 02)


# ── LOAD DATA ────────────────────────────────────────────────────────────
def load_data():
    p = "processed/"
    return dict(
        master=pd.read_csv(p + "master_orders.csv", parse_dates=["order_purchase_timestamp"]),
        repeat=pd.read_csv(p + "repeat_customers.csv"),
        cohorts=pd.read_csv(p + "repeat_by_cohort.csv", parse_dates=["cohort"]),
        drivers=pd.read_csv(p + "repeat_drivers.csv"),
        model=pd.read_csv(p + "repeat_model_metrics.csv"),
        forecasts=pd.read_csv(p + "demand_forecasts.csv", parse_dates=["ds"]),
        fc_metrics=pd.read_csv(p + "forecast_metrics.csv"),
        segs=pd.read_csv(p + "customer_segments.csv"),
        seg_summary=pd.read_csv(p + "segment_summary.csv"),
    )


try:
    D = load_data()
    DATA_LOADED, LOAD_ERROR = True, ""
except Exception as e:                      # show the error in the page instead of crashing
    D, DATA_LOADED, LOAD_ERROR = {}, False, f"{e}. Run notebooks 01-05 first."

if DATA_LOADED:
    master = D["master"]
    delivered = master[master["order_status"] == "delivered"]
    window = delivered[delivered["order_purchase_timestamp"].between(WIN_START, WIN_END)]
    monthly = (window.set_index("order_purchase_timestamp").resample("MS")["order_value"]
               .agg(gmv="sum", orders="count").reset_index())
    reviewed = delivered.dropna(subset=["review_score", "delivery_delay_days"]).copy()
    reviewed["delay_bucket"] = pd.cut(
        reviewed["delivery_delay_days"], bins=[-999, -8, 0, 3, 7, 14, 999],
        labels=["8+d early", "0-7d early", "1-3d late", "4-7d late", "8-14d late", "15+d late"])
    bucket_stats = (reviewed.groupby("delay_bucket", observed=True)["review_score"].mean()
                    .reset_index(name="avg_review"))


# ── UI HELPERS ───────────────────────────────────────────────────────────
def card(children, style=None):
    base = {"background": BG_CARD, "borderRadius": "8px", "border": f"1px solid {BORDER}",
            "padding": "16px 20px", "marginBottom": "16px"}
    if style:
        base.update(style)
    return html.Div(children, style=base)


def kpi(label, value, color=GREEN):
    return html.Div(
        [html.Div(value, style={"fontSize": "28px", "fontWeight": "700", "color": color}),
         html.Div(label, style={"fontSize": "12px", "color": MUTED, "marginTop": "2px"})],
        style={"textAlign": "center", "flex": "1"})


def section_title(text):
    return html.H5(text, style={"color": TEXT, "marginBottom": "12px", "fontWeight": "600", "fontSize": "14px",
                                "textTransform": "uppercase", "letterSpacing": "0.05em"})


def note(text):
    return html.P(text, style={"color": MUTED, "fontSize": "13px", "marginTop": "8px"})


def graph(fig):
    return dcc.Graph(figure=fig, config={"displayModeBar": False})


def row(*children):
    return html.Div([html.Div(c, style={"flex": "1", "minWidth": "0"}) for c in children],
                    style={"display": "flex", "gap": "16px"})


def not_loaded():
    return html.Div(f"Data load error: {LOAD_ERROR}", style={"color": ORANGE, "padding": "20px"})


# ── TABS ─────────────────────────────────────────────────────────────────
def tab_overview():
    if not DATA_LOADED:
        return not_loaded()
    fig_gmv = go.Figure(go.Bar(x=monthly["order_purchase_timestamp"], y=monthly["gmv"], marker_color=GREEN))
    fig_gmv.update_layout(title="Monthly GMV (R$), Jan 2017 – Aug 2018", height=300, **PLOT_LAYOUT)
    fig_rev = go.Figure(go.Bar(x=bucket_stats["delay_bucket"].astype(str), y=bucket_stats["avg_review"],
                               marker_color=[GREEN, GREEN, YELLOW, ORANGE, ORANGE, "#b91c1c"]))
    fig_rev.update_layout(title="Average review score by delivery delay", height=300, yaxis_range=[0, 5],
                          **PLOT_LAYOUT)
    return html.Div([
        card(html.Div([
            kpi("Delivered orders", f"{len(delivered):,}"),
            kpi("GMV (items, excl. freight)", f"R$ {delivered['order_value'].sum() / 1e6:.1f}M", BLUE),
            kpi("Avg review score", f"{delivered['review_score'].mean():.2f}", YELLOW),
            kpi("Delivered late", f"{delivered['is_late'].mean():.1%}", ORANGE),
        ], style={"display": "flex", "gap": "8px"})),
        row(card([section_title("Revenue over time"), graph(fig_gmv)]),
            card([section_title("Delivery vs satisfaction"), graph(fig_rev)])),
    ])


def tab_repeat():
    if not DATA_LOADED:
        return not_loaded()
    rep, coh, drv, mdl = D["repeat"], D["cohorts"], D["drivers"], D["model"]
    fig_coh = go.Figure(go.Scatter(x=coh["cohort"], y=coh["returned"], mode="lines+markers",
                                   line=dict(color=GREEN, width=2)))
    fig_coh.update_layout(title="180-day return rate by month of first purchase", height=300,
                          yaxis_tickformat=".1%", yaxis_rangemode="tozero", **PLOT_LAYOUT)
    rv = drv[drv["dimension"] == "first-order review"].sort_values("value")
    fig_rv = go.Figure(go.Bar(x=rv["value"], y=rv["rate"], marker_color=BLUE,
                              error_y=dict(type="data", symmetric=False, array=rv["ci_high"] - rv["rate"],
                                           arrayminus=rv["rate"] - rv["ci_low"], color=MUTED)))
    fig_rv.update_layout(title="Return rate by first-order review (95% CI)", height=300, yaxis_tickformat=".1%",
                         **PLOT_LAYOUT)
    cat = drv[drv["dimension"] == "category"].sort_values("rate")
    fig_cat = go.Figure(go.Bar(x=cat["rate"], y=cat["value"], orientation="h", marker_color=BLUE,
                               error_x=dict(type="data", symmetric=False, array=cat["ci_high"] - cat["rate"],
                                            arrayminus=cat["rate"] - cat["ci_low"], color=MUTED)))
    fig_cat.update_layout(title="Return rate by first-order category (1,000+ customers)", height=420,
                          xaxis_tickformat=".1%", **PLOT_LAYOUT)
    best = mdl.sort_values("ROC-AUC", ascending=False).iloc[0]
    returned = rep["returned_180d"].astype(bool)
    return html.Div([
        card(html.Div([
            kpi("Customers with a 180-day window", f"{len(rep):,}"),
            kpi("Returned within 180 days", f"{returned.mean():.1%}", ORANGE),
            kpi("Median days to return (of those who did)", f"{rep.loc[returned, 'days_to_return'].median():.0f}", BLUE),
            kpi("Best model ROC-AUC", f"{best['ROC-AUC']:.2f}", PURPLE),
        ], style={"display": "flex", "gap": "8px"})),
        row(card([section_title("Cohorts"), graph(fig_coh)]),
            card([section_title("First-order experience"), graph(fig_rv)])),
        card([section_title("Category"), graph(fig_cat),
              note("Customers are identified by customer_unique_id. A return is an order on a later day than the "
                   "first one. First-order data predicts returns only weakly (see notebook 03), so this tab "
                   "describes behaviour rather than scoring individuals.")]),
    ])


def tab_segments():
    if not DATA_LOADED:
        return not_loaded()
    s = D["seg_summary"].set_index("segment").reindex(SEGMENT_ORDER).reset_index()
    colors = [SEGMENT_COLORS[x] for x in s["segment"]]
    fig_share = go.Figure([
        go.Bar(x=s["segment"], y=s["customer_share"], name="share of customers", marker_color=BLUE),
        go.Bar(x=s["segment"], y=s["revenue_share"], name="share of revenue", marker_color=ORANGE),
    ])
    fig_share.update_layout(barmode="group", title="Customers vs revenue by segment", height=320,
                            yaxis_tickformat=".0%", legend=dict(orientation="h", y=1.12), **PLOT_LAYOUT)
    fig_spend = go.Figure(go.Bar(x=s["segment"], y=s["avg_spend"], marker_color=colors))
    fig_spend.update_layout(title="Average spend per customer (R$)", height=320, **PLOT_LAYOUT)
    sample = D["segs"].sample(min(4000, len(D["segs"])), random_state=42)
    fig_sc = px.scatter(sample, x="recency", y="monetary", color="segment", log_y=True, opacity=0.5,
                        color_discrete_map=SEGMENT_COLORS, category_orders={"segment": SEGMENT_ORDER},
                        labels={"recency": "Days since last order", "monetary": "Total spend (R$, log scale)"})
    fig_sc.update_traces(marker_size=4)
    fig_sc.update_layout(title="Recency vs spend (4,000-customer sample)", height=380, **PLOT_LAYOUT)
    return html.Div([
        row(card([section_title("Size and value"), graph(fig_share)]),
            card([section_title("Spend"), graph(fig_spend)])),
        card([section_title("Recency vs spend"), graph(fig_sc),
              note("Rules: repeat = 2+ orders; recent = last order within 180 days; high value = spend at or above "
                   "the median single order. See notebook 05.")]),
    ])


def tab_forecast():
    if not DATA_LOADED:
        return not_loaded()
    cats = sorted(D["forecasts"]["category"].unique(), key=lambda c: (c != "ALL CATEGORIES", c))
    m = (D["fc_metrics"].pivot(index="category", columns="model", values="WAPE")
         [["naive", "4-week mean", "prophet"]].loc[cats])
    table = html.Table(
        [html.Tr([html.Th(h, style={"color": MUTED, "padding": "4px 12px", "textAlign": "left"})
                  for h in ["Category", "Naive", "4-week mean", "Prophet"]])] +
        [html.Tr([html.Td(c, style={"padding": "4px 12px"})] +
                 [html.Td(f"{v:.1%}", style={"padding": "4px 12px",
                                              "color": GREEN if v == m.loc[c].min() else TEXT})
                  for v in m.loc[c]]) for c in cats],
        style={"color": TEXT, "fontSize": "13px"})
    return html.Div([
        card([section_title("Category"),
              dcc.Dropdown(id="forecast-category-dropdown", options=[{"label": c, "value": c} for c in cats],
                           value=cats[0], clearable=False, style={"color": "#111"})]),
        card([section_title("Weekly orders: actual vs 12-week holdout forecasts"),
              dcc.Graph(id="forecast-chart", config={"displayModeBar": False})]),
        card([section_title("Holdout error (WAPE, lower is better; best in green)"), table,
              note("WAPE = total absolute error ÷ total actual orders over the 12 holdout weeks. "
                   "See notebook 04 for why the series stops at the week ending 2018-08-19.")]),
    ])


# ── APP ──────────────────────────────────────────────────────────────────
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.CYBORG], suppress_callback_exceptions=True)
server = app.server  # for gunicorn

TAB_STYLE = {"color": MUTED, "padding": "8px 16px", "border": "none", "background": "none", "cursor": "pointer",
             "fontSize": "13px", "fontWeight": "500", "letterSpacing": "0.03em"}
SELECTED = {**TAB_STYLE, "color": GREEN, "borderBottom": f"2px solid {GREEN}"}
TABS = [("Overview", "overview"), ("Repeat purchases", "repeat"), ("Segments", "segments"),
        ("Forecasting", "forecast")]

app.layout = html.Div(
    style={"background": BG, "minHeight": "100vh", "fontFamily": "Inter, sans-serif"},
    children=[
        html.Div([
            html.Span("Olist Analytics", style={"color": GREEN, "fontWeight": "700", "fontSize": "16px"}),
            dcc.Tabs(id="main-tabs", value="overview", style={"flex": "1"},
                     children=[dcc.Tab(label=l, value=v, style=TAB_STYLE, selected_style=SELECTED) for l, v in TABS]),
        ], style={"background": BG_CARD, "borderBottom": f"1px solid {BORDER}", "padding": "12px 24px",
                  "display": "flex", "alignItems": "center", "gap": "32px"}),
        html.Div(id="tab-content", style={"padding": "20px 28px", "maxWidth": "1400px", "margin": "0 auto"}),
    ],
)


@app.callback(Output("tab-content", "children"), Input("main-tabs", "value"))
def render_tab(tab):
    return {"overview": tab_overview, "repeat": tab_repeat, "segments": tab_segments,
            "forecast": tab_forecast}.get(tab, tab_overview)()


@app.callback(Output("forecast-chart", "figure"), Input("forecast-category-dropdown", "value"))
def update_forecast(category):
    if not category or not DATA_LOADED:
        return go.Figure()
    fc = D["forecasts"][D["forecasts"]["category"] == category].sort_values("ds")
    h = fc[fc["split"] == "holdout"]
    fig = go.Figure([
        go.Scatter(x=fc["ds"], y=fc["y"], name="actual", line=dict(color=TEXT, width=2)),
        go.Scatter(x=pd.concat([h["ds"], h["ds"][::-1]]), y=pd.concat([h["yhat_upper"], h["yhat_lower"][::-1]]),
                   fill="toself", fillcolor="rgba(96,165,250,0.15)", line=dict(width=0), name="Prophet 80% interval"),
        go.Scatter(x=h["ds"], y=h["yhat"], name="Prophet", line=dict(color=BLUE, width=2)),
        go.Scatter(x=h["ds"], y=h["mean4"], name="4-week mean", line=dict(color=ORANGE, width=2, dash="dash")),
    ])
    fig.update_layout(title=category, yaxis_title="Orders per week", height=400,
                      legend=dict(orientation="h", y=1.12), **PLOT_LAYOUT)
    return fig


if __name__ == "__main__":
    app.run(debug=True, port=8050)
