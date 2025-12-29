import 'package:flutter/material.dart';
import '../../features/dashboard/providers/assets_provider.dart';
import '../../core/theme/app_theme.dart';

class AssetCard extends StatelessWidget {
  final Asset asset;

  const AssetCard({super.key, required this.asset});

  String _getCryptoSymbol(String ticker) {
    return ticker.split('-')[0].toLowerCase();
  }

  String _getImageUrl() {
    final symbol = _getCryptoSymbol(asset.ticker);
    // Map spécifique pour certaines cryptos
    final imageMap = {
      'btc': 'https://cryptologos.cc/logos/bitcoin-btc-logo.png',
      'eth': 'https://cryptologos.cc/logos/ethereum-eth-logo.png',
      'bnb': 'https://cryptologos.cc/logos/bnb-bnb-logo.png',
      'doge': 'https://cryptologos.cc/logos/dogecoin-doge-logo.png',
      'ada': 'https://cryptologos.cc/logos/cardano-ada-logo.png',
      'sol': 'https://cryptologos.cc/logos/solana-sol-logo.png',
      'xrp': 'https://cryptologos.cc/logos/xrp-xrp-logo.png',
      'dot': 'https://cryptologos.cc/logos/polkadot-new-dot-logo.png',
      'avax': 'https://cryptologos.cc/logos/avalanche-avax-logo.png',
      'link': 'https://cryptologos.cc/logos/chainlink-link-logo.png',
      'atom': 'https://cryptologos.cc/logos/cosmos-atom-logo.png',
      'etc': 'https://cryptologos.cc/logos/ethereum-classic-etc-logo.png',
      'ltc': 'https://cryptologos.cc/logos/litecoin-ltc-logo.png',
      'algo': 'https://cryptologos.cc/logos/algorand-algo-logo.png',
      'xlm': 'https://cryptologos.cc/logos/stellar-xlm-logo.png',
      'aave': 'https://cryptologos.cc/logos/aave-aave-logo.png',
      'fil': 'https://cryptologos.cc/logos/filecoin-fil-logo.png',
      'trx': 'https://cryptologos.cc/logos/tron-trx-logo.png',
    };
    
    return imageMap[symbol] ?? 'https://cryptologos.cc/logos/bitcoin-btc-logo.png';
  }

  @override
  Widget build(BuildContext context) {
    final isPositive = asset.change >= 0;

    return Container(
      decoration: BoxDecoration(
        color: AppTheme.cardBackground,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: AppTheme.textSecondary.withOpacity(0.2),
          width: 1,
        ),
      ),
      padding: const EdgeInsets.all(12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(
            children: [
              Container(
                width: 32,
                height: 32,
                decoration: BoxDecoration(
                  color: AppTheme.sidebarBackground,
                  borderRadius: BorderRadius.circular(16),
                ),
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(16),
                  child: Image.network(
                    _getImageUrl(),
                    width: 32,
                    height: 32,
                    fit: BoxFit.cover,
                    errorBuilder: (context, error, stackTrace) {
                      return Center(
                        child: Text(
                          asset.ticker.isNotEmpty ? asset.ticker[0] : '?',
                          style: const TextStyle(
                            color: AppTheme.textPrimary,
                            fontWeight: FontWeight.bold,
                            fontSize: 16,
                          ),
                        ),
                      );
                    },
                    loadingBuilder: (context, child, loadingProgress) {
                      if (loadingProgress == null) return child;
                      return const Center(
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: AppTheme.primaryGreen,
                        ),
                      );
                    },
                  ),
                ),
              ),
              const Spacer(),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 6,
                  vertical: 3,
                ),
                decoration: BoxDecoration(
                  color: (isPositive ? AppTheme.primaryGreen : AppTheme.negativeRed)
                      .withOpacity(0.1),
                  borderRadius: BorderRadius.circular(4),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(
                      isPositive ? Icons.arrow_upward : Icons.arrow_downward,
                      size: 10,
                      color: isPositive ? AppTheme.primaryGreen : AppTheme.negativeRed,
                    ),
                    const SizedBox(width: 2),
                    Text(
                      '${asset.change >= 0 ? '+' : ''}${asset.change.toStringAsFixed(2)}%',
                      style: TextStyle(
                        color: isPositive ? AppTheme.primaryGreen : AppTheme.negativeRed,
                        fontSize: 10,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            asset.ticker,
            style: const TextStyle(
              color: AppTheme.textPrimary,
              fontSize: 14,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 2),
          Text(
            asset.name,
            style: TextStyle(
              color: AppTheme.textSecondary.withOpacity(0.6),
              fontSize: 10,
            ),
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
          ),
          const SizedBox(height: 8),
          Text(
            '\$${asset.price.toStringAsFixed(2)}',
            style: const TextStyle(
              color: AppTheme.textPrimary,
              fontSize: 18,
              fontWeight: FontWeight.bold,
            ),
          ),
          const Spacer(),
          SizedBox(
            height: 35,
            child: CustomPaint(
              painter: SparklinePainter(
                data: asset.sparkline,
                color: isPositive ? AppTheme.primaryGreen : AppTheme.negativeRed,
              ),
              size: const Size(double.infinity, 35),
            ),
          ),
        ],
      ),
    );
  }
}

class SparklinePainter extends CustomPainter {
  final List<double> data;
  final Color color;

  SparklinePainter({required this.data, required this.color});

  @override
  void paint(Canvas canvas, Size size) {
    if (data.isEmpty || data.length < 2) return;

    final paint = Paint()
      ..color = color
      ..strokeWidth = 2
      ..style = PaintingStyle.stroke;

    final path = Path();
    final maxValue = data.reduce((a, b) => a > b ? a : b);
    final minValue = data.reduce((a, b) => a < b ? a : b);
    final range = maxValue - minValue;

    if (range == 0) return;

    for (var i = 0; i < data.length; i++) {
      final x = (i / (data.length - 1)) * size.width;
      final y = size.height - ((data[i] - minValue) / range) * size.height;

      if (i == 0) {
        path.moveTo(x, y);
      } else {
        path.lineTo(x, y);
      }
    }

    canvas.drawPath(path, paint);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => true;
}

