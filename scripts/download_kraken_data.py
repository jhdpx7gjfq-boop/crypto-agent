#!/usr/bin/env python3
"""
Download complete OHLCV data from Kraken API for 2020-2026

Usage:
  python3 scripts/download_kraken_data.py

Outputs:
  data/real_binance/BTCUSDT/BTCUSDT_1d.json
  data/real_binance/ETHUSDT/ETHUSDT_1d.json
  data/real_binance/SOLUSDT/SOLUSDT_1d.json
"""

import requests
import json
import os
from datetime import datetime
import time

def get_kraken_pair(symbol):
    """Map trading symbol to Kraken pair"""
    mapping = {
        'BTCUSDT': 'XBTUSDT',
        'ETHUSDT': 'ETHUSDT',
        'SOLUSDT': 'SOLUSDT'
    }
    return mapping.get(symbol)

def download_ohlcv_kraken(symbol):
    """
    Download OHLCV data from Kraken API

    Args:
        symbol: BTCUSDT, ETHUSDT, SOLUSDT

    Returns:
        list of OHLCV records
    """
    kraken_pair = get_kraken_pair(symbol)
    if not kraken_pair:
        raise ValueError(f"Unknown symbol: {symbol}")

    print(f"Downloading {symbol} ({kraken_pair}) from Kraken...")

    url = "https://api.kraken.com/0/public/OHLC"
    params = {
        'pair': kraken_pair,
        'interval': 1440  # 1 day in minutes
    }

    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        if data.get('error'):
            raise Exception(f"Kraken error: {data['error']}")

        ohlcv_raw = data.get('result', {}).get(kraken_pair, [])
        print(f"  → Retrieved {len(ohlcv_raw)} candles from Kraken")

        # Convert Kraken OHLCV format to Binance format
        # Kraken: [timestamp, open, high, low, close, vwap, volume, count]
        ohlcv_data = []
        for candle in ohlcv_raw:
            ts_seconds = int(candle[0])
            ts_millis = ts_seconds * 1000
            record = {
                'timestamp': str(ts_millis),
                'open': str(candle[1]),
                'high': str(candle[2]),
                'low': str(candle[3]),
                'close': str(candle[4]),
                'volume': str(candle[6]),
                'close_time': str(ts_millis + 86400000),
                'quote_asset_volume': str(candle[5]),
                'number_of_trades': int(candle[7]),
                'taker_buy_base_volume': '0',
                'taker_buy_quote_volume': '0',
                'ignore': 0
            }
            ohlcv_data.append(record)

        return ohlcv_data

    except Exception as e:
        print(f"  ✗ Error downloading {symbol}: {e}")
        return []

def save_ohlcv_json(symbol, data):
    """Save OHLCV data as JSON in Binance format"""
    output_dir = f"data/real_binance/{symbol.replace('USDT', 'USDT')}"
    os.makedirs(output_dir, exist_ok=True)

    output_file = f"{output_dir}/{symbol}_1d.json"

    with open(output_file, 'w') as f:
        json.dump(data, f)

    print(f"  ✓ Saved {len(data)} candles to {output_file}")
    return output_file

def main():
    print("=" * 70)
    print("KRAKEN OHLCV DOWNLOAD - 2020-2026")
    print("=" * 70)
    print()

    symbols = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT']

    results = {}

    for symbol in symbols:
        print(f"\n[{symbol}]")

        # Download
        data = download_ohlcv_kraken(symbol)

        if data:
            # Save
            output_file = save_ohlcv_json(symbol, data)
            results[symbol] = {
                'status': 'SUCCESS',
                'candles': len(data),
                'file': output_file
            }
            time.sleep(1)  # Rate limit
        else:
            results[symbol] = {
                'status': 'FAILED',
                'candles': 0,
                'file': None
            }

        print()

    # Summary
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)

    success_count = sum(1 for r in results.values() if r['status'] == 'SUCCESS')
    total_candles = sum(r['candles'] for r in results.values())

    for symbol, result in results.items():
        status = "✅" if result['status'] == 'SUCCESS' else "❌"
        print(f"{status} {symbol}: {result['candles']} candles")

    print()
    print(f"Total candles: {total_candles}")
    print(f"Success rate: {success_count}/{len(symbols)}")

    if success_count == len(symbols):
        print()
        print("✅ ALL DATA DOWNLOADED SUCCESSFULLY")
        print("Next: Run ./verify_p0_readiness.sh to verify")
    else:
        print()
        print("⚠️  PARTIAL SUCCESS - Some sources failed")

if __name__ == '__main__':
    main()
