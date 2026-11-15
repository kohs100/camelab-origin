"""Template: grouped + stacked columns with a split, phase titles and arrowed notes
(examples/example_grouped_stacked.opju, example_breakdown.opju).

Several Y columns plotted as one grouped column plot; the layer's Stack.Offset = 1 stacks them
cumulatively and the group increment lists (layer tree) color them. Empty spacer rows separate
two phases; an X axis break hides that space and a dashed line marks the split. On a broken
axis, axis-unit x inside the hidden region snaps, so labels are placed in page inches through
page_in() below.

Copy to data/<NN_name>/build.py and edit the CONFIG block and read().
Run on the toy data:  uv run python templates/grouped_stacked.py data/toy_grouped_stacked
"""

import math

from origin import charts, layout, style
from origin.figure import Col, Figure, data_dir, unique

# --- CONFIG ------------------------------------------------------------------------
STEM = "breakdown"
COMPONENTS = [  # (TSV column, legend name, fill color, pattern), bottom of the stack first
    ("sparse", "Sparse", style.GREEN, charts.HATCH_NONE),
    ("dense", "Dense", style.WHITE, 3),  # 3 = sparse "/"
    ("attention", "Attention", style.WHITE, 6),  # 6 = sparse "\"
    ("others", "Others", style.BLACK, charts.HATCH_NONE),
    ("overhead", "Overhead", style.RED, charts.HATCH_NONE),
]
LEGEND_ORDER = [5, 4, 3, 2, 1]  # plot numbers, top of the stack first
PER_CLUSTER = 2  # bars per cluster (configs)
N_SPACER = 2  # empty rows between the phases (hidden by the break)
Y_TITLE = f"E2E Latency{style.NEWLINE}Breakdown"
Y_FROM, Y_TO, Y_STEP = 0, 1.75, 1
LAYER_LEFT, LAYER_W, RIGHT_PAD = 0.64, 2.49, 0.03
LABEL_ANGLE = 30
LABEL_RIGHT = 0.4  # rotated labels end this many bars right of the cluster center
NOTE_Y = 1.25  # height of the arrowed notes


def read(rows):
    """-> (phases, table rows (label, values) incl. spacer rows, clusters per phase)."""
    phases = unique(r["phase"] for r in rows)
    table = []
    for i, ph in enumerate(phases):
        if i:
            table += [("", [math.nan] * len(COMPONENTS))] * N_SPACER
        table += [(r["model"], [float(r[c[0]]) for c in COMPONENTS]) for r in rows if r["phase"] == ph]
    per_phase = sum(r["phase"] == phases[0] for r in rows)
    return phases, table, per_phase


