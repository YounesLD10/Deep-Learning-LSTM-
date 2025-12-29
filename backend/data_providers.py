"""
Data providers for fetching market data from CoinGecko, yfinance
"""
import requests
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import time
import logging
import traceback

# Suppress yfinance warnings
logging.getLogger('yfinance').setLevel(logging.CRITICAL)


class RateLimiter:
    """Simple rate limiter to prevent API abuse"""
    def __init__(self, calls_per_minute=30):
        self.calls_per_minute = calls_per_minute
        self.calls = []
        self.last_cleanup = time.time()
    
    def wait_if_needed(self):
        """Wait if we've exceeded rate limit"""
        now = time.time()
        
        # Clean up old calls every 10 seconds
        if now - self.last_cleanup > 10:
            self.calls = [call_time for call_time in self.calls if now - call_time < 60]
            self.last_cleanup = now
        
        # Check if we're at the limit
        if len(self.calls) >= self.calls_per_minute:
            oldest_call = self.calls[0]
            wait_time = 60 - (now - oldest_call) + 0.5
            
            if wait_time > 0:
                print(f"Rate limit reached. Waiting {wait_time:.1f}s...")
                time.sleep(wait_time)
                self.calls = [call_time for call_time in self.calls if time.time() - call_time < 60]
        
        self.calls.append(time.time())


# Global rate limiters
coingecko_limiter = RateLimiter(calls_per_minute=25)
yfinance_limiter = RateLimiter(calls_per_minute=100)


