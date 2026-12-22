from __future__ import annotations

import folium
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def build_trend_chart(df: pd.DataFrame, threshold: float = 80.0):
    fig = px.line(
        df,
        x="timestamp",
        y="level",
        color="bin_id",
        markers=True,
        title="Multi-Bin Fill-Level Trend (%)",
        color_discrete_sequence=["#22d3ee", "#f472b6", "#34d399", "#fbbf24", "#a78bfa"],
    )
    fig.add_hline(y=threshold, line_dash="dash", line_color="#fb7185", annotation_text=f"Alert {threshold:.0f}%")
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.55)",
        font_color="#f8fafc",
        yaxis_range=[0, 105],
    )
    return fig


def build_capacity_gauge(avg_fill: float, threshold: float = 80.0) -> go.Figure:
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number+delta",
            value=avg_fill,
            delta={"reference": threshold, "increasing": {"color": "#f43f5e"}, "decreasing": {"color": "#34d399"}},
            title={"text": "Fleet Average Fill vs. Threshold"},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": "#22d3ee"},
                "steps": [
                    {"range": [0, 50], "color": "rgba(16,185,129,0.28)"},
                    {"range": [50, threshold], "color": "rgba(245,158,11,0.28)"},
                    {"range": [threshold, 100], "color": "rgba(244,63,94,0.34)"},
                ],
                "threshold": {"line": {"color": "#fb7185", "width": 4}, "value": threshold},
            },
        )
    )
    fig.update_layout(height=280, paper_bgcolor="rgba(0,0,0,0)", font_color="#f8fafc")
    return fig


def build_bin_map(snapshot: pd.DataFrame, threshold: float = 80.0, tile_style: str = "Voyager") -> folium.Map:
    if snapshot.empty:
        return folium.Map(location=[30.9010, 75.8573], zoom_start=14, tiles="CartoDB voyager")

    tiles_map = {
        "Voyager": "CartoDB voyager",
        "Street": "OpenStreetMap",
        "Positron": "CartoDB positron",
    }
    m = folium.Map(
        location=[float(snapshot["lat"].mean()), float(snapshot["lon"].mean())],
        zoom_start=14,
        tiles=tiles_map.get(tile_style, "CartoDB voyager"),
    )

    for row in snapshot.itertuples():
        color = "#f43f5e" if row.level >= threshold else ("#f59e0b" if row.level >= 50.0 else "#10b981")
        folium.CircleMarker(
            location=[row.lat, row.lon],
            radius=14,
            color="#ffffff",
            weight=2,
            fill=True,
            fill_color=color,
            fill_opacity=0.88,
            tooltip=f"{row.bin_id} • {row.zone} • {row.level:.1f}%",
            popup=f"<b>{row.bin_id}</b> ({row.zone})<br>Fill: {row.level:.1f}%<br>Gas: {row.gas_ppm:.0f} ppm",
        ).add_to(m)

    return m