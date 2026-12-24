"""Unit tests for core deck models, layouts, specs, and utilities."""

from unittest.mock import MagicMock

import pandas as pd
import pytest

from deckbridge.deck.blocks import ChartBlock
from deckbridge.deck.deck import Deck, DeckConfig
from deckbridge.deck.specs import ChartSpec, LayoutSpec
from deckbridge.layouts.registry import LAYOUTS
from deckbridge.themes.default import THEME
from deckbridge.utils import deep_merge


def test_deep_merge_recursive_without_mutating_inputs():
    """deep_merge merges nested dicts and returns a new dict."""
    base = {"a": 1, "nested": {"x": 10, "y": 20}}
    override = {"b": 2, "nested": {"y": 99, "z": 30}}

    merged = deep_merge(base, override)

    assert merged == {"a": 1, "b": 2, "nested": {"x": 10, "y": 99, "z": 30}}
    assert base["nested"]["y"] == 20


def test_chart_spec_wide_formats(sample_wide_df):
    """ChartSpec normalizes y string, y list, and explicit series in wide format."""
    single = ChartSpec("bar", sample_wide_df, "quarter", y="revenue")
    assert single.series == [{"column": "revenue", "name": "revenue"}]

    multi = ChartSpec("line", sample_wide_df, "quarter", y=["revenue", "cost"])
    assert multi.series == [
        {"column": "revenue", "name": "revenue"},
        {"column": "cost", "name": "cost"},
    ]

    explicit = [{"column": "revenue", "name": "Rev", "color": "#112233"}]
    custom = ChartSpec("line", sample_wide_df, "quarter", series=explicit)
    assert custom.series == explicit


def test_chart_spec_wide_requires_y_or_series(sample_wide_df):
    """ChartSpec raises ValueError when neither y nor series is provided."""
    with pytest.raises(ValueError, match="Either y or series"):
        ChartSpec("line", sample_wide_df, "quarter")


def test_chart_spec_long_pivots_preserves_order_and_marks_missing(sample_long_df):
    """Long-format ChartSpec pivots data, preserves x order, and preserves missing values."""
    spec = ChartSpec(
        "line",
        sample_long_df,
        "quarter",
        y="value",
        data_format="long",
        series_field="metric",
    )

    assert list(spec.data["quarter"]) == ["Q2", "Q1"]
    assert spec.series == [{"column": "A", "name": "A"}, {"column": "B", "name": "B"}]
    assert pd.isna(spec.data.loc[spec.data["quarter"] == "Q2", "B"].iloc[0])


def test_chart_spec_long_explicit_series(sample_long_df):
    """Long-format ChartSpec respects explicitly passed series."""
    explicit = [{"column": "A", "name": "Series A"}]
    spec = ChartSpec(
        "line",
        sample_long_df,
        "quarter",
        y="value",
        data_format="long",
        series_field="metric",
        series=explicit,
    )
    assert spec.series == explicit


def test_chart_spec_long_validation(sample_long_df):
    """Long-format ChartSpec validates required y and series_field arguments."""
    with pytest.raises(ValueError, match="y must be specified"):
        ChartSpec("line", sample_long_df, "quarter", data_format="long", series_field="metric")

    with pytest.raises(ValueError, match="series_field must be specified"):
        ChartSpec("line", sample_long_df, "quarter", y="value", data_format="long")


def test_chart_block_defaults(sample_chart_spec):
    """ChartBlock provides empty string titles and None overrides by default."""
    block = ChartBlock(chart=sample_chart_spec)
    assert block.chart_title == ""
    assert block.chart_subtitle == ""
    assert block.value_axis_title == ""
    assert block.category_axis_title == ""
    assert block.style_overrides is None


def test_deck_config_defaults_and_custom():
    """DeckConfig defaults to THEME and LAYOUTS and accepts overrides."""
    default_cfg = DeckConfig()
    assert default_cfg.theme is THEME
    assert default_cfg.layouts is LAYOUTS

    custom_layout = {"custom": LayoutSpec(name="custom", slots={})}
    custom_cfg = DeckConfig(theme={"slots": {}}, layouts=custom_layout, pptx_template="t.pptx", gslides_template="g")
    assert custom_cfg.theme == {"slots": {}}
    assert custom_cfg.layouts is custom_layout
    assert custom_cfg.pptx_template == "t.pptx"
    assert custom_cfg.gslides_template == "g"


@pytest.mark.parametrize(
    "content,expected",
    [
        (None, "title_slide"),
        ({}, "title_slide"),
        ({"chart_1": "b1"}, "one_chart"),
        ({"chart_1": "b1", "chart_2": "b2"}, "two_chart"),
        ({"chart_1": "b1", "chart_2": "b2", "chart_3": "b3"}, "three_chart"),
    ],
)
def test_deck_infer_layout(content, expected):
    """Deck infers default layouts from chart slot keys."""
    deck = Deck()
    deck.add_slide(content=content)
    assert deck.slides[0]["layout"] == expected


def test_deck_infer_layout_unsupported_count():
    """Deck raises ValueError for unsupported chart counts."""
    deck = Deck()
    with pytest.raises(ValueError, match="No default layout for 4 charts"):
        deck.add_slide(content={"chart_1": 1, "chart_2": 2, "chart_3": 3, "chart_4": 4})


def test_deck_add_slide_and_render():
    """Deck stores explicit slide fields and delegates render() to backend."""
    deck = Deck()
    deck.add_slide(layout="one_chart", slide_title="Hello", content={"chart_1": "c"}, notes="note")
    assert deck.slides[0]["slide_title"] == "Hello"
    assert deck.slides[0]["notes"] == "note"
    assert deck.slides[0]["color_legend"] == []
    assert deck.slides[0]["sync_value_axis"] == ()

    backend = MagicMock()
    deck.render(backend)
    backend.render.assert_called_once_with(deck)


def test_layouts_registry_contains_core_layouts():
    """LAYOUTS registry includes the expected built-in layouts."""
    assert {"title_slide", "one_chart", "two_chart", "three_chart"}.issubset(LAYOUTS.keys())
    assert "chart_1" in LAYOUTS["one_chart"].slots
