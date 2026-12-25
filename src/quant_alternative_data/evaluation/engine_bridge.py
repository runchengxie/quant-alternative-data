"""Create a long-only sizing_request.v1. Never send orders or compute a ledger."""
from datetime import datetime, timezone
from decimal import Decimal

from .factor_probe import Signal, _finite
from ..universe.selection import _aware, _text


def nanos(moment):
    if not _aware(moment):
        raise ValueError("Expected aware timestamp")
    delta = moment.astimezone(timezone.utc) - datetime(1970, 1, 1, tzinfo=timezone.utc)
    return (delta.days * 86400 + delta.seconds) * 10**9 + delta.microseconds * 1000


def sizing(signals, positions, cutoff, *, currency, cash, fee_bps, weight):
    """Use caller's decimal weight per leader. Include zero targets for every other asset.

    positions maps symbols to (held integer, decimal price, price timestamp, lot).
    All maximum signals share the same supplied weight. An all-tie is rejected.
    """
    if currency not in ("USD", "CNY") or not signals or signals.keys() != positions.keys():
        raise ValueError("Supply one signal per asset and a supported currency")
    if not all(isinstance(x, Decimal) and x.is_finite() and x >= 0 for x in (weight, cash, fee_bps)):
        raise ValueError("Expected non-negative decimal inputs")
    ts = nanos(cutoff)
    for name, s in signals.items():
        if not _text(name) or not isinstance(s, Signal) or not _finite(s.value) or nanos(s.known_at) >= ts:
            raise ValueError("Invalid or late signal")
    high = max(s.value for s in signals.values())
    count = sum(s.value == high for s in signals.values())
    if count == len(signals) or not weight or weight.as_integer_ratio()[0] * count > weight.as_integer_ratio()[1]:
        raise ValueError("No distinction or invalid weights")
    assets = []
    for name in sorted(positions):
        held, price, observed, lot = positions[name]
        if type(held) is not int or held < 0 or type(lot) is not int or lot <= 0:
            raise ValueError("Invalid holding or lot")
        if not isinstance(price, Decimal) or not price.is_finite() or price <= 0 or nanos(observed) > ts:
            raise ValueError("Invalid or late price")
        assets.append(dict(symbol=name, held_quantity=str(held), reference_price=format(price, "f"),
                           price_ts_ns=nanos(observed), buy_lot=lot,
                           target_weight=format(weight, "f") if signals[name].value == high else "0"))
    return dict(schema_version="sizing_request.v1", currency=currency, information_ts_ns=ts,
                cash=format(cash, "f"), fee_bps=format(fee_bps, "f"), assets=assets)
