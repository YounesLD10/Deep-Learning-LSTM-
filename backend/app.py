from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import os
import time
import logging
from dotenv import load_dotenv
from lstm_model import LSTMPredictor
from data_providers import MarketDataProvider, CoinGeckoProvider

# Suppress warnings
logging.getLogger('yfinance').setLevel(logging.CRITICAL)
logging.getLogger('tensorflow').setLevel(logging.ERROR)

load_dotenv()

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})
socketio = SocketIO(app, cors_allowed_origins="*")

# Initialize LSTM predictor
predictor = LSTMPredictor()

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({"status": "healthy", "timestamp": datetime.now().isoformat()})

@app.route('/api/assets/overview', methods=['GET'])
def get_assets_overview():
    """Get overview of all assets for the dashboard"""
    tickers = ['BTC-USD', 'ETH-USD', 'BNB-USD', 'DOGE-USD', 'ADA-USD', 
               'SOL-USD', 'XRP-USD', 'DOT-USD', 'MATIC-USD', 'AVAX-USD',
               'LINK-USD', 'UNI-USD', 'ATOM-USD', 'ETC-USD', 'LTC-USD',
               'ALGO-USD', 'XLM-USD', 'AAVE-USD', 'FIL-USD', 'TRX-USD']
    
    try:
        print("Fetching assets overview...")
        assets = MarketDataProvider.fetch_multiple_assets(tickers)
        
        if assets and len(assets) > 0:
            print(f"Successfully fetched {len(assets)} assets")
            return jsonify({"assets": assets})
        else:
            print("Warning: No assets fetched, but returning empty list")
            # Return empty list instead of error to allow UI to handle gracefully
            return jsonify({"assets": [], "warning": "Some assets could not be fetched"})
    except Exception as e:
        print(f"Error fetching assets: {str(e)}")
        return jsonify({"assets": [], "error": f"Failed to fetch assets: {str(e)}"}), 500

@app.route('/api/assets/<ticker>/chart', methods=['GET'])
def get_chart_data(ticker):
    """Get historical chart data for a specific ticker"""
    interval = request.args.get('interval', '1d')
    range_param = request.args.get('range', '1mo')
    
    # Convert range to days
    range_days = {
        '1d': 1, '5d': 5, '1mo': 30, '3mo': 90, '6mo': 180, '1y': 365
    }.get(range_param, 30)
    
    try:
        # Fetch historical data
        hist = MarketDataProvider.fetch_historical_data(ticker, days=range_days)

        if hist is None or hist.empty:
            return jsonify({"error": f"No data available for {ticker}"}), 404
        
        # Convert to chart format
        chart_data = []
        for idx, row in hist.iterrows():
            if isinstance(idx, pd.Timestamp):
                date_str = idx.strftime("%Y-%m-%d %H:%M:%S")
            else:
                date_str = str(idx)
            
            chart_data.append({
                "date": date_str,
                "open": float(row['Open']),
                "high": float(row['High']),
                "low": float(row['Low']),
                "close": float(row['Close']),
                "volume": int(row.get('Volume', 0))
            })
        
        current_price = float(hist['Close'].iloc[-1])
        
        # Calculate change
        if len(hist) > 1:
            prev_price = float(hist['Close'].iloc[-2])
            change_pct = ((current_price - prev_price) / prev_price) * 100
        else:
            change_pct = 0.0
        
        # Get name
        name = ticker.replace('-USD', '').replace('-', ' ')
        if MarketDataProvider.is_crypto(ticker):
            coin_id = CoinGeckoProvider.get_coin_id(ticker)
            if coin_id:
                name = coin_id.replace('-', ' ').title()
        
        return jsonify({
            "ticker": ticker,
            "name": name,
            "currentPrice": round(current_price, 2 if current_price > 1 else 6),
            "change": round(change_pct, 2),
            "data": chart_data
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/predict', methods=['POST'])
def predict_price():
    """Generate LSTM prediction for a ticker"""
    ticker = None
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "No data provided"}), 400

        ticker = data.get('ticker')
        days_ahead = data.get('days_ahead', 14)

        if not ticker:
            return jsonify({"error": "Ticker is required"}), 400

        # Validate ticker format
        ticker = str(ticker).strip().upper()
        if not ticker:
            return jsonify({"error": "Invalid ticker format"}), 400

        # Validate days_ahead
        try:
            days_ahead = int(days_ahead)
            if days_ahead < 1 or days_ahead > 30:
                return jsonify({"error": "Days ahead must be between 1 and 30"}), 400
        except (ValueError, TypeError):
            return jsonify({"error": "Invalid days_ahead parameter"}), 400

        # Check if ticker is supported
        if not MarketDataProvider.is_supported(ticker):
            return jsonify({"error": f"Ticker {ticker} is not supported"}), 400

        # Generate predictions
        print(f"Generating prediction for {ticker}, {days_ahead} days ahead...")
        predictions = predictor.predict(ticker, days_ahead)
        print(f"Successfully generated predictions for {ticker}")
        return jsonify(predictions)
        
    except ValueError as ve:
        error_msg = str(ve)
        print(f"Validation error for {ticker if ticker else 'unknown'}: {error_msg}")
        return jsonify({"error": error_msg}), 400
    except Exception as e:
        error_msg = str(e)
        print(f"Prediction error for {ticker if ticker else 'unknown'}: {error_msg}")
        import traceback
        traceback.print_exc()  # Print full traceback for debugging
        return jsonify({"error": f"Prediction failed: {error_msg}"}), 500

