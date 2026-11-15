"""Toy: grouped + stacked columns with annotations (examples/example_grouped_stacked.opju).

Five Y columns plotted as one grouped column plot; the layer's Stack.Offset = 1 stacks them
cumulatively. Group-level settings (increment color/pattern lists, Subset.Size = 2 pairs,
gaps) live in the LAYER tree under Groups.Group1. Two empty spacer rows separate the
Inference and Training halves; an X axis break hides most of that space and a dashed line
marks the split.

    uv run python -m origin.figures.toy_grouped_stacked
"""

import csv
import os
import sys

from origin import style
from origin.session import Origin, rgb

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DEFAULT_DIR = os.path.join(ROOT, "data", "toy_grouped_stacked")

COMPONENTS = [  # (TSV column, legend name, fill color, pattern style), bottom to top
    ("sparse", "Sparse", rgb(0x37, 0xAD, 0x6B), 0),
    ("dense", "Dense", rgb(255, 255, 255), 3),
    ("attention", "Attention", rgb(255, 255, 255), 6),
    ("others", "Others", rgb(0, 0, 0), 0),
    ("overhead", "Overhead", rgb(0xF1, 0x40, 0x40), 0),
]
N_SPACER = 2
LINE_DASH = 5
ARROW_HEAD = 1  # Arrow.End.Style
NOTE_Y = 1.25
LABEL_RIGHT = 0.4  # label's right end, in X units right of its pair center

