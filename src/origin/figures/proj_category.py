"""Reproduce data/04_proj_category/grid_sampled.png as an Origin project.

Heatmap of per-layer column-sparsity stdev (colored, with a color scale) overlaid with
hatched floating columns that mark each cell's distribution category.

    uv run python -m origin.figures.proj_category [data_dir]
"""

import csv
import os
import sys
import tempfile

from origin import style
from origin.palette import BLUES, interpolate, write_pal
from origin.session import Origin, OriginError, rgb

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DEFAULT_DIR = os.path.join(ROOT, "data", "04_proj_category")

MODULES = ["qkv", "o", "ug", "down"]  # TSV column keys
MODULE_LABELS = {"qkv": "QKV", "o": "Out", "ug": "Up+Gate", "down": "Down"}
# Category -> Origin fill pattern style (0 = none, 1 = dense "/", 4 = dense "\")
CATEGORIES = {"Normal": 0, "Bimodal": 1, "Irregular": 4}
ZMIN, ZMAX = 0.2, 0.5
WHITE = rgb(255, 255, 255)
BLACK = rgb(0, 0, 0)
TRANSPARENT = -4  # INDEX_COLOR_TRANSPARENT in OC_const.h

# Horizontal positions are page inches from the left, vertical ones from the top.
LAYOUT = {
    "edge_pad": 0.01,  # page margin for the legend and the Y title
    "grid_left": 0.58,  # room for the Y title and the start-ID tick labels
    "grid_top": 0.32,  # room for the one-line legend above the grid
    "grid_bottom": 0.6,  # room for the tilted module tick labels
    # A shallow tilt saves height but needs wider cells so neighbouring labels don't touch
    # (perpendicular spacing cell_w * sin(angle) must exceed the 16 pt text height).
    "cell_w": 0.36,
    "x_label_angle": 30,
    # Tick label offsets: positive pulls the labels toward the axis. Labels are placed as if
    # major ticks (hidden here) were drawn, so without this they float off the frame.
    "x_label_offset": 90,
    "y_label_offset": 40,
    # Offsets from the grid's right edge:
    "cbar_gap": 0.06,  # grid -> color bar
    "cbar_title_dx": 0.9,  # color bar left edge -> title center (past the tick labels)
    "cbar_title_half_w": 0.25,  # half the two-line rotated title's width, plus margin
    "cbar_thickness": 40,
    "cbar_label_offset": 10,  # color scale tick labels: smaller sits closer to the bar (default 30)
    # The color bar runs from just below the legend to near the page bottom; the end
    # margins leave room for half of the "0.50"/"0.20" labels.
    "cbar_end_pad": 0.06,
    "legend_gap": 0.02,
}


