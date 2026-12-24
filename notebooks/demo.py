import copy

import pandas as pd

from deckbridge.auth.session import create_gslides_session
from deckbridge.backends.gslides_backend import GSlidesBackend
from deckbridge.backends.pptx_backend import PPTXBackend
from deckbridge.deck.blocks import ChartBlock
from deckbridge.deck.deck import Deck, DeckConfig
from deckbridge.deck.specs import ChartSpec
from deckbridge.layouts.registry import LAYOUTS
from deckbridge.themes.default import THEME


def main():
    df = pd.DataFrame(
        {
            "month": ["Jan", "Feb", "Mar", "Apr"],
            "revenue": [10, 14, 9, 18],
            "cost": [2, 4, 3, 1],
        }
    )

    custom_theme = copy.deepcopy(THEME)
    custom_theme["slots"]["deck_title"]["font_size"] = 44

    deck = Deck(
        config=DeckConfig(
            theme=custom_theme,
            layouts=LAYOUTS,
        )
    )

    # -----------------------
    # Title slide
    # -----------------------
    deck.add_slide(
        deck_title="Demo - deck_title", deck_author="deckbridge - deck_author"
    )

    # -----------------------
    # Chart slide
    # -----------------------
    chart1 = ChartSpec(
        chart_type="line",
        data=df,
        x="month",
        series=[
            {
                "column": "revenue",
                "name": "Revenue!",
                "color": "#C00000",
                "dash_style": "solid",
            },
            {"column": "cost", "name": "Cost!", "color": "#7030A0"},
        ],
        value_axis_range=(0, 100),
        value_axis_tick_format="$0.0",
    )

    chart2 = ChartSpec(
        chart_type="bar",
        data=df,
        x="month",
        y=["revenue", "cost"],
        value_axis_tick_format="0.0%",
        show_data_labels=True,
    )

    chart3 = ChartSpec(
        chart_type="line",
        data=df * 2,
        x="month",
        y="revenue",
    )

    chart4 = ChartSpec(
        chart_type="line",
        data=df,
        x="month",
        series=[
            {"column": "revenue", "name": "Revenue!"},
            {"column": "cost", "name": "Cost!"},
        ],
        value_axis_range=(0, 100),
        value_axis_tick_format="$0.0",
    )

    long_data = df.melt(id_vars="month")
    long_data["variable"] = pd.Categorical(
        long_data["variable"], categories=["revenue", "cost"], ordered=True
    )
    long_data.sort_values("variable", inplace=True)

    chart5 = ChartSpec(
        chart_type="line",
        data=long_data,
        x="month",
        y="value",
        series_field="variable",
        data_format="long",
        value_axis_range=(0, 100),
        value_axis_tick_format="$0.0",
    )

    chart6 = ChartSpec(
        chart_type="line",
        data=df.melt(id_vars="month"),
        x="month",
        y="value",
        series=[
            {"column": "revenue", "name": "Revenue!"},
            {"column": "cost", "name": "Cost!"},
        ],
        series_field="variable",
        data_format="long",
        value_axis_range=(0, 100),
        value_axis_tick_format="$0.0",
    )

    chart7 = ChartSpec(
        chart_type="area_stacked",
        data=df,
        x="month",
        series=[
            {
                "column": "revenue",
                "name": "Revenue!",
                "color": "#C00000",
                "dash_style": "solid",
            },
            {"column": "cost", "name": "Cost!", "color": "#7030A0"},
        ],
        value_axis_range=(0, 100),
        value_axis_tick_format="$0.0",
    )

    chart8 = ChartSpec(
        chart_type="area_stacked_100",
        data=df,
        x="month",
        series=[
            {
                "column": "revenue",
                "name": "Revenue!",
                "color": "#C00000",
                "dash_style": "solid",
            },
            {"column": "cost", "name": "Cost!", "color": "#7030A0"},
        ],
        value_axis_range=(0, 1),
        value_axis_tick_format="0%",
    )

    chart9 = ChartSpec(
        chart_type="bar_stacked",
        data=df,
        x="month",
        series=[
            {
                "column": "revenue",
                "name": "Revenue!",
                "color": "#C00000",
                "dash_style": "solid",
            },
            {"column": "cost", "name": "Cost!", "color": "#7030A0"},
        ],
        value_axis_range=(0, 100),
        value_axis_tick_format="$0.0",
    )

    chart10 = ChartSpec(
        chart_type="column_stacked",
        data=df,
        x="month",
        series=[
            {
                "column": "revenue",
                "name": "Revenue!",
                "color": "#C00000",
                "dash_style": "solid",
            },
            {"column": "cost", "name": "Cost!", "color": "#7030A0"},
        ],
        value_axis_range=(0, 100),
        value_axis_tick_format="$0.0",
    )

    scatter_df = df.copy()
    scatter_df["month"] = scatter_df["month"].replace(
        {"Jan": 0, "Feb": 1, "Mar": 2, "Apr": 3}
    )
    chart11 = ChartSpec(
        chart_type="scatter",
        data=scatter_df,
        x="month",
        series=[
            {
                "column": "revenue",
                "name": "Revenue!",
                "color": "#C00000",
                "dash_style": "solid",
            },
            {"column": "cost", "name": "Cost!", "color": "#7030A0"},
        ],
        value_axis_range=(0, 100),
        value_axis_tick_format="$0.0",
    )

    deck.add_slide(
        slide_title="Revenue Trend - Slide Title",
        content={
            "chart_1": ChartBlock(
                chart=chart1,
                chart_title="Revenue Trend (Line) - Chart Title",
                chart_subtitle="2024 Actuals",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
        },
        color_legend=[
            {
                "label": "Revenue",
                "color": "#C00000",
            },
            {
                "label": "Cost",
                "color": "#7030A0",
            },
            {
                "label": "Revenue",
                "color": "#C00000",
            },
            {
                "label": "Cost",
                "color": "#7030A0",
            },
        ],
        dash_legend=[
            {
                "label": "Revenue",
                "dash_style": "solid",
                "color": "#C00000",
            },
            {
                "label": "Cost",
                "dash_style": "dash",
                "color": "#7030A0",
            },
        ],
        notes="Notes: Adjusted for recent acquisitions.",
    )

    deck.add_slide(
        slide_title="Revenue Trend - Slide Title",
        content={
            "chart_1": ChartBlock(
                chart=chart1,
                chart_title="Revenue Trend (Line) - Chart Title",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
            "chart_2": ChartBlock(
                chart=chart2,
                chart_title="Revenue (Bar) - Chart Title",
                value_axis_title="Month",
                category_axis_title="Revenue",
                style_overrides={
                    "chart_title": {"font_size": 16},
                    "legend": {"visible": False},
                },
            ),
        },
    )

    deck.add_slide(
        slide_title="Revenue Trend - Slide Title",
        content={
            "chart_1": ChartBlock(
                chart=chart1,
                chart_title="Revenue Trend (Line) - Chart Title",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
            "chart_2": ChartBlock(
                chart=chart2,
                chart_title="Revenue (Bar) - Chart Title",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
            "chart_3": ChartBlock(
                chart=chart3,
                chart_title="Revenue Trend (Line) - Chart Title",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
        },
    )

    deck.add_slide(
        slide_title="These should all be the same (except for legend names)",
        content={
            "chart_1": ChartBlock(
                chart=chart4,
                chart_title="Revenue Trend (Line) - Chart Title",
                chart_subtitle="2024 Actuals",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
            "chart_2": ChartBlock(
                chart=chart5,
                chart_title="Revenue Trend (Line) - Chart Title",
                chart_subtitle="2024 Actuals",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
            "chart_3": ChartBlock(
                chart=chart6,
                chart_title="Revenue Trend (Line) - Chart Title",
                chart_subtitle="2024 Actuals",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
        },
        notes="Notes: Adjusted for recent acquisitions.",
    )

    deck.add_slide(
        slide_title="These should all be the same (except for legend names)",
        content={
            "chart_1": ChartBlock(
                chart=chart4,
                chart_title="Revenue Trend (Line) - Chart Title",
                chart_subtitle="2024 Actuals",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
            "chart_2": ChartBlock(
                chart=chart5,
                chart_title="Revenue Trend (Line) - Chart Title",
                chart_subtitle="2024 Actuals",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
            "chart_3": ChartBlock(
                chart=chart6,
                chart_title="Revenue Trend (Line) - Chart Title",
                chart_subtitle="2024 Actuals",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
        },
        sync_value_axis=True,
        notes="Notes: Adjusted for recent acquisitions.",
    )

    deck.add_slide(
        slide_title="These should all be the same (except for legend names)",
        content={
            "chart_1": ChartBlock(
                chart=chart4,
                chart_title="Revenue Trend (Line) - Chart Title",
                chart_subtitle="2024 Actuals",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
            "chart_2": ChartBlock(
                chart=chart5,
                chart_title="Revenue Trend (Line) - Chart Title",
                chart_subtitle="2024 Actuals",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
            "chart_3": ChartBlock(
                chart=chart6,
                chart_title="Revenue Trend (Line) - Chart Title",
                chart_subtitle="2024 Actuals",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
        },
        sync_value_axis=(0, 30),
        notes="Notes: Adjusted for recent acquisitions.",
    )

    deck.add_slide(
        slide_title="These should all be the same (except for legend names)",
        layout="four_chart",
        content={
            "chart_1": ChartBlock(
                chart=chart4,
                chart_title="Revenue Trend (Line) - Chart Title",
                chart_subtitle="2024 Actuals",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
            "chart_2": ChartBlock(
                chart=chart5,
                chart_title="Revenue Trend (Line) - Chart Title",
                chart_subtitle="2024 Actuals",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
            "chart_3": ChartBlock(
                chart=chart6,
                chart_title="Revenue Trend (Line) - Chart Title",
                chart_subtitle="2024 Actuals",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
            "chart_4": ChartBlock(
                chart=chart6,
                chart_title="Revenue Trend (Line) - Chart Title",
                chart_subtitle="2024 Actuals",
                value_axis_title="Month",
                category_axis_title="Revenue",
            ),
        },
        sync_value_axis=(0, 30),
        notes="Notes: Adjusted for recent acquisitions.",
    )

    deck.add_slide(
        slide_title="Revenue Trend - Slide Title",
        layout="four_chart",
        content={
            "chart_1": ChartBlock(chart=chart7),
            "chart_2": ChartBlock(chart=chart8),
            "chart_3": ChartBlock(chart=chart9),
            "chart_4": ChartBlock(chart=chart10),
        },
    )

    deck.add_slide(
        slide_title="Revenue Trend - Slide Title",
        content={
            "chart_1": ChartBlock(chart=chart11),
        },
    )

    # -----------------------
    # Additional layouts
    # -----------------------
    deck.add_slide(
        layout="section_title_slide",
        slide_title="Additional Layouts Demo",
        section_body="Stacked and grid chart layouts (2 stacked through 10-chart).",
    )

    def _make_grid_content(n):
        return {
            f"chart_{i}": ChartBlock(
                chart=chart1 if i % 2 == 1 else chart2,
                chart_title=f"Chart {i}",
                value_axis_title="Value",
                category_axis_title="Month",
            )
            for i in range(1, n + 1)
        }

    deck.add_slide(
        slide_title="Two Chart Stacked",
        layout="two_chart_stacked",
        content=_make_grid_content(2),
    )

    deck.add_slide(
        slide_title="Three Chart Stacked",
        layout="three_chart_stacked",
        content=_make_grid_content(3),
    )

    deck.add_slide(
        slide_title="Four Chart Stacked (2x2)",
        layout="four_chart_stacked",
        content=_make_grid_content(4),
    )

    deck.add_slide(
        slide_title="Five Chart Layout (inferred)",
        content=_make_grid_content(5),
    )

    deck.add_slide(
        slide_title="Six Chart Layout (inferred)",
        content=_make_grid_content(6),
    )

    deck.add_slide(
        slide_title="Eight Chart Layout (inferred)",
        content=_make_grid_content(8),
    )

    deck.add_slide(
        slide_title="Ten Chart Layout (inferred)",
        content=_make_grid_content(10),
    )

    # -----------------------
    # Render PPTX
    # -----------------------
    deck.render(PPTXBackend("demo.pptx"))

    # -----------------------
    # Render Google Slides
    # -----------------------
    session = create_gslides_session("Q4 Deck")

    deck.render(GSlidesBackend(**session))


if __name__ == "__main__":
    main()
