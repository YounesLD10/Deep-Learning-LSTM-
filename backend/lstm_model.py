import numpy as np
import pandas as pd
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import LSTM, Dense, Dropout, Bidirectional, BatchNormalization
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau
from sklearn.preprocessing import MinMaxScaler
from datetime import datetime, timedelta
import os
import pickle
import logging

# Suppress warnings
logging.getLogger('tensorflow').setLevel(logging.ERROR)
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

class LSTMPredictor:
    def __init__(self):
        self.scaler = MinMaxScaler(feature_range=(0, 1))
        self.models = {}
        self.scalers = {}
        self.model_dir = 'models'
        os.makedirs(self.model_dir, exist_ok=True)
    
    def fetch_data(self, ticker, days=180):
        """Fetch historical data using MarketDataProvider"""
        try:
            from data_providers import MarketDataProvider
            
            print(f"Fetching historical data for {ticker}...")
            
            # Fetch more data for better training (at least 180 days)
            hist = MarketDataProvider.fetch_historical_data(ticker, days=days)
            
            if hist is None or hist.empty:
                raise ValueError(f"No historical data available for {ticker}. The ticker may not exist or APIs are unavailable.")
            
            # Ensure we have enough data points
            if len(hist) < 60:
                raise ValueError(f"Insufficient data for {ticker}. Need at least 60 days, got {len(hist)}. Try a different ticker.")
            
            print(f"Successfully fetched {len(hist)} days of data for {ticker}")
            
            # Use Close price for prediction
            data = hist['Close'].values.reshape(-1, 1)
            
            # Also get volume and high-low range for feature engineering
            volume = hist['Volume'].values.reshape(-1, 1)
            high_low = (hist['High'] - hist['Low']).values.reshape(-1, 1)
            
            return data, hist.index, volume, high_low
            
        except ValueError as ve:
            # Re-raise ValueError with original message
            raise ve
        except Exception as e:
            error_msg = str(e)
            print(f"Error fetching data for {ticker}: {error_msg}")
            raise ValueError(f"Failed to fetch data for {ticker}: {error_msg}")
    
    def create_features(self, close_prices, volume=None, high_low=None):
        """Create advanced features for better predictions"""
        features = []
        
        # Price data (normalized)
        features.append(close_prices)
        
        # Moving averages
        if len(close_prices) >= 7:
            ma_7 = np.convolve(close_prices.flatten(), np.ones(7)/7, mode='same').reshape(-1, 1)
            features.append(ma_7)
        
        if len(close_prices) >= 30:
            ma_30 = np.convolve(close_prices.flatten(), np.ones(30)/30, mode='same').reshape(-1, 1)
            features.append(ma_30)
        
        # Price momentum (rate of change)
        momentum = np.zeros_like(close_prices)
        momentum[1:] = (close_prices[1:] - close_prices[:-1]) / (close_prices[:-1] + 1e-8)
        features.append(momentum)
        
        # Volatility (rolling std)
        if len(close_prices) >= 14:
            volatility = pd.Series(close_prices.flatten()).rolling(window=14).std().fillna(0).values.reshape(-1, 1)
            features.append(volatility)
        
        # Volume (if available)
        if volume is not None:
            features.append(volume)
        
        # High-Low range (if available)
        if high_low is not None:
            features.append(high_low)
        
        return np.concatenate(features, axis=1)
    
    def create_sequences(self, data, seq_length=60):
        """Create sequences for LSTM input"""
        X, y = [], []
        for i in range(seq_length, len(data)):
            X.append(data[i-seq_length:i])
            y.append(data[i, 0])  # Predict only close price
        return np.array(X), np.array(y)
    
    def build_model(self, input_shape):
        """Build improved LSTM model architecture"""
        model = Sequential([
            # First Bidirectional LSTM layer
            Bidirectional(LSTM(128, return_sequences=True), input_shape=input_shape),
            BatchNormalization(),
            Dropout(0.3),
            
            # Second Bidirectional LSTM layer
            Bidirectional(LSTM(64, return_sequences=True)),
            BatchNormalization(),
            Dropout(0.3),
            
            # Third LSTM layer
            LSTM(32, return_sequences=False),
            BatchNormalization(),
            Dropout(0.2),
            
            # Dense layers
            Dense(32, activation='relu'),
            Dropout(0.2),
            Dense(16, activation='relu'),
            Dense(1)
        ])
        
        model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss='huber',  # More robust to outliers than MSE
            metrics=['mae', 'mse']
        )
        
        return model
    
    def train_model(self, ticker, data, volume=None, high_low=None):
        """Train LSTM model for a specific ticker"""
        # Create features
        features = self.create_features(data, volume, high_low)
        
        # Normalize data
        scaled_features = self.scaler.fit_transform(features)
        
        # Create sequences
        seq_length = 60
        X, y = self.create_sequences(scaled_features, seq_length)
        
        if len(X) < 30:
            raise ValueError("Insufficient data for training (need at least 90 data points)")
        
        # Split data (80-20)
        split = int(0.8 * len(X))
        X_train, X_test = X[:split], X[split:]
        y_train, y_test = y[:split], y[split:]
        
        # Build model
        model = self.build_model((seq_length, X.shape[2]))
        
        # Callbacks
        early_stop = EarlyStopping(
            monitor='val_loss',
            patience=15,
            restore_best_weights=True,
            verbose=0
        )
        
        reduce_lr = ReduceLROnPlateau(
            monitor='val_loss',
            factor=0.5,
            patience=5,
            min_lr=0.00001,
            verbose=0
        )
        
        # Train model
        history = model.fit(
            X_train, y_train,
            batch_size=32,
            epochs=100,
            validation_data=(X_test, y_test),
            callbacks=[early_stop, reduce_lr],
            verbose=0
        )
        
        # Evaluate model
        train_loss = model.evaluate(X_train, y_train, verbose=0)
        val_loss = model.evaluate(X_test, y_test, verbose=0)
        
        print(f"Training completed - Train Loss: {train_loss[0]:.6f}, Val Loss: {val_loss[0]:.6f}")
        
        # Save model with unique filename to avoid conflicts
        safe_ticker = ticker.replace('-', '_').replace('/', '_')
        model_path = os.path.join(self.model_dir, f"{safe_ticker}.keras")  # Use .keras instead of .h5
        scaler_path = os.path.join(self.model_dir, f"{safe_ticker}_scaler.pkl")
        
        # Remove old model if it exists
        if os.path.exists(model_path):
            try:
                os.remove(model_path)
            except:
                pass
        
        # Save model
        try:
            model.save(model_path)
            print(f"Model saved to {model_path}")
        except Exception as e:
            print(f"Warning: Could not save model to disk: {e}")
            # Continue anyway - we'll keep it in memory
        
        # Save scaler
        try:
            with open(scaler_path, 'wb') as f:
                pickle.dump(self.scaler, f)
        except Exception as e:
            print(f"Warning: Could not save scaler to disk: {e}")
        
        # Store in memory
        self.models[ticker] = model
        self.scalers[ticker] = self.scaler
        
        return model, history
    
    def load_or_train_model(self, ticker):
        """Load pre-trained model or train new one"""
        safe_ticker = ticker.replace('-', '_').replace('/', '_')
        model_path = os.path.join(self.model_dir, f"{safe_ticker}.keras")
        scaler_path = os.path.join(self.model_dir, f"{safe_ticker}_scaler.pkl")
        
        # Check if model exists and is recent (less than 7 days old)
        model_exists = os.path.exists(model_path) and os.path.exists(scaler_path)
        model_recent = False
        
        if model_exists:
            model_age = datetime.now() - datetime.fromtimestamp(os.path.getmtime(model_path))
            model_recent = model_age.days < 7
        
        if model_exists and model_recent:
            try:
                print(f"Loading existing model for {ticker}")
                model = load_model(model_path)
                with open(scaler_path, 'rb') as f:
                    scaler = pickle.load(f)
                self.models[ticker] = model
                self.scalers[ticker] = scaler
                self.scaler = scaler
                return model
            except Exception as e:
                print(f"Error loading model: {e}. Training new model...")
        
        # Train new model
        print(f"Training new model for {ticker}")
        data, _, volume, high_low = self.fetch_data(ticker, days=180)
        model, _ = self.train_model(ticker, data, volume, high_low)
        return model
    
    def predict(self, ticker, days_ahead=14):
        """Generate predictions for the next N days"""
        try:
            # Validate days_ahead
            if days_ahead < 1 or days_ahead > 30:
                raise ValueError("days_ahead must be between 1 and 30")
            
            print(f"Starting prediction for {ticker} ({days_ahead} days)")
            
            # Fetch historical data
            data, dates, volume, high_low = self.fetch_data(ticker, days=180)
            print(f"Data fetched: {len(data)} points")
            
            # Load or train model
            if ticker not in self.models:
                model = self.load_or_train_model(ticker)
            else:
                model = self.models[ticker]
                print(f"Using cached model for {ticker}")
            
            # Use the correct scaler for this ticker
            if ticker in self.scalers:
                scaler = self.scalers[ticker]
            else:
                scaler = self.scaler
            
            # Create features for entire dataset
            features = self.create_features(data, volume, high_low)
            print(f"Features created: shape {features.shape}")
            
            scaled_features = scaler.transform(features)
            
            # Prepare last 60 days for prediction
            if len(scaled_features) < 60:
                raise ValueError(f"Insufficient data: need 60 points, have {len(scaled_features)}")
            
            last_sequence = scaled_features[-60:]
            
            # Generate predictions
            predictions = []
            current_sequence = last_sequence.copy()
            
            print(f"Generating {days_ahead} day predictions...")
            for day in range(days_ahead):
                # Reshape for prediction
                input_seq = current_sequence.reshape(1, 60, current_sequence.shape[1])
                
                # Predict next day
                next_pred = model.predict(input_seq, verbose=0)
                predictions.append(next_pred[0, 0])
                
                # Update sequence
                new_features = current_sequence[-1].copy()
                new_features[0] = next_pred[0, 0]
                
                # Shift sequence and add new prediction
                current_sequence = np.vstack([current_sequence[1:], new_features])
            
            print(f"Predictions generated: {len(predictions)}")
            
            # Inverse transform predictions
            predictions_array = np.array(predictions).reshape(-1, 1)
            
            # Create dummy array with same shape as features for inverse transform
            dummy_features = np.zeros((len(predictions), features.shape[1]))
            dummy_features[:, 0] = predictions_array.flatten()
            
            # Inverse transform
            predictions_unscaled = scaler.inverse_transform(dummy_features)[:, 0]
            
            # Generate dates for predictions
            last_date = dates[-1]
            if isinstance(last_date, pd.Timestamp):
                base_date = last_date.to_pydatetime()
            else:
                base_date = datetime.now()
            
            prediction_dates = [
                (base_date + timedelta(days=i+1)).strftime("%Y-%m-%d")
                for i in range(days_ahead)
            ]
            
            # Calculate confidence intervals
            # Use recent volatility for confidence bands
            try:
                # Get at least 30 data points for volatility calculation
                lookback = min(30, len(data) - 1)
                recent_data = data[-lookback-1:].flatten()
                recent_returns = np.diff(recent_data) / recent_data[:-1]
                std_dev = np.std(recent_returns) * data[-1][0]
                print(f"Calculated std_dev: {std_dev:.2f} (from {lookback} points)")
            except Exception as e:
                print(f"Warning: Could not calculate volatility, using default: {e}")
                # Fallback: use 2% of current price as std dev
                std_dev = data[-1][0] * 0.02
            
            confidence_upper = predictions_unscaled + (std_dev * 1.96)  # 95% confidence
            confidence_lower = predictions_unscaled - (std_dev * 1.96)
            confidence_lower = np.maximum(confidence_lower, 0)  # Prices can't be negative
            
            # Calculate metrics
            current_price = float(data[-1][0])
            predicted_change = ((predictions_unscaled[-1] - current_price) / current_price) * 100
            
            print(f"Prediction complete: Current=${current_price:.2f}, Predicted=${predictions_unscaled[-1]:.2f} ({predicted_change:+.2f}%)")
            
            return {
                "ticker": ticker,
                "predictions": [
                    {
                        "date": date,
                        "price": float(round(price, 2)),
                        "confidence_upper": float(round(upper, 2)),
                        "confidence_lower": float(round(lower, 2))
                    }
                    for date, price, upper, lower in zip(
                        prediction_dates, predictions_unscaled,
                        confidence_upper, confidence_lower
                    )
                ],
                "current_price": round(current_price, 2),
                "last_date": base_date.strftime("%Y-%m-%d"),
                "metrics": {
                    "predicted_change_percent": round(predicted_change, 2),
                    "confidence_level": "95%",
                    "model_type": "Bidirectional LSTM",
                    "days_ahead": days_ahead
                }
            }
            
        except ValueError as ve:
            # Re-raise ValueError as-is
            raise ve
        except Exception as e:
            # Log full error for debugging
            import traceback
            print(f"Prediction error for {ticker}:")
            print(traceback.format_exc())
            raise ValueError(f"Prediction error: {str(e)}")