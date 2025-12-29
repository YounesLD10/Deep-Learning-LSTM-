class ApiConstants {
  static const String baseUrl = 'http://localhost:5000/api';
  static const String wsUrl = 'ws://localhost:5000';
  
  // Endpoints
  static const String health = '/health';
  static const String assetsOverview = '/assets/overview';
  static String assetChart(String ticker) => '/assets/$ticker/chart';
  static const String predict = '/predict';
  static const String tickerSearch = '/tickers/search';
  static const String news = '/news';
  static String trending(String type) => '/assets/trending?type=$type';
}





