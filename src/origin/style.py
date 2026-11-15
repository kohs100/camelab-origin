"""House style from docs/origin_style.md, as format-tree fragments and helpers."""

import os
import shutil

from origin.session import Origin, rgb

FONT = "Arial"
PAGE_MAX_WIDTH_IN = 7.0
PAGE_HEIGHT_IN = 2.3
TICK_LABEL_PT = 16
AXIS_TITLE_PT = 18
FRAME_WIDTH_PT = 1.5
LEGEND_PT = 16
HATCH_LINE_WIDTH = 1  # Pattern.Width of hatched fills
LEGEND_LINE_SPACE = -9  # %
BLACK = rgb(0, 0, 0)
WHITE = rgb(255, 255, 255)

# Series colors used throughout examples/ (and the head of this machine's default color
# increment list): dark gray for baselines, red for "ours", blue/green for competitors,
# lighter tints for ablation steps.
GRAY = rgb(0x51, 0x51, 0x51)
RED = rgb(0xF1, 0x40, 0x40)
BLUE = rgb(0x1A, 0x6F, 0xDF)
GREEN = rgb(0x37, 0xAD, 0x6B)
LIGHT_RED = rgb(0xF8, 0x9A, 0x9A)
LIGHT_BLUE = rgb(0x8D, 0xB8, 0xF1)
LIGHT_GREEN = rgb(0x99, 0xDF, 0xB9)
PINK = rgb(0xFB, 0xC4, 0xC4)
SALMON = rgb(0xF4, 0x75, 0x75)
DARK_RED = rgb(0xC0, 0x0E, 0x0E)

# Tick style codes in the layer format tree (verified by rendering).
TICKS_IN_OUT, TICKS_IN, TICKS_OUT, TICKS_NONE = 0, 1, 2, 3
MAJOR_TICK_LENGTH = 4
# Left and bottom axes (no 2nd Y axis): line plus outward major/minor ticks.
AXIS_WITH_TICKS = {
    "Show": 1, "LineShow": 1, "Major": TICKS_OUT, "Minor": TICKS_OUT, "Length": MAJOR_TICK_LENGTH,
    "Color": BLACK, "Width": FRAME_WIDTH_PT,
}
# Axis whose tick labels name ranges (e.g. heatmap rows/columns): only minor ticks, which sit
# on the range boundaries; length doubled since minor ticks are drawn at half the major length.
# Pair with {"Scale": {"MinorTicksCount": 1}} so one minor tick falls between labels.
RANGE_AXIS_WITH_TICKS = {
    **AXIS_WITH_TICKS, "Major": TICKS_NONE, "Minor": TICKS_OUT, "Length": 2 * MAJOR_TICK_LENGTH,
}
# Top and right axes: just the line, completing the black plot frame.
FRAME_NO_TICKS = {
    "Show": 1, "LineShow": 1, "Major": TICKS_NONE, "Minor": TICKS_NONE, "Color": BLACK, "Width": FRAME_WIDTH_PT,
}
# Text object Alignment.Horizontal value that center-aligns multi-line text.
ALIGN_CENTER = 1
# Line break inside LabTalk text ("\n" is not interpreted).
NEWLINE = "%(CRLF)"


THEME = "Paper2"  # themes/Paper2.oth: the user's system graph theme (Origin.ini GraphNewGraph)
THEME_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "themes")


def apply_theme(og: Origin, name: str = THEME) -> None:
    """Apply the repo's graph theme to the active graph.

    themeApply2g only works with the NAME of an installed theme (a file path returns success
    but changes nothing), so themes/<name>.oth is copied into the Origin User Files theme
    folder first if it isn't there. An existing file with the same name is never overwritten.
    """
    og.lt('__s$ = "%Y";')  # Origin User Files folder
    dest_dir = os.path.join(og.app.GetLTStr("__s$"), "Themes", "Graph")
    dest = os.path.join(dest_dir, f"{name}.oth")
    if not os.path.exists(dest):
        os.makedirs(dest_dir, exist_ok=True)
        shutil.copyfile(os.path.join(THEME_DIR, f"{name}.oth"), dest)
    og.lt(f'themeApply2g theme:="{name}"; doc -uw;')


def font_index(og: Origin, name: str = FONT) -> int:
    og.lt(f"__f = font({name});")
    return int(og.get_num("__f"))


