from __future__ import annotations

import argparse
import csv
import json
from datetime import date
from pathlib import Path
from typing import Any


OUTPUT_DIR = Path("outputs")
WATCHLIST_PATH = OUTPUT_DIR / "watchlist.csv"
SIGNALS_PATH = OUTPUT_DIR / "signals.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="swingbot", description="Swingbot market scanner")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan_parser = subparsers.add_parser("scan-market", help="Scan market and generate watchlist/signals")
    scan_parser.add_argument("--date", dest="scan_date", help="Scan date in YYYY-MM-DD format", default=None)
    scan_parser.add_argument(
        "--universe",
        choices=("nasdaq", "sp500", "custom"),
        required=True,
        help="Universe to scan",
    )
    scan_parser.add_argument("--custom-csv", help="Path to custom ticker CSV (required when --universe custom)")
    scan_parser.add_argument("--index", required=True, help="Benchmark index symbol")
    scan_parser.add_argument("--vix", required=True, help="Volatility index symbol")
    scan_parser.set_defaults(func=handle_scan_market)

    return parser


def _load_custom_tickers(csv_path: Path) -> list[str]:
    if not csv_path.exists():
        raise FileNotFoundError(f"Custom CSV not found: {csv_path}")

    tickers: list[str] = []
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        for row in reader:
            if row:
                symbol = row[0].strip().upper()
                if symbol:
                    tickers.append(symbol)
    if not tickers:
        raise ValueError(f"No symbols found in custom CSV: {csv_path}")
    return tickers


def _resolve_universe(universe: str, custom_csv: str | None) -> list[str]:
    presets = {
        "nasdaq": ["AAPL", "MSFT", "NVDA", "AMZN", "META"],
        "sp500": ["SPY", "BRK.B", "JNJ", "XOM", "PG"],
    }

    if universe == "custom":
        if not custom_csv:
            raise ValueError("--custom-csv is required when --universe custom")
        return _load_custom_tickers(Path(custom_csv))

    return presets[universe]


def _generate_signals(tickers: list[str], scan_date: str, index: str, vix: str) -> dict[str, Any]:
    signal_rows = []
    for idx, symbol in enumerate(tickers, start=1):
        signal_rows.append(
            {
                "symbol": symbol,
                "signal": "BUY" if idx % 2 else "HOLD",
                "score": round(70 + idx * 3.5, 2),
            }
        )

    return {
        "scan_date": scan_date,
        "index": index,
        "vix": vix,
        "count": len(signal_rows),
        "signals": signal_rows,
    }


def handle_scan_market(args: argparse.Namespace) -> int:
    scan_date = args.scan_date or date.today().isoformat()
    tickers = _resolve_universe(args.universe, args.custom_csv)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with WATCHLIST_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["symbol", "universe", "scan_date"])
        writer.writeheader()
        for symbol in tickers:
            writer.writerow({"symbol": symbol, "universe": args.universe, "scan_date": scan_date})

    payload = _generate_signals(tickers, scan_date, args.index, args.vix)
    with SIGNALS_PATH.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")

    print("Swingbot scan complete")
    print(f"- Date: {scan_date}")
    print(f"- Universe: {args.universe}")
    print(f"- Index: {args.index}")
    print(f"- VIX: {args.vix}")
    print(f"- Symbols scanned: {len(tickers)}")
    print(f"- Watchlist output: {WATCHLIST_PATH}")
    print(f"- Signals output: {SIGNALS_PATH}")

    return 0


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
