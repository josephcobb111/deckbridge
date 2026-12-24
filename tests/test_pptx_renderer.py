"""Unit tests for the PPTX renderer, chart builder, compiler, and utilities."""

import math
from pathlib import Path

import pytest
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.dml import MSO_FILL

from deckbridge.deck.blocks import ChartBlock
from deckbridge.deck.deck import Deck
from deckbridge.deck.specs import ChartSpec
from deckbridge.layouts.registry import LAYOUTS
from deckbridge.renderers.common.context import RenderContext
from deckbridge.renderers.pptx.chart_builder import PPTXChartBuilder
from deckbridge.renderers.pptx.chart_compiler import PPTXChartCompiler
from deckbridge.renderers.pptx.renderer import PPTXRenderer, get_default_template_path
from deckbridge.renderers.pptx.utils import _validate_xy_numeric, hex_to_rgb255


def test_hex_to_rgb255():
    """hex_to_rgb255 parses hex strings with or without leading '#'."""
    assert hex_to_rgb255("#ff00aa") == RGBColor(255, 0, 170)
    assert hex_to_rgb255("112233") == RGBColor(17, 34, 51)


def test_validate_xy_numeric():
    """_validate_xy_numeric accepts real numbers and rejects non-numeric, bool, and NaN."""
    _validate_xy_numeric([1, 2.5], [3.0, 4], "x", "y")

    with pytest.raises(ValueError, match="numeric X values"):
        _validate_xy_numeric(["bad"], [1.0], "x", "y")

    with pytest.raises(ValueError, match="numeric X values"):
        _validate_xy_numeric([True], [1.0], "x", "y")

    with pytest.raises(ValueError, match="numeric Y values"):
        _validate_xy_numeric([1.0], [math.nan], "x", "y")


@pytest.mark.parametrize(
    "chart_type,expected_xl",
    [
        ("line", XL_CHART_TYPE.LINE),
        ("bar", XL_CHART_TYPE.COLUMN_CLUSTERED),
        ("area_stacked", XL_CHART_TYPE.AREA_STACKED),
        ("area_stacked_100", XL_CHART_TYPE.AREA_STACKED_100),
        ("bar_stacked", XL_CHART_TYPE.BAR_STACKED),
        ("column_stacked", XL_CHART_TYPE.COLUMN_STACKED),
        ("scatter", XL_CHART_TYPE.XY_SCATTER_SMOOTH),
    ],
)
def test_pptx_chart_builder_supports_all_chart_types(sample_wide_df, sample_scatter_df, chart_type, expected_xl):
    """PPTXChartBuilder builds chart type and data for all 7 supported chart types."""
    builder = PPTXChartBuilder()
    if chart_type == "scatter":
        spec = ChartSpec(chart_type, sample_scatter_df, "x_val", y="y_val")
    else:
        spec = ChartSpec(chart_type, sample_wide_df, "quarter", y=["revenue", "cost"])

    xl_type, data = builder.build_chart_data(spec)
    assert xl_type == expected_xl
    assert data is not None


def test_pptx_chart_builder_rejects_unsupported_type(sample_wide_df):
    """PPTXChartBuilder raises ValueError for unsupported chart types."""
    builder = PPTXChartBuilder()
    spec = ChartSpec("pie", sample_wide_df, "quarter", y="revenue")
    with pytest.raises(ValueError, match="Unsupported chart type"):
        builder.build_chart_data(spec)


def test_pptx_chart_builder_applies_axis_major_unit_and_styles(sample_wide_df, sample_theme):
    """PPTXChartBuilder applies titles, legend, data labels, axis range, and major_unit."""
    spec = ChartSpec(
        "bar",
        sample_wide_df,
        "quarter",
        y="revenue",
        value_axis_range=(0, 40),
        value_axis_tick_format="#0.0",
        show_data_labels=True,
    )
    block = ChartBlock(
        chart=spec,
        chart_title="Rev",
        chart_subtitle="Q1-Q3",
        value_axis_title="USD",
        category_axis_title="Quarter",
        style_overrides={
            "chart_title": {"has_title": True},
            "chart_subtitle": {"has_title": True},
            "legend": {"visible": True, "position": "BOTTOM", "font_size": 12},
        },
    )

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    ctx = RenderContext(backend="pptx", layout_spec=LAYOUTS["one_chart"], theme=sample_theme, slide_obj=slide)

    compiler = PPTXChartCompiler()
    compiler.compile(ctx, LAYOUTS["one_chart"].slots["chart_1"], block, "chart_1", value_axis_override=(0, 100))

    shape = slide.shapes[0]
    assert shape.name == "chart_1"
    chart = shape.chart
    assert chart.plots[0].vary_by_categories is False
    assert chart.value_axis.has_major_gridlines is False
    assert chart.value_axis.minimum_scale == 0
    assert chart.value_axis.maximum_scale == 100
    assert chart.value_axis.major_unit == 25
    assert chart.value_axis.tick_labels.number_format == "#0.0"
    assert chart.has_title is True


def test_pptx_chart_builder_scatter_and_hidden_legend(sample_scatter_df, sample_theme):
    """Scatter charts hide connecting lines and color markers; hidden legend disables chart.has_legend."""
    spec = ChartSpec("scatter", sample_scatter_df, "x_val", y="y_val")
    block = ChartBlock(chart=spec, style_overrides={"legend": {"visible": False}})

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    ctx = RenderContext(backend="pptx", layout_spec=LAYOUTS["one_chart"], theme=sample_theme, slide_obj=slide)
    PPTXChartCompiler().compile(ctx, LAYOUTS["one_chart"].slots["chart_1"], block, "chart_1")

    chart = slide.shapes[0].chart
    assert chart.has_legend is False
    assert chart.series[0].format.line.fill.type == MSO_FILL.BACKGROUND


def test_pptx_renderer_end_to_end_and_default_template(tmp_path, sample_chart_block):
    """PPTXRenderer writes a valid .pptx file using the bundled default template."""
    template_path = get_default_template_path()
    assert Path(template_path).is_file()

    deck = Deck()
    deck.add_slide(deck_title="Q4 Report", deck_author="Analytics")
    deck.add_slide(
        slide_title="Revenue",
        content={"chart_1": sample_chart_block},
        color_legend=[{"name": "revenue", "color": "#4E79A7"}],
        dash_legend=[{"name": "cost", "color": "#F28E2B", "dash_style": "dash"}],
        notes="Source: internal",
    )

    out_path = tmp_path / "report.pptx"
    renderer = PPTXRenderer()
    renderer.theme = deck.config.theme
    renderer.layouts = deck.config.layouts
    renderer.render(deck, out_path)

    reopened = Presentation(out_path)
    assert len(reopened.slides) == 2
