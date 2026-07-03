import 'package:flutter/material.dart';
import '../core/constants.dart';

class OfflineIndicator extends StatelessWidget {
  final int queuedPings;
  final int queuedSos;

  const OfflineIndicator({
    super.key,
    required this.queuedPings,
    required this.queuedSos,
  });

  @override
  Widget build(BuildContext context) {
    if (queuedPings == 0 && queuedSos == 0) return const SizedBox.shrink();

    return Container(
      width: double.infinity,
      color: AppColors.riskModerate.withOpacity(0.9),
      padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 16),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const Icon(
            Icons.wifi_off_rounded,
            size: 16,
            color: Colors.white,
          ),
          const SizedBox(width: 8),
          Text(
            'Offline Mode. Queued: ${queuedSos > 0 ? "$queuedSos SOS, " : ""}$queuedPings GPS Pings',
            style: const TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.bold,
              color: Colors.white,
            ),
          ),
        ],
      ),
    );
  }
}
