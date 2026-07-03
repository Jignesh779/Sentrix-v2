import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../core/constants.dart';
import '../core/utils.dart';
import '../providers/auth_provider.dart';
import '../widgets/glass_card.dart';

class ProfileScreen extends ConsumerWidget {
  const ProfileScreen({super.key});

  void _exportData(BuildContext context, WidgetRef ref) async {
    try {
      final api = ref.read(apiClientProvider);
      final auth = ref.read(authProvider);
      final userId = auth.profile?.id ?? ref.read(localStorageProvider).getUserId();

      if (userId == null) return;

      final res = await api.post(ApiConstants.privacyExport(userId));
      
      if (context.mounted) {
        showDialog(
          context: context,
          builder: (context) => AlertDialog(
            title: const Text('Exported Personal Data (DPDP)'),
            content: SingleChildScrollView(
              child: Text(
                res.data.toString(),
                style: const TextStyle(fontSize: 11, fontFamily: 'monospace'),
              ),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(context),
                child: const Text('CLOSE'),
              ),
            ],
          ),
        );
      }
    } catch (e) {
      if (context.mounted) {
        AppUtils.showSnackBar(context, e.toString(), color: AppColors.riskHigh);
      }
    }
  }

  void _deleteAccount(BuildContext context, WidgetRef ref) async {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Confirm Deletion (Right to Erasure)'),
        content: const Text(
          'WARNING: This permanently erases all personal data, GPS history, and KYC mappings from active databases per DPDP Act compliance. This cannot be undone.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('CANCEL'),
          ),
          TextButton(
            onPressed: () async {
              Navigator.pop(context); // Close dialog
              try {
                final api = ref.read(apiClientProvider);
                final auth = ref.read(authProvider);
                final userId = auth.profile?.id ?? ref.read(localStorageProvider).getUserId();

                if (userId != null) {
                  await api.delete(ApiConstants.privacyDelete(userId));
                  await ref.read(authProvider.notifier).logout();
                  if (context.mounted) {
                    context.go('/auth');
                    AppUtils.showSnackBar(context, 'Account and PII permanently erased.', color: AppColors.riskLow);
                  }
                }
              } catch (e) {
                if (context.mounted) {
                  AppUtils.showSnackBar(context, e.toString(), color: AppColors.riskHigh);
                }
              }
            },
            child: const Text('PERMANENTLY DELETE', style: TextStyle(color: AppColors.riskHigh)),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final authState = ref.watch(authProvider);
    final authNotifier = ref.read(authProvider.notifier);

    return Scaffold(
      appBar: AppBar(title: const Text('MY PROFILE')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Header Info Card
            GlassCard(
              child: Column(
                children: [
                  const CircleAvatar(
                    radius: 36,
                    backgroundColor: AppColors.primary,
                    child: Icon(Icons.person, size: 40, color: Colors.white),
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    'Active Tourist Account',
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 18),
                  ),
                  Text(
                    'User ID: ${AppUtils.truncateString(authState.profile?.id ?? 'Fetching...', 16)}',
                    style: TextStyle(color: AppColors.textSecondary, fontSize: 12),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),

            // DPDP Tracking Consent Switcher
            const Text(
              'SAFETY PRIVACY SETTINGS',
              style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, letterSpacing: 1.5, color: AppColors.textMuted),
            ),
            const SizedBox(height: 12),
            SwitchListTile(
              title: const Text('Real-Time Safety Tracking'),
              subtitle: const Text('Enable background location updates to receive live danger zone warnings.'),
              value: authState.profile?.consentTracking ?? false,
              activeColor: AppColors.primary,
              onChanged: (val) {
                authNotifier.updateConsent(val);
              },
            ),
            const SizedBox(height: 24),

            // DPDP Compliance Control Buttons
            const Text(
              'DPDP ACT DATA RIGHTS',
              style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, letterSpacing: 1.5, color: AppColors.textMuted),
            ),
            const SizedBox(height: 12),
            GlassCard(
              padding: EdgeInsets.zero,
              child: Column(
                children: [
                  ListTile(
                    leading: const Icon(Icons.download_for_offline, color: AppColors.primary),
                    title: const Text('Export My Data'),
                    subtitle: const Text('Download copy of all records (Decrypted PII)'),
                    onTap: () => _exportData(context, ref),
                  ),
                  const Divider(color: Color(0xFF334155), height: 1),
                  ListTile(
                    leading: const Icon(Icons.delete_forever, color: AppColors.riskHigh),
                    title: const Text('Request Account Deletion'),
                    subtitle: const Text('Right to erasure. Permanently deletes PII'),
                    onTap: () => _deleteAccount(context, ref),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 32),

            // Logout Button
            ElevatedButton(
              style: ElevatedButton.styleFrom(
                backgroundColor: AppColors.surface,
                foregroundColor: AppColors.textPrimary,
                side: const BorderSide(color: Color(0xFF334155)),
              ),
              onPressed: () async {
                await authNotifier.logout();
                if (context.mounted) {
                  context.go('/auth');
                }
              },
              child: const Text('LOGOUT FROM SENTRIX'),
            ),
          ],
        ),
      ),
    );
  }
}
