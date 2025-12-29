import 'package:flutter/foundation.dart';
import '../../../core/services/api_service.dart';
import '../../../core/constants/api_constants.dart';

class Asset {
  final String ticker;
  final String name;
  final double price;
  final double change;
  final List<double> sparkline;

  Asset({
    required this.ticker,
    required this.name,
    required this.price,
    required this.change,
    required this.sparkline,
  });

  factory Asset.fromJson(Map<String, dynamic> json) {
    return Asset(
      ticker: json['ticker'] ?? '',
      name: json['name'] ?? '',
      price: (json['price'] ?? 0).toDouble(),
      change: (json['change'] ?? 0).toDouble(),
      sparkline: List<double>.from(json['sparkline'] ?? []),
    );
  }
}

class AssetsProvider with ChangeNotifier {
  final ApiService _apiService = ApiService();
  List<Asset> _assets = [];
  bool _isLoading = false;
  String? _error;

  List<Asset> get assets => _assets;
  bool get isLoading => _isLoading;
  String? get error => _error;

  Future<void> fetchAssets() async {
    _isLoading = true;
    _error = null;
    notifyListeners();

    try {
      final data = await _apiService.get(ApiConstants.assetsOverview);
      _assets = (data['assets'] as List)
          .map((json) => Asset.fromJson(json))
          .toList();
      _error = null;
    } catch (e) {
      _error = e.toString();
      _assets = [];
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  void startAutoRefresh() {
    Future.delayed(const Duration(seconds: 10), () {
      if (!_isLoading) {
        fetchAssets();
      }
      startAutoRefresh();
    });
  }
}





