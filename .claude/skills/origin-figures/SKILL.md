---
name: origin-figures
description: Build Origin 2020 (.opju) figures from the data under data/ by driving Origin from Python (OriginExt 1.0.9 + Origin C format trees). Use when asked to make, reproduce, restyle or fix an Origin graph/opju in this repo, or when touching src/origin/, templates/ or a data/*/build.py.
---

# Origin 2020 figures from Python

This repo drives a locally installed **Origin 2020 (9.70)** over COM to turn `data/<NN_name>/` (a reference PNG plus TSV data) into an Origin project (`.opju`) that matches the house style. Everything below was learned by trial; trust it over general Origin knowledge.

Before building or restyling a figure, **read both style docs**:
- `docs/origin_style.md` — numeric specs (canvas, fonts, frame, ticks, legend, hatch).
- `docs/origin_style_aesthetic.md` — layout judgment (full height, compact width, labels hugging the plot, one-line legend top-left, …).

New rules from the user go into those docs (Korean, markdown tables), not into code comments.

## Environment

- `originpro` requires Origin 2021+. The only package that works with Origin 2020 is **`originext==1.0.9`**, which has wheels for cp37/cp38 only, so the project pins **Python 3.8** (`.python-version`, `requires-python = ">=3.8,<3.9"`).
- `uv sync` sets everything up; run code with `uv run python ...` (set `PYTHONPATH=src` if the package isn't installed).
- `examples/*.opju` are figures the user built by hand in the GUI — the ground truth for how a chart type is set up. Before building a chart type for the first time, dump the closest example (see **Learning from examples**) instead of guessing.
- **Graph theme `themes/Paper2.oth`** is the user's system theme (`Origin.ini`: `GraphNewGraph=Paper2 (User)`): 4 pt outward ticks, 16/18 pt fonts, dotted gray Y major grid, legend line spacing −9, gray/red/blue/green color increments. `fig.plot` calls `style.apply_theme(og)` right after creating a graph so other machines get it too. It copies the file into Origin's User Files `Themes/Graph` (never overwriting) and runs `themeApply2g theme:="Paper2"`. Only the theme **name** works: `themeApply2g` with a file path, or `ApplyFormat` of the `.oth` tree, returns success and changes nothing.
  - **Don't set again in code what the theme sets** (measured with `uv run python -m origin.theme_probe <dir>`; rerun it if the theme changes):
    - Layer: every axis's ticks `Major/Minor` out, `Length 4`, `Color` black; tick label `Font.Size 16`; axis title `Font.Size 18`; grid colors/styles (Y major dotted light gray).
    - Legend: `Font.Size 16`, `LineSpaceAuto 0`, `LineSpace −9`, all `Symbol.*` sizes, border black 1 pt, margins 0.
    - **Not** set by the theme, so code keeps them: axis line and tick widths (1.5), tick/frame `Show`/`LineShow`, top/right ticks off, legend font face, everything in plot trees (fills, borders, increments) and text objects (font, size).
  - **The theme only reaches what exists when it is applied.** A legend created later (e.g. on a `Heat_Map` graph, which starts without one) or a layer added later (`ogl:=<new>`) gets Origin's defaults: huge legend font, inward ticks, no grid. Create those first, then apply the theme: `fig.plot(..., theme=False)`, add layers / `legendupdate dest:=layer update:=reconstruct`, then `style.apply_theme(og)` (see `templates/heatmap_hatch.py`, `templates/panels.py`). A legend rebuilt with `legendupdate ... reconstruct` keeps its themed format.
  - Pixel-check templates after touching theme-related code: on this PC new graphs already get Paper2, but late objects (above) still show the difference.

## Code layout: where things go

| Where | What | Git |
|---|---|---|
| `src/origin/` | **Shared logic only**: session, style, layout, chart format builders, figure scaffolding. Anything a second figure could use goes here. | tracked |
| `templates/<kind>.py` | One runnable build script per chart kind, reproducing an example on toy data. Starting points to copy. | tracked |
| `data/<NN_name>/build.py` | **Per-plot script**: a copy of a template with that plot's data reading, colors, labels and layout numbers. | ignored (with the data) |

Rules:
- Never add a figure module under `src/`. A new figure is `data/<NN_name>/build.py`.
- When a per-plot script needs something generic (a new helper, a fix to placement, a new format fragment), put it in `src/origin/` and call it; don't grow private copies in `data/`.
- When a new chart kind appears (no template is close), write the figure, then turn the reusable shape of it into a new `templates/<kind>.py` (on toy data from `origin.toy_data`) so the next figure of that kind starts from it.
- A fix to a template's behavior goes into the template too (and into `src/` if it is generic); copies already in `data/` are left alone unless asked.

## Workflow for a new figure

1. Look at `data/<NN_name>/*.png` (target, if any) and the TSV (data). Data folders are git-ignored; the user supplies them.
2. Copy the closest template → `data/<NN_name>/build.py` (see **Templates**). Edit its docstring, the `CONFIG` block (`STEM` = TSV/output name, colors, patterns, titles, axis ranges, layout inches) and `read()` (TSV columns → the template's shape). Change `build()` only where the plot differs from the template.
3. Run it — no arguments needed, it works on its own folder:
   ```
   uv run python data/<NN_name>/build.py
   ```
   `Figure` arms a 240 s hang watchdog (`faulthandler`, exits the process; a hidden Origin dialog can block COM forever) and always closes Origin.
4. **Always look at the exported PNG** (`Read` the image) after every change; many settings are silently ignored. Compare with the target, iterate.
   Also look at `<stem>_origin_gray.png`, which `export_graph` writes with Origin's own grayscale export (`Image.Export.PagePixel(png, w, h, 8, 0, 1)`; `expGraph` has no gray option). Series must stay distinguishable in gray; if they don't, add hatching rather than more colors.
5. Outputs (`fig.save()`): `data/<NN_name>/<STEM>.opju`, `<STEM>_origin.png` (300 dpi at the page width), `<STEM>_origin_gray.png`; `fig.save(eps=True)` adds `<STEM>.eps`.

Templates run on toy data by passing the folder: `uv run python templates/<kind>.py data/toy_<kind>` (create the toy TSVs with `uv run python -m origin.toy_data`). After changing anything in `src/origin/`, rerun the affected templates and compare their PNGs with the previous ones.

If a run hangs: list `Get-Process Origin64` and kill **only** instances with an empty `MainWindowTitle` (automation). The one with a title is the user's own Origin session — never touch it.

## Learning from examples

```
uv run python -m origin.inspect examples/example_grouped_bar.opju <out_dir>
```
copies the project (the original is never touched), then writes per graph: every format tree (page, each layer, each plot, each object) as XML and as greppable `*.flat.txt` (`Path.To.Node=value`, int blobs decoded), `index.txt` (plots with their data ranges, object names), a PNG render, and `summary.txt` (worksheet columns, designations, first values). Origin C side: `oc/inspect_utils.c`.

`examples/<name>.png` / `<name>_gray.png` are committed renders of each example; refresh them after an example changes with `uv run python -m origin.render examples/*.opju` (opens copies, never modifies the projects).

To find what the user changed on purpose, also dump a default graph of the same plot type made on this machine and diff the flat trees (most nodes are theme defaults). Per-plot settings appear in the plot tree **and** in the layer tree (`Columns.ColumnN.*`); group settings appear in the layer tree under `Groups.GroupN.*`.

What the examples use (reproduced by the templates below):

| Example | Technique |
|---|---|
| grouped_bar, overall_waterfall | ONE column plot, rows ordered cluster by cluster, `Subset.Size` = bars per cluster; per-point fill/pattern lists; legend `\l(1)A \l(1,2)B \l(1,3)C`; cluster names as rotated text objects; dashed `y = 1` line object |
| grouped_stacked, breakdown | grouped columns + layer `Stack.Offset = 1` (cumulative); group increment lists in the layer tree; `Subset.Size = 2`; empty spacer rows hidden by an X axis break (`Space 0`); dashed split line; bold notes with arrows; legend in stack order (top first) |
| timeline_line | line group with `Line.Connect = 6` (step) and width 3; X tick labels shifted with `Labels.BottomLabels.Formula = "x-1"`; baseline line object + bold colored text |
| stacked_timeline_filled | 3 panels = layers 2, 3 linked to layer 1 (`Link.LinkTo 1`, `XAxisLink 1`, `Dimension.Units 6`, `Top 100 / 200`); filled lines; special tick at 0 hides the "0" label of upper panels; boxed panel names |
| correlation_scatter | scatter, symbol size 3, series named by bold colored text in the plot instead of a legend |
| simple_bar | column plot with text X labels from the dataset (`Labels.BottomLabels.Type 1`, `DatasetName`) |

Layout conventions seen in all of them: Y title two lines with `LineSpace −30`; legend above the frame, attached to the layer at a negative position; tick labels pulled toward the axis with `XOffset/YOffset`; colors from `style.GRAY/RED/BLUE/GREEN` (+ light tints for ablation steps). The examples sit at the left of a 7 in wide page; several of them have text overlapping (axis title over tick labels, colliding X labels) — the style docs, not the examples, are the authority on that.

## Templates (`templates/*.py`)

Each template is a complete build script: docstring, `CONFIG` block, `read(rows)`, `build(folder)`, `if __name__ == "__main__": build(data_dir(__file__))`. Toy inputs come from `uv run python -m origin.toy_data` (`data/toy_*/`, each with `target.png` = the example's render).

| Template | Run on | Shows how to |
|---|---|---|
| `grouped_bar.py` | `data/toy_grouped_bar` | clusters from ONE column plot (`charts.per_point_bars`), per-point legend (`layout.legend_points`), measured layout (legend sets page width, labels set bottom margin), rotated or horizontal cluster labels, `y = 1` reference line. Real use: `data/08_waterfall/build.py` |
| `grouped_stacked.py` | `data/toy_grouped_stacked` | stacked groups (`charts.group_bars(stack=True)`), legend in stack order wrapped to the plot width, axis break + page-inch mapping `page_in()` for objects on a broken axis, split line, phase titles, arrowed notes |
| `timeline_line.py` | `data/toy_timeline_line` | line group settings via the layer tree (connect, width, color list), gray baseline series + bold name, X title as text object |
| `panels.py` | `data/toy_panels` | linked panel layers (theme applied after all layers exist), filled lines (ungrouped), hidden "0" on upper panels, boxed panel names, one Y title spanning panels |
| `heatmap_hatch.py` | `data/04_proj_category` | heatmap with text row/col labels, palette, color scale + side title, per-cell hatching with floating columns, off-axis legend keys. Theme applied after the legend is created (the `Heat_Map` graph has none at first) |
| `scatter.py` | `data/toy_scatter` | one X/Y pair per series (`plotxy iy:=([B]S!(1,2),[B]S!(3,4))`), ungrouped plots with per-series symbol color/shape (group increments don't take), series named by bold colored text, no legend. Real use: `data/24_cov_scatter/build.py` |

## Helper API (`src/origin/`)

`figure` — scaffolding of every build script:

| Name | Purpose |
|---|---|
| `data_dir(__file__)` | Working folder: `argv[1]` if given (templates on toy data), else the script's folder |
| `Figure(folder, stem)` | Context manager: hang watchdog + hidden `Origin` (`fig.og`); `fig.dir`, `fig.path(name)` |
| `fig.tsv(name=None)` | Rows of `<stem>.tsv` as dicts. `read_tsv(path)`, `unique(values)` (first-seen order) also exported |
| `fig.table(sheet, [Col(values, name, designation, units=, comments=)], book=None)` | Write a worksheet; first call creates the book, later calls add sheets. String values → text column; ragged columns padded with NaN/"". Returns `"[Book]Sheet"` |
| `fig.plot(command, theme=True)` | Run a plot command that makes a new graph page, apply the house theme, return/remember the page name. `theme=False` when layers or a legend still have to be created; then call `style.apply_theme(og)` yourself |
| `fig.save(graph=None, eps=False)` | PNG + gray PNG at 300 dpi of the page width, optional EPS, `.opju` |

`layout` — legend, page, text, lines (positions in page inches, top from the page top; objects placed in page px, which also works on broken axes):

| Name | Purpose |
|---|---|
| `EDGE_PAD` (0.01) / `LEGEND_GAP` (0.06) / `LABEL_GAP` (0.015) | Page margin / legend → frame gap / axis line → X label ink |
| `below_axis(gap=LABEL_GAP)` | Frame bottom → top of the X label text boxes so the ink sits `gap` below the axis line. Use it both for the bottom margin (`below_axis() + label_h + EDGE_PAD`) and for `place_x_labels(..., fr.bottom + below_axis(), ...)`. Built on `TEXT_INK_TOP` (0.088 in): a rotated 16 pt text box starts that far above its ink (measured at 20/30/45°; zero text margins don't change it). Placing the box top at the axis leaves ~0.1 in of visible gap. **Horizontal labels: pass `angle=0`** (`TEXT_INK_TOP_FLAT` 0.035 in, measured; the rotated value puts them on the axis line) |
| `legend_points(names, plot=1)` / `legend_plots(names, plots=None)` | Entry strings `\l(1)A \l(1,2)B …` / `\l(p)name` |
| `fit_legend(og, entries, max_w=None)` → `(w, h, split)` | Fewest lines that fit `max_w` (default 7 in − margins), order kept, narrowest among equal line counts. Pass `max_w` = plot width to keep a narrow page |
| `legend_text(entries, split)` | Explicit line split |
| `fit_page(og, content_w, legend_w)` → page width | Wider of content and legend + margins; height 2.3 in |
| `frame_below_legend(legend_h, bottom_room)` → `(top, height)` | Frame filling the height between the legend and the room reserved below |
| `y_title(og, text, center_in)` | Rotated title against the left page edge, centered on `center_in`; multi-line → centered lines, −30% spacing. A title longer than the frame: center on the space below the legend `(fr.top - LEGEND_GAP + 2.3) / 2` |
| `x_title(og, text, center_in, top_in)` | Horizontal title (text object) |
| `x_labels(og, names, angle)` → `(objs, max_h)` / `place_x_labels(og, objs, anchors_in, top_in, angle)` | Cluster/category labels: create + measure first (they size the bottom margin), place after the frame exists. Horizontal ones centered on the anchor, rotated ones end at it |
| `size_in(og, obj)` / `place_in(og, obj, left, top)` | Object size / top-left position in inches |
| `line(og, name, x1, y1, x2, y2, line_style, width, color, arrow)` / `ref_line(og, x1, x2, y=1)` / `split_line(og, x, y1, y2)` | Line objects in axis units; reference = black short dot 2 pt, split = black dash 2 pt |
| `text_at(og, name, text, x, y, **add_text_kw)` | Text centered on axis coordinates |

`charts` — format-tree fragments and codes:

| Name | Purpose |
|---|---|
| `HATCH_*`, `HATCHES` | Dense patterns: slash, backslash, cross, horizontal, vertical, grid (`HATCH_NONE` for the reference category) |
| `LINE_SOLID/DASH/SHORT_DOT`, `CONNECT_STRAIGHT/STEP`, `TRANSPARENT`, `PLOT_*` type IDs | Codes |
| `per_point_bars(colors, patterns, per_cluster)` | Plot format: one column plot as clusters with per-point color/pattern lists |
| `set_group_line_widths(og, n_plots, border=1, hatch=1)` | Bar border / hatch widths of a grouped column plot (ungroup → set → regroup). Call before `group_bars` |
| `group_bars(colors, patterns, per_cluster, stack=False)` | Layer format: grouped (optionally stacked) columns via group increment lists |
| `bar_gaps(per_cluster)` | Style-guide gaps: 20 % between bars, 15 % between clusters (grouped bar default) |
| `cluster_x_axis(n_rows, per_cluster)` | X axis: rows at 1..n, major ticks on cluster boundaries, labels off |
| `value_x_axis(...)` / `value_y_axis(y_from, y_to, step, label_offset=25, minor=1)` | Numeric axes with house ticks, built-in titles hidden. Edit the returned dict for extras (breaks, fonts) |
| `hide_zero_label()` / `boxed_text()` | Y-axis special tick hiding "0" / panel-name box format |

`style.Frame(left, top, width, height, x_from, x_to, y_from, y_to)` maps page inches ↔ axis units: `ax_x/ax_y` (inch → axis), `page_x/page_y` (axis → inch; not across an axis break), `dy(inch)`, `top/bottom/middle`, `layer_dimension()`.

`session.Origin` (context manager; hidden Origin; always exits):

| Method | Purpose |
|---|---|
| `lt(script)` | Run LabTalk; raises `OriginError` if Origin returns failure |
| `get_str(expr)` / `get_num(var)` | Read `"%H"`, `"$(@V)"`, `"name$"` / numeric LT variable |
| `new_book(name)` | Create workbook, returns actual short name |
| `put_columns(sheet, cols)` / `put_rows(sheet, rows)` / `get_columns` | Numeric data; `sheet` like `"[Book]Sheet1"`. **OriginExt is column-major** (`PutWorksheet([[col A], [col B]])`) |
| `put_text_column(sheet, col, values)` | Text column (sets format to text, writes cell by cell) |
| `set_col_labels(sheet, col, long_name=, units=, comments=, designation=)` | Header rows; designation X/Y/Z/E/L/N |
| `apply_plot_format(fmt, plot=i)` | Apply partial format tree (nested dict) to data plot *i* (0-based) of the active layer |
| `apply_layer_format(fmt)` / `apply_page_format(fmt)` / `apply_object_format(name, fmt)` | Same for layer, graph page, graph object (`"Legend"`, `"Spectrum1"`, text labels) |
| `save_*_format(path, ...)` | Dump the full tree as XML — **use this to discover node names** |
| `place(obj, tol=0.02, x=, y=, dx=, dy=, left=, top=)` | Position a graph object (axis units / page px): assigns twice and verifies — **use it instead of raw `obj.x = ...`** |
| `activate(page, layer=1)` | `win -a` + active layer |
| `load_oc(path)` | Compile an Origin C file (handled automatically for `oc/format_utils.c`) |
| `save_project(path)` / `export_graph(page, path, width_px=)` | `.opju` via COM `Save` / image via `expGraph` |

`rgb(r, g, b)` → Origin color int. `style.py`: style constants and palette (`GRAY`, `RED`, `BLUE`, `GREEN`, light tints, `WHITE`, `BLACK`), `apply_theme`, `set_page_size`, `style_legend`, `build_legend(og, text) -> (w_in, h_in)`, `legend_top_left(og, pad_in)`, `add_text(og, name, text, size, rotate, bold, center, line_space, color)`, `Frame` (layer box in page inches + axis ranges → `ax_x/ax_y/dy`, `layer_dimension()`), `font_index`, tick dicts (`AXIS_WITH_TICKS`, `RANGE_AXIS_WITH_TICKS`, `FRAME_NO_TICKS`), `NEWLINE`, `ALIGN_CENTER`. `palette.py`: write `.pal` files (e.g. matplotlib Blues) for `palApply`. `inspect.py`: dump existing projects (above). `theme_probe.py`: list what the theme sets (see Environment).

Format-tree dicts accept **lists of ints** for blob nodes (color/pattern increment lists such as `FillColorListValues`, `Increment.BackgroundColor`, `PatternValues`); they are written as base64 int32 arrays like GetFormat stores them.

## Format trees (the main tool)

Plot Details / layer / object properties are edited as **format trees** via Origin C (`oc/format_utils.c`: `GetFormat` / `ApplyFormat`). Pass nested dicts mirroring the tree under `<Root>`, e.g. `{"Pattern": {"Fill": {"FillColor": -4}}}`.

- Hand-built trees need **`UpdateThemeIDs`** before `ApplyFormat`, otherwise ApplyFormat returns success and changes nothing (already done in `format_utils.c`).
- Some stored values are not rendered (see Legend); verify visually.

Known nodes:

| Target | Node | Notes |
|---|---|---|
| Column/bar plot | `Pattern.Fill.FillColor`, `Pattern.Fill.Pattern.{Style,PatternColor,Width}`, `Pattern.Border.{Color,Width}`, `Spacing.Gap` | |
| Heatmap plot | `ColorMap.{Min,Max,MajorLevels,MinorLevels,RescaleMode,Palette}` | `palApply fname:="x.pal"` to load a palette |
| Layer | `Dimension.{Units,Left,Top,Width,Height}` | `Units 0` = % of page |
| Layer axes | `Axes.X/Y.Scale.{From,To,Rescale,MinorTicksCount}`, `Axes.Y.Reverse`, `Axes.X.Additional.OppositeLine` | |
| Axis ticks | `Axes.X.Ticks.BottomTicks / TopTicks`, `Axes.Y.Ticks.LeftTicks / RightTicks` → `{Show,LineShow,Major,Minor,Length,Color,Width}` | |
| Tick labels | `Axes.X.Labels.BottomLabels` → `{Show,Type,DatasetName,Angle,XOffset,YOffset}`; `Axes.Y.Labels.LeftLabels` | heatmap text labels: `Type 1`, `DatasetName "VM1.sub(x)"` |
| Axis titles | `Axes.*.Titles.LeftTitle/BottomTitle.{Show,Text}` | |
| Page | `Dimension.{Units 0 = inch, KeepRatio 0, Width, Height}`, `Legends.SymbolWidth` | |
| Legend object (size, spacing, symbols, border, margins come from the theme) | `Font.{Face,Size}`, `LineSpaceAuto`, `LineSpace`, `Symbol.{LineSymbolGap,Size,BlockWidth,BlockHeight,LineThickness,LegendSymbolWidth,FontSize}`, `Background.Border.{Color,Width}`, `Background.Dimension.{Left,Top,Right,Bottom}` (margins) | **% values are negative** (`BlockWidth -80`); positive ones are ignored |
| Color scale `Spectrum1` | `Extends.LabelsDisplayAuto`, `Layout.Thickness` (bar width), `DimAxes.DimAxis2.NewAxes.NewAxis1.{Line,Ticks.MajorTicks.Length,Labels.MajorLabels.{NumericFormat,CustomFormat,Font,YOffset},Title.Show}` | |
| Text object | `Alignment.Horizontal` (1 = center lines), `LineSpaceAuto`, `LineSpace`, `Color`, `Background.{Border.{Color,Width},Fill.Color,Dimension.{Left,Top,Right,Bottom}}` (boxed label: border 1, white fill, margins 0) | |
| Line / arrow object (`draw -n Name -l {x1,y1,x2,y2}`, axis units) | `Style` (0 solid, 5 dash, 6 short dot), `Width`, `Color`, `Arrow.End.Style` (1 = arrow head) | |
| Column plot, per point | `Subset.{Size,Gap}`, `CustomColorList.Enable 1`, `Pattern.Fill.FillColor 0x20000000` + `FillColorListValues [..]`, `Pattern.Fill.Pattern.Style 65536` + `CustomFillPatternList.{Enable 1, PatternValues [..]}` | values cycle per point |
| Line plot | `Line.{Connect,Width,Color,LineFillArea}`, `Patterns.Above.Fill.FillColor` | `LineFillArea 1` = fill to bottom |
| Layer, groups | `Groups.Group1.Increment.{LineColor,BackgroundColor,BorderColor,PatternStyle}` lists, `Groups.Group1.{Line,Pattern,Spacing,Subset}.*` | only increments listed in `Increment.Nester` are active; Nester can't be changed via ApplyFormat |
| Layer | `Stack.Offset 1` (cumulative stacking), `Link.{LinkTo,XAxisLink,YAxisLink}` | |
| Axis break | `Axes.X.BreakCount 1`, `BreakSize 0`, `Breaks.Break1.{RegionFrom,RegionTo,Position %,Space,ScaleInc,FirstTickPosition}` | |
| Axis | `Scale.{Value (increment),FirstTickPosition}`, `Labels.*.Formula` (e.g. `x-1`), `Grids.VerticalMajorGrids.{Show,Color,Style}`, `Specials.LeftSpecials.{SpecialCount 1, Specials.Special1.{Type 19,Value,EnableLabel 0}}` (special tick without label) | |

Codes:
- Colors: `rgb()` = `0x01BBGGRR`; `-4` transparent/none; `-9` automatic; small ints are palette indices (`0` black, `1` red, …).
- Fill pattern `Style`: `0` none; `1/2/3` `/` dense/medium/sparse; `4/5/6` `\`; `7/8/9` crosshatch; `10–12` horizontal; `13–15` vertical.
- Tick `Major`/`Minor`: `0` in&out, `1` in, `2` out, `3` none.
- Fill pattern `16` = dense grid (`+`); examples cycle `[1, 4, 7, 10, 13, 16]` = `/ \ x = | +`.
- Color indices: `17` white, `18` light gray, `19` gray (grids).
- Plot type IDs (`plotxy plot:=`): `200` line, `201` scatter, `202` line+symbol, `203` column, `204` area, `207` floating column (X, bottom, top), `215` stacked column; heatmap `105` via `plotvm`. `Line.Connect`: `1` straight, `6` step.
- Dimension units: layer `Units 1` = inch, `0` = % of page, `6` = % of linked layer. Objects as stored: `Units 5`/`Attachment 2` = axis scale, `6`/`0` = % of layer frame, `7`/`1` = % of page.

## Recipes

**Heatmap with text row/column labels** (worksheet: col A text X, cols B.. values with long names):
```
plotvm irng:=[Book]Sheet!B:E format:=xacross rowpos:=label label:=L colpos:=xcol type:=105 ogl:=<new template:=Heat_Map>;
```
Row *i* of the sheet sits at y = i (first row at the bottom; don't reverse Y — reversed Y moves the X labels to the "top" axis and breaks rotated-label anchoring and object dy signs).

**Per-cell hatching / gaps over a heatmap**: add floating-column plots (`plot:=207`, columns X, y−0.5, y+0.5) to the same layer (`ogl:=[Graph1]1!`), transparent fill (`-4`), pattern style, white border (border width = visual gap between cells).
- Each floating column is a **grouped pair of data plots** (bottom, top); format the first of the pair. Group color increments override per-member formats.
- Bar width = (Xmax − Xmin) / (rows − 1), **counting empty rows**. Pad each X column with off-axis rows (NaN y) so this is exactly 1.

**Legend for grouped plots**: their legend symbols follow the group increments, not their own formats. Add one ungrouped column plot per entry with a single off-axis point and reference those (`\l(n)`, 1-based LT plot numbers). Set the text explicitly: `legend.text$ = "\l(8)Normal \l(9)Bimodal"` (entries on one line; `%(CRLF)` for line breaks — `\n` is not interpreted). Then `style.style_legend(og)` (font face only; the rest comes from the theme).

**Placing graph objects**:
- `obj.x/.y` = center, `obj.dx/.dy` = size, in **axis units** (dy negative on a reversed axis).
- `obj.left/.top/.width/.height` are in **page pixels** (`page.resx` = 600/in).
- The **first** position assignment on a fresh object (legend, `label -s` text) often lands elsewhere (seen: −14.5 instead of 0.9). Always use `og.place(...)`, which assigns twice and verifies. For the legend use `style.legend_top_left` (attach to page first).
- On a **broken axis**, axis-unit x inside the hidden region snaps to the region; place such objects in page px through your own mapping of the break (see `page_in` in `templates/grouped_stacked.py`). Axis-unit x left of the frame is also wrong there.
- Rotated multi-line built-in titles (`yl`) ignore `left`; use a text object.
- Axis titles you need to position precisely: hide the layer title and create `label -s -n Name "text"; Name.rotate = 90; Name.font = font(Arial); Name.fsize = 18`. Center-aligning multi-line text (`Alignment.Horizontal 1`) moves the anchor — set x/y afterwards.

**Color scale**: object `Spectrum1`. `CustomFormat ".2"` only applies with `Extends.LabelsDisplayAuto = 0`. Bar width via `Layout.Thickness`; set `Spectrum1.dx = 1` then `x = ax(left edge) + 0.5`, `dy`/`y` for length/center. Its built-in title is awkward — hide it and use a text object.

**Layout in inches**: compute positions in page inches, convert with `style.Frame` (`ax_x/ax_y`, `page_x/page_y`). After resizing page/layer, set **`layer.factor = 1`** or Origin scales all layer text by the resize ratio.

**Tick labels**: they are placed as if major ticks were drawn even when hidden → use label `XOffset`/`YOffset` (positive pulls toward the axis) to hug the frame. Rotated bottom labels with positive `Angle` end at their tick; check neighbours don't collide (perpendicular spacing = cell width × sin(angle) must exceed the text height).

**Measured layout** (`templates/grouped_bar.py`): build the legend first and read its size (`layout.fit_legend`) → page width = max(content, legend + margins) (`layout.fit_page`); create the X labels and read their height (`layout.x_labels`) → frame bottom; frame top = legend bottom + gap (`layout.frame_below_legend`); then apply the layer `Dimension` in inches (`Frame.layer_dimension()`), then place labels/titles.

**Legend that doesn't fit one line**: `layout.fit_legend` finds the fewest lines (entry order kept). If even that leaves a short frame, say so to the user and suggest shorter entry names rather than shrinking fonts (08_waterfall: 6 long stage names → 3 lines, ~0.95 in frame).

**Grouped bars from one plot**: rows in cluster order, a label-designated (`L`) or text X column, `plotxy iy:=[B]S!C plot:=203`; plot format `Subset {Size: k, Gap: 15}`, `Spacing.Gap 20`, per-point lists (see table); X axis `Value = k`, `FirstTickPosition 0.5`, minor ticks off → major ticks on cluster boundaries; tick labels off and one rotated text object per cluster. Legend `\l(1)A \l(1,2)B \l(1,3)C` (plot 1, points 1..k).

**Grouped / stacked columns** (several Y columns): `plotxy iy:=[B]S!(1,2:6) plot:=203` (always include the X column — `(2:6)` alone is read as X, Y, error columns). Their group settings go through the **layer** tree: `Groups.Group1.Increment.{BackgroundColor, BorderColor, PatternStyle}` lists, `Groups.Group1.{Spacing.Gap, Subset.{Size,Gap}}`; `Stack.Offset 1` stacks. Set `BorderColor` too or borders follow the default increment colors. **Border and hatch line widths can't be set that way**: `Groups.Group1.Pattern.{Border.Width, Fill.Pattern.Width}` stay at 0.5 whatever ApplyFormat gets (group, members, `Columns.ColumnN`). Ungroup (`layer -gu`), set each plot, regroup (`layer -g`) → stored as 1; regrouping resets the increments, so do it first: `charts.set_group_line_widths(og, n)` then `charts.group_bars(...)`. Check widths by pixels (1 pt = 4 px at 300 dpi), not by eye.
- **`Increment.PatternStyle` does not render** (seen on `templates/grouped_stacked.py` toy output and 25_prune_freq: all fills plain). Workaround in `data/25_prune_freq/build.py`: plot **cumulative sums**, largest first (plot 1 = total), ungroup (`layer -gu`; that also drops `Stack.Offset`, hence the cumulative data) and set fill color/pattern/border/gaps per plot; the smaller bars are drawn over the larger ones. The template still shows the bug.

**Filled lines / anything a group can't increment**: a `plotxy` line group only increments line color (`Increment.Nester [0]`); a fill-color list is stored but ignored and Nester can't be changed. Ungroup (`layer -gu`) and format each plot (`Line.{Color,LineFillArea 1}`, `Patterns.Above.Fill.FillColor`).

**Panels sharing X** (`templates/panels.py`): first `plotxy ... ogl:=[<new>]`, further ones `ogl:=<new>` (adds a layer to the active graph). Layer 1 gets an inch `Dimension`; layer i ≥ 2 gets `Link {LinkTo 1, XAxisLink 1}` + `Dimension {Units 6, Left 0, Top 100·(i−1), Width 100, Height 100}`. Added layers come with their own legend (`label -r legend`) and miss the theme unless it is applied after they exist (`fig.plot(..., theme=False)`, add layers, `style.apply_theme(og)`). Hide upper panels' "0" label with a special tick (table). One text-object Y title centered on the stack; X title as a text object under the bottom panel.
- **Objects that cross panels get clipped at their layer's frame in exports** (the GUI shows them whole): with the layer's `Display.ClipToFrame 1` (the default), a line object belonging to one layer is cut at that layer's frame, even when it is page-attached and whatever `BehindData` is set to. Verified on data/timeline_why: two dashed lines in layer 3 spanning the upper panels were lost. Either draw one segment per panel in that panel's layer (`data/12_kernel_timeline/build.py`), or set `Display.ClipToFrame 0` on that layer. The second also lets that layer's data draw past its axis range.

**Range-labelled axes** (heatmap rows/cols): `RANGE_AXIS_WITH_TICKS` (major off, minor out, length ×2) + `Scale.MinorTicksCount 1` → ticks on cell boundaries.

## Gotchas (all hit in practice)

- `run.loadOC` needs a **backslash** path and returns `8` while a fresh Origin is still initializing (retry; `load_oc` does). `0` = OK, `1` file not found, `2`/`3` compile/link error (messages are not retrievable via COM).
- LabTalk `save "path"` fails over COM → use `app.Save(path)` (`save_project`).
- `expGraph`: only `tr1.width:=<px> tr1.unit:=2` works for size; DPI comes from Tools > Options (300). `tr2.res` etc. are invalid.
- EPS: **house default is Built-In fonts** (a venue's Type 3 font ban has caught the user's figures before); `og.export_graph(page, "x.eps")` does this (`eps_fonts=EPS_FONTS_BUILTIN`), and also handles the next point. `expGraph type:=eps` **fails when `pages:=` is given** — `win -a <page>` first and omit it. Font options: `tr2.EPS.Fonts.Embed:=0|1|2` (Substitution / Built-In / Outline, default 2), `tr2.EPS.Fonts.FontType`, `tr2.EPS.Fonts.TrueType`, `tr2.EPS.PostScript.PSLevel`. Tested with Arial:
  - **Outline (2):** each font is embedded as a Type 3 font whose glyphs are path procedures. The file is self-contained and looks identical everywhere, and the text stays extractable. Some venues' PDF checkers reject Type 3 fonts.
  - **Built-In (1):** nothing is embedded; the file only calls `/Arial selectfont` (`%%DocumentNeededFonts: Arial`), and the viewer or converter must supply the font. Ghostscript didn't find Arial and substituted its own font, so the text renders narrower than in Origin.
  - **Substitution (0):** maps fonts through `[FontTable]` in `Origin2020/oeps.ini`, which is empty (`;Arial=Helvetica` is commented out). Every unmapped font falls back to outlines, so the output is identical to Outline.
  - **Adobe Type (1/3/42):** changed nothing in any mode, including with PSLevel 3 + TrueType. Per `oeps.ini`, type 42 needs level 3 + TrueType, and the setting applies only to fonts that are downloaded, which never happens here.
- `get_str` wraps the expression in quotes; `$(...)`/`%H` substitution works inside.
- `doc -e P {...}` string concatenation is fragile; enumerate pages with `[gp.GetName() for gp in og.app.GraphPages]`.
- Python can't read TreeNode names from OriginExt (`GetTheme` trees) — use the Origin C XML dump instead.
- `app.Load()` of some user projects hangs (hidden dialog). Always run with the faulthandler watchdog.
- Don't rewrite Python files with PowerShell `Set-Content`/`Get-Content` (ANSI/BOM mangles non-ASCII such as `–`); use the editor tools.
- `DataPlot::GetFormat(..., true, true)` returns an **empty tree for plots in a group**; use `(..., true, false)` (done in `format_utils.c`/`inspect_utils.c`). That variant's paths are theme-style (`Global.*`, `Page.Layers.All...`); the layer tree's `Columns.ColumnN` has the classic per-plot nodes.
- `plotxy ... ogl:=<new>` while a graph is active adds a **layer** to it; use `ogl:=[<new>]` (activate the workbook first) for a new graph page.
- Canvas budget: at 2.3 in high, a one/two-line legend plus tilted X labels leaves a ~1 in frame — shorter than a two-line 18 pt Y title such as "Training Speedup / vs Dense". Keep Y titles short or accept a one-line legend; the templates show the overlap rather than hide it.
- Windows has no bare `python` on PATH here; run everything through `uv run python`.