def read_grid(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    # "L6-11" -> "6": each row is labeled with its first layer ID.
    layers = [r["layers"].lstrip("L").split("-")[0] for r in rows]
    std = [[float(r[f"{m}(std)"]) for m in MODULES] for r in rows]
    cat = [[r[m] for m in MODULES] for r in rows]
    return layers, std, cat


def build(data_dir: str = DEFAULT_DIR) -> None:
    layers, std, cat = read_grid(os.path.join(data_dir, "grid_sampled.tsv"))
    # The colormap colors are stored in the project, so the palette file is only needed while building.
    pal = write_pal(os.path.join(tempfile.gettempdir(), "origin_Blues.pal"), interpolate(BLUES))
    nan = float("nan")

    with Origin() as og:
        # --- Data book: values sheet (heatmap source) + category sheet --------------
        book = og.new_book("GridData")
        og.lt(f"win -a {book}; page.longname$ = \"Grid (sampled)\"; wks.name$ = Stdev; wks.ncols = 5;")
        sh = f"[{book}]Stdev"
        og.put_rows(sh, [[0] + r for r in std])
        og.put_text_column(sh, 1, layers)
        og.set_col_labels(sh, 1, long_name="Layer", designation="X")
        for i, m in enumerate(MODULES, start=2):
            # Long names become the heatmap's X tick labels.
            og.set_col_labels(sh, i, long_name=MODULE_LABELS[m], comments="Stdev of col. sparsity")

        og.lt(f"win -a {book}; newsheet name:=Category cols:=5;")
        cs = f"[{book}]Category"
        og.put_text_column(cs, 1, layers)
        og.set_col_labels(cs, 1, long_name="Layer", designation="X")
        for i, m in enumerate(MODULES, start=2):
            og.put_text_column(cs, i, [row[i - 2] for row in cat])
            og.set_col_labels(cs, i, long_name=MODULE_LABELS[m])

        # Hatch sheet: one (X, bottom, top) triple per category, one row per cell.
        # Origin sizes floating columns as (Xmax - Xmin) / (rows - 1), counting empty rows,
        # so each triple is padded with empty rows at an off-axis X to make that exactly 1 cell.
        og.lt(f"win -a {book}; newsheet name:=Hatch cols:={3 * len(CATEGORIES)};")
        hs = f"[{book}]Hatch"
        cols = []
        for name in CATEGORIES:
            cells = [(j + 1, i + 1) for i, row in enumerate(cat) for j, c in enumerate(row) if c == name]
            xs = [x for x, _ in cells]
            n_pad = max(1, max(xs) - min(xs) - len(cells) + 1)
            xs += [min(xs) + len(cells) + n_pad - 1] * n_pad
            cols += [xs, [y - 0.5 for _, y in cells] + [nan] * n_pad, [y + 0.5 for _, y in cells] + [nan] * n_pad]
        height = max(len(c) for c in cols)
        og.put_columns(hs, [c + [nan] * (height - len(c)) for c in cols])
        for k, name in enumerate(CATEGORIES):
            og.set_col_labels(hs, 3 * k + 1, long_name="Module index", designation="X")
            og.set_col_labels(hs, 3 * k + 2, long_name=name, comments="bottom")
            og.set_col_labels(hs, 3 * k + 3, long_name=name, comments="top")

        # --- Heatmap -------------------------------------------------------------
        og.lt(
            f"plotvm irng:={sh}!B:E format:=xacross rowpos:=label label:=L colpos:=xcol "
            f"type:=105 ogl:=<new template:=Heat_Map>;"
        )
        graph = og.get_str("%H")
        og.lt(f'page.longname$ = "Projection category grid"; palApply fname:="{pal}" scope:=active;')

        # --- Hatch overlay (floating columns on the same layer) ------------------------
        for k, name in enumerate(CATEGORIES):
            og.lt(f"plotxy iy:={hs}!({3 * k + 1},{3 * k + 2}:{3 * k + 3}) plot:=207 ogl:=[{graph}]1!;")
        og.activate(graph)
        # Legend keys: one ungrouped column per category with a single point left of the X range,
        # so it never shows in the frame. (Legend symbols of the grouped floating columns
        # follow the group's color increments rather than their own border settings.)
        og.lt(f"win -a {book}; newsheet name:=LegendKeys cols:={1 + len(CATEGORIES)};")
        ks = f"[{book}]LegendKeys"
        og.put_columns(ks, [[-10]] + [[1]] * len(CATEGORIES))
        og.set_col_labels(ks, 1, long_name="Off-axis X", designation="X")
        for k, name in enumerate(CATEGORIES, start=2):
            og.set_col_labels(ks, k, long_name=name)
            og.lt(f"plotxy iy:={ks}!(1,{k}) plot:=203 ogl:=[{graph}]1!;")
        og.activate(graph)

        # Each floating column is a grouped (bottom, top) pair of data plots: 1-2, 3-4, 5-6;
        # the legend keys follow as 7, 8, 9.
        for k, pattern in enumerate(CATEGORIES.values()):
            hatch = {"FillColor": TRANSPARENT, "Pattern": {"Style": pattern, "PatternColor": BLACK, "Width": style.HATCH_LINE_WIDTH}}
            og.apply_plot_format(
                # White borders double as the gaps between heatmap cells.
                {"Pattern": {"Border": {"Color": WHITE, "Width": 1.5}, "Fill": hatch}, "Spacing": {"Gap": 0}},
                plot=2 * k + 1,
            )
            og.apply_plot_format(
                {"Pattern": {"Border": {"Color": BLACK, "Width": 0.5}, "Fill": hatch}},
                plot=2 * len(CATEGORIES) + 1 + k,
            )

        og.apply_plot_format(
            {"ColorMap": {"Min": ZMIN, "Max": ZMAX, "MajorLevels": 6, "MinorLevels": 19, "RescaleMode": 0}},
            plot=0,
        )
        # --- Layout (inches; see docs/origin_style.md and origin_style_aesthetic.md) -----
        # Use the full 2.3 in height (legend, grid, tilted labels); the page is exactly as
        # wide as the one-line legend, which is wider than the plot and color scale.
        n_x, n_y = len(MODULES), len(layers)
        L = LAYOUT

        # One-line legend in the canvas's top-left corner: no space between a symbol and its
        # text, one space before the next symbol. Built first so its width sets the page.
        # LabTalk plot numbers are 1-based: heatmap 1, hatch pairs 2-7, legend keys 8-10.
        og.lt("layer.factor = 1; legendupdate dest:=layer update:=reconstruct;")
        legend = " ".join(f"\\l({2 * len(CATEGORIES) + 2 + k}){name}" for k, name in enumerate(CATEGORIES))
        og.lt(f'legend.text$ = "{legend}";')
        style.style_legend(og)
        og.lt("doc -uw; __lw = legend.width / page.resx;")  # width is in page pixels
        legend_w_in = og.get_num("__lw")

        grid_w = n_x * L["cell_w"]
        cbar_left = L["grid_left"] + grid_w + L["cbar_gap"]
        content_w = cbar_left + L["cbar_title_dx"] + L["cbar_title_half_w"]
        page_w = max(content_w, legend_w_in + 2 * L["edge_pad"])
        if content_w > page_w - 1e-6 and content_w > legend_w_in + 2 * L["edge_pad"]:
            print(f"note: plot + color scale ({content_w:.2f} in) is wider than the legend ({legend_w_in:.2f} in)")
        style.set_page_size(og, page_w)
        grid_h = style.PAGE_HEIGHT_IN - L["grid_top"] - L["grid_bottom"]

        def ax_x(inch):  # page inches -> X axis units
            return 0.5 + (inch - L["grid_left"]) / grid_w * n_x

        def ax_y(inch):  # page inches (from top) -> Y axis units (first row at the bottom)
            return n_y + 0.5 - (inch - L["grid_top"]) / grid_h * n_y

        face = style.font_index(og)
        # Row/column labels name cells (ranges), so ticks mark the cell boundaries.
        frame, ticked = style.FRAME_NO_TICKS, style.RANGE_AXIS_WITH_TICKS
        og.apply_layer_format(
            {
                "Dimension": {
                    "Units": 0,  # % of page
                    "Left": 100 * L["grid_left"] / page_w,
                    "Top": 100 * L["grid_top"] / style.PAGE_HEIGHT_IN,
                    "Width": 100 * grid_w / page_w,
                    "Height": 100 * grid_h / style.PAGE_HEIGHT_IN,
                },
                "Axes": {
                    "X": {
                        "Scale": {"From": 0.5, "To": n_x + 0.5, "Rescale": 0, "MinorTicksCount": 1},
                        "Additional": {"OppositeLine": 1},
                        "Ticks": {"BottomTicks": ticked, "TopTicks": frame},
                        "Labels": {
                            "BottomLabels": {"Show": 1, "Type": 1, "DatasetName": "VM1.sub(x)",
                                             "Angle": L["x_label_angle"], "YOffset": L["x_label_offset"]},
                            "TopLabels": {"Show": 0},
                        },
                        "Titles": {"BottomTitle": {"Show": 0}},
                    },
                    "Y": {
                        "Scale": {"From": 0.5, "To": n_y + 0.5, "Rescale": 0, "MinorTicksCount": 1},
                        "Reverse": 0,
                        "Additional": {"OppositeLine": 1},
                        "Ticks": {"LeftTicks": ticked, "RightTicks": frame},
                        # Drawn as a separate text object below, so it can be placed exactly.
                        "Titles": {"LeftTitle": {"Show": 0}},
                        "Labels": {"LeftLabels": {"XOffset": L["y_label_offset"]}},
                    },
                },
            }
        )
        # layer.factor = 1 stops Origin from scaling text with the (shrunken) layer size.
        og.lt(
            f"layer.factor = 1; "
            f"layer.x.label.font = {face}; layer.x.label.pt = {style.TICK_LABEL_PT}; "
            f"layer.y.label.font = {face}; layer.y.label.pt = {style.TICK_LABEL_PT};"
        )
        # Y title: centered on the grid, left edge at the page margin. dx is in axis units.
        mid_y = (n_y + 1) / 2
        og.lt(
            f'label -s -n YTitle "Layer ID"; YTitle.rotate = 90; '
            f"YTitle.font = {face}; YTitle.fsize = {style.AXIS_TITLE_PT}; doc -uw;"
        )
        og.lt("__dx = YTitle.dx;")
        og.lt(f"YTitle.x = {ax_x(L['edge_pad']) + og.get_num('__dx') / 2}; YTitle.y = {mid_y};")

        # Color scale: labels use the custom format only once automatic display is off.
        # The scale's own title sits on top, so the side title is a separate text object.
        og.apply_object_format(
            "Spectrum1",
            {
                "Extends": {"LabelsDisplayAuto": 0},
                "Layout": {"Thickness": L["cbar_thickness"]},
                "DimAxes": {"DimAxis2": {"NewAxes": {"NewAxis1": {
                    "Line": {"Width": 1},
                    "Ticks": {"MajorTicks": {"Length": 4}},
                    "Labels": {"MajorLabels": {
                        "NumericFormat": 5,
                        "CustomFormat": ".2",
                        "Font": {"Face": face, "Size": style.TICK_LABEL_PT},
                        "YOffset": L["cbar_label_offset"],
                    }},
                    "Title": {"Show": 0},
                }}}},
            },
        )
        # Object x/y (center) and dx/dy (size) are in axis units.
        og.lt(f"Spectrum1.dx = 1; Spectrum1.x = {ax_x(cbar_left) + 0.5};")  # height set after the legend
        # Color scale title: an axis title too, so its lines are center-aligned. Aligning
        # moves the object's anchor, so position it afterwards.
        og.lt(
            f'label -s -n CBTitle "Stdev of{style.NEWLINE}col. sparsity"; CBTitle.rotate = 90; '
            f"CBTitle.font = {face}; CBTitle.fsize = {style.AXIS_TITLE_PT};"
        )
        og.apply_object_format(
            "CBTitle", {"Alignment": {"Horizontal": style.ALIGN_CENTER}, "LineSpaceAuto": 0, "LineSpace": -30}
        )
        og.lt(f"CBTitle.x = {ax_x(cbar_left + L['cbar_title_dx'])};")

        # Place the legend in the top-left corner; left/top/height are in page pixels.
        # Make the heatmap the active plot so the legend doesn't frame a hatch entry in red.
        pad_px = round(L["edge_pad"] * og.get_num("page.resx"))
        # Attach it to the page so later layer/page relayouts don't drag it along. The first
        # left/top assignment on a freshly built legend lands a legend-width off, so repeat it.
        place = f"legend.left = {pad_px}; legend.top = {pad_px}; doc -uw;"
        og.lt(f"layer.plot = 1; doc -uw; legend.attach = 2; {place} {place} __lb = (legend.top + legend.height) / page.resx;")
        og.lt("__ll = legend.left;")
        if abs(og.get_num("__ll") - pad_px) > 2:
            raise OriginError(f"legend did not move to the top-left corner (left = {og.get_num('__ll'):g})")

        # Color bar (and its title) span from just below the legend to near the page bottom.
        legend_bottom = og.get_num("__lb")
        cbar_top = legend_bottom + L["legend_gap"] + L["cbar_end_pad"]
        cbar_bottom = style.PAGE_HEIGHT_IN - L["cbar_end_pad"]
        cbar_mid = ax_y((cbar_top + cbar_bottom) / 2)
        og.lt(
            f"Spectrum1.dy = {ax_y(cbar_top) - ax_y(cbar_bottom)}; Spectrum1.y = {cbar_mid}; "
            f"CBTitle.y = {cbar_mid}; doc -uw;"
        )
        og.export_graph(graph, os.path.join(data_dir, "grid_sampled_origin.png"), width_px=round(page_w * 300))
        og.save_project(os.path.join(data_dir, "grid_sampled.opju"))


if __name__ == "__main__":
    build(*sys.argv[1:])
