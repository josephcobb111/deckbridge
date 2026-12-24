import logging
import math

from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE, MSO_CONNECTOR
from pptx.util import Inches, Pt

from deckbridge.renderers.common.text_renderer import render_text_slot
from deckbridge.renderers.gslides.utils import GSLIDES_LINE_DASH_MAP, hex_to_slides_rgb, inches_to_emu
from deckbridge.renderers.pptx.utils import PPTX_DASH_MAP, hex_to_rgb255

LOGGER = logging.getLogger(__name__)

LEGEND_STYLE = {
    # Layout
    "max_rows": None,  # None enables adaptive row count based on slot size
    "min_rows": 1,
    "row_h": 0.24,
    "col_gap": 0.22,
    "padding_x": 0.12,
    "padding_y": 0.08,
    "align": "right",
    # Border (transparent fill so text rendered before legend shapes stays visible in GSlides)
    "border": True,
    "border_color": "#000000",
    "border_width": 0.75,
    "fill_color": None,
    # Color legend
    "box_size": 0.14,
    "swatch_text_gap": 0.08,
    # Dash legend
    "line_w": 0.35,
    "line_text_gap": 0.10,
    # Label buffer & fallback font size
    "label_buffer": 0.22,
    "textbox_padding": 0.25,  # accounts for default ~0.1" L/R internal margins in PPTX/GSlides text boxes
    "font_size": 12,
}

_NARROW_CHARS = set("ilIj1.,;:'|!()[]")
_SLIGHTLY_NARROW_CHARS = set("ftr-")
_WIDE_LOWER_CHARS = set("mw")
_WIDE_UPPER_CHARS = set("MW")


# =========================================================
# Helpers
# =========================================================


def _get_label(item):
    """Return a display label for a legend item.

    The function prefers the ``name`` field, then ``column``, and finally the
    ``label`` field (defaulting to an empty string). This helper is used by both
    color and dash legends.

    Args:
        item (dict): Legend item dictionary possibly containing ``name``,
            ``column`` or ``label`` keys.

    Returns:
        str: The chosen label for the legend entry.
    """
    return item.get("name") or item.get("column") or item.get("label", "")


def _estimate_text_width(text, font_size):
    """Estimate rendered sans-serif text width in inches.

    Uses proportional character-width buckets so legend sizing works without
    requiring bundled font files or ``fontTools`` at runtime.

    Args:
        text (str): Label string to measure.
        font_size (float): Font size in points.

    Returns:
        float: Estimated width in inches (with a small safety multiplier).
    """
    if not text:
        return 0.0

    em_total = 0.0
    for ch in text:
        if ch in _NARROW_CHARS or ch == " ":
            em_total += 0.28
        elif ch in _SLIGHTLY_NARROW_CHARS:
            em_total += 0.36
        elif ch in _WIDE_LOWER_CHARS:
            em_total += 0.80
        elif ch in _WIDE_UPPER_CHARS:
            em_total += 0.88
        elif ch.isupper():
            em_total += 0.66
        else:
            em_total += 0.54

    return em_total * (float(font_size) / 72.0) * 1.05


def _resolve_legend_config(ctx, slot_key, slot, default_vertical=False, default_border=True):
    """Merge legend styling from defaults, theme slot, and explicit slot keys.

    Args:
        ctx: Rendering context providing ``theme``.
        slot_key (str): Slot identifier (used as fallback style key).
        slot (dict): Slot definition which may contain legend options.
        default_vertical (bool): When True and ``max_rows`` is unset, stack
            items in a single column by default (used for dash legends).
        default_border (bool): Default border visibility before theme/slot
            overrides (True for color legends, False for dash legends).

    Returns:
        dict: Resolved legend configuration dictionary.
    """
    style_key = slot.get("style_key", slot_key)
    theme_slot = ctx.theme.get("slots", {}).get(style_key, {})

    config = {**LEGEND_STYLE, "border": default_border}
    for key in LEGEND_STYLE:
        if key in theme_slot:
            config[key] = theme_slot[key]
        if key in slot:
            config[key] = slot[key]

    config["_default_vertical"] = default_vertical
    return config


