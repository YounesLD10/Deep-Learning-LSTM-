import 'package:flutter/material.dart';
import 'package:fl_chart/fl_chart.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/services/api_service.dart';
import '../../../core/constants/api_constants.dart';
import '../../../shared/widgets/sidebar.dart';

class ChartScreen extends StatefulWidget {
  final String ticker;

  const ChartScreen({super.key, required this.ticker});

  @override
  State<ChartScreen> createState() => _ChartScreenState();
}

class _ChartScreenState extends State<ChartScreen> {
  final ApiService _apiService = ApiService();
  Map<String, dynamic>? _chartData;
  bool _isLoading = true;
  String? _error;
  String _selectedInterval = '1d';

  @override
  void initState() {
    super.initState();
    _loadChartData();
  }

  Future<void> _loadChartData() async {
    setState(() {
      _isLoading = true;
      _error = null;
    });

    try {
      final data = await _apiService.get(
        '${ApiConstants.assetChart(widget.ticker)}?interval=$_selectedInterval&range=1mo',
      );
      setState(() {
        _chartData = data;
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _error = e.toString();
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Row(
        children: [
          const Sidebar(currentRoute: '/chart'),
          Expanded(
            child: Column(
              children: [
                Container(
                  height: 60,
                  padding: const EdgeInsets.symmetric(horizontal: 24),
                  decoration: const BoxDecoration(
                    color: AppTheme.topBarBackground,
                    border: Border(
                      bottom: BorderSide(
                        color: AppTheme.textSecondary,
                        width: 0.5,
                      ),
                    ),
                  ),
                  child: Row(
                    children: [
                      if (_chartData != null) ...[
                        Text(
                          '${_chartData!['name']} \$${_chartData!['currentPrice']}',
                          style: const TextStyle(
                            fontSize: 20,
                            fontWeight: FontWeight.bold,
                            color: AppTheme.textPrimary,
                          ),
                        ),
                        const SizedBox(width: 16),
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 12,
                            vertical: 6,
                          ),
                          decoration: BoxDecoration(
                            color: (_chartData!['change'] >= 0
                                    ? AppTheme.primaryGreen
                                    : AppTheme.negativeRed)
                                .withOpacity(0.2),
                            borderRadius: BorderRadius.circular(4),
                          ),
                          child: Text(
                            '${_chartData!['change'] >= 0 ? '+' : ''}${_chartData!['change'].toStringAsFixed(2)}%',
                            style: TextStyle(
                              color: _chartData!['change'] >= 0
                                  ? AppTheme.primaryGreen
                                  : AppTheme.negativeRed,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                        ),
                      ],
                      const Spacer(),
                      const Icon(
                        Icons.settings,
                        color: AppTheme.primaryBlue,
                      ),
                    ],
                  ),
                ),
                Expanded(
                  child: _isLoading
                      ? const Center(
                          child: CircularProgressIndicator(
                            color: AppTheme.primaryGreen,
                          ),
                        )
                      : _error != null
                          ? Center(
                              child: Text(
                                'Error: $_error',
                                style: const TextStyle(
                                  color: AppTheme.negativeRed,
                                ),
                              ),
                            )
                          : _buildChartContent(),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildChartContent() {
    if (_chartData == null || _chartData!['data'] == null) {
      return const Center(
        child: Text('No data available'),
      );
    }

    final data = _chartData!['data'] as List;
    if (data.isEmpty) {
      return const Center(
        child: Text('No chart data available'),
      );
    }

    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              _buildTimeframeButton('1H', '1h'),
              _buildTimeframeButton('4H', '4h'),
              _buildTimeframeButton('1D', '1d', isSelected: true),
              _buildTimeframeButton('1W', '1wk'),
              _buildTimeframeButton('1M', '1mo'),
            ],
          ),
          const SizedBox(height: 24),
          Container(
            height: 500,
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: AppTheme.cardBackground,
              borderRadius: BorderRadius.circular(12),
            ),
            child: _buildLineChart(data),
          ),
          const SizedBox(height: 24),
          Container(
            height: 150,
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: AppTheme.cardBackground,
              borderRadius: BorderRadius.circular(12),
            ),
            child: _buildVolumeChart(data),
          ),
        ],
      ),
    );
  }

  Widget _buildTimeframeButton(String label, String interval, {bool isSelected = false}) {
    return Padding(
      padding: const EdgeInsets.only(right: 8),
      child: ElevatedButton(
        onPressed: () {
          setState(() {
            _selectedInterval = interval;
          });
          _loadChartData();
        },
        style: ElevatedButton.styleFrom(
          backgroundColor: isSelected
              ? AppTheme.primaryGreen
              : AppTheme.cardBackground,
          foregroundColor: isSelected ? Colors.black : AppTheme.textPrimary,
        ),
        child: Text(label),
      ),
    );
  }

  Widget _buildLineChart(List data) {
    final spots = data.asMap().entries.map((e) {
      final close = (e.value['close'] as num).toDouble();
      return FlSpot(e.key.toDouble(), close);
    }).toList();

    return LineChart(
      LineChartData(
        gridData: FlGridData(
          show: true,
          drawVerticalLine: false,
          horizontalInterval: 1,
          getDrawingHorizontalLine: (value) {
            return FlLine(
              color: AppTheme.textSecondary.withOpacity(0.1),
              strokeWidth: 1,
            );
          },
        ),
        titlesData: FlTitlesData(
          show: true,
          rightTitles: AxisTitles(
            sideTitles: SideTitles(
              showTitles: true,
              reservedSize: 50,
              getTitlesWidget: (value, meta) {
                return Text(
                  value.toStringAsFixed(0),
                  style: const TextStyle(
                    color: AppTheme.textSecondary,
                    fontSize: 10,
                  ),
                );
              },
            ),
          ),
          bottomTitles: AxisTitles(
            sideTitles: SideTitles(
              showTitles: true,
              reservedSize: 30,
              getTitlesWidget: (value, meta) {
                if (value.toInt() % 10 == 0 && value.toInt() < data.length) {
                  final dateStr = data[value.toInt()]['date'] as String;
                  return Text(
                    dateStr.split(' ')[0].substring(5),
                    style: const TextStyle(
                      color: AppTheme.textSecondary,
                      fontSize: 10,
                    ),
                  );
                }
                return const Text('');
              },
            ),
          ),
          leftTitles: const AxisTitles(
            sideTitles: SideTitles(showTitles: false),
          ),
          topTitles: const AxisTitles(
            sideTitles: SideTitles(showTitles: false),
          ),
        ),
        borderData: FlBorderData(
          show: true,
          border: Border.all(
            color: AppTheme.textSecondary.withOpacity(0.2),
          ),
        ),
        lineBarsData: [
          LineChartBarData(
            spots: spots,
            isCurved: false,
            color: AppTheme.primaryGreen,
            barWidth: 2,
            dotData: const FlDotData(show: false),
            belowBarData: BarAreaData(show: false),
          ),
        ],
        minY: spots.map((s) => s.y).reduce((a, b) => a < b ? a : b) * 0.98,
        maxY: spots.map((s) => s.y).reduce((a, b) => a > b ? a : b) * 1.02,
      ),
    );
  }

  Widget _buildVolumeChart(List data) {
    final volumeSpots = data.asMap().entries.map((e) {
      final volume = (e.value['volume'] as num).toDouble();
      final close = (e.value['close'] as num).toDouble();
      final open = (e.value['open'] as num).toDouble();
      final isPositive = close >= open;
      return BarChartGroupData(
        x: e.key,
        barRods: [
          BarChartRodData(
            toY: volume,
            color: isPositive ? AppTheme.primaryGreen : AppTheme.negativeRed,
            width: 4,
          ),
        ],
      );
    }).toList();

    return BarChart(
      BarChartData(
        gridData: const FlGridData(show: false),
        titlesData: const FlTitlesData(show: false),
        borderData: FlBorderData(show: false),
        barGroups: volumeSpots,
        maxY: volumeSpots
            .map((g) => g.barRods.first.toY)
            .reduce((a, b) => a > b ? a : b),
      ),
    );
  }
}
