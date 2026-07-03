// Unified Data Models for Sentrix v2 Mobile Client

class TouristProfile {
  final String id;
  final String emailHash;
  final String role;
  final String? nationality;
  final String languagePreference;
  final bool consentTracking;
  final bool isActive;
  final DateTime createdAt;

  TouristProfile({
    required this.id,
    required this.emailHash,
    required this.role,
    this.nationality,
    required this.languagePreference,
    required this.consentTracking,
    required this.isActive,
    required this.createdAt,
  });

  factory TouristProfile.fromJson(Map<String, dynamic> json) {
    return TouristProfile(
      id: json['id'] ?? '',
      emailHash: json['email_hash'] ?? '',
      role: json['role'] ?? 'tourist',
      nationality: json['nationality'],
      languagePreference: json['language_preference'] ?? 'en',
      consentTracking: json['consent_tracking'] ?? false,
      isActive: json['is_active'] ?? true,
      createdAt: json['created_at'] != null 
          ? DateTime.parse(json['created_at']) 
          : DateTime.now(),
    );
  }
}

class RiskScore {
  final double riskScore;
  final String riskLevel;
  final List<dynamic> riskFactors;
  final Map<String, dynamic> weather;
  final double altitudeM;
  final List<dynamic> dangerZonesNearby;
  final DateTime timestamp;

  RiskScore({
    required this.riskScore,
    required this.riskLevel,
    required this.riskFactors,
    required this.weather,
    required this.altitudeM,
    required this.dangerZonesNearby,
    required this.timestamp,
  });

  factory RiskScore.fromJson(Map<String, dynamic> json) {
    return RiskScore(
      riskScore: (json['risk_score'] as num?)?.toDouble() ?? 0.0,
      riskLevel: json['risk_level'] ?? 'low',
      riskFactors: json['risk_factors'] ?? [],
      weather: json['weather'] ?? {},
      altitudeM: (json['altitude_m'] as num?)?.toDouble() ?? 0.0,
      dangerZonesNearby: json['danger_zones_nearby'] ?? [],
      timestamp: json['timestamp'] != null 
          ? DateTime.parse(json['timestamp']) 
          : DateTime.now(),
    );
  }
}

class SOSAlert {
  final String id;
  final String touristId;
  final double latitude;
  final double longitude;
  final int batteryLevel;
  final String sosType;
  final int deliveryLayer;
  final double riskScore;
  final String status;
  final Map<String, dynamic> nearestUnit;
  final DateTime createdAt;

  SOSAlert({
    required this.id,
    required this.touristId,
    required this.latitude,
    required this.longitude,
    required this.batteryLevel,
    required this.sosType,
    required this.deliveryLayer,
    required this.riskScore,
    required this.status,
    required this.nearestUnit,
    required this.createdAt,
  });

  factory SOSAlert.fromJson(Map<String, dynamic> json) {
    return SOSAlert(
      id: json['id'] ?? '',
      touristId: json['tourist_id'] ?? '',
      latitude: (json['latitude'] as num?)?.toDouble() ?? 0.0,
      longitude: (json['longitude'] as num?)?.toDouble() ?? 0.0,
      batteryLevel: json['battery_level'] ?? 100,
      sosType: json['sos_type'] ?? 'manual',
      deliveryLayer: json['delivery_layer'] ?? 1,
      riskScore: (json['risk_score'] as num?)?.toDouble() ?? 0.0,
      status: json['status'] ?? 'active',
      nearestUnit: json['nearest_unit'] ?? {},
      createdAt: json['created_at'] != null 
          ? DateTime.parse(json['created_at']) 
          : DateTime.now(),
    );
  }
}

class DigitalID {
  final String id;
  final String touristId;
  final String didHash;
  final String qrCodeData;
  final String kycType;
  final DateTime tripStart;
  final DateTime tripEnd;
  final bool isActive;
  final DateTime issuedAt;

  DigitalID({
    required this.id,
    required this.touristId,
    required this.didHash,
    required this.qrCodeData,
    required this.kycType,
    required this.tripStart,
    required this.tripEnd,
    required this.isActive,
    required this.issuedAt,
  });

  factory DigitalID.fromJson(Map<String, dynamic> json) {
    return DigitalID(
      id: json['id'] ?? '',
      touristId: json['tourist_id'] ?? '',
      didHash: json['did_hash'] ?? '',
      qrCodeData: json['qr_code_data'] ?? '',
      kycType: json['kyc_type'] ?? 'aadhaar',
      tripStart: json['trip_start'] != null ? DateTime.parse(json['trip_start']) : DateTime.now(),
      tripEnd: json['trip_end'] != null ? DateTime.parse(json['trip_end']) : DateTime.now(),
      isActive: json['is_active'] ?? true,
      issuedAt: json['issued_at'] != null ? DateTime.parse(json['issued_at']) : DateTime.now(),
    );
  }
}

class GeoFence {
  final String id;
  final String name;
  final String zoneType;
  final String region;
  final String state;
  final double centerLat;
  final double centerLng;
  final double radiusKm;
  final double altitudeM;
  final double riskMultiplier;
  final String color;

  GeoFence({
    required this.id,
    required this.name,
    required this.zoneType,
    required this.region,
    required this.state,
    required this.centerLat,
    required this.centerLng,
    required this.radiusKm,
    required this.altitudeM,
    required this.riskMultiplier,
    required this.color,
  });

  factory GeoFence.fromJson(Map<String, dynamic> json) {
    return GeoFence(
      id: json['id'] ?? '',
      name: json['name'] ?? '',
      zoneType: json['zone_type'] ?? '',
      region: json['region'] ?? '',
      state: json['state'] ?? '',
      centerLat: (json['center_lat'] as num?)?.toDouble() ?? 0.0,
      centerLng: (json['center_lng'] as num?)?.toDouble() ?? 0.0,
      radiusKm: (json['radius_km'] as num?)?.toDouble() ?? 0.0,
      altitudeM: (json['altitude_m'] as num?)?.toDouble() ?? 0.0,
      riskMultiplier: (json['risk_multiplier'] as num?)?.toDouble() ?? 1.0,
      color: json['color'] ?? '#dc2626',
    );
  }
}
