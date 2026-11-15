"""Toy: three stacked panels sharing X (examples/example_stacked_timeline_filled.opju).

Panels are layers 2 and 3 LINKED to layer 1 (Link.LinkTo = 1, X axis linked) and sized in
% of the linked layer (Dimension.Units 6: Top 100 / 200 = directly below). Each panel is a
group of filled line plots (Groups.Group1.Line.LineFillArea = 1, fill colors from
Increment.BackgroundColor). Panel names are boxed text objects inside the top-right corner.

    uv run python -m origin.figures.toy_panels
"""

import csv
import os
import sys

from origin import style
from origin.session import Origin, rgb

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DEFAULT_DIR = os.path.join(ROOT, "data", "toy_panels")

ENGINES = [("tc", "TC", rgb(0, 0, 0)), ("cuda", "CUDA", rgb(0x37, 0xAD, 0x6B)),
           ("overhead", "Overhead", rgb(0xF1, 0x40, 0x40))]
FILL_TO_BOTTOM = 1  # Line.LineFillArea
LAYOUT = {"layer_left": 0.9, "layer_w": 1.9, "right_pad": 0.2, "edge_pad": 0.01, "legend_gap": 0.06,
          "x_room": 0.5, "x_label_h": 0.2, "box_pad": 0.03}


