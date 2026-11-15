"""Thin helpers around OriginExt 1.0.9 for driving Origin 2020 via COM."""

import base64
import os
import struct
import tempfile
import time
import xml.etree.ElementTree as ET
from typing import List, Optional, Sequence, Union

import OriginExt

Number = Union[int, float]
OC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "oc")


_DT_NS = "urn:schemas-microsoft-com:datatypes"
ET.register_namespace("dt", _DT_NS)


def _dict_to_xml(parent: ET.Element, d: dict) -> None:
    for key, val in d.items():
        node = ET.SubElement(parent, key)
        if isinstance(val, dict):
            _dict_to_xml(node, val)
        elif isinstance(val, (list, tuple)):
            # int arrays (color/pattern increment lists, e.g. FillColorListValues) are
            # stored as base64 little-endian int32 blobs, as GetFormat writes them.
            node.set("TypeID", "65539")
            node.set("BlobArrElementaryType", "3")
            node.set(f"{{{_DT_NS}}}dt", "bin.base64")
            node.text = base64.b64encode(struct.pack(f"<{len(val)}i", *val)).decode()
        else:
            node.text = str(val)


def rgb(r: int, g: int, b: int) -> int:
    """Origin color value for an RGB triple (0x01BBGGRR)."""
    return 0x01000000 | (b << 16) | (g << 8) | r


# EPS export font handling (expGraph tr2.EPS.Fonts.Embed). Outline = Origin's default, which
# writes Type 3 fonts; a venue has rejected those before, so Built-In is our default.
EPS_FONTS_SUBSTITUTION, EPS_FONTS_BUILTIN, EPS_FONTS_OUTLINE = 0, 1, 2


class OriginError(RuntimeError):
    pass


def _lt_path(path: str) -> str:
    """Absolute path with forward slashes, safe inside LabTalk strings."""
    return os.path.abspath(path).replace("\\", "/")


