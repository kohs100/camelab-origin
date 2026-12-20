"""Template: correlation scatter, one series per group, series named by bold colored text in
the plot instead of a legend (examples/example_correlation_scatter.opju).

Each series gets its own X/Y column pair. Symbol size/shape/color set on the layer's group
(Groups.Group1.Increment / Symbol) don't take, so the plots are ungrouped and formatted one by
one; different shapes keep series apart in the grayscale render.
First used for data/24_cov_scatter/build.py.

Copy to data/<NN_name>/build.py and edit the CONFIG block and read().
Run on the toy data:  uv run python templates/scatter.py data/toy_scatter
"""

from origin import charts, layout, style
from origin.figure import Col, Figure, data_dir

# --- CONFIG ------------------------------------------------------------------------
STEM = "scatter"
X_COL, Y_COL, SERIES_COL = "cov", "speedup", "model"
# (TSV value, label text, color, symbol shape (1 square, 2 circle, 3 up triangle),
#  label top-left in axis units)
SERIES = [
    ("Q2.5-70B", "Q2.5-70B", style.GRAY, 2, (0.05, 5.5)),
    ("L3.1-70B", "L3.1-70B", style.RED, 3, (0.9, 2.3)),
]
X_TITLE = "Coeff. of Variation"
Y_TITLE = "Speedup"
X_FROM, X_TO, X_STEP = 0, 2, 0.8
Y_FROM, Y_TO, Y_STEP, Y_FIRST_TICK = 1, 6.5, 2, 2
SYMBOL_SIZE = 3
LAYER_LEFT, LAYER_W, RIGHT_PAD = 0.5, 2.2, 0.16  # half of the last X label sticks out
TOP_PAD = 0.1  # no legend: room for the top Y tick label
BOTTOM_ROOM = 0.47  # in below the frame: tick labels + X title
X_LABEL_OFFSET = 35  # pulls the X tick labels toward the axis
X_TITLE_TOP = 0.17  # in; frame bottom -> X title box top


def read(rows):
    """-> [(xs, ys) per series]."""
    return [([float(r[X_COL]) for r in rows if r[SERIES_COL] == s],
             [float(r[Y_COL]) for r in rows if r[SERIES_COL] == s]) for s, *_ in SERIES]


# --- build ---------------------------------------------------------------------------
def build(folder):
    with Figure(folder, STEM) as fig:
        og = fig.og
        data = read(fig.tsv())
        cols = []
        for (xs, ys), s in zip(data, SERIES):
            cols += [Col(xs, X_TITLE, "X"), Col(ys, s[1])]
        sheet = fig.table("Data", cols)
        pairs = ",".join(f"{sheet}!({2 * k + 1},{2 * k + 2})" for k in range(len(SERIES)))
        fig.plot(f"plotxy iy:=({pairs}) plot:={charts.PLOT_SCATTER} ogl:=[<new>];")
        style.set_page_size(og, LAYER_LEFT + LAYER_W + RIGHT_PAD)
        top = layout.EDGE_PAD + TOP_PAD
        fr = style.Frame(LAYER_LEFT, top, LAYER_W, style.PAGE_HEIGHT_IN - top - BOTTOM_ROOM,
                         X_FROM, X_TO, Y_FROM, Y_TO)
        og.apply_layer_format({
            "Dimension": fr.layer_dimension(),
            "Axes": {**charts.value_x_axis(X_FROM, X_TO, X_STEP, label_offset=X_LABEL_OFFSET),
                     **charts.value_y_axis(Y_FROM, Y_TO, Y_STEP, label_offset=15, first_tick=Y_FIRST_TICK)},
        })
        og.lt("layer -gu;")
        for i, s in enumerate(SERIES):
            og.apply_plot_format({"Symbol": {"Size": SYMBOL_SIZE, "Shape": s[3], "Interior": 0,
                                             "EdgeColor": s[2], "FillColor": s[2]}}, plot=i)
        og.lt("layer.factor = 1; label -r Legend; doc -uw;")
        layout.y_title(og, Y_TITLE, fr.middle)
        layout.x_title(og, X_TITLE, fr.left + fr.width / 2, fr.bottom + X_TITLE_TOP)
        for k, (_, name, color, _, (x, y)) in enumerate(SERIES):
            style.add_text(og, f"Name{k}", name, bold=True, color=color)
            layout.place_in(og, f"Name{k}", fr.page_x(x), fr.page_y(y))
        fig.save()


if __name__ == "__main__":
    build(data_dir(__file__))
