"""List the format-tree values the graph theme sets, so code doesn't set them again.

    uv run python -m origin.theme_probe <out_dir> [theme]

Comparing a graph before/after the theme shows nothing on a PC whose default new-graph theme
already is that theme. So: build a column and a line graph (legend + text object), change EVERY
numeric leaf of the layer / plot / legend / text trees, apply the theme, and report the nodes it
puts back. Writes <out_dir>/report.txt (R = restored by the theme, with the theme's value).
"""

import os
import sys
import xml.etree.ElementTree as ET

from origin import style
from origin.figure import Col, Figure
from origin.inspect import flatten_dir
from origin.session import _lt_path

TREES = {  # name -> Origin C call applying a format file to it
    "layer": 'oc_apply_layer_format("", "{}")',
    "plot0": 'oc_apply_plot_format("", 0, "{}")',
    "legend": 'oc_apply_object_format("", "Legend", "{}")',
    "text": 'oc_apply_object_format("", "T1", "{}")',
}


def _perturb(src: str, dst: str) -> None:
    tree = ET.parse(src)
    for el in tree.iter():
        if len(el) or el.text is None or el.get("TypeID") == "65539":  # skip branches, blobs
            continue
        t = el.text.strip()
        try:
            el.text = str(int(t) + 1)
        except ValueError:
            try:
                el.text = repr(float(t) * 1.1 + 1)
            except ValueError:
                pass
    tree.write(dst)


def _dump(og, folder: str) -> None:
    os.makedirs(folder, exist_ok=True)
    og.save_layer_format(os.path.join(folder, "layer.xml"))
    og.save_plot_format(os.path.join(folder, "plot0.xml"), 0)
    og.save_object_format("Legend", os.path.join(folder, "legend.xml"))
    og.save_object_format("T1", os.path.join(folder, "text.xml"))
    flatten_dir(folder)


def _flat(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return dict(line.rstrip("\n").partition("=")[::2] for line in f)


def probe(out_dir: str, theme: str = style.THEME) -> str:
    with Figure(out_dir, "theme_probe") as fig:
        og = fig.og
        sheet = fig.table("D", [Col([1, 2, 3], "x", "X"), Col([1, 2, 3], "a"), Col([2, 1, 3], "b")])
        for kind, plot in (("column", 203), ("line", 200)):
            og.lt(f"win -a {fig.book}; plotxy iy:={sheet}!(1,2:3) plot:={plot} ogl:=[<new>];")
            og.lt('legendupdate dest:=layer update:=reconstruct; label -s -n T1 "text"; doc -uw;')
            base = os.path.join(out_dir, f"{kind}_base")
            _dump(og, base)
            for name, call in TREES.items():
                pert = os.path.join(out_dir, f"{kind}_{name}_perturbed.xml")
                _perturb(os.path.join(base, f"{name}.xml"), pert)
                og._call_oc(call.format(_lt_path(pert)))
            og.lt("doc -uw;")
            _dump(og, os.path.join(out_dir, f"{kind}_perturbed"))
            style.apply_theme(og, theme)
            _dump(og, os.path.join(out_dir, f"{kind}_theme"))

    lines = []
    for kind in ("column", "line"):
        for name in TREES:
            b, p, a = (_flat(os.path.join(out_dir, f"{kind}_{s}", f"{name}.flat.txt"))
                       for s in ("base", "perturbed", "theme"))
            restored = [k for k in b if p.get(k) != b[k] and a.get(k) == b[k]]
            lines.append(f"=== {kind} {name}: {sum(p.get(k) != b[k] for k in b)} perturbed, "
                         f"{len(restored)} restored by the theme")
            lines += [f"R {k} = {b[k]}" for k in restored]
    report = os.path.join(out_dir, "report.txt")
    with open(report, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return report


if __name__ == "__main__":
    print(probe(*sys.argv[1:]))
