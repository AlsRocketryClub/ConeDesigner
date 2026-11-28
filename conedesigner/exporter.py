"""Export developed gores to printable PDF or SVG.

All internal lengths are millimetres.  PDF page sizes are therefore defined in
mm and converted to Matplotlib's inches for output.
"""

from __future__ import annotations

import math
from typing import Iterable

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon

from conedesigner.gore import GorePattern
from conedesigner.nosecone import NoseCone

MM_PER_INCH = 25.4

PAGE_SIZES = {
    "A4": (210.0, 297.0),
    "A3": (297.0, 420.0),
    "Letter": (216.0, 279.0),
    "Legal": (216.0, 356.0),
}


def _mm_to_inch(v: float) -> float:
    return v / MM_PER_INCH


def _page_dims_mm(page: str, orientation: str) -> tuple[float, float]:
    """Return (width, height) in mm for the chosen page and orientation."""
    if page not in PAGE_SIZES:
        raise ValueError(f"unknown page size {page!r}")
    w, h = PAGE_SIZES[page]
    if orientation == "landscape":
        return max(w, h), min(w, h)
    if orientation == "portrait":
        return min(w, h), max(w, h)
    raise ValueError(f"orientation must be 'portrait' or 'landscape', got {orientation!r}")


def _choose_orientation(
    gore_length: float, gore_width: float, page_w: float, page_h: float
) -> str:
    """Pick portrait or landscape based on which fits the gore best at 1:1."""
    fits_portrait = gore_length <= page_w and gore_width <= page_h
    fits_landscape = gore_length <= page_h and gore_width <= page_w
    if fits_portrait and not fits_landscape:
        return "portrait"
    if fits_landscape and not fits_portrait:
        return "landscape"
    # Both fit or neither fits: choose the one that gives the larger minimum scale.
    scale_p = min(page_w / gore_length, page_h / gore_width)
    scale_l = min(page_h / gore_length, page_w / gore_width)
    return "portrait" if scale_p >= scale_l else "landscape"


def _effective_page(page_w: float, page_h: float, margin: float) -> tuple[float, float]:
    return max(1.0, page_w - 2.0 * margin), max(1.0, page_h - 2.0 * margin)


def _draw_gore_on_axes(
    ax: plt.Axes,
    pattern: GorePattern,
    draw_inner: bool = True,
    scale: float = 1.0,
    offset: tuple[float, float] = (0.0, 0.0),
) -> None:
    """Draw one gore pattern into the given axes.

    The gore geometry (which is authored with the apex at x=0 and the
    centreline on y=0) is scaled and translated by ``scale``/``offset`` so it
    can be positioned anywhere on a page-sized set of axes.
    """
    ox, oy = offset

    def _tf(pts: np.ndarray) -> np.ndarray:
        return pts * scale + np.array([ox, oy])

    outer = _tf(pattern.polygon("outer"))
    ax.add_patch(Polygon(outer, closed=True, fill=False, edgecolor="black", linewidth=1.0))

    if draw_inner:
        for edge in (pattern.inner_left, pattern.inner_right):
            pts = _tf(edge)
            ax.plot(pts[:, 0], pts[:, 1], "k--", linewidth=0.6)

    # Centreline
    p0 = _tf(np.array([[0.0, 0.0]]))[0]
    p1 = _tf(np.array([[pattern.length, 0.0]]))[0]
    ax.plot([p0[0], p1[0]], [p0[1], p1[1]], "k:", linewidth=0.5)

    # Apex / base labels
    ax.text(p0[0], p0[1], "  apex", fontsize=7, verticalalignment="center")
    ax.text(
        p1[0],
        p1[1],
        "base  ",
        fontsize=7,
        verticalalignment="center",
        horizontalalignment="right",
    )

    ax.set_aspect("equal")
    ax.axis("off")


def _draw_dimension_labels(
    ax: plt.Axes, pattern: GorePattern, scale: float, units: str = "mm"
) -> None:
    """Add a small info block to a gore page."""
    info = (
        f"Gore length: {pattern.length:.1f} mm  |  "
        f"Gore width: {pattern.max_width:.1f} mm  |  "
        f"Scale: 1:{1.0 / scale:.3f}" if scale != 1.0 else "Scale: 1:1"
    )
    ax.text(
        0.01,
        0.01,
        info,
        transform=ax.transAxes,
        fontsize=7,
        verticalalignment="bottom",
    )


