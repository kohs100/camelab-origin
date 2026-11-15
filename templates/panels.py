"""Template: stacked panels sharing X, filled lines (examples/example_stacked_timeline_filled.opju).

Panels 2.. are layers LINKED to layer 1 (Link.LinkTo 1, X axis linked) and sized in % of it
(Dimension.Units 6, Top 100 * i = directly below). A plotxy line group only increments line
color, so each panel is ungrouped and every plot gets its own line + fill color. Panel names
are boxed text in the top-right corner; one Y title spans all panels.

Copy to data/<NN_name>/build.py and edit the CONFIG block and read().
Run on the toy data:  uv run python templates/panels.py data/toy_panels
"""

from origin import charts, layout, style
from origin.figure import Col, Figure, data_dir, unique

# --- CONFIG ------------------------------------------------------------------------
STEM = "utilization"
X_COL, PANEL_COL = "t_us", "variant"
SERIES = [("tc", "TC", style.BLACK), ("cuda", "CUDA", style.GREEN), ("overhead", "Overhead", style.RED)]
X_TITLE, X_FROM, X_TO, X_STEP = "Time (us)", 0, 900, 200
Y_TITLE = f"Per-engine{style.NEWLINE}Utilization (%)"
Y_FROM, Y_TO, Y_STEP = 0, 110, 50
LAYER_LEFT, LAYER_W, RIGHT_PAD = 0.9, 1.9, 0.2
BOTTOM_ROOM = 0.5  # in below the bottom panel: tick labels + X title
X_TITLE_TOP = 0.2  # in; frame bottom -> X title top
BOX_PAD = 0.03  # in; panel name box -> frame corner


def read(rows):
    """-> (panel names, x, {panel: [y per series]})."""
    panels = unique(r[PANEL_COL] for r in rows)
    xs = [float(r[X_COL]) for r in rows if r[PANEL_COL] == panels[0]]
    ys = {p: [[float(r[c]) for r in rows if r[PANEL_COL] == p] for c, _, _ in SERIES] for p in panels}
    return panels, xs, ys


# --- build ---------------------------------------------------------------------------
def build(folder):
    with Figure(folder, STEM) as fig:
        og = fig.og
        panels, xs, ys = read(fig.tsv())
        k = len(SERIES)
        sheet = fig.table("Data", [Col(xs, X_TITLE, "X")]
                          + [Col(y, s[1], comments=p) for p in panels for y, s in zip(ys[p], SERIES)])
        # One layer per panel: [<new>] makes the graph, <new> adds a layer to the active graph.
        for i in range(len(panels)):
            first = 2 + i * k
            cmd = f"plotxy iy:={sheet}!(1,{first}:{first + k - 1}) plot:={charts.PLOT_LINE}"
            if i == 0:
                graph = fig.plot(f"{cmd} ogl:=[<new>];")
            else:
                og.lt(f"{cmd} ogl:=<new>;")

        og.activate(graph, 1)
        legend_w, legend_h, _ = layout.fit_legend(og, layout.legend_plots([s[1] for s in SERIES]))
        layout.fit_page(og, LAYER_LEFT + LAYER_W + RIGHT_PAD, legend_w)
        top, height = layout.frame_below_legend(legend_h, BOTTOM_ROOM)
        panel_h = height / len(panels)

        for i, name in enumerate(panels):
            og.activate(graph, i + 1)
            last = i == len(panels) - 1
            fr = style.Frame(LAYER_LEFT, top + i * panel_h, LAYER_W, panel_h, X_FROM, X_TO, Y_FROM, Y_TO)
            y_axis = charts.value_y_axis(Y_FROM, Y_TO, Y_STEP, label_offset=20, minor=0)
            y_axis["Y"]["Labels"]["LeftLabels"]["Font"] = {"Size": style.TICK_LABEL_PT}
            if not last:  # the "0" would collide with the "100" of the panel below
                y_axis["Y"].update(charts.hide_zero_label())
            x_axis = charts.value_x_axis(X_FROM, X_TO, X_STEP, label_offset=25, grid=True,
                                         show_labels=last, ticks=last)
            x_axis["X"]["Labels"]["BottomLabels"]["Font"] = {"Size": style.TICK_LABEL_PT}
            fmt = {"Dimension": fr.layer_dimension() if i == 0 else
                   {"Units": 6, "Left": 0, "Top": 100 * i, "Width": 100, "Height": 100},
                   "Axes": {**x_axis, **y_axis}}
            if i:
                fmt["Link"] = {"LinkTo": 1, "XAxisLink": 1, "YAxisLink": 0}
            og.apply_layer_format(fmt)
            og.lt("layer -gu; doc -uw;")
            for j, (_, _, color) in enumerate(SERIES):
                og.apply_plot_format({
                    "Line": {"Connect": charts.CONNECT_STRAIGHT, "Width": 1, "Color": color, "LineFillArea": 1},
                    "Patterns": {"Above": {"Fill": {"FillColor": color}}},
                }, plot=j)
            og.lt("layer.factor = 1; doc -uw;")
            if i:  # layers added with ogl:=<new> come with their own legend
                og.lt("label -r legend; doc -uw;")

            box = f"Panel{i}"
            style.add_text(og, box, name)
            og.apply_object_format(box, charts.boxed_text())
            w, _ = layout.size_in(og, box)
            layout.place_in(og, box, fr.left + fr.width - BOX_PAD - w, fr.top + BOX_PAD)

        og.activate(graph, 1)
        bottom = top + height
        layout.x_title(og, X_TITLE, LAYER_LEFT + LAYER_W / 2, bottom + X_TITLE_TOP)
        layout.y_title(og, Y_TITLE, top + height / 2)
        style.legend_top_left(og, layout.EDGE_PAD)
        fig.save()


if __name__ == "__main__":
    build(data_dir(__file__))