def build(data_dir: str = DEFAULT_DIR) -> None:
    with open(os.path.join(data_dir, "utilization.tsv"), newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    variants = list(dict.fromkeys(r["variant"] for r in rows))
    t = [float(r["t_us"]) for r in rows if r["variant"] == variants[0]]
    L = LAYOUT
    x_to, y_to = 900, 110

    with Origin() as og:
        book = og.new_book("Util")
        sh = f"[{book}]Sheet1"
        ncol = 1 + len(variants) * len(ENGINES)
        og.lt(f"win -a {book}; wks.ncols = {ncol};")
        cols = [t]
        for v in variants:
            cols += [[float(r[e]) for r in rows if r["variant"] == v] for e, _, _ in ENGINES]
        og.put_columns(sh, cols)
        og.set_col_labels(sh, 1, long_name="Time", units="us", designation="X")
        for i, v in enumerate(variants):
            for j, (_, name, _) in enumerate(ENGINES):
                og.set_col_labels(sh, 2 + i * len(ENGINES) + j, long_name=name, comments=v)

        # One layer per variant: the first creates the graph, later ones add layers to it.
        for i, v in enumerate(variants):
            first = 2 + i * len(ENGINES)
            target = "[<new>]" if i == 0 else "<new>"  # "<new>" = new layer in the active graph
            og.lt(f"plotxy iy:={sh}!(1,{first}:{first + len(ENGINES) - 1}) plot:=200 ogl:={target};")
            if i == 0:
                graph = og.get_str("%H")

        og.activate(graph, 1)
        legend_w, legend_h = style.build_legend(og, " ".join(f"\\l({k + 1}){e[1]}" for k, e in enumerate(ENGINES)))
        page_w = max(L["layer_left"] + L["layer_w"] + L["right_pad"], legend_w + 2 * L["edge_pad"])
        style.set_page_size(og, page_w)
        top = L["edge_pad"] + legend_h + L["legend_gap"]
        panel_h = (style.PAGE_HEIGHT_IN - top - L["x_room"]) / len(variants)

        for i, v in enumerate(variants):
            og.activate(graph, i + 1)
            last = i == len(variants) - 1
            dim = ({"Units": 1, "Left": L["layer_left"], "Top": top, "Width": L["layer_w"], "Height": panel_h}
                   if i == 0 else {"Units": 6, "Left": 0, "Top": 100 * i, "Width": 100, "Height": 100})
            fmt = {
                "Dimension": dim,

                "Axes": {
                    "X": {"Scale": {"From": 0, "To": x_to, "Rescale": 0, "Value": 200},
                          "Grids": {"VerticalMajorGrids": {"Show": 1, "Color": 19, "Style": 2}},
                          "Ticks": {"BottomTicks": style.AXIS_WITH_TICKS if last else style.FRAME_NO_TICKS,
                                    "TopTicks": style.FRAME_NO_TICKS},
                          "Labels": {"BottomLabels": {"Show": int(last), "YOffset": 25, "Font": {"Size": style.TICK_LABEL_PT}}},
                          "Titles": {"BottomTitle": {"Show": 0}}},  # text object XTitle below
                    "Y": {"Scale": {"From": 0, "To": y_to, "Rescale": 0, "Value": 50},
                          "Ticks": {"LeftTicks": style.AXIS_WITH_TICKS, "RightTicks": style.FRAME_NO_TICKS},
                          "Labels": {"LeftLabels": {"XOffset": 20, "Font": {"Size": style.TICK_LABEL_PT}}},
                          # Upper panels: a special tick at 0 without a label, so their "0"
                          # doesn't collide with the "100" of the panel below (as in the example).
                          **({} if last else {"Specials": {"LeftSpecials": {
                              "SpecialCount": 1,
                              "Specials": {"Special1": {"Type": 19, "Value": 0, "EnableLabel": 0}}}}}),
                          "Titles": {"LeftTitle": {"Show": 0}}},
                },
            }
            if i:
                fmt["Link"] = {"LinkTo": 1, "XAxisLink": 1, "YAxisLink": 0}
            og.apply_layer_format(fmt)
            # A plotxy group only increments line color (Groups.Group1.Increment.Nester = [0]);
            # the fill-color list is ignored and Nester can't be changed via ApplyFormat.
            # So ungroup and give each plot its own line + fill color.
            og.lt("layer -gu; doc -uw;")
            for j, (_, _, color) in enumerate(ENGINES):
                og.apply_plot_format({
                    "Line": {"Connect": 1, "Width": 1, "Color": color, "LineFillArea": FILL_TO_BOTTOM},
                    "Patterns": {"Above": {"Fill": {"FillColor": color}}},
                }, plot=j)
            og.lt("layer.factor = 1; doc -uw;")
            if i:  # layers added with ogl:=<new> get their own legend
                og.lt("label -r legend; doc -uw;")

            # Panel name: boxed, white-filled, in the top-right corner.
            name = f"Panel{i}"
            style.add_text(og, name, v)
            og.apply_object_format(name, {"Background": {
                "Border": {"Color": 0, "Width": 1}, "Fill": {"Color": rgb(255, 255, 255)},
                "Dimension": {"Left": 0, "Top": 0, "Right": 0, "Bottom": 0}}})
            og.lt(f"doc -uw; __dx = {name}.dx; __dy = {name}.dy;")
            fr = style.Frame(L["layer_left"], top + i * panel_h, L["layer_w"], panel_h, 0, x_to, 0, y_to)
            og.place(name, x=x_to - L["box_pad"] / L["layer_w"] * x_to - og.get_num("__dx") / 2,
                     y=y_to - fr.dy(L["box_pad"]) - og.get_num("__dy") / 2, tol=1)

        # X title under the bottom panel's tick labels (page px; the built-in title of a
        # layer added with ogl:=<new> landed well below its labels).
        res = og.get_num("page.resx")
        style.add_text(og, "XTitle", "Time (us)", size=style.AXIS_TITLE_PT)
        og.lt("__w = XTitle.width;")
        frame_bottom = top + len(variants) * panel_h
        og.place("XTitle", left=round((L["layer_left"] + L["layer_w"] / 2) * res - og.get_num("__w") / 2),
                 top=round((frame_bottom + L["x_label_h"]) * res))

        # One Y title for the stack, centered on it (layer 1 coordinates).
        og.activate(graph, 1)
        fr1 = style.Frame(L["layer_left"], top, L["layer_w"], panel_h, 0, x_to, 0, y_to)
        style.add_text(og, "YTitle", f"Per-engine{style.NEWLINE}Utilization (%)", size=style.AXIS_TITLE_PT,
                       rotate=90, center=True, line_space=-30)
        og.lt("__dx = YTitle.dx;")
        og.place("YTitle", x=fr1.ax_x(L["edge_pad"]) + og.get_num("__dx") / 2,
                 y=fr1.ax_y(top + len(variants) * panel_h / 2), tol=1)
        style.legend_top_left(og, L["edge_pad"])
        og.export_graph(graph, os.path.join(data_dir, "utilization_origin.png"), width_px=round(page_w * 300))
        og.save_project(os.path.join(data_dir, "utilization.opju"))


if __name__ == "__main__":
    build(*sys.argv[1:])
