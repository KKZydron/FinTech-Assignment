# FinTech Market Analysis

A Python notebook comparing PayPal, Block, Wise, Bitcoin and Ethereum. It shows how to align market data, quantify risk and return, and present the results in a set of charts.

![Indexed prices on synthetic data](docs/sample-indexed-prices.png)

*Preview uses reproducible synthetic data, not market observations.*

## Run the notebook

Use Python 3.12 or newer. From this directory, create a virtual environment and install the dependencies:

    python -m venv .venv

Activate it with **Windows PowerShell:** `.venv\Scripts\Activate.ps1` or **macOS/Linux:** `source .venv/bin/activate`. Then run:

    python -m pip install -r requirements.txt
    python -m jupyterlab

Open [FinTech Assignment copy (1).ipynb](FinTech%20Assignment%20copy%20%281%29.ipynb), then select **Run → Run All Cells**. The default **sample** mode works offline. It writes six charts and a summary CSV to the ignored `outputs/sample/` folder. To analyse market data, choose **live** mode in the notebook and optionally set a fixed end date (exclusive). If no end date is set, today's UTC date is excluded so an unfinished market day is not treated as a closing observation. Live mode needs network access to Yahoo Finance and reports missing series instead of silently continuing with an incomplete download.

For a headless run and checks after installing dependencies:

    jupyter nbconvert --to notebook --execute --output-dir outputs "FinTech Assignment copy (1).ipynb"
    python -m unittest discover -s tests -v

## What the analysis does

- Uses adjusted closes and dates where all five instruments have observations. Starts comparisons at the first common date and does not fill missing prices or use crypto-only weekends.
- Compares indexed prices and cumulative returns rather than plotting raw prices across currencies and price scales. Returns remain in each asset's quote currency, not an FX-adjusted investor return.
- Calculates return correlations and volatility over 30 common observations. The usual 252-session scaling is an approximation for this shared calendar, not a forecast or a promise of risk. Correlation does not establish causation.
- Excludes Revolut because private funding-round valuations are not comparable to daily traded closing prices.

Live prices are obtained through [yfinance](https://ranaroussi.github.io/yfinance/). Check the provider's terms before sharing downloaded data or outputs based on it. This project includes an illustrative synthetic chart rather than redistributing live data. This is educational work, not investment advice.
