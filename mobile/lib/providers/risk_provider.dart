import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../data/models/models.dart';
import '../core/constants.dart';
import 'auth_provider.dart';
import 'location_provider.dart';

class RiskState {
  final bool isLoading;
  final String? error;
  final RiskScore? riskScore;

  RiskState({
    this.isLoading = false,
    this.error,
    this.riskScore,
  });

  RiskState copyWith({
    bool? isLoading,
    String? error,
    RiskScore? riskScore,
  }) {
    return RiskState(
      isLoading: isLoading ?? this.isLoading,
      error: error,
      riskScore: riskScore ?? this.riskScore,
    );
  }
}

class RiskNotifier extends StateNotifier<RiskState> {
  final Ref _ref;

  RiskNotifier(this._ref) : super(RiskState()) {
    // React to location updates automatically
    _ref.listen(locationProvider, (previous, next) {
      if (next.currentPosition != null) {
        fetchRiskScore(
          next.currentPosition!.latitude,
          next.currentPosition!.longitude,
        );
      }
    });
  }

  Future<void> fetchRiskScore(double lat, double lng) async {
    state = state.copyWith(isLoading: true);
    try {
      final api = _ref.read(apiClientProvider);
      
      final response = await api.get(
        ApiConstants.riskScore,
        queryParameters: {
          'latitude': lat,
          'longitude': lng,
          'battery_level': 80, // Default battery level or get from sensor
        },
      );

      final risk = RiskScore.fromJson(response.data);
      state = RiskState(riskScore: risk, isLoading: false);
    } catch (e) {
      state = RiskState(error: e.toString(), isLoading: false);
    }
  }
}

final riskProvider = StateNotifierProvider<RiskNotifier, RiskState>((ref) {
  return RiskNotifier(ref);
});
