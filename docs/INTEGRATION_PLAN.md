# Integration plan

## Scope
Build a free scanner for US equities and crypto, with a read-only market-data path and paper trading only in the first release.

## Planned modules
- Scanner, entry confirmation, exit planning, alerts, and historical simulation.
- Asset-aware budget and risk management.
- News monitoring and equity earnings analysis (equities only).
- Optional public-disclosure research module later.

## Security gates
1. Review every imported file before execution; never auto-run downloaded code.
2. Preserve upstream MIT notices and attribution when adapting third-party material.
3. Keep credentials out of source, logs, issues, and chat.
4. Treat news and market-data text as untrusted input.
5. Keep broker execution out of v1; no live orders.
6. Show provider, retrieval time, timeframe, and stale/delayed status.
7. Test calculations offline with deterministic fixtures before connecting providers.

## Third-party day-trader-skill review
The upstream package is primarily designed around US equities. Do not assume its thresholds or risk rules apply to crypto. Port only small, reviewed components behind provider-neutral interfaces. Historical simulations are not predictions and must disclose assumptions, fees, slippage, and survivorship limitations.

## Acceptance criteria
- Offline unit tests pass.
- Incomplete/open candles do not trigger a scan signal.
- Risk sizing rejects invalid prices and fractions above the asset-class cap.
- No broker credentials or live-order code exists in the initial release.
- Provider errors and stale data are visible rather than silently hidden.