def export_pdf(
    nosecone: NoseCone,
    pattern: GorePattern,
    filename: str,
    count: int = 1,
    page: str = "A4",
    orientation: str = "auto",
    scale_mode: str = "fit",
    margin: float = 10.0,
    tile_overlap: float = 10.0,
) -> None:
    """Export gore patterns to a multi-page PDF.

    Parameters
    ----------
    nosecone, pattern
        The design to export.
    filename
        Output path, e.g. ``gores.pdf``.
    count
        Number of identical gores to print.
    page
        ``'A4'``, ``'A3'``, ``'Letter'`` or ``'Legal'``.
    orientation
        ``'portrait'``, ``'landscape'`` or ``'auto'``.
    scale_mode
        ``'fit'`` to fit one gore per page, ``'1:1'`` for full scale (tiles if
        the gore is larger than the page).
    margin
        Page margin in mm.
    tile_overlap
        Overlap between adjacent tiled pages in mm.
    """
    if scale_mode not in ("fit", "1:1"):
        raise ValueError("scale_mode must be 'fit' or '1:1'")

    if orientation == "auto":
        page_w, page_h = PAGE_SIZES[page]
        orientation = _choose_orientation(
            pattern.length, pattern.max_width, page_w, page_h
        )

    page_w, page_h = _page_dims_mm(page, orientation)
    eff_w, eff_h = _effective_page(page_w, page_h, margin)

    fig_w = _mm_to_inch(page_w)
    fig_h = _mm_to_inch(page_h)

    with PdfPages(filename) as pdf:
        # ---------- Summary / profile page ----------
        fig, ax = plt.subplots(figsize=(fig_w, fig_h))
        _draw_profile(ax, nosecone, pattern)
        pdf.savefig(fig, bbox_inches="tight", pad_inches=0.2)
        plt.close(fig)

        # ---------- Gore pages ----------
        if scale_mode == "fit":
            scale = min(eff_w / pattern.length, eff_h / pattern.max_width)
            scale = min(scale, 1.0)
            view_w = pattern.length * scale
            view_h = pattern.max_width * scale
            offset = ((page_w - view_w) / 2.0, page_h / 2.0)
            for i in range(count):
                fig, ax = _new_page_figure(page_w, page_h)
                _setup_full_page_axes(ax, page_w, page_h, margin)
                _draw_gore_on_axes(ax, pattern, draw_inner=True, scale=scale, offset=offset)
                _draw_dimension_labels(ax, pattern, scale)
                _draw_page_border(ax, page_w, page_h)
                _draw_page_label(ax, f"Gore {i + 1} of {count}  ({page} {orientation})")
                pdf.savefig(fig, bbox_inches=None, pad_inches=0)
                plt.close(fig)

        else:  # 1:1 with tiling
            tile_pages = _tile_pages(
                pattern, page_w, page_h, margin, tile_overlap
            )
            single_tile = len(tile_pages) == 1
            for i in range(count):
                for tile_idx, (x0, x1, y0, y1, rotated) in enumerate(tile_pages, start=1):
                    fig, ax = _new_page_figure(page_w, page_h)
                    _setup_full_page_axes(ax, page_w, page_h, margin)

                    if single_tile:
                        # The whole gore fits on one page: centre it at true (1:1) size.
                        if rotated:
                            offset = (page_w / 2.0, (page_h - pattern.length) / 2.0)
                            _draw_gore_rotated(ax, pattern, scale=1.0, offset=offset)
                        else:
                            offset = ((page_w - pattern.length) / 2.0, page_h / 2.0)
                            _draw_gore_on_axes(ax, pattern, draw_inner=True, scale=1.0, offset=offset)
                    else:
                        # Multiple tiles: translate so this tile's slice of the
                        # gore lands inside the page's margin box; anything
                        # outside is clipped automatically by the axes.
                        if rotated:
                            offset = (margin - y0, margin - x0)
                            _draw_gore_rotated(ax, pattern, scale=1.0, offset=offset)
                        else:
                            offset = (margin - x0, margin - y0)
                            _draw_gore_on_axes(ax, pattern, draw_inner=True, scale=1.0, offset=offset)

                    _draw_dimension_labels(ax, pattern, 1.0)
                    _draw_page_border(ax, page_w, page_h)
                    _draw_page_label(ax, f"Gore {i + 1} of {count} \u2014 tile {tile_idx}")
                    pdf.savefig(fig, bbox_inches=None, pad_inches=0)
                    plt.close(fig)


