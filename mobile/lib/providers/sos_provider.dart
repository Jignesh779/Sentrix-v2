import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:battery_plus/battery_plus.dart';
import '../data/models/models.dart';
import '../core/constants.dart';
import 'auth_provider.dart';
import 'location_provider.dart';

class SosState {
  final bool isLoading;
  final String? error;
  final SOSAlert? activeAlert;
  final bool isTriggered;

  SosState({
    this.isLoading = false,
    this.error,
    this.activeAlert,
    this.isTriggered = false,
  });

  SosState copyWith({
    bool? isLoading,
    String? error,
    SOSAlert? activeAlert,
    bool? isTriggered,
  }) {
    return SosState(
      isLoading: isLoading ?? this.isLoading,
      error: error,
      activeAlert: activeAlert ?? this.activeAlert,
      isTriggered: isTriggered ?? this.isTriggered,
    );
  }
}

class SosNotifier extends StateNotifier<SosState> {
  final Ref _ref;
  final _battery = Battery();

  SosNotifier(this._ref) : super(SosState());

  Future<bool> triggerSos({
    required String type, // manual, shake, dead_man_switch, voice
    required String source, // button, gesture, auto, voice_command
    String? message,
  }) async {
    state = state.copyWith(isLoading: true);
    try {
      final api = _ref.read(apiClientProvider);
      final storage = _ref.read(localStorageProvider);
      final location = _ref.read(locationProvider);
      final auth = _ref.read(authProvider);

      if (location.currentPosition == null) {
        throw Exception('Unable to trigger SOS: GPS coordinates unavailable.');
      }

      final batteryLevel = await _battery.batteryLevel;
      final touristId = auth.profile?.id ?? storage.getUserId();

      if (touristId == null) {
        throw Exception('Unauthorized. Register/Login first.');
      }

      final payload = {
        'tourist_id': touristId,
        'latitude': location.currentPosition!.latitude,
        'longitude': location.currentPosition!.longitude,
        'altitude_m': location.currentPosition!.altitude,
        'battery_level': batteryLevel,
        'sos_type': type,
        'trigger_source': source,
        'message': message,
      };

      try {
        final response = await api.post(ApiConstants.sosTrigger, data: payload);
        final alert = SOSAlert.fromJson(response.data);
        state = SosState(activeAlert: alert, isTriggered: true, isLoading: false);
        return true;
      } catch (networkError) {
        // Offline Fallback Queue
        await storage.queueOfflineSos(payload);
        state = SosState(
          isTriggered: true,
          error: 'Offline Mode: SOS queued locally. SMS fallback triggered.',
          isLoading: false,
        );
        
        // Trigger SMS Gateway layer fallback
        await triggerSmsFallback(
          lat: location.currentPosition!.latitude,
          lng: location.currentPosition!.longitude,
          battery: batteryLevel,
          msg: message,
        );
        return true;
      }
    } catch (e) {
      state = SosState(error: e.toString(), isTriggered: false, isLoading: false);
      return false;
    }
  }

  Future<void> triggerSmsFallback({
    required double lat,
    required double lng,
    required int battery,
    String? msg,
  }) async {
    try {
      final api = _ref.read(apiClientProvider);
      await api.post(
        ApiConstants.sosSms,
        data: {
          'phone_number': '+91112', // Emergency dispatch number
          'latitude': lat,
          'longitude': lng,
          'battery_level': battery,
          'message': msg ?? 'Emergency SOS triggered from Sentrix App',
        },
      );
    } catch (e) {
      // Log SMS fallback error
    }
  }

  Future<void> resolveSos() async {
    if (state.activeAlert == null) return;
    state = state.copyWith(isLoading: true);
    try {
      final api = _ref.read(apiClientProvider);
      await api.put(ApiConstants.sosResolve(state.activeAlert!.id));
      state = SosState(isTriggered: false, activeAlert: null);
    } catch (e) {
      state = state.copyWith(error: e.toString(), isLoading: false);
    }
  }
}

final sosProvider = StateNotifierProvider<SosNotifier, SosState>((ref) {
  return SosNotifier(ref);
});
