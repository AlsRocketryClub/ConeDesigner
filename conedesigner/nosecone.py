"""Nosecone geometry definitions.

All dimensions are assumed to be in millimetres internally.
"""

from __future__ import annotations

import numpy as np


SHAPE_TYPES = [
    "conical",
    "ogive",
    "elliptical",
    "parabolic",
    "power",
    "von_karman",
]

SHAPE_PARAM_HINTS = {
    "conical": None,
    "ogive": None,
    "elliptical": None,
    "parabolic": ("shape factor k", 0.5),
    "power": ("exponent n", 0.5),
    "von_karman": None,
}


class NoseCone:
    """A body-of-revolution nosecone defined by length, diameter and shape."""

    def __init__(
        self,
        length: float,
        diameter: float,
        shape: str = "ogive",
        shape_param: float | None = None,
    ):
        if length <= 0:
            raise ValueError("length must be positive")
        if diameter <= 0:
            raise ValueError("diameter must be positive")
        if shape not in SHAPE_TYPES:
            raise ValueError(f"unknown shape {shape!r}")

        self.length = float(length)
        self.diameter = float(diameter)
        self.radius = self.diameter / 2.0
        self.shape = shape
        self.shape_param = shape_param

    def __repr__(self) -> str:
        return (
            f"NoseCone(length={self.length:.3f}, diameter={self.diameter:.3f}, "
            f"shape={self.shape!r})"
        )

    def radius_at(self, x: np.ndarray | float) -> np.ndarray | float:
        """Local radius as a function of axial distance x from the tip."""
        x = np.asarray(x, dtype=float)
        R = self.radius
        L = self.length
        t = np.clip(x / L, 0.0, 1.0)

        if self.shape == "conical":
            r = R * t

        elif self.shape == "ogive":
            # Tangent ogive
            rho = (R**2 + L**2) / (2.0 * R)
            y = rho**2 - (L - x) ** 2
            y = np.maximum(y, 0.0)
            r = np.sqrt(y) + R - rho

        elif self.shape == "elliptical":
            r = R * np.sqrt(np.maximum(2.0 * t - t**2, 0.0))

        elif self.shape == "parabolic":
            k = float(self.shape_param) if self.shape_param is not None else 0.5
            if abs(2.0 - k) < 1e-9:
                k = 1.9999
            r = R * ((2.0 - k) * t - k * t**2) / (2.0 - k)

        elif self.shape == "power":
            n = float(self.shape_param) if self.shape_param is not None else 0.5
            r = R * np.power(np.maximum(t, 0.0), n)

        elif self.shape == "von_karman":
            theta = np.arccos(np.clip(1.0 - 2.0 * t, -1.0, 1.0))
            r = R / np.sqrt(np.pi) * np.sqrt(theta - np.sin(2.0 * theta) / 2.0)

        else:
            raise ValueError(f"unknown shape {self.shape!r}")

        # Clamp to physical bounds
        return np.where(x < 0.0, 0.0, np.where(x > L, R, r))

    def profile(self, n: int = 500) -> tuple[np.ndarray, np.ndarray]:
        """Return (x, radius) arrays along the axis."""
        x = np.linspace(0.0, self.length, max(3, int(n)))
        return x, self.radius_at(x)

    def meridian_data(self, n: int = 500) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return (x, radius, meridian_arc_length) arrays.

        The arc length is measured along the surface from the tip.
        """
        x, r = self.profile(n)
        dx = np.diff(x)
        dr = np.diff(r)
        ds = np.sqrt(dx * dx + dr * dr)
        s = np.concatenate(([0.0], np.cumsum(ds)))
        return x, r, s

    def volume(self, n: int = 500) -> float:
        """Approximate enclosed volume."""
        x, r = self.profile(n)
        return float(np.trapezoid(np.pi * r**2, x))

    def surface_area(self, n: int = 500) -> float:
        """Approximate external surface area."""
        x, r, s = self.meridian_data(n)
        # A = 2π ∫ r ds
        return float(2.0 * np.pi * np.trapezoid(r, s))