def export_svg(
    pattern: GorePattern,
    filename: str,
    page: str = "A4",
    orientation: str = "auto",
    scale_mode: str = "fit",
    margin: float = 10.0,
) -> None:
    """Export a single-page SVG of one gore."""
    if orientation == "auto":
        page_w, page_h = PAGE_SIZES[page]
        orientation = _choose_orientation(
            pattern.length, pattern.max_width, page_w, page_h
        )

    page_w, page_h = _page_dims_mm(page, orientation)
    eff_w, eff_h = _effective_page(page_w, page_h, margin)

    if scale_mode == "fit":
        scale = min(eff_w / pattern.length, eff_h / pattern.max_width)
        scale = min(scale, 1.0)
    elif scale_mode == "1:1":
        scale = 1.0
    else:
        raise ValueError("scale_mode must be 'fit' or '1:1'")

    fig, ax = _new_page_figure(page_w, page_h)
    _setup_full_page_axes(ax, page_w, page_h, margin)

    # Centre the gore on the page at the requested scale.
    view_w = pattern.length * scale
    view_h = pattern.max_width * scale
    offset = ((page_w - view_w) / 2.0, page_h / 2.0)
    _draw_gore_on_axes(ax, pattern, draw_inner=True, scale=scale, offset=offset)
    _draw_dimension_labels(ax, pattern, scale)
    _draw_page_border(ax, page_w, page_h)

    fig.savefig(filename, format="svg", bbox_inches=None, pad_inches=0)
    plt.close(fig)


def _new_page_figure(page_w: float, page_h: float) -> tuple[plt.Figure, plt.Axes]:
    """Create a figure/axes pair whose axes exactly fills the whole page.

    Matplotlib's default subplot margins would otherwise leave the axes
    occupying only part of the figure, breaking the 1 data-mm = 1 page-mm
    correspondence that accurate (1:1) printing relies on.
    """
    fig = plt.figure(figsize=(_mm_to_inch(page_w), _mm_to_inch(page_h)))
    ax = fig.add_axes((0.0, 0.0, 1.0, 1.0))
    return fig, ax


def _setup_full_page_axes(
    ax: plt.Axes, page_w: float, page_h: float, margin: float
) -> None:
    ax.set_xlim(0.0, page_w)
    ax.set_ylim(0.0, page_h)
    ax.set_aspect("equal")
    ax.axis("off")


def _draw_page_label(ax: plt.Axes, text: str) -> None:
    """Draw a small print-info label inside the top-left of a full-bleed page."""
    ax.text(
        0.01,
        0.99,
        text,
        transform=ax.transAxes,
        fontsize=9,
        verticalalignment="top",
    )


def _draw_page_border(ax: plt.Axes, page_w: float, page_h: float) -> None:
    border = plt.Rectangle(
        (0.0, 0.0),
        page_w,
        page_h,
        linewidth=0.5,
        edgecolor="black",
        facecolor="none",
    )
    ax.add_patch(border)


def _draw_profile(
    ax: plt.Axes, nosecone: NoseCone, pattern: GorePattern
) -> None:
    """Draw a side-view profile of the nosecone with summary text."""
    x, r = nosecone.profile(400)
    ax.fill_between(x, -r, r, color="#dbeafe", edgecolor="#1e40af", linewidth=1.2)
    ax.plot(x, r, "b-", linewidth=1.2)
    ax.plot(x, -r, "b-", linewidth=1.2)
    ax.set_aspect("equal")
    ax.set_xlabel("Axial length (mm)")
    ax.set_ylabel("Radius (mm)")
    ax.set_title("Nosecone profile")
    ax.grid(True, linestyle=":", linewidth=0.5)

    summary = pattern.summary()
    text = (
        f"Shape: {nosecone.shape}\n"
        f"Length: {nosecone.length:.1f} mm\n"
        f"Diameter: {nosecone.diameter:.1f} mm\n"
        f"Gores: {summary['num_gores']}\n"
        f"Gore length: {summary['length']:.1f} mm\n"
        f"Gore width: {summary['max_width']:.1f} mm\n"
        f"Surface area: {nosecone.surface_area():.0f} mm²\n"
        f"Volume: {nosecone.volume():.0f} mm³"
    )
    ax.text(
        0.98,
        0.98,
        text,
        transform=ax.transAxes,
        fontsize=9,
        verticalalignment="top",
        horizontalalignment="right",
        bbox=dict(boxstyle="round", facecolor="white", alpha=0.9),
    )


