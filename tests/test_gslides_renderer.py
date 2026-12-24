"""Unit tests for the Google Slides renderer, Sheets chart builder, writer, embedder, and utilities."""

from unittest.mock import MagicMock

import pytest

from deckbridge.deck.blocks import ChartBlock
from deckbridge.deck.deck import Deck
from deckbridge.deck.specs import ChartSpec
from deckbridge.layouts.registry import LAYOUTS
from deckbridge.renderers.common.context import RenderContext
from deckbridge.renderers.gslides.chart_builder import SheetsChartBuilder
from deckbridge.renderers.gslides.chart_compiler import GSlidesChartCompiler
from deckbridge.renderers.gslides.chart_embedder import SlidesChartEmbedder
from deckbridge.renderers.gslides.renderer import GSlidesRenderer
from deckbridge.renderers.gslides.sheets_writer import SheetsDataWriter
from deckbridge.renderers.gslides.utils import hex_to_slides_rgb, inches_to_emu, inches_to_pixels, text_to_number


def test_gslides_unit_helpers():
    """Unit conversion, color conversion, and hashing helpers return expected values."""
    assert inches_to_emu(1) == 914400
    assert inches_to_pixels(1) == 96
    assert hex_to_slides_rgb("#FF0000") == {"red": 1.0, "green": 0.0, "blue": 0.0}
    assert hex_to_slides_rgb("00FF00") == {"red": 0.0, "green": 1.0, "blue": 0.0}
    with pytest.raises(ValueError, match="6 characters"):
        hex_to_slides_rgb("#FFF")

    h1 = text_to_number("chart_1")
    assert h1 == text_to_number("chart_1")
    assert 0 <= h1 <= 0x7FFFFFFF


def test_sheets_data_writer_with_and_without_tick_format(sample_wide_df, sample_theme):
    """SheetsDataWriter emits addSheet, values, and optional repeatCell formatting requests."""
    ctx = RenderContext(backend="gslides", layout_spec=LAYOUTS["one_chart"], theme=sample_theme)
    spec = ChartSpec("line", sample_wide_df, "quarter", y=["revenue"], value_axis_tick_format="#0.0%")
    block = ChartBlock(chart=spec)

    writer = SheetsDataWriter(MagicMock(), "ss-1")
    name, sheet_id = writer.write_dataframe(ctx, block, "sheet_a")

    assert name == "sheet_a"
    assert sheet_id == text_to_number("sheet_a")
    assert ctx.create_sheet_requests[0]["addSheet"]["properties"]["title"] == "sheet_a"
    assert ctx.create_values_requests[0]["values"][0] == ["quarter", "revenue"]
    assert ctx.format_values_requests[0]["repeatCell"]["cell"]["userEnteredFormat"]["numberFormat"]["pattern"] == "#0.0%"

    ctx_no_fmt = RenderContext(backend="gslides", layout_spec=LAYOUTS["one_chart"], theme=sample_theme)
    block_no_fmt = ChartBlock(chart=ChartSpec("line", sample_wide_df, "quarter", y=["revenue"]))
    writer.write_dataframe(ctx_no_fmt, block_no_fmt, "sheet_b")
    assert ctx_no_fmt.format_values_requests == []


