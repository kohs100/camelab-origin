"""Layout helpers shared by figure scripts: legend packing, page size, titles, labels, lines.

Positions follow style.Frame: inches on the page, top measured from the page top. Objects
are placed in page pixels where possible, which also works on broken axes.
"""

from typing import List, Optional, Sequence, Tuple

from origin import charts, style
from origin.session import Origin

EDGE_PAD = 0.01  # in; page margin around the legend and the Y title
LEGEND_GAP = 0.06  # in; legend bottom -> frame top
LABEL_GAP = 0.015  # in; bottom edge of the axis line -> top of the X label ink
# Measured on 300 dpi exports of 16 pt rotated labels at 20/30/45 deg (0.084-0.091 in): the ink
# starts this far below the text object's box top. Zero text margins don't change it.
TEXT_INK_TOP = 0.088
# Same for horizontal 16 pt labels (cap height, e.g. "16K"), measured on a 300 dpi export
# (20_seqlen_step): with the rotated value they run into the axis line.
TEXT_INK_TOP_FLAT = 0.035


def below_axis(gap: float = LABEL_GAP, angle: float = 20) -> float:
    """Frame bottom -> top of the X label text boxes, for an ink gap of `gap` inches below the
    axis line (the frame edge is the line's center). `angle` 0 = horizontal labels."""
    ink_top = TEXT_INK_TOP if angle else TEXT_INK_TOP_FLAT
    return style.FRAME_WIDTH_PT / 2 / 72 + gap - ink_top


# --- legend --------------------------------------------------------------------
def legend_points(names: Sequence[str], plot: int = 1) -> List[str]:
    """Legend entries for the data points 1..k of ONE plot (per-point colors, e.g. clusters
    from charts.per_point_bars): \\l(1)A \\l(1,2)B ..."""
    return [f"\\l({plot},{k + 1}){n}" if k else f"\\l({plot}){n}" for k, n in enumerate(names)]


def legend_plots(names: Sequence[str], plots: Optional[Sequence[int]] = None) -> List[str]:
    """Legend entries for whole plots (1-based LabTalk plot numbers, default 1..k)."""
    plots = plots or range(1, len(names) + 1)
    return [f"\\l({p}){n}" for p, n in zip(plots, names)]


def legend_text(entries: Sequence[str], split: Sequence[int]) -> str:
    """Entries in order, `split[i]` of them on line i (one space between entries)."""
    lines, i = [], 0
    for size in split:
        lines.append(" ".join(entries[i:i + size]))
        i += size
    return style.NEWLINE.join(lines)


def fit_legend(og: Origin, entries: Sequence[str], max_w: Optional[float] = None,
               pad: float = EDGE_PAD) -> Tuple[float, float, List[int]]:
    """Build the active layer's legend with the fewest lines that fit `max_w` inches (default:
    the max page width minus margins), keeping the entry order; among equal line counts the
    narrowest. Returns (width, height, split) in inches.

    Each entry is measured alone once; line widths are estimated from those and checked by
    building the result."""
    max_w = max_w or style.PAGE_MAX_WIDTH_IN - 2 * pad
    n = len(entries)
    widths = [style.build_legend(og, e)[0] for e in entries]
    sep = style.build_legend(og, f"{entries[0]} {entries[1]}")[0] - widths[0] - widths[1] if n > 1 else 0
    best = None
    for mask in range(2 ** (n - 1)):  # bit i set: line break after entry i
        split, line_w, max_line, size = [], 0.0, 0.0, 0
        for i, w in enumerate(widths):
            line_w += w + (sep if size else 0)
            size += 1
            if i == n - 1 or mask >> i & 1:
                split.append(size)
                max_line = max(max_line, line_w)
                line_w, size = 0.0, 0
        key = (len(split), max_line)
        if max_line <= max_w and (best is None or key < best[0]):
            best = (key, split)
    split = best[1] if best else [1] * n
    w, h = style.build_legend(og, legend_text(entries, split))
    if w > max_w + 1e-3:
        print(f"note: legend is {w:.2f} in wide (> {max_w:.2f} in)")
    return w, h, split


def fit_page(og: Origin, content_w: float, legend_w: float, pad: float = EDGE_PAD) -> float:
    """Set the page width to the wider of the content and the legend (+ margins); the height
    stays at the house 2.3 in. Returns the width in inches."""
    page_w = max(content_w, legend_w + 2 * pad)
    style.set_page_size(og, page_w)
    return page_w


