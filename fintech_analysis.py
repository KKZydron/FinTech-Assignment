"""Compare adjusted closes over dates common to five financial assets."""

from datetime import datetime, timezone
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

TICKERS = {
    "PayPal": "PYPL", "Block": "XYZ", "Wise": "WISE.L",
    "Bitcoin": "BTC-USD", "Ethereum": "ETH-USD",
}
PERIODS_PER_YEAR = 252
WINDOW = 30


def sample_prices():
    """Generate fictional prices so the notebook can be run offline."""
    dates = pd.bdate_range("2024-01-02", periods=90)
    rng = np.random.default_rng(27)
    moves = rng.normal(
        [0.001, -0.0001, 0.0006, 0.0012, 0.001],
        [0.016, 0.022, 0.018, 0.038, 0.044],
        size=(len(dates), len(TICKERS)),
    )
    values = 100 * np.exp(moves.cumsum(axis=0))
    return pd.DataFrame(values, index=dates, columns=list(TICKERS))


def download_prices(start="2020-01-01", end=None):
    """Get adjusted closing prices; end date is exclusive."""
    import yfinance as yf

    if end is None:
        end = datetime.now(timezone.utc).date().isoformat()

    raw = yf.download(
        list(TICKERS.values()), start=start, end=end, auto_adjust=True,
        progress=False, threads=False, group_by="column", timeout=15,
    )
    if raw.empty or "Close" not in raw.columns.get_level_values(0):
        raise RuntimeError("Yahoo Finance returned no closing prices. Retry later or use sample mode.")

    close = raw["Close"].rename(columns={ticker: name for name, ticker in TICKERS.items()})
    missing = [name for name in TICKERS if name not in close or close[name].isna().all()]
    if missing:
        raise RuntimeError(
            "Yahoo Finance returned no prices for: " + ", ".join(missing)
            + ". Retry later or use sample mode."
        )
    return close[list(TICKERS)]


def analyse_prices(raw_prices):
    """Keep only common observation dates; never fill holidays or late listings."""
    prices = raw_prices.copy()
    prices.index = pd.DatetimeIndex(pd.to_datetime(prices.index)).tz_localize(None).normalize()
    if prices.index.has_duplicates:
        raise ValueError("Expected no more than one price per asset per date.")
    prices = prices.apply(pd.to_numeric, errors="raise").sort_index().dropna()
    if len(prices) < WINDOW + 1:
        raise ValueError(f"Need at least {WINDOW + 1} common price observations.")
    if not np.isfinite(prices.to_numpy()).all() or (prices <= 0).any().any():
        raise ValueError("All analysed prices must be finite and positive.")

    returns = prices.pct_change(fill_method=None).iloc[1:]
    growth = prices.div(prices.iloc[0])
    volatility = returns.std() * np.sqrt(PERIODS_PER_YEAR)
    rolling_volatility = returns.rolling(WINDOW).std() * np.sqrt(PERIODS_PER_YEAR)
    summary = pd.DataFrame({
        "Mean period return": returns.mean(),
        "Annualised mean return (arithmetic)": returns.mean() * PERIODS_PER_YEAR,
        "Annualised volatility": volatility,
        "Total return": growth.iloc[-1] - 1,
    })
    return prices, returns, growth, rolling_volatility, returns.corr(), summary


def export_analysis(result, out_dir, *, source, show=False):
    """Save six charts and a summary CSV, without writing any raw prices."""
    prices, returns, growth, rolling, correlation, summary = result
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    def finish(fig, ax, filename, title):
        ax.set_title(title, loc="left", fontweight="bold", pad=13)
        ax.set_title(source, loc="right", color="#465e75", fontsize=9, pad=13)
        fig.tight_layout()
        fig.savefig(out_dir / filename, dpi=160, bbox_inches="tight")
        if show:
            plt.show()
        plt.close(fig)

    with plt.style.context("seaborn-v0_8-whitegrid"):
        for table, filename, title, ylabel, percent in (
            (growth, "normalised_prices.png", "Indexed asset prices", "First observation = 1", False),
            (returns, "period_returns.png", "Returns between common dates", "Return", True),
            (rolling, "rolling_volatility.png", "Rolling annualised volatility", "30-observation window", True),
            (growth - 1, "cumulative_returns.png", "Cumulative returns", "Return since first observation", True),
        ):
            fig, ax = plt.subplots(figsize=(10, 4.8))
            table.plot(ax=ax, linewidth=1.2)
            ax.set(xlabel="Date", ylabel=ylabel)
            ax.legend(ncol=3, frameon=False)
            if percent:
                ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
            finish(fig, ax, filename, title)

        fig, ax = plt.subplots(figsize=(8.5, 4.8))
        summary["Annualised volatility"].sort_values().plot.barh(ax=ax, color="#266b82")
        ax.set_xlabel("Estimated annual volatility")
        ax.xaxis.set_major_formatter(PercentFormatter(xmax=1))
        finish(fig, ax, "volatility.png", "Annualised volatility by asset")

        fig, ax = plt.subplots(figsize=(7, 5))
        heatmap = ax.imshow(correlation, cmap="RdBu_r", vmin=-1, vmax=1)
        labels = list(correlation.columns)
        ax.set_xticks(range(len(labels)), labels, rotation=30, ha="right")
        ax.set_yticks(range(len(labels)), labels)
        for i in range(len(labels)):
            for j in range(len(labels)):
                value = correlation.iloc[i, j]
                ax.text(j, i, f"{value:.2f}" if np.isfinite(value) else "n/a",
                        ha="center", va="center", color="white" if abs(value) > .6 else "#233245")
        fig.colorbar(heatmap, ax=ax, label="Pearson correlation")
        finish(fig, ax, "correlation_heatmap.png", "Correlation of returns")

    summary.to_csv(out_dir / "fintech_summary.csv", index_label="Asset")
    return len(prices)
