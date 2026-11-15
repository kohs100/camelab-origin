"""Toy: grouped bar chart from ONE column plot using subsets (examples/example_grouped_bar.opju).

Rows are ordered cluster by cluster (2k: Sputnik, Coruscant, LooMM; 4k: ...). One column plot
with Subset.Size = 3 draws them as clusters; per-point color/pattern increments come from
custom lists, and the legend references points of that single plot with \\l(1,k).

    uv run python -m origin.figures.toy_grouped_bar
"""

import csv
import os
import sys

from origin import style
from origin.session import Origin, rgb

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DEFAULT_DIR = os.path.join(ROOT, "data", "toy_grouped_bar")

GREEN, BLUE, RED = rgb(0x37, 0xAD, 0x6B), rgb(0x1A, 0x6F, 0xDF), rgb(0xF1, 0x40, 0x40)
INCREMENT_FROM_LIST = 0x20000000  # FillColor value meaning "per point, from FillColorListValues"
PATTERN_FROM_LIST = 65536  # Pattern.Style value meaning "per point, from CustomFillPatternList"
LINE_SHORT_DOT = 6  # line object Style used for the y = 1 reference in the example

LAYOUT = {  # inches (layer Dimension.Units 1 = inch, as the example stores it)
    "layer_left": 0.66, "layer_w": 2.65, "right_pad": 0.03, "edge_pad": 0.01,
    "legend_gap": 0.06,  # legend bottom -> layer top
    # 7 clusters in 2.65 in leave 0.38 in per label; at 45 deg the perpendicular spacing
    # (0.38 * sin 45 = 0.27 in) clears the 16 pt text height, at 30 deg it does not.
    "label_angle": 45, "label_gap": 0.02,
}


