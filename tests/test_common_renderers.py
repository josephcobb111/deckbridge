"""Unit tests for common renderer modules."""

from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
from pptx import Presentation

from deckbridge.deck.blocks import ChartBlock
from deckbridge.deck.specs import ChartSpec, LayoutSpec
from deckbridge.layouts.registry import LAYOUTS
from deckbridge.renderers.common.axis_resolver import resolve_shared_axis_ranges
from deckbridge.renderers.common.context import RenderContext
from deckbridge.renderers.common.legend_renderer import (
    LEGEND_STYLE,
    _compute_legend_layout,
    _estimate_text_width,
    _resolve_legend_config,
    render_color_legend,
    render_dash_legend,
)
from deckbridge.renderers.common.slot_renderer import render_slots
from deckbridge.renderers.common.style_resolver import (
    resolve_chart_theme,
    resolve_series_color,
    resolve_series_dash,
    resolve_series_width,
    resolve_text_style,
)
from deckbridge.renderers.common.text_renderer import render_text_slot, resolve_text_content


def test_render_context_request_queues(sample_theme):
    """RenderContext ignores falsy inputs, appends single requests, and extends lists."""
    ctx = RenderContext(backend="gslides", layout_spec=LAYOUTS["one_chart"], theme=sample_theme)
    methods_and_attrs = [
        ("add_create_sheet_requests", "create_sheet_requests"),
        ("add_create_values_requests", "create_values_requests"),
        ("add_format_values_requests", "format_values_requests"),
        ("add_create_chart_requests", "create_chart_requests"),
        ("add_embed_chart_requests", "embed_chart_requests"),
        ("add_create_text_requests", "create_text_requests"),
        ("add_create_legend_requests", "create_legend_requests"),
    ]
    for method_name, attr_name in methods_and_attrs:
        adder = getattr(ctx, method_name)
        adder(None)
        adder([])
        adder({"req": 1})
        adder([{"req": 2}, {"req": 3}])
        assert getattr(ctx, attr_name) == [{"req": 1}, {"req": 2}, {"req": 3}]


def test_resolve_shared_axis_ranges_modes(sample_chart_block):
    """resolve_shared_axis_ranges handles falsy, tuple, True, dict, and empty chart cases."""
    assert resolve_shared_axis_ranges({"sync_value_axis": None, "content": {}}) is None
    assert resolve_shared_axis_ranges({"sync_value_axis": (0, 50), "content": {}}) == (0, 50)
    assert resolve_shared_axis_ranges({"sync_value_axis": True, "content": {"note": "text"}}) is None

    slide_auto = {"sync_value_axis": True, "content": {"chart_1": sample_chart_block, "note": "ignored"}}
    # values are [10, 20, 30, 5, 12, 18] -> min=5, max=30, pad=1.25 -> (3.75, 31.25) -> rounded to 10 -> (0, 40)
    assert resolve_shared_axis_ranges(slide_auto) == (0, 40)

    slide_custom = {"sync_value_axis": {"round_to": 5}, "content": {"chart_1": sample_chart_block}}
    assert resolve_shared_axis_ranges(slide_custom) == (0, 35)


def test_resolve_shared_axis_ranges_empty_series():
    """resolve_shared_axis_ranges returns None when chart has no numeric values."""
    empty_df = pd.DataFrame({"quarter": [], "revenue": []})
    block = ChartBlock(chart=ChartSpec("bar", empty_df, "quarter", y="revenue"))
    assert resolve_shared_axis_ranges({"sync_value_axis": True, "content": {"chart_1": block}}) is None


