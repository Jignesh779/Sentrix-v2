import 'package:hive_flutter/hive_flutter.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import '../core/constants.dart';

class LocalStorage {
  final _secureStorage = const FlutterSecureStorage();
  late final Box _settingsBox;

  Future<void> init() async {
    await Hive.initFlutter();
    _settingsBox = await Hive.openBox('sentrix_settings');
  }

  // Secure storage for sensitive JWT Token
  Future<void> saveToken(String token) async {
    await _secureStorage.write(key: LocalKeys.token, value: token);
  }

  Future<String?> getToken() async {
    return await _secureStorage.read(key: LocalKeys.token);
  }

  Future<void> deleteToken() async {
    await _secureStorage.delete(key: LocalKeys.token);
  }

  // User ID
  Future<void> saveUserId(String id) async {
    await _settingsBox.put(LocalKeys.userId, id);
  }

  String? getUserId() {
    return _settingsBox.get(LocalKeys.userId);
  }

  // Offline queue methods for Location Pings
  Future<void> queueOfflinePing(Map<String, dynamic> pingData) async {
    final list = _settingsBox.get(LocalKeys.offlinePings, defaultValue: []) as List;
    list.add(pingData);
    await _settingsBox.put(LocalKeys.offlinePings, list);
  }

  List<Map<String, dynamic>> getOfflinePings() {
    final list = _settingsBox.get(LocalKeys.offlinePings, defaultValue: []) as List;
    return list.map((item) => Map<String, dynamic>.from(item)).toList();
  }

  Future<void> clearOfflinePings() async {
    await _settingsBox.put(LocalKeys.offlinePings, []);
  }

  // Offline queue methods for SOS alerts
  Future<void> queueOfflineSos(Map<String, dynamic> sosData) async {
    final list = _settingsBox.get(LocalKeys.offlineSos, defaultValue: []) as List;
    list.add(sosData);
    await _settingsBox.put(LocalKeys.offlineSos, list);
  }

  List<Map<String, dynamic>> getOfflineSos() {
    final list = _settingsBox.get(LocalKeys.offlineSos, defaultValue: []) as List;
    return list.map((item) => Map<String, dynamic>.from(item)).toList();
  }

  Future<void> clearOfflineSos() async {
    await _settingsBox.put(LocalKeys.offlineSos, []);
  }

  // Clear all data on logout
  Future<void> clearAll() async {
    await deleteToken();
    await _settingsBox.clear();
  }
}
