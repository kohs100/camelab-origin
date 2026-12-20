"""Template: grouped bars from ONE column plot (examples/example_grouped_bar.opju,
example_overall_waterfall.opju).

Rows are ordered cluster by cluster; Subset.Size = bars per cluster draws them as clusters,
per-point color/pattern lists color bar k of every cluster alike, and the legend references
points of that single plot (\\l(1,k)). Cluster names are text objects under the axis.

Copy to data/<NN_name>/build.py and edit the CONFIG block and read().
Run on the toy data:  uv run python templates/grouped_bar.py data/toy_grouped_bar
"""

from origin import charts, layout, style
from origin.figure import Col, Figure, data_dir, unique

# --- CONFIG ------------------------------------------------------------------------
STEM = "grouped_bar"  # input <STEM>.tsv, outputs <STEM>.opju / <STEM>_origin.png
COLORS = [style.GREEN, style.BLUE, style.RED]  # bar k of each cluster
PATTERNS = [charts.HATCH_SLASH, charts.HATCH_BACKSLASH, charts.HATCH_CROSS]
Y_TITLE = f"Norm. Speedup{style.NEWLINE}vs Dense"
Y_FROM, Y_TO, Y_STEP = 0, 3.2, 1
REF_Y = 1  # dotted reference line; None for none
LAYER_LEFT = 0.66  # in; room for the Y title and tick labels
LAYER_W = None  # in; None = fill the page width set by the legend
RIGHT_PAD = 0.03
# Tilt the cluster names when they collide: perpendicular spacing (cluster width * sin angle)
# must exceed the 16 pt text height (~0.22 in). 0 = horizontal, centered under the cluster.
LABEL_ANGLE = 45
LABEL_RIGHT = 0.45  # rotated labels end this many bars right of the cluster center


def read(rows):
    """-> (cluster names, series names, values in cluster-major order)."""
    clusters, series = unique(r["ctx"] for r in rows), unique(r["method"] for r in rows)
    values = {(r["ctx"], r["method"]): float(r["speedup"]) for r in rows}
    return clusters, series, [values[c, s] for c in clusters for s in series]


# --- build ---------------------------------------------------------------------------
def build(folder):
    with Figure(folder, STEM) as fig:
        og = fig.og
        clusters, series, values = read(fig.tsv())
        per, n = len(series), len(values)
        sheet = fig.table("Data", [
            Col([c for c in clusters for _ in series], "Cluster", "L"),
            Col(series * len(clusters), "Series", "L"),
            Col(values, "Value"),
        ])
        fig.plot(f"plotxy iy:={sheet}!C plot:={charts.PLOT_COLUMN} ogl:=[<new>];")
        og.apply_plot_format(charts.per_point_bars(COLORS, PATTERNS, per))

        # Legend first: its width can set the page width.
        legend_w, legend_h, _ = layout.fit_legend(og, layout.legend_points(series))
        content_w = LAYER_LEFT + (LAYER_W or 0) + RIGHT_PAD
        page_w = layout.fit_page(og, content_w, legend_w)
        layer_w = LAYER_W or page_w - LAYER_LEFT - RIGHT_PAD

        # Cluster names: measured first, they set the frame's bottom margin.
        labels, label_h = layout.x_labels(og, clusters, LABEL_ANGLE)
        top, height = layout.frame_below_legend(legend_h, layout.below_axis(angle=LABEL_ANGLE) + label_h + layout.EDGE_PAD)
        fr = style.Frame(LAYER_LEFT, top, layer_w, height, 0.5, n + 0.5, Y_FROM, Y_TO)
        og.apply_layer_format({"Dimension": fr.layer_dimension(),
                               "Axes": {**charts.cluster_x_axis(n, per), **charts.value_y_axis(Y_FROM, Y_TO, Y_STEP)}})
        og.lt("layer.factor = 1; doc -uw;")

        # A two-line title longer than the frame is centered on the space below the legend.
        layout.y_title(og, Y_TITLE, (fr.top - layout.LEGEND_GAP + style.PAGE_HEIGHT_IN) / 2)
        if REF_Y is not None:
            layout.ref_line(og, 0.5, n + 0.5, REF_Y)
        centers = [k * per + (per + 1) / 2 for k in range(len(clusters))]
        anchors = [fr.page_x(c + (LABEL_RIGHT if LABEL_ANGLE else 0)) for c in centers]
        layout.place_x_labels(og, labels, anchors, fr.bottom + layout.below_axis(angle=LABEL_ANGLE), LABEL_ANGLE)

        style.legend_top_left(og, layout.EDGE_PAD)
        fig.save()


if __name__ == "__main__":
    build(data_dir(__file__))
