import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:latlong2/latlong.dart';
import '../core/constants.dart';
import '../core/utils.dart';
import '../providers/location_provider.dart';
import '../providers/risk_provider.dart';
import '../widgets/glass_card.dart';
import '../utils/geo_fallback.dart'; // We will create this local helper for zone listing

class MapScreen extends ConsumerWidget {
  const MapScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final locationState = ref.watch(locationProvider);
    final riskState = ref.watch(riskProvider);

    final LatLng center = locationState.currentPosition != null
        ? LatLng(locationState.currentPosition!.latitude, locationState.currentPosition!.longitude)
        : const LatLng(27.5025, 92.1122); // Default to Sela Pass coordinates

    final bool inZone = riskState.riskScore?.inDangerZone ?? false;

    // Load danger zones circles
    final circleMarkers = MapGeofences.dangerZones.map((zone) {
      final Color color = AppUtils.getRiskColor(zone['risk_level'] ?? 'moderate');
      return CircleMarker(
        point: LatLng(zone['lat']!, zone['lng']!),
        color: color.withOpacity(0.18),
        borderColor: color,
        borderStrokeWidth: 1.5,
        useRadiusInMeter: true,
        radius: zone['radius_km']! * 1000,
      );
    }).toList();

    return Scaffold(
      appBar: AppBar(
        title: const Text('SAFETY MAP'),
      ),
      body: Stack(
        children: [
          // Flutter OpenStreetMap layer
          FlutterMap(
            options: MapOptions(
              initialCenter: center,
              initialZoom: 12.0,
            ),
            children: [
              TileLayer(
                urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
                userAgentPackageName: 'com.sentrix.mobile',
              ),
              CircleLayer(circles: circleMarkers),
              MarkerLayer(
                markers: [
                  // User live location marker
                  if (locationState.currentPosition != null)
                    Marker(
                      point: center,
                      width: 40,
                      height: 40,
                      child: Container(
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: AppColors.primary,
                          border: Border.all(color: Colors.white, width: 2.5),
                          boxShadow: [
                            BoxShadow(
                              color: AppColors.primary.withOpacity(0.5),
                              blurRadius: 10,
                              spreadRadius: 2,
                            ),
                          ],
                        ),
                        child: const Icon(
                          Icons.person,
                          size: 20,
                          color: Colors.white,
                        ),
                      ),
                    ),
                  
                  // Emergency Rescue Units
                  ...MapGeofences.emergencyUnits.map((unit) {
                    return Marker(
                      point: LatLng(unit['lat']!, unit['lng']!),
                      width: 32,
                      height: 32,
                      child: Container(
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: unit['type'] == 'police' ? Colors.blue : Colors.orange,
                          border: Border.all(color: Colors.white, width: 1.5),
                        ),
                        child: Icon(
                          unit['type'] == 'police' ? Icons.local_police : Icons.medical_services_outlined,
                          size: 16,
                          color: Colors.white,
                        ),
                      ),
                    );
                  }).toList()
                ],
              ),
            ],
          ),

          // Top Alert banner if in warning zone
          if (inZone)
            Positioned(
              top: 16,
              left: 16,
              right: 16,
              child: GlassCard(
                borderColor: AppColors.riskHigh,
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                child: Row(
                  children: [
                    const Icon(Icons.warning_amber_rounded, color: AppColors.riskHigh, size: 28),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            'WARNING: RESTRICTED ZONE',
                            style: TextStyle(fontWeight: FontWeight.bold, color: AppColors.riskHigh),
                          ),
                          Text(
                            'You have entered a geofenced danger area.',
                            style: TextStyle(fontSize: 12, color: AppColors.textSecondary),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),

          // Bottom Sheet Information Display
          Positioned(
            bottom: 16,
            left: 16,
            right: 16,
            child: GlassCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text(
                        'DANGER ZONES NEARBY',
                        style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, letterSpacing: 1.5, color: AppColors.textMuted),
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                        decoration: BoxDecoration(
                          color: inZone ? AppColors.riskHigh.withOpacity(0.15) : AppColors.riskLow.withOpacity(0.15),
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: Text(
                          inZone ? 'DANGER' : 'SAFE ZONE',
                          style: TextStyle(fontSize: 10, fontWeight: FontWeight.bold, color: inZone ? AppColors.riskHigh : AppColors.riskLow),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    'Sela Pass High-Altitude Corridor',
                    style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 4),
                  Row(
                    children: [
                      Icon(Icons.location_city, size: 14, color: AppColors.textSecondary),
                      const SizedBox(width: 6),
                      Text('Region: Arunachal Pradesh | Radius: 5km', style: TextStyle(color: AppColors.textSecondary, fontSize: 12)),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
