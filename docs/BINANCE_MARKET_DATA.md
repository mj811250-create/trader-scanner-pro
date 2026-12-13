# Binance Spot public market-data adapter

## Scope
- Uses Binance's documented public market-data-only REST host: `https://data-api.binance.vision`.
- Reads `GET /api/v3/klines` only. No API key, account permissions, signatures, order endpoints, or trading execution.
- Supports documented Spot kline intervals and a maximum request limit of 1000.
- Normalizes exchange rows into the project's `Candle` and `MarketSnapshot` models.
- Marks a candle closed only when its exchange close timestamp is earlier than the local UTC fetch time.
- Labels the snapshot conservatively as delayed/not certified real-time. UI must show provider and fetch time.

## Example
```python
from trader_scanner.providers import BinanceSpotProvider

provider = BinanceSpotProvider()
snapshot = provider.fetch_klines("BTCUSDT", interval="1h", limit=200)
closed = [c for c in snapshot.candles if c.is_closed]
print(snapshot.provider, snapshot.fetched_at, len(closed))
```

## Operational safeguards
- Respect Binance rate-limit response headers and back off on HTTP 429; repeated violations can result in HTTP 418 bans.
- Do not poll aggressively. Cache results and stagger symbol requests.
- Treat timeouts, malformed responses, and provider errors as unavailable data, never as zero prices.
- Keep unit tests offline using mocked responses.
- Do not use this adapter to infer guaranteed execution prices or to submit trades.
- Availability and terms can vary by jurisdiction and provider policy; verify before deployment.

Official references:
- https://github.com/binance/binance-spot-api-docs/blob/master/faqs/market_data_only.md
- https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md