def test_style_resolver_layers_and_fallbacks(sample_theme):
    """Style resolvers apply precedence order and fall back safely when keys are omitted."""
    sample_theme["chart"]["layouts"]["one_chart"] = {"legend": {"visible": False}}
    resolved = resolve_chart_theme(sample_theme, "one_chart", {"legend": {"font_size": 10}})
    assert resolved["legend"]["visible"] is False
    assert resolved["legend"]["font_size"] == 10

    text_style = resolve_text_style("chart_1_title", {"style_key": "chart_title", "font_size": 22}, sample_theme, "one_chart", None)
    assert text_style["font_size"] == 22
    assert text_style["bold"] is True

    with patch.dict("deckbridge.renderers.common.style_resolver.DEFAULT_TEXT_STYLE", {}, clear=True):
        with pytest.raises(ValueError, match="Missing required style key"):
            resolve_text_style("bad", {}, {"text": {"font_size": 12}}, "one_chart", None)

    assert resolve_series_color({"color": "#111111"}, 0, resolved) == "#111111"
    assert resolve_series_color({}, 5, resolved) == resolved["series_colors"][0]
    assert resolve_series_color({}, 0, {}) == "#4E79A7"

    assert resolve_series_dash({"dash_style": "dot"}, resolved) == "dot"
    assert resolve_series_dash({}, resolved) == "dash"
    assert resolve_series_dash({}, {}) == "solid"

    assert resolve_series_width({"line_width": 4}, resolved) == 4
    assert resolve_series_width({}, resolved) == 2
    assert resolve_series_width({}, {}) == 2.25


def test_resolve_text_content_variants(sample_chart_block):
    """resolve_text_content handles chart titles, subtitles, missing blocks, and plain slots."""
    slot = {"type": "text", "content_type": "chart_title", "source": "chart_1"}
    lines, overrides = resolve_text_content({"content": {"chart_1": sample_chart_block}}, "chart_1_title", slot)
    assert lines == [
        {"text": "Quarterly Performance\n", "style_key": "chart_title"},
        {"text": "USD Millions", "style_key": "chart_subtitle"},
    ]
    assert overrides is None

    assert resolve_text_content({"content": {}}, "chart_1_title", slot) == (None, None)

    empty_block = ChartBlock(chart=sample_chart_block.chart)
    assert resolve_text_content({"content": {"chart_1": empty_block}}, "chart_1_title", slot) == (None, None)

    assert resolve_text_content({"slide_title": "Main"}, "slide_title", {"type": "text"}) == ("Main", None)


def test_render_text_slot_pptx_gslides_and_errors(sample_theme):
    """render_text_slot handles falsy text, PPTX shapes, GSlides requests, and unknown backends."""
    slot = {"x": 0.5, "y": 1.0, "w": 4.0, "h": 0.5}
    ctx_bad = RenderContext(backend="pdf", layout_spec=LAYOUTS["one_chart"], theme=sample_theme)
    render_text_slot(ctx_bad, slot, "", "slide_title", None)
    with pytest.raises(ValueError, match="Unsupported backend"):
        render_text_slot(ctx_bad, slot, "Hi", "slide_title", None)

    slide_obj = Presentation().slides.add_slide(Presentation().slide_layouts[6])
    ctx_pptx = RenderContext(backend="pptx", layout_spec=LAYOUTS["one_chart"], theme=sample_theme, slide_obj=slide_obj)
    render_text_slot(ctx_pptx, slot, "Hello World", "slide_title", None)
    assert len(slide_obj.shapes) == 1
    assert slide_obj.shapes[0].text == "Hello World"

    ctx_gs = RenderContext(backend="gslides", layout_spec=LAYOUTS["one_chart"], theme=sample_theme, page_id="slide_0")
    lines = [{"text": "Title\n", "style_key": "chart_title"}, {"text": "Sub", "style_key": "chart_subtitle"}]
    render_text_slot(ctx_gs, slot, lines, "chart_1_title", None)
    # createShape + insertText + 2 updateTextStyle + updateParagraphStyle + updateShapeProperties
    assert len(ctx_gs.create_text_requests) == 6
    assert ctx_gs.create_text_requests[1]["insertText"]["text"] == "Title\nSub"


