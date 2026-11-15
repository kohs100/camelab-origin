"""Dump the structure of an existing Origin project (for learning from hand-made figures).

    uv run python -m origin.inspect examples/example_simple_bar.opju [out_dir]

The project is copied to out_dir first and the copy is opened, so the original is never
modified. Writes, per graph page, a folder with every format tree (page, layers, plots,
objects) as XML and as greppable *.flat.txt, plus index.txt (plots with data ranges, object
names), a PNG preview, and a summary.txt with workbook contents.

To see what was changed on purpose, diff the flat trees against a default graph of the same
plot type made on the same machine (the machine's theme sets the defaults).
"""

import base64
import faulthandler
import glob
import os
import shutil
import struct
import sys
import xml.etree.ElementTree as ET

from .session import OC_DIR, Origin


def _str(og: Origin, script: str) -> str:
    og.lt(script)
    return og.app.GetLTStr("__t$")


def _flatten(node, prefix, out):
    for ch in node:
        path = f"{prefix}.{ch.tag}" if prefix else ch.tag
        if len(ch):
            _flatten(ch, path, out)
            continue
        text = (ch.text or "").strip().replace("\r", "").replace("\n", "\\n")
        if ch.get("{urn:schemas-microsoft-com:datatypes}dt") == "bin.base64" and text:
            raw = base64.b64decode(text)
            if ch.get("BlobArrElementaryType") == "3" and len(raw) % 4 == 0:
                vals = struct.unpack(f"<{len(raw) // 4}i", raw)
                text = "int[" + ",".join(hex(v) if v > 0xFFFFFF else str(v) for v in vals) + "]"
            else:
                text = f"bin({len(raw)}B)"
        out.append(f"{path}={text}")


def flatten_dir(folder: str) -> None:
    """Write <tree>.flat.txt (one `Path.To.Node=value` per line, int blobs decoded) next to
    every format-tree XML, so trees can be grepped and diffed."""
    for f in glob.glob(os.path.join(folder, "**", "*.xml"), recursive=True):
        root = ET.parse(f).getroot().find("Root")
        out = []
        if root is not None:
            _flatten(root, "", out)
        with open(f[:-4] + ".flat.txt", "w", encoding="utf-8") as fo:
            fo.write("\n".join(out) + "\n")


def dump_books(og: Origin, lines: list) -> None:
    for wp in og.app.WorksheetPages:
        book = wp.GetName()
        lines.append(f"BOOK {book} long={wp.GetLongName()!r}")
        for i in range(wp.Layers.Count):
            ws = wp.Layers[i]
            sheet = ws.GetName()
            rng = f"[{book}]{sheet}"
            og.lt(f"range __ws = {rng}!; __nc = __ws.ncols; __nr = __ws.maxrows;")
            nc, nr = int(og.get_num("__nc")), int(og.get_num("__nr"))
            lines.append(f"  SHEET {sheet} cols={nc} rows={nr}")
            for c in range(1, nc + 1):
                og.lt(f"range __rc = {rng}!col({c});")
                info = {
                    k: _str(og, f"__t$ = __rc[{k}]$;") for k in ("L", "U", "C")
                }
                og.lt("__ty = __rc.type; __fm = __rc.format;")
                ty = {1: "Y", 2: "N", 3: "E", 4: "X", 5: "L", 6: "Z"}.get(
                    int(og.get_num("__ty")), "?"
                )
                vals = []
                for r in range(1, min(nr, 40) + 1):
                    vals.append(_str(og, f"__t$ = __rc[{r}]$;"))
                more = " ..." if nr > 40 else ""
                lines.append(
                    f"    col{c} {ty} fmt={int(og.get_num('__fm'))} "
                    f"L={info['L']!r} U={info['U']!r} C={info['C']!r}: {vals}{more}"
                )


def inspect(project: str, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    copy = os.path.join(out_dir, os.path.basename(project))
    shutil.copyfile(project, copy)
    lines = []
    with Origin() as og:
        if not og.app.Load(os.path.abspath(copy)):
            raise RuntimeError(f"Load failed: {copy}")
        og.load_oc(os.path.join(OC_DIR, "inspect_utils.c"))
        dump_books(og, lines)
        for gp in og.app.GraphPages:
            page = gp.GetName()
            gdir = os.path.join(out_dir, page)
            os.makedirs(gdir, exist_ok=True)
            og.lt(f'__r = oc_dump_graph("{page}", "{os.path.abspath(gdir)}");')
            lines.append(f"GRAPH {page} long={gp.GetLongName()!r} dump={og.get_num('__r'):g}")
            og.lt(f"win -a {page};")
            w = og.get_num("page.width") / og.get_num("page.resx")
            h = og.get_num("page.height") / og.get_num("page.resy")
            lines.append(f"  size_in={w:.3f}x{h:.3f} layers={og.get_num('page.nlayers'):g}")
            og.export_graph(page, os.path.join(out_dir, f"{page}.png"), width_px=int(w * 300))
    with open(os.path.join(out_dir, "summary.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.remove(copy)
    flatten_dir(out_dir)
    print("\n".join(lines))


if __name__ == "__main__":
    faulthandler.dump_traceback_later(300, exit=True)
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(src)[0] + "_dump"
    inspect(src, out)