# --- objects -------------------------------------------------------------------
def size_in(og: Origin, obj: str) -> Tuple[float, float]:
    """(width, height) of a graph object in inches."""
    og.lt(f"doc -uw; __w = {obj}.width; __h = {obj}.height;")
    res = og.get_num("page.resx")
    return og.get_num("__w") / res, og.get_num("__h") / res


def place_in(og: Origin, obj: str, left: float, top: float) -> None:
    """Put the object's top-left corner at page inches (left, top from the page top)."""
    res = og.get_num("page.resx")
    og.place(obj, left=round(left * res), top=round(top * res))


def y_title(og: Origin, text: str, center_in: float, pad: float = EDGE_PAD,
            name: str = "YTitle") -> None:
    """Rotated axis title against the page's left edge, centered vertically on `center_in`
    (page inches from the top; usually the frame's middle, or the middle of the space below the
    legend when the title is longer than the frame). Multi-line text (style.NEWLINE) is
    center-aligned with -30% line spacing."""
    multi = style.NEWLINE in text
    style.add_text(og, name, text, size=style.AXIS_TITLE_PT, rotate=90, center=multi,
                   line_space=-30 if multi else None)
    _, h = size_in(og, name)
    place_in(og, name, pad, center_in - h / 2)


def x_title(og: Origin, text: str, center_in: float, top_in: float, name: str = "XTitle") -> None:
    """Horizontal axis title centered on `center_in` with its top at `top_in` (page inches)."""
    style.add_text(og, name, text, size=style.AXIS_TITLE_PT)
    w, _ = size_in(og, name)
    place_in(og, name, center_in - w / 2, top_in)


def x_labels(og: Origin, names: Sequence[str], angle: float = 0, prefix: str = "XL") -> Tuple[List[str], float]:
    """Create one (possibly rotated) text object per label; returns (object names, max height
    in inches) so the frame's bottom margin can be sized before placing them."""
    objs = []
    for k, n in enumerate(names):
        style.add_text(og, f"{prefix}{k}", n, rotate=angle)
        objs.append(f"{prefix}{k}")
    return objs, max(size_in(og, o)[1] for o in objs)


def place_x_labels(og: Origin, objs: Sequence[str], anchors_in: Sequence[float], top_in: float,
                   angle: float = 0) -> None:
    """Hang labels below the frame: top at `top_in`; horizontal labels centered on their
    anchor, rotated ones (positive angle) ending at it. Anchors are page inches; get them from
    Frame.page_x (or your own mapping on a broken axis)."""
    for obj, a in zip(objs, anchors_in):
        w, _ = size_in(og, obj)
        place_in(og, obj, a - (w if angle else w / 2), top_in)


def text_at(og: Origin, name: str, text: str, x: float, y: float, **kw) -> None:
    """Text object (style.add_text options) centered on axis coordinates (x, y)."""
    style.add_text(og, name, text, **kw)
    og.place(name, x=x, y=y)


# --- lines ---------------------------------------------------------------------
def line(og: Origin, name: str, x1: float, y1: float, x2: float, y2: float,
         line_style: int = charts.LINE_SOLID, width: float = 2, color: int = 0, arrow: bool = False) -> None:
    """Line object in axis coordinates; `arrow` puts an arrow head at (x2, y2)."""
    og.lt(f"draw -n {name} -l {{{x1}, {y1}, {x2}, {y2}}};")
    fmt = {"Style": line_style, "Width": width, "Color": color}
    if arrow:
        fmt["Arrow"] = {"End": {"Style": 1}}
    og.apply_object_format(name, fmt)


def ref_line(og: Origin, x1: float, x2: float, y: float = 1, name: str = "RefLine") -> None:
    """Reference line (e.g. y = 1 for normalized metrics): black short dot, 2 pt."""
    line(og, name, x1, y, x2, y, line_style=charts.LINE_SHORT_DOT, width=2)


def split_line(og: Origin, x: float, y1: float, y2: float, name: str = "Split") -> None:
    """Vertical section divider: black dash, 2 pt."""
    line(og, name, x, y1, x, y2, line_style=charts.LINE_DASH, width=2)


def frame_below_legend(legend_h: float, bottom_room: float, pad: float = EDGE_PAD,
                       gap: float = LEGEND_GAP) -> Tuple[float, float]:
    """(top, height) of a frame filling the page height between the top-left legend and
    `bottom_room` inches reserved below it (tick labels, X title)."""
    top = pad + legend_h + gap
    return top, style.PAGE_HEIGHT_IN - top - bottom_room