def test_render_legends_pptx_and_gslides(sample_theme):
    """Color and dash legends emit shapes/connectors for PPTX and request batches for GSlides."""
    color_slot = {"x": 1.0, "y": 6.5, "w": 2.0, "h": 1.0}
    dash_slot = {"x": 10.0, "y": 1.0, "w": 2.0, "h": 0.8}
    slide_data = {
        "color_legend": [
            {"name": "Rev", "color": "#FF0000"},
            {"column": "cost", "color": "#00FF00"},
            {"label": "Net", "color": "#0000FF"},
        ],
        "dash_legend": [
            {"name": "Actual", "color": "#000000", "dash_style": "solid", "width": 2},
            {"name": "Forecast", "color": "#333333", "dash_style": "dash", "width": 3},
        ],
    }

    # Empty legends are no-ops
    empty_ctx = RenderContext(backend="gslides", layout_spec=LAYOUTS["one_chart"], theme=sample_theme, page_id="p0")
    render_color_legend(empty_ctx, "color_legend", color_slot, {})
    render_dash_legend(empty_ctx, "dash_legend", dash_slot, {})
    assert empty_ctx.create_legend_requests == []
    assert empty_ctx.create_text_requests == []

    # PPTX: color (1 border + 3*(rect+text)) + dash (2*(line+text), no border) = 11 shapes
    slide_obj = Presentation().slides.add_slide(Presentation().slide_layouts[6])
    ctx_pptx = RenderContext(backend="pptx", layout_spec=LAYOUTS["one_chart"], theme=sample_theme, slide_obj=slide_obj)
    render_color_legend(ctx_pptx, "color_legend", color_slot, slide_data)
    render_dash_legend(ctx_pptx, "dash_legend", dash_slot, slide_data)
    assert len(slide_obj.shapes) == 11

    # GSlides: color (2 border reqs + 3*2) + dash (2*2, no border) = 12
    ctx_gs = RenderContext(backend="gslides", layout_spec=LAYOUTS["one_chart"], theme=sample_theme, page_id="p0")
    render_color_legend(ctx_gs, "color_legend", color_slot, slide_data)
    render_dash_legend(ctx_gs, "dash_legend", dash_slot, slide_data)
    assert len(ctx_gs.create_legend_requests) == 12
    assert ctx_gs.create_legend_requests[1]["updateShapeProperties"]["shapeProperties"]["shapeBackgroundFill"] == {
        "propertyState": "NOT_RENDERED"
    }
    assert len(ctx_gs.create_text_requests) > 0


def test_legend_text_width_estimation():
    """_estimate_text_width scales with character width class and font size."""
    assert _estimate_text_width("", 12) == 0.0
    narrow = _estimate_text_width("iiii", 12)
    wide = _estimate_text_width("WWWW", 12)
    assert wide > narrow > 0
    assert _estimate_text_width("Revenue", 24) == pytest.approx(2 * _estimate_text_width("Revenue", 12))


def test_legend_textbox_accounts_for_internal_margins(sample_theme):
    """Legend text boxes include extra width so default PPTX/GSlides L/R margins don't wrap labels."""
    slot = {"x": 6.5, "y": 6.8, "w": 6.5, "h": 0.6}
    slide_data = {"color_legend": [{"name": "Revenue", "color": "#C00000"}], "dash_legend": [{"name": "Cost", "color": "#000000"}]}
    ctx_gs = RenderContext(backend="gslides", layout_spec=LAYOUTS["one_chart"], theme=sample_theme, page_id="p0")
    render_color_legend(ctx_gs, "color_legend", slot, slide_data)
    render_dash_legend(ctx_gs, "dash_legend", slot, slide_data)

    create_shapes = [r["createShape"] for r in ctx_gs.create_text_requests if "createShape" in r]
    assert len(create_shapes) == 2
    rev_w_in = create_shapes[0]["elementProperties"]["size"]["width"]["magnitude"] / 914400
    cost_w_in = create_shapes[1]["elementProperties"]["size"]["width"]["magnitude"] / 914400
    assert rev_w_in >= _estimate_text_width("Revenue", 12) + 0.4
    assert cost_w_in >= _estimate_text_width("Cost", 12) + 0.4


