"""Single reference demo script exercising deckbridge layouts, chart types, legends, and backends."""

import copy
import random

import pandas as pd

from deckbridge.auth.session import create_gslides_session
from deckbridge.backends.gslides_backend import GSlidesBackend
from deckbridge.backends.pptx_backend import PPTXBackend
from deckbridge.deck.blocks import ChartBlock
from deckbridge.deck.deck import Deck, DeckConfig
from deckbridge.deck.specs import ChartSpec
from deckbridge.layouts.registry import LAYOUTS
from deckbridge.themes.default import THEME


def _generate_mock_data():
    """Generate randomized wide-format, long-format, and scatter DataFrames."""
    rng = random.Random()
    months = ["Jan", "Feb", "Mar", "Apr"]
    quarters = ["2018-Q1", "2018-Q2", "2018-Q3", "2018-Q4"]

    wide_df = pd.DataFrame(
        {
            "month": months,
            "revenue": [round(rng.uniform(20, 80), 1) for _ in months],
            "cost": [round(rng.uniform(5, 40), 1) for _ in months],
        }
    )

    long_rows = []
    for quarter in quarters:
        for series_name in ("pop_one", "pop_two"):
            long_rows.append(
                {
                    "category": quarter,
                    "series": series_name,
                    "value": round(rng.uniform(-10, 20), 1),
                }
            )
    long_df = pd.DataFrame(long_rows)

    scatter_df = pd.DataFrame(
        {
            "x": list(range(len(months))),
            "revenue": wide_df["revenue"],
            "cost": wide_df["cost"],
        }
    )

    return wide_df, long_df, scatter_df