# --- build ---------------------------------------------------------------------------
def build(folder):
    with Figure(folder, STEM) as fig:
        og = fig.og
        phases, table, per_phase = read(fig.tsv())
        n = len(table)
        sheet = fig.table("Data", [Col([m for m, _ in table], "Model", "X")]  # text X: x = row
                          + [Col([v[k] for _, v in table], c[1]) for k, c in enumerate(COMPONENTS)])
        # "(2:6)" without the X column is read as X, Y, error...; always pass the X column.
        fig.plot(f"plotxy iy:={sheet}!(1,2:{1 + len(COMPONENTS)}) plot:={charts.PLOT_COLUMN} ogl:=[<new>];")
        charts.set_group_line_widths(og, len(COMPONENTS))  # before group_bars(): regrouping resets increments
        names = [COMPONENTS[p - 1][1] for p in LEGEND_ORDER]
        # Keep the page as narrow as the plot: wrap the legend to the plot's width.
        legend_w, legend_h, _ = layout.fit_legend(og, layout.legend_plots(names, LEGEND_ORDER),
                                                  max_w=LAYER_LEFT + LAYER_W + RIGHT_PAD - 2 * layout.EDGE_PAD)

        n_clusters = per_phase // PER_CLUSTER
        cluster_rows = [k * PER_CLUSTER + (N_SPACER if k >= n_clusters else 0) for k in range(len(phases) * n_clusters)]
        labels, label_h = layout.x_labels(og, [table[r][0] for r in cluster_rows], LABEL_ANGLE)
        label0_w, _ = layout.size_in(og, labels[0])

        brk_from, brk_to = per_phase + 0.65, per_phase + N_SPACER + 0.35
        # Tilted labels hang left of their cluster; move the frame right until the first fits.
        first_end = (1.5 + LABEL_RIGHT - 0.5) / (brk_from - 0.5) * LAYER_W / 2
        layer_left = max(LAYER_LEFT, layout.EDGE_PAD + label0_w - first_end)
        layout.fit_page(og, layer_left + LAYER_W + RIGHT_PAD, legend_w)
        top, height = layout.frame_below_legend(legend_h, layout.below_axis() + label_h + layout.EDGE_PAD)
        fr = style.Frame(layer_left, top, LAYER_W, height, 0.5, n + 0.5, Y_FROM, Y_TO)
        x_axis = charts.cluster_x_axis(n, PER_CLUSTER)
        x_axis["X"].update({"BreakCount": 1, "BreakSize": 0, "Breaks": {"Break1": {
            "RegionFrom": brk_from, "RegionTo": brk_to, "Position": 50, "Space": 0,
            "ScaleInc": PER_CLUSTER, "FirstTickPosition": brk_to + 0.15}}})
        og.apply_layer_format({
            "Dimension": fr.layer_dimension(),
            **charts.group_bars([c[2] for c in COMPONENTS], [c[3] for c in COMPONENTS], PER_CLUSTER, stack=True),
            "Axes": {**x_axis, **charts.value_y_axis(Y_FROM, Y_TO, Y_STEP, label_offset=15, minor=0)},
        })
        og.lt("layer.factor = 1; doc -uw;")
        layout.y_title(og, Y_TITLE, fr.middle)

        # The break maps [0.5, brk_from] to the left half of the frame, [brk_to, n + 0.5] to the right.
        def page_in(x):
            if x <= brk_from:
                return fr.left + (x - 0.5) / (brk_from - 0.5) * fr.width / 2
            return fr.left + fr.width / 2 + (x - brk_to) / (n + 0.5 - brk_to) * fr.width / 2

        anchors = [page_in(r + (PER_CLUSTER + 1) / 2 + LABEL_RIGHT) for r in cluster_rows]
        layout.place_x_labels(og, labels, anchors, fr.bottom + layout.below_axis(), LABEL_ANGLE)

        # Phase split at the break, bold phase titles at the top of each half.
        layout.split_line(og, brk_from, Y_FROM, Y_TO)
        for k, ph in enumerate(phases):
            style.add_text(og, f"Phase{k}", ph, bold=True)
            og.lt(f"__dy = Phase{k}.dy;")
            x = (per_phase + 1) / 2 + k * (per_phase + N_SPACER)
            og.place(f"Phase{k}", x=x, y=Y_TO - fr.dy(0.02) - og.get_num("__dy") / 2)

        # Arrowed notes on the first Training cluster: text beside the arrow's tail (page in),
        # arrows in axis units; tails stay outside the hidden region.
        first = per_phase + N_SPACER + 1
        for name, bar, tail_x, side in (("cuBLAS", first, brk_from - 0.4, -1), ("LooMM", first + 1, first + 1.6, 1)):
            obj = f"Note{name}"
            style.add_text(og, obj, name, size=14, bold=True)
            w, h = layout.size_in(og, obj)
            layout.place_in(og, obj, page_in(tail_x) - (w if side < 0 else 0), fr.page_y(NOTE_Y) - h / 2)
            layout.line(og, f"Arr{name}", tail_x - 0.15 * side, NOTE_Y - 0.03, bar + 0.15 * side, 1.03, arrow=True)

        style.legend_top_left(og, layout.EDGE_PAD)
        fig.save()


if __name__ == "__main__":
    build(data_dir(__file__))
