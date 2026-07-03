class MapGeofences {
  static const List<Map<String, dynamic>> dangerZones = [
    {
      'name': 'Sela Pass',
      'lat': 27.5025,
      'lng': 92.1122,
      'radius_km': 5.0,
      'risk_level': 'high',
      'region': 'Arunachal Pradesh',
    },
    {
      'name': 'Bum La Pass',
      'lat': 27.7200,
      'lng': 91.9500,
      'radius_km': 6.0,
      'risk_level': 'critical',
      'region': 'Arunachal Pradesh',
    },
    {
      'name': 'Mawsynram Caves',
      'lat': 25.2975,
      'lng': 91.5826,
      'radius_km': 3.0,
      'risk_level': 'critical',
      'region': 'Meghalaya',
    },
    {
      'name': 'Dzukou Valley',
      'lat': 25.5586,
      'lng': 93.9925,
      'radius_km': 5.0,
      'risk_level': 'high',
      'region': 'Nagaland',
    },
    {
      'name': 'Gurudongmar Lake',
      'lat': 27.9833,
      'lng': 88.7167,
      'radius_km': 5.0,
      'risk_level': 'critical',
      'region': 'Sikkim',
    }
  ];

  static const List<Map<String, dynamic>> emergencyUnits = [
    {
      'name': 'Tawang Police Station',
      'type': 'police',
      'lat': 27.5863,
      'lng': 91.8596,
    },
    {
      'name': 'Cherrapunji Police',
      'type': 'police',
      'lat': 25.2726,
      'lng': 91.7320,
    },
    {
      'name': 'Gangtok Police',
      'type': 'police',
      'lat': 27.3389,
      'lng': 88.6065,
    },
    {
      'name': 'Sikkim SDRF',
      'type': 'sdrf',
      'lat': 27.3500,
      'lng': 88.6120,
    }
  ];
}
