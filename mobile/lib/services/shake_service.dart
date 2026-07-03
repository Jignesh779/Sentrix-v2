import 'dart:async';
import 'package:flutter/foundation.dart';
import 'package:sensors_plus/sensors_plus.dart';
import '../providers/sos_provider.dart';

class ShakeService {
  final SosNotifier _sosNotifier;
  StreamSubscription? _accelerometerSubscription;

  // Shake detection algorithm configurations
  static const double shakeThreshold = 25.0; // Acceleration force threshold
  static const int shakeIntervalMs = 500;   // Interval between shake events
  static const int minShakesNeeded = 3;     // Minimum shakes required in time limit
  static const int timeLimitSeconds = 2;    // Time limit to complete shakes

  int _shakeCount = 0;
  DateTime? _firstShakeTime;

  ShakeService(this._sosNotifier);

  void startListening() {
    _accelerometerSubscription?.cancel();
    _accelerometerSubscription = accelerometerEvents.listen((UserAccelerometerEvent event) {
      // Calculate total acceleration magnitude
      double acceleration = (event.x * event.x + event.y * event.y + event.z * event.z);
      double gForce = acceleration / 9.81;

      if (gForce > shakeThreshold) {
        _onShakeDetected();
      }
    });
  }

  void stopListening() {
    _accelerometerSubscription?.cancel();
    _shakeCount = 0;
    _firstShakeTime = null;
  }

  void _onShakeDetected() {
    final now = DateTime.now();
    
    if (_firstShakeTime == null || now.difference(_firstShakeTime!) > const Duration(seconds: timeLimitSeconds)) {
      _firstShakeTime = now;
      _shakeCount = 1;
      debugPrint('First violent shake detected. Starting shake count sequence.');
    } else {
      _shakeCount++;
      debugPrint('Shake count: $_shakeCount');
    }

    if (_shakeCount >= minShakesNeeded) {
      debugPrint('🆘 Violently shaken! Auto-triggering SOS.');
      _shakeCount = 0;
      _firstShakeTime = null;
      
      // Fire automated SOS alert
      _sosNotifier.triggerSos(
        type: 'shake',
        source: 'gesture',
        message: 'Automated Shake-to-SOS triggered by physical sensor',
      );
    }
  }
}