def read(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    clusters = list(dict.fromkeys(r["ctx"] for r in rows))
    methods = list(dict.fromkeys(r["method"] for r in rows))
    return clusters, methods, [float(r["speedup"]) for r in rows]


def build(data_dir: str = DEFAULT_DIR) -> None:
    clusters, methods, values = read(os.path.join(data_dir, "grouped_bar.tsv"))
    n_m, n = len(methods), len(values)
    L = LAYOUT
    content_w = L["layer_left"] + L["layer_w"] + L["right_pad"]
    y_to = 3.2

    with Origin() as og:
        book = og.new_book("Bars")
        sh = f"[{book}]Sheet1"
        og.lt(f"win -a {book}; wks.ncols = 3;")
        og.put_columns(sh, [[0] * n, [0] * n, values])
        og.put_text_column(sh, 1, [c for c in clusters for _ in methods])
        og.put_text_column(sh, 2, methods * len(clusters))
        # Label-designated text columns: plotxy then uses the row index as X (<autoX>).
        og.set_col_labels(sh, 1, long_name="Context", designation="L")
        og.set_col_labels(sh, 2, long_name="Method", designation="L")
        og.set_col_labels(sh, 3, long_name="Norm. speedup vs dense", designation="Y")

        og.lt(f"plotxy iy:={sh}!C plot:=203 ogl:=[<new>];")
        graph = og.get_str("%H")
        og.apply_plot_format({
            "Subset": {"Size": n_m, "Gap": 15},  # clusters of n_m rows, 15% gap between them
            "Spacing": {"Gap": 20},
            "CustomColorList": {"Enable": 1},
            "Pattern": {
                "Border": {"Color": 0, "Width": 1},
                "Fill": {
                    "FillColor": INCREMENT_FROM_LIST,
                    "FillColorListValues": [GREEN, BLUE, RED],
                    "Pattern": {"Style": PATTERN_FROM_LIST, "PatternColor": 0, "Width": style.HATCH_LINE_WIDTH},
                    "CustomFillPatternList": {"Enable": 1, "PatternValues": [1, 4, 7]},
                },
            },
        })

        # Legend first: its width can set the page width. Entries are data points 1..3 of
        # plot 1, drawn with their per-point increment styles.
        og.lt("layer.factor = 1; legendupdate dest:=layer update:=reconstruct;")
        entries = " ".join(f"\\l(1,{k + 1}){m}" if k else f"\\l(1){m}" for k, m in enumerate(methods))
        og.lt(f'legend.text$ = "{entries}";')
        style.style_legend(og)
        og.lt("doc -uw; __lw = legend.width / page.resx; __lh = legend.height / page.resy;")
        legend_w, legend_h = og.get_num("__lw"), og.get_num("__lh")
        page_w = max(content_w, legend_w + 2 * L["edge_pad"])
        style.set_page_size(og, page_w)

        # Cluster names: rotated text objects; measure them to size the layer's bottom margin.
        face = style.font_index(og)
        labels = []
        for k, name in enumerate(clusters):
            obj = f"XL{k}"
            og.lt(f'label -s -n {obj} "{name}"; {obj}.rotate = {L["label_angle"]}; '
                  f"{obj}.font = {face}; {obj}.fsize = {style.TICK_LABEL_PT};")
            labels.append(obj)
        og.lt("doc -uw;")
        label_h = max(og.get_num(f"{o}.height") for o in labels) / og.get_num("page.resy")

        layer_top = L["edge_pad"] + legend_h + L["legend_gap"]
        layer_h = style.PAGE_HEIGHT_IN - layer_top - L["label_gap"] - label_h - L["edge_pad"]
        x_to = n + 0.5
        og.apply_layer_format({
            "Dimension": {"Units": 1, "Left": L["layer_left"], "Top": layer_top,
                          "Width": L["layer_w"], "Height": layer_h},
            "Axes": {
                "X": {
                    # Major ticks on cluster boundaries; cluster names are text objects.
                    "Scale": {"From": 0.5, "To": x_to, "Rescale": 0, "IncrementBy": 0, "Value": n_m,
                              "FirstTickPosition": 0.5},
                    "Ticks": {"BottomTicks": {**style.AXIS_WITH_TICKS, "Minor": style.TICKS_NONE},
                              "TopTicks": style.FRAME_NO_TICKS},
                    "Labels": {"BottomLabels": {"Show": 0}},
                    "Titles": {"BottomTitle": {"Show": 0}},
                },
                "Y": {
                    "Scale": {"From": 0, "To": y_to, "Rescale": 0, "Value": 1},
                    "Ticks": {"LeftTicks": style.AXIS_WITH_TICKS, "RightTicks": style.FRAME_NO_TICKS},
                    "Labels": {"LeftLabels": {"XOffset": 25}},
                    "Titles": {"LeftTitle": {"Show": 0}},  # text object YTitle instead
                },
            },
        })
        # Y title as a text object: built-in yl ignores left/x placement once rotated + multi-line.
        og.lt(f'layer.factor = 1; label -s -n YTitle "Norm. Speedup{style.NEWLINE}vs Dense"; '
              f"YTitle.rotate = 90; YTitle.font = {face}; YTitle.fsize = {style.AXIS_TITLE_PT};")
        og.apply_object_format("YTitle", {"Alignment": {"Horizontal": style.ALIGN_CENTER},
                                          "LineSpaceAuto": 0, "LineSpace": -30})
        og.lt("doc -uw; __dx = YTitle.dx;")
        x_per_in = n / L["layer_w"]
        x_edge = 0.5 - (L["layer_left"] - L["edge_pad"]) * x_per_in  # axis X of the page margin
        # Center it on the space below the legend (a two-line 18 pt title is longer than the layer).
        y_per_in = y_to / layer_h
        mid_in = (layer_top - L["legend_gap"] + style.PAGE_HEIGHT_IN) / 2  # inches from page top
        og.place("YTitle", x=x_edge + og.get_num("__dx") / 2, y=y_to - (mid_in - layer_top) * y_per_in)

        # y = 1 reference line in axis coordinates.
        og.lt(f"draw -n RefLine -l {{0.5, 1, {x_to}, 1}};")
        og.apply_object_format("RefLine", {"Style": LINE_SHORT_DOT, "Width": 2, "Color": 0})

        # Labels: right end just right of the cluster center, top just below the axis.
        gap_y = L["label_gap"] / layer_h * y_to
        for k, obj in enumerate(labels):
            center = k * n_m + (n_m + 1) / 2
            og.lt(f"__dx = {obj}.dx; __dy = {obj}.dy;")
            dx, dy = og.get_num("__dx"), og.get_num("__dy")
            og.place(obj, x=center + 0.45 - dx / 2, y=-gap_y - dy / 2)

        # Legend in the top-left corner (page pixels).
        pad_px = round(L["edge_pad"] * og.get_num("page.resx"))
        place = f"legend.left = {pad_px}; legend.top = {pad_px}; doc -uw;"
        og.lt(f"doc -uw; legend.attach = 2; {place} {place}")

        og.export_graph(graph, os.path.join(data_dir, "grouped_bar_origin.png"), width_px=round(page_w * 300))
        og.save_project(os.path.join(data_dir, "grouped_bar.opju"))


if __name__ == "__main__":
    build(*sys.argv[1:])
