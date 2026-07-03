import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../core/constants.dart';
import '../core/utils.dart';
import '../providers/sos_provider.dart';
import '../widgets/sos_button.dart';
import '../widgets/glass_card.dart';

class SosScreen extends ConsumerWidget {
  const SosScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final sosState = ref.watch(sosProvider);
    final sosNotifier = ref.read(sosProvider.notifier);

    return Scaffold(
      appBar: AppBar(
        title: const Text('EMERGENCY SOS'),
      ),
      body: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const SizedBox(height: 20),
            Text(
              sosState.isTriggered ? 'SOS ALERT SENT' : 'EMERGENCY INITIATION',
              style: const TextStyle(
                fontSize: 22,
                fontWeight: FontWeight.bold,
                fontFamily: 'Outfit',
              ),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 8),
            Text(
              sosState.isTriggered
                  ? 'Your safety transmission is active. Police & SDRF have been notified.'
                  : 'Press and hold the SOS button for 3 seconds, or violently shake your phone to trigger a dispatch.',
              style: const TextStyle(color: AppColors.textSecondary, fontSize: 14),
              textAlign: TextAlign.center,
            ),
            
            const Spacer(),
            
            // Big red pulsating button
            SosButton(
              isTriggered: sosState.isTriggered,
              onTrigger: () async {
                if (sosState.isTriggered) return;
                final success = await sosNotifier.triggerSos(
                  type: 'manual',
                  source: 'button',
                  message: 'Manual SOS button long-pressed from app interface',
                );
                if (success && context.mounted) {
                  AppUtils.showSnackBar(context, 'SOS Alert transmitted!', color: AppColors.riskHigh);
                }
              },
            ),
            
            const Spacer(),

            // Active Alert Panel
            if (sosState.isTriggered) ...[
              GlassCard(
                borderColor: AppColors.riskHigh,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Row(
                      children: [
                        Icon(Icons.shield_outlined, color: AppColors.riskHigh),
                        SizedBox(width: 8),
                        Text(
                          'Rescue Dispatch En-Route',
                          style: TextStyle(fontWeight: FontWeight.bold),
                        ),
                      ],
                    ),
                    const Divider(color: Color(0xFF334155), height: 16),
                    Text(
                      'Station: Tawang Police Range Headquarters',
                      style: TextStyle(color: AppColors.textSecondary, fontSize: 13),
                    ),
                    Text(
                      'Estimated response: SDRF Team deployed',
                      style: TextStyle(color: AppColors.textSecondary, fontSize: 13),
                    ),
                    const SizedBox(height: 16),
                    ElevatedButton(
                      style: ElevatedButton.styleFrom(
                        backgroundColor: Colors.transparent,
                        foregroundColor: AppColors.textPrimary,
                        side: const BorderSide(color: Color(0xFF334155)),
                      ),
                      onPressed: () => sosNotifier.resolveSos(),
                      child: const Text('CANCEL / RESOLVE INCIDENT'),
                    ),
                  ],
                ),
              ),
            ] else ...[
              // Safety advice
              const GlassCard(
                child: Row(
                  children: [
                    Icon(Icons.info_outline_rounded, color: AppColors.primary),
                    SizedBox(width: 12),
                    Expanded(
                      child: Text(
                        'Offline support is active: Sentrix will fall back to encrypted cellular SMS protocol if network packet loss occurs.',
                        style: TextStyle(fontSize: 12),
                      ),
                    ),
                  ],
                ),
              ),
            ],
            const SizedBox(height: 20),
          ],
        ),
      ),
    );
  }
}
