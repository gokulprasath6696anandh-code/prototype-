"""Plotly figures with one shared visual style (transparent, dark, muted grid)."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from campuspulse import config

C = config.COLORS
_FONT = dict(family="Inter, Segoe UI, system-ui, sans-serif", color=C["muted"], size=12)


def _style(fig: go.Figure, height: int, legend: bool = False) -> go.Figure:
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=_FONT,
        height=height,
        margin=dict(l=4, r=12, t=10, b=4),
        showlegend=legend,
        hoverlabel=dict(bgcolor="#161E3E", bordercolor="#2B3766", font=dict(color=C["text"])),
    )
    fig.update_xaxes(gridcolor="rgba(255,255,255,0.05)", zerolinecolor="rgba(255,255,255,0.08)",
                     linecolor="rgba(255,255,255,0.08)", tickfont=dict(color=C["muted"]))
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.05)", zerolinecolor="rgba(255,255,255,0.08)",
                     linecolor="rgba(255,255,255,0.08)", tickfont=dict(color=C["muted"]))
    return fig


def category_bars(df: pd.DataFrame, height: int = 300) -> go.Figure:
    data = df.sort_values("count", ascending=True)
    fig = px.bar(data, x="count", y="category", orientation="h", text="count")
    fig.update_traces(
        marker=dict(color=data["count"], colorscale=[[0, "#3B5BDB"], [1, "#8B5CF6"]], line=dict(width=0)),
        textposition="outside", cliponaxis=False, textfont=dict(color=C["text"]),
        hovertemplate="<b>%{y}</b><br>%{x} complaints<extra></extra>",
    )
    fig.update_layout(xaxis_title=None, yaxis_title=None, coloraxis_showscale=False)
    return _style(fig, height)


def status_donut(df: pd.DataFrame, height: int = 280) -> go.Figure:
    fig = go.Figure(go.Pie(
        labels=df["status"], values=df["count"], hole=0.7, sort=False,
        marker=dict(colors=[config.STATUS_COLORS[s] for s in df["status"]],
                    line=dict(color=C["bg"], width=3)),
        textinfo="none", hovertemplate="<b>%{label}</b><br>%{value} complaints<extra></extra>",
    ))
    total = int(df["count"].sum())
    fig.add_annotation(text=f"<b>{total}</b><br><span style='font-size:11px'>total</span>",
                       showarrow=False, font=dict(size=22, color=C["text"]))
    fig.update_layout(legend=dict(orientation="h", y=-0.08, x=0.5, xanchor="center",
                                  font=dict(color=C["muted"])))
    return _style(fig, height, legend=True)


def priority_bars(df: pd.DataFrame, height: int = 260) -> go.Figure:
    fig = px.bar(df, x="priority", y="count", text="count")
    fig.update_traces(
        marker=dict(color=[config.PRIORITY_COLORS[p] for p in df["priority"]], line=dict(width=0)),
        textposition="outside", cliponaxis=False, textfont=dict(color=C["text"]),
        hovertemplate="<b>%{x}</b><br>%{y} complaints<extra></extra>",
    )
    fig.update_layout(xaxis_title=None, yaxis_title=None)
    return _style(fig, height)


def weekly_trend(df: pd.DataFrame, height: int = 280) -> go.Figure:
    fig = go.Figure(go.Scatter(
        x=df["week"], y=df["submitted"], mode="lines+markers",
        line=dict(color="#8B5CF6", width=3, shape="spline"),
        marker=dict(size=8, color="#C4B5FD", line=dict(color="#8B5CF6", width=2)),
        fill="tozeroy", fillcolor="rgba(91,140,255,0.14)",
        hovertemplate="Week of %{x}<br><b>%{y}</b> submitted<extra></extra>",
    ))
    fig.update_yaxes(rangemode="tozero", dtick=1)
    return _style(fig, height)