class CoinGeckoProvider:
    """Provider for cryptocurrency data using CoinGecko API (Free tier)"""

    BASE_URL = "https://api.coingecko.com/api/v3"
    
    # Mapping of ticker symbols to CoinGecko IDs
    TICKER_TO_ID = {
        'BTC-USD': 'bitcoin',
        'ETH-USD': 'ethereum',
        'BNB-USD': 'binancecoin',
        'DOGE-USD': 'dogecoin',
        'ADA-USD': 'cardano',
        'SOL-USD': 'solana',
        'XRP-USD': 'ripple',
        'DOT-USD': 'polkadot',
        'MATIC-USD': 'matic-network',
        'AVAX-USD': 'avalanche-2',
        'LINK-USD': 'chainlink',
        'UNI-USD': 'uniswap',
        'ATOM-USD': 'cosmos',
        'ETC-USD': 'ethereum-classic',
        'LTC-USD': 'litecoin',
        'ALGO-USD': 'algorand',
        'XLM-USD': 'stellar',
        'AAVE-USD': 'aave',
        'FIL-USD': 'filecoin',
        'TRX-USD': 'tron',
    }
    
    _cache = {}
    _cache_ttl = 180
    
    @staticmethod
    def get_coin_id(ticker: str) -> Optional[str]:
        return CoinGeckoProvider.TICKER_TO_ID.get(ticker)
    
    @staticmethod
    def _get_from_cache(key: str) -> Optional[any]:
        if key in CoinGeckoProvider._cache:
            data, timestamp = CoinGeckoProvider._cache[key]
            if time.time() - timestamp < CoinGeckoProvider._cache_ttl:
                return data
        return None
    
    @staticmethod
    def _save_to_cache(key: str, data: any):
        CoinGeckoProvider._cache[key] = (data, time.time())
    
    @staticmethod
    def fetch_price_data(ticker: str) -> Optional[Dict]:
        coin_id = CoinGeckoProvider.get_coin_id(ticker)
        if not coin_id:
            return None
        
        cache_key = f"price_{ticker}"
        cached = CoinGeckoProvider._get_from_cache(cache_key)
        if cached:
            return cached
        
        try:
            coingecko_limiter.wait_if_needed()
            
            url = f"{CoinGeckoProvider.BASE_URL}/simple/price"
            params = {
                'ids': coin_id,
                'vs_currencies': 'usd',
                'include_24hr_change': 'true',
                'include_24hr_vol': 'true',
                'include_market_cap': 'true'
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if coin_id in data:
                    coin_data = data[coin_id]
                    result = {
                        'price': coin_data.get('usd', 0),
                        'change_24h': coin_data.get('usd_24h_change', 0),
                        'volume_24h': coin_data.get('usd_24h_vol', 0),
                        'market_cap': coin_data.get('usd_market_cap', 0)
                    }
                    CoinGeckoProvider._save_to_cache(cache_key, result)
                    return result
            elif response.status_code == 429:
                print(f"CoinGecko rate limit hit for {ticker}")
                time.sleep(5)
                return None
            
        except Exception as e:
            print(f"CoinGecko error for {ticker}: {str(e)}")
        
        return None
    
    @staticmethod
    def fetch_historical_data(ticker: str, days: int = 30) -> Optional[pd.DataFrame]:
        coin_id = CoinGeckoProvider.get_coin_id(ticker)
        if not coin_id:
            return None
        
        cache_key = f"hist_{ticker}_{days}"
        cached = CoinGeckoProvider._get_from_cache(cache_key)
        if cached is not None:
            return cached
        
        try:
            coingecko_limiter.wait_if_needed()
            
            url = f"{CoinGeckoProvider.BASE_URL}/coins/{coin_id}/market_chart"
            params = {
                'vs_currency': 'usd',
                'days': days,
                'interval': 'daily' if days > 1 else 'hourly'
            }
            
            response = requests.get(url, params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                
                if 'prices' in data and len(data['prices']) > 0:
                    prices = data['prices']
                    dates = [datetime.fromtimestamp(p[0] / 1000) for p in prices]
                    close_prices = [p[1] for p in prices]
                    
                    df = pd.DataFrame({
                        'Open': close_prices,
                        'High': [p * 1.01 for p in close_prices],
                        'Low': [p * 0.99 for p in close_prices],
                        'Close': close_prices,
                        'Volume': [data.get('total_volumes', [[0, 0]])[i][1] if i < len(data.get('total_volumes', [])) else 0 
                                  for i in range(len(prices))]
                    }, index=dates)
                    
                    CoinGeckoProvider._save_to_cache(cache_key, df)
                    return df
            elif response.status_code == 429:
                print(f"CoinGecko rate limit hit for {ticker}")
                time.sleep(5)
                return None
                
        except Exception as e:
            print(f"CoinGecko historical error for {ticker}: {str(e)}")
        
        return None


class YFinanceProvider:
    """Provider for stock and crypto data using yfinance"""
    
    _cache = {}
    _cache_ttl = 120
    
    @staticmethod
    def _get_from_cache(key: str) -> Optional[any]:
        if key in YFinanceProvider._cache:
            data, timestamp = YFinanceProvider._cache[key]
            if time.time() - timestamp < YFinanceProvider._cache_ttl:
                return data
        return None
    
    @staticmethod
    def _save_to_cache(key: str, data: any):
        YFinanceProvider._cache[key] = (data, time.time())
    
    @staticmethod
    def fetch_quote(ticker: str, verbose=False) -> Optional[Dict]:
        """Fetch current quote data with detailed error reporting"""
        cache_key = f"quote_{ticker}"
        cached = YFinanceProvider._get_from_cache(cache_key)
        if cached:
            if verbose:
                print(f"    [CACHE HIT] {ticker}")
            return cached
        
        try:
            if verbose:
                print(f"    [FETCHING] {ticker} from yfinance...")
            
            yfinance_limiter.wait_if_needed()
            
            stock = yf.Ticker(ticker)
            
            # Try to get recent history
            hist = stock.history(period='5d')
            
            if hist.empty:
                if verbose:
                    print(f"    [ERROR] {ticker}: Empty history returned")
                return None
            
            current_price = float(hist['Close'].iloc[-1])
            
            if len(hist) >= 2:
                prev_close = float(hist['Close'].iloc[-2])
                change_pct = ((current_price - prev_close) / prev_close) * 100
            else:
                change_pct = 0.0
            
            volume = int(hist['Volume'].iloc[-1]) if 'Volume' in hist else 0
            
            # Get name
            name = ticker.replace('-USD', '').replace('-', ' ')
            try:
                info = stock.info
                name = info.get('longName', info.get('shortName', name))
            except:
                pass
            
            result = {
                'price': current_price,
                'change': change_pct,
                'volume': volume,
                'market_cap': 0,
                'name': name
            }
            
            YFinanceProvider._save_to_cache(cache_key, result)
            
            if verbose:
                print(f"    [SUCCESS] {ticker}: ${current_price:.2f}")
            
            return result
            
        except Exception as e:
            error_msg = str(e)
            print(f"    [EXCEPTION] yfinance error for {ticker}:")
            print(f"      Error: {error_msg}")
            if verbose:
                traceback.print_exc()
            return None
    
    @staticmethod
    def fetch_historical_data(ticker: str, days: int = 30) -> Optional[pd.DataFrame]:
        cache_key = f"hist_{ticker}_{days}"
        cached = YFinanceProvider._get_from_cache(cache_key)
        if cached is not None and not cached.empty:
            return cached
        
        try:
            yfinance_limiter.wait_if_needed()
            
            stock = yf.Ticker(ticker)
            
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days + 10)
            
            hist = stock.history(start=start_date, end=end_date, interval='1d')
            
            if hist.empty:
                return None
            
            hist = hist[['Open', 'High', 'Low', 'Close', 'Volume']]
            
            for col in hist.columns:
                hist[col] = pd.to_numeric(hist[col], errors='coerce')
            
            hist = hist.dropna()
            
            if len(hist) > days:
                hist = hist.tail(days)
            
            YFinanceProvider._save_to_cache(cache_key, hist)
            return hist
            
        except Exception as e:
            print(f"yfinance historical error for {ticker}: {str(e)}")
            return None


class MarketDataProvider:
    """Unified provider that routes to appropriate API"""
    
    KNOWN_STOCKS = ['AAPL', 'MSFT', 'GOOGL', 'GOOG', 'TSLA', 'AMZN', 
                    'META', 'NVDA', 'NFLX', 'JPM', 'V', 'WMT', 'DIS']
    
    @staticmethod
    def is_crypto(ticker: str) -> bool:
        base_ticker = ticker.replace('-USD', '')
        
        if base_ticker in MarketDataProvider.KNOWN_STOCKS:
            return False
        
        if ticker in CoinGeckoProvider.TICKER_TO_ID:
            return True
        
        return ticker.endswith('-USD')
    
    @staticmethod
    def is_supported(ticker: str) -> bool:
        if MarketDataProvider.is_crypto(ticker):
            return ticker in CoinGeckoProvider.TICKER_TO_ID
        return True
    
    @staticmethod
    def fetch_asset_data(ticker: str) -> Optional[Dict]:
        # Try yfinance first
        data = YFinanceProvider.fetch_quote(ticker, verbose=False)
        if data:
            return {
                'ticker': ticker,
                'name': data.get('name', ticker.replace('-USD', '')),
                'price': data['price'],
                'change': data['change'],
                'volume_24h': data.get('volume', 0),
                'market_cap': data.get('market_cap', 0)
            }
        
        # Try CoinGecko for crypto
        if MarketDataProvider.is_crypto(ticker):
            print(f"    Trying CoinGecko for {ticker}...")
            data = CoinGeckoProvider.fetch_price_data(ticker)
            if data:
                return {
                    'ticker': ticker,
                    'name': CoinGeckoProvider.get_coin_id(ticker).replace('-', ' ').title(),
                    'price': data['price'],
                    'change': data['change_24h'],
                    'volume_24h': data.get('volume_24h', 0),
                    'market_cap': data.get('market_cap', 0)
                }
        
        return None
    
    @staticmethod
    def fetch_historical_data(ticker: str, days: int = 30) -> Optional[pd.DataFrame]:
        data = YFinanceProvider.fetch_historical_data(ticker, days)
        if data is not None and not data.empty:
            return data
        
        if MarketDataProvider.is_crypto(ticker):
            print(f"yfinance failed for {ticker}, trying CoinGecko...")
            data = CoinGeckoProvider.fetch_historical_data(ticker, days)
            return data
        
        return None
    
    @staticmethod
    def fetch_multiple_assets(tickers: List[str]) -> List[Dict]:
        """Fetch data for multiple assets with verbose error reporting"""
        assets = []
        
        print(f"Fetching {len(tickers)} assets...")
        print("=" * 60)
        
        # Test first ticker with verbose output
        if tickers:
            print(f"\n[DIAGNOSTIC TEST] Testing first ticker: {tickers[0]}")
            test_result = YFinanceProvider.fetch_quote(tickers[0], verbose=True)
            if test_result:
                print(f"[DIAGNOSTIC TEST] ✓ First ticker works!")
            else:
                print(f"[DIAGNOSTIC TEST] ✗ First ticker failed - checking connectivity...")
                # Test internet connectivity
                try:
                    response = requests.get("https://finance.yahoo.com", timeout=5)
                    print(f"[DIAGNOSTIC TEST] Yahoo Finance accessible: Status {response.status_code}")
                except Exception as e:
                    print(f"[DIAGNOSTIC TEST] ✗ Cannot reach Yahoo Finance: {e}")
            print("=" * 60)
        
        for i, ticker in enumerate(tickers):
            try:
                data = YFinanceProvider.fetch_quote(ticker, verbose=False)
                
                if data:
                    sparkline = []
                    try:
                        hist = YFinanceProvider.fetch_historical_data(ticker, days=7)
                        if hist is not None and not hist.empty:
                            sparkline = hist['Close'].tail(7).tolist()
                    except:
                        pass
                    
                    assets.append({
                        'ticker': ticker,
                        'name': data['name'],
                        'price': round(data['price'], 2 if data['price'] > 1 else 6),
                        'change': round(data['change'], 2),
                        'sparkline': [float(x) for x in sparkline]
                    })
                    
                    print(f"  ✓ {ticker}: ${data['price']:,.2f}")
                else:
                    print(f"  ✗ {ticker}: Failed to fetch (no data returned)")
                
                if i < len(tickers) - 1:
                    time.sleep(0.05)
                    
            except Exception as e:
                print(f"  ✗ {ticker}: Exception - {str(e)}")
                traceback.print_exc()
                continue
        
        print("=" * 60)
        print(f"Successfully fetched {len(assets)}/{len(tickers)} assets")
        
        return assets