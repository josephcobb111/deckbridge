"""Unit tests for core deck models, layouts, specs, and utilities."""

from unittest.mock import MagicMock

import pandas as pd
import pytest

from deckbridge.deck.blocks import ChartBlock
from deckbridge.deck.deck import Deck, DeckConfig
from deckbridge.deck.specs import ChartSpec, LayoutSpec
from deckbridge.layouts.registry import LAYOUTS, _build_grid_layout
from deckbridge.renderers.pptx.renderer import PPTXRenderer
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
        ({f"chart_{i}": i for i in range(1, 3)}, "two_chart"),
        ({f"chart_{i}": i for i in range(1, 4)}, "three_chart"),
        ({f"chart_{i}": i for i in range(1, 5)}, "four_chart"),
        ({f"chart_{i}": i for i in range(1, 6)}, "five_chart"),
        ({f"chart_{i}": i for i in range(1, 7)}, "six_chart"),
        ({f"chart_{i}": i for i in range(1, 9)}, "eight_chart"),
        ({f"chart_{i}": i for i in range(1, 11)}, "ten_chart"),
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
    with pytest.raises(ValueError, match="No default layout for 7 charts"):
        deck.add_slide(content={f"chart_{i}": i for i in range(1, 8)})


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
    """LAYOUTS registry includes title slides and all chart layouts up to 10."""
    expected = {
        "title_slide",
        "section_title_slide",
        "one_chart",
        "two_chart",
        "two_chart_stacked",
        "three_chart",
        "three_chart_stacked",
        "four_chart",
        "four_chart_stacked",
        "five_chart",
        "six_chart",
        "eight_chart",
        "ten_chart",
    }
    assert expected.issubset(LAYOUTS.keys())
    assert "chart_1" in LAYOUTS["one_chart"].slots


@pytest.mark.parametrize(
    "layout_name,expected_charts",
    [
        ("one_chart", 1),
        ("two_chart", 2),
        ("two_chart_stacked", 2),
        ("three_chart", 3),
        ("three_chart_stacked", 3),
        ("four_chart", 4),
        ("four_chart_stacked", 4),
        ("five_chart", 5),
        ("six_chart", 6),
        ("eight_chart", 8),
        ("ten_chart", 10),
    ],
)
def test_chart_grid_layouts_non_overlapping_and_in_bounds(layout_name, expected_charts):
    """Every chart and chart-title slot stays within content bounds without overlapping."""
    slots = LAYOUTS[layout_name].slots
    chart_keys = [f"chart_{i}" for i in range(1, expected_charts + 1)]
    assert all(k in slots and f"{k}_title" in slots for k in chart_keys)

    rects = [(k, slots[k]["x"], slots[k]["y"], slots[k]["x"] + slots[k]["w"], slots[k]["y"] + slots[k]["h"]) for k in chart_keys]
    for k, x1, y1, x2, y2 in rects:
        assert x1 >= 0.5
        assert x2 <= 13.01
        assert y1 >= 1.0
        assert y2 <= 6.86
        title = slots[f"{k}_title"]
        assert title["y"] + title["h"] <= y1 + 1e-6

    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            _, ax1, ay1, ax2, ay2 = rects[i]
            _, bx1, by1, bx2, by2 = rects[j]
            overlaps = ax1 < bx2 - 1e-6 and bx1 < ax2 - 1e-6 and ay1 < by2 - 1e-6 and by1 < ay2 - 1e-6
            assert not overlaps, f"{layout_name} charts {i + 1} and {j + 1} overlap"


def test_build_grid_layout_rejects_unsupported_row_count():
    """_build_grid_layout raises ValueError for unsupported row counts."""
    with pytest.raises(ValueError, match="Unsupported row count"):
        _build_grid_layout("bad", rows=4, cols=1)


def test_section_title_and_ten_chart_render_pptx(tmp_path, sample_chart_block):
    """New section_title_slide and ten_chart layouts render cleanly to PPTX."""
    deck = Deck()
    deck.add_slide(layout="section_title_slide", slide_title="Section 1", section_body="Overview text")
    deck.add_slide(content={f"chart_{i}": sample_chart_block for i in range(1, 11)}, slide_title="10-Up")

    assert deck.slides[0]["section_body"] == "Overview text"
    out_path = tmp_path / "extra_layouts.pptx"
    renderer = PPTXRenderer()
    renderer.theme = deck.config.theme
    renderer.layouts = deck.config.layouts
    renderer.render(deck, out_path)
    assert out_path.is_file()