def _grid_dimensions(item_widths, rows, config):
    """Compute per-column widths and total box dimensions for a row count."""
    num_items = len(item_widths)
    cols = math.ceil(num_items / rows)

    col_widths = []
    for col in range(cols):
        start = col * rows
        end = min(start + rows, num_items)
        col_widths.append(max(item_widths[start:end]))

    box_w = 2 * config["padding_x"] + sum(col_widths) + max(0, cols - 1) * config["col_gap"]
    box_h = 2 * config["padding_y"] + min(rows, num_items) * config["row_h"]
    return cols, col_widths, box_w, box_h


def _choose_row_count(item_widths, slot_w, slot_h, config):
    """Choose the row count for a legend inside ``(slot_w, slot_h)``.

    Explicit ``max_rows`` overrides adaptive selection. Otherwise, picks the
    fewest rows (respecting ``min_rows``) that fit within ``slot_w``, capped by
    the number of rows that fit within ``slot_h`` when height is provided.
    """
    num_items = len(item_widths)
    if num_items <= 1:
        return 1

    explicit_max = config.get("max_rows")
    if explicit_max is not None:
        return max(1, min(int(explicit_max), num_items))

    if config.get("_default_vertical"):
        return num_items

    min_rows = max(1, min(int(config.get("min_rows", 1)), num_items))

    if slot_h is not None:
        usable_h = slot_h - 2 * config["padding_y"]
        max_rows_by_height = max(1, int(usable_h // config["row_h"]))
        max_rows = max(min_rows, min(num_items, max_rows_by_height))
    else:
        max_rows = num_items

    if slot_w is None:
        return min_rows

    for rows in range(min_rows, max_rows + 1):
        _, _, box_w, _ = _grid_dimensions(item_widths, rows, config)
        if box_w <= slot_w:
            return rows

    return max_rows


def _compute_legend_layout(items, slot, config, marker_w, marker_gap):
    """Calculate auto-sized bounding box and item coordinates for a legend.

    Args:
        items (list[dict]): Legend items to lay out.
        slot (dict): Slot bounds containing ``x``, ``y``, and optional ``w``, ``h``.
        config (dict): Resolved legend configuration.
        marker_w (float): Width of the swatch square or dash line in inches.
        marker_gap (float): Gap between the marker and label text in inches.

    Returns:
        dict: Layout geometry containing ``box_x``, ``box_y``, ``box_w``,
        ``box_h``, ``rows``, ``cols``, ``col_widths``, and ``entries``.
    """
    labels = [_get_label(item) for item in items]
    font_size = config["font_size"]
    label_widths = [_estimate_text_width(label, font_size) for label in labels]
    item_widths = [marker_w + marker_gap + w + config["label_buffer"] for w in label_widths]

    slot_x = slot["x"]
    slot_y = slot["y"]
    slot_w = slot.get("w")
    slot_h = slot.get("h")

    rows = _choose_row_count(item_widths, slot_w, slot_h, config)
    cols, col_widths, box_w, box_h = _grid_dimensions(item_widths, rows, config)

    if slot_w is not None and box_w > slot_w:
        LOGGER.warning("Legend width (%.2f in) exceeds slot width (%.2f in).", box_w, slot_w)
    if slot_h is not None and box_h > slot_h:
        LOGGER.warning("Legend height (%.2f in) exceeds slot height (%.2f in).", box_h, slot_h)

    align = config.get("align", "right")
    if align == "right" and slot_w is not None:
        box_x = slot_x + slot_w - box_w
    elif align == "center" and slot_w is not None:
        box_x = slot_x + (slot_w - box_w) / 2
    else:
        box_x = slot_x
    box_y = slot_y

    col_offsets = []
    cursor_x = box_x + config["padding_x"]
    for col_w in col_widths:
        col_offsets.append(cursor_x)
        cursor_x += col_w + config["col_gap"]

    entries = []
    for i, (item, label, label_w) in enumerate(zip(items, labels, label_widths)):
        row = i % rows
        col = i // rows
        item_x = col_offsets[col]
        row_top = box_y + config["padding_y"] + row * config["row_h"]
        entries.append((item, label, item_x, row_top, label_w))

    return {
        "box_x": box_x,
        "box_y": box_y,
        "box_w": box_w,
        "box_h": box_h,
        "rows": rows,
        "cols": cols,
        "col_widths": col_widths,
        "entries": entries,
    }


def _render_border_box_pptx(ctx, layout, config):
    """Add an auto-sized border rectangle around a PPTX legend."""
    box = ctx.slide_obj.shapes.add_shape(
        MSO_AUTO_SHAPE_TYPE.RECTANGLE,
        Inches(layout["box_x"]),
        Inches(layout["box_y"]),
        Inches(layout["box_w"]),
        Inches(layout["box_h"]),
    )

    fill_color = config.get("fill_color")
    if fill_color:
        box.fill.solid()
        box.fill.fore_color.rgb = hex_to_rgb255(fill_color)
    else:
        box.fill.background()

    box.line.fill.solid()
    box.line.color.rgb = hex_to_rgb255(config["border_color"])
    box.line.width = Pt(config["border_width"])
    box.shadow.inherit = False


def _render_border_box_gslides(ctx, slot_key, layout, config):
    """Build Google Slides requests for an auto-sized legend border rectangle."""
    box_id = f"{slot_key}_border_{ctx.page_id}"
    shape_props = {
        "outline": {
            "outlineFill": {"solidFill": {"color": {"rgbColor": hex_to_slides_rgb(config["border_color"])}}},
            "weight": {"magnitude": config["border_width"], "unit": "PT"},
            "propertyState": "RENDERED",
        }
    }
    fields = ["outline"]

    fill_color = config.get("fill_color")
    if fill_color:
        shape_props["shapeBackgroundFill"] = {"solidFill": {"color": {"rgbColor": hex_to_slides_rgb(fill_color)}}}
        fields.append("shapeBackgroundFill")
    else:
        shape_props["shapeBackgroundFill"] = {"propertyState": "NOT_RENDERED"}
        fields.append("shapeBackgroundFill")

    return [
        {
            "createShape": {
                "objectId": box_id,
                "shapeType": "RECTANGLE",
                "elementProperties": {
                    "pageObjectId": ctx.page_id,
                    "size": {
                        "height": {"magnitude": inches_to_emu(layout["box_h"]), "unit": "EMU"},
                        "width": {"magnitude": inches_to_emu(layout["box_w"]), "unit": "EMU"},
                    },
                    "transform": {
                        "scaleX": 1,
                        "scaleY": 1,
                        "translateX": inches_to_emu(layout["box_x"]),
                        "translateY": inches_to_emu(layout["box_y"]),
                        "unit": "EMU",
                    },
                },
            }
        },
        {
            "updateShapeProperties": {
                "objectId": box_id,
                "shapeProperties": shape_props,
                "fields": ",".join(fields),
            }
        },
    ]


# =========================================================
# COLOR LEGEND
# =========================================================


def render_color_legend(ctx, slot_key, slot, slide):
    """Render a color legend for the slide.

    Retrieves the ``color_legend`` data from the ``slide`` dictionary and, if
    present, dispatches to the backend-specific rendering implementation.

    Args:
        ctx: Rendering context providing backend information and helper methods.
        slot_key (str): Identifier for the legend slot (used for GSlides object
            IDs).
        slot (dict): Slot definition containing positional and sizing
            information.
        slide (dict): Slide definition which may include a ``"color_legend"``
            list of legend items.

    Returns:
        None. The rendering functions modify the context or issue API requests
        in-place.
    """
    legend = slide.get("color_legend", [])

    if not legend:
        return

    config = _resolve_legend_config(ctx, slot_key, slot, default_vertical=False)
    layout = _compute_legend_layout(legend, slot, config, config["box_size"], config["swatch_text_gap"])

    if ctx.backend == "pptx":
        _render_color_legend_pptx(ctx, slot, layout, config)

    elif ctx.backend == "gslides":
        _render_color_legend_gslides(ctx, slot_key, slot, layout, config)


def _render_color_legend_pptx(ctx, slot, layout, config):
    """Render an auto-sized color legend on a PPTX slide."""
    if config.get("border"):
        _render_border_box_pptx(ctx, layout, config)

    box_size = config["box_size"]
    row_h = config["row_h"]
    text_offset_x = box_size + config["swatch_text_gap"]
    swatch_offset_y = (row_h - box_size) / 2

    for i, (item, label, item_x, row_top, label_w) in enumerate(layout["entries"]):
        color = item.get("color", "#999999")

        square = ctx.slide_obj.shapes.add_shape(
            MSO_AUTO_SHAPE_TYPE.RECTANGLE,
            Inches(item_x),
            Inches(row_top + swatch_offset_y),
            Inches(box_size),
            Inches(box_size),
        )

        square.fill.solid()
        square.fill.fore_color.rgb = hex_to_rgb255(color)

        square.line.fill.background()
        square.shadow.inherit = False

        text_slot = slot | {
            "x": item_x + text_offset_x,
            "y": row_top,
            "w": label_w + config["label_buffer"] + config["textbox_padding"],
            "h": row_h,
        }

        render_text_slot(
            ctx=ctx,
            slot=text_slot,
            text=[{"text": label, "style_key": "color_legend"}],
            slot_key=f"color_legend_text_{i}",
            style_overrides=None,
        )


def _render_color_legend_gslides(ctx, slot_key, slot, layout, config):
    """Render an auto-sized color legend on a Google Slides page."""
    requests = []

    if config.get("border"):
        requests.extend(_render_border_box_gslides(ctx, slot_key, layout, config))

    box_size = config["box_size"]
    row_h = config["row_h"]
    text_offset_x = box_size + config["swatch_text_gap"]
    swatch_offset_y = (row_h - box_size) / 2

    for i, (item, label, item_x, row_top, label_w) in enumerate(layout["entries"]):
        color = item.get("color", "#999999")
        box_id = f"{slot_key}_box_{i}_{ctx.page_id}"

        requests.append(
            {
                "createShape": {
                    "objectId": box_id,
                    "shapeType": "RECTANGLE",
                    "elementProperties": {
                        "pageObjectId": ctx.page_id,
                        "size": {
                            "height": {"magnitude": inches_to_emu(box_size), "unit": "EMU"},
                            "width": {"magnitude": inches_to_emu(box_size), "unit": "EMU"},
                        },
                        "transform": {
                            "scaleX": 1,
                            "scaleY": 1,
                            "translateX": inches_to_emu(item_x),
                            "translateY": inches_to_emu(row_top + swatch_offset_y),
                            "unit": "EMU",
                        },
                    },
                }
            }
        )

        requests.append(
            {
                "updateShapeProperties": {
                    "objectId": box_id,
                    "shapeProperties": {
                        "shapeBackgroundFill": {"solidFill": {"color": {"rgbColor": hex_to_slides_rgb(color)}}},
                        "outline": {"propertyState": "NOT_RENDERED"},
                    },
                    "fields": "shapeBackgroundFill,outline",
                }
            }
        )

        text_slot = slot | {
            "x": item_x + text_offset_x,
            "y": row_top,
            "w": label_w + config["label_buffer"] + config["textbox_padding"],
            "h": row_h,
        }

        render_text_slot(
            ctx=ctx,
            slot=text_slot,
            text=[{"text": label, "style_key": "color_legend"}],
            slot_key=f"{slot_key}_text_{i}",
            style_overrides=None,
        )

    ctx.add_create_legend_requests(requests)


# =========================================================
# DASH LEGEND
# =========================================================


def render_dash_legend(ctx, slot_key, slot, slide):
    """Render a dash legend for the slide.

    Retrieves the ``dash_legend`` data from the ``slide`` dictionary and, if
    present, dispatches to the backend-specific rendering implementation.

    Args:
        ctx: Rendering context providing backend information and helper methods.
        slot_key (str): Identifier for the legend slot (used for GSlides object
            IDs).
        slot (dict): Slot definition containing positional and sizing information.
        slide (dict): Slide definition which may include a ``"dash_legend"`` list of
            legend items.

    Returns:
        None. The rendering functions modify the context or issue API requests
        in-place.
    """
    legend = slide.get("dash_legend", [])

    if not legend:
        return

    config = _resolve_legend_config(ctx, slot_key, slot, default_vertical=True, default_border=False)
    layout = _compute_legend_layout(legend, slot, config, config["line_w"], config["line_text_gap"])

    if ctx.backend == "pptx":
        _render_dash_legend_pptx(ctx, slot, layout, config)

    elif ctx.backend == "gslides":
        _render_dash_legend_gslides(ctx, slot_key, slot, layout, config)


def _render_dash_legend_pptx(ctx, slot, layout, config):
    """Render an auto-sized dash legend on a PPTX slide."""
    if config.get("border"):
        _render_border_box_pptx(ctx, layout, config)

    line_w = config["line_w"]
    row_h = config["row_h"]
    text_offset_x = line_w + config["line_text_gap"]

    for i, (item, label, item_x, row_top, label_w) in enumerate(layout["entries"]):
        color = item.get("color", "#999999")
        dash = item.get("dash_style", "solid")
        width = item.get("width", 2)
        line_y = row_top + row_h / 2

        line = ctx.slide_obj.shapes.add_connector(
            MSO_CONNECTOR.STRAIGHT,
            Inches(item_x),
            Inches(line_y),
            Inches(item_x + line_w),
            Inches(line_y),
        )

        line.line.color.rgb = hex_to_rgb255(color)
        line.line.width = Pt(width)
        line.shadow.inherit = False

        if dash != "solid":
            line.line.dash_style = PPTX_DASH_MAP[dash]

        text_slot = slot | {
            "x": item_x + text_offset_x,
            "y": row_top,
            "w": label_w + config["label_buffer"] + config["textbox_padding"],
            "h": row_h,
        }

        render_text_slot(
            ctx=ctx,
            slot=text_slot,
            text=[{"text": label, "style_key": "dash_legend"}],
            slot_key=f"dash_legend_text_{i}",
            style_overrides=None,
        )


def _render_dash_legend_gslides(ctx, slot_key, slot, layout, config):
    """Render an auto-sized dash legend on a Google Slides page."""
    requests = []

    if config.get("border"):
        requests.extend(_render_border_box_gslides(ctx, slot_key, layout, config))

    line_w = config["line_w"]
    row_h = config["row_h"]
    text_offset_x = line_w + config["line_text_gap"]

    for i, (item, label, item_x, row_top, label_w) in enumerate(layout["entries"]):
        color = item.get("color", "#999999")
        dash = item.get("dash_style", "solid")
        width = item.get("width", 2)
        line_y = row_top + row_h / 2

        line_id = f"{slot_key}_line_{i}_{ctx.page_id}"

        requests.append(
            {
                "createLine": {
                    "objectId": line_id,
                    "category": "STRAIGHT",
                    "elementProperties": {
                        "pageObjectId": ctx.page_id,
                        "size": {
                            "width": {"magnitude": inches_to_emu(line_w), "unit": "EMU"},
                            "height": {"magnitude": 0, "unit": "EMU"},
                        },
                        "transform": {
                            "scaleX": 1,
                            "scaleY": 1,
                            "translateX": inches_to_emu(item_x),
                            "translateY": inches_to_emu(line_y),
                            "unit": "EMU",
                        },
                    },
                }
            }
        )

        requests.append(
            {
                "updateLineProperties": {
                    "objectId": line_id,
                    "lineProperties": {
                        "weight": {"magnitude": width, "unit": "PT"},
                        "dashStyle": GSLIDES_LINE_DASH_MAP[dash],
                        "lineFill": {"solidFill": {"color": {"rgbColor": hex_to_slides_rgb(color)}}},
                    },
                    "fields": "weight,dashStyle,lineFill",
                }
            }
        )

        text_slot = slot | {
            "x": item_x + text_offset_x,
            "y": row_top,
            "w": label_w + config["label_buffer"] + config["textbox_padding"],
            "h": row_h,
        }

        render_text_slot(
            ctx=ctx,
            slot=text_slot,
            text=[{"text": label, "style_key": "dash_legend"}],
            slot_key=f"{slot_key}_text_{i}",
            style_overrides=None,
        )

    ctx.add_create_legend_requests(requests)
