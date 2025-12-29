import 'package:flutter/foundation.dart';
import '../../../core/services/api_service.dart';
import '../../../core/constants/api_constants.dart';

class Prediction {
  final String date;
  final double price;
  final double confidenceUpper;
  final double confidenceLower;

  Prediction({
    required this.date,
    required this.price,
    required this.confidenceUpper,
    required this.confidenceLower,
  });

  factory Prediction.fromJson(Map<String, dynamic> json) {
    return Prediction(
      date: json['date'] ?? '',
      price: (json['price'] ?? 0).toDouble(),
      confidenceUpper: (json['confidence_upper'] ?? 0).toDouble(),
      confidenceLower: (json['confidence_lower'] ?? 0).toDouble(),
    );
  }
}

class PredictionResult {
  final String ticker;
  final double currentPrice;
  final String lastDate;
  final List<Prediction> predictions;
  final Map<String, dynamic> metrics;

  PredictionResult({
    required this.ticker,
    required this.currentPrice,
    required this.lastDate,
    required this.predictions,
    required this.metrics,
  });

  factory PredictionResult.fromJson(Map<String, dynamic> json) {
    return PredictionResult(
      ticker: json['ticker'] ?? '',
      currentPrice: (json['current_price'] ?? 0).toDouble(),
      lastDate: json['last_date'] ?? '',
      predictions: (json['predictions'] as List?)
              ?.map((p) => Prediction.fromJson(p))
              .toList() ??
          [],
      metrics: json['metrics'] ?? {},
    );
  }
}

class PredictionProvider with ChangeNotifier {
  final ApiService _apiService = ApiService();
  PredictionResult? _prediction;
  bool _isLoading = false;
  String? _error;
  int _daysAhead = 14;

  PredictionResult? get prediction => _prediction;
  bool get isLoading => _isLoading;
  String? get error => _error;
  int get daysAhead => _daysAhead;

  Future<void> predict(String ticker, {int? daysAhead}) async {
    _isLoading = true;
    _error = null;
    _daysAhead = daysAhead ?? 14;
    notifyListeners();

    try {
      final data = await _apiService.post(
        ApiConstants.predict,
        {
          'ticker': ticker,
          'days_ahead': daysAhead ?? 14,
        },
      );
      _prediction = PredictionResult.fromJson(data);
      _error = null;
    } catch (e) {
      _error = e.toString();
      _prediction = null;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  void setDaysAhead(int days) {
    _daysAhead = days;
    notifyListeners();
  }
}