LAYOUT = {"layer_left": 0.64, "layer_w": 2.49, "right_pad": 0.03, "edge_pad": 0.01,
          "legend_gap": 0.06, "label_angle": 30, "label_gap": 0.02}


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def build(data_dir: str = DEFAULT_DIR) -> None:
    rows = read(os.path.join(data_dir, "breakdown.tsv"))
    phases = list(dict.fromkeys(r["phase"] for r in rows))
    nan = float("nan")
    table = []  # (model label, values) incl. spacer rows between phases
    for i, ph in enumerate(phases):
        if i:
            table += [("", [nan] * len(COMPONENTS))] * N_SPACER
        table += [(r["model"], [float(r[c[0]]) for c in COMPONENTS]) for r in rows if r["phase"] == ph]
    n = len(table)
    per_phase = sum(r["phase"] == phases[0] for r in rows)
    L = LAYOUT
    y_to = 1.75

    with Origin() as og:
        book = og.new_book("Breakdown")
        sh = f"[{book}]Sheet1"
        og.lt(f"win -a {book}; wks.ncols = {1 + len(COMPONENTS)};")
        og.put_columns(sh, [[0] * n] + [[v[k] for _, v in table] for k in range(len(COMPONENTS))])
        og.put_text_column(sh, 1, [m for m, _ in table])
        og.set_col_labels(sh, 1, long_name="Model", designation="X")  # text X -> categorical, x = row
        for k, (_, name, _, _) in enumerate(COMPONENTS, start=2):
            og.set_col_labels(sh, k, long_name=name, designation="Y")

        # "(2:6)" without an X column is read as X, Y, error... columns; always pass the X column.
        og.lt(f"plotxy iy:={sh}!(1,2:{1 + len(COMPONENTS)}) plot:=203 ogl:=[<new>];")
        graph = og.get_str("%H")
        legend = (" ".join(f"\\l({k}){COMPONENTS[k - 1][1]}" for k in (5, 4)) + style.NEWLINE
                  + " ".join(f"\\l({k}){COMPONENTS[k - 1][1]}" for k in (3, 2, 1)))  # top of stack first
        legend_w, legend_h = style.build_legend(og, legend)

        labels = []
        for k in range(len(phases) * per_phase // 2):
            model = table[k * 2 + (N_SPACER if k >= per_phase // 2 else 0)][0]
            style.add_text(og, f"XL{k}", model, rotate=L["label_angle"])
            labels.append(f"XL{k}")
        res = og.get_num("page.resx")
        label_h = max(og.get_num(f"{o}.height") for o in labels) / res
        label0_w = og.get_num(f"{labels[0]}.width") / res

        brk_from, brk_to = per_phase + 0.65, per_phase + N_SPACER + 0.35
        # Tilted labels hang left of their pair; move the frame right until the first fits.
        first_end = (1.5 + LABEL_RIGHT - 0.5) / (brk_from - 0.5) * L["layer_w"] / 2  # in from frame left
        layer_left = max(L["layer_left"], L["edge_pad"] + label0_w - first_end)
        page_w = max(layer_left + L["layer_w"] + L["right_pad"], legend_w + 2 * L["edge_pad"])
        style.set_page_size(og, page_w)
        top = L["edge_pad"] + legend_h + L["legend_gap"]
        fr = style.Frame(layer_left, top, L["layer_w"],
                         style.PAGE_HEIGHT_IN - top - L["label_gap"] - label_h - L["edge_pad"],
                         0.5, n + 0.5, 0, y_to)
        og.apply_layer_format({
            "Dimension": fr.layer_dimension(),
            "Stack": {"Offset": 1},  # cumulative stacking of the grouped columns
            "Groups": {"Group1": {
                "Increment": {"BackgroundColor": [c[2] for c in COMPONENTS],
                              "BorderColor": [style.BLACK] * len(COMPONENTS),
                              "PatternStyle": [c[3] for c in COMPONENTS]},
                "Pattern": {"Border": {"Width": 1}, "Fill": {"Pattern": {"Width": style.HATCH_LINE_WIDTH}}},
                "Spacing": {"Gap": 10},
                "Subset": {"Size": 2, "Gap": 15},
            }},
            "Axes": {
                "X": {
                    "Scale": {"From": 0.5, "To": n + 0.5, "Rescale": 0, "Value": 2, "FirstTickPosition": 0.5},
                    "BreakCount": 1, "BreakSize": 0,
                    "Breaks": {"Break1": {"RegionFrom": brk_from, "RegionTo": brk_to, "Position": 50,
                                          "Space": 0, "ScaleInc": 2, "FirstTickPosition": brk_to + 0.15}},
                    "Ticks": {"BottomTicks": {**style.AXIS_WITH_TICKS, "Minor": style.TICKS_NONE},
                              "TopTicks": style.FRAME_NO_TICKS},
                    "Labels": {"BottomLabels": {"Show": 0}},
                    "Titles": {"BottomTitle": {"Show": 0}},
                },
                "Y": {
                    "Scale": {"From": 0, "To": y_to, "Rescale": 0, "Value": 1},
                    "Ticks": {"LeftTicks": style.AXIS_WITH_TICKS, "RightTicks": style.FRAME_NO_TICKS},
                    "Labels": {"LeftLabels": {"XOffset": 15}},
                    "Titles": {"LeftTitle": {"Show": 0}},
                },
            },
        })
        og.lt("layer.factor = 1; doc -uw;")

        style.add_text(og, "YTitle", f"E2E Latency{style.NEWLINE}Breakdown", size=style.AXIS_TITLE_PT,
                       rotate=90, center=True, line_space=-30)
        # Page pixels: the broken X axis makes axis-unit x left of the frame meaningless.
        og.lt("__h = YTitle.height;")
        res = og.get_num("page.resx")
        og.place("YTitle", left=round(L["edge_pad"] * res),
                 top=round((fr.top + fr.height / 2) * res - og.get_num("__h") / 2))

        # Pair labels. Object x in axis units cannot fall inside a break's hidden region (it
        # snaps to the region), so place them in page pixels through the break's mapping:
        # [0.5, brk_from] fills the left half of the frame, [brk_to, n + 0.5] the right half.
        def page_in(x):
            if x <= brk_from:
                return fr.left + (x - 0.5) / (brk_from - 0.5) * fr.width / 2
            return fr.left + fr.width / 2 + (x - brk_to) / (n + 0.5 - brk_to) * fr.width / 2

        res = og.get_num("page.resx")
        label_top = round((fr.top + fr.height + L["label_gap"]) * res)
        for k, obj in enumerate(labels):
            center = 2 * k + 1.5 + (N_SPACER if k >= per_phase // 2 else 0)
            og.lt(f"__w = {obj}.width;")
            og.place(obj, left=round(page_in(center + LABEL_RIGHT) * res - og.get_num("__w")), top=label_top)

        # Phase split (at the break, which both halves meet), phase titles, arrowed notes.
        split = brk_from
        og.lt(f"draw -n Split -l {{{split}, 0, {split}, {y_to}}};")
        og.apply_object_format("Split", {"Style": LINE_DASH, "Width": 2, "Color": 0})
        for k, ph in enumerate(phases):
            style.add_text(og, f"Phase{k}", ph, bold=True)
            og.lt(f"__dy = Phase{k}.dy;")
            x = (per_phase + 1) / 2 + k * (per_phase + N_SPACER)
            og.place(f"Phase{k}", x=x, y=y_to - fr.dy(0.02) - og.get_num("__dy") / 2)
        first = per_phase + N_SPACER + 1  # first Training pair: cuBLAS at `first`, LooMM at first + 1
        # Notes: text right/left of its arrow's tail; tails stay outside the hidden region.
        def top_px(y):
            return (fr.top + (y_to - y) / y_to * fr.height) * res

        for name, bar, tail_x, side in (("cuBLAS", first, brk_from - 0.4, -1), ("LooMM", first + 1, first + 1.6, 1)):
            obj = f"Note{name}"
            style.add_text(og, obj, name, size=14, bold=True)
            og.lt(f"__w = {obj}.width; __h = {obj}.height;")
            w, h = og.get_num("__w"), og.get_num("__h")
            left = page_in(tail_x) * res - (w if side < 0 else 0)
            og.place(obj, left=round(left), top=round(top_px(NOTE_Y) - h / 2))
            og.lt(f"draw -n Arr{name} -l {{{tail_x - 0.15 * side}, {NOTE_Y - 0.03}, {bar + 0.15 * side}, 1.03}};")
            og.apply_object_format(f"Arr{name}", {"Width": 2, "Color": 0, "Arrow": {"End": {"Style": ARROW_HEAD}}})

        style.legend_top_left(og, L["edge_pad"])
        og.export_graph(graph, os.path.join(data_dir, "breakdown_origin.png"), width_px=round(page_w * 300))
        og.save_project(os.path.join(data_dir, "breakdown.opju"))


if __name__ == "__main__":
    build(*sys.argv[1:])
