"""Template: step lines over a numeric X with a gray baseline series
(examples/example_timeline_line.opju).

Group line settings (connect mode, width, color list) go into the LAYER tree under
Groups.Group1; the y = 1 baseline is a gray 3 pt line object with a bold gray name.

Copy to data/<NN_name>/build.py and edit the CONFIG block and read().
Run on the toy data:  uv run python templates/timeline_line.py data/toy_timeline_line
"""

from origin import charts, layout, style
from origin.figure import Col, Figure, data_dir

# --- CONFIG ------------------------------------------------------------------------
STEM = "timeline"
X_COL = "step"
SERIES = [("no_cost_fn", "NoCostFn", style.LIGHT_RED), ("cost_fn", "CostFn", style.RED)]
CONNECT = charts.CONNECT_STEP
X_TITLE, X_STEP = "Pruning Step", 25
Y_TITLE = f"Training Speedup{style.NEWLINE}vs Dense"
Y_FROM, Y_TO, Y_STEP, Y_FIRST_TICK = 0.8, 2.4, 1, 1
BASELINE = (1, "Dense")  # (y, name) drawn as a gray series; None for none
LAYER_LEFT, LAYER_W = 0.68, 1.62
RIGHT_PAD = 0.16  # half of the last X tick label sticks out past the frame
BOTTOM_ROOM = 0.47  # in below the frame: tick labels + X title
X_LABEL_OFFSET = 50  # pulls the X tick labels toward the axis
X_TITLE_TOP = 0.17  # in; frame bottom -> X title box top (the box has leading above the text)


def read(rows):
    return [float(r[X_COL]) for r in rows], [[float(r[c]) for r in rows] for c, _, _ in SERIES]


# --- build ---------------------------------------------------------------------------
def build(folder):
    with Figure(folder, STEM) as fig:
        og = fig.og
        xs, ys = read(fig.tsv())
        sheet = fig.table("Data", [Col(xs, X_TITLE, "X")] + [Col(y, s[1]) for y, s in zip(ys, SERIES)])
        fig.plot(f"plotxy iy:={sheet}!(1,2:{1 + len(SERIES)}) plot:={charts.PLOT_LINE} ogl:=[<new>];")

        legend_w, legend_h, _ = layout.fit_legend(og, layout.legend_plots([s[1] for s in SERIES]))
        layout.fit_page(og, LAYER_LEFT + LAYER_W + RIGHT_PAD, legend_w)
        top, height = layout.frame_below_legend(legend_h, BOTTOM_ROOM)
        fr = style.Frame(LAYER_LEFT, top, LAYER_W, height, xs[0], xs[-1], Y_FROM, Y_TO)
        og.apply_layer_format({
            "Dimension": fr.layer_dimension(),
            "Groups": {"Group1": {"Increment": {"LineColor": [c for _, _, c in SERIES]},
                                  "Line": {"Connect": CONNECT, "Width": 3}}},
            "Axes": {**charts.value_x_axis(xs[0], xs[-1], X_STEP, label_offset=X_LABEL_OFFSET),
                     **charts.value_y_axis(Y_FROM, Y_TO, Y_STEP, label_offset=15, first_tick=Y_FIRST_TICK)},
        })
        og.lt("layer.factor = 1; doc -uw;")
        layout.y_title(og, Y_TITLE, fr.middle)
        layout.x_title(og, X_TITLE, fr.left + fr.width / 2, fr.bottom + X_TITLE_TOP)

        if BASELINE:
            y, name = BASELINE
            layout.line(og, "Baseline", xs[0], y, xs[-1], y, width=3, color=style.GRAY)
            style.add_text(og, "BaselineLabel", name, bold=True, color=style.GRAY)
            w, h = layout.size_in(og, "BaselineLabel")
            layout.place_in(og, "BaselineLabel", fr.page_x(xs[-1]) - 0.03 - w, fr.page_y(y) - 0.02 - h)

        style.legend_top_left(og, layout.EDGE_PAD)
        fig.save()


if __name__ == "__main__":
    build(data_dir(__file__))
