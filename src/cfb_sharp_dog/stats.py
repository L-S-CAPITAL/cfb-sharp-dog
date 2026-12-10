"""Record / ROI / significance helpers."""
from __future__ import annotations

import math
from dataclasses import dataclass

from .signal import BREAKEVEN


def binom_sf(k: int, n: int, p: float) -> float:
    """P(X >= k) for X ~ Binomial(n, p)."""
    if n <= 0:
        return float("nan")
    return sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(max(k, 0), n + 1))


@dataclass
class Record:
    w: int = 0
    l: int = 0
    p: int = 0
    pnl: float = 0.0  # units, 1u flat stake at -110

    @property
    def n(self):
        return self.w + self.l + self.p

    @property
    def cover_pct(self):
        return 100 * self.w / (self.w + self.l) if (self.w + self.l) else float("nan")

    @property
    def roi_pct(self):
        return 100 * self.pnl / self.n if self.n else float("nan")

    @property
    def p_value(self):
        """One-sided: chance of >= w covers in w+l decisions if the true cover rate were the 52.38% breakeven.
        Pushes are excluded from the trial count."""
        return binom_sf(self.w, self.w + self.l, BREAKEVEN)

    def add(self, g: dict):
        if g["ats"] == "W":
            self.w += 1
        elif g["ats"] == "L":
            self.l += 1
        else:
            self.p += 1
        self.pnl += g["pnl"]

    def fmt(self) -> str:
        if not self.n:
            return "n=0"
        return (f"n={self.n:3d}  ATS {self.w}-{self.l}-{self.p}  cover {self.cover_pct:5.1f}%  "
                f"ROI {self.roi_pct:+6.1f}%  p={self.p_value:.3f}")


def record(graded: list) -> Record:
    r = Record()
    for g in graded:
        r.add(g)
    return r
