"""Toy: step lines over pruning steps with a reference line (examples/example_timeline_line.opju).

Group line settings (connect mode, width, color list) live in the LAYER tree under
Groups.Group1; the y = 1 baseline is a line object plus a bold colored label.

    uv run python -m origin.figures.toy_timeline_line
"""

import csv
import os
import sys

from origin import style
from origin.session import Origin, rgb

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DEFAULT_DIR = os.path.join(ROOT, "data", "toy_timeline_line")

SERIES = [("no_cost_fn", "NoCostFn", rgb(0xF8, 0x9A, 0x9A)), ("cost_fn", "CostFn", rgb(0xF1, 0x40, 0x40))]
GRAY = rgb(0x51, 0x51, 0x51)
CONNECT_STEP = 6  # Line.Connect as stored by the example (step)
# right_pad: half of the last X tick label ("50") sticks out past the frame.
LAYOUT = {"layer_left": 0.68, "layer_w": 1.62, "right_pad": 0.16, "edge_pad": 0.01, "legend_gap": 0.06,
          "x_title_h": 0.24}


def build(data_dir: str = DEFAULT_DIR) -> None:
    with open(os.path.join(data_dir, "timeline.tsv"), newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    steps = [float(r["step"]) for r in rows]
    L = LAYOUT
    y_from, y_to = 0.8, 2.4

    with Origin() as og:
        book = og.new_book("Timeline")
        sh = f"[{book}]Sheet1"
        og.lt(f"win -a {book}; wks.ncols = {1 + len(SERIES)};")
        og.put_columns(sh, [steps] + [[float(r[c]) for r in rows] for c, _, _ in SERIES])
        og.set_col_labels(sh, 1, long_name="Pruning step", designation="X")
        for k, (_, name, _) in enumerate(SERIES, start=2):
            og.set_col_labels(sh, k, long_name=name)
        og.lt(f"plotxy iy:={sh}!(1,2:{1 + len(SERIES)}) plot:=200 ogl:=[<new>];")
        graph = og.get_str("%H")

        legend_w, legend_h = style.build_legend(og, " ".join(f"\\l({k + 1}){s[1]}" for k, s in enumerate(SERIES)))
        page_w = max(L["layer_left"] + L["layer_w"] + L["right_pad"], legend_w + 2 * L["edge_pad"])
        style.set_page_size(og, page_w)
        top = L["edge_pad"] + legend_h + L["legend_gap"]
        # X tick labels (16 pt) + X title (18 pt) below the frame.
        bottom_room = 0.2 + L["x_title_h"] + L["edge_pad"]
        fr = style.Frame(L["layer_left"], top, L["layer_w"], style.PAGE_HEIGHT_IN - top - bottom_room,
                         steps[0], steps[-1], y_from, y_to)

        og.apply_layer_format({
            "Dimension": fr.layer_dimension(),
            "Groups": {"Group1": {
                "Increment": {"LineColor": [c for _, _, c in SERIES]},
                "Line": {"Connect": CONNECT_STEP, "Width": 3},
            }},
            "Axes": {
                "X": {"Scale": {"From": steps[0], "To": steps[-1], "Rescale": 0, "Value": 25},
                      "Ticks": {"BottomTicks": style.AXIS_WITH_TICKS, "TopTicks": style.FRAME_NO_TICKS},
                      "Labels": {"BottomLabels": {"YOffset": 30}},
                      "Titles": {"BottomTitle": {"Show": 1, "Text": "Pruning Step", "Dimension": {"YOffset": -20}}}},
                "Y": {"Scale": {"From": y_from, "To": y_to, "Rescale": 0, "Value": 1, "FirstTickPosition": 1},
                      "Ticks": {"LeftTicks": style.AXIS_WITH_TICKS, "RightTicks": style.FRAME_NO_TICKS},
                      "Labels": {"LeftLabels": {"XOffset": 15}},
                      "Titles": {"LeftTitle": {"Show": 0}}},
            },
        })
        og.lt("layer.factor = 1; doc -uw;")

        style.add_text(og, "YTitle", f"Training Speedup{style.NEWLINE}vs Dense", size=style.AXIS_TITLE_PT,
                       rotate=90, center=True, line_space=-30)
        og.lt("__dx = YTitle.dx;")
        og.place("YTitle", x=fr.ax_x(L["edge_pad"]) + og.get_num("__dx") / 2, y=(y_from + y_to) / 2,
                 tol=0.05)

        # Baseline y = 1 drawn as a line object, labeled at its right end.
        og.lt(f"draw -n Dense -l {{{steps[0]}, 1, {steps[-1]}, 1}};")
        og.apply_object_format("Dense", {"Width": 3, "Color": GRAY})
        style.add_text(og, "DenseLabel", "Dense", bold=True, color=GRAY)
        og.lt("__dx = DenseLabel.dx; __dy = DenseLabel.dy;")
        og.place("DenseLabel", x=steps[-1] - og.get_num("__dx") / 2 - 0.5, y=1 + og.get_num("__dy") / 2 + 0.02,
                 tol=0.05)

        style.legend_top_left(og, L["edge_pad"])
        og.export_graph(graph, os.path.join(data_dir, "timeline_origin.png"), width_px=round(page_w * 300))
        og.save_project(os.path.join(data_dir, "timeline.opju"))


if __name__ == "__main__":
    build(*sys.argv[1:])
