"""Scaffolding every figure build script shares: data folder, TSV input, Origin session,
worksheets, and the final export/save.

A build script lives next to its data (data/<NN_name>/build.py, copied from templates/):

    from origin.figure import Col, Figure, data_dir

    with Figure(data_dir(__file__), "waterfall") as fig:
        rows = fig.tsv()                      # data/<NN_name>/waterfall.tsv
        og = fig.og                           # session.Origin
        sheet = fig.table("Data", [Col(xs, "Model", "X"), Col(ys, "Speedup")])
        fig.plot(f"plotxy iy:={sheet}!(1,2) plot:=203 ogl:=[<new>];")
        ...                                   # formats and layout
        fig.save()                            # <stem>.opju, <stem>_origin.png, <stem>_origin_gray.png
"""

import csv
import faulthandler
import math
import os
import sys
from typing import Dict, Iterable, List, Optional, Sequence

from origin import style
from origin.session import Origin

EXPORT_DPI = 300
HANG_TIMEOUT_S = 240  # a hidden Origin dialog can block COM forever


def data_dir(script_file: str) -> str:
    """The folder a build script works in: argv[1] if given, else the script's own folder.

    Templates take the toy data folder as argv[1] (`python templates/x.py data/toy_x`);
    a copy in data/<NN_name>/ just runs on its own folder.
    """
    if len(sys.argv) > 1:
        return os.path.abspath(sys.argv[1])
    return os.path.dirname(os.path.abspath(script_file))


def read_tsv(path: str) -> List[Dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def unique(values: Iterable) -> list:
    """Distinct values in first-seen order (e.g. models, methods in TSV order)."""
    return list(dict.fromkeys(values))


class Col:
    """One worksheet column. String values make a text column; shorter columns are padded
    with NaN (numeric) or "" (text). designation: X, Y, Z, E, L (label), N (disregard)."""

    def __init__(self, values: Sequence, name: Optional[str] = None, designation: str = "Y",
                 units: Optional[str] = None, comments: Optional[str] = None):
        self.values, self.name, self.designation = list(values), name, designation
        self.units, self.comments = units, comments

    @property
    def is_text(self) -> bool:
        return any(isinstance(v, str) for v in self.values)


class Figure:
    """One Origin project built from one data folder. Context manager: starts a hidden Origin,
    arms a hang watchdog, and always closes Origin."""

    def __init__(self, folder: str, stem: str, timeout: Optional[int] = HANG_TIMEOUT_S):
        self.dir, self.stem, self.timeout = os.path.abspath(folder), stem, timeout
        self.og: Optional[Origin] = None
        self.graph: Optional[str] = None
        self.book: Optional[str] = None

    def __enter__(self) -> "Figure":
        if self.timeout:
            faulthandler.dump_traceback_later(self.timeout, exit=True)
        self.og = Origin()
        return self

    def __exit__(self, *exc) -> None:
        try:
            self.og.close()
        finally:
            if self.timeout:
                faulthandler.cancel_dump_traceback_later()

    # --- input -------------------------------------------------------------
    def path(self, name: str) -> str:
        return os.path.join(self.dir, name)

    def tsv(self, name: Optional[str] = None) -> List[Dict[str, str]]:
        """Rows of <stem>.tsv (or `name`) as dicts keyed by the header."""
        return read_tsv(self.path(name or f"{self.stem}.tsv"))

    # --- worksheets ----------------------------------------------------------
    def table(self, sheet: str, cols: Sequence[Col], book: Optional[str] = None) -> str:
        """Write `cols` into worksheet `sheet`, returning its range ("[Book]Sheet").

        The first call creates the workbook (named `book` or the stem) and renames its first
        sheet; later calls add sheets to the same workbook."""
        og = self.og
        if self.book is None:
            self.book = og.new_book(book or self.stem.replace("_", "")[:12] or "Data")
            og.lt(f"win -a {self.book}; wks.name$ = {sheet}; wks.ncols = {len(cols)};")
        else:
            og.lt(f"win -a {self.book}; newsheet name:={sheet} cols:={len(cols)};")
        rng = f"[{self.book}]{sheet}"
        height = max(len(c.values) for c in cols)
        nan = math.nan
        og.put_columns(rng, [[nan] * height if c.is_text else c.values + [nan] * (height - len(c.values))
                             for c in cols])
        for i, c in enumerate(cols, start=1):
            if c.is_text:
                og.put_text_column(rng, i, c.values)
            og.set_col_labels(rng, i, long_name=c.name, units=c.units, comments=c.comments,
                              designation=c.designation)
        return rng

    # --- graph -------------------------------------------------------------
    def plot(self, command: str, theme: bool = True) -> str:
        """Run a plotting command that creates a new graph page (plotxy ... ogl:=[<new>],
        plotvm ... ogl:=<new template:=...>), apply the house theme, return the page name."""
        self.og.lt(command)
        self.graph = self.og.get_str("%H")
        if theme:
            style.apply_theme(self.og)
        return self.graph

    def save(self, graph: Optional[str] = None, eps: bool = False) -> None:
        """Export <stem>_origin.png (+ _gray.png, 300 dpi at the page width), optionally
        <stem>.eps, and save <stem>.opju."""
        og, graph = self.og, graph or self.graph
        og.lt(f"win -a {graph}; __pw = page.width / page.resx;")
        width_px = round(og.get_num("__pw") * EXPORT_DPI)
        og.export_graph(graph, self.path(f"{self.stem}_origin.png"), width_px=width_px)
        if eps:
            og.export_graph(graph, self.path(f"{self.stem}.eps"))
        og.save_project(self.path(f"{self.stem}.opju"))
