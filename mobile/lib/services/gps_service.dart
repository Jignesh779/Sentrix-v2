import 'dart:async';
import 'package:battery_plus/battery_plus.dart';
import 'package:flutter/foundation.dart';
import 'package:geolocator/geolocator.dart';
import '../core/constants.dart';
import '../data/api_client.dart';
import '../data/local_storage.dart';

class GpsService {
  final ApiClient _apiClient;
  final LocalStorage _localStorage;
  final _battery = Battery();
  Timer? _pingTimer;

  GpsService(this._apiClient, this._localStorage);

  void startTracking() {
    _pingTimer?.cancel();
    _pingTimer = Timer.periodic(const Duration(seconds: 10), (timer) async {
      await _sendGpsPing();
    });
    debugPrint('Background GPS tracking service started.');
  }

  void stopTracking() {
    _pingTimer?.cancel();
    debugPrint('Background GPS tracking service stopped.');
  }

  Future<void> _sendGpsPing() async {
    try {
      final touristId = _localStorage.getUserId();
      if (touristId == null) return;

      // Ensure permissions are granted
      final permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) {
        return;
      }

      final position = await Geolocator.getCurrentPosition(
        desiredAccuracy: LocationAccuracy.high,
      );

      final batteryLevel = await _battery.batteryLevel;

      final payload = {
        'tourist_id': touristId,
        'latitude': position.latitude,
        'longitude': position.longitude,
        'altitude_m': position.altitude,
        'speed_kmh': position.speed * 3.6, // m/s to km/h conversion
        'battery_level': batteryLevel,
        'accuracy_m': position.accuracy,
        'source': 'gps',
      };

      try {
        await _apiClient.post(ApiConstants.trackingPing, data: payload);
        debugPrint('GPS Ping sent successfully: [${position.latitude}, ${position.longitude}]');
      } catch (networkError) {
        // Queue locally for offline sync
        await _localStorage.queueOfflinePing(payload);
        debugPrint('GPS Ping cached locally (Offline Mode).');
      }
    } catch (e) {
      debugPrint('Error during GpsService ping: $e');
    }
  }
}
