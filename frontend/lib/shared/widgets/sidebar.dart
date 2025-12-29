import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import '../../core/theme/app_theme.dart';

class Sidebar extends StatelessWidget {
  final String currentRoute;

  const Sidebar({super.key, required this.currentRoute});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 250,
      color: AppTheme.sidebarBackground,
      child: Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(20.0),
            child: Column(
              children: [
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: AppTheme.primaryBlue.withOpacity(0.2),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: const Icon(
                    Icons.account_balance,
                    color: AppTheme.primaryBlue,
                    size: 32,
                  ),
                ),
                const SizedBox(height: 8),
                const Text(
                  'Ollex',
                  style: TextStyle(
                    fontSize: 20,
                    fontWeight: FontWeight.bold,
                    color: AppTheme.textPrimary,
                  ),
                ),
                const Text(
                  'Crypto & Banking',
                  style: TextStyle(
                    fontSize: 12,
                    color: AppTheme.textSecondary,
                  ),
                ),
              ],
            ),
          ),
          const Divider(color: AppTheme.textSecondary, height: 1),
          Expanded(
            child: ListView(
              padding: const EdgeInsets.symmetric(vertical: 8),
              children: [
                _NavItem(
                  icon: Icons.dashboard_outlined,
                  label: 'Summary',
                  route: '/dashboard',
                  currentRoute: currentRoute,
                ),
                _NavItem(
                  icon: Icons.grid_view_outlined,
                  label: 'Company Card',
                  route: '/dashboard',
                  currentRoute: currentRoute,
                  isActive: currentRoute == '/dashboard',
                ),
                _NavItem(
                  icon: Icons.show_chart,
                  label: 'Technical Analysis',
                  route: '/dashboard',
                  currentRoute: currentRoute,
                ),
                _NavItem(
                  icon: Icons.trending_up,
                  label: 'Market Rates',
                  route: '/dashboard',
                  currentRoute: currentRoute,
                ),
                _NavItem(
                  icon: Icons.psychology,
                  label: 'AI Prediction',
                  route: '/prediction',
                  currentRoute: currentRoute,
                ),
                _NavItem(
                  icon: Icons.newspaper_outlined,
                  label: 'News',
                  route: '/news',
                  currentRoute: currentRoute,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _NavItem extends StatelessWidget {
  final IconData icon;
  final String label;
  final String route;
  final String currentRoute;
  final bool isActive;

  const _NavItem({
    required this.icon,
    required this.label,
    required this.route,
    required this.currentRoute,
    this.isActive = false,
  });

  @override
  Widget build(BuildContext context) {
    final active = isActive || currentRoute == route;
    
    return Container(
      margin: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: active ? AppTheme.primaryGreen.withOpacity(0.2) : Colors.transparent,
        borderRadius: BorderRadius.circular(8),
      ),
      child: ListTile(
        leading: Icon(
          icon,
          color: active ? AppTheme.primaryGreen : AppTheme.textSecondary,
        ),
        title: Text(
          label,
          style: TextStyle(
            color: active ? AppTheme.primaryGreen : AppTheme.textPrimary,
            fontWeight: active ? FontWeight.w600 : FontWeight.normal,
          ),
        ),
        onTap: () => context.go(route),
        hoverColor: AppTheme.primaryGreen.withOpacity(0.1),
      ),
    );
  }
}





