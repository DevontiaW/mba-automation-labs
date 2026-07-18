"""Stockholders' equity (DeFond 3e, Ch. 10).

Stock issuance (par + additional paid-in capital), treasury stock at cost,
stock splits, and dividend allocation between preferred and common
(including cumulative arrears).
"""


def issue_common(shares: float, par: float, price: float) -> dict:
    """Cash in; par value to Common Stock, the excess to APIC."""
    if shares <= 0 or par < 0 or price < par:
        raise ValueError("need positive shares and price at or above par")
    return {
        "cash": shares * price,
        "common_stock": shares * par,
        "apic": shares * (price - par),
    }


def treasury_purchase(shares: float, price: float) -> float:
    """Cost method: treasury stock recorded at cost (a contra-equity)."""
    if shares <= 0 or price <= 0:
        raise ValueError("need positive shares and price")
    return shares * price


def treasury_reissue(shares: float, cost_per_share: float,
                     price: float) -> dict:
    """Reissue above cost credits APIC-Treasury; NEVER a gain on the income
    statement: a company cannot profit from its own stock."""
    if shares <= 0 or cost_per_share <= 0 or price < 0:
        raise ValueError("need positive shares and costs")
    return {
        "cash": shares * price,
        "treasury_stock_reduction": shares * cost_per_share,
        "apic_treasury": shares * (price - cost_per_share),
    }


def stock_split(shares_outstanding: float, ratio: float, par: float) -> dict:
    """A split multiplies shares and divides par; total par is unchanged
    and NO journal entry is required (memo only)."""
    if shares_outstanding <= 0 or ratio <= 0 or par <= 0:
        raise ValueError("need positive shares, ratio, and par")
    return {
        "new_shares": shares_outstanding * ratio,
        "new_par": par / ratio,
        "total_par_unchanged": shares_outstanding * par,
    }


def allocate_dividends(total_declared: float, preferred_shares: float,
                       preferred_par: float, preferred_rate: float,
                       years_in_arrears: float = 0,
                       cumulative: bool = True) -> dict:
    """Split a declared dividend: cumulative preferred collects arrears plus
    the current year before common sees a dollar."""
    if total_declared < 0:
        raise ValueError("declared dividend cannot be negative")
    annual_preferred = preferred_shares * preferred_par * preferred_rate
    preferred_due = annual_preferred * ((years_in_arrears if cumulative else 0) + 1)
    to_preferred = min(total_declared, preferred_due)
    return {
        "preferred": to_preferred,
        "common": total_declared - to_preferred,
        "preferred_still_in_arrears": max(0.0, preferred_due - to_preferred),
    }
