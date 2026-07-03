import 'dart:async';
import 'package:flutter/foundation.dart';
import '../data/api_client.dart';
import '../data/local_storage.dart';
import '../core/constants.dart';

class OfflineSyncService {
  final ApiClient _apiClient;
  final LocalStorage _localStorage;
  Timer? _syncTimer;
  bool _isSyncing = false;

  OfflineSyncService(this._apiClient, this._localStorage);

  void startSyncTimer() {
    _syncTimer?.cancel();
    _syncTimer = Timer.periodic(const Duration(minutes: 1), (timer) async {
      await syncData();
    });
    debugPrint('Offline sync service initialized.');
  }

  void stopSyncTimer() {
    _syncTimer?.cancel();
  }

  Future<void> syncData() async {
    if (_isSyncing) return;
    _isSyncing = true;

    try {
      await _syncSosAlerts();
      await _syncLocationPings();
    } catch (e) {
      debugPrint('Error syncing offline cache data: $e');
    } finally {
      _isSyncing = false;
    }
  }

  Future<void> _syncSosAlerts() async {
    final cachedSos = _localStorage.getOfflineSos();
    if (cachedSos.isEmpty) return;

    debugPrint('Found ${cachedSos.length} offline SOS alerts. Syncing...');
    final List<Map<String, dynamic>> failedItems = [];

    for (var alert in cachedSos) {
      try {
        await _apiClient.post(ApiConstants.sosTrigger, data: alert);
      } catch (e) {
        failedItems.add(alert);
      }
    }

    await _localStorage.clearOfflineSos();
    for (var failed in failedItems) {
      await _localStorage.queueOfflineSos(failed);
    }
  }

  Future<void> _syncLocationPings() async {
    final cachedPings = _localStorage.getOfflinePings();
    if (cachedPings.isEmpty) return;

    debugPrint('Found ${cachedPings.length} offline GPS pings. Syncing...');
    final List<Map<String, dynamic>> failedItems = [];

    for (var ping in cachedPings) {
      try {
        await _apiClient.post(ApiConstants.trackingPing, data: ping);
      } catch (e) {
        failedItems.add(ping);
      }
    }

    await _localStorage.clearOfflinePings();
    for (var failed in failedItems) {
      await _localStorage.queueOfflinePing(failed);
    }
  }
}
