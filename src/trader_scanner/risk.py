"""Asset-aware risk sizing. This computes quantities; it never places orders."""
from decimal import Decimal
from .models import AssetClass


DEFAULT_RISK_CAP = {
    AssetClass.EQUITY: Decimal("0.01"),
    AssetClass.CRYPTO: Decimal("0.005"),
}


def position_size(
    *, equity: Decimal, entry: Decimal, stop: Decimal,
    asset_class: AssetClass, risk_fraction: Decimal | None = None,
) -> Decimal:
    if equity <= 0 or entry <= 0 or stop <= 0:
        raise ValueError("equity, entry, and stop must be positive")
    if entry == stop:
        raise ValueError("entry and stop must differ")
    cap = DEFAULT_RISK_CAP[asset_class]
    fraction = cap if risk_fraction is None else risk_fraction
    if fraction <= 0 or fraction > cap:
        raise ValueError(f"risk_fraction must be > 0 and <= asset cap ({cap})")
    risk_per_unit = abs(entry - stop)
    return (equity * fraction) / risk_per_unit
