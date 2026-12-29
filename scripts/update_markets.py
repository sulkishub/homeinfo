"""Fetch the two verified Yahoo Finance symbols for the personal dashboard."""
from datetime import datetime, timezone
from pathlib import Path
import json
import math
import sys
import yfinance as yf

SYMBOLS = {"omx": "^OMXHPI", "world": "^990100-USD-STRD"}
FILE = Path("site/market-data.json")

def get_series(symbol):
    frame = yf.Ticker(symbol).history(period="2y", interval="1d", auto_adjust=False, actions=False, timeout=20)
    if "Close" not in frame.columns:
        raise ValueError(f"No prices for {symbol}")
    rows = []
    for stamp, raw in frame["Close"].items():
        value = float(raw)
        if math.isfinite(value) and value > 0:
            rows.append([stamp.strftime("%Y-%m-%d"), round(value, 4)])
    rows = sorted({row[0]:row for row in rows}.values())
    if len(rows) < 2:
        raise ValueError(f"Too few prices for {symbol}")
    # More than one year to preserve the preceding trading day's baseline.
    return rows[-380:]

def main():
    output = {"updated": datetime.now(timezone.utc).isoformat(), "indices": {}}
    failures = []
    for key, symbol in SYMBOLS.items():
        try:
            rows = get_series(symbol)
            output["indices"][key] = {"symbol":symbol, "rows":rows}
            print(f"{key}: {len(rows)} dates, latest {rows[-1][0]}")
        except Exception as exc:
            print(f"{symbol}: {exc}", file=sys.stderr)
            output["indices"][key] = {"symbol":symbol, "rows":[], "error":"Data source unavailable"}
            failures.append(key)
    # Do not publish a blank data set if both sources fail. The previous
    # successful Pages deployment will remain online.
    if len(failures) == len(SYMBOLS):
        raise SystemExit("Neither index could be downloaded; keeping previous deployment.")
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(output,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")

if __name__ == "__main__":
    main()
