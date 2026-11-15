"""Template: heatmap with text row/column labels, a color scale, and per-cell hatching that marks
a category (data/04_proj_category: per-layer column-sparsity stdev).

The heatmap is plotvm from a value sheet (col A = row labels). Hatching = floating-column plots
(X, y - 0.5, y + 0.5) on the same layer with transparent fill and white borders (the borders
double as the gaps between cells). Their legend keys are separate ungrouped column plots with
one off-axis point each.

Copy to data/<NN_name>/build.py and edit the CONFIG block and read().
Run:  uv run python templates/heatmap_hatch.py data/04_proj_category
"""

import math
import os
import tempfile

from origin import charts, layout, style
from origin.figure import Col, Figure, data_dir
from origin.palette import BLUES, interpolate, write_pal
from origin.session import OriginError

# --- CONFIG ------------------------------------------------------------------------
STEM = "grid_sampled"
MODULES = ["qkv", "o", "ug", "down"]  # TSV column keys = heatmap columns
MODULE_LABELS = {"qkv": "QKV", "o": "Out", "ug": "Up+Gate", "down": "Down"}
# Category -> fill pattern. The reference category stays unhatched (style guide).
CATEGORIES = {"Normal": charts.HATCH_NONE, "Bimodal": charts.HATCH_SLASH, "Irregular": charts.HATCH_BACKSLASH}
ZMIN, ZMAX = 0.2, 0.5
PALETTE = BLUES
Y_TITLE = "Layer ID"
CBAR_TITLE = f"Stdev of{style.NEWLINE}col. sparsity"

