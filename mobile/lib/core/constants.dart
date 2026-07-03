import 'package:flutter/material.dart';

class ApiConstants {
  // Use 10.0.2.2 for Android Emulator to access localhost of host machine
  static const String baseUrlAndroid = 'http://10.0.2.2:8000';
  static const String baseUrlDefault = 'http://localhost:8000';

  // API Endpoints
  static const String register = '/api/v2/auth/register';
  static const String login = '/api/v2/auth/login';
  static const String me = '/api/v2/auth/me';

  static const String digitalId = '/api/v2/tourists/digital-id';
  static String digitalIdOf(String touristId) => '/api/v2/tourists/digital-id/$touristId';
  static String verifyDigitalId(String didHash) => '/api/v2/tourists/verify/$didHash';
  static String updateConsent(String touristId) => '/api/v2/tourists/consent/$touristId';

  static const String trackingPing = '/api/v2/tracking/ping';
  static const String trackingGeofences = '/api/v2/tracking/geofences';
  static const String trackingGeofencesGeoJson = '/api/v2/tracking/geofences/geojson';
  static String trackingHistory(String touristId) => '/api/v2/tracking/history/$touristId';

  static const String sosTrigger = '/api/v2/sos/trigger';
  static const String sosSms = '/api/v2/sos/sms';
  static const String sosAlerts = '/api/v2/sos/alerts';
  static String sosResolve(String alertId) => '/api/v2/sos/resolve/$alertId';

  static const String riskScore = '/api/v2/risk/score';
  static const String riskDangerZones = '/api/v2/risk/danger-zones';

  static String privacyExport(String touristId) => '/api/v2/privacy/export/$touristId';
  static String privacyDelete(String touristId) => '/api/v2/privacy/delete/$touristId';
  static String privacyConsent(String touristId) => '/api/v2/privacy/consent/$touristId';
}

class AppColors {
  // Navy / Dark Blue Theme
  static const Color background = Color(0xFF0F172A); // Slate 900
  static const Color surface = Color(0xFF1E293B);    // Slate 800
  static const Color surfaceLight = Color(0xFF334155); // Slate 700
  
  static const Color primary = Color(0xFF3B82F6);     // Blue 500
  static const Color accent = Color(0xFF8B5CF6);      // Purple 500
  
  // Risk-level colors
  static const Color riskLow = Color(0xFF10B981);      // Green 500
  static const Color riskModerate = Color(0xFFF59E0B); // Amber 500
  static const Color riskHigh = Color(0xFFEF4444);     // Red 500
  static const Color riskCritical = Color(0xFFDC2626); // Red 600

  // Text
  static const Color textPrimary = Color(0xFFF8FAFC);   // Slate 50
  static const Color textSecondary = Color(0xFF94A3B8); // Slate 400
  static const Color textMuted = Color(0xFF64748B);     // Slate 500
}

class LocalKeys {
  static const String token = 'auth_token';
  static const String userId = 'auth_user_id';
  static const String userRole = 'auth_user_role';
  static const String offlinePings = 'offline_pings';
  static const String offlineSos = 'offline_sos';
}