@app.route('/api/tickers/search', methods=['GET'])
def search_tickers():
    """Search for tickers"""
    query = request.args.get('q', '').upper().strip()
    
    if not query:
        return jsonify({"tickers": []})
    
    # Popular tickers for quick search
    popular_tickers = {
        # Stocks
        'AAPL': 'Apple Inc.',
        'MSFT': 'Microsoft Corporation',
        'GOOGL': 'Alphabet Inc.',
        'GOOG': 'Alphabet Inc. Class C',
        'TSLA': 'Tesla Inc.',
        'AMZN': 'Amazon.com Inc.',
        'META': 'Meta Platforms Inc.',
        'NVDA': 'NVIDIA Corporation',
        'NFLX': 'Netflix Inc.',
        'JPM': 'JPMorgan Chase & Co.',
        'V': 'Visa Inc.',
        'WMT': 'Walmart Inc.',
        'DIS': 'The Walt Disney Company',
        # Crypto
        'BTC-USD': 'Bitcoin',
        'ETH-USD': 'Ethereum',
        'BNB-USD': 'Binance Coin',
        'ADA-USD': 'Cardano',
        'SOL-USD': 'Solana',
        'DOGE-USD': 'Dogecoin',
        'XRP-USD': 'Ripple',
        'DOT-USD': 'Polkadot',
        'MATIC-USD': 'Polygon',
        'AVAX-USD': 'Avalanche',
        'LINK-USD': 'Chainlink',
        'UNI-USD': 'Uniswap',
        'ATOM-USD': 'Cosmos',
        'LTC-USD': 'Litecoin',
        'ALGO-USD': 'Algorand'
    }
    
    results = []
    for ticker, name in popular_tickers.items():
        if query in ticker or query in name.upper():
            results.append({"ticker": ticker, "name": name})
    
    return jsonify({"tickers": results[:10]})

@app.route('/api/news', methods=['GET'])
def get_news():
    """Get market news"""
    category = request.args.get('category', 'crypto')
    limit = int(request.args.get('limit', 10))
    
    # Placeholder for news - integrate with a real news API
    news_items = [
        {
            "id": 1,
            "source": "Market News",
            "title": "Latest Market Developments",
            "excerpt": "Stay updated with the latest market trends and analysis...",
            "timestamp": datetime.now().strftime("%H:%M"),
            "category": "Market Analysis",
            "tags": ["trending"],
            "sentiment": "neutral"
        }
    ]
    
    return jsonify({"news": news_items[:limit]})

@app.route('/api/assets/trending', methods=['GET'])
def get_trending():
    """Get trending assets (gainers/losers)"""
    trend_type = request.args.get('type', 'gainers')
    
    tickers = ['BTC-USD', 'ETH-USD', 'BNB-USD', 'DOGE-USD', 'SOL-USD',
               'ADA-USD', 'XRP-USD', 'MATIC-USD', 'LINK-USD', 'AVAX-USD']
    trending = []
    
    for ticker in tickers:
        try:
            data = MarketDataProvider.fetch_asset_data(ticker)
            if data:
                change_pct = data['change']
                
                # Filter by type
                if (trend_type == 'gainers' and change_pct > 0) or \
                   (trend_type == 'losers' and change_pct < 0):
                    trending.append({
                        "ticker": ticker,
                        "name": data['name'],
                        "price": round(data['price'], 2 if data['price'] > 1 else 6),
                        "change": round(change_pct, 2),
                        "marketCap": data.get('market_cap', 0),
                        "volume24h": data.get('volume_24h', 0)
                    })
                    
            time.sleep(0.2)  # Rate limiting
        except Exception as e:
            print(f"Error fetching {ticker}: {str(e)}")
            continue
    
    # Sort by absolute change percentage
    trending.sort(key=lambda x: abs(x['change']), reverse=True)
    
    return jsonify({"assets": trending[:5]})

@socketio.on('connect')
def handle_connect():
    print('Client connected')
    emit('connected', {'data': 'Connected to server'})

@socketio.on('subscribe')
def handle_subscribe(data):
    ticker = data.get('ticker')
    print(f'Client subscribed to {ticker}')
    emit('subscribed', {'ticker': ticker})

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    socketio.run(app, host='0.0.0.0', port=port, debug=True)