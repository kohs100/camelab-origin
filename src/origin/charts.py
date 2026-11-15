"""Format-tree fragments for recurring chart setups (pass them to og.apply_*_format).

Codes are the ones verified in SKILL.md; the house values come from docs/origin_style.md.
"""

from typing import Optional, Sequence

from origin import style

# Fill pattern Style codes (dense variants; +1/+2 are medium/sparse).
HATCH_NONE, HATCH_SLASH, HATCH_BACKSLASH, HATCH_CROSS = 0, 1, 4, 7
HATCH_HORIZONTAL, HATCH_VERTICAL, HATCH_GRID = 10, 13, 16
HATCHES = [HATCH_SLASH, HATCH_BACKSLASH, HATCH_CROSS, HATCH_HORIZONTAL, HATCH_VERTICAL, HATCH_GRID]

# Line object / plot line Style codes.
LINE_SOLID, LINE_DASH, LINE_SHORT_DOT = 0, 5, 6
# Plot Line.Connect codes.
CONNECT_STRAIGHT, CONNECT_STEP = 1, 6

TRANSPARENT = -4
AUTO_COLOR = -9
INCREMENT_FROM_LIST = 0x20000000  # Pattern.Fill.FillColor: per point, from FillColorListValues
PATTERN_FROM_LIST = 65536  # Pattern.Fill.Pattern.Style: per point, from CustomFillPatternList

# plotxy plot:= type IDs.
PLOT_LINE, PLOT_SCATTER, PLOT_LINE_SYMBOL, PLOT_COLUMN, PLOT_AREA = 200, 201, 202, 203, 204
PLOT_FLOAT_COLUMN, PLOT_STACKED_COLUMN = 207, 215


def bar_gaps(per_cluster: int) -> dict:
    """Spacing/Subset gaps from the style guide: 20% between bars and 15% between clusters,
    or 0% / 10% when a cluster has 9 or more bars."""
    if per_cluster >= 9:
        return {"Spacing": {"Gap": 0}, "Subset": {"Size": per_cluster, "Gap": 10}}
    return {"Spacing": {"Gap": 20}, "Subset": {"Size": per_cluster, "Gap": 15}}


def per_point_bars(colors: Sequence[int], patterns: Sequence[int], per_cluster: int) -> dict:
    """Plot format: ONE column plot drawn as clusters of `per_cluster` rows, with per-point
    fill colors/patterns cycling through the lists (bar k of each cluster gets entry k)."""
    return {
        **bar_gaps(per_cluster),
        "CustomColorList": {"Enable": 1},
        "Pattern": {
            "Border": {"Color": 0, "Width": 1},
            "Fill": {
                "FillColor": INCREMENT_FROM_LIST,
                "FillColorListValues": list(colors),
                "Pattern": {"Style": PATTERN_FROM_LIST, "PatternColor": 0, "Width": style.HATCH_LINE_WIDTH},
                "CustomFillPatternList": {"Enable": 1, "PatternValues": list(patterns)},
            },
        },
    }


def set_group_line_widths(og, n_plots: int, border: float = 1,
                          hatch: float = style.HATCH_LINE_WIDTH) -> None:
    """Bar border and hatch line widths of a grouped column plot (all plots of the active layer).

    Groups.Group1.Pattern.{Border.Width, Fill.Pattern.Width} can't be set by ApplyFormat (nor on
    the members); a plotxy group starts at 0.5 for both. Ungrouping, setting each plot, and
    regrouping stores them on the group. Regrouping resets the group increments, so call this
    BEFORE applying group_bars()."""
    og.lt("layer -gu;")
    for i in range(n_plots):
        og.apply_plot_format({"Pattern": {"Border": {"Width": border},
                                          "Fill": {"Pattern": {"Width": hatch}}}}, plot=i)
    og.lt("layer -g; doc -uw;")


