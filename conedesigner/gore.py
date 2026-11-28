"""Gore (surface strip) development for a nosecone.

The nosecone surface is sliced into `num_gores` identical strips running from the
apex to the base.  Each strip is then flattened into a 2-D paper/fiberglass
pattern by preserving:

* the meridian (centreline) arc length, and
* the circumferential arc width at each station.

This gives a good approximation for the small angular widths typical of
fiberglass gores (usually 6-12 gores around the circumference).
"""

from __future__ import annotations

import numpy as np

from conedesigner.nosecone import NoseCone


class GorePattern:
    """A developed flat pattern for one gore."""

    def __init__(
        self,
        nosecone: NoseCone,
        num_gores: int = 6,
        overlap: float = 0.0,
        resolution: int = 800,
    ):
        if num_gores < 2:
            raise ValueError("at least two gores are required")
        if overlap < 0:
            raise ValueError("overlap cannot be negative")

        self.nosecone = nosecone
        self.num_gores = int(num_gores)
        self.overlap = float(overlap)
        self.resolution = int(resolution)

        self._compute()

    def _compute(self) -> None:
        x, r, s = self.nosecone.meridian_data(self.resolution)
        self.x = x
        self.r = r
        self.s = s

        # Half the angular width of one gore.
        self.half_angle = np.pi / self.num_gores

        # Half-width of the *true* surface strip at each station.
        self.inner_w = r * self.half_angle

        # Half-width of the cut line, including side overlap.
        self.outer_w = self.inner_w.copy()
        if self.overlap > 0:
            # Add half the overlap to each side; keep the apex as a point.
            self.outer_w[1:] += self.overlap / 2.0

        # Develop both edges in the plane.
        self.inner_left, self.inner_right = self._develop_edges(s, self.inner_w)
        self.outer_left, self.outer_right = self._develop_edges(s, self.outer_w)

        self.length = float(s[-1])
        self.max_width = float(2.0 * self.outer_w[-1])

    @staticmethod
    def _develop_edges(
        s: np.ndarray, w: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray]:
        """Flatten a strip of half-width `w` along meridian arc `s`.

        Returns (left_edge, right_edge) as (N, 2) arrays.  The centreline lies
        on the x-axis from (0, 0) to (s[-1], 0).
        """
        n = len(s)
        left = np.zeros((n, 2))
        right = np.zeros((n, 2))

        left[0] = [s[0], 0.0]
        right[0] = [s[0], 0.0]

        for i in range(n - 1):
            a = w[i]
            b = w[i + 1]
            d = s[i + 1] - s[i]
            if d <= 0:
                left[i + 1] = left[i]
                right[i + 1] = right[i]
                continue

            # Intersect two circles of radius `d`: one centred at the previous
            # edge point and one at the next centreline point (radius b).
            x_proj = (a * a + d * d - b * b) / (2.0 * d)
            h_sq = a * a - x_proj * x_proj
            if h_sq < 0.0:
                h_sq = 0.0
            h = np.sqrt(h_sq)

            cx = s[i] + x_proj
            left[i + 1] = [cx, h]
            right[i + 1] = [cx, -h]

        return left, right

    def polygon(self, edge: str = "outer") -> np.ndarray:
        """Return a closed polygon for the requested gore outline.

        `edge` is either ``'outer'`` (cut line, includes overlap) or
        ``'inner'`` (true fabric edge).
        """
        if edge == "outer":
            left, right = self.outer_left, self.outer_right
        elif edge == "inner":
            left, right = self.inner_left, self.inner_right
        else:
            raise ValueError("edge must be 'outer' or 'inner'")
        return np.vstack([left, right[::-1]])

    def summary(self) -> dict[str, float]:
        """Key dimensions of the developed gore."""
        return {
            "length": self.length,
            "max_width": self.max_width,
            "base_width": float(2.0 * self.outer_w[-1]),
            "tip_width": float(2.0 * self.outer_w[0]),
            "num_gores": self.num_gores,
        }
