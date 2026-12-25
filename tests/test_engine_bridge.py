from datetime import datetime, timedelta, timezone
from decimal import Decimal
import unittest

from src.quant_alternative_data.evaluation.engine_bridge import sizing
from src.quant_alternative_data.evaluation.pit_panel import snapshot


def fixture():
    cutoff = datetime(2025, 1, 1, tzinfo=timezone.utc)
    early = cutoff - timedelta(days=1)
    rows = [dict(security=code, fiscal_year=2023, announcement_id=code,
                 published_at=early, received_at=early,
                 values=dict(rd=rate, inventory=None, supplier_concentration=None))
            for code, rate in (("AAA", 2), ("BBB", 1))]
    signals = snapshot(rows, cutoff, "rd")
    positions = {code: (0, Decimal("10"), early, 1) for code in signals}
    return dict(signals=signals, positions=positions, cutoff=cutoff, currency="CNY",
                cash=Decimal("1000"), weight=Decimal("1"), fee_bps=Decimal("10"))


class BridgeTests(unittest.TestCase):
    def test_weights(self):
        r = sizing(**fixture())
        self.assertEqual(r["information_ts_ns"], 1735689600000000000)
        self.assertEqual([x["target_weight"] for x in r["assets"]], ["1", "0"])

    def test_rejections(self):
        for field, value in (("cash", 1000.0), ("weight", Decimal("1.01")), ("positions", {})):
            with self.assertRaises(ValueError):
                sizing(**(fixture() | {field: value}))
        inputs = fixture()
        inputs["signals"]["BBB"] = inputs["signals"]["AAA"]
        with self.assertRaises(ValueError):
            sizing(**inputs)
        inputs = fixture()
        inputs["positions"]["AAA"] = (0, Decimal("10"), inputs["cutoff"] + timedelta(seconds=1), 1)
        with self.assertRaises(ValueError):
            sizing(**inputs)
