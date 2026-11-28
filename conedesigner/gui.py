"""Tkinter GUI for ConeDesigner."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from conedesigner.exporter import PAGE_SIZES, export_pdf, export_svg
from conedesigner.gore import GorePattern
from conedesigner.nosecone import SHAPE_PARAM_HINTS, SHAPE_TYPES, NoseCone


class ConeDesignerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("ConeDesigner — Nosecone Gore Designer")
        self.root.geometry("1200x800")
        self.root.minsize(900, 600)

        self._build_ui()
        self._update_shape_param_visibility()
        self._refresh()

    def _build_ui(self) -> None:
        # Left panel: parameters
        self.left_frame = ttk.Frame(self.root, padding=10)
        self.left_frame.pack(side=tk.LEFT, fill=tk.Y)

        ttk.Label(self.left_frame, text="Nosecone parameters", font=("", 10, "bold")).pack(
            anchor=tk.W, pady=(0, 8)
        )

        self.entries: dict[str, ttk.Entry] = {}

        self._add_label_entry(self.left_frame, "Length (mm):", "length", "300")
        self._add_label_entry(self.left_frame, "Diameter (mm):", "diameter", "100")

        ttk.Label(self.left_frame, text="Shape:").pack(anchor=tk.W, pady=(4, 0))
        self.shape_var = tk.StringVar(value="ogive")
        self.shape_combo = ttk.Combobox(
            self.left_frame,
            textvariable=self.shape_var,
            values=SHAPE_TYPES,
            state="readonly",
        )
        self.shape_combo.pack(fill=tk.X, pady=(0, 4))
        self.shape_combo.bind("<<ComboboxSelected>>", self._update_shape_param_visibility)

        self.shape_param_label = ttk.Label(self.left_frame, text="Shape param:")
        self.shape_param_label.pack(anchor=tk.W, pady=(4, 0))
        self.entries["shape_param"] = ttk.Entry(self.left_frame)
        self.entries["shape_param"].pack(fill=tk.X, pady=(0, 4))

        ttk.Separator(self.left_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        ttk.Label(self.left_frame, text="Gore parameters", font=("", 10, "bold")).pack(
            anchor=tk.W, pady=(0, 8)
        )

        self._add_label_entry(self.left_frame, "Number of gores:", "num_gores", "8")
        self._add_label_entry(
            self.left_frame, "Side overlap (mm):", "overlap", "10"
        )
        self._add_label_entry(
            self.left_frame, "Resolution (pts):", "resolution", "800"
        )

        ttk.Separator(self.left_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        ttk.Label(self.left_frame, text="Export", font=("", 10, "bold")).pack(
            anchor=tk.W, pady=(0, 8)
        )

        ttk.Label(self.left_frame, text="Page size:").pack(anchor=tk.W)
        self.page_var = tk.StringVar(value="A4")
        ttk.Combobox(
            self.left_frame,
            textvariable=self.page_var,
            values=list(PAGE_SIZES.keys()),
            state="readonly",
        ).pack(fill=tk.X, pady=(0, 4))

        ttk.Label(self.left_frame, text="Orientation:").pack(anchor=tk.W)
        self.orientation_var = tk.StringVar(value="auto")
        ttk.Combobox(
            self.left_frame,
            textvariable=self.orientation_var,
            values=["auto", "portrait", "landscape"],
            state="readonly",
        ).pack(fill=tk.X, pady=(0, 4))

        ttk.Label(self.left_frame, text="Scale:").pack(anchor=tk.W)
        self.scale_var = tk.StringVar(value="fit")
        ttk.Combobox(
            self.left_frame,
            textvariable=self.scale_var,
            values=["fit", "1:1"],
            state="readonly",
        ).pack(fill=tk.X, pady=(0, 4))

        self._add_label_entry(self.left_frame, "Copies to print:", "copies", "8")
        self._add_label_entry(self.left_frame, "Page margin (mm):", "margin", "10")

        ttk.Button(
            self.left_frame, text="Update preview", command=self._refresh
        ).pack(fill=tk.X, pady=(10, 4))
        ttk.Button(
            self.left_frame, text="Export PDF…", command=self._export_pdf
        ).pack(fill=tk.X, pady=4)
        ttk.Button(
            self.left_frame, text="Export SVG…", command=self._export_svg
        ).pack(fill=tk.X, pady=4)

        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(self.left_frame, textvariable=self.status_var, wraplength=220).pack(
            anchor=tk.W, pady=(10, 0)
        )

        # Right panel: matplotlib figure
        self.right_frame = ttk.Frame(self.root)
        self.right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.fig = plt.Figure(figsize=(8, 8), dpi=100)
        self.ax_profile = self.fig.add_subplot(2, 1, 1)
        self.ax_gore = self.fig.add_subplot(2, 1, 2)

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.right_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.toolbar = NavigationToolbar2Tk(self.canvas, self.right_frame)
        self.toolbar.update()

    def _add_label_entry(
        self, parent: ttk.Frame, label: str, key: str, default: str
    ) -> None:
        ttk.Label(parent, text=label).pack(anchor=tk.W, pady=(4, 0))
        entry = ttk.Entry(parent)
        entry.insert(0, default)
        entry.pack(fill=tk.X, pady=(0, 4))
        self.entries[key] = entry

    def _update_shape_param_visibility(self, _event=None) -> None:
        shape = self.shape_var.get()
        hint = SHAPE_PARAM_HINTS[shape]
        if hint is None:
            self.shape_param_label.config(text="Shape param: (not used)")
            self.entries["shape_param"].config(state="disabled")
        else:
            name, default = hint
            self.shape_param_label.config(text=f"Shape param ({name}):")
            self.entries["shape_param"].config(state="normal")
            if not self.entries["shape_param"].get():
                self.entries["shape_param"].insert(0, str(default))

    def _read_float(self, key: str, positive: bool = True) -> float:
        text = self.entries[key].get().strip()
        try:
            value = float(text)
        except ValueError as exc:
            raise ValueError(f"{key} must be a number") from exc
        if positive and value <= 0:
            raise ValueError(f"{key} must be positive")
        return value

    def _read_int(self, key: str, min_value: int = 1) -> int:
        text = self.entries[key].get().strip()
        try:
            value = int(text)
        except ValueError as exc:
            raise ValueError(f"{key} must be an integer") from exc
        if value < min_value:
            raise ValueError(f"{key} must be at least {min_value}")
        return value

    def _make_design(self) -> tuple[NoseCone, GorePattern]:
        length = self._read_float("length")
        diameter = self._read_float("diameter")
        shape = self.shape_var.get()

        shape_param_text = self.entries["shape_param"].get().strip()
        shape_param = float(shape_param_text) if shape_param_text else None

        nosecone = NoseCone(length, diameter, shape=shape, shape_param=shape_param)

        num_gores = self._read_int("num_gores", min_value=2)
        overlap = self._read_float("overlap", positive=False)
        resolution = self._read_int("resolution", min_value=50)

        pattern = GorePattern(
            nosecone,
            num_gores=num_gores,
            overlap=overlap,
            resolution=resolution,
        )
        return nosecone, pattern

    def _refresh(self) -> None:
        try:
            nosecone, pattern = self._make_design()
        except ValueError as exc:
            self.status_var.set(f"Input error: {exc}")
            return

        self._draw_profile(self.ax_profile, nosecone)
        self._draw_gore(self.ax_gore, pattern)
        self.fig.tight_layout()
        self.canvas.draw()

        summary = pattern.summary()
        self.status_var.set(
            f"Gore length {summary['length']:.1f} mm, "
            f"width {summary['max_width']:.1f} mm, "
            f"surface area {nosecone.surface_area():.0f} mm²"
        )

    @staticmethod
    def _draw_profile(ax: plt.Axes, nosecone: NoseCone) -> None:
        ax.clear()
        x, r = nosecone.profile(400)
        ax.fill_between(x, -r, r, color="#dbeafe", edgecolor="#1e40af", linewidth=1.2)
        ax.plot(x, r, "b-", linewidth=1.2)
        ax.plot(x, -r, "b-", linewidth=1.2)
        ax.set_aspect("equal")
        ax.set_title("Nosecone side profile")
        ax.set_xlabel("Length (mm)")
        ax.set_ylabel("Radius (mm)")
        ax.grid(True, linestyle=":", linewidth=0.5)

    @staticmethod
    def _draw_gore(ax: plt.Axes, pattern: GorePattern) -> None:
        ax.clear()
        outer = pattern.polygon("outer")
        inner = pattern.polygon("inner")
        ax.fill(
            outer[:, 0], outer[:, 1], facecolor="#f0fdf4", edgecolor="black", linewidth=1.2
        )
        ax.plot(inner[:, 0], inner[:, 1], "k--", linewidth=0.7)
        ax.plot([0.0, pattern.length], [0.0, 0.0], "k:", linewidth=0.6)
        ax.set_aspect("equal")
        ax.set_title("Developed gore pattern")
        ax.set_xlabel("Length along surface (mm)")
        ax.set_ylabel("Width (mm)")
        ax.grid(True, linestyle=":", linewidth=0.5)

    def _export_pdf(self) -> None:
        filename = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            title="Export gores as PDF",
        )
        if not filename:
            return
        try:
            nosecone, pattern = self._make_design()
            count = self._read_int("copies", min_value=1)
            margin = self._read_float("margin", positive=False)
            export_pdf(
                nosecone,
                pattern,
                filename,
                count=count,
                page=self.page_var.get(),
                orientation=self.orientation_var.get(),
                scale_mode=self.scale_var.get(),
                margin=margin,
            )
            self.status_var.set(f"Exported PDF: {os.path.basename(filename)}")
        except Exception as exc:  # pylint: disable=broad-except
            messagebox.showerror("Export failed", str(exc))
            self.status_var.set(f"Export failed: {exc}")

    def _export_svg(self) -> None:
        filename = filedialog.asksaveasfilename(
            defaultextension=".svg",
            filetypes=[("SVG files", "*.svg")],
            title="Export gore as SVG",
        )
        if not filename:
            return
        try:
            _, pattern = self._make_design()
            export_svg(
                pattern,
                filename,
                page=self.page_var.get(),
                orientation=self.orientation_var.get(),
                scale_mode=self.scale_var.get(),
                margin=self._read_float("margin", positive=False),
            )
            self.status_var.set(f"Exported SVG: {os.path.basename(filename)}")
        except Exception as exc:  # pylint: disable=broad-except
            messagebox.showerror("Export failed", str(exc))
            self.status_var.set(f"Export failed: {exc}")


def main() -> None:
    root = tk.Tk()
    app = ConeDesignerApp(root)  # noqa: F841
    root.mainloop()


if __name__ == "__main__":
    main()