def _tile_pages(
    pattern: GorePattern,
    page_w: float,
    page_h: float,
    margin: float,
    tile_overlap: float,
) -> list[tuple[float, float, float, float, bool]]:
    """Return a list of (x0, x1, y0, y1, rotated) viewports that cover the gore.

    If the gore fits the page in one orientation, only one tile is returned.
    Otherwise the gore is split across multiple pages with a small overlap so
    the printed sheets can be taped together.
    """
    eff_w, eff_h = _effective_page(page_w, page_h, margin)

    # Try unrotated first.
    tiles_unrot = _tile_for_dims(
        pattern.length, pattern.max_width, eff_w, eff_h, tile_overlap
    )
    tiles_rot = _tile_for_dims(
        pattern.length, pattern.max_width, eff_h, eff_w, tile_overlap
    )

    if len(tiles_unrot) <= len(tiles_rot):
        return [(x0, x1, y0, y1, False) for (x0, x1, y0, y1) in tiles_unrot]
    else:
        return [(x0, x1, y0, y1, True) for (x0, x1, y0, y1) in tiles_rot]


def _tile_for_dims(
    gore_length: float,
    gore_width: float,
    tile_w: float,
    tile_h: float,
    overlap: float,
) -> list[tuple[float, float, float, float]]:
    """Tile a gore of (length x width) into viewports of (tile_w x tile_h)."""
    if gore_length <= tile_w and gore_width <= tile_h:
        # Fits on a single page: centre the gore in the middle of the tile.
        return [(
            (tile_w - gore_length) / 2.0,
            (tile_w + gore_length) / 2.0,
            -gore_width / 2.0 - (tile_h - gore_width) / 2.0,
            gore_width / 2.0 + (tile_h - gore_width) / 2.0,
        )]

    usable_w = max(1.0, tile_w - overlap)
    usable_h = max(1.0, tile_h - overlap)

    nx = max(1, math.ceil((gore_length - tile_w) / usable_w) + 1)
    ny = max(1, math.ceil((gore_width - tile_h) / usable_h) + 1)

    tiles = []
    for ix in range(nx):
        x0 = ix * usable_w
        x1 = x0 + tile_w
        for iy in range(ny):
            y0 = -gore_width / 2.0 + iy * usable_h
            y1 = y0 + tile_h
            tiles.append((x0, x1, y0, y1))
    return tiles


def _draw_gore_rotated(
    ax: plt.Axes,
    pattern: GorePattern,
    scale: float = 1.0,
    offset: tuple[float, float] = (0.0, 0.0),
) -> None:
    """Draw the gore rotated 90° (length running up the page)."""
    ox, oy = offset

    def _tf(pts: np.ndarray) -> np.ndarray:
        # Rotate points (x, y) -> (y, x), then scale/translate.
        return pts[:, [1, 0]] * scale + np.array([ox, oy])

    outer = _tf(pattern.polygon("outer"))
    ax.add_patch(Polygon(outer, closed=True, fill=False, edgecolor="black", linewidth=1.0))

    for edge in (pattern.inner_left, pattern.inner_right):
        pts = _tf(edge)
        ax.plot(pts[:, 0], pts[:, 1], "k--", linewidth=0.6)

    # Rotated centreline: from (0,0) to (0, length) in gore space.
    p0 = _tf(np.array([[0.0, 0.0]]))[0]
    p1 = _tf(np.array([[pattern.length, 0.0]]))[0]
    ax.plot([p0[0], p1[0]], [p0[1], p1[1]], "k:", linewidth=0.5)

    ax.set_aspect("equal")
    ax.axis("off")