# Horizontal positions are page inches from the left, vertical ones from the top.
LAYOUT = {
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


def read(rows):
    """-> (row labels, values[row][module], categories[row][module])."""
    # "L6-11" -> "6": each row is labeled with its first layer ID.
    layers = [r["layers"].lstrip("L").split("-")[0] for r in rows]
    std = [[float(r[f"{m}(std)"]) for m in MODULES] for r in rows]
    cat = [[r[m] for m in MODULES] for r in rows]
    return layers, std, cat


# --- build ---------------------------------------------------------------------------
def build(folder):
    # The colormap colors are stored in the project; the palette file is only needed while building.
    pal = write_pal(os.path.join(tempfile.gettempdir(), "origin_palette.pal"), interpolate(PALETTE))
    L = LAYOUT
    with Figure(folder, STEM) as fig:
        og = fig.og
        layers, std, cat = read(fig.tsv())
        n_x, n_y = len(MODULES), len(layers)

        # --- sheets: values (heatmap source), categories, hatch columns, legend keys ------
        sh = fig.table("Stdev", [Col(layers, "Layer", "X")] + [
            Col([row[i] for row in std], MODULE_LABELS[m], comments="Stdev of col. sparsity")  # long names = X labels
            for i, m in enumerate(MODULES)], book="GridData")
        fig.table("Category", [Col(layers, "Layer", "X")]
                  + [Col([row[i] for row in cat], MODULE_LABELS[m]) for i, m in enumerate(MODULES)])
        # One (X, bottom, top) triple per category, one row per cell. Origin sizes floating
        # columns as (Xmax - Xmin) / (rows - 1), counting empty rows, so each triple is padded
        # with rows at an off-axis X to make that exactly 1 cell.
        hatch_cols = []
        for name in CATEGORIES:
            cells = [(j + 1, i + 1) for i, row in enumerate(cat) for j, c in enumerate(row) if c == name]
            xs = [x for x, _ in cells]
            n_pad = max(1, max(xs) - min(xs) - len(cells) + 1)
            xs += [min(xs) + len(cells) + n_pad - 1] * n_pad
            hatch_cols += [Col(xs, "Module index", "X"),
                           Col([y - 0.5 for _, y in cells] + [math.nan] * n_pad, name, comments="bottom"),
                           Col([y + 0.5 for _, y in cells] + [math.nan] * n_pad, name, comments="top")]
        hs = fig.table("Hatch", hatch_cols)
        ks = fig.table("LegendKeys", [Col([-10], "Off-axis X", "X")] + [Col([1], name) for name in CATEGORIES])

        # --- heatmap + hatch overlay + legend keys on one layer -----------------------------
        # The Heat_Map graph has no legend, and one created later doesn't get the theme's
        # legend style. So: plots first, then the legend, then the theme.
        graph = fig.plot(f"plotvm irng:={sh}!B:E format:=xacross rowpos:=label label:=L colpos:=xcol "
                         f"type:=105 ogl:=<new template:=Heat_Map>;", theme=False)
        og.lt(f'palApply fname:="{pal}" scope:=active;')
        for k in range(len(CATEGORIES)):
            og.lt(f"plotxy iy:={hs}!({3 * k + 1},{3 * k + 2}:{3 * k + 3}) plot:={charts.PLOT_FLOAT_COLUMN} ogl:=[{graph}]1!;")
        for k in range(len(CATEGORIES)):
            og.lt(f"plotxy iy:={ks}!(1,{k + 2}) plot:={charts.PLOT_COLUMN} ogl:=[{graph}]1!;")
        og.activate(graph)
        og.lt("legendupdate dest:=layer update:=reconstruct;")
        style.apply_theme(og)
        # Each floating column is a grouped (bottom, top) pair of data plots: 1-2, 3-4, 5-6
        # (0-based); the legend keys follow.
        for k, pattern in enumerate(CATEGORIES.values()):
            hatch = {"FillColor": charts.TRANSPARENT,
                     "Pattern": {"Style": pattern, "PatternColor": style.BLACK, "Width": style.HATCH_LINE_WIDTH}}
            og.apply_plot_format({"Pattern": {"Border": {"Color": style.WHITE, "Width": 1.5}, "Fill": hatch},
                                  "Spacing": {"Gap": 0}}, plot=2 * k + 1)
            og.apply_plot_format({"Pattern": {"Border": {"Color": style.BLACK, "Width": 0.5}, "Fill": hatch}},
                                 plot=2 * len(CATEGORIES) + 1 + k)
        og.apply_plot_format({"ColorMap": {"Min": ZMIN, "Max": ZMAX, "MajorLevels": 6, "MinorLevels": 19,
                                           "RescaleMode": 0}}, plot=0)

        # --- layout ----------------------------------------------------------------------
        # LabTalk plot numbers are 1-based: heatmap 1, hatch pairs 2-7, legend keys 8-10.
        first_key = 2 * len(CATEGORIES) + 2
        legend_w, _, _ = layout.fit_legend(og, layout.legend_plots(
            list(CATEGORIES), range(first_key, first_key + len(CATEGORIES))))
        grid_w = n_x * L["cell_w"]
        cbar_left = L["grid_left"] + grid_w + L["cbar_gap"]
        page_w = layout.fit_page(og, cbar_left + L["cbar_title_dx"] + L["cbar_title_half_w"], legend_w)
        grid_h = style.PAGE_HEIGHT_IN - L["grid_top"] - L["grid_bottom"]
        fr = style.Frame(L["grid_left"], L["grid_top"], grid_w, grid_h, 0.5, n_x + 0.5, 0.5, n_y + 0.5)

        face = style.font_index(og)
        # Row/column labels name cells (ranges), so ticks mark the cell boundaries.
        frame, ticked = style.FRAME_NO_TICKS, style.RANGE_AXIS_WITH_TICKS
        og.apply_layer_format({
            "Dimension": {"Units": 0, "Left": 100 * fr.left / page_w, "Top": 100 * fr.top / style.PAGE_HEIGHT_IN,
                          "Width": 100 * grid_w / page_w, "Height": 100 * grid_h / style.PAGE_HEIGHT_IN},
            "Axes": {
                "X": {
                    "Scale": {"From": 0.5, "To": n_x + 0.5, "Rescale": 0, "MinorTicksCount": 1},
                    "Additional": {"OppositeLine": 1},
                    "Ticks": {"BottomTicks": ticked, "TopTicks": frame},
                    "Labels": {"BottomLabels": {"Show": 1, "Type": 1, "DatasetName": "VM1.sub(x)",
                                                "Angle": L["x_label_angle"], "YOffset": L["x_label_offset"]},
                               "TopLabels": {"Show": 0}},
                    "Titles": {"BottomTitle": {"Show": 0}},
                },
                "Y": {
                    "Scale": {"From": 0.5, "To": n_y + 0.5, "Rescale": 0, "MinorTicksCount": 1},
                    "Reverse": 0,  # first row at the bottom
                    "Additional": {"OppositeLine": 1},
                    "Ticks": {"LeftTicks": ticked, "RightTicks": frame},
                    "Titles": {"LeftTitle": {"Show": 0}},
                    "Labels": {"LeftLabels": {"XOffset": L["y_label_offset"]}},
                },
            },
        })
        og.lt(f"layer.factor = 1; "
              f"layer.x.label.font = {face}; "
              f"layer.y.label.font = {face};")
        layout.y_title(og, Y_TITLE, fr.middle)

        # Color scale: labels use the custom format only once automatic display is off; its
        # own title sits on top, so the side title is a separate text object.
        og.apply_object_format("Spectrum1", {
            "Extends": {"LabelsDisplayAuto": 0},
            "Layout": {"Thickness": L["cbar_thickness"]},
            "DimAxes": {"DimAxis2": {"NewAxes": {"NewAxis1": {
                "Line": {"Width": 1},
                "Ticks": {"MajorTicks": {"Length": 4}},
                "Labels": {"MajorLabels": {"NumericFormat": 5, "CustomFormat": ".2",
                                           "Font": {"Face": face, "Size": style.TICK_LABEL_PT},
                                           "YOffset": L["cbar_label_offset"]}},
                "Title": {"Show": 0},
            }}}},
        })
        og.lt(f"Spectrum1.dx = 1; Spectrum1.x = {fr.ax_x(cbar_left) + 0.5};")  # length set after the legend
        style.add_text(og, "CBTitle", CBAR_TITLE, size=style.AXIS_TITLE_PT, rotate=90, center=True, line_space=-30)
        og.lt(f"CBTitle.x = {fr.ax_x(cbar_left + L['cbar_title_dx'])};")

        # Legend top-left; the heatmap must be the active plot or the legend frames a hatch entry in red.
        og.lt("layer.plot = 1; doc -uw;")
        style.legend_top_left(og, layout.EDGE_PAD)
        og.lt("__lb = (legend.top + legend.height) / page.resx;")
        if abs(og.get_num("legend.left") - round(layout.EDGE_PAD * og.get_num("page.resx"))) > 2:
            raise OriginError("legend did not move to the top-left corner")

        # Color bar (and its title) span from just below the legend to near the page bottom.
        cbar_top = og.get_num("__lb") + L["legend_gap"] + L["cbar_end_pad"]
        cbar_bottom = style.PAGE_HEIGHT_IN - L["cbar_end_pad"]
        cbar_mid = fr.ax_y((cbar_top + cbar_bottom) / 2)
        og.lt(f"Spectrum1.dy = {fr.ax_y(cbar_top) - fr.ax_y(cbar_bottom)}; Spectrum1.y = {cbar_mid}; "
              f"CBTitle.y = {cbar_mid}; doc -uw;")
        fig.save()


if __name__ == "__main__":
    build(data_dir(__file__))
