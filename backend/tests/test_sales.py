import unittest
import pandas as pd
from scripts.prepare_sales import demo, prepare


class Pipeline(unittest.TestCase):
    def test_daily(self):
        raw = demo().iloc[:10]
        data = prepare(pd.concat([raw, raw.iloc[:1]]))
        self.assertEqual(data.units.sum(), raw.units.sum())
        self.assertEqual(data.lag_7[7], raw.units.iloc[0])
        self.assertAlmostEqual(data.mean_7[7], raw.units.iloc[:7].mean())
        self.assertEqual(prepare(raw.drop(index=3)).units[3], 0)
        with self.assertRaises(ValueError):
            prepare(pd.concat([raw, raw.iloc[:1].assign(units=-2)]))

