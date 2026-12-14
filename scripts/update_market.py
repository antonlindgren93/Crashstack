"""Build a public snapshot from licensed daily closing data. Standard library only."""
import argparse
import csv
import io
import json
import math
import os
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

MARKETS = {'us': ('SP500', 'America/New_York'), 'se': ('OMXS30', 'Europe/Stockholm')}
ROOT = Path(__file__).resolve().parents[1]

def empty(market):
    return dict(index=MARKETS[market][0], date=None, close=None, peak252=None, source='')

def snapshot(market, rows, source, now):
    if not source.strip():
        raise ValueError('Missing source attribution')
    index, zone = MARKETS[market]
    local_today = now.astimezone(ZoneInfo(zone)).date()
    seen = {}
    for row in rows:
        day = date.fromisoformat(str(row['date']))
        if day >= local_today:  # Never include a possibly unfinished current session.
            continue
        value = float(row['close'])
        if not math.isfinite(value) or value <= 0 or day.weekday() > 4:
            raise ValueError('Invalid closing row')
        if day in seen and seen[day] != value:
            raise ValueError('Conflicting duplicate date')
        seen[day] = value
    days = sorted(seen)[-252:]
    if len(days) != 252:
        raise ValueError('At least 252 completed trading sessions required')
    if (days[-1] - days[0]).days > 390:
        raise ValueError('History too sparse for a 252-session window')
    if (local_today - days[-1]).days > 4:
        raise ValueError('Provider returned stale history')
    return dict(index=index, date=days[-1].isoformat(), close=seen[days[-1]],
                peak252=max(seen[d] for d in days), source=source.strip(), sessions=252,
                checkedAt=now.astimezone(timezone.utc).isoformat(timespec='seconds'))

def request(url, token=None):
    if urlparse(url).scheme != 'https':
        raise ValueError('Provider endpoint must use HTTPS')
    headers = {'User-Agent': 'Crashstack/0.4', 'Accept': 'application/json,text/csv'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    with urlopen(Request(url, headers=headers), timeout=25) as response:
        data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise ValueError('Provider response too large')
        return data.decode('utf-8-sig')

def get_rows(market):
    prefix = market.upper()
    url = os.getenv(prefix + '_CSV_URL', '')
    if url:
        return list(csv.DictReader(io.StringIO(request(url, os.getenv(prefix+'_CSV_TOKEN')))))
    key = os.getenv('TWELVE_DATA_API_KEY', '')
    symbol = os.getenv(prefix + '_TWELVE_SYMBOL', '')
    exchange = os.getenv(prefix + '_TWELVE_EXCHANGE', '')
    if not (key and symbol):
        raise ValueError('Provider not configured')
    params = dict(symbol=symbol, interval='1day', outputsize=270, apikey=key)
    if exchange:
        params['exchange'] = exchange
    result = json.loads(request('https://api.twelvedata.com/time_series?' + urlencode(params)))
    if result.get('status') == 'error' or not isinstance(result.get('values'), list):
        raise ValueError('Provider returned no time series')
    meta = result.get('meta', {})
    if meta.get('symbol') != symbol or str(meta.get('type','')).lower() not in ('index','indices'):
        raise ValueError('Provider instrument could not be verified as the configured index')
    if exchange and meta.get('exchange') != exchange:
        raise ValueError('Provider exchange mismatch')
    return [{'date': r['datetime'], 'close': r['close']} for r in result['values']]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, default=ROOT/'market.json')
    p.add_argument('--us-csv', type=Path)
    p.add_argument('--se-csv', type=Path)
    p.add_argument('--require-data', action='store_true')
    args = p.parse_args()
    now = datetime.now(timezone.utc)
    data = {m:empty(m) for m in MARKETS}
    success = 0
    for m in MARKETS:
        if os.getenv(m.upper()+'_DISPLAY_AUTHORIZED') != 'true':
            print(f'{m}: public display not enabled; leaving NO DATA')
            continue
        try:
            path = getattr(args, m+'_csv')
            if path:
                with path.open(encoding='utf-8-sig', newline='') as f:
                    rows = list(csv.DictReader(f))
            else:
                rows = get_rows(m)
            data[m] = snapshot(m, rows, os.getenv(m.upper()+'_SOURCE',''), now)
            success += 1
            print(f'{m}: snapshot updated ({data[m]["date"]})')
        except Exception as exc:
            # Never log URLs, provider response bodies or credentials.
            print(f'{m}: data unavailable ({type(exc).__name__}); leaving NO DATA', file=sys.stderr)
    if args.require_data and not success:
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.output.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    tmp.replace(args.output)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
