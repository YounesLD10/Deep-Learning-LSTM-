"""
Diagnostic script to test yfinance and network connectivity
Run this to identify the exact issue with data fetching
"""
import sys
import traceback

print("=" * 70)
print("DIAGNOSTIC TEST SUITE FOR MARKET DATA FETCHING")
print("=" * 70)

# Test 1: Check Python version
print("\n[TEST 1] Python Version")
print(f"  Python: {sys.version}")

# Test 2: Check imports
print("\n[TEST 2] Required Libraries")
try:
    import yfinance as yf
    print("  ✓ yfinance imported successfully")
except Exception as e:
    print(f"  ✗ yfinance import failed: {e}")
    print("  → Run: pip install yfinance")
    sys.exit(1)

try:
    import pandas as pd
    print("  ✓ pandas imported successfully")
except Exception as e:
    print(f"  ✗ pandas import failed: {e}")
    print("  → Run: pip install pandas")
    sys.exit(1)

try:
    import requests
    print("  ✓ requests imported successfully")
except Exception as e:
    print(f"  ✗ requests import failed: {e}")
    print("  → Run: pip install requests")
    sys.exit(1)

# Test 3: Check internet connectivity
print("\n[TEST 3] Internet Connectivity")
try:
    response = requests.get("https://www.google.com", timeout=5)
    print(f"  ✓ Internet accessible (Status: {response.status_code})")
except Exception as e:
    print(f"  ✗ No internet connection: {e}")
    sys.exit(1)

# Test 4: Check Yahoo Finance accessibility
print("\n[TEST 4] Yahoo Finance Accessibility")
try:
    response = requests.get("https://finance.yahoo.com", timeout=10)
    print(f"  ✓ Yahoo Finance accessible (Status: {response.status_code})")
except Exception as e:
    print(f"  ✗ Cannot reach Yahoo Finance: {e}")
    print("  → Possible firewall or network restriction")

# Test 5: Test yfinance with a simple stock
print("\n[TEST 5] YFinance Basic Test - Stock (AAPL)")
try:
    ticker = yf.Ticker("AAPL")
    print("  - Created ticker object")
    
    hist = ticker.history(period="5d")
    print(f"  - Fetched history: {len(hist)} rows")
    
    if hist.empty:
        print("  ✗ History is empty!")
        print("  → This usually means yfinance cannot fetch data")
    else:
        price = hist['Close'].iloc[-1]
        print(f"  ✓ AAPL Price: ${price:.2f}")
        
except Exception as e:
    print(f"  ✗ yfinance test failed: {e}")
    print("\nFull error:")
    traceback.print_exc()

# Test 6: Test yfinance with crypto
print("\n[TEST 6] YFinance Basic Test - Crypto (BTC-USD)")
try:
    ticker = yf.Ticker("BTC-USD")
    print("  - Created ticker object")
    
    hist = ticker.history(period="5d")
    print(f"  - Fetched history: {len(hist)} rows")
    
    if hist.empty:
        print("  ✗ History is empty!")
        print("  → yfinance might have issues with crypto tickers")
    else:
        price = hist['Close'].iloc[-1]
        print(f"  ✓ BTC-USD Price: ${price:,.2f}")
        
except Exception as e:
    print(f"  ✗ yfinance test failed: {e}")
    print("\nFull error:")
    traceback.print_exc()

# Test 7: Check CoinGecko API
print("\n[TEST 7] CoinGecko API Test")
try:
    url = "https://api.coingecko.com/api/v3/simple/price"
    params = {'ids': 'bitcoin', 'vs_currencies': 'usd'}
    response = requests.get(url, params=params, timeout=10)
    
    if response.status_code == 200:
        data = response.json()
        if 'bitcoin' in data:
            price = data['bitcoin']['usd']
            print(f"  ✓ CoinGecko works! BTC: ${price:,.2f}")
        else:
            print(f"  ✗ Unexpected response: {data}")
    elif response.status_code == 429:
        print("  ✗ Rate limited by CoinGecko")
    else:
        print(f"  ✗ CoinGecko error: Status {response.status_code}")
        
except Exception as e:
    print(f"  ✗ CoinGecko test failed: {e}")

# Test 8: Test with different yfinance methods
print("\n[TEST 8] YFinance Alternative Methods")
try:
    # Method 1: download
    print("  Testing yf.download()...")
    data = yf.download("BTC-USD", period="5d", progress=False)
    if not data.empty:
        print(f"    ✓ yf.download works: {len(data)} rows")
    else:
        print("    ✗ yf.download returned empty data")
except Exception as e:
    print(f"    ✗ yf.download failed: {e}")

try:
    # Method 2: Ticker.info
    print("  Testing Ticker.info...")
    ticker = yf.Ticker("BTC-USD")
    info = ticker.info
    if info:
        print(f"    ✓ Ticker.info works: {len(info)} fields")
    else:
        print("    ✗ Ticker.info is empty")
except Exception as e:
    print(f"    ✗ Ticker.info failed: {e}")

# Test 9: Environment check
print("\n[TEST 9] Environment Check")
import os
print(f"  Working directory: {os.getcwd()}")
print(f"  Python path: {sys.executable}")

# Check for proxy settings
http_proxy = os.environ.get('HTTP_PROXY') or os.environ.get('http_proxy')
https_proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
if http_proxy or https_proxy:
    print(f"  ⚠ Proxy detected:")
    if http_proxy:
        print(f"    HTTP_PROXY: {http_proxy}")
    if https_proxy:
        print(f"    HTTPS_PROXY: {https_proxy}")
else:
    print("  No proxy settings detected")

# Summary
print("\n" + "=" * 70)
print("DIAGNOSTIC SUMMARY")
print("=" * 70)
print("\nIf all tests pass but your app still fails, the issue is likely:")
print("1. Rate limiting from too many rapid requests")
print("2. Caching issues in your application")
print("3. Network issues specific to your server/container")
print("\nIf tests fail:")
print("- Check your firewall/network settings")
print("- Try updating yfinance: pip install --upgrade yfinance")
print("- Check if you're behind a corporate proxy")
print("=" * 70)