def group_bars(colors: Sequence[int], patterns: Sequence[int], per_cluster: int,
               stack: bool = False, gap: Optional[int] = None) -> dict:
    """Layer format: a grouped column plot (several Y columns from one plotxy) with per-member
    colors/patterns via the group increment lists; `stack` stacks them cumulatively."""
    gaps = bar_gaps(per_cluster)
    if gap is not None:
        gaps["Spacing"]["Gap"] = gap
    elif stack:
        gaps["Spacing"]["Gap"] = 10  # stacked clusters: 10%
    fmt = {"Groups": {"Group1": {
        "Increment": {"BackgroundColor": list(colors), "BorderColor": [style.BLACK] * len(colors),
                      "PatternStyle": list(patterns)},
        **gaps,
    }}}
    if stack:
        fmt["Stack"] = {"Offset": 1}
    return fmt


def cluster_x_axis(n_rows: int, per_cluster: int) -> dict:
    """X axis for one-bar-per-row clusters: rows at x = 1..n, major ticks on cluster
    boundaries, no minor ticks, no tick labels (cluster names are text objects)."""
    return {"X": {
        "Scale": {"From": 0.5, "To": n_rows + 0.5, "Rescale": 0, "IncrementBy": 0, "Value": per_cluster,
                  "FirstTickPosition": 0.5},
        "Ticks": {"BottomTicks": {**style.AXIS_WITH_TICKS, "Minor": style.TICKS_NONE},
                  "TopTicks": style.FRAME_NO_TICKS},
        "Labels": {"BottomLabels": {"Show": 0}},
        "Titles": {"BottomTitle": {"Show": 0}},
    }}


def value_x_axis(x_from: float, x_to: float, step: float, label_offset: int = 30,
                 grid: bool = False, show_labels: bool = True, ticks: bool = True) -> dict:
    """Numeric X axis; built-in title hidden. `label_offset` pulls labels toward the axis."""
    axis = {
        "Scale": {"From": x_from, "To": x_to, "Rescale": 0, "Value": step},
        "Ticks": {"BottomTicks": style.AXIS_WITH_TICKS if ticks else style.FRAME_NO_TICKS,
                  "TopTicks": style.FRAME_NO_TICKS},
        "Labels": {"BottomLabels": {"Show": int(show_labels), "YOffset": label_offset}},
        "Titles": {"BottomTitle": {"Show": 0}},
    }
    if grid:  # time axes: dotted gray vertical grid
        axis["Grids"] = {"VerticalMajorGrids": {"Show": 1, "Color": 19, "Style": 2}}
    return {"X": axis}


def value_y_axis(y_from: float, y_to: float, step: float, label_offset: int = 25,
                 minor: int = 1, first_tick: Optional[float] = None) -> dict:
    """Numeric left Y axis with `minor` minor ticks per step; built-in title hidden (use
    layout.y_title). `label_offset` pulls the labels toward the axis."""
    scale = {"From": y_from, "To": y_to, "Rescale": 0, "Value": step, "MinorTicksCount": minor}
    if first_tick is not None:
        scale["FirstTickPosition"] = first_tick
    return {"Y": {
        "Scale": scale,
        "Ticks": {"LeftTicks": style.AXIS_WITH_TICKS, "RightTicks": style.FRAME_NO_TICKS},
        "Labels": {"LeftLabels": {"XOffset": label_offset}},
        "Titles": {"LeftTitle": {"Show": 0}},
    }}


def hide_zero_label() -> dict:
    """Y axis fragment for upper stacked panels: a special tick at 0 without its label."""
    return {"Specials": {"LeftSpecials": {
        "SpecialCount": 1, "Specials": {"Special1": {"Type": 19, "Value": 0, "EnableLabel": 0}}}}}


def boxed_text() -> dict:
    """Object format: panel-name box (black 1 pt border, white fill, no margins)."""
    return {"Background": {"Border": {"Color": 0, "Width": 1}, "Fill": {"Color": style.WHITE},
                           "Dimension": {"Left": 0, "Top": 0, "Right": 0, "Bottom": 0}}}
