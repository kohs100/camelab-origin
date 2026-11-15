"""Render the graphs of existing Origin projects to PNG (+ grayscale) next to each project.

    uv run python -m origin.render examples/*.opju

Each project is opened from a temporary copy, so the original file is never modified.
Output: <stem>.png and <stem>_gray.png (one graph page), or <stem>_<page>.png otherwise.
"""

import faulthandler
import glob
import os
import shutil
import sys
import tempfile

from .session import Origin


def render(project: str) -> list:
    project = os.path.abspath(project)
    folder, stem = os.path.dirname(project), os.path.splitext(os.path.basename(project))[0]
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        copy = os.path.join(tmp, os.path.basename(project))
        shutil.copyfile(project, copy)
        with Origin() as og:
            if not og.app.Load(copy):
                raise RuntimeError(f"Load failed: {project}")
            pages = [gp.GetName() for gp in og.app.GraphPages]
            for page in pages:
                og.lt(f"win -a {page};")
                width_px = round(og.get_num("page.width") / og.get_num("page.resx") * 300)
                name = stem if len(pages) == 1 else f"{stem}_{page}"
                out.append(og.export_graph(page, os.path.join(folder, f"{name}.png"), width_px=width_px))
    return out


if __name__ == "__main__":
    faulthandler.dump_traceback_later(300, exit=True)
    for pattern in sys.argv[1:]:
        for p in sorted(glob.glob(pattern)):
            print(p, "->", render(p))