def set_page_size(og: Origin, width_in: float, height_in: float = PAGE_HEIGHT_IN) -> None:
    """Resize the active graph page (inches, landscape)."""
    if width_in > PAGE_MAX_WIDTH_IN:
        raise ValueError(f"page width {width_in} in exceeds the {PAGE_MAX_WIDTH_IN} in maximum")
    og.apply_page_format({"Dimension": {"Units": 0, "KeepRatio": 0, "Width": width_in, "Height": height_in}})


class Frame:
    """A layer's frame on the page (inches; top measured from the page top) and its axis
    ranges, to convert page inches to the axis units that object x/y/dx/dy use."""

    def __init__(self, left, top, width, height, x_from, x_to, y_from, y_to):
        self.left, self.top, self.width, self.height = left, top, width, height
        self.x_from, self.x_to, self.y_from, self.y_to = x_from, x_to, y_from, y_to

    def ax_x(self, inch: float) -> float:
        return self.x_from + (inch - self.left) / self.width * (self.x_to - self.x_from)

    def ax_y(self, inch: float) -> float:
        return self.y_to - (inch - self.top) / self.height * (self.y_to - self.y_from)

    def page_x(self, x: float) -> float:
        """X axis value -> page inches from the left (not valid on a broken axis)."""
        return self.left + (x - self.x_from) / (self.x_to - self.x_from) * self.width

    def page_y(self, y: float) -> float:
        """Y axis value -> page inches from the top."""
        return self.top + (self.y_to - y) / (self.y_to - self.y_from) * self.height

    @property
    def bottom(self) -> float:
        return self.top + self.height

    @property
    def middle(self) -> float:
        return self.top + self.height / 2

    def dy(self, inch: float) -> float:
        """A vertical length in inches as axis units."""
        return inch / self.height * (self.y_to - self.y_from)

    def layer_dimension(self) -> dict:
        return {"Units": 1, "Left": self.left, "Top": self.top, "Width": self.width, "Height": self.height}


def build_legend(og: Origin, text: str) -> tuple:
    """Rebuild the active layer's legend with `text` (\\l(n) / \\l(n,pt) entries), apply the
    house legend style and return its (width, height) in inches."""
    og.lt("layer.factor = 1; legendupdate dest:=layer update:=reconstruct;")
    og.lt(f'legend.text$ = "{text}";')
    style_legend(og)
    og.lt("doc -uw; __lw = legend.width / page.resx; __lh = legend.height / page.resy;")
    return og.get_num("__lw"), og.get_num("__lh")


def legend_top_left(og: Origin, pad_in: float = 0.01) -> None:
    """Attach the legend to the page and put it in the top-left corner."""
    pad_px = round(pad_in * og.get_num("page.resx"))
    og.lt("doc -uw; legend.attach = 2;")
    og.place("legend", left=pad_px, top=pad_px)


def add_text(og: Origin, name: str, text: str, size: float = TICK_LABEL_PT, rotate: float = 0,
             bold: bool = False, center: bool = False, line_space: int = None, color: int = None) -> None:
    """Create a text object (position it afterwards with og.place)."""
    body = f"\\b({text})" if bold else text
    og.lt(f'label -s -n {name} "{body}"; {name}.rotate = {rotate}; '
          f"{name}.font = {font_index(og)}; {name}.fsize = {size};")
    fmt = {}
    if center:
        fmt["Alignment"] = {"Horizontal": ALIGN_CENTER}
    if line_space is not None:
        fmt.update({"LineSpaceAuto": 0, "LineSpace": line_space})
    if color is not None:
        fmt["Color"] = color
    if fmt:
        og.apply_object_format(name, fmt)
    og.lt("doc -uw;")


def style_legend(og: Origin, name: str = "Legend", line_space: int = LEGEND_LINE_SPACE) -> None:
    # Symbol sizes are percentages when stored as negative numbers (as the Legend dialog
    # saves them, e.g. examples/example_grouped_bar.opju); positive values are ignored for blocks.
    og.apply_object_format(
        name,
        {
            "Font": {"Face": font_index(og), "Size": LEGEND_PT},
            "LineSpaceAuto": 0,
            "LineSpace": line_space,
            "Symbol": {
                "LineSymbolGap": 30,
                "Size": -100,
                "BlockWidth": -80,
                "BlockHeight": -80,
                "LineThickness": -100,
                "LegendSymbolWidth": -50,
                "FontSize": -100,
            },
            "Background": {
                "Border": {"Color": 0, "Style": 0, "Width": 1},  # color index 0 = black
                "Dimension": {"Left": 0, "Top": 0, "Right": 0, "Bottom": 0},
            },
        },
    )
