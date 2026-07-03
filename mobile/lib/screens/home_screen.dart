import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../core/constants.dart';
import '../core/utils.dart';
import '../providers/auth_provider.dart';
import '../providers/location_provider.dart';
import '../providers/risk_provider.dart';
import '../providers/sos_provider.dart';
import '../widgets/risk_gauge.dart';
import '../widgets/glass_card.dart';
import '../widgets/offline_indicator.dart';
import '../services/gps_service.dart';
import '../services/shake_service.dart';
import '../services/offline_sync.dart';

class HomeScreen extends ConsumerStatefulWidget {
  const HomeScreen({super.key});

  @override
  ConsumerState<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends ConsumerState<HomeScreen> {
  late GpsService _gpsService;
  late ShakeService _shakeService;
  late OfflineSyncService _offlineSyncService;

  @override
  void initState() {
    super.initState();
    // Initialize background services
    final api = ref.read(apiClientProvider);
    final storage = ref.read(localStorageProvider);
    
    _gpsService = GpsService(api, storage)..startTracking();
    _shakeService = ShakeService(ref.read(sosProvider.notifier))..startListening();
    _offlineSyncService = OfflineSyncService(api, storage)..startSyncTimer();
  }

  @override
  void dispose() {
    _gpsService.stopTracking();
    _shakeService.stopListening();
    _offlineSyncService.stopSyncTimer();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final authState = ref.watch(authProvider);
    final locationState = ref.watch(locationProvider);
    final riskState = ref.watch(riskProvider);
    final storage = ref.watch(localStorageProvider);

    final String userName = authState.profile != null ? 'User' : 'Tourist';
    final double riskVal = riskState.riskScore?.riskScore ?? 0.0;
    final String riskLevel = riskState.riskScore?.riskLevel ?? 'low';

    // Get offline queue lengths
    final int queuedPings = storage.getOfflinePings().length;
    final int queuedSos = storage.getOfflineSos().length;

    return Scaffold(
      appBar: AppBar(
        title: const Text('SENTRIX'),
        actions: [
          IconButton(
            icon: const Icon(Icons.notifications_outlined),
            onPressed: () {},
          )
        ],
      ),
      body: Column(
        children: [
          OfflineIndicator(queuedPings: queuedPings, queuedSos: queuedSos),
          Expanded(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(24),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  // Greeting Card
                  Text(
                    'Welcome back,',
                    style: TextStyle(color: AppColors.textSecondary, fontSize: 16),
                  ),
                  Text(
                    userName,
                    style: const TextStyle(
                      color: AppColors.textPrimary,
                      fontSize: 26,
                      fontWeight: FontWeight.bold,
                      fontFamily: 'Outfit',
                    ),
                  ),
                  const SizedBox(height: 24),

                  // Main Risk Gauge
                  Center(
                    child: RiskGauge(score: riskVal, level: riskLevel),
                  ),
                  const SizedBox(height: 32),

                  // Quick Action Menu
                  const Text(
                    'QUICK ACTIONS',
                    style: TextStyle(
                      fontSize: 12,
                      letterSpacing: 2,
                      fontWeight: FontWeight.bold,
                      color: AppColors.textMuted,
                    ),
                  ),
                  const SizedBox(height: 12),
                  
                  // Grid of buttons
                  GridView.count(
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    crossAxisCount: 2,
                    crossAxisSpacing: 16,
                    mainAxisSpacing: 16,
                    childAspectRatio: 1.4,
                    children: [
                      _buildMenuButton(
                        context,
                        '🆘 SOS SYSTEM',
                        Icons.crisis_alert,
                        AppColors.riskHigh,
                        () => context.push('/sos'),
                      ),
                      _buildMenuButton(
                        context,
                        '🗺️ LIVE MAP',
                        Icons.map_outlined,
                        AppColors.primary,
                        () => context.push('/map'),
                      ),
                      _buildMenuButton(
                        context,
                        '🆔 DIGITAL ID',
                        Icons.qr_code_2_rounded,
                        AppColors.accent,
                        () => context.push('/digital-id'),
                      ),
                      _buildMenuButton(
                        context,
                        '📋 MY PROFILE',
                        Icons.person_outline,
                        Colors.blueGrey,
                        () => context.push('/profile'),
                      ),
                    ],
                  ),
                  const SizedBox(height: 32),

                  // Location Details
                  const Text(
                    'GPS LOCATION',
                    style: TextStyle(
                      fontSize: 12,
                      letterSpacing: 2,
                      fontWeight: FontWeight.bold,
                      color: AppColors.textMuted,
                    ),
                  ),
                  const SizedBox(height: 12),
                  GlassCard(
                    child: Row(
                      children: [
                        const Icon(
                          Icons.location_on_outlined,
                          size: 32,
                          color: AppColors.primary,
                        ),
                        const SizedBox(width: 16),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              if (locationState.currentPosition != null) ...[
                                Text(
                                  'Coordinates: ${locationState.currentPosition!.latitude.toStringAsFixed(4)}, ${locationState.currentPosition!.longitude.toStringAsFixed(4)}',
                                  style: const TextStyle(fontWeight: FontWeight.bold),
                                ),
                                Text(
                                  'Altitude: ${locationState.currentPosition!.altitude.toStringAsFixed(1)}m | Accuracy: ${locationState.currentPosition!.accuracy.toStringAsFixed(1)}m',
                                  style: TextStyle(color: AppColors.textSecondary, fontSize: 12),
                                ),
                              ] else ...[
                                const Text('Fetching coordinates...'),
                                Text(
                                  locationState.error ?? 'Verifying GPS signal',
                                  style: TextStyle(color: AppColors.textMuted, fontSize: 12),
                                ),
                              ]
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 30),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildMenuButton(
    BuildContext context,
    String label,
    IconData icon,
    Color color,
    VoidCallback onTap,
  ) {
    return GlassCard(
      padding: EdgeInsets.zero,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(16),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Icon(icon, size: 28, color: color),
              Text(
                label,
                style: const TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.bold,
                  letterSpacing: 1,
                  color: AppColors.textPrimary,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