def main():
    """Build demo.pptx and a Google Slides deck covering all deckbridge features."""
    wide_df, long_df, scatter_df = _generate_mock_data()

    custom_theme = copy.deepcopy(THEME)
    custom_theme["slots"]["deck_title"]["font_size"] = 44

    deck = Deck(config=DeckConfig(theme=custom_theme, layouts=LAYOUTS))

    # -----------------------
    # Title slide
    # -----------------------
    deck.add_slide(deck_title="deckbridge Demo", deck_author="Reference Script")

    # -----------------------
    # Shared chart specs
    # -----------------------
    wide_series = [
        {"column": "revenue", "name": "Revenue", "color": "#C00000", "dash_style": "solid", "line_width": 2.25},
        {"column": "cost", "name": "Cost", "color": "#7030A0", "dash_style": "dash", "line_width": 1.5},
    ]
    long_series = [
        {"column": "pop_one", "name": "Population One", "color": "#469990", "dash_style": "solid", "line_width": 2.25},
        {"column": "pop_two", "name": "Population Two", "color": "#4363D8", "dash_style": "dash", "line_width": 1.5},
    ]

    line_chart = ChartSpec(
        chart_type="line",
        data=wide_df,
        x="month",
        series=wide_series,
        value_axis_range=(0, 100),
        value_axis_tick_format="$0.0",
    )
    bar_chart = ChartSpec(
        chart_type="bar",
        data=wide_df,
        x="month",
        y=["revenue", "cost"],
        value_axis_tick_format="$0.0",
        show_data_labels=True,
    )
    single_series_chart = ChartSpec(chart_type="line", data=wide_df, x="month", y="revenue")

    long_line_chart = ChartSpec(
        chart_type="line",
        data=long_df,
        x="category",
        y="value",
        data_format="long",
        series_field="series",
        series=long_series,
    )
    long_bar_chart = ChartSpec(
        chart_type="bar",
        data=long_df,
        x="category",
        y="value",
        data_format="long",
        series_field="series",
        series=long_series,
    )

    area_stacked = ChartSpec(
        chart_type="area_stacked",
        data=wide_df,
        x="month",
        series=wide_series,
        value_axis_range=(0, 120),
        value_axis_tick_format="$0.0",
    )
    area_stacked_100 = ChartSpec(
        chart_type="area_stacked_100",
        data=wide_df,
        x="month",
        series=wide_series,
        value_axis_range=(0, 1),
        value_axis_tick_format="0%",
    )
    bar_stacked = ChartSpec(
        chart_type="bar_stacked",
        data=wide_df,
        x="month",
        series=wide_series,
        value_axis_range=(0, 120),
        value_axis_tick_format="$0.0",
    )
    column_stacked = ChartSpec(
        chart_type="column_stacked",
        data=wide_df,
        x="month",
        series=wide_series,
        value_axis_range=(0, 120),
        value_axis_tick_format="$0.0",
    )
    scatter_chart = ChartSpec(
        chart_type="scatter",
        data=scatter_df,
        x="x",
        series=wide_series,
        value_axis_range=(0, 100),
        value_axis_tick_format="$0.0",
    )

    color_legend = [
        {"label": "Revenue", "color": "#C00000"},
        {"label": "Cost", "color": "#7030A0"},
        {"label": "Population One", "color": "#469990"},
        {"label": "Population Two", "color": "#4363D8"},
    ]
    dash_legend = [
        {"label": "Revenue", "dash_style": "solid", "color": "#C00000"},
        {"label": "Cost", "dash_style": "dash", "color": "#7030A0"},
    ]

    # -----------------------
    # Core features & chart types
    # -----------------------
    deck.add_slide(
        slide_title="One Chart with Legends & Notes",
        content={
            "chart_1": ChartBlock(
                chart=line_chart,
                chart_title="Revenue vs Cost (Line)",
                chart_subtitle="Randomized sample data",
                value_axis_title="USD",
                category_axis_title="Month",
            ),
        },
        color_legend=color_legend,
        dash_legend=dash_legend,
        notes="Notes: Randomized demo data.",
    )

    deck.add_slide(
        slide_title="Two Charts with Style Overrides",
        content={
            "chart_1": ChartBlock(
                chart=line_chart,
                chart_title="Line Chart",
                value_axis_title="USD",
                category_axis_title="Month",
            ),
            "chart_2": ChartBlock(
                chart=bar_chart,
                chart_title="Bar Chart (Legend Hidden)",
                value_axis_title="USD",
                category_axis_title="Month",
                style_overrides={
                    "chart_title": {"font_size": 16},
                    "legend": {"visible": False},
                },
            ),
        },
    )

    deck.add_slide(
        slide_title="Three Charts (Wide vs Long vs Single Series)",
        content={
            "chart_1": ChartBlock(chart=line_chart, chart_title="Wide Line"),
            "chart_2": ChartBlock(chart=long_line_chart, chart_title="Long Line"),
            "chart_3": ChartBlock(chart=single_series_chart, chart_title="Single Series"),
        },
        sync_value_axis=True,
        notes="Notes: Y-axis synced automatically across charts.",
    )

    deck.add_slide(
        slide_title="Stacked Chart Types (1x4)",
        content={
            "chart_1": ChartBlock(chart=area_stacked, chart_title="Area Stacked"),
            "chart_2": ChartBlock(chart=area_stacked_100, chart_title="Area Stacked 100%"),
            "chart_3": ChartBlock(chart=bar_stacked, chart_title="Bar Stacked"),
            "chart_4": ChartBlock(chart=column_stacked, chart_title="Column Stacked"),
        },
    )

    deck.add_slide(
        slide_title="Scatter Chart",
        content={
            "chart_1": ChartBlock(chart=scatter_chart, chart_title="Scatter (Randomized Data)"),
        },
    )

    # -----------------------
    # Layout gallery (section title + 1 to 10 charts)
    # -----------------------
    deck.add_slide(
        layout="section_title_slide",
        slide_title="Layout Gallery",
        section_body="Stacked and grid chart layouts (1 through 10 charts) using randomized long-format data.",
    )

    def _build_grid_content(count):
        return {f"chart_{i}": ChartBlock(chart=long_bar_chart if i % 2 == 1 else long_line_chart) for i in range(1, count + 1)}

    gallery_legend = [
        {"label": "Population One", "color": "#469990"},
        {"label": "Population Two", "color": "#4363D8"},
    ]

    for title, count, explicit_layout in [
        ("One Chart Layout", 1, None),
        ("Two Chart Layout", 2, None),
        ("Two Chart Stacked Layout", 2, "two_chart_stacked"),
        ("Three Chart Layout", 3, None),
        ("Three Chart Stacked Layout", 3, "three_chart_stacked"),
        ("Four Chart Layout (1x4)", 4, None),
        ("Four Chart Stacked Layout (2x2)", 4, "four_chart_stacked"),
        ("Five Chart Layout", 5, None),
        ("Six Chart Layout", 6, None),
        ("Eight Chart Layout", 8, None),
        ("Ten Chart Layout", 10, None),
    ]:
        deck.add_slide(
            layout=explicit_layout,
            slide_title=title,
            content=_build_grid_content(count),
            color_legend=gallery_legend,
            notes="Notes:",
        )

    # -----------------------
    # Render PPTX & Google Slides
    # -----------------------
    deck.render(PPTXBackend("demo.pptx"))

    session = create_gslides_session("Deckbridge Demo")
    deck.render(GSlidesBackend(**session))


if __name__ == "__main__":
    main()