def test_sheets_chart_builder_create_and_style(sample_wide_df, sample_theme):
    """SheetsChartBuilder builds stacked/unstacked specs and applies theme styling."""
    builder = SheetsChartBuilder(MagicMock(), "ss-1")
    stacked_spec = ChartSpec("bar_stacked", sample_wide_df, "quarter", y=["revenue", "cost"])
    stacked_block = ChartBlock(chart=stacked_spec, value_axis_title="Val", category_axis_title="Q")

    add_reqs = builder.create_chart(123, 456, stacked_spec, stacked_block, LAYOUTS["one_chart"].slots["chart_1"])
    basic_chart = add_reqs[0]["addChart"]["chart"]["spec"]["basicChart"]
    assert basic_chart["chartType"] == "BAR"
    assert basic_chart["stackedType"] == "STACKED"
    assert basic_chart["series"][0]["targetAxis"] == "BOTTOM_AXIS"

    line_spec = ChartSpec(
        "line",
        sample_wide_df,
        "quarter",
        series=[{"column": "revenue", "name": "Revenue", "line_width": 2.25}],
        value_axis_range=(0, 50),
        show_data_labels=True,
    )
    line_block = ChartBlock(chart=line_spec, chart_title="Line", chart_subtitle="Sub")
    chart_theme = sample_theme["chart"]["default"]
    chart_theme["chart_title"]["has_title"] = True
    chart_theme["chart_subtitle"]["has_title"] = True
    chart_theme["legend"]["visible"] = False

    upd_reqs = builder.apply_chart_style(456, 123, line_block, chart_theme, value_axis_override=(0, 100))
    api_spec = upd_reqs[0]["updateChartSpec"]["spec"]
    assert api_spec["title"] == "Line"
    assert api_spec["subtitle"] == "Sub"
    assert api_spec["basicChart"]["legendPosition"] == "NO_LEGEND"
    assert api_spec["basicChart"]["axis"][0]["viewWindowOptions"] == {"viewWindowMin": 0, "viewWindowMax": 100}
    assert "dataLabel" in api_spec["basicChart"]["series"][0]
    line_style = api_spec["basicChart"]["series"][0]["lineStyle"]
    assert isinstance(line_style["width"], int)
    assert line_style["width"] == 2


def test_slides_chart_embedder():
    """SlidesChartEmbedder creates a LINKED createSheetsChart request in EMU."""
    embedder = SlidesChartEmbedder(MagicMock())
    reqs = embedder.embed_chart("ss-1", 42, "slide_0", {"x": 1, "y": 2, "w": 5, "h": 3})
    req = reqs[0]["createSheetsChart"]
    assert req["spreadsheetId"] == "ss-1"
    assert req["chartId"] == 42
    assert req["linkingMode"] == "LINKED"
    assert req["elementProperties"]["size"]["width"]["magnitude"] == inches_to_emu(5)


def test_gslides_chart_compiler(sample_chart_block, sample_theme):
    """GSlidesChartCompiler queues sheet, value, chart, and embed requests on context."""
    ctx = RenderContext(backend="gslides", layout_spec=LAYOUTS["one_chart"], theme=sample_theme, page_id="slide_0")
    compiler = GSlidesChartCompiler(MagicMock(), MagicMock(), "ss-1")
    compiler.compile(ctx, LAYOUTS["one_chart"].slots["chart_1"], sample_chart_block, "chart_1")

    assert len(ctx.create_sheet_requests) == 1
    assert len(ctx.create_values_requests) == 1
    assert len(ctx.create_chart_requests) == 2
    assert len(ctx.embed_chart_requests) == 1


def test_gslides_renderer_dry_run_and_execute(sample_chart_block):
    """GSlidesRenderer accumulates requests and executes them in order when execute_requests=True."""
    deck = Deck()
    deck.add_slide(
        slide_title="Overview",
        content={"chart_1": sample_chart_block},
        color_legend=[{"name": "Rev", "color": "#4E79A7"}],
        dash_legend=[{"name": "Plan", "color": "#000000", "dash_style": "dash"}],
    )

    slides_svc = MagicMock()
    sheets_svc = MagicMock()

    dry = GSlidesRenderer(slides_svc, sheets_svc, "ss-1", "pres-1", execute_requests=False)
    dry.theme = deck.config.theme
    dry.layouts = deck.config.layouts
    dry.render(deck)
    assert len(dry.create_slide_requests) == 1
    assert len(dry.create_chart_requests) == 2
    sheets_svc.spreadsheets().batchUpdate.assert_not_called()
    slides_svc.presentations().batchUpdate.assert_not_called()

    live = GSlidesRenderer(slides_svc, sheets_svc, "ss-1", "pres-1", execute_requests=True)
    live.theme = deck.config.theme
    live.layouts = deck.config.layouts
    live.render(deck)
    # sheets: create_sheet + create_chart (no tick format)
    assert sheets_svc.spreadsheets().batchUpdate.call_count == 2
    assert sheets_svc.spreadsheets().values().batchUpdate.call_count == 1
    # slides: create_slide + embed_chart + create_text + create_legend
    assert slides_svc.presentations().batchUpdate.call_count == 4
