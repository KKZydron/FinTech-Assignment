import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from fintech_analysis import (
    TICKERS, analyse_prices, download_prices, export_analysis, sample_prices,
)


class AnalysisTests(unittest.TestCase):
    def test_returns_and_no_filling(self):
        prices = sample_prices()
        prices.iloc[0, 0] = np.nan
        prices.iloc[15, 1] = np.nan
        common, returns, growth, rolling, correlation, summary = analyse_prices(prices)
        self.assertEqual(len(common), 88)
        self.assertNotIn(prices.index[15], common.index)
        np.testing.assert_allclose(growth.iloc[0], 1)
        np.testing.assert_allclose(returns.iloc[0], common.iloc[1] / common.iloc[0] - 1)
        np.testing.assert_allclose(summary["Total return"], common.iloc[-1] / common.iloc[0] - 1)
        np.testing.assert_allclose(summary["Annualised volatility"], returns.std() * np.sqrt(252))
        self.assertTrue(rolling.iloc[:29].isna().all().all())
        self.assertTrue(rolling.iloc[29].notna().all())
        np.testing.assert_allclose(np.diag(correlation), 1)

    def test_bad_prices_and_short_series(self):
        prices = sample_prices()
        with self.assertRaisesRegex(ValueError, "common price observations"):
            analyse_prices(prices.iloc[:30])
        prices.iloc[40, 2] = 0
        with self.assertRaisesRegex(ValueError, "finite and positive"):
            analyse_prices(prices)

    def test_live_partial_download_raises(self):
        prices = sample_prices().rename(columns=TICKERS)
        prices["XYZ"] = np.nan
        raw = pd.concat({"Close": prices}, axis=1)
        with patch("yfinance.download", return_value=raw):
            with self.assertRaisesRegex(RuntimeError, "Block"):
                download_prices()

    def test_live_download_clean_fixture(self):
        prices = sample_prices()
        raw = pd.concat({"Close": prices.rename(columns=TICKERS)}, axis=1)
        with patch("yfinance.download", return_value=raw):
            pd.testing.assert_frame_equal(download_prices(), prices)

    def test_exports(self):
        with tempfile.TemporaryDirectory() as folder:
            export_analysis(analyse_prices(sample_prices()), folder, source="SYNTHETIC SAMPLE")
            files = list(Path(folder).glob("*.png"))
            self.assertEqual(len(files), 6)
            self.assertTrue(all(f.stat().st_size > 1000 for f in files))
            summary = pd.read_csv(Path(folder) / "fintech_summary.csv")
            self.assertEqual(list(summary["Asset"]), list(TICKERS))


if __name__ == "__main__":
    unittest.main()
