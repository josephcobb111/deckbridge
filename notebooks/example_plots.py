"""Replicates the python-pptx-helper example_plots.ipynb notebook using deckbridge."""

import pandas as pd

from deckbridge.auth.session import create_gslides_session
from deckbridge.backends.gslides_backend import GSlidesBackend
from deckbridge.backends.pptx_backend import PPTXBackend
from deckbridge.deck.blocks import ChartBlock
from deckbridge.deck.deck import Deck
from deckbridge.deck.specs import ChartSpec


def main():
    """Build example.pptx and a Google Slides deck from python-pptx-helper's mock data."""
    mock_data = pd.DataFrame(
        {
            "metric_1_values": [2.5, -3.6, 5, 5.7, -6.7, 4.7, 5.7, 6.7],
            "metric_2_values": [4.5, 5.6, 2.7, 3.7, 1.7, 2.7, 3.7, 1.7],
            "category": [
                "2018-Q1",
                "2018-Q1",
                "2018-Q2",
                "2018-Q2",
                "2018-Q3",
                "2018-Q3",
                "2018-Q4",
                "2018-Q4",
            ],
            "series": [
                "pop_one",
                "pop_two",
                "pop_one",
                "pop_two",
                "pop_one",
                "pop_two",
                "pop_one",
                "pop_two",
            ],
        }
    )

    series = [
        {"column": "pop_one", "name": "pop_one", "color": "#469990", "dash_style": "solid", "line_width": 2.25},
        {"column": "pop_two", "name": "pop_two", "color": "#4363D8", "dash_style": "dash", "line_width": 1.5},
    ]

    bar_chart = ChartSpec(
        chart_type="bar",
        data=mock_data,
        x="category",
        y="metric_1_values",
        data_format="long",
        series_field="series",
        series=series,
    )

    line_chart = ChartSpec(
        chart_type="line",
        data=mock_data,
        x="category",
        y="metric_1_values",
        data_format="long",
        series_field="series",
        series=series,
    )

    color_legend = [
        {"label": "Population One", "color": "#469990"},
        {"label": "Population Two", "color": "#4363D8"},
    ]

    def _build_content(n):
        return {f"chart_{i}": ChartBlock(chart=bar_chart if i % 2 == 1 else line_chart) for i in range(1, n + 1)}

    deck = Deck()
    deck.add_slide(deck_title="Report Title", deck_author="Report Author")

    # Sixteen-chart layout from python-pptx-helper is intentionally omitted; deckbridge supports up to 10.
    for title, count, explicit_layout in [
        ("One Chart Layout", 1, None),
        ("Two Chart Layout", 2, None),
        ("Three Chart Layout", 3, None),
        ("Four Chart Layout", 4, None),
        ("Four Chart Stacked Layout (2x2)", 4, "four_chart_stacked"),
        ("Five Chart Layout", 5, None),
        ("Six Chart Layout", 6, None),
        ("Eight Chart Layout", 8, None),
        ("Ten Chart Layout", 10, None),
    ]:
        deck.add_slide(
            layout=explicit_layout,
            slide_title=title,
            content=_build_content(count),
            color_legend=color_legend,
            notes="Notes:",
        )

    deck.render(PPTXBackend("example.pptx"))

    session = create_gslides_session("Example Plots")
    deck.render(GSlidesBackend(**session))


if __name__ == "__main__":
    main()
