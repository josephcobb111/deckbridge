from deckbridge.deck.specs import LayoutSpec

_CONTENT_X = 0.5
_CONTENT_W = 12.5


def _build_grid_layout(name: str, rows: int, cols: int) -> LayoutSpec:
    """Build a chart grid layout with non-overlapping title and chart slots.

    Single-row layouts match the original vertical bands (titles at ``y=1.1``,
    charts at ``y=1.6, h=5.25``). Multi-row layouts divide ``y=1.0..6.75``
    evenly across rows so every chart stays clear of the bottom legend band.
    """
    slots = {
        "slide_title": {"type": "text", "x": _CONTENT_X, "y": 0.1, "w": _CONTENT_W, "h": 0.8},
    }

    if rows == 1:
        row_bands = [(1.1, 0.5, 1.6, 5.25)]
    elif rows == 2:
        row_gap = 0.15
        row_h = (5.75 - row_gap) / 2
        title_h = 0.35
        chart_h = row_h - title_h
        row_bands = [
            (
                round(1.0 + r * (row_h + row_gap), 2),
                title_h,
                round(1.0 + r * (row_h + row_gap) + title_h, 2),
                round(chart_h, 2),
            )
            for r in range(rows)
        ]
    elif rows == 3:
        row_gap = 0.10
        row_h = (5.75 - 2 * row_gap) / 3
        title_h = 0.30
        chart_h = row_h - title_h
        row_bands = [
            (
                round(1.0 + r * (row_h + row_gap), 2),
                title_h,
                round(1.0 + r * (row_h + row_gap) + title_h, 2),
                round(chart_h, 2),
            )
            for r in range(rows)
        ]
    else:
        raise ValueError(f"Unsupported row count: {rows}")

    right_edge = _CONTENT_X + _CONTENT_W
    chart_idx = 1
    for title_y, title_h, chart_y, chart_h in row_bands:
        for c in range(cols):
            x = round(_CONTENT_X + c * (_CONTENT_W / cols), 2)
            next_x = right_edge if c == cols - 1 else round(_CONTENT_X + (c + 1) * (_CONTENT_W / cols), 2)
            w = round(next_x - x, 2)
            chart_key = f"chart_{chart_idx}"
            slots[chart_key] = {"type": "chart", "x": x, "y": chart_y, "w": w, "h": chart_h}
            slots[f"{chart_key}_title"] = {
                "type": "text",
                "content_type": "chart_title",
                "style_key": "chart_title",
                "source": chart_key,
                "x": x,
                "y": title_y,
                "w": w,
                "h": title_h,
            }
            chart_idx += 1

    slots["color_legend"] = {"type": "color_legend", "style_key": "color_legend", "x": 6.5, "y": 6.8, "w": 6.5, "h": 0.6}
    slots["dash_legend"] = {"type": "dash_legend", "style_key": "dash_legend", "x": 11, "y": 1.0, "w": 2.0, "h": 0.8}
    slots["notes"] = {"type": "text", "x": _CONTENT_X, "y": 6.85, "w": _CONTENT_W, "h": 0.4}

    return LayoutSpec(name=name, slots=slots)


LAYOUTS = {
    # =========================================================
    # TITLE SLIDES
    # =========================================================
    "title_slide": LayoutSpec(
        name="title_slide",
        slots={
            "deck_title": {"type": "text", "x": 1, "y": 2, "w": 8, "h": 1},
            "deck_author": {"type": "text", "x": 1, "y": 3.2, "w": 8, "h": 0.8},
        },
    ),
    "section_title_slide": LayoutSpec(
        name="section_title_slide",
        slots={
            "slide_title": {"type": "text", "x": 1.0, "y": 2.2, "w": 11.0, "h": 1.0},
            "section_body": {"type": "text", "x": 1.0, "y": 3.4, "w": 11.0, "h": 1.2},
        },
    ),
    # =========================================================
    # CHART LAYOUTS (1 TO 10)
    # =========================================================
    "one_chart": _build_grid_layout("one_chart", rows=1, cols=1),
    "two_chart": _build_grid_layout("two_chart", rows=1, cols=2),
    "two_chart_stacked": _build_grid_layout("two_chart_stacked", rows=2, cols=1),
    "three_chart": _build_grid_layout("three_chart", rows=1, cols=3),
    "three_chart_stacked": _build_grid_layout("three_chart_stacked", rows=3, cols=1),
    "four_chart": _build_grid_layout("four_chart", rows=1, cols=4),
    "four_chart_stacked": _build_grid_layout("four_chart_stacked", rows=2, cols=2),
    "five_chart": _build_grid_layout("five_chart", rows=1, cols=5),
    "six_chart": _build_grid_layout("six_chart", rows=2, cols=3),
    "eight_chart": _build_grid_layout("eight_chart", rows=2, cols=4),
    "ten_chart": _build_grid_layout("ten_chart", rows=2, cols=5),
}