class Origin:
    """A hidden Origin instance. Use as a context manager so Origin always exits.

    >>> with Origin() as og:
    ...     book = og.new_book("Data")
    ...     og.put_rows(f"[{book}]Sheet1", [[1, 10], [2, 20]])
    ...     og.save_project("out.opju")
    """

    def __init__(self, visible: bool = False):
        self.app = OriginExt.Application()
        self._fmt_loaded = False
        self.app.SetVisible(self.app.MAINWND_SHOW if visible else self.app.MAINWND_HIDE)

    def __enter__(self) -> "Origin":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        if self.app is not None:
            self.app.Exit()
            self.app = None

    # --- LabTalk -----------------------------------------------------------
    def lt(self, script: str) -> None:
        """Run LabTalk; raise if Origin reports failure."""
        if not self.app.Execute(script):
            raise OriginError(f"LabTalk failed: {script}")

    def get_str(self, name: str) -> str:
        """A string variable ("name$") or substituted text ("%H", "$(@V)") from LabTalk."""
        self.lt(f"__s$ = {name};" if name.endswith("$") else f'__s$ = "{name}";')
        return self.app.GetLTStr("__s$")

    def get_num(self, name: str) -> float:
        return self.app.GetLTVar(name)

    # --- Origin C ----------------------------------------------------------
    def load_oc(self, path: str) -> None:
        """Compile and link an Origin C file so its functions are callable from LabTalk.

        run.loadOC needs a backslash path, and returns 8 while a freshly launched
        Origin is still initializing its Origin C workspace, so retry for a while.
        """
        path = os.path.abspath(path)
        for _ in range(30):
            self.lt(f'__ok = run.loadOC("{path}", 16);')
            ret = self.get_num("__ok")
            if ret != 8:
                break
            time.sleep(1)
        if ret != 0:
            raise OriginError(f"Origin C compile failed (code {ret:g}): {path}")

    def _call_oc(self, call: str) -> None:
        """Call an int-returning Origin C function from format_utils.c (0 == success)."""
        if not self._fmt_loaded:
            self.load_oc(os.path.join(OC_DIR, "format_utils.c"))
            self._fmt_loaded = True
        self.lt(f"__r = {call};")
        ret = self.get_num("__r")
        if ret != 0:
            raise OriginError(f"{call} returned {ret:g}")

    # --- Format trees (Plot Details / Layer properties) --------------------
    # Formats are nested dicts mirroring Origin's format tree under <Root>,
    # e.g. {"Pattern": {"Fill": {"FillColor": 0}}}. Use save_*_format to discover node names.
    def apply_plot_format(self, fmt: dict, plot: int = 0) -> None:
        """Apply a partial format tree to data plot `plot` (0-based) of the active layer."""
        self._call_oc(f'oc_apply_plot_format("", {plot}, "{self._fmt_file(fmt)}")')

    def apply_layer_format(self, fmt: dict) -> None:
        self._call_oc(f'oc_apply_layer_format("", "{self._fmt_file(fmt)}")')

    def apply_object_format(self, name: str, fmt: dict) -> None:
        """Apply a partial format tree to graph object `name` (e.g. "Legend", "Spectrum1")."""
        self._call_oc(f'oc_apply_object_format("", "{name}", "{self._fmt_file(fmt)}")')

    def save_object_format(self, name: str, path: str) -> None:
        self._call_oc(f'oc_save_object_format("", "{name}", "{_lt_path(path)}")')

    def apply_page_format(self, fmt: dict) -> None:
        """Apply a partial format tree to the graph page of the active layer."""
        self._call_oc(f'oc_apply_page_format("", "{self._fmt_file(fmt)}")')

    def save_page_format(self, path: str) -> None:
        self._call_oc(f'oc_save_page_format("", "{_lt_path(path)}")')

    def save_plot_format(self, path: str, plot: int = 0) -> None:
        self._call_oc(f'oc_save_plot_format("", {plot}, "{_lt_path(path)}")')

    def save_layer_format(self, path: str) -> None:
        self._call_oc(f'oc_save_layer_format("", "{_lt_path(path)}")')

    def _fmt_file(self, fmt: dict) -> str:
        root = ET.Element("OriginStorage")
        _dict_to_xml(ET.SubElement(root, "Root"), fmt)
        fd, path = tempfile.mkstemp(suffix=".xml", prefix="ofmt_")
        with os.fdopen(fd, "wb") as f:
            f.write(ET.tostring(root))
        return _lt_path(path)

    def place(self, obj: str, tol: float = 0.02, **props: float) -> None:
        """Set graph-object position properties (x/y/dx/dy in axis units, left/top in page px).

        The first assignment on a freshly created object often lands somewhere else (e.g. by
        the object's own width), so assign, refresh, assign again and verify. Positions snap to
        pixels, so `tol` (axis units) must allow ~1 px; raise it for axes with large spans.
        """
        script = " ".join(f"{obj}.{k} = {v};" for k, v in props.items())
        self.lt(f"{script} doc -uw; {script} doc -uw;")
        for k, v in props.items():
            self.lt(f"__p = {obj}.{k};")
            got = self.get_num("__p")
            if abs(got - v) > max(tol, 0.005 * abs(v)) and not (k in ("left", "top") and abs(got - v) <= 2):
                raise OriginError(f"{obj}.{k} = {got:g} after setting {v:g}")

    def activate(self, page: str, layer: int = 1) -> None:
        """Make `page` the active window and `layer` (1-based) its active layer."""
        self.lt(f"win -a {page}; page.active = {layer};")

    # --- Worksheets --------------------------------------------------------
    def new_book(self, name: str, template: str = "Origin") -> str:
        """Create a workbook; returns the actual short name Origin assigned."""
        return self.app.CreatePage(self.app.OPT_WORKSHEET, name, template)

    def put_columns(self, sheet: str, columns: Sequence[Sequence[Number]]) -> None:
        """Write numeric data, one inner sequence per column (OriginExt's native layout)."""
        if not self.app.PutWorksheet(sheet, [list(c) for c in columns]):
            raise OriginError(f"PutWorksheet failed: {sheet}")

    def put_rows(self, sheet: str, rows: Sequence[Sequence[Number]]) -> None:
        """Write numeric data given row by row."""
        self.put_columns(sheet, [list(c) for c in zip(*rows)])

    def get_columns(self, sheet: str) -> List[List[float]]:
        return self.app.GetWorksheet(sheet)

    def put_text_column(self, sheet: str, col: int, values: Sequence[str]) -> None:
        """Write strings into column `col` (1-based) of `sheet` ("[Book]Sheet")."""
        self.lt(f"range __rc = {sheet}!col({col}); __rc.format = 2;")
        for i, v in enumerate(values, start=1):
            self.lt(f'__rc[{i}]$ = "{v}";')

    def set_col_labels(
        self,
        sheet: str,
        col: int,
        long_name: Optional[str] = None,
        units: Optional[str] = None,
        comments: Optional[str] = None,
        designation: Optional[str] = None,
    ) -> None:
        """Set column header labels; designation is one of X, Y, Z, E, L, N."""
        self.lt(f"range __rc = {sheet}!col({col});")
        for label, value in (("L", long_name), ("U", units), ("C", comments)):
            if value is not None:
                self.lt(f'__rc[{label}]$ = "{value}";')
        if designation is not None:
            code = {"Y": 1, "N": 2, "E": 3, "X": 4, "L": 5, "Z": 6}[designation]
            self.lt(f"__rc.type = {code};")

    # --- Projects / graphs -------------------------------------------------
    def save_project(self, path: str) -> str:
        """Save the whole project (.opju/.opj)."""
        path = os.path.abspath(path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if not self.app.Save(path):
            raise OriginError(f"Save failed: {path}")
        return path

    def export_graph(self, page: str, path: str, width_px: Optional[int] = None, gray: bool = True,
                     eps_fonts: int = EPS_FONTS_BUILTIN) -> str:
        """Export graph page `page` to an image; format follows the file extension.

        Resolution follows Origin's Tools > Options; pass width_px to fix the raster width.
        A PNG export also writes `<stem>_gray.png` (style rule: check the figure in grayscale).
        EPS text uses `eps_fonts` (default Built-In: fonts referenced by name, no Type 3 fonts,
        which some venues reject; the converting side must have the font, e.g. Arial).
        """
        path = _lt_path(path)
        folder, fname = os.path.split(path)
        stem, ext = os.path.splitext(fname)
        os.makedirs(folder, exist_ok=True)
        opts = f" tr1.width:={width_px} tr1.unit:=2" if width_px else ""
        target = f" pages:={page}"
        if ext.lower() == ".eps":
            # expGraph type:=eps fails with pages:=, so export the active page instead.
            self.lt(f"win -a {page};")
            target = ""
            opts += f" tr2.EPS.Fonts.Embed:={eps_fonts}"
        self.lt(
            f'expGraph type:={ext[1:]}{target} path:="{folder}" filename:="{stem}" '
            f"overwrite:=replace{opts};"
        )
        if gray and ext.lower() == ".png":
            self.export_gray_png(page, f"{folder}/{stem}_gray.png", width_px)
        return path

    def export_gray_png(self, page: str, path: str, width_px: Optional[int] = None) -> str:
        """Export `page` as an 8-bit grayscale PNG with Origin's own converter.

        expGraph exposes no gray option; this calls what it calls internally
        (GraphicalExport.c): Image.Export.PagePixel(ext, w, h, bits=8, compression, gray=1).
        """
        path = _lt_path(path)
        self.lt(f"win -a {page};")
        w_in = self.get_num("page.width") / self.get_num("page.resx")
        h_in = self.get_num("page.height") / self.get_num("page.resy")
        w = width_px or round(w_in * 300)
        self.lt(f'Image.FileName$ = "{path}"; Image.ShowOptions = 0; '
                f"__ok = Image.Export.PagePixel(png, {w}, {round(w * h_in / w_in)}, 8, 0, 1);")
        if self.get_num("__ok") != 0 or not os.path.exists(path):
            raise OriginError(f"grayscale export failed: {path}")
        return path
