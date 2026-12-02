"""Relief-from-royalty (RfR) brand valuation and implied-royalty solver.

Every value produced here is HYPOTHETICAL: it depends on assumptions chosen by the user, not on company forecasts.

Value of a trademark over a finite life N (years), mid-year convention off by default:
    V = sum_{t=1..N} R_t * rho * (1 - tau) / (1 + r)^t                                   (1)
    R_t = R_0 * prod_{s=1..t} (1 + g_s),  g_s fading linearly from g_1 to g_L over years 1..F, then g_L   (2)
Optional tax amortisation benefit (TAB) for a 15-year straight-line tax life (US Section 197):
    V_TAB = V * AF,  AF = 1 / (1 - tau * PV(1/15 annuity over 15 years at r))                (3)
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RfRInputs:
    base_revenue: float          # R_0, USD m, annual
    royalty: float               # rho, share of revenue
    discount: float              # r
    tax: float = 0.25            # tau
    life: int = 15               # N, years (e.l.f. assigned 15 years to both trademarks)
    g_first: float = 0.20        # g_1
    g_long: float = 0.03         # g_L
    fade_years: int = 5          # F
    tab: bool = False


def growth_path(p: RfRInputs) -> list[float]:
    out = []
    for t in range(1, p.life + 1):
        if t <= p.fade_years:
            w = (t - 1) / max(p.fade_years - 1, 1)
            out.append(p.g_first + (p.g_long - p.g_first) * w)
        else:
            out.append(p.g_long)
    return out


def revenues(p: RfRInputs) -> list[float]:
    r, out = p.base_revenue, []
    for g in growth_path(p):
        r *= 1 + g
        out.append(r)
    return out


def tab_factor(r: float, tau: float, tax_life: int = 15) -> float:
    pv = sum((1 / tax_life) / (1 + r) ** t for t in range(1, tax_life + 1))
    return 1 / (1 - tau * pv)


def value(p: RfRInputs) -> float:
    v = sum(R * p.royalty * (1 - p.tax) / (1 + p.discount) ** t for t, R in enumerate(revenues(p), 1))
    return v * tab_factor(p.discount, p.tax) if p.tab else v


def implied_royalty(target: float, p: RfRInputs, lo: float = 0.0, hi: float = 0.5) -> float | None:
    """Royalty rate at which value(p) equals target (value is linear in royalty, so this is exact)."""
    unit = value(RfRInputs(**{**p.__dict__, "royalty": 1.0}))
    if unit <= 0:
        return None
    rho = target / unit
    return rho if lo <= rho <= hi else None
