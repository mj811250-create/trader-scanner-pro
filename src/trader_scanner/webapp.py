"""Local-only mobile dashboard for the read-only scanner."""
from __future__ import annotations

import base64
import hmac
import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .scan import scan_crypto, scan_equities

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Trader Scanner Pro</title>
<style>
:root{color-scheme:dark;font-family:system-ui,-apple-system,sans-serif;background:#0b1020;color:#eef2ff}
*{box-sizing:border-box}body{margin:0;padding:20px;max-width:1100px;margin:auto}
header{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
h1{font-size:1.45rem;margin:8px 0}.muted{color:#9aa7c3;font-size:.9rem}
.panel{background:#151d32;border:1px solid #283553;border-radius:14px;padding:16px;margin:16px 0}
.controls{display:grid;grid-template-columns:160px 1fr 130px auto;gap:10px}
input,select,button{min-height:44px;border-radius:9px;border:1px solid #3b4b6b;background:#0d1528;color:#fff;padding:9px;font:inherit}
button{background:#5268d8;border:0;font-weight:650;cursor:pointer}
button:disabled{opacity:.5}.tablewrap{overflow-x:auto}table{width:100%;border-collapse:collapse;min-width:720px}
th,td{text-align:left;padding:11px 9px;border-bottom:1px solid #293652;font-size:.9rem}
th{color:#aab8d5;font-weight:600}.bullish{color:#61d7a1}.bearish{color:#ff8585}.mixed{color:#f2c879}
.pill{padding:4px 8px;border-radius:20px;background:#253251}.error{color:#ff9c9c;white-space:pre-wrap}
footer{margin:20px 0;color:#9aa7c3;font-size:.82rem;line-height:1.5}
@media(max-width:620px){body{padding:13px}.controls{grid-template-columns:1fr 1fr}.controls button{grid-column:1/-1}}
</style></head><body>
<header><div><h1>Trader Scanner Pro</h1><div class="muted">Read-only market scanner · Binance Spot</div></div><span class="pill" id="status">Ready</span></header>
<section class="panel"><div class="controls">
<select id="market" aria-label="Market"><option value="crypto">Crypto</option><option value="equities">US Equities (daily)</option></select><input id="symbols" aria-label="Symbols" value="BTCUSDT,ETHUSDT,SOLUSDT,XRPUSDT,BNBUSDT">
<select id="interval" aria-label="Timeframe"><option>15m</option><option selected>1h</option><option>4h</option><option>1d</option></select>
<button id="scan">Scan market</button></div><p class="muted">Enter comma-separated symbols. Scans are sequential and use completed candles only.</p></section>
<section class="panel"><div class="tablewrap"><table><thead><tr><th>Symbol</th><th>Price</th><th>EMA20</th><th>EMA50</th><th>RSI14</th><th>Trend</th><th>Score</th><th>Observation</th></tr></thead><tbody id="rows"><tr><td colspan="8" class="muted">Press Scan market to begin.</td></tr></tbody></table></div><p id="errors" class="error"></p><p id="meta" class="muted"></p></section>
<footer>Technical classifications are observations, not trade instructions or predictions. Market data may be delayed or stale. No exchange account access, API keys, order placement, or automated trading. This server binds to localhost by default.</footer>
<script>
const scanButton=document.getElementById('scan'), statusEl=document.getElementById('status');
document.getElementById('market').addEventListener('change',()=>{const equity=document.getElementById('market').value==='equities';document.getElementById('symbols').value=equity?'AAPL,MSFT,NVDA,AMZN,GOOGL':'BTCUSDT,ETHUSDT,SOLUSDT,XRPUSDT,BNBUSDT';document.getElementById('interval').disabled=equity;});
scanButton.addEventListener('click',async()=>{
 scanButton.disabled=true;statusEl.textContent='Scanning…';document.getElementById('errors').textContent='';
 try{
  const market=document.getElementById('market').value;const q=new URLSearchParams({market,symbols:document.getElementById('symbols').value,interval:document.getElementById('interval').value});
  const response=await fetch('/api/scan?'+q.toString());const payload=await response.json();
  if(!response.ok)throw new Error(payload.error||'Scan failed');
  const tbody=document.getElementById('rows');tbody.replaceChildren();
  for(const item of payload.results){
   const tr=document.createElement('tr');
   const vals=[item.symbol,item.close,item.ema20,item.ema50,Number(item.rsi14).toFixed(1),item.trend,item.score,item.observation];
   vals.forEach((value,index)=>{const td=document.createElement('td');td.textContent=String(value);if(index===7)td.className=item.observation.startsWith('bullish')?'bullish':item.observation.startsWith('bearish')?'bearish':'mixed';tr.appendChild(td)});
   tbody.appendChild(tr);
  }
  if(!payload.results.length){const tr=document.createElement('tr');const td=document.createElement('td');td.colSpan=8;td.textContent='No successful results.';tr.appendChild(td);tbody.appendChild(tr)}
  document.getElementById('errors').textContent=payload.failures.map(x=>x.symbol+': '+x.error).join('\n');
  document.getElementById('meta').textContent='Provider: Binance Spot public · Retrieved: '+payload.fetched_at+' · UTC · '+payload.results.length+' result(s)';
  statusEl.textContent='Updated';
 }catch(error){statusEl.textContent='Error';document.getElementById('errors').textContent=String(error)}
 finally{scanButton.disabled=false}
});
</script></body></html>"""


def _validate_query(query: str) -> tuple[tuple[str, ...], str]:
    params = parse_qs(query)
    raw = params.get("symbols", ["BTCUSDT,ETHUSDT,SOLUSDT,XRPUSDT,BNBUSDT"])[0]
    symbols = tuple(dict.fromkeys(s.strip().upper() for s in raw.split(",") if s.strip()))
    interval = params.get("interval", ["1h"])[0]
    if not symbols or len(symbols) > 20:
        raise ValueError("Provide between 1 and 20 symbols")
    if any(not re.fullmatch(r"[A-Z0-9]{3,20}", symbol) for symbol in symbols):
        raise ValueError("Symbols must contain only letters and digits")
    if interval not in {"1m","3m","5m","15m","30m","1h","2h","4h","6h","8h","12h","1d","3d","1w"}:
        raise ValueError("Unsupported interval")
    return symbols, interval


def make_handler():
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status: int, content_type: str, body: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'")
            self.end_headers()
            self.wfile.write(body)

        def _authorized(self) -> bool:
            username = os.environ.get("DASHBOARD_USERNAME")
            password = os.environ.get("DASHBOARD_PASSWORD")
            if not username and not password:
                return True  # Safe only while bound to localhost.
            if not username or not password:
                return False
            expected = "Basic " + base64.b64encode(f"{username}:{password}".encode()).decode()
            return hmac.compare_digest(self.headers.get("Authorization", ""), expected)

        def do_GET(self) -> None:
            if not self._authorized():
                self.send_response(401)
                self.send_header("WWW-Authenticate", 'Basic realm="Trader Scanner Pro"')
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return
            parsed = urlparse(self.path)
            if parsed.path == "/":
                self._send(200, "text/html; charset=utf-8", PAGE.encode())
                return
            if parsed.path == "/health":
                self._send(200, "application/json", b'{"status":"ok"}')
                return
            if parsed.path != "/api/scan":
                self._send(404, "application/json", b'{"error":"not found"}')
                return
            try:
                params = parse_qs(parsed.query)
                market = params.get("market", ["crypto"])[0]
                symbols, interval = _validate_query(parsed.query)
                if market not in {"crypto", "equities"}:
                    raise ValueError("Unsupported market")
                report = scan_equities(symbols) if market == "equities" else scan_crypto(symbols, interval=interval, limit=250)
                body = {
                    "fetched_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
                    "results": [item.to_dict() for item in report.results],
                    "failures": [{"symbol": item.symbol, "error": item.error} for item in report.failures],
                }
                self._send(200, "application/json", json.dumps(body).encode())
            except ValueError as exc:
                self._send(400, "application/json", json.dumps({"error": str(exc)}).encode())
            except Exception:
                self._send(502, "application/json", b'{"error":"Market scan unavailable; retry later"}')

        def log_message(self, fmt, *args):
            # Keep local logs concise; never log query contents.
            print("Trader Scanner dashboard request")

    return Handler


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Start the local Trader Scanner dashboard")
    parser.add_argument("--host", default="127.0.0.1", help="default is localhost; avoid public binding")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    if args.host not in {"127.0.0.1", "localhost"} and not (os.environ.get("DASHBOARD_USERNAME") and os.environ.get("DASHBOARD_PASSWORD")):
        parser.error("Non-local binding requires DASHBOARD_USERNAME and DASHBOARD_PASSWORD")
    server = ThreadingHTTPServer((args.host, args.port), make_handler())
    print(f"Dashboard available at http://{args.host}:{args.port} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
