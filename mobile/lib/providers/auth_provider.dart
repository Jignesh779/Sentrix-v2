import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../data/api_client.dart';
import '../data/local_storage.dart';
import '../data/models/models.dart';
import '../core/constants.dart';

// Services singletons
final apiClientProvider = Provider((ref) => ApiClient());
final localStorageProvider = Provider((ref) => LocalStorage());

class AuthState {
  final bool isLoading;
  final String? error;
  final String? token;
  final TouristProfile? profile;
  final bool isAuthenticated;

  AuthState({
    this.isLoading = false,
    this.error,
    this.token,
    this.profile,
    this.isAuthenticated = false,
  });

  AuthState copyWith({
    bool? isLoading,
    String? error,
    String? token,
    TouristProfile? profile,
    bool? isAuthenticated,
  }) {
    return AuthState(
      isLoading: isLoading ?? this.isLoading,
      error: error, // Can reset to null
      token: token ?? this.token,
      profile: profile ?? this.profile,
      isAuthenticated: isAuthenticated ?? this.isAuthenticated,
    );
  }
}

class AuthNotifier extends StateNotifier<AuthState> {
  final ApiClient _apiClient;
  final LocalStorage _localStorage;

  AuthNotifier(this._apiClient, this._localStorage) : super(AuthState()) {
    _tryAutoLogin();
  }

  Future<void> _tryAutoLogin() async {
    state = state.copyWith(isLoading: true);
    try {
      final token = await _localStorage.getToken();
      final userId = _localStorage.getUserId();
      if (token != null && userId != null) {
        final response = await _apiClient.get(ApiConstants.me);
        final profile = TouristProfile.fromJson(response.data);
        state = AuthState(
          token: token,
          profile: profile,
          isAuthenticated: true,
        );
      } else {
        state = AuthState(isAuthenticated: false);
      }
    } catch (e) {
      // Offline fallback: if token exists locally, assume auth
      final token = await _localStorage.getToken();
      if (token != null) {
        state = AuthState(token: token, isAuthenticated: true);
      } else {
        state = AuthState(error: e.toString());
      }
    }
  }

  Future<bool> login(String email, String password) async {
    state = state.copyWith(isLoading: true);
    try {
      final response = await _apiClient.post(
        ApiConstants.login,
        data: {'email': email, 'password': password},
      );
      final token = response.data['access_token'];
      final userId = response.data['tourist_id'];

      await _localStorage.saveToken(token);
      await _localStorage.saveUserId(userId);

      // Fetch profile details
      final profileRes = await _apiClient.get(ApiConstants.me);
      final profile = TouristProfile.fromJson(profileRes.data);

      state = AuthState(
        token: token,
        profile: profile,
        isAuthenticated: true,
      );
      return true;
    } catch (e) {
      state = state.copyWith(isLoading: false, error: e.toString());
      return false;
    }
  }

  Future<bool> register({
    required String fullName,
    required String email,
    required String password,
    String? phone,
    String? nationality,
    String? emergencyContact,
    String languagePreference = 'en',
  }) async {
    state = state.copyWith(isLoading: true);
    try {
      final response = await _apiClient.post(
        ApiConstants.register,
        data: {
          'full_name': fullName,
          'email': email,
          'password': password,
          'phone': phone,
          'nationality': nationality,
          'emergency_contact': emergencyContact,
          'language_preference': languagePreference,
        },
      );
      final token = response.data['access_token'];
      final userId = response.data['tourist_id'];

      await _localStorage.saveToken(token);
      await _localStorage.saveUserId(userId);

      final profileRes = await _apiClient.get(ApiConstants.me);
      final profile = TouristProfile.fromJson(profileRes.data);

      state = AuthState(
        token: token,
        profile: profile,
        isAuthenticated: true,
      );
      return true;
    } catch (e) {
      state = state.copyWith(isLoading: false, error: e.toString());
      return false;
    }
  }

  Future<void> logout() async {
    await _localStorage.clearAll();
    state = AuthState();
  }

  Future<void> updateConsent(bool consent) async {
    if (state.profile == null) return;
    try {
      await _apiClient.put('${ApiConstants.updateConsent(state.profile!.id)}?consent=$consent');
      final updatedProfile = TouristProfile(
        id: state.profile!.id,
        emailHash: state.profile!.emailHash,
        role: state.profile!.role,
        nationality: state.profile!.nationality,
        languagePreference: state.profile!.languagePreference,
        consentTracking: consent,
        isActive: state.profile!.isActive,
        createdAt: state.profile!.createdAt,
      );
      state = state.copyWith(profile: updatedProfile);
    } catch (e) {
      state = state.copyWith(error: e.toString());
    }
  }
}

final authProvider = StateNotifierProvider<AuthNotifier, AuthState>((ref) {
  final api = ref.read(apiClientProvider);
  final storage = ref.read(localStorageProvider);
  return AuthNotifier(api, storage);
});
