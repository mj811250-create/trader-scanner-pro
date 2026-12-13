"""Command-line interface for the read-only scanner."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict
from pathlib import Path

from .scan import scan_crypto


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="trader-scanner", description="Read-only crypto technical scanner")
    parser.add_argument("--symbols", default="BTCUSDT,ETHUSDT,SOLUSDT,XRPUSDT,BNBUSDT",
                        help="comma-separated Binance Spot symbols")
    parser.add_argument("--interval", default="1h",
                        choices=["1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d", "3d", "1w"])
    parser.add_argument("--limit", type=int, default=250, help="candles to request (50..1000)")
    parser.add_argument("--format", choices=["table", "json", "csv"], default="table")
    parser.add_argument("--output", help="optional output file; defaults to stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    symbols = tuple(dict.fromkeys(s.strip().upper() for s in args.symbols.split(",") if s.strip()))
    if not symbols:
        print("No symbols supplied", file=sys.stderr)
        return 2
    if not 50 <= args.limit <= 1000:
        print("--limit must be between 50 and 1000", file=sys.stderr)
        return 2
    report = scan_crypto(symbols, interval=args.interval, limit=args.limit)
    if args.format == "json":
        payload = {
            "results": [item.to_dict() for item in report.results],
            "failures": [asdict(item) for item in report.failures],
        }
        rendered = json.dumps(payload, indent=2)
    elif args.format == "csv":
        import io
        buffer = io.StringIO()
        fields = list(report.results[0].to_dict()) if report.results else [
            "symbol", "timeframe", "provider", "close", "ema20", "ema50", "rsi14",
            "trend", "momentum", "score", "observation", "fetched_at", "delayed"
        ]
        writer = csv.DictWriter(buffer, fieldnames=fields)
        writer.writeheader()
        for item in report.results:
            writer.writerow(item.to_dict())
        rendered = buffer.getvalue()
    else:
        lines = ["SYMBOL     CLOSE          EMA20          EMA50          RSI14  TREND    SCORE  OBSERVATION"]
        for item in report.results:
            lines.append(f"{item.symbol:<10} {str(item.close):<14} {str(item.ema20):<14} "
                         f"{str(item.ema50):<14} {item.rsi14:>5.1f}  {item.trend:<8} "
                         f"{item.score:>3}    {item.observation}")
        if report.failures:
            lines.append("\nFailures:")
            lines.extend(f"- {failure.symbol}: {failure.error}" for failure in report.failures)
        rendered = "\n".join(lines)
    if args.output:
        Path(args.output).write_text(rendered + ("" if rendered.endswith("\n") else "\n"), encoding="utf-8")
    else:
        print(rendered)
    return 0 if report.results else 1


if __name__ == "__main__":
    raise SystemExit(main())