def test_legend_autosize_alignment_and_adaptive_rows(caplog):
    """Legend layout auto-sizes, aligns to slot bounds, adapts row count, and warns on overflow."""
    items_short = [{"name": "A"}, {"name": "B"}, {"name": "C"}]
    items_long = [{"name": "North America Sales"}, {"name": "Europe Sales"}, {"name": "Asia Pacific Sales"}]

    cfg = {**LEGEND_STYLE}
    wide_slot = {"x": 6.5, "y": 6.8, "w": 6.5, "h": 0.6}
    narrow_slot = {"x": 6.5, "y": 6.8, "w": 2.4, "h": 0.8}

    short_layout = _compute_legend_layout(items_short, wide_slot, cfg, cfg["box_size"], cfg["swatch_text_gap"])
    long_layout = _compute_legend_layout(items_long, wide_slot, cfg, cfg["box_size"], cfg["swatch_text_gap"])
    assert short_layout["rows"] == 2
    assert short_layout["box_h"] <= wide_slot["h"]
    assert long_layout["box_w"] > short_layout["box_w"]
    # Right-justified to slot["x"] + slot["w"]
    assert short_layout["box_x"] + short_layout["box_w"] == pytest.approx(wide_slot["x"] + wide_slot["w"])

    # Narrow slot wraps adaptively to multiple rows
    wrapped = _compute_legend_layout(items_short, narrow_slot, cfg, cfg["box_size"], cfg["swatch_text_gap"])
    assert wrapped["rows"] >= 2
    left_layout = _compute_legend_layout(items_short, wide_slot, {**cfg, "align": "left"}, cfg["box_size"], cfg["swatch_text_gap"])
    center_layout = _compute_legend_layout(items_short, wide_slot, {**cfg, "align": "center"}, cfg["box_size"], cfg["swatch_text_gap"])
    assert left_layout["box_x"] == pytest.approx(wide_slot["x"])
    assert center_layout["box_x"] == pytest.approx(wide_slot["x"] + (wide_slot["w"] - center_layout["box_w"]) / 2)

    # Adaptive wrapping expands beyond 2 rows when items don't fit in 2 rows
    many_items = [{"name": f"Series {i} Long"} for i in range(6)]
    adaptive = _compute_legend_layout(many_items, {"x": 5.0, "y": 6.5, "w": 3.5, "h": 1.0}, cfg, cfg["box_size"], cfg["swatch_text_gap"])
    assert adaptive["rows"] > 2

    # Explicit max_rows overrides adaptive choice
    explicit = _compute_legend_layout(
        many_items, {"x": 5.0, "y": 6.5, "w": 4.5, "h": 1.0}, {**cfg, "max_rows": 3}, cfg["box_size"], cfg["swatch_text_gap"]
    )
    assert explicit["rows"] == 3

    # Overflow emits warnings
    with caplog.at_level("WARNING"):
        _compute_legend_layout(items_long, {"x": 0.0, "y": 0.0, "w": 0.5, "h": 0.1}, cfg, cfg["box_size"], cfg["swatch_text_gap"])
    assert "exceeds slot width" in caplog.text
    assert "exceeds slot height" in caplog.text


