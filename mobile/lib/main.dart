import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'app.dart';
import 'data/local_storage.dart';
import 'providers/auth_provider.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Initialize offline caching services (Hive + storage settings)
  final localStorage = LocalStorage();
  await localStorage.init();

  runApp(
    ProviderScope(
      overrides: [
        // Register instantiated singleton storage engine
        localStorageProvider.overrideWithValue(localStorage),
      ],
      child: const App(),
    ),
  );
}