def test_legend_border_disabled_and_fill_color(sample_theme):
    """border=False omits border box; fill_color populates background on both backends."""
    sample_theme["slots"]["color_legend"]["border"] = False
    slot = {"x": 6.5, "y": 6.8, "w": 6.5, "h": 0.6}
    slide_data = {"color_legend": [{"name": "Rev", "color": "#FF0000"}]}

    slide_obj = Presentation().slides.add_slide(Presentation().slide_layouts[6])
    ctx_pptx = RenderContext(backend="pptx", layout_spec=LAYOUTS["one_chart"], theme=sample_theme, slide_obj=slide_obj)
    render_color_legend(ctx_pptx, "color_legend", slot, slide_data)
    assert len(slide_obj.shapes) == 2  # swatch + text only

    filled_slot = {**slot, "border": True, "fill_color": "#FFFFFF"}
    ctx_filled = RenderContext(backend="pptx", layout_spec=LAYOUTS["one_chart"], theme=sample_theme, slide_obj=slide_obj)
    render_color_legend(ctx_filled, "color_legend", filled_slot, slide_data)
    assert len(slide_obj.shapes) == 5  # + border + swatch + text

    ctx_gs = RenderContext(backend="gslides", layout_spec=LAYOUTS["one_chart"], theme=sample_theme, page_id="p0")
    render_color_legend(ctx_gs, "color_legend", filled_slot, slide_data)
    assert len(ctx_gs.create_legend_requests) == 4
    bg = ctx_gs.create_legend_requests[1]["updateShapeProperties"]["shapeProperties"]["shapeBackgroundFill"]
    assert "solidFill" in bg


def test_legend_config_precedence_and_dash_vertical(sample_theme):
    """_resolve_legend_config applies defaults -> theme -> slot precedence."""
    sample_theme["slots"]["color_legend"]["align"] = "left"
    ctx = RenderContext(backend="pptx", layout_spec=LAYOUTS["one_chart"], theme=sample_theme)
    cfg = _resolve_legend_config(ctx, "color_legend", {"style_key": "color_legend", "align": "center"})
    assert cfg["align"] == "center"

    dash_cfg = _resolve_legend_config(ctx, "dash_legend", {"style_key": "dash_legend"}, default_vertical=True, default_border=False)
    assert dash_cfg["border"] is False
    dash_layout = _compute_legend_layout(
        [{"name": "Actual"}, {"name": "Forecast"}],
        {"x": 11.0, "y": 1.0, "w": 2.0, "h": 0.8},
        dash_cfg,
        dash_cfg["line_w"],
        dash_cfg["line_text_gap"],
    )
    assert dash_layout["rows"] == 2
    assert dash_layout["cols"] == 1


def test_render_slots_dispatches_all_types_and_skips_missing_chart(sample_theme, sample_chart_block):
    """render_slots dispatches chart, text, and legend slots and skips empty chart blocks."""
    layout = LayoutSpec(
        name="one_chart",
        slots={
            "chart_1": {"type": "chart", "x": 0.5, "y": 1.6, "w": 12.0, "h": 5.0},
            "chart_2": {"type": "chart", "x": 0.5, "y": 1.6, "w": 12.0, "h": 5.0},
            "slide_title": {"type": "text", "x": 0.5, "y": 0.1, "w": 12.0, "h": 0.8},
            "color_legend": {"type": "color_legend", "x": 7.5, "y": 6.8, "w": 2.0, "h": 1.0},
            "dash_legend": {"type": "dash_legend", "x": 11.0, "y": 1.0, "w": 2.0, "h": 0.8},
        },
    )
    compiler = MagicMock()
    ctx = RenderContext(
        backend="gslides",
        layout_spec=layout,
        theme=sample_theme,
        page_id="slide_0",
        chart_compiler=compiler,
    )
    slide = {
        "slide_title": "Summary",
        "content": {"chart_1": sample_chart_block},
        "color_legend": [{"name": "A", "color": "#112233"}],
        "dash_legend": [{"name": "Plan", "color": "#000000", "dash_style": "dash"}],
        "sync_value_axis": (0, 100),
    }

    render_slots(ctx, slide)

    compiler.compile.assert_called_once_with(ctx, layout.slots["chart_1"], sample_chart_block, "chart_1", (0, 100))
    assert len(ctx.create_text_requests) > 0
    assert len(ctx.create_legend_requests) == 6  # color border (2) + 1 swatch (2) + 1 line (2, no border)
